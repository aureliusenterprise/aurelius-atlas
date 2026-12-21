"""Tenant-scoped stores (TSS-01 to TSS-08): each tenant's own indices and type registry, read by its requests.

Apache Atlas has no tenants (ADR 063); the expected answers are the spec's. Tokens come from the fake identity
provider (``fake_issuer``), with the organization claim Keycloak's Organization Group Membership mapper writes.
"""

import asyncio
import json
from collections.abc import AsyncIterator, Awaitable, Callable
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx2 as httpx
import pytest
from aurelius_atlas_core.index_setup import INDEX_PREFIX
from aurelius_atlas_server import ServerSettings, create_app
from aurelius_atlas_server.errors import AtlasError, AtlasErrorCode
from aurelius_atlas_server.tenancy import Tenancy
from aurelius_atlas_server.tenant_stores import (
    TenantStoreSets,
    index_prefix,
    load_models,
    store_aliases,
    stores,
    tenant_prefix,
)
from aurelius_atlas_server.tenants import TENANTS_INDEX
from aurelius_atlas_store_es import StoreError
from aurelius_atlas_store_es.testing.fake import FakeClient
from fake_issuer import FakeIssuer
from fastapi import FastAPI

S = "aurelius_atlas_server.tenant_stores"
EVERY_GROUP = [
    "/atlas-read",
    "/atlas-write",
    "/atlas-types",
    "/atlas-admin",
    "/atlas-classifications",
    "/atlas-aliases",
]
TYPEDEFS = "/api/atlas/v2/types/typedefs"
TYPEDEF = "/api/atlas/v2/types/typedef/name"
ENTITY = "/api/atlas/v2/entity"
DEFINITIONS: dict[str, Any] = {"entityDefs": [{"name": "t_acme", "superTypes": [], "attributeDefs": []}]}
TENANCY = Tenancy(tenants=frozenset({"acme", "globex"}))


@pytest.fixture
async def served(
    settings: ServerSettings, record_tenants: Callable[..., Awaitable[None]]
) -> AsyncIterator[tuple[FastAPI, httpx.AsyncClient]]:
    """The started application with tenancy on, acme and globex provisioned, and a client without credentials."""
    await record_tenants("acme", "globex")
    app = create_app(settings.model_copy(update={"tenancy_enabled": True}))
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="https://aurelius-atlas") as client:
            yield app, client


def member(issuer: FakeIssuer, tenant: str) -> dict[str, str]:
    """The ``Authorization`` header of a token acting in the tenant with every role of its groups."""
    token = issuer.token("ann", atlas_roles=(), organization={tenant: {"groups": EVERY_GROUP}})
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.covers(f"{S}.index_prefix", f"{S}.tenant_prefix", rules=["TSS-01", "TSS-02", "TSS-03"])
def test__a_tenants_indices_carry_its_alias_and_the_operators_keep_the_default() -> None:
    """No tenancy, no tenant and the operator organization: the default prefix; another tenant: its own."""
    assert index_prefix("acme", None) == index_prefix(None, TENANCY) == INDEX_PREFIX == "aurelius-atlas"
    assert index_prefix("operators", TENANCY) == "aurelius-atlas"
    assert index_prefix("acme", TENANCY) == "aurelius-atlas-tenant-acme"


@pytest.mark.covers(f"{S}.open_stores", f"{S}.load_models", f"{S}.store_aliases", rules=["TSS-03", "TSS-04", "TPR-05"])
async def test__each_provisioned_tenant_gets_every_default_index_at_start(
    served: tuple[FastAPI, httpx.AsyncClient], fake_es: FakeClient
) -> None:
    """Every alias of the default store set, and the index behind it, exists under each tenant's prefix alone."""
    app, _ = served
    default = {
        alias: index
        for alias, index in fake_es.aliases.items()
        if f"{INDEX_PREFIX}-tenant-" not in alias and alias != TENANTS_INDEX
    }
    assert sorted(default) == sorted(store_aliases(INDEX_PREFIX))  # removal knows every index (DD-574)
    for tenant in ("acme", "globex"):
        tenant_prefix = f"{INDEX_PREFIX}-tenant-{tenant}"
        for alias, index in default.items():
            assert fake_es.aliases[alias.replace(INDEX_PREFIX, tenant_prefix, 1)] == index.replace(
                INDEX_PREFIX, tenant_prefix, 1
            )
    assert fake_es.matching(f"{INDEX_PREFIX}-tenant-initech-*") == []
    assert sorted(app.state.tenant_stores) == [
        INDEX_PREFIX,
        f"{INDEX_PREFIX}-tenant-acme",
        f"{INDEX_PREFIX}-tenant-globex",
    ]


@pytest.mark.covers(f"{S}.stores", rules=["TSS-05", "TSS-06"])
async def test__a_tenants_types_and_entities_are_its_own(
    served: tuple[FastAPI, httpx.AsyncClient], issuer: FakeIssuer
) -> None:
    """A type and an entity made in acme are found there alone: not in globex, nor in the operator organization."""
    app, client = served
    acme, globex, operators = (member(issuer, tenant) for tenant in ("acme", "globex", "operators"))
    assert (await client.post(TYPEDEFS, json=DEFINITIONS, headers=acme)).status_code == 200
    created = await client.post(ENTITY, json={"entity": {"typeName": "t_acme", "attributes": {}}}, headers=acme)
    assert created.status_code == 200
    guid = next(iter(created.json()["guidAssignments"].values()))
    assert (await client.get(f"{TYPEDEF}/t_acme", headers=acme)).status_code == 200
    assert (await client.get(f"{ENTITY}/guid/{guid}", headers=acme)).status_code == 200
    for elsewhere in (globex, operators):
        assert (await client.get(f"{TYPEDEF}/t_acme", headers=elsewhere)).status_code == 404
        assert (await client.get(f"{ENTITY}/guid/{guid}", headers=elsewhere)).status_code == 404
    registries = {prefix: opened.registry for prefix, opened in app.state.tenant_stores.items()}
    assert registries[f"{INDEX_PREFIX}-tenant-acme"].entity_type("t_acme") is not None
    assert registries[f"{INDEX_PREFIX}-tenant-globex"].entity_type("t_acme") is None
    assert registries[INDEX_PREFIX].entity_type("t_acme") is None


def tagged(names: dict[str, str], version: str = "1.0") -> dict[str, Any]:
    """A ``c_tag`` classification whose ``displayName.<locale>`` options are ``names`` (CLD-01)."""
    options = {f"displayName.{locale}": name for locale, name in names.items()}
    return {"name": "c_tag", "typeVersion": version, "attributeDefs": [], "superTypes": [], "options": options}


async def options_of(client: httpx.AsyncClient, headers: dict[str, str]) -> dict[str, str]:
    """The stored options of ``c_tag`` in the tenant of ``headers``."""
    found = await client.get(f"{TYPEDEF}/c_tag", headers=headers)
    assert found.status_code == 200
    return found.json()["options"]


@pytest.mark.covers(f"{S}.stores", f"{S}.load_models", rules=["CLD-01", "CLD-09", "CLD-11", "CLD-13"])
async def test__a_tenants_classification_names_are_its_own(
    served: tuple[FastAPI, httpx.AsyncClient], issuer: FakeIssuer, tmp_path: Path
) -> None:
    """Each tenant keeps its own names for one classification name; a rename and a newer model touch one tenant's."""
    app, client = served
    acme, globex = member(issuer, "acme"), member(issuer, "globex")
    acme_tag = tagged({"en-US": "Sensitive", "nl-NL": "Gevoelig"})
    assert (await client.post(TYPEDEFS, json={"classificationDefs": [acme_tag]}, headers=acme)).status_code == 200
    assert (await client.get(f"{TYPEDEF}/c_tag", headers=globex)).status_code == 404
    globex_tag = tagged({"en-US": "Private"})
    assert (await client.post(TYPEDEFS, json={"classificationDefs": [globex_tag]}, headers=globex)).status_code == 200

    renamed = {**(await client.get(f"{TYPEDEF}/c_tag", headers=acme)).json(), "options": acme_tag["options"].copy()}
    renamed["options"]["displayName.en-US"] = "Confidential"
    del renamed["options"]["displayName.nl-NL"]
    assert (await client.put(TYPEDEFS, json={"classificationDefs": [renamed]}, headers=acme)).status_code == 200

    assert await options_of(client, acme) == {"displayName.en-US": "Confidential"}
    assert await options_of(client, globex) == {"displayName.en-US": "Private"}

    models = tmp_path / "models"
    models.mkdir()
    newer = {**tagged({}, version="1.1"), "options": {"source": "model"}}
    (models / "0010-tag.json").write_text(json.dumps({"classificationDefs": [newer]}))
    for prefix in (f"{INDEX_PREFIX}-tenant-acme", f"{INDEX_PREFIX}-tenant-globex"):
        opened = app.state.tenant_stores[prefix]
        await load_models(opened.typedef_store, opened.admin_audits, [models])

    assert await options_of(client, acme) == {"source": "model", "displayName.en-US": "Confidential"}
    assert await options_of(client, globex) == {"source": "model", "displayName.en-US": "Private"}


@pytest.mark.covers(f"{S}.stores", rules=["TSS-06"])
async def test__the_audits_and_metrics_of_a_request_are_its_tenants(
    served: tuple[FastAPI, httpx.AsyncClient], issuer: FakeIssuer
) -> None:
    """An entity's audits are read in its tenant; the entity counts of the metrics are each tenant's own."""
    _, client = served
    acme, globex = member(issuer, "acme"), member(issuer, "globex")
    await client.post(TYPEDEFS, json=DEFINITIONS, headers=acme)
    created = await client.post(ENTITY, json={"entity": {"typeName": "t_acme", "attributes": {}}}, headers=acme)
    guid = next(iter(created.json()["guidAssignments"].values()))
    audits = await client.get(f"{ENTITY}/{guid}/audit", headers=acme)
    assert [event["action"] for event in audits.json()] == ["ENTITY_CREATE"]
    assert (await client.get(f"{ENTITY}/{guid}/audit", headers=globex)).status_code == 404

    async def active(headers: dict[str, str]) -> int:
        metrics = (await client.get("/api/atlas/admin/metrics", headers=headers)).json()
        return metrics["data"]["entity"]["entityActive"].get("t_acme", 0)

    assert (await active(acme), await active(globex)) == (1, 0)


@pytest.mark.covers(f"{S}.stores", rules=["TSS-06"])
async def test__the_request_store_set_follows_its_tenant(served: tuple[FastAPI, httpx.AsyncClient]) -> None:
    """No tenant and the operator organization read the default store set; a tenant its own; one not open fails."""
    app, _ = served
    opened = app.state.tenant_stores

    def request(tenant: str | None) -> Any:  # noqa: ANN401 - a request's stand-in
        return SimpleNamespace(state=SimpleNamespace(tenant=tenant), app=app)

    assert stores(request(None)) is stores(request("operators")) is opened[INDEX_PREFIX]
    assert stores(request("acme")) is opened[f"{INDEX_PREFIX}-tenant-acme"]
    assert stores(request("acme")).documents is not stores(request("globex")).documents
    initech_request = request("initech")
    with pytest.raises(AtlasError, match="no store set is open for tenant initech") as refused:
        stores(initech_request)
    assert refused.value.code is AtlasErrorCode.INTERNAL_ERROR


def stand_in(prefix: str) -> Any:  # noqa: ANN401 - a store set's stand-in
    """A store set with only its prefix: enough for the bookkeeping of ``TenantStoreSets``."""
    return SimpleNamespace(prefix=prefix)


@pytest.mark.covers(f"{S}.TenantStoreSets.retain", rules=["TPR-08"])
async def test__an_unchanged_tenant_set_skips_the_lock_and_scan() -> None:
    """Retaining the same prefixes twice takes the lock once; different prefixes take it again (TPR-08)."""

    async def never_opens(prefix: str) -> Any:  # noqa: ANN401 - never called
        raise AssertionError(prefix)

    class CountingLock(asyncio.Lock):
        """A lock that counts how often it is taken."""

        takes: int = 0

        async def __aenter__(self) -> None:
            self.takes += 1
            await super().__aenter__()

    sets = TenantStoreSets(never_opens)
    lock = CountingLock()
    sets._lock = lock  # noqa: SLF001 - the lock the scan takes is what is counted
    provisioned = frozenset({INDEX_PREFIX, tenant_prefix("acme")})
    await sets.retain(provisioned)
    await sets.retain(provisioned)
    assert lock.takes == 1
    await sets.retain(frozenset({INDEX_PREFIX}))
    assert lock.takes == 2


@pytest.mark.covers(f"{S}.TenantStoreSets.ensure", rules=["TPR-08"])
async def test__opening_one_tenant_does_not_block_another() -> None:
    """Two tenants opened at once reach their openers together: one opening does not hold up the other."""
    both_opening = asyncio.Event()
    let_finish = asyncio.Event()
    opening: list[str] = []

    async def opener(prefix: str) -> Any:  # noqa: ANN401 - a store set's stand-in
        opening.append(prefix)
        if len(opening) == 2:
            both_opening.set()
        await let_finish.wait()
        return stand_in(prefix)

    sets = TenantStoreSets(opener)
    acme = tenant_prefix("acme")
    globex = tenant_prefix("globex")
    first = asyncio.create_task(sets.ensure(acme))
    second = asyncio.create_task(sets.ensure(globex))
    try:
        await asyncio.wait_for(both_opening.wait(), 1)  # the second opener starts while the first is still open
    finally:
        let_finish.set()
        await asyncio.gather(first, second)
    assert (await first).prefix == acme
    assert (await second).prefix == globex
    assert sorted(sets) == sorted([acme, globex])


@pytest.mark.covers(f"{S}.TenantStoreSets.ensure", rules=["TPR-08"])
async def test__a_store_set_dropped_while_it_opens_is_closed_and_refused() -> None:
    """A tenant unprovisioned while its store set opens: the set is not kept, its workers are stopped, and the
    request is refused (TPR-08).
    """  # noqa: D205 - one sentence
    opening = asyncio.Event()
    let_finish = asyncio.Event()
    closed: list[Any] = []

    async def opener(_prefix: str) -> Any:  # noqa: ANN401 - a store set's stand-in
        opening.set()
        await let_finish.wait()
        return stand_in(tenant_prefix("acme"))

    async def closing(stores: Any) -> None:  # noqa: ANN401 - a store set's stand-in
        closed.append(stores)

    sets = TenantStoreSets(opener, closing=closing)
    acme = tenant_prefix("acme")
    request = asyncio.create_task(sets.ensure(acme))
    await asyncio.wait_for(opening.wait(), 1)
    # acme is unprovisioned while its store set opens; the timeout is for code that lets one opening hold the lock
    await asyncio.wait_for(sets.retain(frozenset({INDEX_PREFIX})), 1)
    let_finish.set()
    with pytest.raises(StoreError, match=f"The store set of {acme} was closed while it opened"):
        await request
    assert len(closed) == 1
    assert list(sets) == []


@pytest.mark.covers(f"{S}.stores", rules=["SVC-01"])
async def test__a_request_with_a_closed_store_set_answers_the_atlas_error_body(
    served: tuple[FastAPI, httpx.AsyncClient], issuer: FakeIssuer, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The Atlas error body with an ``errorCode``, not FastAPI's default 500 with no body (SVC-01, DD-793)."""
    app, client = served
    acme = f"{INDEX_PREFIX}-tenant-acme"

    async def stay_open(_request: object, _tenancy: object) -> None:  # the request does not reopen acme
        return None

    # What retain does when it closes a tenant (WPT-02), without stopping its workers from this test's loop.
    monkeypatch.setattr(
        app.state, "tenant_stores", {prefix: s for prefix, s in app.state.tenant_stores.items() if prefix != acme}
    )
    monkeypatch.setattr("aurelius_atlas_server.authentication.open_request_stores", stay_open)
    refused = await client.get(f"{TYPEDEF}/t_acme", headers=member(issuer, "acme"))
    assert refused.status_code == 500
    body = refused.json()
    assert body["errorCode"] == "ATLAS-500-00-001"
    assert body["errorMessage"] == "Internal server error no store set is open for tenant acme"


@pytest.mark.covers("aurelius_atlas_server.app.create_app", rules=["TSS-07", "TSS-08"])
async def test__the_workers_and_the_deployments_state_stay_on_the_default(
    served: tuple[FastAPI, httpx.AsyncClient], issuer: FakeIssuer
) -> None:
    """The workers' stores are the default set's; readiness answers alike in every tenant."""
    app, client = served
    default = app.state.tenant_stores[INDEX_PREFIX]
    assert (app.state.entity_store, app.state.entity_documents, app.state.type_registry) == (
        default.entity_store,
        default.documents,
        default.registry,
    )
    for tenant in ("acme", "operators"):
        ready = await client.get("/api/atlas/admin/readiness", headers=member(issuer, tenant))
        assert ready.status_code == 200
