"""The tenant's search ranking routes, ``/api/aurelius/v1/search/ranking`` (16.9a, RNK-01, RNK-03..RNK-06)."""

from collections.abc import AsyncIterator, Awaitable, Callable

import httpx2 as httpx
import pytest
from aurelius_atlas_server import ServerSettings, create_app
from aurelius_atlas_server.authentication import User
from aurelius_atlas_server.authorization import AtlasPrivilege, privileges
from fake_issuer import FakeIssuer

R = "aurelius_atlas_server.routes.search_ranking"
RANKING = "/api/aurelius/v1/search/ranking"
DEFAULTS = {
    "tierMultipliers": {"1": 1.0, "2": 0.7, "3": 0.4, "4": 0.1},
    "textWeight": 1.0,
    "exactNameBonus": 1.0,
    "semanticWeight": 0.6,
    "semanticCandidates": 50,
    "semanticMinimum": 0.5,
}
TUNED = DEFAULTS | {"tierMultipliers": {"1": 2.0, "2": 5.0, "3": 0.4, "4": 0.0}, "semanticCandidates": 20}


def as_roles(issuer: FakeIssuer, user: str, *roles: str) -> dict[str, str]:
    """The ``Authorization`` header of a token holding these roles of the server's client."""
    return {"Authorization": f"Bearer {issuer.token(user, atlas_roles=roles)}"}


@pytest.fixture
async def tenanted(
    settings: ServerSettings, record_tenants: Callable[..., Awaitable[None]]
) -> AsyncIterator[httpx.AsyncClient]:
    """Tenancy on, with the tenants acme and globex."""
    await record_tenants("acme", "globex")
    app = create_app(settings.model_copy(update={"tenancy_enabled": True, "tenancy_refresh_seconds": 0}))
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="https://aurelius-atlas") as client:
            yield client


@pytest.mark.covers("aurelius_atlas_server.authorization.privileges", rules=["RNK-06"])
def test__atlas_admin_alone_grants_the_ranking_privilege() -> None:
    """RNK-06: ``atlas-admin`` grants ``SEARCH_RANKING_MANAGE``; reading, writing and aliasing do not."""
    assert AtlasPrivilege.SEARCH_RANKING_MANAGE in privileges(User("a", roles=frozenset({"atlas-admin"})))
    others = frozenset({"atlas-read", "atlas-write", "atlas-types", "atlas-aliases", "atlas-classifications"})
    assert AtlasPrivilege.SEARCH_RANKING_MANAGE not in privileges(User("s", roles=others))


@pytest.mark.covers(f"{R}.get_ranking", f"{R}.put_ranking", f"{R}.delete_ranking", rules=["RNK-03", "RNK-04", "RNK-05"])
async def test__an_admin_reads_tunes_and_resets_the_ranking(client: httpx.AsyncClient, issuer: FakeIssuer) -> None:
    """RNK-03..05: the defaults first; a stored set answers back; a reset returns to the defaults."""
    admin = as_roles(issuer, "ada", "atlas-read", "atlas-admin")
    first = (await client.get(RANKING, headers=admin)).json()
    assert first["factors"] == DEFAULTS
    assert first["defaults"] == DEFAULTS
    assert set(first["tiers"]) == {"1", "2", "3", "4"}

    stored = await client.put(RANKING, json=TUNED, headers=admin)
    assert stored.status_code == 200
    assert stored.json()["factors"] == TUNED
    assert (await client.get(RANKING, headers=admin)).json()["factors"] == TUNED

    reset = await client.delete(RANKING, headers=admin)
    assert reset.json()["factors"] == DEFAULTS
    assert (await client.get(RANKING, headers=admin)).json()["factors"] == DEFAULTS


@pytest.mark.covers(f"{R}.put_ranking", rules=["RNK-04"])
async def test__a_bad_set_is_refused_and_stores_nothing(client: httpx.AsyncClient, issuer: FakeIssuer) -> None:
    """RNK-04: 400 in the Aurelius shape with one message per problem; the stored set stays."""
    admin = as_roles(issuer, "ada", "atlas-read", "atlas-admin")
    body = {key: value for key, value in TUNED.items() if key != "textWeight"} | {"semanticMinimum": 2}
    refused = await client.put(RANKING, json=body, headers=admin)
    assert refused.status_code == 400
    assert refused.json()["errorCode"] == "AURELIUS-400-00-002"
    assert refused.json()["messages"] == ["Missing factor: textWeight", "semanticMinimum must be a number from 0 to 1"]
    assert (await client.get(RANKING, headers=admin)).json()["factors"] == DEFAULTS


@pytest.mark.covers(f"{R}.get_ranking", f"{R}.put_ranking", f"{R}.delete_ranking", rules=["RNK-06"])
async def test__without_atlas_admin_every_route_answers_403(client: httpx.AsyncClient, issuer: FakeIssuer) -> None:
    """RNK-06: a steward may neither read nor change the ranking."""
    steward = as_roles(issuer, "sam", "atlas-read", "atlas-write", "atlas-aliases")
    assert (await client.get(RANKING, headers=steward)).status_code == 403
    assert (await client.put(RANKING, json=TUNED, headers=steward)).status_code == 403
    assert (await client.delete(RANKING, headers=steward)).status_code == 403


@pytest.mark.covers(f"{R}.put_ranking", f"{R}.get_ranking", rules=["RNK-01", "RNK-06"])
async def test__each_tenant_has_its_own_factors_and_its_admin_group_grants_them(
    tenanted: httpx.AsyncClient, issuer: FakeIssuer
) -> None:
    """RNK-01, RNK-06: acme's ``/atlas-admin`` tunes acme alone; a member without the group is refused."""

    def member(user: str, tenant: str, *groups: str) -> dict[str, str]:
        token = issuer.token(user, atlas_roles=(), organization={tenant: {"groups": list(groups)}})
        return {"Authorization": f"Bearer {token}"}

    acme = member("cara", "acme", "/atlas-read", "/atlas-admin")
    globex = member("gina", "globex", "/atlas-read", "/atlas-admin")
    steward = member("sam", "acme", "/atlas-read", "/atlas-write")
    assert (await tenanted.put(RANKING, json=TUNED, headers=acme)).status_code == 200
    assert (await tenanted.get(RANKING, headers=acme)).json()["factors"] == TUNED
    assert (await tenanted.get(RANKING, headers=globex)).json()["factors"] == DEFAULTS
    assert (await tenanted.get(RANKING, headers=steward)).status_code == 403
