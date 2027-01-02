"""Authenticated, tenant-scoped entity-change streams (RT-03, RT-05, RT-11)."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import suppress

from aurelius_atlas_model.errors import AtlasError, AtlasErrorCode
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse

from aurelius_atlas_server.deps import Settings
from aurelius_atlas_server.events import EventBus

EVENTS = APIRouter(prefix="/api/aurelius/v1")
PATH = "/api/aurelius/v1/events"


async def events(request: Request, settings: Settings) -> StreamingResponse:
    """Stream invalidations for the authenticated tenant, without replay or a tenant selector (RT-03, RT-05)."""
    # RT-03 takes the tenant only from the authenticated request. A selector such as
    # ?tenant=globex must not choose another channel, so every query parameter is refused.
    if request.query_params:
        raise AtlasError(AtlasErrorCode.BAD_REQUEST, "The event stream accepts no query parameters")
    bus: EventBus | None = request.app.state.events
    if bus is None:
        raise HTTPException(status_code=404)
    tenant = getattr(request.state, "tenant", None)

    async def body() -> AsyncIterator[str]:
        async with bus.stream(tenant) as messages:
            iterator = messages.__aiter__()
            pending = asyncio.ensure_future(anext(iterator))
            try:
                while True:
                    done, _ = await asyncio.wait(
                        {pending}, timeout=settings.events_heartbeat_seconds, return_when=asyncio.FIRST_COMPLETED
                    )
                    if not done:
                        yield ": heartbeat\n\n"
                        continue
                    try:
                        message = pending.result()
                    except StopAsyncIteration:
                        return
                    pending = asyncio.ensure_future(anext(iterator))
                    yield f"data: {message}\n\n"
            finally:
                pending.cancel()
                with suppress(asyncio.CancelledError, StopAsyncIteration):
                    await pending

    return StreamingResponse(body(), media_type="text/event-stream")


EVENTS.add_api_route("/events", events, methods=["GET"], include_in_schema=False)
