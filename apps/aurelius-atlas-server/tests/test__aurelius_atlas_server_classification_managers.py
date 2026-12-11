"""Who manages classifications (7.66, CLD-14, DD-1009): administrators, or stewards too, per tenant.

Apache Atlas grants type changes by one privilege per action, whatever the kind; letting stewards change
classification definitions and nothing else is Aurelius's own (DV-213), so the expected answers are the spec's.
Tokens come from the fake identity provider: the server's client roles while tenancy is off, the organization's
groups while it is on.
"""

from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Any

import httpx2 as httpx
import pytest
from aurelius_atlas_server import ServerSettings, create_app
from aurelius_atlas_server.authentication import User
from aurelius_atlas_server.authorization import CLASSIFICATION_DEF_PRIVILEGES, AtlasPrivilege, privileges
from aurelius_atlas_server.tenancy import ClassificationManagers, Tenancy
from aurelius_atlas_store_es.testing.fake import FakeClient
from fake_issuer import FakeIssuer

A = "aurelius_atlas_server.authorization"
T = "aurelius_atlas_server.routes.types"
PERMISSIONS = "/api/aurelius/v1/permissions"
TYPES = "/api/atlas/v2/types"
STEWARD = ("atlas-read", "atlas-write")
ADMINISTRATOR = ("atlas-read", "atlas-write", "atlas-types", "atlas-admin")
STEWARD_GROUPS = ["/atlas-read", "/atlas-write"]
CLASSIFICATION = {"classificationDefs": [{"name": "c_stewarded", "superTypes": [], "attributeDefs": []}]}
ENTITY = {"entityDefs": [{"name": "t_stewarded", "superTypes": [], "attributeDefs": []}]}


async def client_of(settings: ServerSettings) -> AsyncIterator[httpx.AsyncClient]:
    """A client without credentials of the started application."""
    app = create_app(settings)
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="https://aurelius-atlas") as client:
            yield client


def as_roles(issuer: FakeIssuer, user: str, *roles: str) -> dict[str, str]:
    """The ``Authorization`` header of a token holding these roles of the server's client."""
    return {"Authorization": f"Bearer {issuer.token(user, atlas_roles=roles)}"}


def in_tenant(issuer: FakeIssuer, user: str, tenant: str, groups: list[str], **claims: Any) -> dict[str, str]:  # noqa: ANN401
    """The ``Authorization`` header of a token acting in ``tenant`` with these groups."""
    token = issuer.token(user, atlas_roles=(), organization={tenant: {"groups": groups}}, **claims)
    return {"Authorization": f"Bearer {token}"}


async def manages(client: httpx.AsyncClient, headers: dict[str, str]) -> bool:
    """What the permissions answer says of the user's classifications."""
    answer = await client.get(PERMISSIONS, headers=headers)
    assert answer.status_code == 200, answer.text
    return answer.json()["manageClassifications"]


@pytest.fixture
async def stewarded(settings: ServerSettings, fake_es: FakeClient) -> AsyncIterator[httpx.AsyncClient]:
    """Tenancy off, the deployment letting stewards manage classifications."""
    _ = fake_es
    async for client in client_of(
        settings.model_copy(update={"classification_managers": ClassificationManagers.STEWARDS})
    ):
        yield client


@pytest.fixture
async def tenanted(
    settings: ServerSettings, record_tenants: Callable[..., Awaitable[None]]
) -> AsyncIterator[httpx.AsyncClient]:
    """Tenancy on, the deployment leaving classifications to administrators: acme's record lets its stewards."""
    await record_tenants("acme", classificationManagers="stewards")
    await record_tenants("globex")
    async for client in client_of(settings.model_copy(update={"tenancy_enabled": True, "tenancy_refresh_seconds": 0})):
        yield client


@pytest.mark.covers(f"{A}.privileges", rules=["CLD-14"])
def test__where_stewards_manage_the_write_role_grants_the_classification_definitions() -> None:
    """``atlas-write`` adds the three classification privileges only where stewards manage; a reader gets none."""
    steward = User("s", roles=frozenset(STEWARD))
    assert not privileges(steward) & CLASSIFICATION_DEF_PRIVILEGES
    assert privileges(steward, stewards_manage=True) >= CLASSIFICATION_DEF_PRIVILEGES
    assert AtlasPrivilege.TYPE_CREATE not in privileges(steward, stewards_manage=True)
    assert (
        not privileges(User("r", roles=frozenset({"atlas-read"})), stewards_manage=True) & CLASSIFICATION_DEF_PRIVILEGES
    )
    assert privileges(None, stewards_manage=True) == frozenset()


@pytest.mark.covers(
    "aurelius_atlas_server.tenancy.Tenancy.stewards_manage_classifications",
    "aurelius_atlas_server.tenants.TenantDirectory.load",
    rules=["CLD-14"],
)
def test__the_operator_organization_follows_the_deployments_choice() -> None:
    """The operator organization has no record: the deployment's choice holds there; a tenant is listed or not."""
    tenancy = Tenancy(
        classification_managers=ClassificationManagers.STEWARDS, steward_classifications=frozenset({"acme"})
    )
    assert tenancy.stewards_manage_classifications("operators")
    assert tenancy.stewards_manage_classifications("acme")
    assert not tenancy.stewards_manage_classifications("globex")
    assert not Tenancy().stewards_manage_classifications("operators")


@pytest.mark.covers(
    "aurelius_atlas_server.routes.permissions.permissions",
    "aurelius_atlas_server.routes.permissions.manages_classifications",
    f"{A}.authorizer",
    f"{A}.stewards_manage_classifications",
    f"{T}.create_typedefs",
    f"{T}.delete_typedef_by_name",
    rules=["CLD-03", "CLD-14"],
)
async def test__by_default_only_administrators_manage_classifications(
    client: httpx.AsyncClient, issuer: FakeIssuer
) -> None:
    """With the deployment's default a steward may not create a classification; an administrator may."""
    steward = as_roles(issuer, "sam", *STEWARD)
    administrator = as_roles(issuer, "ann", *ADMINISTRATOR)
    assert (await manages(client, steward), await manages(client, administrator)) == (False, True)
    refused = await client.post(f"{TYPES}/typedefs", json=CLASSIFICATION, headers=steward)
    assert (refused.status_code, refused.json()["errorMessage"]) == (
        403,
        "sam is not authorized to perform create classification-def c_stewarded",
    )
    assert (await client.post(f"{TYPES}/typedefs", json=CLASSIFICATION, headers=administrator)).status_code == 200
    gone = await client.delete(f"{TYPES}/typedef/name/c_stewarded", headers=steward)
    assert gone.status_code == 403


@pytest.mark.covers(
    f"{T}.create_typedefs",
    f"{T}.update_typedefs",
    f"{T}.delete_typedefs",
    f"{T}.delete_typedef_by_name",
    "aurelius_atlas_server.routes.permissions.permissions",
    rules=["CLD-14"],
)
async def test__where_stewards_manage_a_steward_changes_classifications_and_nothing_else(
    stewarded: httpx.AsyncClient, issuer: FakeIssuer
) -> None:
    """A steward creates, renames and deletes a classification, but no other kind; a reader still may not."""
    steward = as_roles(issuer, "sam", *STEWARD)
    reader = as_roles(issuer, "rea", "atlas-read")
    assert (await manages(stewarded, steward), await manages(stewarded, reader)) == (True, False)
    created = await stewarded.post(f"{TYPES}/typedefs", json=CLASSIFICATION, headers=steward)
    assert created.status_code == 200, created.text
    renamed = {
        "classificationDefs": [{**created.json()["classificationDefs"][0], "options": {"displayName.en-US": "Kept"}}]
    }
    assert (await stewarded.put(f"{TYPES}/typedefs", json=renamed, headers=steward)).status_code == 200
    entity = await stewarded.post(f"{TYPES}/typedefs", json=ENTITY, headers=steward)
    assert (entity.status_code, entity.json()["errorMessage"]) == (
        403,
        "sam is not authorized to perform create entity-def t_stewarded",
    )
    mixed = {**CLASSIFICATION, **ENTITY}
    assert (await stewarded.request("DELETE", f"{TYPES}/typedefs", json=mixed, headers=steward)).status_code == 403
    assert (await stewarded.delete(f"{TYPES}/typedef/name/c_stewarded", headers=reader)).status_code == 403
    assert (await stewarded.delete(f"{TYPES}/typedef/name/c_stewarded", headers=steward)).status_code == 204


@pytest.mark.covers(
    f"{A}.stewards_manage_classifications",
    "aurelius_atlas_server.tenants.TenantDirectory.load",
    rules=["CLD-11", "CLD-14"],
)
async def test__each_tenant_chooses_who_manages_its_classifications(
    tenanted: httpx.AsyncClient, issuer: FakeIssuer
) -> None:
    """The acme record lets its stewards; globex has no choice, so the deployment's administrators-only holds."""
    acme = in_tenant(issuer, "sam", "acme", STEWARD_GROUPS)
    globex = in_tenant(issuer, "sam", "globex", STEWARD_GROUPS)
    assert (await manages(tenanted, acme), await manages(tenanted, globex)) == (True, False)
    assert (await tenanted.post(f"{TYPES}/typedefs", json=CLASSIFICATION, headers=acme)).status_code == 200
    assert (await tenanted.post(f"{TYPES}/typedefs", json=CLASSIFICATION, headers=globex)).status_code == 403
