"""Entity changes cross replicas through Redis; a server without Redis has no event route (RT-01, RT-04, RT-11).

The two replicas and Redis belong to this compose file and are started by name. The shared dev store, Keycloak and
observability services are reused, never restarted (DD-223). The session's existing server stays Redis-disabled, so
its event path is checked directly.
"""

import asyncio
import json
import ssl
import uuid
from collections.abc import AsyncIterator, Callable, Iterator
from pathlib import Path

import httpx2 as httpx
import pytest
from cleanup import Created
from testcontainers.compose import DockerCompose

PROJECT = Path(__file__).resolve().parents[1]
EVENTS = "/api/aurelius/v1/events"
ENTITY = "/api/atlas/v2/entity"
TIMEOUT = httpx.Timeout(30.0)
STREAM_TIMEOUT = httpx.Timeout(30.0, read=None)
EVENT_SERVICES = ["events-redis", "events-replica-a", "events-replica-b"]


@pytest.fixture(scope="module")
def replicas() -> Iterator[tuple[str, str]]:
    """The two event replicas and their private Redis; only these services are stopped afterwards."""
    with DockerCompose(
        context=Path(__file__).parent,
        env_file=str(PROJECT / ".env"),
        profiles=["events"],
        services=EVENT_SERVICES,
    ) as compose:
        first = compose.get_service_port("events-replica-a", 21000)
        second = compose.get_service_port("events-replica-b", 21000)
        assert first is not None
        assert second is not None
        yield f"https://localhost:{first}", f"https://localhost:{second}"


# impact=major, likelihood=high (24.5's increment promotion: cross-replica
# fan-out is a new promise, proven only here on two live replicas)
@pytest.mark.high
@pytest.mark.asyncio(loop_scope="module")
@pytest.mark.covers(rules=["RT-01", "RT-04"])
async def test__a_write_on_one_replica_reaches_the_other_and_refusals_publish_nothing(
    replicas: tuple[str, str], user_token: Callable[[], str], reader_token: Callable[[], str], created: Created
) -> None:
    """A committed write on replica A arrives on replica B's authenticated stream; a refused write does not."""
    first, second = replicas
    context = ssl.create_default_context(cafile=PROJECT / "certs" / "ca.pem")
    headers = {"Authorization": f"Bearer {user_token()}"}
    refused_headers = {"Authorization": f"Bearer {reader_token()}"}
    async with (
        httpx.AsyncClient(
            base_url=first, verify=context, timeout=TIMEOUT, headers=headers, event_hooks={"response": [created.record]}
        ) as writer,
        httpx.AsyncClient(base_url=second, verify=context, timeout=STREAM_TIMEOUT, headers=headers) as reader,
        httpx.AsyncClient(base_url=first, verify=context, timeout=TIMEOUT, headers=refused_headers) as readonly,
    ):
        run = uuid.uuid4().hex
        body = {
            "entity": {
                "typeName": "DataSet",
                "guid": "-1",
                "attributes": {"qualifiedName": f"e2e_events_{run}", "name": run},
            }
        }
        async with reader.stream("GET", EVENTS) as stream:
            assert stream.status_code == 200
            lines = stream.aiter_lines()
            response = await writer.post(ENTITY, json=body)
            assert response.status_code == 200, response.text
            guid = response.json()["guidAssignments"]["-1"]
            async with asyncio.timeout(30):
                event = await _next_event(lines, guid)
            assert event == {"tenant": "default", "guids": [guid], "operation": "update"}
            refused = await readonly.put(f"{ENTITY}/guid/{guid}?name=name", json="refused")
            assert refused.status_code == 403
            assert not await _has_event(lines, guid, seconds=0.5)


# impact=major, likelihood=high (24.5's increment promotion: the disabled route
# is a new promise. The unit and chart suites also name RT-11, so the score
# settles lower after the increment)
@pytest.mark.high
@pytest.mark.asyncio(loop_scope="module")
@pytest.mark.covers(rules=["RT-11"])
async def test__the_event_route_is_disabled_without_redis(client: httpx.AsyncClient) -> None:
    """The existing suite's server has no Redis configuration and answers 404, not a stream."""
    response = await client.get(EVENTS)
    assert response.status_code == 404


async def _next_event(lines: AsyncIterator[str], guid: str) -> dict[str, object]:
    """Read SSE data frames until the write's GUID arrives, skipping heartbeat comments."""
    async for line in lines:
        if line.startswith("data: "):
            event = json.loads(line.removeprefix("data: "))
            if guid in event["guids"]:
                return event
    msg = "the event stream closed before the committed write arrived"
    raise AssertionError(msg)


async def _has_event(lines: AsyncIterator[str], guid: str, *, seconds: float) -> bool:
    """Whether another data frame for ``guid`` arrives within the observation window."""
    try:
        async with asyncio.timeout(seconds):
            async for line in lines:
                if line.startswith("data: ") and guid in json.loads(line.removeprefix("data: "))["guids"]:
                    return True
    except TimeoutError:
        return False
    return False
