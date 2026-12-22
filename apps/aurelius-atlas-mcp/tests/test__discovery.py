"""MCP-41..MCP-45: an MCP client finds where to sign in (RFC 9728), and the gate points at it."""

from typing import Any

import httpx2 as httpx
import pytest
from aurelius_atlas_auth import KeycloakAuth
from aurelius_atlas_mcp import McpSettings, create_app
from aurelius_atlas_mcp.discovery import challenge, metadata_document, metadata_url, resource_for

APEX = "https://atlas.example.com/mcp"
DEDICATED = "https://mcp.atlas.example.com/"
ISSUER = "http://issuer.test/realms/master"


@pytest.mark.covers("aurelius_atlas_mcp.discovery.resource_for", rules=["MCP-42"])
@pytest.mark.parametrize(
    ("host", "expected"),
    [
        ("mcp.atlas.example.com", DEDICATED),
        ("MCP.atlas.example.com:443", DEDICATED),
        ("atlas.example.com", APEX),
        ("evil.example.org", APEX),  # a forged Host selects the fallback, never itself
        (None, APEX),
        ("[::1", APEX),  # malformed
    ],
)
def test__the_resource_is_the_configured_url_of_the_requests_host(host: str | None, expected: str) -> None:
    """The Host selects among the configured URLs; anything else gets the first (DD-1061)."""
    assert resource_for((APEX, DEDICATED), host) == expected


@pytest.mark.covers("aurelius_atlas_mcp.discovery.resource_for", rules=["MCP-44"])
def test__no_configured_url_means_no_resource() -> None:
    """An install that sets no URL has no resource to answer with."""
    assert resource_for((), "atlas.example.com") is None


@pytest.mark.covers("aurelius_atlas_mcp.discovery.metadata_url", rules=["MCP-43"])
def test__the_metadata_lives_between_the_host_and_the_path() -> None:
    """RFC 9728 section 3.1: the well-known path is inserted before the resource's path."""
    assert metadata_url(APEX) == "https://atlas.example.com/.well-known/oauth-protected-resource/mcp"
    assert metadata_url(DEDICATED) == "https://mcp.atlas.example.com/.well-known/oauth-protected-resource"


@pytest.mark.covers("aurelius_atlas_mcp.discovery.metadata_document", rules=["MCP-41", "MCP-45"])
def test__the_document_names_the_resource_and_its_issuer() -> None:
    """The document carries the resource, the one issuer, the scopes and the header bearer method."""
    assert metadata_document(APEX, ISSUER) == {
        "resource": APEX,
        "authorization_servers": [ISSUER],
        "scopes_supported": ["openid", "organization"],
        "bearer_methods_supported": ["header"],
        "resource_name": "Aurelius Atlas",
    }


@pytest.mark.covers("aurelius_atlas_mcp.discovery.challenge", rules=["MCP-43", "MCP-44"])
def test__the_challenge_names_the_metadata_when_a_resource_is_configured() -> None:
    """With a resource the challenge points at its metadata and scopes; without one it stays bare."""
    assert challenge(APEX) == (
        'Bearer resource_metadata="https://atlas.example.com/.well-known/oauth-protected-resource/mcp", '
        'scope="openid organization"'
    )
    assert challenge(None) == "Bearer"


@pytest.fixture
def discovering_app(settings: McpSettings, auth: KeycloakAuth, app: Any) -> Any:  # noqa: ANN401 - the gate app
    """The app with both public URLs configured (the ``app`` fixture patches the pools first)."""
    del app  # requested for its pool patch only
    configured = McpSettings.model_validate({**settings.model_dump(), "resource_urls": [APEX, DEDICATED]})
    return create_app(settings=configured, auth=auth)


async def _get(app: Any, path: str, host: str) -> httpx.Response:  # noqa: ANN401 - the gate app
    """One anonymous request to the app, addressed to a host."""
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url=f"http://{host}") as client:
        return await client.get(path)


@pytest.mark.covers("aurelius_atlas_mcp.app.create_app", rules=["MCP-41", "MCP-42", "MCP-45"])
async def test__the_metadata_route_answers_without_a_token(discovering_app: Any) -> None:  # noqa: ANN401 - the gate app
    """The route is outside the gate and answers the document of the address the client used."""
    apex = await _get(discovering_app, "/.well-known/oauth-protected-resource", "atlas.example.com")
    dedicated = await _get(discovering_app, "/.well-known/oauth-protected-resource", "mcp.atlas.example.com")
    assert apex.status_code == 200
    assert apex.json()["resource"] == APEX
    assert apex.json()["authorization_servers"] == [ISSUER]
    assert dedicated.json()["resource"] == DEDICATED


@pytest.mark.covers("aurelius_atlas_mcp.app.create_app", rules=["MCP-44"])
async def test__the_metadata_route_is_absent_while_no_url_is_configured(app: Any) -> None:  # noqa: ANN401 - the gate app
    """An install that sets nothing serves no metadata: the client sees no authorization server."""
    answer = await _get(app, "/.well-known/oauth-protected-resource", "atlas.example.com")
    assert answer.status_code == 404


@pytest.mark.covers("aurelius_atlas_mcp.auth.BearerGate.__call__", rules=["MCP-43"])
async def test__a_refusal_points_at_the_metadata_of_the_address_used(
    discovering_app: Any,  # noqa: ANN401 - the gate app
    token: Any,  # noqa: ANN401 - the minter
) -> None:
    """A missing and a bad token both get the challenge naming the host's metadata URL."""
    transport = httpx.ASGITransport(app=discovering_app)
    async with httpx.AsyncClient(transport=transport, base_url="http://mcp.atlas.example.com") as client:
        missing = await client.post("/", json={})
        stranger = token(azp="other", audience="other")
        bad = await client.post("/", json={}, headers={"authorization": f"Bearer {stranger}"})
    expected = challenge(DEDICATED)
    assert missing.status_code == 401
    assert missing.headers["www-authenticate"] == expected
    assert bad.status_code == 401
    assert bad.headers["www-authenticate"] == expected
