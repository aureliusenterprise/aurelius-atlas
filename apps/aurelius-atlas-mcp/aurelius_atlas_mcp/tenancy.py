"""Whether the catalogue serves tenants, as the server answers it, and a caller's rights in their tenant (21.8).

With tenancy on, the server reads a caller's rights from the tenant's groups in the token's organization claim,
and client roles count for nothing (TEN-05). The write gates must read rights the same way, or they refuse what
the server allows. The switch is the server's: the app reads ``GET /api/aurelius/v1/tenancy``, the answer the
webapp reads before it signs in (TNW-01), and keeps it for a minute (MCP-53, DD-1064).

The rule mirrors the server's ``tenancy.py`` (TEN-02, TEN-05, TEN-06, DD-1065); the server still decides every
call the gate lets through.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

import anyio
import httpx2 as httpx
from fastmcp.exceptions import ToolError

from aurelius_atlas_mcp.relay import upstream_tool_error

TENANCY_PATH = "/api/aurelius/v1/tenancy"
"""The server's tenancy answer, which needs no user (TNW-01)."""

TENANCY_TTL_SECONDS = 60.0
"""How long the answer is kept: tenancy changes only with a redeploy (MCP-53)."""

ORGANIZATION_CLAIM = "organization"
"""The claim that names the caller's tenant and its groups (DD-581)."""

TENANT_ROLES = frozenset(
    {"atlas-read", "atlas-write", "atlas-types", "atlas-admin", "atlas-classifications", "atlas-aliases"}
)
"""The six roles a tenant's groups grant, the server's own set (TEN-05)."""

READ_ROLE = "atlas-read"
"""All an operator holds outside the operator organization (TEN-06)."""


@dataclass(frozen=True)
class Tenancy:
    """The server's tenancy answer: whether it is on, and what marks an operator."""

    enabled: bool
    operator_organization: str | None = None
    operator_role: str | None = None


OFF = Tenancy(enabled=False)


class NoTenantError(ToolError):
    """The token names no tenant, or several, while tenancy is on (MCP-57)."""


class TenancyReader:
    """Reads the server's tenancy answer, at most once per :data:`TENANCY_TTL_SECONDS` (MCP-53).

    :param http: the app's pool to the catalogue server
    :param clock: the monotonic clock, injectable for tests
    """

    def __init__(self, http: httpx.AsyncClient, *, clock: Callable[[], float] = time.monotonic) -> None:
        self._http = http
        self._clock = clock
        self._lock = anyio.Lock()
        self._answer: Tenancy | None = None
        self._expires = 0.0

    async def current(self) -> Tenancy:
        """The server's tenancy answer, read again when the kept one is a minute old.

        :raises ToolError: naming the server when it cannot answer (MCP-57, MCP-14)
        """
        async with self._lock:
            if self._answer is not None and self._clock() < self._expires:
                return self._answer
            try:
                response = await self._http.get(TENANCY_PATH)
                response.raise_for_status()
                self._answer = parse_tenancy(response.json())
            except (httpx.RequestError, httpx.HTTPStatusError, ValueError) as error:
                raise _tenancy_error(error) from error
            self._expires = self._clock() + TENANCY_TTL_SECONDS
            return self._answer


def _tenancy_error(error: Exception) -> ToolError:
    """The tool error for an unreadable tenancy answer: a transport failure as MCP-14 words it, else the status."""
    if isinstance(error, httpx.RequestError):
        return upstream_tool_error(error)
    if isinstance(error, httpx.HTTPStatusError):
        return ToolError(f"the catalogue answered {error.response.status_code} for its tenancy setting")
    return ToolError(f"the catalogue's tenancy answer is unreadable: {error}")


def parse_tenancy(value: object) -> Tenancy:
    """The server's answer as a :class:`Tenancy` (TNW-01): off unless ``enabled`` is true.

    :raises ValueError: when the answer is not the server's shape
    """
    if not isinstance(value, dict) or not isinstance(value.get("enabled"), bool):
        msg = 'expected {"enabled": boolean}'
        raise ValueError(msg)  # noqa: TRY004 - a malformed answer is a value error to the reader
    if not value["enabled"]:
        return OFF
    organization, role = value.get("operatorOrganization"), value.get("operatorRole")
    if not isinstance(organization, str) or not isinstance(role, str):
        msg = "tenancy on names its operator organization and role"
        raise ValueError(msg)  # noqa: TRY004 - a malformed answer is a value error to the reader
    return Tenancy(enabled=True, operator_organization=organization, operator_role=role)


def tenant_roles(claims: Mapping[str, Any], tenancy: Tenancy) -> frozenset[str]:
    """The caller's roles in their tenant: its top-level groups among the six roles (MCP-55, TEN-05), capped at
    read for an operator outside the operator organization (MCP-56, TEN-06).

    :raises NoTenantError: when the organization claim names no organization, or several (MCP-57)
    """  # noqa: D205 - one sentence
    named = _organizations(claims)
    if len(named) != 1:
        found = "no tenant" if not named else f"{len(named)} tenants"
        msg = f"the token names {found}; sign in to one tenant to use this tool"
        raise NoTenantError(msg)
    [(tenant, entry)] = named.items()
    groups = entry.get("groups") if isinstance(entry, dict) else None
    held = (
        frozenset(group[1:] for group in groups or () if isinstance(group, str) and group.startswith("/"))
        & TENANT_ROLES
    )
    if tenant != tenancy.operator_organization and tenancy.operator_role in _realm_roles(claims):
        return held & {READ_ROLE}
    return held


def _organizations(claims: Mapping[str, Any]) -> dict[str, Any]:
    """The organizations the claim names, as the server reads them (TEN-02): a list's strings, an object's keys."""
    match claims.get(ORGANIZATION_CLAIM):
        case list() as aliases:
            return {alias: None for alias in aliases if isinstance(alias, str)}
        case dict() as entries:
            return {str(alias): entry for alias, entry in entries.items()}
        case _:
            return {}


def _realm_roles(claims: Mapping[str, Any]) -> frozenset[str]:
    """The token's realm roles, ``realm_access.roles``."""
    match claims.get("realm_access"):
        case {"roles": list() as roles}:
            return frozenset(role for role in roles if isinstance(role, str))
        case _:
            return frozenset()
