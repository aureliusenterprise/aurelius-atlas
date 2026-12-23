"""MCP-53..MCP-57: the write gates read a caller's rights as the server does, tenancy on or off (21.8).

The rule cases mirror the server's tenancy tests (TEN-02, TEN-05, TEN-06), so a change to the shared rule
fails here too (DD-1065). The tool-level cases run through the real gate with the fake catalogue answering
the server's tenancy question (MCP-53, DD-1064).
"""

from typing import Any

import httpx2 as httpx
import pytest
from aurelius_atlas_mcp.auth import caller_roles, may_manage_type_aliases, may_write
from aurelius_atlas_mcp.tenancy import (
    OFF,
    TENANCY_PATH,
    TENANCY_TTL_SECONDS,
    NoTenantError,
    Tenancy,
    TenancyReader,
    parse_tenancy,
    tenant_roles,
)
from fake_upstream import FakeUpstream, call_tool
from fastmcp.exceptions import ToolError

ON = Tenancy(enabled=True, operator_organization="operators", operator_role="atlas-operator")
ON_ANSWER = {"enabled": True, "operatorOrganization": "operators", "operatorRole": "atlas-operator"}
ENTITY_BODY = {"entity": {"typeName": "m4i_dataset", "attributes": {"qualifiedName": "orders.snowflake"}}}
MUTATION = {"mutatedEntities": {"CREATE": [{"typeName": "m4i_dataset", "guid": "guid-9"}]}}


def _member(tenant: str, *groups: str, realm: list[str] | None = None) -> dict[str, Any]:
    """Claims of a member of ``tenant`` holding ``groups``, the Organization Group Membership mapper's shape."""
    claims: dict[str, Any] = {"organization": {tenant: {"groups": list(groups)}}}
    if realm is not None:
        claims["realm_access"] = {"roles": realm}
    return claims


# -- the server's answer (MCP-53) -----------------------------------------


@pytest.mark.covers("aurelius_atlas_mcp.tenancy.parse_tenancy", rules=["MCP-53"])
def test__parse_tenancy_reads_the_server_answer() -> None:
    """MCP-53: off unless ``enabled`` is true; on names the operator organization and role."""
    assert parse_tenancy({"enabled": False}) == OFF
    assert parse_tenancy(ON_ANSWER) == ON
    for malformed in ([], {}, {"enabled": "yes"}, {"enabled": True}):
        with pytest.raises(ValueError, match=r"enabled|operator"):
            parse_tenancy(malformed)


@pytest.mark.covers("aurelius_atlas_mcp.tenancy.TenancyReader.current", rules=["MCP-53"])
async def test__the_reader_asks_once_a_minute_without_a_token() -> None:
    """MCP-53: the answer is kept for a minute, and the read carries no credential."""
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=ON_ANSWER)

    now = [0.0]
    async with httpx.AsyncClient(base_url="http://catalogue.test", transport=httpx.MockTransport(handler)) as http:
        reader = TenancyReader(http, clock=lambda: now[0])
        assert await reader.current() == ON
        now[0] = TENANCY_TTL_SECONDS - 1
        assert await reader.current() == ON
        assert len(seen) == 1
        now[0] = TENANCY_TTL_SECONDS + 1
        await reader.current()
    assert len(seen) == 2
    assert seen[0].url.path == TENANCY_PATH
    assert "authorization" not in seen[0].headers


@pytest.mark.covers("aurelius_atlas_mcp.tenancy.TenancyReader.current", rules=["MCP-57"])
@pytest.mark.parametrize(
    ("answer", "message"),
    [
        (httpx.ConnectError("refused"), "ConnectError"),
        (httpx.Response(500), "answered 500"),
        (httpx.Response(200, json={"enabled": "maybe"}), "unreadable"),
    ],
)
async def test__an_unreadable_tenancy_answer_is_a_tool_error(answer: Any, message: str) -> None:  # noqa: ANN401 - a response or an error
    """MCP-57: no answer is a tool error that names the server, never a fallback to client roles."""

    def handler(request: httpx.Request) -> httpx.Response:
        del request  # every request gets the one answer
        if isinstance(answer, Exception):
            raise answer
        return answer

    async with httpx.AsyncClient(base_url="http://catalogue.test", transport=httpx.MockTransport(handler)) as http:
        with pytest.raises(ToolError, match=message):
            await TenancyReader(http).current()


# -- the rule (MCP-54..MCP-57) ---------------------------------------------


@pytest.mark.covers("aurelius_atlas_mcp.auth.caller_roles", rules=["MCP-54"])
def test__tenancy_off_reads_realm_and_client_roles() -> None:
    """MCP-54: off, the gates read roles as before, and a tenant's groups grant nothing."""
    claims = {
        "realm_access": {"roles": ["atlas-write"]},
        "resource_access": {"aurelius-atlas-server": {"roles": ["atlas-aliases"]}},
        **_member("acme", "/atlas-admin"),
    }
    assert caller_roles(claims, "aurelius-atlas-server") == {"atlas-write", "atlas-aliases"}
    assert caller_roles(claims, "aurelius-atlas-server", OFF) == {"atlas-write", "atlas-aliases"}


@pytest.mark.covers("aurelius_atlas_mcp.tenancy.tenant_roles", rules=["MCP-55"])
def test__tenancy_on_reads_the_tenant_groups_alone() -> None:
    """MCP-55: the top-level groups among the six roles grant; client roles, realm roles, others don't."""
    claims = _member("acme", "/atlas-write", "/atlas-aliases", "/stewards", "/atlas-admin/sub", "atlas-types")
    claims["resource_access"] = {"aurelius-atlas-server": {"roles": ["atlas-admin"]}}
    claims["realm_access"] = {"roles": ["atlas-classifications"]}
    assert tenant_roles(claims, ON) == {"atlas-write", "atlas-aliases"}
    assert tenant_roles({"organization": ["acme"]}, ON) == frozenset()


@pytest.mark.covers("aurelius_atlas_mcp.auth.caller_roles", rules=["MCP-55"])
@pytest.mark.covers("aurelius_atlas_mcp.auth.may_write", rules=["MCP-55"])
@pytest.mark.covers("aurelius_atlas_mcp.auth.may_manage_type_aliases", rules=["MCP-55"])
def test__the_gates_read_the_tenant_groups_when_tenancy_is_on() -> None:
    """MCP-55: a tenant writer writes, a client-role writer doesn't."""
    writer = _member("acme", "/atlas-write", "/atlas-aliases")
    client_writer = {
        "organization": {"acme": {"groups": []}},
        "resource_access": {"aurelius-atlas-server": {"roles": ["atlas-write", "atlas-aliases"]}},
    }
    assert caller_roles(writer, "aurelius-atlas-server", ON) == {"atlas-write", "atlas-aliases"}
    assert may_write(writer, "aurelius-atlas-server", "atlas-write", ON)
    assert may_manage_type_aliases(writer, "aurelius-atlas-server", "atlas-aliases", ON)
    assert not may_write(client_writer, "aurelius-atlas-server", "atlas-write", ON)
    assert not may_manage_type_aliases(client_writer, "aurelius-atlas-server", "atlas-aliases", ON)


@pytest.mark.covers("aurelius_atlas_mcp.tenancy.tenant_roles", rules=["MCP-56"])
def test__an_operator_only_reads_outside_the_operator_organization() -> None:
    """MCP-56: the operator role caps a tenant's groups at read, but not in the operator organization."""
    visiting = _member("acme", "/atlas-read", "/atlas-write", realm=["atlas-operator"])
    at_home = _member("operators", "/atlas-read", "/atlas-write", realm=["atlas-operator"])
    assert tenant_roles(visiting, ON) == {"atlas-read"}
    assert tenant_roles(at_home, ON) == {"atlas-read", "atlas-write"}


@pytest.mark.covers("aurelius_atlas_mcp.tenancy.tenant_roles", rules=["MCP-57"])
@pytest.mark.parametrize(
    ("claims", "found"),
    [({}, "no tenant"), ({"organization": []}, "no tenant"), ({"organization": ["acme", "globex"]}, "2 tenants")],
)
def test__a_token_without_one_tenant_is_refused(claims: dict[str, Any], found: str) -> None:
    """MCP-57: tenancy on, a token naming no organization or several has no rights to read."""
    with pytest.raises(NoTenantError, match=found):
        tenant_roles(claims, ON)


# -- through the tools (MCP-53, MCP-55, MCP-57) -----------------------------


@pytest.mark.covers("aurelius_atlas_mcp.tools.register_tools", rules=["MCP-55", "MCP-53"])
async def test__a_tenant_writer_saves_through_the_tool(mcp_session: Any, token: Any, upstream: FakeUpstream) -> None:  # noqa: ANN401 - the session factory
    """MCP-55: tenancy on, the tenant's ``/atlas-write`` group lets save_entity reach the catalogue."""
    upstream.answers[TENANCY_PATH] = (200, ON_ANSWER)
    upstream.answers["/api/atlas/v2/entity"] = (200, MUTATION)
    async with mcp_session(token(organization={"acme": {"groups": ["/atlas-write"]}})) as session:
        answer = await call_tool(session, "save_entity", {"entity": ENTITY_BODY})
    assert answer["mutatedEntities"]["CREATE"][0]["guid"] == "guid-9"


@pytest.mark.covers("aurelius_atlas_mcp.tools.register_tools", rules=["MCP-55", "MCP-57"])
async def test__tenancy_on_refuses_client_roles_and_tenantless_tokens(
    mcp_session: Any,  # noqa: ANN401 - the session factory
    token: Any,  # noqa: ANN401 - the token factory
    upstream: FakeUpstream,
) -> None:
    """MCP-55, MCP-57: client roles don't write in a tenant, and no tenant names the gap; the catalogue sees none."""
    upstream.answers[TENANCY_PATH] = (200, ON_ANSWER)
    client_writer = token(roles=["atlas-write", "atlas-aliases"], organization={"acme": {"groups": ["/atlas-read"]}})
    async with mcp_session(client_writer) as session:
        with pytest.raises(ToolError, match="atlas-write"):
            await call_tool(session, "save_entity", {"entity": ENTITY_BODY})
        with pytest.raises(ToolError, match="atlas-aliases"):
            await call_tool(session, "create_type_alias", {"type_name": "m4i_dataset", "alias": "Kafka Topic"})
    async with mcp_session(token(roles=["atlas-write"])) as session:
        with pytest.raises(ToolError, match="no tenant"):
            await call_tool(session, "delete_entity", {"guid": "guid-1"})
    assert upstream.catalogue_calls() == []
