"""Entity change events published to tenant-scoped Redis pub/sub channels (RT-01 to RT-06)."""

import asyncio
import json
import logging
from collections.abc import AsyncIterator, Awaitable, Callable, Mapping, Sequence
from contextlib import AbstractAsyncContextManager, asynccontextmanager, suppress
from dataclasses import dataclass
from typing import Any, Protocol

from aurelius_atlas_core.entity_change_notifier import Propagations
from aurelius_atlas_core.request_context import current
from aurelius_atlas_core.stored_relationship import StoredRelationship
from aurelius_atlas_model.glossary import AtlasGlossaryTerm
from aurelius_atlas_model.instance import AtlasClassification, AtlasEntity
from opentelemetry import metrics
from opentelemetry.metrics import Counter, Meter
from pydantic import BaseModel
from redis.asyncio import Redis
from redis.asyncio.client import PubSub

from aurelius_atlas_server.settings import ServerSettings
from aurelius_atlas_server.tenancy import Tenancy
from aurelius_atlas_server.tenant_stores import index_prefix

LOGGER = logging.getLogger("aurelius-atlas-server")

PUBLISHED_EVENTS = "aurelius_atlas.events.published"
PUBLICATION_FAILURES = "aurelius_atlas.events.publication_failures"
DELIVERED_EVENTS = "aurelius_atlas.events.delivered"
DROPPED_STREAMS = "aurelius_atlas.events.dropped_streams"
LISTENER_FAILURES = "aurelius_atlas.events.listener_failures"
LISTENER_RECONNECTS = "aurelius_atlas.events.listener_reconnects"

_OPERATIONS = frozenset({"update", "delete", "purge"})
_LISTENER_OPERATIONS = frozenset({"subscribe", "unsubscribe", "listen"})


class EventTelemetry:
    """Low-cardinality event metrics on the process's global meter provider (EVT-02)."""

    def __init__(self, meter: Meter | None = None) -> None:
        if meter is None:
            meter = metrics.get_meter("aurelius-atlas-server")
        self._published = meter.create_counter(
            PUBLISHED_EVENTS, unit="{event}", description="Events published to Redis"
        )
        self._publication_failures = meter.create_counter(
            PUBLICATION_FAILURES, unit="{event}", description="Redis publication failures"
        )
        self._delivered = meter.create_counter(
            DELIVERED_EVENTS, unit="{event}", description="Events delivered to event streams"
        )
        self._dropped = meter.create_counter(
            DROPPED_STREAMS, unit="{stream}", description="Event streams dropped because their queue was full"
        )
        self._listener_failures = meter.create_counter(
            LISTENER_FAILURES, unit="{failure}", description="Redis event listener failures"
        )
        self._listener_reconnects = meter.create_counter(
            LISTENER_RECONNECTS, unit="{reconnect}", description="Redis event listener reconnects"
        )

    def published(self, operation: str) -> None:
        """Count one successful publication without recording its tenant or channel (EVT-02)."""
        self._record(self._published, {"operation": _operation(operation)}, 1)

    def publication_failed(self, operation: str) -> None:
        """Count one failed publication with a fixed operation label (EVT-02)."""
        self._record(self._publication_failures, {"operation": _operation(operation)}, 1)

    def delivered(self, operation: str, receivers: int = 1) -> None:
        """Count each event handed to an open stream, without its payload (EVT-02)."""
        self._record(self._delivered, {"operation": _operation(operation)}, receivers)

    def stream_dropped(self) -> None:
        """Count one stream closed after its bounded queue filled (EVT-02)."""
        self._record(self._dropped, {}, 1)

    def listener_failed(self, operation: str) -> None:
        """Count one listener, subscribe, or unsubscribe failure (EVT-02)."""
        if operation not in _LISTENER_OPERATIONS:
            return
        self._record(self._listener_failures, {"operation": operation}, 1)

    def listener_reconnected(self) -> None:
        """Count one listener reconnection attempt (EVT-02)."""
        self._record(self._listener_reconnects, {}, 1)

    @staticmethod
    def _record(counter: Counter, attributes: dict[str, str], amount: int) -> None:
        """Record only fixed operation labels; telemetry failures never affect delivery (EVT-06)."""
        if amount <= 0:
            return
        try:
            counter.add(amount, attributes)
        except Exception:
            LOGGER.exception("Recording an entity change event metric failed")


def _operation(operation: str) -> str:
    """Keep metric cardinality bounded even when a caller supplies an unexpected operation (EVT-02)."""
    return operation if operation in _OPERATIONS else "other"


def _message_operation(data: str) -> str:
    """Read only the fixed operation label from a published event (EVT-02)."""
    try:
        event = json.loads(data)
    except TypeError, ValueError:
        return "other"
    if not isinstance(event, dict) or not isinstance(event.get("operation"), str):
        return "other"
    return _operation(event["operation"])


def _telemetry_call(telemetry: EventTelemetry | None, call: Callable[[EventTelemetry], None]) -> None:
    """Isolate every telemetry call from event publication and delivery (EVT-06)."""
    if telemetry is None:
        return
    try:
        call(telemetry)
    except Exception:
        LOGGER.exception("Recording an entity change event metric failed")


class EntityChangeEvent(BaseModel):
    """An invalidation, with no entity body, audit details or user identity (RT-02)."""

    tenant: str
    guids: list[str]
    operation: str


class EventBus(Protocol):
    """The publication and subscription surface a tenant store set uses."""

    def publisher(self, tenant: str | None = None) -> EventPublisher:
        """Publish to one tenant's channel."""
        ...

    def subscribe(self, prefix: str) -> Awaitable[None]:
        """Subscribe a store set's channel as it opens."""
        ...

    def unsubscribe(self, prefix: str) -> Awaitable[None]:
        """Unsubscribe a store set's channel before it closes."""
        ...

    def stream(self, tenant: str | None) -> AbstractAsyncContextManager[AsyncIterator[str]]:
        """The bounded messages of one tenant, for its authenticated SSE stream."""
        ...

    async def close(self) -> None:
        """Close Redis and stop the listener."""
        ...


def tenant_channel(tenant: str | None, tenancy: Tenancy | None) -> str:
    """The Redis channel of a tenant's store prefix (RT-04)."""
    return f"{index_prefix(tenant, tenancy)}-entity-changes"


def _close(queue: asyncio.Queue[str | None]) -> None:
    """End one stream, dropping its buffered events when its outbound queue was full (RT-05)."""
    while not queue.empty():
        queue.get_nowait()
    with suppress(asyncio.QueueFull):
        queue.put_nowait(None)


@dataclass
class EventPublisher:
    """Publish committed entity changes for one tenant (RT-01, RT-06)."""

    redis: Redis
    tenant: str | None
    tenancy: Tenancy | None = None
    telemetry: EventTelemetry | None = None
    on_change: Callable[[str, str, Sequence[str]], Awaitable[None]] | None = None

    async def publish(self, guids: Sequence[str], operation: str) -> None:
        """Coalesce or immediately publish one committed change."""
        if self.on_change is not None:
            await self.on_change(self.tenant or "default", operation, guids)
            return
        """Publish one event; Redis failures are logged and dropped, never failing the write (RT-06)."""
        if not guids:
            return
        event = EntityChangeEvent(tenant=self.tenant or "default", guids=list(guids), operation=operation)
        try:
            receivers = await self.redis.publish(tenant_channel(self.tenant, self.tenancy), event.model_dump_json())
        except Exception:
            _telemetry_call(self.telemetry, lambda telemetry: telemetry.publication_failed(operation))
            LOGGER.exception("Publishing an entity change event failed")
            return
        receivers = receivers if isinstance(receivers, int) else 0
        _telemetry_call(self.telemetry, lambda telemetry: telemetry.published(operation))
        LOGGER.info(
            "Published entity change event",
            extra={
                "tenant": event.tenant,
                "operation": operation,
                "guids_count": len(guids),
                "receivers_count": receivers,
            },
        )


class EntityChangeEventListener:
    """Forward only entity mutations; classification, label and term callbacks publish nothing."""

    def __init__(self, publisher: EventPublisher) -> None:
        self._publisher = publisher

    async def _publish(self, entities: Sequence[AtlasEntity], operation: str) -> None:
        guids = [str(entity.guid) for entity in entities if entity.guid is not None]
        await self._publisher.publish(guids, operation)

    async def on_entities_added(
        self, entities: Sequence[AtlasEntity], *, user: str | None, importing: bool = False
    ) -> None:
        """Publish the GUIDs of entities added by a committed write."""
        del user, importing
        await self._publish(entities, "update")

    async def on_entities_updated(
        self,
        entities: Sequence[AtlasEntity],
        *,
        user: str | None,
        importing: bool = False,
        relationships: Sequence[StoredRelationship] = (),
    ) -> None:
        """Publish the GUIDs of entities updated by a committed write."""
        del user, importing, relationships
        await self._publish(entities, "update")

    async def on_entities_deleted(
        self, entities: Sequence[AtlasEntity], *, user: str | None, importing: bool = False
    ) -> None:
        """Publish the GUIDs of entities deleted by a committed write."""
        del user, importing
        await self._publish(entities, "delete")

    async def on_entities_purged(self, entities: Sequence[AtlasEntity], *, user: str | None) -> None:
        """Publish the GUIDs of entities purged by a committed write."""
        del user
        await self._publish(entities, "purge")

    async def on_classifications_added(
        self, guids: Sequence[str], classifications: Sequence[AtlasClassification], *, user: str | None
    ) -> None:
        """Ignore classification changes; they are outside the entity-change event scope."""
        del guids, classifications, user

    async def on_classifications_updated(
        self,
        guids: Sequence[str],
        classifications: Sequence[AtlasClassification],
        context: Propagations,
    ) -> None:
        """Ignore classification propagation; it publishes no entity-change event."""
        del guids, classifications, context

    async def on_classifications_deleted(
        self, guids: Sequence[str], classifications: Sequence[AtlasClassification], *, user: str | None
    ) -> None:
        """Ignore classification removal; it publishes no entity-change event."""
        del guids, classifications, user

    async def on_term_added(self, term: AtlasGlossaryTerm, guids: Sequence[str], *, user: str | None) -> None:
        """Ignore glossary term assignment; it publishes no entity-change event."""
        del term, guids, user

    async def on_term_deleted(self, term: AtlasGlossaryTerm, guids: Sequence[str], *, user: str | None) -> None:
        """Ignore glossary term removal; it publishes no entity-change event."""
        del term, guids, user

    async def on_labels_added(self, guid: str, labels: Sequence[str], *, user: str | None) -> None:
        """Ignore label changes; they are outside the entity-change event scope."""
        del guid, labels, user

    async def on_business_attributes_updated(
        self, guid: str, updated: Mapping[str, Mapping[str, Mapping[str, Any]]], *, user: str | None
    ) -> None:
        """Ignore business metadata changes; they publish no entity-change event."""
        del guid, updated, user

    async def on_labels_deleted(self, guid: str, labels: Sequence[str], *, user: str | None) -> None:
        """Ignore label removal; it publishes no entity-change event."""
        del guid, labels, user


class RedisEvents:
    """One async Redis connection and listener for every tenant of a replica."""

    def __init__(  # noqa: PLR0913 - the bus's existing Redis, queue and retry configuration plus telemetry
        self,
        redis: Redis,
        tenancy: Tenancy | None = None,
        *,
        queue_size: int = 100,
        redis_factory: Callable[[], PubSub] | None = None,
        retry_seconds: float = 1.0,
        telemetry: EventTelemetry | None = None,
        coalesce_ms: int = 0,
    ) -> None:
        self.redis = redis
        self.tenancy = tenancy
        self.queue_size = queue_size
        self.telemetry = telemetry
        self._redis_factory = redis_factory or redis.pubsub
        self._retry_seconds = retry_seconds
        self._subscribers: dict[str, set[asyncio.Queue[str | None]]] = {}
        self._channels: set[str] = set()
        self._active_channels: set[str] = set()
        self._closed = False
        self._pubsub: PubSub | None = None
        self._task: asyncio.Task[None] | None = None
        self._lock = asyncio.Lock()
        self._coalesce_ms = coalesce_ms
        self._pending: dict[str, dict[str, set[str]]] = {}
        self._flush_tasks: dict[str, asyncio.Task[None]] = {}

    def publisher(self, tenant: str | None = None) -> EventPublisher:
        """A publisher bound to the authenticated request's tenant, never to its user (RT-02)."""
        return EventPublisher(
            self.redis,
            current().tenant if tenant is None else tenant,
            self.tenancy,
            self.telemetry,
            on_change=self._coalesce if self._coalesce_ms > 0 else None,
        )

    async def _coalesce(self, tenant: str, operation: str, guids: Sequence[str]) -> None:
        """Buffer one tenant's changes and flush them after the configured interval."""
        if self._closed or not guids:
            return
        pending = self._pending.setdefault(tenant, {"update": set(), "delete": set(), "purge": set()})
        pending[operation].update(guids)
        previous = self._flush_tasks.pop(tenant, None)
        if previous is not None:
            previous.cancel()
        self._flush_tasks[tenant] = asyncio.create_task(self._flush_after(tenant))

    async def _flush_after(self, tenant: str) -> None:
        """Publish one tenant's buffered changes after the coalescing interval."""
        await asyncio.sleep(self._coalesce_ms / 1000)
        await self._flush(tenant)

    async def _flush(self, tenant: str) -> None:
        """Publish a tenant's pending changes once, preserving delete and purge semantics."""
        pending = self._pending.pop(tenant, None)
        self._flush_tasks.pop(tenant, None)
        if not pending:
            return
        publisher = EventPublisher(self.redis, tenant, self.tenancy, self.telemetry)
        for operation in ("update", "delete", "purge"):
            if pending[operation]:
                await publisher.publish(sorted(pending[operation]), operation)

    async def _flush_all(self) -> None:
        """Flush pending changes before closing Redis during server shutdown."""
        tasks = list(self._flush_tasks.values())
        for task in tasks:
            task.cancel()
        for task in tasks:
            with suppress(asyncio.CancelledError):
                await task
        for tenant in list(self._pending):
            await self._flush(tenant)

    async def subscribe(self, prefix: str) -> None:
        """Subscribe a tenant's channel as its store set opens (RT-04); Redis failures are logged and retried."""
        channel = f"{prefix}-entity-changes"
        if self._closed:
            return
        self._subscribers.setdefault(channel, set())
        self._channels.add(channel)
        try:
            async with self._lock:
                pubsub = self._pubsub or self._redis_factory()
                self._pubsub = pubsub
                await pubsub.subscribe(channel)
                self._active_channels.add(channel)
        except Exception:
            _telemetry_call(self.telemetry, lambda telemetry: telemetry.listener_failed("subscribe"))
            LOGGER.exception("Subscribing to the entity change event channel failed")
            await self._recover()
        self._ensure_listener()

    async def unsubscribe(self, prefix: str) -> None:
        """Unsubscribe a tenant's channel before its store set closes (RT-04); Redis failures are logged."""
        channel = f"{prefix}-entity-changes"
        self._subscribers.pop(channel, None)
        if channel not in self._channels:
            return
        self._channels.discard(channel)
        try:
            async with self._lock:
                if self._pubsub is not None and channel in self._active_channels:
                    await self._pubsub.unsubscribe(channel)
                self._active_channels.discard(channel)
        except Exception:
            _telemetry_call(self.telemetry, lambda telemetry: telemetry.listener_failed("unsubscribe"))
            LOGGER.exception("Unsubscribing from the entity change event channel failed")
            await self._recover()

    @asynccontextmanager
    async def stream(self, tenant: str | None) -> AsyncIterator[AsyncIterator[str]]:
        """Yield one tenant's message iterator, removing its queue when the stream closes (RT-04)."""
        channel = tenant_channel(tenant, self.tenancy)
        queue: asyncio.Queue[str | None] = asyncio.Queue(maxsize=max(1, self.queue_size))
        self._subscribers.setdefault(channel, set()).add(queue)

        async def messages() -> AsyncIterator[str]:
            while (message := await queue.get()) is not None:
                yield message

        try:
            yield messages()
        finally:
            self._subscribers.get(channel, set()).discard(queue)
            _close(queue)

    async def _listen(self) -> None:
        """Keep the Redis listener alive, resubscribing every desired channel after a failure (RT-04)."""
        failures = 0
        try:
            while not self._closed and self._channels:
                try:
                    pubsub = await self._subscribe_desired()
                    async for message in pubsub.listen():
                        failures = 0
                        self._dispatch(message)
                except asyncio.CancelledError:
                    raise
                except Exception:
                    _telemetry_call(self.telemetry, lambda telemetry: telemetry.listener_failed("listen"))
                    LOGGER.exception("The entity change event listener failed")
                else:
                    # listen() ended while channels are still desired: rebuild the subscription.
                    failures = 0
                await self._reset_pubsub()
                failures += 1
                if not self._closed:
                    _telemetry_call(self.telemetry, lambda telemetry: telemetry.listener_reconnected())
                await self._backoff(failures)
        finally:
            if self._task is asyncio.current_task():
                self._task = None

    async def _subscribe_desired(self) -> PubSub:
        """Subscribe every desired channel not yet active and return the pub/sub connection."""
        async with self._lock:
            pubsub = self._pubsub or self._redis_factory()
            self._pubsub = pubsub
            for channel in sorted(self._channels - self._active_channels):
                await pubsub.subscribe(channel)
                self._active_channels.add(channel)
            return pubsub

    async def _backoff(self, failures: int) -> None:
        """Wait before reconnecting so a failing Redis is not hammered."""
        if self._retry_seconds > 0:
            await asyncio.sleep(min(self._retry_seconds * 2 ** (failures - 1), 30.0))

    def _dispatch(self, message: Mapping[str, Any]) -> None:
        """Fan one Redis message out to the streams subscribed to its channel."""
        if message.get("type") != "message":
            return
        channel = message["channel"]
        if isinstance(channel, bytes):
            channel = channel.decode()
        data = message["data"]
        if isinstance(data, bytes):
            data = data.decode()
        operation = _message_operation(data)
        delivered = 0
        for queue in list(self._subscribers.get(channel, ())):
            try:
                queue.put_nowait(data)
            except asyncio.QueueFull:
                self._subscribers.get(channel, set()).discard(queue)
                _close(queue)
                _telemetry_call(self.telemetry, lambda telemetry: telemetry.stream_dropped())
            else:
                delivered += 1
        if delivered:
            _telemetry_call(self.telemetry, lambda telemetry: telemetry.delivered(operation, delivered))

    async def _recover(self) -> None:
        """Drop the broken pubsub and make the listener retry the desired channels."""
        await self._reset_pubsub()
        await self._stop_listener()
        self._ensure_listener()

    async def _reset_pubsub(self) -> None:
        """Close the current pubsub and forget its active channels, ignoring teardown failures."""
        async with self._lock:
            pubsub, self._pubsub = self._pubsub, None
            self._active_channels.clear()
        if pubsub is not None:
            with suppress(Exception):
                await pubsub.aclose()

    async def _stop_listener(self) -> None:
        """Cancel the listener task before replacing the pubsub."""
        task = self._task
        self._task = None
        if task is not None and not task.done():
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task

    def _ensure_listener(self) -> None:
        """Start the listener unless one is already running."""
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._listen())

    async def close(self) -> None:
        """Stop listening and close Redis, logging a Redis teardown failure."""
        self._closed = True
        await self._flush_all()
        await self._stop_listener()
        await self._reset_pubsub()
        try:
            await self.redis.aclose()
        except Exception:
            LOGGER.exception("Closing the entity change event Redis client failed")


def event_publisher(settings: ServerSettings, tenancy: Tenancy | None = None) -> EventBus | None:
    """Build the event bus when Redis is configured; otherwise events stay disabled (RT-11)."""
    if not settings.redis_url:
        return None
    kwargs: dict[str, Any] = {
        "password": None if settings.redis_password is None else settings.redis_password.get_secret_value()
    }
    if settings.redis_url.startswith("rediss://") and settings.redis_ca_file is not None:
        kwargs["ssl_ca_certs"] = str(settings.redis_ca_file)
    return RedisEvents(
        Redis.from_url(settings.redis_url, **kwargs),
        tenancy,
        queue_size=settings.events_queue_size,
        telemetry=EventTelemetry(),
        coalesce_ms=settings.events_coalesce_ms,
    )
