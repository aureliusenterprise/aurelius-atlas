"""Entity change events published by committed REST writes and tenant Redis channels."""

import asyncio
import json
from collections.abc import AsyncIterator, Iterator
from pathlib import Path
from typing import Any

import httpx2 as httpx
import pytest
from aurelius_atlas_core.delete_type import DeleteType
from aurelius_atlas_core.entity_writer import EntityWriter
from aurelius_atlas_core.relationship_store import RelationshipStore
from aurelius_atlas_core.request_context import RequestContext, bound
from aurelius_atlas_core.testing.entity_samples import SAMPLE_TYPES
from aurelius_atlas_model.instance import AtlasEntity, AtlasEntityWithExtInfo
from aurelius_atlas_server import ServerSettings, create_app
from aurelius_atlas_server import app as server_app
from aurelius_atlas_server.events import (
    DELIVERED_EVENTS,
    DROPPED_STREAMS,
    LISTENER_FAILURES,
    LISTENER_RECONNECTS,
    PUBLICATION_FAILURES,
    PUBLISHED_EVENTS,
    EntityChangeEventListener,
    EventPublisher,
    EventTelemetry,
    RedisEvents,
    event_publisher,
    tenant_channel,
)
from aurelius_atlas_server.tenancy import Tenancy
from aurelius_atlas_store_es.testing.fake import FakeClient
from fake_issuer import FakeIssuer
from fastapi import FastAPI
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import InMemoryMetricReader, Sum
from redis.asyncio import Redis

ENTITY = "/api/atlas/v2/entity"
TYPEDEFS = "/api/atlas/v2/types/typedefs"


class FakeRedis:
    """The async Redis surface used by the event bus."""

    def __init__(self) -> None:
        self.published: list[tuple[str, str]] = []
        self.messages: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
        self.fail = False
        self.subscribe_fail = False
        self.unsubscribe_fail = False
        self.listener_failures: list[str] = []
        self.pubsubs: list[FakePubSub] = []

    async def publish(self, channel: str, message: str) -> int:
        """Record a publication, or fail when the test simulates Redis down."""
        if self.fail:
            message = "Redis unavailable"
            raise ConnectionError(message)
        self.published.append((channel, message))
        return 0

    def pubsub(self) -> FakePubSub:
        """Return the fake subscription stream."""
        pubsub = FakePubSub(
            self.messages,
            subscribe_fail=self.subscribe_fail,
            unsubscribe_fail=self.unsubscribe_fail,
            failures=self.listener_failures,
        )
        self.pubsubs.append(pubsub)
        return pubsub

    async def aclose(self) -> None:
        """Close the fake connection."""


class FakePubSub:
    """A pub/sub stream whose messages a test can put directly."""

    def __init__(
        self,
        messages: asyncio.Queue[dict[str, Any]],
        *,
        subscribe_fail: bool = False,
        unsubscribe_fail: bool = False,
        failures: list[str] | None = None,
    ) -> None:
        self.messages = messages
        self.channels: set[str] = set()
        self.closed = False
        self.subscribe_fail = subscribe_fail
        self.unsubscribe_fail = unsubscribe_fail
        self.failures = failures if failures is not None else []
        self.listen_fail = False

    async def subscribe(self, channel: str) -> None:
        """Record the channel subscription after Redis's subscription handshake yields."""
        await asyncio.sleep(0)
        if self.subscribe_fail:
            self.failures.append("subscribe")
            msg = "Redis unavailable"
            raise ConnectionError(msg)
        self.channels.add(channel)

    async def unsubscribe(self, channel: str) -> None:
        """Record a channel unsubscription."""
        if self.unsubscribe_fail:
            self.failures.append("unsubscribe")
            msg = "Redis unavailable"
            raise ConnectionError(msg)
        self.channels.discard(channel)

    async def listen(self) -> AsyncIterator[dict[str, Any]]:
        """Yield messages while subscribed, as redis-py does after a subscription."""
        if not self.channels:
            return
        if self.listen_fail:
            self.listen_fail = False
            self.failures.append("listen")
            msg = "Redis unavailable"
            raise ConnectionError(msg)
        while True:
            yield await self.messages.get()

    async def aclose(self) -> None:
        """Close the fake subscription."""
        self.closed = True


@pytest.fixture
def redis() -> FakeRedis:
    """A fake Redis connection."""
    return FakeRedis()


@pytest.fixture
def events(redis: FakeRedis) -> RedisEvents:
    """An event bus over fake Redis."""
    return RedisEvents(redis)  # type: ignore[arg-type]


@pytest.fixture
def telemetry() -> Iterator[tuple[EventTelemetry, InMemoryMetricReader, MeterProvider]]:
    """Event telemetry with an isolated in-memory meter provider."""
    reader = InMemoryMetricReader()
    provider = MeterProvider(metric_readers=[reader])
    try:
        yield EventTelemetry(provider.get_meter("test")), reader, provider
    finally:
        provider.shutdown()


def _metrics(reader: InMemoryMetricReader) -> dict[str, list[tuple[dict[str, object], int | float]]]:
    """Read counter points without touching the OTel global provider."""
    data = reader.get_metrics_data()
    if data is None:
        return {}
    collected: dict[str, list[tuple[dict[str, object], int | float]]] = {}
    for resource in data.resource_metrics:
        for scope in resource.scope_metrics:
            for metric in scope.metrics:
                if isinstance(metric.data, Sum):
                    collected[metric.name] = [
                        (dict(point.attributes or {}), point.value) for point in metric.data.data_points
                    ]
    return collected


@pytest.mark.covers("aurelius_atlas_server.events.RedisEvents._coalesce", rules=["RT-01", "RT-02"])
async def test__coalescing_merges_updates_and_flushes_delete_and_purge(redis: FakeRedis) -> None:
    """Updates within the interval merge unique GUIDs; delete and purge remain distinct (RT-01, RT-02)."""
    bus = RedisEvents(redis, coalesce_ms=20)  # type: ignore[arg-type]
    await bus.publisher("acme").publish(["g-1"], "update")
    await bus.publisher("acme").publish(["g-2", "g-1"], "update")
    await bus.publisher("acme").publish(["g-3"], "delete")
    await bus.publisher("acme").publish(["g-4"], "purge")
    await asyncio.sleep(0.04)

    assert len(redis.published) == 3
    events = [json.loads(message) for _, message in redis.published]
    assert events[0] == {"tenant": "acme", "guids": ["g-1", "g-2"], "operation": "update"}
    assert events[1] == {"tenant": "acme", "guids": ["g-3"], "operation": "delete"}
    assert events[2] == {"tenant": "acme", "guids": ["g-4"], "operation": "purge"}
    await bus.close()


@pytest.mark.covers("aurelius_atlas_server.events.RedisEvents._flush_all", rules=["RT-01", "RT-06"])
async def test__coalescing_flushes_pending_events_on_shutdown(redis: FakeRedis) -> None:
    """Shutdown publishes pending changes without waiting for the interval (RT-01, RT-06)."""
    bus = RedisEvents(redis, coalesce_ms=1000)  # type: ignore[arg-type]
    await bus.publisher("acme").publish(["g-1"], "update")
    await bus.close()

    assert json.loads(redis.published[0][1]) == {"tenant": "acme", "guids": ["g-1"], "operation": "update"}


@pytest.mark.covers("aurelius_atlas_server.events.tenant_channel", rules=["RT-04"])
def test__tenant_channels_follow_store_prefixes() -> None:
    """The default and each tenant have their own channel (RT-04)."""
    tenancy = Tenancy(tenants=frozenset({"acme"}))
    assert tenant_channel(None, tenancy) == "aurelius-atlas-entity-changes"
    assert tenant_channel("operators", tenancy) == "aurelius-atlas-entity-changes"
    assert tenant_channel("acme", tenancy) == "aurelius-atlas-tenant-acme-entity-changes"


@pytest.mark.covers("aurelius_atlas_server.events.EventPublisher.publish", rules=["RT-02"])
async def test__event_payload_has_only_tenant_guids_and_operation(redis: FakeRedis) -> None:
    """No entity body, audit detail or user identity reaches Redis (RT-02)."""
    publisher = EventPublisher(redis=redis, tenant="acme")  # type: ignore[arg-type]
    entity = AtlasEntity.model_validate({"guid": "g-1", "attributes": {"secret": "value"}})

    await EntityChangeEventListener(publisher).on_entities_added([entity], user="alice")

    payload = json.loads(redis.published[0][1])
    assert payload == {"tenant": "acme", "guids": ["g-1"], "operation": "update"}
    assert "secret" not in json.dumps(payload)
    assert "alice" not in json.dumps(payload)


@pytest.mark.covers("aurelius_atlas_server.events.EventPublisher.publish", rules=["RT-01", "RT-02", "RT-06"])
async def test__publisher_writes_one_minimal_event_and_drops_failures(
    redis: FakeRedis, caplog: pytest.LogCaptureFixture
) -> None:
    """A committed mutation publishes one event; Redis failure is logged and dropped (RT-01, RT-06)."""
    publisher = EventPublisher(redis, "acme")  # type: ignore[arg-type]
    await publisher.publish(["g-1", "g-2"], "update")
    channel, message = redis.published[0]
    assert channel == "aurelius-atlas-entity-changes"
    assert json.loads(message) == {"tenant": "acme", "guids": ["g-1", "g-2"], "operation": "update"}

    redis.fail = True
    with caplog.at_level("ERROR"):
        await publisher.publish(["g-1"], "delete")
    assert "Publishing an entity change event failed" in caplog.text


@pytest.mark.covers(
    "aurelius_atlas_server.events.EventPublisher.publish",
    "aurelius_atlas_server.events.EventTelemetry.published",
    rules=["EVT-01", "EVT-02"],
)
async def test__publication_log_has_metadata_only_and_fixed_metric_labels(
    redis: FakeRedis,
    telemetry: tuple[EventTelemetry, InMemoryMetricReader, MeterProvider],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A successful publication logs only metadata and exports one fixed-label counter (EVT-01, EVT-02)."""
    recorder, reader, _ = telemetry
    publisher = EventPublisher(redis, "acme", telemetry=recorder)  # type: ignore[arg-type]

    with caplog.at_level("INFO", logger="aurelius-atlas-server"):
        await publisher.publish(["g-1", "g-2"], "update")

    [record] = [record for record in caplog.records if record.message == "Published entity change event"]
    assert record.levelno == 20
    fields = vars(record)
    assert fields["tenant"] == "acme"
    assert fields["operation"] == "update"
    assert fields["guids_count"] == 2
    assert fields["receivers_count"] == 0
    assert not {"guids", "user", "channel", "url", "password"} & set(fields)
    assert "g-1" not in caplog.text
    assert "alice" not in caplog.text

    points = _metrics(reader)[PUBLISHED_EVENTS]
    assert points == [({"operation": "update"}, 1)]
    assert all(set(attributes) <= {"operation"} for attributes, _ in points)


@pytest.mark.covers(
    "aurelius_atlas_server.events.EventPublisher.publish",
    "aurelius_atlas_server.events.EventTelemetry.publication_failed",
    rules=["EVT-02", "EVT-06"],
)
async def test__publication_failure_is_counted_without_failing_the_write(
    redis: FakeRedis, telemetry: tuple[EventTelemetry, InMemoryMetricReader, MeterProvider]
) -> None:
    """A Redis publication failure increments its counter and remains non-fatal (EVT-02, EVT-06)."""
    recorder, reader, _ = telemetry
    redis.fail = True
    publisher = EventPublisher(redis, "acme", telemetry=recorder)  # type: ignore[arg-type]

    await publisher.publish(["g-1"], "delete")

    assert _metrics(reader)[PUBLICATION_FAILURES] == [({"operation": "delete"}, 1)]


@pytest.mark.covers(
    "aurelius_atlas_server.events.EventTelemetry.delivered",
    "aurelius_atlas_server.events.EventTelemetry.stream_dropped",
    rules=["EVT-02"],
)
async def test__delivery_and_dropped_stream_metrics_do_not_use_private_labels(
    redis: FakeRedis, telemetry: tuple[EventTelemetry, InMemoryMetricReader, MeterProvider]
) -> None:
    """Delivery and queue loss are aggregate counters with no tenant, GUID, or channel labels (EVT-02)."""
    recorder, reader, _ = telemetry
    bus = RedisEvents(redis, queue_size=1, telemetry=recorder)  # type: ignore[arg-type]
    await bus.subscribe("aurelius-atlas")
    async with bus.stream(None):
        await asyncio.sleep(0)
        event = json.dumps({"tenant": "default", "guids": ["private-guid"], "operation": "update"})
        message = {"type": "message", "channel": "aurelius-atlas-entity-changes", "data": event}
        bus._dispatch(message)  # noqa: SLF001  # dispatch the messages without listener scheduling
        bus._dispatch(message)  # noqa: SLF001

    await bus.close()
    metrics = _metrics(reader)
    assert metrics[DELIVERED_EVENTS] == [({"operation": "update"}, 1)]
    assert metrics[DROPPED_STREAMS] == [({}, 1)]
    assert all(set(attributes) <= {"operation"} for values in metrics.values() for attributes, _ in values)


@pytest.mark.covers(
    "aurelius_atlas_server.events.RedisEvents._listen",
    "aurelius_atlas_server.events.EventTelemetry.listener_failed",
    "aurelius_atlas_server.events.EventTelemetry.listener_reconnected",
    rules=["EVT-02"],
)
async def test__listener_failure_and_reconnect_are_counted(
    redis: FakeRedis, telemetry: tuple[EventTelemetry, InMemoryMetricReader, MeterProvider]
) -> None:
    """A listener failure and its reconnect increment fixed operational counters (EVT-02)."""
    recorder, reader, _ = telemetry
    bus = RedisEvents(redis, retry_seconds=0.01, telemetry=recorder)  # type: ignore[arg-type]
    await bus.subscribe("aurelius-atlas")
    redis.pubsubs[-1].listen_fail = True
    await asyncio.sleep(0.05)

    metrics = _metrics(reader)
    assert metrics[LISTENER_FAILURES] == [({"operation": "listen"}, 1)]
    assert metrics[LISTENER_RECONNECTS] == [({}, 1)]
    await bus.close()


@pytest.mark.covers(
    "aurelius_atlas_server.events.EventTelemetry._record",
    "aurelius_atlas_server.events.EventPublisher.publish",
    rules=["EVT-06"],
)
async def test__telemetry_failures_do_not_change_publication(redis: FakeRedis) -> None:
    """A failing metric recorder cannot turn a successful Redis publication into a failed write (EVT-06)."""

    class BrokenTelemetry:
        def published(self, _operation: str) -> None:
            msg = "telemetry unavailable"
            raise RuntimeError(msg)

    publisher = EventPublisher(redis, "acme", telemetry=BrokenTelemetry())  # type: ignore[arg-type]  # failure seam

    await publisher.publish(["g-1"], "update")

    assert len(redis.published) == 1


@pytest.mark.covers("aurelius_atlas_server.events.RedisEvents._listen", rules=["RT-04"])
async def test__listener_fans_messages_out_to_each_tenant_stream(events: RedisEvents, redis: FakeRedis) -> None:
    """Every subscriber of a tenant channel receives its message (RT-04)."""
    await events.subscribe("aurelius-atlas")
    async with events.stream(None) as first, events.stream(None) as second:
        received = [asyncio.ensure_future(anext(first)), asyncio.ensure_future(anext(second))]
        await redis.messages.put({"type": "message", "channel": b"aurelius-atlas-entity-changes", "data": b"event"})
        assert await asyncio.wait_for(asyncio.gather(*received), 1) == ["event", "event"]
    await events.close()


@pytest.mark.covers("aurelius_atlas_server.events.RedisEvents.subscribe", rules=["RT-04", "RT-06"])
async def test__subscribe_failure_is_logged_and_does_not_block_writes(
    redis: FakeRedis, caplog: pytest.LogCaptureFixture
) -> None:
    """A subscribe failure is logged, leaves the store set open, and does not break the request path (RT-06)."""
    redis.subscribe_fail = True
    bus = RedisEvents(redis, retry_seconds=0.01)  # type: ignore[arg-type]

    with caplog.at_level("ERROR"):
        await bus.subscribe("aurelius-atlas")

    assert "Subscribing to the entity change event channel failed" in caplog.text
    await bus.close()


@pytest.mark.covers("aurelius_atlas_server.events.RedisEvents.unsubscribe", rules=["RT-04", "RT-06"])
async def test__unsubscribe_failure_is_logged_and_does_not_block_closing_store_set(
    redis: FakeRedis, caplog: pytest.LogCaptureFixture
) -> None:
    """An unsubscribe failure is logged and never escapes the store-set close hook (RT-06)."""
    bus = RedisEvents(redis, retry_seconds=0.01)  # type: ignore[arg-type]
    await bus.subscribe("aurelius-atlas")
    redis.pubsubs[-1].unsubscribe_fail = True

    with caplog.at_level("ERROR"):
        await bus.unsubscribe("aurelius-atlas")

    assert "Unsubscribing from the entity change event channel failed" in caplog.text
    await bus.close()


@pytest.mark.covers("aurelius_atlas_server.events.RedisEvents._listen", rules=["RT-04"])
async def test__listener_recovers_after_redis_failure(redis: FakeRedis) -> None:
    """After a Redis listener failure the listener reconnects and receives later messages (RT-04)."""
    bus = RedisEvents(redis, retry_seconds=0.01)  # type: ignore[arg-type]
    await bus.subscribe("aurelius-atlas")
    original = redis.pubsubs[-1]
    original.listen_fail = True
    await asyncio.sleep(0.05)

    replacement = redis.pubsubs[-1]
    async with bus.stream(None) as messages:
        await redis.messages.put({"type": "message", "channel": b"aurelius-atlas-entity-changes", "data": b"recovered"})
        assert await asyncio.wait_for(anext(messages), 1) == "recovered"
    assert replacement is not original
    assert original.closed
    await bus.close()


@pytest.fixture
async def served(
    settings: ServerSettings,
    redis: FakeRedis,
    monkeypatch: pytest.MonkeyPatch,
    issuer: FakeIssuer,
    fake_es: FakeClient,
) -> AsyncIterator[tuple[FastAPI, httpx.AsyncClient, RedisEvents]]:
    """A server with the event bus wired to fake Redis and the standard fake store."""
    _ = fake_es
    bus = RedisEvents(redis)  # type: ignore[arg-type]
    monkeypatch.setattr(server_app, "event_publisher", lambda *_args, **_kwargs: bus)
    app = create_app(settings.model_copy(update={"redis_url": "redis://redis:6379/0", "delete_type_override": True}))
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport,
            base_url="https://aurelius-atlas",
            headers={"Authorization": f"Bearer {issuer.token()}"},
        ) as client:
            created = await client.post(TYPEDEFS, json=SAMPLE_TYPES)
            assert created.status_code == 200
            yield app, client, bus


@pytest.mark.covers(
    "aurelius_atlas_server.services.notifier",
    "aurelius_atlas_server.events.EntityChangeEventListener.on_entities_added",
    rules=["RT-01", "RT-02", "RT-06", "RT-10"],
)
async def test__committed_rest_writes_publish_and_direct_writes_do_not(
    served: tuple[FastAPI, httpx.AsyncClient, RedisEvents], redis: FakeRedis
) -> None:
    """REST commits publish; refused and direct store writes publish nothing (RT-01, RT-10)."""
    app, client, _ = served
    created = await client.post(
        ENTITY,
        json={
            "entity": {
                "typeName": "s_database",
                "guid": "-1",
                "attributes": {"qualifiedName": "db@cl"},
            }
        },
    )
    assert created.status_code == 200
    guid = created.json()["guidAssignments"]["-1"]
    assert len(redis.published) == 1
    assert json.loads(redis.published[0][1]) == {"tenant": "default", "guids": [guid], "operation": "update"}

    updated = await client.put(f"{ENTITY}/guid/{guid}?name=name", json="orders")
    assert updated.status_code == 200
    assert len(redis.published) == 2
    assert json.loads(redis.published[-1][1]) == {"tenant": "default", "guids": [guid], "operation": "update"}

    refused = await client.post(ENTITY, json={})
    assert refused.status_code == 400
    assert len(redis.published) == 2

    await EntityWriter(app.state.entity_store).create_or_update(
        AtlasEntityWithExtInfo.model_validate(
            {
                "entity": {
                    "typeName": "s_database",
                    "guid": "-2",
                    "attributes": {"qualifiedName": "direct@cl"},
                }
            }
        )
    )
    assert len(redis.published) == 2

    deleted = await client.delete(f"{ENTITY}/guid/{guid}")
    assert deleted.status_code == 200
    assert json.loads(redis.published[-1][1])["operation"] == "delete"
    purged = await client.put("/api/atlas/admin/purge", json=[guid])
    assert purged.status_code == 200
    assert json.loads(redis.published[-1][1])["operation"] == "purge"


@pytest.mark.covers("aurelius_atlas_server.services.notifier", rules=["RCI-01", "RCI-06"])
async def test__relationship_writes_publish_one_update_for_both_ends(
    served: tuple[FastAPI, httpx.AsyncClient, RedisEvents], redis: FakeRedis
) -> None:
    """A relationship write publishes both GUIDs once; a direct store write publishes nothing (RCI-01, RCI-06)."""
    app, client, _ = served
    await client.put(TYPEDEFS, json=SAMPLE_TYPES)
    table = await client.post(
        ENTITY,
        json={
            "entity": {
                "typeName": "s_table",
                "guid": "-1",
                "attributes": {"qualifiedName": "t@cl"},
            }
        },
    )
    database = await client.post(
        ENTITY,
        json={
            "entity": {
                "typeName": "s_database",
                "guid": "-2",
                "attributes": {"qualifiedName": "d@cl"},
            }
        },
    )
    assert table.status_code == database.status_code == 200
    guids = {"-1": table.json()["guidAssignments"]["-1"], "-2": database.json()["guidAssignments"]["-2"]}
    redis.published.clear()

    response = await client.post(
        "/api/atlas/v2/relationship",
        json={
            "typeName": "s_table_home",
            "end1": {"guid": guids["-1"]},
            "end2": {"guid": guids["-2"]},
        },
    )
    assert response.status_code == 200
    assert len(redis.published) == 1
    assert json.loads(redis.published[0][1]) == {
        "tenant": "default",
        "guids": [guids["-1"], guids["-2"]],
        "operation": "update",
    }

    relationships = RelationshipStore(app.state.entity_store)
    relationship = await relationships.get_by_id(response.json()["guid"])
    await relationships.delete_by_id(str(relationship.guid), DeleteType.HARD)
    assert len(redis.published) == 1


@pytest.mark.covers("aurelius_atlas_server.services.notifier", rules=["RCI-01", "RCI-03"])
async def test__entity_deletion_publishes_survivor_update_and_deleted_entity_delete(
    served: tuple[FastAPI, httpx.AsyncClient, RedisEvents], redis: FakeRedis
) -> None:
    """Entity deletion publishes one update for the survivor and one delete for the deleted end."""
    _, client, _ = served
    await client.put(TYPEDEFS, json=SAMPLE_TYPES)
    table = await client.post(
        ENTITY,
        json={"entity": {"typeName": "s_table", "guid": "-1", "attributes": {"qualifiedName": "t@cl"}}},
    )
    database = await client.post(
        ENTITY,
        json={"entity": {"typeName": "s_database", "guid": "-2", "attributes": {"qualifiedName": "d@cl"}}},
    )
    guids = [table.json()["guidAssignments"]["-1"], database.json()["guidAssignments"]["-2"]]
    response = await client.post(
        "/api/atlas/v2/relationship",
        json={
            "typeName": "s_table_home",
            "end1": {"guid": guids[0]},
            "end2": {"guid": guids[1]},
        },
    )
    assert response.status_code == 200
    redis.published.clear()

    deleted = await client.delete(f"{ENTITY}/guid/{guids[0]}", params={"deleteType": "hard"})

    assert deleted.status_code == 200
    assert [json.loads(message)["operation"] for _, message in redis.published] == ["update", "delete"]
    assert json.loads(redis.published[0][1])["guids"] == [guids[1]]
    assert json.loads(redis.published[1][1])["guids"] == [guids[0]]


@pytest.mark.covers("aurelius_atlas_server.events.EventPublisher.publish", rules=["RT-06"])
async def test__redis_failure_does_not_fail_rest_write(
    settings: ServerSettings,
    redis: FakeRedis,
    monkeypatch: pytest.MonkeyPatch,
    issuer: FakeIssuer,
    fake_es: FakeClient,
) -> None:
    """A publishing failure leaves the committed write response and audit unchanged (RT-06)."""
    _ = fake_es
    redis.fail = True
    bus = RedisEvents(redis)  # type: ignore[arg-type]
    monkeypatch.setattr(server_app, "event_publisher", lambda *_args, **_kwargs: bus)
    app = create_app(settings.model_copy(update={"redis_url": "redis://redis:6379/0"}))
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport,
            base_url="https://aurelius-atlas",
            headers={"Authorization": f"Bearer {issuer.token()}"},
        ) as client:
            await client.post(TYPEDEFS, json=SAMPLE_TYPES)
            response = await client.post(
                ENTITY,
                json={"entity": {"typeName": "s_database", "guid": "-1", "attributes": {"qualifiedName": "db@cl"}}},
            )
            assert response.status_code == 200
            guid = response.json()["guidAssignments"]["-1"]
            audits = await client.get(f"{ENTITY}/{guid}/audit")
            assert audits.status_code == 200, audits.text
            assert audits.json()[0]["action"] == "ENTITY_CREATE"
    await bus.close()


@pytest.mark.covers("aurelius_atlas_server.events.event_publisher", rules=["RT-11"])
def test__event_publisher_wires_password_ca_and_queue_size(
    settings: ServerSettings, ca_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Redis receives the configured password, TLS CA and stream queue size."""
    calls: list[tuple[str, dict[str, Any]]] = []

    def from_url(url: str, **kwargs: object) -> Redis:
        calls.append((url, kwargs))
        return Redis()

    monkeypatch.setattr("aurelius_atlas_server.events.Redis.from_url", from_url)
    configured = settings.model_copy(
        update={
            "redis_url": "rediss://redis:6379/0",
            "redis_password": "redis-secret",
            "redis_ca_file": ca_file,
            "events_queue_size": 25,
        }
    )
    configured = ServerSettings.model_validate(configured.model_dump())

    bus = event_publisher(configured)

    assert isinstance(bus, RedisEvents)
    assert bus.queue_size == 25
    assert calls == [
        (
            "rediss://redis:6379/0",
            {"password": "redis-secret", "ssl_ca_certs": str(ca_file)},
        )
    ]


@pytest.mark.covers("aurelius_atlas_server.events.event_publisher", rules=["RT-11"])
def test__event_publisher_passes_no_ca_for_plain_redis(
    settings: ServerSettings, ca_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A plain redis URL never receives the TLS-only CA argument."""
    calls: list[tuple[str, dict[str, Any]]] = []

    def from_url(url: str, **kwargs: object) -> Redis:
        calls.append((url, kwargs))
        return Redis()

    monkeypatch.setattr("aurelius_atlas_server.events.Redis.from_url", from_url)
    configured = settings.model_copy(
        update={"redis_url": "redis://redis:6379/0", "redis_password": "redis-secret", "redis_ca_file": ca_file}
    )
    bus = event_publisher(ServerSettings.model_validate(configured.model_dump()))

    assert bus is not None
    assert calls == [("redis://redis:6379/0", {"password": "redis-secret"})]


@pytest.mark.covers("aurelius_atlas_server.events.event_publisher", rules=["RT-11"])
def test__event_publisher_stays_disabled_without_redis(settings: ServerSettings) -> None:
    """No Redis URL means no event bus (RT-11)."""
    assert event_publisher(settings.model_copy(update={"redis_url": None})) is None
    assert event_publisher(settings.model_copy(update={"redis_url": ""})) is None


@pytest.mark.covers("aurelius_atlas_server.events.RedisEvents.publisher", rules=["RT-02", "RT-04"])
async def test__publisher_uses_the_authenticated_tenant(redis: FakeRedis) -> None:
    """The request tenant selects the channel; the user name is not part of the event."""
    bus = RedisEvents(redis)  # type: ignore[arg-type]
    tenancy = Tenancy(tenants=frozenset({"acme"}))
    bus.tenancy = tenancy
    with bound(RequestContext(user="alice", tenant="acme")):
        await bus.publisher().publish(["g-1"], "update")
    channel, message = redis.published[0]
    assert channel == "aurelius-atlas-tenant-acme-entity-changes"
    assert json.loads(message)["tenant"] == "acme"
