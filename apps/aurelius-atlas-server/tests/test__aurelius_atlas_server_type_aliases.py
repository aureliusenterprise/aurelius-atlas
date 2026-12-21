"""The tenant's curated type alias vocabulary (7.72, TAL-01..TAL-06).

Each entry names a base entity type and an alias, with its own GUID. The routes read and write the
tenant's own ``type-aliases`` index through its store set. Readers can list entries, and the role
``atlas-aliases`` gates every change.
"""

from collections.abc import AsyncIterator, Awaitable, Callable
from uuid import uuid4

import httpx2 as httpx
import pytest
from aurelius_atlas_server import ServerSettings, create_app
from aurelius_atlas_server.authentication import User
from aurelius_atlas_server.authorization import AtlasPrivilege, privileges
from fake_issuer import FakeIssuer

A = "aurelius_atlas_server.authorization"
R = "aurelius_atlas_server.routes.type_aliases"
ALIASES = "/api/aurelius/v1/type-aliases"
TYPEDEFS = "/api/atlas/v2/types/typedefs"
ALIAS_ROLES = ("atlas-read", "atlas-aliases")
TYPE_ROLES = ("atlas-read", "atlas-types")


def as_roles(issuer: FakeIssuer, user: str, *roles: str) -> dict[str, str]:
    """The ``Authorization`` header of a token holding these roles of the server's client."""
    return {"Authorization": f"Bearer {issuer.token(user, atlas_roles=roles)}"}


async def create_type(client: httpx.AsyncClient, headers: dict[str, str], name: str) -> None:
    """Create one entity type for the alias vocabulary tests."""
    response = await client.post(
        TYPEDEFS,
        json={"entityDefs": [{"name": name, "superTypes": [], "attributeDefs": []}]},
        headers=headers,
    )
    assert response.status_code == 200


@pytest.fixture
async def entity_types(client: httpx.AsyncClient, issuer: FakeIssuer) -> None:
    """Two entity types, so aliases can be compared within and across base types."""
    headers = as_roles(issuer, "type-admin", *TYPE_ROLES)
    await create_type(client, headers, "t_dataset")
    await create_type(client, headers, "t_process")


@pytest.fixture
async def tenanted(
    settings: ServerSettings, record_tenants: Callable[..., Awaitable[None]]
) -> AsyncIterator[httpx.AsyncClient]:
    """Tenancy on, with the tenant acme."""
    await record_tenants("acme", "globex")
    app = create_app(settings.model_copy(update={"tenancy_enabled": True, "tenancy_refresh_seconds": 0}))
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="https://aurelius-atlas") as client:
            yield client


@pytest.mark.covers(f"{A}.privileges", rules=["TAL-06"])
def test__the_role_grants_the_type_alias_privileges() -> None:
    """Readers and alias managers can list aliases; only alias managers can change them."""
    reader = privileges(User("r", roles=frozenset({"atlas-read"})))
    assert AtlasPrivilege.TYPE_ALIAS_READ in reader
    assert AtlasPrivilege.TYPE_ALIAS_CREATE not in reader
    granted = privileges(User("a", roles=frozenset({"atlas-aliases"})))
    assert granted == {
        AtlasPrivilege.TYPE_ALIAS_READ,
        AtlasPrivilege.TYPE_ALIAS_CREATE,
        AtlasPrivilege.TYPE_ALIAS_UPDATE,
        AtlasPrivilege.TYPE_ALIAS_DELETE,
    }


@pytest.mark.covers(
    f"{R}.list_type_aliases", f"{R}.create_type_alias", f"{R}.delete_type_alias", rules=["TAL-02", "TAL-03", "TAL-05"]
)
async def test__a_holder_lists_adds_and_removes_aliases(
    client: httpx.AsyncClient,
    issuer: FakeIssuer,
    entity_types: None,  # noqa: ARG001 - fixture setup
) -> None:
    """The holder adds aliases, lists them by type and text, and removes one by GUID."""
    holder = as_roles(issuer, "cara", *ALIAS_ROLES)
    assert (await client.get(ALIASES, headers=holder)).json() == {"aliases": []}
    kafka = await client.post(ALIASES, json={"typeName": "t_dataset", "alias": "Kafka Topic"}, headers=holder)
    postgres = await client.post(ALIASES, json={"typeName": "t_dataset", "alias": "Postgres Table"}, headers=holder)
    assert kafka.status_code == postgres.status_code == 200
    assert (await client.get(ALIASES, headers=holder)).json() == {
        "aliases": [kafka.json()["aliases"][0], postgres.json()["aliases"][0]]
    }
    duplicate = await client.post(ALIASES, json={"typeName": "t_dataset", "alias": "kafka topic"}, headers=holder)
    assert (duplicate.status_code, duplicate.json()["errorCode"]) == (409, "AURELIUS-409-00-003")
    same_alias_other_type = await client.post(
        ALIASES, json={"typeName": "t_process", "alias": "Kafka Topic"}, headers=holder
    )
    assert same_alias_other_type.status_code == 200
    assert (await client.delete(f"{ALIASES}/{kafka.json()['aliases'][0]['guid']}", headers=holder)).status_code == 204
    assert (await client.get(ALIASES, headers=holder)).json() == {
        "aliases": [postgres.json()["aliases"][0], same_alias_other_type.json()["aliases"][0]]
    }
    missing = await client.delete(f"{ALIASES}/{uuid4()}", headers=holder)
    assert (missing.status_code, missing.json()["errorCode"]) == (404, "AURELIUS-404-00-003")


@pytest.mark.covers(f"{R}.rename_type_alias", rules=["TAL-10"])
async def test__a_holder_renames_an_alias(
    client: httpx.AsyncClient,
    issuer: FakeIssuer,
    entity_types: None,  # noqa: ARG001 - fixture setup
) -> None:
    """The holder renames an alias by GUID; a duplicate or missing GUID is refused."""
    holder = as_roles(issuer, "cara", *ALIAS_ROLES)
    kafka = await client.post(ALIASES, json={"typeName": "t_dataset", "alias": "Kafka Topic"}, headers=holder)
    postgres = await client.post(ALIASES, json={"typeName": "t_dataset", "alias": "Postgres Table"}, headers=holder)
    guid = kafka.json()["aliases"][0]["guid"]
    renamed = await client.put(f"{ALIASES}/{guid}", json={"alias": "Kafka Stream"}, headers=holder)
    assert renamed.status_code == 200
    assert renamed.json()["aliases"][0]["guid"] == guid
    assert renamed.json()["aliases"][0]["typeName"] == "t_dataset"
    assert (await client.get(ALIASES, headers=holder)).json() == {
        "aliases": [renamed.json()["aliases"][0], postgres.json()["aliases"][0]]
    }
    duplicate = await client.put(f"{ALIASES}/{guid}", json={"alias": "postgres table"}, headers=holder)
    assert (duplicate.status_code, duplicate.json()["errorCode"]) == (409, "AURELIUS-409-00-003")
    assert (await client.get(ALIASES, headers=holder)).json() == {
        "aliases": [renamed.json()["aliases"][0], postgres.json()["aliases"][0]]
    }
    missing = await client.put(f"{ALIASES}/{uuid4()}", json={"alias": "Other"}, headers=holder)
    assert (missing.status_code, missing.json()["errorCode"]) == (404, "AURELIUS-404-00-003")


@pytest.mark.covers(f"{R}.rename_type_alias", f"{R}.delete_type_alias", rules=["TAL-05", "TAL-10"])
async def test__an_uppercase_path_guid_resolves_the_stored_entry(
    client: httpx.AsyncClient,
    issuer: FakeIssuer,
    entity_types: None,  # noqa: ARG001 - fixture setup
) -> None:
    """PUT and DELETE address the stored entry by GUID case-insensitively (DD-1047)."""
    holder = as_roles(issuer, "cara", *ALIAS_ROLES)
    kafka = await client.post(ALIASES, json={"typeName": "t_dataset", "alias": "Kafka Topic"}, headers=holder)
    guid = kafka.json()["aliases"][0]["guid"]

    renamed = await client.put(f"{ALIASES}/{guid.upper()}", json={"alias": "Kafka Stream"}, headers=holder)
    assert renamed.status_code == 200
    assert renamed.json()["aliases"][0]["guid"] == guid
    assert renamed.json()["aliases"][0]["alias"] == "Kafka Stream"

    removed = await client.delete(f"{ALIASES}/{guid.upper()}", headers=holder)
    assert removed.status_code == 204
    assert (await client.get(ALIASES, headers=holder)).json() == {"aliases": []}


@pytest.mark.covers(f"{R}.create_type_alias", rules=["TAL-03"])
async def test__a_blank_alias_is_refused(
    client: httpx.AsyncClient,
    issuer: FakeIssuer,
    entity_types: None,  # noqa: ARG001 - fixture setup
) -> None:
    """A blank alias is a bad request."""
    holder = as_roles(issuer, "cara", *ALIAS_ROLES)
    refused = await client.post(ALIASES, json={"typeName": "t_dataset", "alias": "   "}, headers=holder)
    assert refused.status_code == 400


@pytest.mark.covers(f"{R}.create_type_alias", rules=["TAL-03"])
async def test__an_unknown_base_type_is_refused(client: httpx.AsyncClient, issuer: FakeIssuer) -> None:
    """An alias cannot exist without a registered base entity type."""
    holder = as_roles(issuer, "cara", *ALIAS_ROLES)
    refused = await client.post(ALIASES, json={"typeName": "missing", "alias": "Kafka Topic"}, headers=holder)
    assert (refused.status_code, refused.json()["errorCode"]) == (404, "ATLAS-404-00-001")


@pytest.mark.covers(f"{R}.list_type_aliases", f"{R}.create_type_alias", rules=["TAL-06"])
async def test__a_reader_can_list_but_a_steward_without_the_role_cannot_write(
    client: httpx.AsyncClient, issuer: FakeIssuer
) -> None:
    """The reader role lists aliases; only ``atlas-aliases`` holders manage the vocabulary."""
    steward = as_roles(issuer, "sam", "atlas-read", "atlas-write")
    assert (await client.get(ALIASES, headers=steward)).status_code == 200
    assert (await client.post(ALIASES, json={"alias": "Kafka Topic"}, headers=steward)).status_code == 403


@pytest.mark.covers(
    f"{R}.list_type_aliases",
    f"{R}.create_type_alias",
    f"{R}.rename_type_alias",
    f"{R}.delete_type_alias",
    rules=["TAL-06"],
)
async def test__a_refusal_names_the_complete_type_alias_action(client: httpx.AsyncClient, issuer: FakeIssuer) -> None:
    """Each route's refusal names one formatted action, without a trailing-space join."""
    nobody = as_roles(issuer, "nobody")
    guid = str(uuid4())
    for response, action in (
        (await client.get(ALIASES, headers=nobody), "read type aliases"),
        (
            await client.post(ALIASES, json={"typeName": "t_dataset", "alias": "Kafka Topic"}, headers=nobody),
            "create type alias Kafka Topic",
        ),
        (
            await client.put(f"{ALIASES}/{guid}", json={"alias": "Kafka Stream"}, headers=nobody),
            f"rename type alias {guid}",
        ),
        (await client.delete(f"{ALIASES}/{guid}", headers=nobody), f"delete type alias {guid}"),
    ):
        assert (response.status_code, response.json()["errorMessage"]) == (
            403,
            f"nobody is not authorized to perform {action}",
        )


@pytest.mark.covers(f"{R}.list_type_aliases", f"{R}.create_type_alias", rules=["TAL-01", "TAL-06"])
async def test__in_a_tenant_the_group_grants_the_role_and_the_vocabulary_is_its_own(
    tenanted: httpx.AsyncClient, issuer: FakeIssuer
) -> None:
    """The tenant's ``/atlas-aliases`` group grants the role there; another tenant sees its own vocabulary."""

    def member(user: str, tenant: str, *groups: str) -> dict[str, str]:
        token = issuer.token(user, atlas_roles=(), organization={tenant: {"groups": list(groups)}})
        return {"Authorization": f"Bearer {token}"}

    acme = member("cara", "acme", "/atlas-read", "/atlas-aliases", "/atlas-types")
    globex = member("gina", "globex", "/atlas-read", "/atlas-aliases", "/atlas-types")
    steward = member("sam", "acme", "/atlas-read", "/atlas-write")
    await create_type(tenanted, acme, "t_dataset")
    assert (
        await tenanted.post(ALIASES, json={"typeName": "t_dataset", "alias": "Kafka Topic"}, headers=steward)
    ).status_code == 403
    created = await tenanted.post(ALIASES, json={"typeName": "t_dataset", "alias": "Kafka Topic"}, headers=acme)
    assert created.status_code == 200
    assert (await tenanted.get(ALIASES, headers=acme)).json() == {"aliases": created.json()["aliases"]}
    assert (await tenanted.get(ALIASES, headers=globex)).json() == {"aliases": []}
