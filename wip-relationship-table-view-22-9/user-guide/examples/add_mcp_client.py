#!/usr/bin/env python3
"""Create or update the client an MCP client such as the Claude app signs a person in through.

A new install gets the client ``aurelius-mcp`` from its realm file. Keycloak imports that file only once, so
an install that already has its realm gets the client from this script instead. It signs in as Keycloak's
administrator (the ``master`` realm, client ``admin-cli``), asks for the user and password, and then:

1. creates ``aurelius-mcp``, or brings its settings back to the ones below: a public client, sign-in with
   PKCE only, Claude's callback addresses;
2. makes ``organization`` and the scopes the webapp's token carries default scopes of the client, so a
   token names the person's tenant and groups;
3. adds the Organization Group Membership mapper and an audience mapper that puts ``aurelius`` in the
   token, so the MCP front door and the server accept it;
4. maps the catalogue's client roles into the client's tokens, as for the webapp's client, and the realm
   role ``offline_access``, which Claude asks for to stay connected;
5. binds the client to ``browser-mcp``, a copy of the realm's browser flow without the SSO cookie, so every
   sign-in asks who signs in instead of reusing a browser session of another account.

    python add_mcp_client.py --auth-host https://auth.example.com

Running it again changes nothing that is already in place. Python 3.10 or later, standard library only.
"""

# A command-line sample: it talks to the user through print and opens only the https URL it is given.
# ruff: noqa: T201, S310

from __future__ import annotations

import argparse
import getpass
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, NoReturn

DEFAULT_AUTH_HOST = "https://auth.azure.aurelius-atlas.com"
DEFAULT_REALM = "aurelius-atlas"
CLIENT_ID = "aurelius-mcp"
CATALOGUE_CLIENT = "aurelius-atlas-server"
CATALOGUE_ROLES = ("atlas-read", "atlas-write", "atlas-types", "atlas-admin", "atlas-classifications", "atlas-aliases")
DEFAULT_SCOPES = ("acr", "roles", "profile", "basic", "email", "organization")
CONFLICT = 409
MCP_FLOW = "browser-mcp"

SETTINGS: dict[str, Any] = {
    "clientId": CLIENT_ID,
    "name": CLIENT_ID,
    "description": "The public client an MCP client such as the Claude app signs a person in through.",
    "enabled": True,
    "protocol": "openid-connect",
    "publicClient": True,
    "standardFlowEnabled": True,
    "directAccessGrantsEnabled": False,
    "implicitFlowEnabled": False,
    "serviceAccountsEnabled": False,
    "fullScopeAllowed": False,
    "frontchannelLogout": True,
    "redirectUris": ["https://claude.ai/api/mcp/auth_callback", "https://claude.com/api/mcp/auth_callback"],
    "webOrigins": [],
    "attributes": {
        "pkce.code.challenge.method": "S256",
        "display.on.consent.screen": "false",
        "oauth2.device.authorization.grant.enabled": "false",
        "oidc.ciba.grant.enabled": "false",
        "standard.token.exchange.enabled": "false",
    },
}

MAPPERS: tuple[dict[str, Any], ...] = (
    {
        "name": "organization groups",
        "protocol": "openid-connect",
        "protocolMapper": "oidc-organization-group-membership-mapper",
        "config": {"access.token.claim": "true", "id.token.claim": "true", "userinfo.token.claim": "true"},
    },
    {
        "name": "aurelius audience",
        "protocol": "openid-connect",
        "protocolMapper": "oidc-audience-mapper",
        "config": {
            "included.client.audience": "aurelius",
            "access.token.claim": "true",
            "id.token.claim": "false",
            "introspection.token.claim": "true",
        },
    },
)


def fail(message: str) -> NoReturn:
    """Stop with the message."""
    sys.exit(f"error: {message}")


class Admin:
    """Calls to Keycloak's Admin REST API for one realm, with an administrator's token."""

    def __init__(self, auth_host: str, realm: str, user: str, password: str) -> None:
        """Sign in as the administrator, in the ``master`` realm."""
        self.base = f"{auth_host}/admin/realms/{realm}"
        answer = _send(
            "POST",
            f"{auth_host}/realms/master/protocol/openid-connect/token",
            data=urllib.parse.urlencode(
                {"grant_type": "password", "client_id": "admin-cli", "username": user, "password": password}
            ).encode(),
            headers={},
        )
        self.token = answer["access_token"]

    def call(self, method: str, path: str, body: Any = None) -> Any:  # noqa: ANN401 - JSON in, JSON out
        """The JSON answer of a call; ``None`` for an empty one, or for 409 (already in place)."""
        headers = {"Authorization": f"Bearer {self.token}"}
        data = None
        if body is not None:
            data, headers["Content-Type"] = json.dumps(body).encode(), "application/json"
        return _send(method, f"{self.base}{path}", data=data, headers=headers)


def _send(method: str, url: str, *, data: bytes | None, headers: dict[str, str]) -> Any:  # noqa: ANN401
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request) as response:
            raw = response.read()
    except urllib.error.HTTPError as error:
        if error.code == CONFLICT:
            return None
        fail(f"{method} {url} answered {error.code}: {error.read().decode(errors='replace')}")
    return json.loads(raw) if raw else None


def client_uuid(admin: Admin, client_id: str) -> str | None:
    """The internal id of a client, or None when the realm has no such client."""
    found = admin.call("GET", f"/clients?clientId={urllib.parse.quote(client_id)}") or []
    return found[0]["id"] if found else None


def ensure_client(admin: Admin) -> str:
    """Create the client, or put its settings back; its internal id."""
    uuid = client_uuid(admin, CLIENT_ID)
    if uuid is None:
        admin.call("POST", "/clients", SETTINGS)
        uuid = client_uuid(admin, CLIENT_ID)
        if uuid is None:
            fail(f"{CLIENT_ID} was not created")
        print(f"created {CLIENT_ID}")
    else:
        current = admin.call("GET", f"/clients/{uuid}")
        merged = {**current, **SETTINGS, "attributes": {**current.get("attributes", {}), **SETTINGS["attributes"]}}
        admin.call("PUT", f"/clients/{uuid}", merged)
        print(f"{CLIENT_ID} exists; settings checked")
    return uuid


def ensure_scopes(admin: Admin, uuid: str) -> None:
    """Make each scope of DEFAULT_SCOPES a default scope of the client."""
    scopes = {scope["name"]: scope["id"] for scope in admin.call("GET", "/client-scopes")}
    present = {scope["name"] for scope in admin.call("GET", f"/clients/{uuid}/default-client-scopes")}
    for name in DEFAULT_SCOPES:
        if name not in scopes:
            fail(f"the realm has no client scope {name}; is Organizations turned on in the realm settings?")
        if name not in present:
            admin.call("PUT", f"/clients/{uuid}/default-client-scopes/{scopes[name]}")
        print(f"  default scope {name}")


def ensure_mappers(admin: Admin, uuid: str) -> None:
    """Add each mapper of MAPPERS the client lacks, matched by name."""
    present = {mapper["name"] for mapper in admin.call("GET", f"/clients/{uuid}/protocol-mappers/models")}
    for mapper in MAPPERS:
        if mapper["name"] not in present:
            admin.call("POST", f"/clients/{uuid}/protocol-mappers/models", mapper)
        print(f"  mapper {mapper['name']}")


def ensure_role_mapping(admin: Admin, uuid: str) -> None:
    """Map the catalogue's client roles into the client's tokens, as the webapp's client has them."""
    catalogue = client_uuid(admin, CATALOGUE_CLIENT)
    if catalogue is None:
        fail(f"the realm has no client {CATALOGUE_CLIENT}")
    roles = {role["name"]: role for role in admin.call("GET", f"/clients/{catalogue}/roles")}
    wanted = [roles[name] for name in CATALOGUE_ROLES if name in roles]
    missing = [name for name in CATALOGUE_ROLES if name not in roles]
    if missing:
        print(f"  note: {CATALOGUE_CLIENT} has no role {', '.join(missing)}; mapped the others")
    admin.call("POST", f"/clients/{uuid}/scope-mappings/clients/{catalogue}", wanted)
    print(f"  roles of {CATALOGUE_CLIENT}: {', '.join(role['name'] for role in wanted)}")


def ensure_offline_access(admin: Admin, uuid: str) -> None:
    """Map the realm role offline_access into the client's tokens: Claude asks for a refresh token."""
    role = admin.call("GET", "/roles/offline_access")
    admin.call("POST", f"/clients/{uuid}/scope-mappings/realm", [role])
    print("  realm role offline_access")


def ensure_browser_flow(admin: Admin, uuid: str) -> None:
    """Bind the client to a copy of the browser flow without the SSO cookie step."""
    flows = {flow["alias"]: flow for flow in admin.call("GET", "/authentication/flows")}
    if MCP_FLOW not in flows:
        admin.call("POST", "/authentication/flows/browser/copy", {"newName": MCP_FLOW})
        flows = {flow["alias"]: flow for flow in admin.call("GET", "/authentication/flows")}
        print(f"  copied the browser flow as {MCP_FLOW}")
    if MCP_FLOW not in flows:
        fail(f"the flow {MCP_FLOW} was not created")
    for execution in admin.call("GET", f"/authentication/flows/{MCP_FLOW}/executions"):
        if execution.get("providerId") == "auth-cookie":
            admin.call("DELETE", f"/authentication/executions/{execution['id']}")
            print(f"  removed the cookie step from {MCP_FLOW}")
    current = admin.call("GET", f"/clients/{uuid}")
    current["authenticationFlowBindingOverrides"] = {"browser": flows[MCP_FLOW]["id"]}
    admin.call("PUT", f"/clients/{uuid}", current)
    print(f"  browser flow {MCP_FLOW}")


def main() -> None:
    """Parse the command line, sign in, and create or update the client."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("--auth-host", default=DEFAULT_AUTH_HOST)
    parser.add_argument("--realm", default=DEFAULT_REALM)
    args = parser.parse_args()
    if not args.auth_host.startswith("https://"):
        parser.error(f"{args.auth_host}: only https URLs")

    user = input("Keycloak administrator (master realm): ").strip()
    admin = Admin(args.auth_host.rstrip("/"), args.realm, user, getpass.getpass("Password: "))
    uuid = ensure_client(admin)
    ensure_scopes(admin, uuid)
    ensure_mappers(admin, uuid)
    ensure_role_mapping(admin, uuid)
    ensure_offline_access(admin, uuid)
    ensure_browser_flow(admin, uuid)
    print(f"done: MCP clients sign in with the client ID {CLIENT_ID}")


if __name__ == "__main__":
    main()
