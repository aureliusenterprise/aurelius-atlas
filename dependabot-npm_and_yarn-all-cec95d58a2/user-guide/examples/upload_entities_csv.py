#!/usr/bin/env python3
"""Upload the entities of a CSV file into one tenant of an Aurelius Atlas installation.

You sign in as yourself, with your company account, so the catalogue records you as the one who wrote the
entities. The script opens your browser at the installation's sign-in page; enter your e-mail address and
Keycloak sends you on to your company's sign-in (Entra ID for an @aureliusenterprise.com address). The
browser then hands the sign-in back to the script on a local port (127.0.0.1), and the script holds a token
for the tenant you named. It writes with your roles there: you need ``atlas-write`` in that tenant.

The CSV has one entity per row. Two columns are required:

- ``typeName``: the entity type, for example ``m4i_data_domain`` or ``DataSet``;
- ``qualifiedName``: the unique name; a row whose ``qualifiedName`` exists updates that entity.

Every other column is an attribute of that name (``name``, ``description``, ...). An empty cell sets
nothing. A cell that starts with ``[`` or ``{`` is read as JSON, for list and object attributes.

Example::

    typeName,qualifiedName,name,description
    m4i_data_domain,finance,Finance,Everything about money
    m4i_data_domain,sales,Sales,

Run it with Python 3.10 or later; it needs nothing outside the standard library::

    python upload_entities_csv.py entities.csv --tenant spl-dev
    python upload_entities_csv.py entities.csv --tenant spl-dev --email you@aureliusenterprise.com
    python upload_entities_csv.py entities.csv --tenant spl-dev --dry-run   # print the request only

The defaults point at the Azure installation; ``--host``, ``--auth-host`` and ``--client-id`` change them.
"""

# A command-line sample: it talks to the user through print, opens only the https URLs main checks, and passes
# JSON values through as they are.
# ruff: noqa: T201, S310, ANN401

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import html
import http.server
import json
import secrets
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path
from typing import Any

DEFAULT_HOST = "https://azure.aurelius-atlas.com"
DEFAULT_AUTH_HOST = "https://auth.azure.aurelius-atlas.com"
DEFAULT_REALM = "aurelius-atlas"
DEFAULT_CLIENT_ID = "aurelius"
BATCH_SIZE = 100
REQUIRED = ("typeName", "qualifiedName")


def read_entities(path: Path) -> list[dict[str, Any]]:
    """The Atlas entities of the CSV's rows, each with a negative placeholder guid."""
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        missing = [column for column in REQUIRED if column not in (reader.fieldnames or [])]
        if missing:
            sys.exit(f"{path}: the CSV lacks the column(s) {', '.join(missing)}")
        entities = []
        for number, row in enumerate(reader, start=2):
            if not row["typeName"] or not row["qualifiedName"]:
                sys.exit(f"{path}:{number}: typeName and qualifiedName may not be empty")
            attributes = {name: _value(cell) for name, cell in row.items() if name != "typeName" and cell}
            entities.append({"typeName": row["typeName"], "guid": str(-len(entities) - 1), "attributes": attributes})
    return entities


def _value(cell: str) -> Any:
    text = cell.strip()
    if text[:1] in "[{":
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return cell
    return cell


def sign_in(auth_host: str, realm: str, client_id: str, tenant: str, email: str | None = None) -> str:
    """An access token for the tenant: the browser sign-in of a native app (authorization code with PKCE).

    The redirect is a one-shot listener on 127.0.0.1 at a free port (RFC 8252); the PKCE verifier and the
    state never leave this process, so a code caught elsewhere is worth nothing.
    """
    base = f"{auth_host}/realms/{realm}/protocol/openid-connect"
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    state = secrets.token_urlsafe(24)
    callback = _Callback(state)
    redirect_uri = f"http://127.0.0.1:{callback.port}/callback"
    query = {
        "client_id": client_id,
        "response_type": "code",
        "scope": f"openid organization:{tenant}",
        "redirect_uri": redirect_uri,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "state": state,
        **({"login_hint": email} if email else {}),
    }
    link = f"{base}/auth?{urllib.parse.urlencode(query)}"
    print("Sign in with your company e-mail address in the browser. If no browser opens, open:", file=sys.stderr)
    print(link, file=sys.stderr)
    webbrowser.open(link)
    code = callback.wait(timeout=300)
    try:
        token = _post_form(
            f"{base}/token",
            {
                "grant_type": "authorization_code",
                "client_id": client_id,
                "code": code,
                "redirect_uri": redirect_uri,
                "code_verifier": verifier,
            },
        )
    except _OAuthError as error:
        sys.exit(f"sign-in failed: {error}")
    return str(token["access_token"])


class _Callback:
    """A one-shot HTTP listener on 127.0.0.1 that takes the code of the sign-in's redirect."""

    def __init__(self, state: str) -> None:
        self.state = state
        self.code: str | None = None
        self.error: str | None = None
        self.done = threading.Event()
        callback = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                parameters = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                if parameters.get("state") != [callback.state]:
                    self._answer(400, "This sign-in does not belong to the running script.")
                    return
                if "code" in parameters:
                    callback.code = parameters["code"][0]
                    self._answer(200, "Signed in. You can close this tab and return to the script.")
                else:
                    callback.error = parameters.get("error_description", parameters.get("error", ["unknown"]))[0]
                    self._answer(400, f"Sign-in failed: {callback.error}")
                callback.done.set()

            def _answer(self, status: int, text: str) -> None:
                body = f"<!DOCTYPE html><title>Aurelius Atlas</title><p>{html.escape(text)}</p>".encode()
                self.send_response(status)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002 - http.server's signature
                pass

        self.server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def wait(self, timeout: float) -> str:
        """The code the browser brought back; stop if the sign-in failed or took longer than the timeout."""
        finished = self.done.wait(timeout)
        self.server.shutdown()
        if not finished:
            sys.exit("sign-in timed out: no answer from the browser")
        if self.code is None:
            sys.exit(f"sign-in failed: {self.error}")
        return self.code


def check_tenant(token: str, tenant: str) -> None:
    """Stop unless the token acts in exactly the tenant asked for (the server would refuse it otherwise)."""
    payload = token.split(".")[1]
    claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    named = claims.get("organization") or {}
    aliases = sorted(named)  # a list of aliases, or an object keyed by alias
    who = claims.get("preferred_username") or claims.get("email") or claims.get("sub")
    if aliases != [tenant]:
        sys.exit(f"signed in as {who}, but the token names the tenant(s) {aliases or 'none'}, not {tenant!r}")
    print(f"Signed in as {who} in tenant {tenant}.", file=sys.stderr)


def upload(host: str, token: str, entities: list[dict[str, Any]]) -> None:
    """Create or update the entities in batches through ``POST /api/atlas/v2/entity/bulk``."""
    for start in range(0, len(entities), BATCH_SIZE):
        batch = entities[start : start + BATCH_SIZE]
        answer = _request(
            "POST",
            f"{host}/api/atlas/v2/entity/bulk",
            {"entities": batch},
            {"Authorization": f"Bearer {token}"},
        )
        mutated = answer.get("mutatedEntities", {})
        counts = ", ".join(f"{len(headers)} {operation.lower()}" for operation, headers in mutated.items())
        print(f"rows {start + 1}-{start + len(batch)}: {counts or 'no change'}", file=sys.stderr)


class _OAuthError(Exception):
    def __init__(self, code: str, description: str) -> None:
        super().__init__(f"{code}: {description}" if description else code)
        self.code = code


def _post_form(url: str, fields: dict[str, str]) -> dict[str, Any]:
    data = urllib.parse.urlencode(fields).encode()
    request = urllib.request.Request(url, data=data, headers={"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        body = _json_or_empty(error)
        raise _OAuthError(body.get("error", f"HTTP {error.code}"), body.get("error_description", "")) from None


def _request(method: str, url: str, body: Any, headers: dict[str, str]) -> dict[str, Any]:
    data = json.dumps(body).encode()
    request = urllib.request.Request(
        url, data=data, method=method, headers={"Content-Type": "application/json", **headers}
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        body = _json_or_empty(error)
        message = body.get("errorMessage") or body.get("detail") or error.reason
        sys.exit(f"{method} {url} answered {error.code}: {message}")


def _json_or_empty(error: urllib.error.HTTPError) -> dict[str, Any]:
    try:
        answer = json.loads(error.read() or b"{}")
    except json.JSONDecodeError:
        return {}
    return answer if isinstance(answer, dict) else {}


def main() -> None:
    """Read the CSV, sign in, check the tenant, upload."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("csv", type=Path, help="the CSV file of entities")
    parser.add_argument("--tenant", required=True, help="the tenant (Keycloak organization alias), e.g. spl-dev")
    parser.add_argument("--host", default=DEFAULT_HOST, help=f"the Atlas host (default {DEFAULT_HOST})")
    parser.add_argument("--auth-host", default=DEFAULT_AUTH_HOST, help=f"Keycloak (default {DEFAULT_AUTH_HOST})")
    parser.add_argument("--realm", default=DEFAULT_REALM, help=f"the realm (default {DEFAULT_REALM})")
    parser.add_argument("--client-id", default=DEFAULT_CLIENT_ID, help=f"the client (default {DEFAULT_CLIENT_ID})")
    parser.add_argument("--email", help="your e-mail address, to go straight to your company's sign-in")
    parser.add_argument("--dry-run", action="store_true", help="print the request body and upload nothing")
    arguments = parser.parse_args()
    for url in (arguments.host, arguments.auth_host):
        if not url.startswith("https://"):
            parser.error(f"{url} is not an https URL")

    entities = read_entities(arguments.csv)
    print(f"{len(entities)} entities read from {arguments.csv}.", file=sys.stderr)
    if arguments.dry_run:
        print(json.dumps({"entities": entities}, indent=2))
        return
    token = sign_in(arguments.auth_host, arguments.realm, arguments.client_id, arguments.tenant, arguments.email)
    check_tenant(token, arguments.tenant)
    upload(arguments.host, token, entities)


if __name__ == "__main__":
    main()
