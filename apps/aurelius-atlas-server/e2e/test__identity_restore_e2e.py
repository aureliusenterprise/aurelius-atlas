"""The identity restore rehearsal (RSR-01..04, FND-002 Step C, ADR 026 R2).

A backup nobody has restored is a hope. FND-002's closing evidence is not a rendered restore Job and not a
realm export — it is a person the realm file never named signing in on a cluster brought back from the
dump (DD-940). This suite is that sign-in: it builds a Keycloak and a Postgres of its own, makes a user
through the admin API the way an administrator makes one in the console, loses the database volume, replays
the newest dump, starts Keycloak over the restored data, and signs in as that user — then lets the Atlas
server's own verifier and one catalogue read confirm the token (DD-942).

The negative control runs the same loss with no dump replayed: there the console-made user is refused and
the realm-declared user still signs in, which is what makes the positive run's token mean the dump rather
than the realm file. The probe of 2026-11-30 showed Keycloak logs ``Realm 'master' already exists. Import
skipped`` on a restored database, so without the control the positive run proves nothing.
"""

import os
import shutil
import tempfile
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager, contextmanager
from pathlib import Path

import httpx2 as httpx
import pytest
from aurelius_atlas_auth import AuthConfig, KeycloakAuth
from aurelius_atlas_model.instance import AtlasEntitiesWithExtInfo, AtlasEntity, EntityOperation
from aurelius_atlas_model.typedef import AtlasEntityDef, AtlasTypesDef
from aurelius_atlas_server import ServerSettings, create_app
from aurelius_atlas_server.settings import ENV_PREFIX
from aurelius_atlas_server_client import AtlasClient
from aurelius_atlas_store_es.settings import StoreSettings
from aurelius_atlas_store_es.testing.container import elasticsearch_container
from identity_restore import IdentityCluster, SigninError, console_password, realm_placeholder_values

PROJECT = Path(__file__).resolve().parents[1]
CONSOLE_USER = "rehearsal-console-user"
TYPE = "identity_rehearsal_dataset"
CLIENT_ROLES = ["atlas-read", "atlas-write", "atlas-types"]
"""What the recovered user needs of the server's client (AUZ-02): to write a type and read the catalogue back."""


@contextmanager
def _cluster(name: str) -> Iterator[IdentityCluster]:
    """A rehearsal cluster with its dump directory, removed at the test's end — containers, volume, and all."""
    dump_dir = Path(tempfile.mkdtemp(prefix="aurelius-atlas-identity-"))
    dump_dir.chmod(0o777)
    cluster = IdentityCluster(dump_dir=dump_dir, name=name)
    try:
        cluster.start()
        yield cluster
    finally:
        cluster.close()
        shutil.rmtree(dump_dir, ignore_errors=True)


def _declared_password() -> str:
    """The writer's password from the realm's own ``.env`` — the declared user, not a fixture (DD-942)."""
    return realm_placeholder_values()["DEV_USER_WRITER_PASSWORD"]


def _server_settings(store: StoreSettings, cluster: IdentityCluster) -> ServerSettings:
    """A server on ``store`` that verifies the ephemeral issuer's tokens; nothing else scheduled (DD-942).

    The in-process server is configured here alone, the restore e2e's rule: the project's ``.env`` names
    the dev store and the dev Keycloak, and this rehearsal runs on neither (DD-223).
    """
    return ServerSettings.model_validate(
        {
            "elasticsearch_hosts": [str(host) for host in store.hosts],
            "elasticsearch_password": store.password.get_secret_value(),
            "elasticsearch_ca_certs": store.ca_certs,
            "tls_cert_file": PROJECT / "certs/aurelius-atlas-server.pem",
            "tls_key_file": PROJECT / "certs/aurelius-atlas-server-key.pem",
            "tasks_enabled": False,
            "metrics_persist_interval_minutes": 0,
            "auth_server_url": cluster.issuer_url,
            "auth_client_secret": realm_placeholder_values()["ATLAS_SERVER_CLIENT_SECRET"],
            "auth_audiences": ["aurelius"],
        }
    )


def _verifier(cluster: IdentityCluster) -> KeycloakAuth:
    """The server's own token verifier, pointed at the ephemeral issuer (the chain's last step, DD-942)."""
    return KeycloakAuth(
        AuthConfig(
            server_url=cluster.issuer_url,
            realm="master",
            audience="aurelius-atlas-server",
            extra_audiences=("aurelius",),
        )
    )


@asynccontextmanager
async def _server_on(store: StoreSettings, cluster: IdentityCluster, token: str) -> AsyncIterator[AtlasClient]:
    """The server started in-process on ``store``, and a typed client carrying ``token``."""
    app = create_app(_server_settings(store, cluster))
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="https://aurelius-atlas", timeout=60) as http:
            yield AtlasClient(http, token)


async def _write_catalogue(api: AtlasClient) -> str:
    """A type and one entity of it; the entity's guid."""
    typedefs = AtlasTypesDef(entity_defs=[AtlasEntityDef(name=TYPE, super_types=["DataSet"])])
    await api.types.create_typedefs(typedefs)
    entities = AtlasEntitiesWithExtInfo(
        entities=[AtlasEntity(type_name=TYPE, attributes={"qualifiedName": "rehearsal@identity", "name": "identity"})]
    )
    created = await api.entity.create_or_update_bulk(entities)
    assert created.mutated_entities is not None
    (entity,) = created.mutated_entities[EntityOperation.CREATE]
    assert entity.guid is not None
    return entity.guid


# impact=severe, likelihood=low (the identity path moves rarely between increments)
@pytest.mark.high
@pytest.mark.covers(
    "aurelius_atlas_auth.auth.KeycloakAuth.verify",
    "aurelius_atlas_server_client.client.EntityApi.by_guid",
    rules=["RSR-01", "RSR-02", "RSR-03"],
)
async def test__a_console_made_user_signs_in_on_a_cluster_brought_back_from_a_dump(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Dump, lose, replay, boot: the user the realm file never named signs in and reads the catalogue."""
    for name in [name for name in os.environ if name.startswith(ENV_PREFIX)]:
        monkeypatch.delenv(name)
    password = console_password()

    with _cluster("rehearsal-restore") as cluster, elasticsearch_container() as store:
        cluster.sign_in("aurelius-writer", _declared_password())  # RSR-01: the declared user
        # The realm maps email to username, so the login name is the email the admin stored, not the name given.
        login = cluster.create_console_user(CONSOLE_USER, password, CLIENT_ROLES)
        cluster.sign_in(login, password)  # RSR-02: made on the running cluster

        async with _server_on(store, cluster, cluster.sign_in(login, password)) as api:
            guid = await _write_catalogue(api)

        dump = cluster.dump()

        cluster.lose_database()
        cluster.rebuild(dump)

        token = cluster.sign_in(login, password)  # RSR-03: the sign-in FND-002 asks for
        verifier = _verifier(cluster)
        try:
            claims = verifier.verify(token)
        finally:
            verifier.close()
        assert claims["sub"]
        async with _server_on(store, cluster, token) as api:
            answered = await api.entity.by_guid(guid)
        assert answered.entity is not None
        assert answered.entity.attributes is not None
        assert answered.entity.attributes["qualifiedName"] == "rehearsal@identity"


# impact=severe, likelihood=low (the identity path moves rarely between increments)
@pytest.mark.high
@pytest.mark.covers("aurelius_atlas_auth.auth.KeycloakAuth.verify", rules=["RSR-04"])
def test__without_a_dump_the_console_made_user_is_gone_and_the_declared_one_stays() -> None:
    """The negative control (RSR-04): rebuilt from the realm file alone, the console user cannot sign in.

    Without this, a passing positive run could mean the realm import brought the user back — Keycloak logs
    ``Realm 'master' already exists. Import skipped`` on a restored database, so the import runs either way
    and proves nothing on its own (DD-940).
    """
    password = console_password()
    with _cluster("rehearsal-no-dump") as cluster:
        cluster.sign_in("aurelius-writer", _declared_password())
        login = cluster.create_console_user(CONSOLE_USER, password, CLIENT_ROLES)
        cluster.sign_in(login, password)

        cluster.lose_database()
        cluster.rebuild(dump=None)

        with pytest.raises(SigninError) as refused:
            cluster.sign_in(login, password)
        assert refused.value.status == 400  # Keycloak's bad_password for an unknown user
        cluster.sign_in("aurelius-writer", _declared_password())  # the declared user still signs in
