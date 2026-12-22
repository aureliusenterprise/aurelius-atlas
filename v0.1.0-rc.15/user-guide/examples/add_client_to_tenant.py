#!/usr/bin/env python3
"""Make a client's service account a member of one tenant, in the role groups it needs.

Keycloak's admin console offers no service-account user when you add members to an organization; its Admin
REST API takes them, as the server's own provisioning does. The script signs in as Keycloak's administrator
(the ``master`` realm, client ``admin-cli``), asks for the user and password, and then:

1. finds the client's service-account user, ``service-account-<client id>``;
2. warns when that user is a member of another organization, since a token naming two tenants is refused;
3. makes it a member of the tenant's organization, and puts it in each role group named.

    python add_client_to_tenant.py --client acme-loader --tenant acme --groups atlas-read atlas-write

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
ROLE_GROUPS = ("atlas-read", "atlas-write", "atlas-types", "atlas-classifications", "atlas-admin")
CONFLICT = 409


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


def service_account(admin: Admin, client_id: str) -> dict[str, Any]:
    """The client's service-account user."""
    clients = admin.call("GET", f"/clients?clientId={urllib.parse.quote(client_id)}")
    if not clients:
        fail(f"the realm has no client {client_id}")
    if not clients[0].get("serviceAccountsEnabled"):
        fail(f"{client_id} has no service account: turn on Service account roles")
    return admin.call("GET", f"/clients/{clients[0]['id']}/service-account-user")


def organization(admin: Admin, alias: str) -> dict[str, Any]:
    """The tenant's organization."""
    found = admin.call("GET", f"/organizations?search={urllib.parse.quote(alias)}&exact=true") or []
    org = next((each for each in found if each.get("alias") == alias), None)
    if org is None:
        fail(f"the realm has no organization {alias}")
    return org


def main() -> None:
    """Parse the command line, sign in, and add the service account to the tenant."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("--client", required=True, help="the client ID, e.g. acme-loader")
    parser.add_argument("--tenant", required=True, help="the tenant (organization alias), e.g. acme")
    parser.add_argument("--groups", nargs="+", default=["atlas-read"], choices=ROLE_GROUPS, metavar="GROUP")
    parser.add_argument("--auth-host", default=DEFAULT_AUTH_HOST)
    parser.add_argument("--realm", default=DEFAULT_REALM)
    args = parser.parse_args()
    if not args.auth_host.startswith("https://"):
        parser.error(f"{args.auth_host}: only https URLs")

    user = input("Keycloak administrator (master realm): ").strip()
    admin = Admin(args.auth_host, args.realm, user, getpass.getpass("Password: "))
    account = service_account(admin, args.client)
    org = organization(admin, args.tenant)
    print(f"service account {account['username']}, tenant {args.tenant}")

    memberships = admin.call("GET", f"/organizations/members/{account['id']}/organizations") or []
    others = [each.get("alias") for each in memberships if each.get("id") != org["id"]]
    if others:
        print(f"warning: also a member of {', '.join(others)}; a token naming two tenants is refused")

    admin.call("POST", f"/organizations/{org['id']}/members", account["id"])
    print(f"  member of {args.tenant}")
    groups = {group["name"]: group["id"] for group in admin.call("GET", f"/organizations/{org['id']}/groups")}
    for name in args.groups:
        if name not in groups:
            fail(f"{args.tenant} has no group {name}; it has {', '.join(sorted(groups))}")
        admin.call("PUT", f"/organizations/{org['id']}/groups/{groups[name]}/members/{account['id']}")
        print(f"  in group {name}")


if __name__ == "__main__":
    main()
