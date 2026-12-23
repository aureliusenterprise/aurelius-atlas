"""MCP-01, MCP-02, MCP-15, MCP-41 and MCP-42: HTTP routing, the bearer gate and discovery.

The gate is tested at the HTTP boundary it stands on (DD-888): a raw POST to ``/``
without a verified token is refused there, before any MCP message is read and before the
catalogue sees a request (MCP-02). The endpoint itself is proven by a real client session
over the in-process transport (the harness the conftest builds).
"""

from typing import Any

import httpx2 as httpx
import pytest
from aurelius_atlas_auth import KeycloakAuth
from fastapi import HTTPException


@pytest.mark.covers("aurelius_atlas_mcp.app.create_app", rules=["MCP-01", "MCP-04"])
async def test__mcp_answers_the_protocol(mcp_session: Any, token: Any) -> None:  # noqa: ANN401 - the session factory, the minter
    """``POST /`` speaks MCP: a client initialises and the sixteen tools are advertised (MCP-01, MCP-04)."""
    async with mcp_session(token()) as session:
        tools = await session.list_tools()
    names = {tool.name for tool in tools.tools}
    assert names == {
        "search_entities",
        "get_entity",
        "get_lineage",
        "search_glossary",
        "get_type",
        "list_types",
        "list_type_aliases",
        "create_type_alias",
        "rename_type_alias",
        "delete_type_alias",
        "save_entity",
        "add_classifications",
        "remove_classification",
        "delete_entity",
        "validate_entity",
        "server_status",
    }


@pytest.mark.covers("aurelius_atlas_mcp.app.create_app", rules=["MCP-01", "MCP-40"])
async def test__the_mcp_endpoint_is_the_root(app: Any, token: Any) -> None:  # noqa: ANN401 - the gate app, the minter
    """The app is headless (DD-887): ``/`` answers the streamable HTTP protocol; no UI or docs page."""
    headers = {"authorization": f"Bearer {token()}"}  # behind the gate, so a route answer is visible
    transport = httpx.ASGITransport(app=app)
    async with (
        app.inner.router.lifespan_context(app.inner),
        httpx.AsyncClient(transport=transport, base_url="http://mcp.test", headers=headers) as client,
    ):
        root = await client.post("/", json={"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        legacy = await client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        docs = await client.get("/docs")
    assert root.status_code != 404
    assert legacy.status_code == 404
    assert docs.status_code == 404


@pytest.mark.covers("aurelius_atlas_mcp.auth.BearerGate.__call__", rules=["MCP-02", "MCP-41"])
async def test__a_missing_bearer_is_refused_before_the_catalogue_sees_anything(
    app: Any,  # noqa: ANN401 - the gate app
    upstream: Any,  # noqa: ANN401 - the fake upstream
) -> None:
    """No token: the exact discovery challenge and unchanged body, before MCP or the upstream (MCP-02, MCP-41)."""
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://mcp.test") as client:
        answer = await client.post(
            "/",
            json={"jsonrpc": "2.0", "id": 1, "method": "initialize"},
            headers={"host": "untrusted.example"},
        )
    assert answer.status_code == 401
    assert answer.headers["www-authenticate"] == (
        'Bearer resource_metadata="https://mcp.test/.well-known/oauth-protected-resource"'
    )
    assert answer.json() == {"error": "unauthorized", "message": "a valid bearer token is required"}
    assert upstream.requests == []


@pytest.mark.covers("aurelius_atlas_mcp.auth.BearerGate.__call__", rules=["MCP-02", "MCP-41"])
async def test__a_bad_bearer_is_refused(
    app: Any,  # noqa: ANN401 - the gate app
    upstream: Any,  # noqa: ANN401 - the fake upstream
) -> None:
    """An invalid bearer gets the same exact challenge and body, with no upstream request."""
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://mcp.test") as client:
        answer = await client.post(
            "/",
            json={"jsonrpc": "2.0", "id": 1, "method": "initialize"},
            headers={"authorization": "Bearer not-a-token"},
        )
    assert answer.status_code == 401
    assert answer.headers["www-authenticate"] == (
        'Bearer resource_metadata="https://mcp.test/.well-known/oauth-protected-resource"'
    )
    assert answer.json() == {"error": "unauthorized", "message": "a valid bearer token is required"}
    assert upstream.requests == []


@pytest.mark.covers("aurelius_atlas_mcp.auth.BearerGate.__call__", rules=["MCP-02", "MCP-41"])
async def test__an_issuer_outage_is_503_without_a_challenge(
    app: Any,  # noqa: ANN401 - the gate app
    auth: KeycloakAuth,
    upstream: Any,  # noqa: ANN401 - the fake upstream
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An unavailable issuer remains a 503 without the discovery challenge (MCP-41)."""

    def unavailable(_token: str) -> dict:
        raise HTTPException(status_code=503, detail="Authentication service unavailable")

    monkeypatch.setattr(auth, "verify", unavailable)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://mcp.test") as client:
        answer = await client.post(
            "/",
            json={"jsonrpc": "2.0", "id": 1, "method": "initialize"},
            headers={"authorization": "Bearer not-a-token"},
        )
    assert answer.status_code == 503
    assert answer.json() == {"error": "unavailable", "message": "the issuer cannot be reached"}
    assert "www-authenticate" not in answer.headers
    assert upstream.requests == []


@pytest.mark.covers("aurelius_atlas_mcp.auth.BearerGate.__call__", rules=["MCP-02", "MCP-41"])
@pytest.mark.parametrize("headers", [{}, {"authorization": "Bearer not-a-token"}])
async def test__a_refusal_does_not_enter_the_mcp_app(
    app: Any,  # noqa: ANN401 - the gate app
    upstream: Any,  # noqa: ANN401 - the fake upstream
    monkeypatch: pytest.MonkeyPatch,
    headers: dict[str, str],
) -> None:
    """Missing and invalid bearers never reach FastMCP, so they cannot open MCP sessions (MCP-41)."""
    reached: list[Any] = []

    async def record_request(scope: Any, receive: Any, send: Any) -> None:  # noqa: ANN401 - ASGI arguments
        del receive, send
        reached.append(scope)

    monkeypatch.setattr(app, "_app", record_request)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://mcp.test") as client:
        answer = await client.post("/", json={"jsonrpc": "2.0", "id": 1, "method": "initialize"}, headers=headers)
    assert answer.status_code == 401
    assert reached == []
    assert upstream.requests == []


@pytest.mark.covers("aurelius_atlas_mcp.auth.BearerGate.__call__", rules=["MCP-02"])
async def test__a_wrong_audience_is_refused(app: Any, token: Any) -> None:  # noqa: ANN401 - the gate app, the minter
    """A token signed by the right issuer for the wrong client does not open the gate (AUX-04)."""
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://mcp.test") as client:
        answer = await client.post(
            "/",
            json={"jsonrpc": "2.0", "id": 1, "method": "initialize"},
            headers={"authorization": f"Bearer {token(azp='someone-else', audience='someone-else')}"},
        )
    assert answer.status_code == 401


@pytest.mark.covers("aurelius_atlas_mcp.app.create_app", rules=["MCP-15", "MCP-38"])
async def test__liveness_answers_200_without_a_token(app: Any) -> None:  # noqa: ANN401 - the gate app
    """The container healthcheck path answers 200 anonymously (MCP-15, MCP-38).

    200, not the aux APIs' 204: a managed edge gateway marks a non-200
    health response unhealthy (DD-962).
    """
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://mcp.test") as client:
        answer = await client.get("/liveness")
    assert answer.status_code == 200


@pytest.mark.covers("aurelius_atlas_mcp.app.create_app", rules=["MCP-01", "MCP-15", "MCP-38", "MCP-42"])
def test__create_app_builds_the_gate_over_the_mcp_app(app: Any) -> None:  # noqa: ANN401 - the gate app
    """The composition root: the gate wraps FastMCP's app beside /, /liveness and the metadata route (DD-1058)."""
    paths = {route.path for route in app.inner.routes}
    assert {"/", "/liveness", "/.well-known/oauth-protected-resource"} <= paths


@pytest.mark.covers("aurelius_atlas_mcp.app.create_app", rules=["MCP-15", "MCP-38", "MCP-42"])
@pytest.mark.parametrize(
    ("settings", "metadata_path", "resource"),
    [
        (
            "https://mcp.example.com/",
            "/.well-known/oauth-protected-resource",
            "https://mcp.example.com/",
        ),
        (
            "https://app.example.com/mcp",
            "/.well-known/oauth-protected-resource/mcp",
            "https://app.example.com/mcp",
        ),
    ],
    indirect=["settings"],
)
async def test__protected_resource_metadata_is_anonymous_and_calls_nothing(
    app: Any,  # noqa: ANN401 - the gate app
    settings: Any,  # noqa: ANN401 - the injected settings
    metadata_path: str,
    resource: str,
    auth: Any,  # noqa: ANN401 - the fake issuer verifier
    upstream: Any,  # noqa: ANN401 - the fake upstream
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Root and /mcp resources publish their exact document without verification or upstream calls (MCP-42)."""
    verifier_calls: list[str] = []

    def record_verification(token: str) -> None:
        verifier_calls.append(token)

    monkeypatch.setattr(auth, "verify", record_verification)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://mcp.test") as client:
        anonymous = await client.get(metadata_path)
        with_bearer = await client.get(metadata_path, headers={"authorization": "Bearer not-a-token"})
        liveness = await client.get("/liveness")

    for answer in (anonymous, with_bearer):
        assert answer.status_code == 200
        assert answer.headers["content-type"] == "application/json"
        assert answer.json() == {
            "resource": resource,
            "authorization_servers": [auth.base_url],
        }
    assert settings.canonical_resource == resource
    assert verifier_calls == []
    assert upstream.requests == []
    assert liveness.status_code == 200
