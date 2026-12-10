"""The ephemeral identity cluster the FND-002 rehearsal destroys and rebuilds (DD-940, DD-942).

The rehearsal's point is a database it may lose, so this module starts its own Keycloak and Postgres on their
own Docker network — never the shared dev stack (DD-223) — and reads the real realm asset
``infra/keycloak/import/master.json`` and the project's decrypted ``.env`` so the rehearsal rehearses the asset
production installs (DD-942). Everything it starts is removed on teardown, including the volume it destroys.

The pieces mirror production's shapes: the realm file the chart byte-copies, the same images the dev compose
and the chart pin, and the same dump artifact the backup CronJob writes (``keycloak-<stamp>.sql.gz``). What
differs is the trust: the ephemeral pair speaks plain http/TCP to each other, because the rehearsal's subject
is the people in the database, not the TLS to it (the chart's CHT-139 contract tests hold that line).
"""

# ruff: noqa: INP001 - a helper module beside the e2e tests, imported by them
# The harness-shaped codes are the harness's own language, the same treatment the
# chart-contract harness gets in pyproject.toml: asserts verify the scaffolding,
# raised messages are the failure report, status numbers are HTTP, and /tmp paths
# are inside an ephemeral container that no other process sees.
# ruff: noqa: S101, S108, S110, PLR2004, TRY003, EM102, ANN401, PT018

import io
import json
import os
import re
import secrets
import tarfile
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import dotenv
from docker.models.containers import Container
from docker.models.networks import Network
from docker.models.volumes import Volume

import docker

WORKSPACE = Path(__file__).resolve().parents[3]
KEYCLOAK_PROJECT = WORKSPACE / "infra" / "keycloak"
REALM_FILE = KEYCLOAK_PROJECT / "import" / "master.json"
"""The real realm asset the chart byte-copies and the dev compose imports."""

KEYCLOAK_ENV = KEYCLOAK_PROJECT / ".env"
"""The project's decrypted placeholders: the realm's users' passwords and client secrets (DD-942)."""

POSTGRES_IMAGE = "dhi.io/postgres:18-alpine3.23"
"""The image the chart's backup and restore Jobs run, and the dev compose's database."""

KEYCLOAK_IMAGE = "dhi.io/keycloak:26.7-debian13"
"""The issuer image, pinned as ``infra/keycloak`` pins it."""

POSTGRES_DATABASE = "keycloak"
POSTGRES_USER = "kc"
POSTGRES_PASSWORD = "rehearsal-not-a-secret"  # noqa: S105 - an ephemeral container's own throwaway password
BOOTSTRAP_USER = "admin"

DATABASE_TIMEOUT_SECONDS = 90.0
ISSUER_TIMEOUT_SECONDS = 180.0
"""A cold start-dev boot measured ~10 s warm and a minute cold; CI runners are slower."""

TOKEN_PATH = "/realms/master/protocol/openid-connect/token"  # noqa: S105 - a URL path, not a credential
REALM_PATH = "/realms/master"

_REFUSED = -1
"""The status a connection refusal stands for, where no HTTP answer exists."""


class SigninError(RuntimeError):
    """A sign-in the issuer refused: the status and body, so a control can name what it saw."""

    def __init__(self, status: int, body: str) -> None:
        super().__init__(f"sign-in refused with {status}: {body}")
        self.status = status


@dataclass
class IdentityCluster:
    """A Keycloak and a Postgres of the rehearsal's own, with the loss and replay it rehearses (DD-940).

    The methods are the rehearsal's script: ``start`` builds the first cluster, ``dump`` copies the database
    to a host directory the way the CronJob writes its file, ``lose_database`` destroys the volume, and
    ``rebuild`` starts an empty database — replaying the dump when one is given — under a new Keycloak.
    ``close`` removes every container, network and volume, whatever has happened so far.
    """

    dump_dir: Path
    name: str
    _client: docker.DockerClient = field(default_factory=docker.from_env, repr=False)
    _network: Network | None = None
    _volume: Volume | None = None
    _database: Container | None = None
    _issuer: Container | None = None
    _issuer_port: int = 0
    _admin_cache: tuple[str, float] = ("", 0.0)

    # -- the cluster's shape -------------------------------------------------

    def start(self) -> IdentityCluster:
        """The first cluster: a database on its own volume, Keycloak importing the real realm over it."""
        self._network = self._client.networks.create(f"{self.name}-net", driver="bridge")
        self._start_database(fresh_volume=True)
        self._start_keycloak()
        return self

    def close(self) -> None:
        """Remove every container, network and volume the rehearsal made, in reverse order."""
        for container in (self._issuer, self._database):
            if container is not None:
                container.remove(force=True)
        if self._volume is not None:
            self._volume.remove(force=True)
        if self._network is not None:
            self._network.remove()
        self._client.close()

    @property
    def issuer_url(self) -> str:
        """The issuer root the suite mints from and the server verifies: the loopback listener (DD-202)."""
        return f"http://localhost:{self._issuer_port}"

    # -- sign-ins and the admin API ------------------------------------------

    def sign_in(self, username: str, password: str, client_id: str = "aurelius") -> str:
        """An access token by the password grant of the public webapp client; raise what the issuer answers.

        The pass/fail signal of the rehearsal (DD-940): the same exchange the browser's login rides.
        """
        body = urllib.parse.urlencode(
            {"grant_type": "password", "client_id": client_id, "username": username, "password": password}
        ).encode()
        token, status, text = self._post_form(f"{self.issuer_url}{TOKEN_PATH}", body)
        if status == _REFUSED:
            raise RuntimeError(f"the issuer stopped answering at {self.issuer_url}:{self._diagnose()}")
        if status != 200 or token is None:
            raise SigninError(status, text)
        return token

    def _diagnose(self) -> str:
        """The issuer's state and last log lines, for a connection that the readiness poll no longer explains."""
        if self._issuer is None:
            return " (no issuer container)"
        self._issuer.reload()
        state = self._issuer.attrs["State"]
        logs = self._issuer.logs(tail=25).decode(errors="replace")
        return f"\nstate: {state}\nlogs:\n{logs}"

    def create_console_user(self, username: str, password: str, client_roles: list[str]) -> str:
        """A user the realm file never declared, made through the admin API as the console makes people.

        The client roles of the server's client are what Atlas authorizes with (AUZ-02), so the recovered
        user can read the catalogue. Password hashes and role assignments are database state — the thing at
        risk (FND-002, the Step A probe). Returns the login name the issuer accepted, which the caller must
        sign in with: this realm sets ``registrationEmailAsUsername``, so an email becomes the username and
        the console cannot override it (the rehearsal signs in by whatever the realm stored).
        """
        token = self._admin_token()
        user_id = self._admin(
            "POST",
            "/admin/realms/master/users",
            token,
            {"username": username, "enabled": True, "email": f"{username}@atlas.test", "emailVerified": True},
            last_path_segment=True,
        )
        # Read the stored user back: registrationEmailAsUsername rewrites the username to the email on
        # create, so the login name the rehearsal authenticates with is the realm's, not the argument.
        stored = self._admin("GET", f"/admin/realms/master/users/{user_id}", token)
        # Keycloak 26.7 has no reachable /reset-password on this image, so the
        # password travels on the user's own representation (204 No Content).
        self._admin(
            "PUT",
            f"/admin/realms/master/users/{user_id}",
            token,
            {**stored, "credentials": [{"type": "password", "value": password, "temporary": False}]},
        )
        client = self._admin("GET", "/admin/realms/master/clients?clientId=aurelius-atlas-server", token)[0]
        mappings = [
            self._admin("GET", f"/admin/realms/master/clients/{client['id']}/roles/{role}", token)
            for role in client_roles
        ]
        self._admin(
            "POST", f"/admin/realms/master/users/{user_id}/role-mappings/clients/{client['id']}", token, mappings
        )
        return str(stored["username"])

    # -- the loss and the replay ------------------------------------------------

    def dump(self) -> Path:
        """Copy the database the way the backup CronJob does: pg_dump, gzip, one ``keycloak-*.sql.gz`` file.

        The artifact lands on the host directory — the rehearsal's stand-in for the separate claim (DD-942),
        written through the database container so the dump itself runs as the CronJob's client.
        """
        assert self._database is not None
        stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
        in_container = f"/tmp/keycloak-{stamp}.sql.gz"
        exit_code, output = self._database.exec_run(
            ["sh", "-c", f"pg_dump | gzip > {in_container}"],
            environment={"PGUSER": POSTGRES_USER, "PGPASSWORD": POSTGRES_PASSWORD, "PGDATABASE": POSTGRES_DATABASE},
        )
        if exit_code != 0:
            raise RuntimeError(f"pg_dump failed ({exit_code}): {_text(output)}")
        stream, _ = self._database.get_archive(in_container)
        with tarfile.open(fileobj=io.BytesIO(b"".join(stream))) as archive:
            (name,) = archive.getnames()
            handle = archive.extractfile(name)
            assert handle is not None
            payload = handle.read()
        assert payload[:2] == b"\x1f\x8b", "the dump is not a gzip member"
        out = self.dump_dir / f"keycloak-{stamp}.sql.gz"
        out.write_bytes(payload)
        return out

    def lose_database(self) -> None:
        """Destroy the database and its volume — the loss that takes the people (DD-223's private playground)."""
        assert self._database is not None
        self._database.remove(force=True)
        self._database = None
        assert self._volume is not None
        self._volume.remove(force=True)
        self._volume = None

    def rebuild(self, dump: Path | None) -> None:
        """An empty database on a new volume, Keycloak on top; replay the dump first when one is given.

        With a dump this is the chart's restore Job by hand (zcat into psql, CHT-147); without one it is the
        negative control, where only the realm file comes back (RSR-04, DD-940).
        """
        if self._issuer is not None:
            self._issuer.remove(force=True)
            self._issuer = None
        self._start_database(fresh_volume=True)
        if dump is not None:
            self._replay(dump)
        self._start_keycloak()

    # -- internals ---------------------------------------------------------------

    def _start_database(self, *, fresh_volume: bool) -> None:
        if fresh_volume:
            self._volume = self._client.volumes.create(f"{self.name}-pgdata")
        assert self._network is not None and self._volume is not None
        self._database = self._client.containers.run(
            POSTGRES_IMAGE,
            detach=True,
            name=f"{self.name}-pg",
            network=self._network.name,
            volumes={self._volume.name: {"bind": "/var/lib/postgresql"}},
            environment={
                "POSTGRES_DB": POSTGRES_DATABASE,
                "POSTGRES_USER": POSTGRES_USER,
                "POSTGRES_PASSWORD": POSTGRES_PASSWORD,
                "PGDATA": "/var/lib/postgresql/data/pgdata",
            },
        )
        self._wait(self._database_ready, DATABASE_TIMEOUT_SECONDS, "the database never served")

    def _database_ready(self) -> bool:
        """pg_isready inside the database container, over TCP rather than the socket.

        On a new volume the entrypoint first runs a temporary server that listens on the socket only, and stops
        it after initialising: a socket probe can answer ready from that server, and the restore then lands on
        its shutdown ("the database system is shutting down"). Only the final server listens on TCP.
        """
        assert self._database is not None
        probe = ["pg_isready", "-h", "127.0.0.1", "-U", POSTGRES_USER, "-d", POSTGRES_DATABASE]
        return self._database.exec_run(probe)[0] == 0

    def _start_keycloak(self) -> None:
        assert self._network is not None and self._database is not None
        self._issuer_port = 0
        self._issuer = self._client.containers.run(
            KEYCLOAK_IMAGE,
            command=["start-dev", "--import-realm", "--http-relative-path=/"],
            detach=True,
            name=f"{self.name}-kc",
            network=self._network.name,
            ports={"8080/tcp": ("127.0.0.1", 0)},
            volumes={str(REALM_FILE): {"bind": "/opt/keycloak/data/import/master.json", "mode": "ro"}},
            environment={
                "KC_DB": "postgres",
                "KC_DB_URL": f"jdbc:postgresql://{self._database.name}:5432/{POSTGRES_DATABASE}",
                "KC_DB_USERNAME": POSTGRES_USER,
                "KC_DB_PASSWORD": POSTGRES_PASSWORD,
                "KC_BOOTSTRAP_ADMIN_USERNAME": BOOTSTRAP_USER,
                "KC_BOOTSTRAP_ADMIN_PASSWORD": "rehearsal-admin",  # ephemeral issuer, admin API only
                "KC_HEALTH_ENABLED": "true",
                # The dev compose's own lesson for CI capacity: Quarkus sizes
                # its heap at 25% of host RAM — 4 Gi on a runner, for a test
                # realm — and the kernel OOM-kills what the node cannot give.
                # Fixed heap, and the cap around it (heap + metaspace).
                "JAVA_OPTS": "-Xms256m -Xmx512m -Dkeycloak.migration.replace-placeholders=true",
                **realm_placeholder_values(),
            },
            mem_limit="1g",
        )
        # The loopback port Docker picked (ports={...: 0}), read from the
        # container before the readiness poll dials it.
        self._wait(self._read_port, 30.0, "Keycloak never published its listener")
        self._wait(
            lambda: self._get_status(f"{self.issuer_url}{REALM_PATH}") == 200,
            ISSUER_TIMEOUT_SECONDS,
            "Keycloak never served the realm",
        )

    def _read_port(self) -> bool:
        """Capture the published host port from the running container; whether it is there yet."""
        assert self._issuer is not None
        self._issuer.reload()
        bindings = self._issuer.attrs["NetworkSettings"]["Ports"]["8080/tcp"]
        if not bindings:
            return False
        self._issuer_port = int(bindings[0]["HostPort"])
        return True

    def _replay(self, dump: Path) -> None:
        """The restore the chart's Job performs (CHT-147), run by hand on an empty database."""
        assert self._database is not None
        self._database.put_archive("/tmp", _tar({"keycloak-restore.sql.gz": dump.read_bytes()}))
        exit_code, output = self._database.exec_run(
            ["sh", "-c", "zcat /tmp/keycloak-restore.sql.gz | psql -q -v ON_ERROR_STOP=1"],
            environment={"PGUSER": POSTGRES_USER, "PGPASSWORD": POSTGRES_PASSWORD, "PGDATABASE": POSTGRES_DATABASE},
        )
        if exit_code != 0:
            raise RuntimeError(f"restore failed ({exit_code}): {_text(output)}")

    def _admin_token(self) -> str:
        """A master-realm admin token, kept until near its minute-long expiry."""
        cached, expires = self._admin_cache
        if time.monotonic() < expires - 15 and cached:
            return cached
        body = urllib.parse.urlencode(
            {
                "grant_type": "password",
                "client_id": "admin-cli",
                "username": BOOTSTRAP_USER,
                "password": "rehearsal-admin",
            }
        ).encode()
        token, status, text = self._post_form(f"{self.issuer_url}{TOKEN_PATH}", body)
        if status != 200 or token is None:
            raise AssertionError(f"admin sign-in failed {status}: {text}")
        self._admin_cache = (token, time.monotonic() + 60)
        return token

    def _admin(
        self,
        method: str,
        path: str,
        token: str,
        payload: Any = None,
        *,
        last_path_segment: bool = False,
    ) -> Any:
        """One admin REST call; with last_path_segment, the created resource's id from its Location header."""
        request = urllib.request.Request(  # noqa: S310 - the ephemeral loopback issuer
            f"{self.issuer_url}{path}",
            method=method,
            data=None if payload is None else json.dumps(payload).encode(),
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310 - CA is moot on http
                if last_path_segment:
                    return response.headers["Location"].rstrip("/").rsplit("/", 1)[-1]
                body = response.read()
                return json.loads(body) if body and "json" in response.headers.get("Content-Type", "") else None
        except urllib.error.HTTPError as refused:
            raise AssertionError(f"admin {method} {path} -> {refused.code}: {refused.read().decode()}") from refused

    def _post_form(self, url: str, body: bytes) -> tuple[str | None, int, str]:
        request = urllib.request.Request(url, data=body, method="POST")  # noqa: S310 - the loopback issuer
        try:
            with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310
                answer = json.load(response)
                return answer.get("access_token"), response.status, ""
        except urllib.error.HTTPError as refused:
            return None, refused.code, refused.read().decode(errors="replace")
        except urllib.error.URLError:
            return None, _REFUSED, ""

    def _get_status(self, url: str) -> int:
        try:
            with urllib.request.urlopen(url, timeout=10) as response:  # noqa: S310 - the loopback issuer
                return response.status
        except urllib.error.HTTPError as refused:
            return refused.code
        except OSError:
            return 0

    def _wait(self, ready: Callable[[], bool], timeout: float, message: str) -> None:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                if ready():
                    return
            except Exception:  # noqa: BLE001 - any failed poll is "not yet", the timeout names it
                pass
            time.sleep(2)
        raise TimeoutError(f"{message} within {timeout}s")


def realm_placeholder_values() -> dict[str, str]:
    """The realm asset's ``${VAR}`` values, and only those, from the project's decrypted ``.env`` (DD-942).

    Reading the project's own file keeps the rehearsal on the asset production installs: the writer's
    password it signs in with is the realm file's declared one, not a fixture. Picking exactly the names
    the asset names keeps every other secret of the dev environment out of the ephemeral container.
    """
    dotenv.load_dotenv(KEYCLOAK_ENV, override=False)
    needed = set(re.findall(r"\$\{([A-Z][A-Z0-9_]*)\}", REALM_FILE.read_text()))
    missing = needed - os.environ.keys()
    if missing:
        raise AssertionError(f"{KEYCLOAK_ENV} declares no {sorted(missing)} — nx decrypt ran?")
    return {name: os.environ[name] for name in needed}


def console_password() -> str:
    """A throwaway password for the console-made user (secrets, not the realm's)."""
    return f"R3hearsal!{secrets.token_hex(8)}"


def _text(output: bytes | Iterator[bytes]) -> str:
    """An exec_run result's output as text, whether the SDK returned bytes or chunks."""
    joined = output if isinstance(output, bytes) else b"".join(output)
    return joined.decode(errors="replace")


def _tar(files: dict[str, bytes]) -> bytes:
    """A tar image for ``put_archive`` — the docker SDK's shape for putting bytes into a container."""
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w") as archive:
        for name, payload in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(payload)
            archive.addfile(info, io.BytesIO(payload))
    return out.getvalue()
