"""The authenticated tenant event stream (RT-03, RT-05, RT-11)."""

import asyncio
import json
from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Any

import httpx2 as httpx
import pytest
import pytest_asyncio
from aurelius_atlas_server import ServerSettings, create_app
from aurelius_atlas_server import app as server_app
from aurelius_atlas_server.events import RedisEvents
from aurelius_atlas_server.tenancy import Tenancy
from aurelius_atlas_store_es.testing.fake import FakeClient
from fake_issuer import FakeIssuer
from fastapi import FastAPI
from starlette.types import Message, Scope

PATH = "/api/aurelius/v1/events"
pytestmark = pytest.mark.asyncio(loop_scope="function")


class FakeRedis:
    """The Redis surface used by the event bus, with messages injected by the test."""

    def __init__(self) -> None:
        self.messages: asyncio.Queue[dict[str, Any]] = asyncio.Queue()

    def pubsub(self) -> FakePubSub:
        """Return the fake subscription stream."""
        return FakePubSub(self.messages)

    async def aclose(self) -> None:
        """Close the fake connection."""


class FakePubSub:
    """A pub/sub stream whose messages a test can put directly."""

    def __init__(self, messages: asyncio.Queue[dict[str, Any]]) -> None:
        self.messages = messages

    async def subscribe(self, channel: str) -> None:
        """Record the channel subscription."""

    async def unsubscribe(self, channel: str) -> None:
        """Record the channel unsubscription."""

    async def listen(self) -> AsyncIterator[dict[str, Any]]:
        """Yield messages until the listener is cancelled."""
        while True:
            yield await self.messages.get()

    async def aclose(self) -> None:
        """Close the fake subscription."""


async def publish(redis: FakeRedis, channel: str, payload: dict[str, Any]) -> None:
    """Put one Redis message on the fake listener."""
    await redis.messages.put({"type": "message", "channel": channel, "data": json.dumps(payload)})


async def stream(
    app: FastAPI, token: str, *, path: str = PATH, params: dict[str, str] | None = None
) -> tuple[asyncio.Task[None], asyncio.Queue[Message], asyncio.Queue[bytes]]:
    """Start one raw ASGI GET and return its task, response messages and body chunks."""
    messages: asyncio.Queue[Message] = asyncio.Queue()
    received = asyncio.Event()
    body = asyncio.Queue[bytes]()

    async def receive() -> Message:
        await received.wait()
        return {"type": "http.disconnect"}

    async def send(message: Message) -> None:
        await messages.put(message)
        if message["type"] == "http.response.body":
            await body.put(message.get("body", b""))

    scope: Scope = {
        "type": "http",
        "asgi": {"version": "3.0", "spec_version": "2.4"},
        "http_version": "1.1",
        "method": "GET",
        "scheme": "https",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"" if params is None else "&".join(f"{key}={value}" for key, value in params.items()).encode(),
        "headers": [(b"host", b"aurelius-atlas"), (b"authorization", f"Bearer {token}".encode())],
        "client": ("test", 1234),
        "server": ("aurelius-atlas", 443),
        "root_path": "",
    }
    task = asyncio.create_task(app(scope, receive, send))
    first = await asyncio.wait_for(messages.get(), 1)
    assert first["type"] == "http.response.start"
    received.set()
    return task, messages, body


async def next_body(queue: asyncio.Queue[bytes]) -> bytes:
    """Read one non-empty response body chunk."""
    while True:
        chunk = await asyncio.wait_for(queue.get(), 1)
        if chunk:
            return chunk


async def next_event(queue: asyncio.Queue[bytes]) -> bytes:
    """Read the next SSE data frame, skipping heartbeat comments."""
    while True:
        chunk = await next_body(queue)
        if chunk.startswith(b"data: "):
            return chunk


@pytest_asyncio.fixture(loop_scope="function")
async def served(
    settings: ServerSettings,
    fake_es: FakeClient,
    record_tenants: Callable[..., Awaitable[None]],
    monkeypatch: pytest.MonkeyPatch,
) -> AsyncIterator[tuple[FastAPI, httpx.AsyncClient, RedisEvents, FakeRedis]]:
    """A started server with fake Redis, tenancy and its event route enabled."""
    _ = fake_es
    await record_tenants("acme", "globex")
    redis = FakeRedis()
    bus = RedisEvents(redis, Tenancy(tenants=frozenset({"acme", "globex"})), queue_size=2)  # type: ignore[arg-type]
    monkeypatch.setattr(server_app, "event_publisher", lambda *_args, **_kwargs: bus)
    app = create_app(
        settings.model_copy(
            update={"redis_url": "redis://redis:6379/0", "tenancy_enabled": True, "events_heartbeat_seconds": 0.01}
        )
    )
    app.state.events = bus
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="https://aurelius-atlas") as client:
            yield app, client, bus, redis


@pytest.mark.covers("aurelius_atlas_server.routes.events.events", rules=["RT-03", "RT-11"])
async def test__rt03_rt11_authentication_tenant_selection_and_disabled_path(
    served: tuple[FastAPI, httpx.AsyncClient, RedisEvents, FakeRedis],
    issuer: FakeIssuer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """RT-03 authenticates and takes the tenant from its token; RT-11 disables the path without Redis."""
    app, client, _, _ = served
    assert (await client.get(PATH)).status_code == 401
    refused = await client.get(
        PATH,
        params={"tenant": "globex"},
        headers={"Authorization": f"Bearer {issuer.token('ann', organization=['operators'])}"},
    )
    assert refused.status_code == 400

    task, _, body = await stream(app, issuer.token("ann", organization=["operators"]))
    assert (await next_body(body)) == b": heartbeat\n\n"
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task

    monkeypatch.setattr(server_app, "event_publisher", lambda *_args, **_kwargs: None)
    disabled = create_app(app.state.settings.model_copy(update={"redis_url": None, "tenancy_enabled": False}))
    async with disabled.router.lifespan_context(disabled):
        transport = httpx.ASGITransport(app=disabled)
        async with httpx.AsyncClient(transport=transport, base_url="https://aurelius-atlas") as anonymous:
            assert (await anonymous.get(PATH, headers={"Authorization": f"Bearer {issuer.token()}"})).status_code == 404


@pytest.mark.covers("aurelius_atlas_server.routes.events.events", rules=["RT-03"])
async def test__rt03_stream_receives_only_its_authenticated_tenants_events(
    served: tuple[FastAPI, httpx.AsyncClient, RedisEvents, FakeRedis],
    issuer: FakeIssuer,
) -> None:
    """RT-03 selects the channel from the authenticated tenant and accepts no selector."""
    app, _, _, redis = served
    task, _, body = await stream(app, issuer.token("ann", organization={"acme": {"groups": ["/atlas-read"]}}))
    assert (await next_body(body)) == b": heartbeat\n\n"
    await publish(
        redis,
        "aurelius-atlas-tenant-globex-entity-changes",
        {"tenant": "globex", "guids": ["other"], "operation": "update"},
    )
    await publish(
        redis,
        "aurelius-atlas-tenant-acme-entity-changes",
        {"tenant": "acme", "guids": ["g-1"], "operation": "update"},
    )
    event = await next_event(body)
    assert event.startswith(b"data: ")
    assert json.loads(event.removeprefix(b"data: "))["tenant"] == "acme"
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task


@pytest.mark.covers(
    "aurelius_atlas_server.routes.events.events", "aurelius_atlas_server.events.RedisEvents._listen", rules=["RT-05"]
)
async def test__rt05_heartbeats_and_a_full_queue_close_only_its_stream(
    served: tuple[FastAPI, httpx.AsyncClient, RedisEvents, FakeRedis],
    issuer: FakeIssuer,
) -> None:
    """RT-05 sends comments and closes a full queue without closing another stream."""
    app, _, bus, redis = served
    async with bus.stream("acme") as slow, bus.stream("globex") as healthy:
        slow_messages = slow.__aiter__()
        healthy_messages = healthy.__aiter__()
        for guid in ("g-1", "g-2", "g-3"):
            await publish(
                redis,
                "aurelius-atlas-tenant-acme-entity-changes",
                {"tenant": "acme", "guids": [guid], "operation": "update"},
            )
        with pytest.raises(StopAsyncIteration):
            await asyncio.wait_for(anext(slow_messages), 1)
        await publish(
            redis,
            "aurelius-atlas-tenant-globex-entity-changes",
            {"tenant": "globex", "guids": ["g-4"], "operation": "update"},
        )
        assert (await asyncio.wait_for(anext(healthy_messages), 1)).startswith('{"tenant"')

    task, _, body = await stream(app, issuer.token("ann", organization=["operators"]))
    assert await next_body(body) == b": heartbeat\n\n"
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
