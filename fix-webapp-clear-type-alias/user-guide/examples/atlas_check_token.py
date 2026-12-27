#!/usr/bin/env python3
"""Check an Aurelius Atlas access token: is it valid, whose is it, which tenant and roles does it carry.

Keycloak answers whether the token is valid, through its introspection endpoint; that needs a confidential
client of the realm, its client ID and secret. The script then prints who the token is for, the tenant it names
(the server takes exactly one), its roles and groups, and how long it still lives. With ``--server`` it also
asks the Aurelius Atlas server who it takes the token's bearer to be (``GET /api/atlas/admin/session``).

    export AURELIUS_ATLAS_CLIENT_SECRET=...   # the client spl-dev-upload-cli, unless --client-id
    python atlas_check_token.py "$ATLAS_TOKEN"
    python atlas_az_login.py token --tenant spl-dev | python atlas_check_token.py - --tenant spl-dev --server

The token comes from the argument, from standard input with ``-``, or from ``ATLAS_TOKEN``. The client ID and
secret come from ``--client-id`` and ``AURELIUS_ATLAS_CLIENT_SECRET``, or are asked for. It exits 0 when the
token is valid (and, with ``--tenant``, names that tenant), 1 otherwise. Python 3.10 or later, standard
library only.
"""

# A command-line sample: it talks to the user through print and opens only the https URLs it is given.
# ruff: noqa: T201, S310

from __future__ import annotations

import argparse
import base64
import getpass
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

DEFAULT_HOST = "https://azure.aurelius-atlas.com"
DEFAULT_AUTH_HOST = "https://auth.azure.aurelius-atlas.com"
DEFAULT_REALM = "aurelius-atlas"
ID_VARIABLE = "AURELIUS_ATLAS_CLIENT_ID"
DEFAULT_CLIENT_ID = "spl-dev-upload-cli"
SECRET_VARIABLE = "AURELIUS_ATLAS_CLIENT_SECRET"  # noqa: S105 - the name of the variable, not a secret


def claims_of(token: str) -> dict[str, Any]:
    """The claims of a JWT as written, unverified: introspection says whether to trust them."""
    parts = token.split(".")
    if len(parts) != 3:  # noqa: PLR2004 - header, payload, signature
        return {}
    payload = parts[1] + "=" * (-len(parts[1]) % 4)
    try:
        return json.loads(base64.urlsafe_b64decode(payload))
    except ValueError:
        return {}


def introspect(token_url: str, client_id: str, secret: str, token: str) -> dict[str, Any]:
    """Keycloak's verdict on the token (RFC 7662): ``active`` and, when active, its claims."""
    fields = {"token": token, "token_type_hint": "access_token", "client_id": client_id, "client_secret": secret}
    request = urllib.request.Request(f"{token_url}/introspect", data=urllib.parse.urlencode(fields).encode())
    try:
        with urllib.request.urlopen(request) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as error:
        body = error.read().decode(errors="replace")
        sys.exit(f"error: Keycloak refused the introspection ({error.code}); check the client ID and secret\n{body}")


def tenants_of(claims: dict[str, Any]) -> list[str]:
    """The tenants (organization aliases) the token names: a map by alias or a list of aliases."""
    return list(claims.get("organization") or [])


def tenant_groups(claims: dict[str, Any]) -> list[str]:
    """The groups the token holds in its tenant(s), from the Organization Group Membership mapper's claim."""
    named = claims.get("organization")
    if not isinstance(named, dict):
        return []
    return [f"{alias}{group}" for alias, entry in named.items() for group in (entry or {}).get("groups", [])]


def roles_of(claims: dict[str, Any]) -> dict[str, list[str]]:
    """The token's roles: the realm's, and each client's."""
    roles = {"realm": list((claims.get("realm_access") or {}).get("roles", []))}
    for client, access in (claims.get("resource_access") or {}).items():
        roles[client] = list(access.get("roles", []))
    return roles


def session_of(host: str, token: str) -> tuple[int, Any]:
    """The status and body of ``GET /api/atlas/admin/session`` with the token: who the server takes you for."""
    request = urllib.request.Request(f"{host}/api/atlas/admin/session", headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(request) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode(errors="replace")


def report(claims: dict[str, Any], verdict: str, tenant: str | None) -> bool:
    """Print what the token says, and whether it passes so far; True when it does."""
    expires = claims.get("exp")
    left = int(expires - time.time()) if isinstance(expires, (int, float)) else None
    tenants = tenants_of(claims)
    rows = [
        ("valid (Keycloak)", verdict),
        ("issuer", claims.get("iss")),
        ("user", claims.get("preferred_username") or claims.get("username")),
        ("email", claims.get("email")),
        ("subject", claims.get("sub")),
        ("client", claims.get("azp") or claims.get("client_id")),
        ("tenant(s)", ", ".join(tenants) or "none"),
        ("scope", claims.get("scope")),
        ("tenant groups", ", ".join(tenant_groups(claims)) or "none"),
        ("expires", "unknown" if left is None else (f"in {left}s" if left > 0 else f"{-left}s ago")),
    ]
    for label, value in rows:
        print(f"{label:>17}: {value}")
    for client, names in roles_of(claims).items():
        print(f"{'roles ' + client:>17}: {', '.join(sorted(names)) or 'none'}")

    passed = verdict == "yes" or (verdict.startswith("unknown") and left is not None and left > 0)
    if len(tenants) != 1:
        print("warning: the server takes a token that names exactly one tenant")
        passed = False
    if tenant is not None and tenants != [tenant]:
        print(f"warning: the token does not name the tenant {tenant}")
        passed = False
    if tenants and not tenant_groups(claims):
        print("warning: the token holds no group in its tenant; the server grants it no rights")
    return passed


def main() -> None:
    """Read the token, ask Keycloak (and the server), and report."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("token", nargs="?", help="the access token, - for standard input; default $ATLAS_TOKEN")
    parser.add_argument("--tenant", help="fail unless the token names this tenant")
    parser.add_argument("--server", action="store_true", help="also ask the server who it takes you for")
    parser.add_argument(
        "--client-id",
        default=os.environ.get(ID_VARIABLE, DEFAULT_CLIENT_ID),
        help=f"default ${ID_VARIABLE} or {DEFAULT_CLIENT_ID}",
    )
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--auth-host", default=DEFAULT_AUTH_HOST)
    parser.add_argument("--realm", default=DEFAULT_REALM)
    args = parser.parse_args()
    for url in (args.host, args.auth_host):
        if not url.startswith("https://"):
            parser.error(f"{url}: only https URLs")

    piped = args.token == "-"  # noqa: S105 - the stdin marker, not a secret
    token = sys.stdin.read() if piped else args.token or os.environ.get("ATLAS_TOKEN", "")
    token = token.strip()
    if not token:
        parser.error("no token: pass it, pipe it with -, or set ATLAS_TOKEN")
    client_id = args.client_id or input("Client ID: ").strip()
    secret = os.environ.get(SECRET_VARIABLE) or getpass.getpass(f"Secret of the client {client_id}: ")

    token_url = f"{args.auth_host}/realms/{args.realm}/protocol/openid-connect/token"
    verdict = introspect(token_url, client_id, secret, token)
    claims = claims_of(token)
    if verdict.get("active") is True:
        passed = report(verdict, "yes", args.tenant)
    elif "sid" not in claims:
        # A client credentials token has no session, and Keycloak's introspection answers inactive for it; the
        # server, which checks the signature and expiry, is the judge then.
        passed = report(claims, "unknown (no session to introspect); ask the server with --server", args.tenant)
        if not args.server:
            passed = False
    else:
        passed = report(claims, "NO", args.tenant)

    if args.server:
        status, body = session_of(args.host, token)
        if status == 200:  # noqa: PLR2004 - HTTP OK
            print(f"{'server':>17}: {status}, user {body.get('userName')}, groups {body.get('groups')}")
            passed = passed and body.get("userName") is not None
        else:
            print(f"{'server':>17}: {status} {body}")
            passed = False
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
