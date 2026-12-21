#!/usr/bin/env python3
"""Sign in to an Aurelius Atlas tenant with a Keycloak client's ID and secret, for scripts and services.

The client signs in as itself (the OAuth client credentials grant): no browser, no person. Keycloak acts for the
client through its service-account user, ``service-account-<client id>``, and the server takes that user's roles.

    export AURELIUS_ATLAS_CLIENT_SECRET=...   # the client spl-dev-upload-cli, unless --client-id
    python atlas_client_login.py token --tenant spl-dev                  # print the access token
    python atlas_client_login.py get /api/atlas/admin/session --tenant spl-dev
    ATLAS_TOKEN=$(python atlas_client_login.py token --tenant spl-dev)
    curl -H "Authorization: Bearer $ATLAS_TOKEN" https://azure.aurelius-atlas.com/api/atlas/v2/...

Set up once, in Keycloak's realm ``aurelius-atlas``:

1. The client: **Client authentication** on and **Service account roles** on (the other flows may stay off).
   Under **Client scopes**, add ``organization`` as a **Default** scope; in its dedicated scope, add the mapper
   **Organization Group Membership**, which puts the tenant's groups in the token (DD-581).
2. Its service-account user ``service-account-<client id>``: a member of the tenant's organization, and of no
   other, in the tenant's role groups it needs (``atlas-read`` to read, ``atlas-write`` to write, ...). Roles
   of the client ``aurelius-atlas-server`` count for nothing while tenancy is on: the server reads the groups.

The server takes a token that names exactly one tenant, so the script asks for ``organization:<tenant>`` and
checks the answer. The token lives as long as the realm's access tokens (minutes): get a new one when it
expires. Python 3.10 or later, standard library only.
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
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, NoReturn

DEFAULT_HOST = "https://azure.aurelius-atlas.com"
DEFAULT_AUTH_HOST = "https://auth.azure.aurelius-atlas.com"
DEFAULT_REALM = "aurelius-atlas"
ID_VARIABLE = "AURELIUS_ATLAS_CLIENT_ID"
DEFAULT_CLIENT_ID = "spl-dev-upload-cli"
SECRET_VARIABLE = "AURELIUS_ATLAS_CLIENT_SECRET"  # noqa: S105 - the name of the variable, not a secret


def fail(message: str) -> NoReturn:
    """Stop with the message: a step of the sign-in failed."""
    sys.exit(f"error: {message}")


def client_token(token_url: str, client_id: str, secret: str, tenant: str) -> str:
    """The client's access token for the tenant, from Keycloak's client credentials grant."""
    fields = {
        "grant_type": "client_credentials",
        "client_id": client_id,
        "client_secret": secret,
        "scope": f"organization:{tenant}",
    }
    request = urllib.request.Request(token_url, data=urllib.parse.urlencode(fields).encode())
    try:
        with urllib.request.urlopen(request) as response:
            answer = json.loads(response.read())
    except urllib.error.HTTPError as error:
        fail(f"Keycloak refused the client ({error.code}): {error.read().decode(errors='replace')}")
    token = answer.get("access_token")
    if not isinstance(token, str):
        fail(f"Keycloak gave no access token: {answer}")
    check_tenant(token, tenant)
    return token


def claims_of(token: str) -> dict[str, Any]:
    """The claims of a JWT, unverified: the server verifies them, the script only reads them."""
    payload = token.split(".")[1]
    return json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))


def check_tenant(token: str, tenant: str) -> None:
    """Fail unless the token names exactly the tenant asked for, with at least one of its role groups."""
    named = claims_of(token).get("organization") or {}
    names = list(named)  # a map by alias, or a list of aliases
    if names != [tenant]:
        fail(
            f"the token names the tenant(s) {names or 'none'}, not {tenant}: is service-account-<client id> "
            "a member of the organization, and is the client scope organization on the client?"
        )
    groups = named[tenant].get("groups") if isinstance(named, dict) and isinstance(named[tenant], dict) else None
    if not groups:
        print(f"warning: the token names no role group in {tenant}; the server will grant no rights", file=sys.stderr)


def get(host: str, token: str, path: str) -> Any:  # noqa: ANN401 - whatever JSON the server answers
    """``GET`` a path of the server with the token, and its JSON body."""
    request = urllib.request.Request(f"{host}{path}", headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(request) as response:
            body = response.read()
    except urllib.error.HTTPError as error:
        fail(f"GET {path} answered {error.code}: {error.read().decode(errors='replace')}")
    return json.loads(body) if body else None


def main() -> None:
    """Parse the command line, sign in, and print the token or the answer of the ``get``."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("command", choices=["token", "get"], help="print the token, or GET a path with it")
    parser.add_argument("path", nargs="?", help="for get: the server path, e.g. /api/atlas/admin/session")
    parser.add_argument("--tenant", required=True, help="the tenant (Keycloak organization alias), e.g. spl-dev")
    parser.add_argument(
        "--client-id",
        default=os.environ.get(ID_VARIABLE, DEFAULT_CLIENT_ID),
        help=f"default ${ID_VARIABLE} or {DEFAULT_CLIENT_ID}",
    )
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--auth-host", default=DEFAULT_AUTH_HOST)
    parser.add_argument("--realm", default=DEFAULT_REALM)
    args = parser.parse_args()
    if args.command == "get" and not (args.path and args.path.startswith("/")):
        parser.error("get needs a path that starts with /")
    for url in (args.host, args.auth_host):
        if not url.startswith("https://"):
            parser.error(f"{url}: only https URLs")

    client_id = args.client_id or input("Client ID: ").strip()
    secret = os.environ.get(SECRET_VARIABLE) or getpass.getpass(f"Secret of the client {client_id}: ")
    token_url = f"{args.auth_host}/realms/{args.realm}/protocol/openid-connect/token"
    token = client_token(token_url, client_id, secret, args.tenant)
    if args.command == "token":
        print(token)
    else:
        print(json.dumps(get(args.host, token, args.path), indent=2))


if __name__ == "__main__":
    main()
