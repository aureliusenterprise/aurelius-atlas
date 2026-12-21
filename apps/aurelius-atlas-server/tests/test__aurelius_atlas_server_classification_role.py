"""The ``atlas-classifications`` role (7.66, CLD-14, DD-1009): classification definitions, and no other kind.

Apache Atlas grants type changes by one privilege per action, whatever the kind; a role that changes classification
definitions alone is Aurelius's own (DV-213), so the expected answers are the spec's. Tokens come from the fake
identity provider: the server's client roles while tenancy is off, the organization's groups while it is on.
"""

from collections.abc import AsyncIterator, Awaitable, Callable

import httpx2 as httpx
import pytest
from aurelius_atlas_server import ServerSettings, create_app
from aurelius_atlas_server.authentication import User
from aurelius_atlas_server.authorization import AtlasPrivilege, privileges
from fake_issuer import FakeIssuer

A = "aurelius_atlas_server.authorization"
T = "aurelius_atlas_server.routes.types"
TYPES = "/api/atlas/v2/types"
CLASSIFIER = ("atlas-read", "atlas-write", "atlas-classifications")
CLASSIFICATION = {"classificationDefs": [{"name": "c_role", "superTypes": [], "attributeDefs": []}]}
ENTITY = {"entityDefs": [{"name": "t_role", "superTypes": [], "attributeDefs": []}]}


def as_roles(issuer: FakeIssuer, user: str, *roles: str) -> dict[str, str]:
    """The ``Authorization`` header of a token holding these roles of the server's client."""
    return {"Authorization": f"Bearer {issuer.token(user, atlas_roles=roles)}"}


@pytest.fixture
async def tenanted(
    settings: ServerSettings, record_tenants: Callable[..., Awaitable[None]]
) -> AsyncIterator[httpx.AsyncClient]:
    """Tenancy on, with the tenant acme."""
    await record_tenants("acme")
    app = create_app(settings.model_copy(update={"tenancy_enabled": True, "tenancy_refresh_seconds": 0}))
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="https://aurelius-atlas") as client:
            yield client


@pytest.mark.covers(f"{A}.privileges", rules=["CLD-14"])
def test__the_role_grants_the_classification_definitions_and_reading_types() -> None:
    """``atlas-classifications`` grants the three classification privileges and ``TYPE_READ``, no type change."""
    granted = privileges(User("c", roles=frozenset({"atlas-classifications"})))
    assert granted == {
        AtlasPrivilege.CLASSIFICATION_DEF_CREATE,
        AtlasPrivilege.CLASSIFICATION_DEF_UPDATE,
        AtlasPrivilege.CLASSIFICATION_DEF_DELETE,
        AtlasPrivilege.TYPE_READ,
    }


@pytest.mark.covers(
    f"{T}.create_typedefs",
    f"{T}.update_typedefs",
    f"{T}.delete_typedefs",
    f"{T}.delete_typedef_by_name",
    rules=["CLD-14"],
)
async def test__a_holder_changes_classifications_and_no_other_kind(
    client: httpx.AsyncClient, issuer: FakeIssuer
) -> None:
    """The holder creates, renames and deletes a classification; an entity type, or a mix, is refused, as is a
    steward without the role.
    """  # noqa: D205 - one sentence
    holder = as_roles(issuer, "cara", *CLASSIFIER)
    steward = as_roles(issuer, "sam", "atlas-read", "atlas-write")
    typer = as_roles(issuer, "typer", "atlas-read", "atlas-types")
    refused = await client.post(f"{TYPES}/typedefs", json=CLASSIFICATION, headers=steward)
    assert (refused.status_code, refused.json()["errorMessage"]) == (
        403,
        "sam is not authorized to perform create classification-def c_role",
    )
    created = await client.post(f"{TYPES}/typedefs", json=CLASSIFICATION, headers=holder)
    assert created.status_code == 200, created.text
    renamed = {
        "classificationDefs": [{**created.json()["classificationDefs"][0], "options": {"displayName.en-US": "R"}}]
    }
    assert (await client.put(f"{TYPES}/typedefs", json=renamed, headers=holder)).status_code == 200
    entity = await client.post(f"{TYPES}/typedefs", json=ENTITY, headers=holder)
    assert (entity.status_code, entity.json()["errorMessage"]) == (
        403,
        "cara is not authorized to perform create entity-def t_role",
    )
    mixed = {**CLASSIFICATION, **ENTITY}
    assert (await client.request("DELETE", f"{TYPES}/typedefs", json=mixed, headers=holder)).status_code == 403
    assert (await client.delete(f"{TYPES}/typedef/name/c_role", headers=steward)).status_code == 403
    # atlas-types changes every other kind but not classification definitions (CLD-14).
    assert (await client.post(f"{TYPES}/typedefs", json=CLASSIFICATION, headers=typer)).status_code == 403
    assert (await client.delete(f"{TYPES}/typedef/name/c_role", headers=typer)).status_code == 403
    assert (await client.delete(f"{TYPES}/typedef/name/c_role", headers=holder)).status_code == 204


@pytest.mark.covers(f"{T}.create_typedefs", "aurelius_atlas_server.tenancy.tenant_roles", rules=["CLD-11", "CLD-14"])
async def test__in_a_tenant_the_group_grants_the_role(tenanted: httpx.AsyncClient, issuer: FakeIssuer) -> None:
    """The tenant's ``/atlas-classifications`` group grants the role there; a steward without it is refused."""

    def member(user: str, *groups: str) -> dict[str, str]:
        token = issuer.token(user, atlas_roles=(), organization={"acme": {"groups": list(groups)}})
        return {"Authorization": f"Bearer {token}"}

    holder = member("cara", "/atlas-read", "/atlas-write", "/atlas-classifications")
    steward = member("sam", "/atlas-read", "/atlas-write")
    assert (await tenanted.post(f"{TYPES}/typedefs", json=CLASSIFICATION, headers=steward)).status_code == 403
    assert (await tenanted.post(f"{TYPES}/typedefs", json=CLASSIFICATION, headers=holder)).status_code == 200
