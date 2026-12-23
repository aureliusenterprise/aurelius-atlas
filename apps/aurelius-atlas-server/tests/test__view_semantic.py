"""The semantic door through the server (ASV-01, ASV-03, ASV-09, HYB-04), on the fake store with a mock embedder.

The door's three modes over HTTP: the mock embedder answers each query's embedding, so the nearest are known
(DD-598 — the route's errors and loop live here, the real kNN in the core's e2e). The worker polls rarely, so
no embedding but the test's own is written.
"""

from collections.abc import AsyncIterator
from typing import Any, cast

import httpx2 as httpx
import pytest
from aurelius_atlas_core.documents_es import ElasticsearchEntityDocuments
from aurelius_atlas_core.entity_embedding import source_hash
from aurelius_atlas_core.stored_entity import StoredEmbedding
from aurelius_atlas_server import app as app_module
from aurelius_atlas_server.app import create_app
from aurelius_atlas_server.settings import ServerSettings
from aurelius_atlas_store_es.testing.fake import FakeClient
from conftest import BASE_URL
from elasticsearch import AsyncElasticsearch
from test__aurelius_atlas_server_search_by_meaning import Embedder

R = "aurelius_atlas_server.routes.view_search"
SEARCH = "/api/aurelius/v1/search"
RANKING = "/api/aurelius/v1/search/ranking"
TYPES = "/api/atlas/v2/types/typedefs"
VECTORS = {"orders": [1.0, 0.0], "order lines": [0.8, 0.2], "customers": [0.0, 1.0]}
DATASET = {
    "entityDefs": [
        {
            "name": "m4i_test_dataset",
            "superTypes": [],
            "attributeDefs": [
                {
                    "name": "qualifiedName",
                    "typeName": "string",
                    "isOptional": False,
                    "cardinality": "SINGLE",
                    "isUnique": True,
                },
                {"name": "name", "typeName": "string", "isOptional": True, "cardinality": "SINGLE"},
            ],
        }
    ]
}


@pytest.fixture
def embedder() -> Embedder:
    """The mock embeddings API."""
    return Embedder()


@pytest.fixture
async def searching(
    settings: ServerSettings,
    fake_es: FakeClient,
    embedder: Embedder,
    auth_headers: dict[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> AsyncIterator[tuple[httpx.AsyncClient, dict[str, str]]]:
    """A started server with embedding on and the three datasets embedded; their GUIDs by name."""
    monkeypatch.setattr(
        app_module, "embedding_http", lambda _ca: httpx.AsyncClient(transport=httpx.MockTransport(embedder))
    )
    configured = settings.model_copy(
        update={"embedding_url": "https://embedder:21004", "embedding_dimensions": 2, "embedding_poll_seconds": 3600}
    )
    app = create_app(configured)
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url=BASE_URL, headers=auth_headers) as client:
            assert (await client.post(TYPES, json=DATASET)).status_code == 200
            entities = [
                {"typeName": "m4i_test_dataset", "attributes": {"qualifiedName": f"{n}@x", "name": n}} for n in VECTORS
            ]
            created = (await client.post("/api/atlas/v2/entity/bulk", json={"entities": entities})).json()
            by_name = {header["attributes"]["name"]: header["guid"] for header in created["mutatedEntities"]["CREATE"]}
            documents = ElasticsearchEntityDocuments(cast("AsyncElasticsearch", fake_es), embedding_dimensions=2)
            for name, vector in VECTORS.items():
                found = (await documents.get([by_name[name]]))[by_name[name]]
                embedding = StoredEmbedding(vector=vector, model="m", source_hash=source_hash(found.entity))
                await documents.write([(found.entity.model_copy(update={"embedding": embedding}), found.version)])
            yield client, by_name


def guides(answer: dict[str, Any]) -> list[str]:
    """The GUIDs of a door answer's cards, in order."""
    return [card["guid"] for card in answer["cards"]]


@pytest.mark.covers(f"{R}.search", rules=["ASV-03"])
async def test__the_semantic_mode_answers_the_nearest(searching: tuple[httpx.AsyncClient, dict[str, str]]) -> None:
    """The query is embedded as a query and the cards come nearest first (ASV-03, DD-443)."""
    client, by_name = searching

    answer = (await client.post(SEARCH, json={"query": "purchases", "mode": "semantic", "limit": 3})).json()
    assert guides(answer) == [by_name["orders"], by_name["order lines"], by_name["customers"]]
    assert answer["total"] == 3
    # The shared mock answers "people" with [0, 1] (SBM-01's fixture): the entity across is nearest.
    across = await client.post(SEARCH, json={"query": "people", "mode": "semantic", "limit": 1})
    assert guides(across.json()) == [by_name["customers"]]


@pytest.mark.covers(f"{R}.search", rules=["HYB-04", "HYB-05", "RNK-07"])
async def test__the_hybrid_mode_ranks_by_the_tenant_factors(
    searching: tuple[httpx.AsyncClient, dict[str, str]],
) -> None:
    """HYB-04: the word match comes first with the defaults; the tenant's stored factors rank the next search."""
    client, by_name = searching

    answer = (await client.post(SEARCH, json={"query": "customers", "mode": "hybrid", "limit": 3})).json()
    assert guides(answer)[0] == by_name["customers"]  # the word and the exact name outweigh every neighbour
    assert answer["total"] == 2  # the word match and the nearer candidate: the farthest rescales to 0 (HYB-02)

    words_only = {
        "tierMultipliers": {"1": 1.0, "2": 0.7, "3": 0.4, "4": 0.1},
        "textWeight": 1.0,
        "exactNameBonus": 1.0,
        "semanticWeight": 0.6,
        "semanticCandidates": 0,
        "semanticMinimum": 0.5,
    }
    assert (await client.put(RANKING, json=words_only)).status_code == 200
    tuned = (await client.post(SEARCH, json={"query": "customers", "mode": "hybrid", "limit": 3})).json()
    assert guides(tuned) == [by_name["customers"]]  # no meaning candidates: the word match alone (HYB-05)
    assert tuned["total"] == 1


@pytest.mark.covers(f"{R}.search", rules=["ASV-09"])
async def test__embedding_off_answers_404_for_a_meaning_mode_only(
    settings: ServerSettings, fake_es: FakeClient, auth_headers: dict[str, str]
) -> None:
    """Without an embedder the meaning modes answer 404; the keyword door stays open (ASV-09)."""
    _ = fake_es
    app = create_app(settings.model_copy(update={"embedding_url": None}))
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url=BASE_URL, headers=auth_headers) as client:
            assert (await client.post(TYPES, json=DATASET)).status_code == 200
            refused = await client.post(SEARCH, json={"query": "purchases", "mode": "semantic"})
            assert refused.status_code == 404
            assert refused.json()["errorCode"] == "AURELIUS-404-00-001"
            assert (await client.post(SEARCH, json={"query": "purchases"})).status_code == 200


@pytest.mark.covers(f"{R}.search", rules=["ASV-09"])
async def test__an_unreachable_embedder_answers_503(
    searching: tuple[httpx.AsyncClient, dict[str, str]], embedder: Embedder
) -> None:
    """When the embedder refuses, the door answers 503 in the Aurelius shape (ASV-09, SBM-06)."""
    client, _ = searching
    embedder.status = 503

    answer = await client.post(SEARCH, json={"query": "purchases", "mode": "semantic"})
    assert answer.status_code == 503
    assert answer.json()["errorCode"] == "AURELIUS-503-00-001"


@pytest.mark.covers(f"{R}.search", rules=["ASV-06", "ASV-09"])
async def test__a_meaning_mode_without_a_query_is_refused_before_the_embedder_is_asked(
    searching: tuple[httpx.AsyncClient, dict[str, str]], embedder: Embedder
) -> None:
    """The door refuses an empty query itself; the embedder sees no request for it (ASV-06)."""
    client, _ = searching

    refused = await client.post(SEARCH, json={"mode": "semantic"})
    assert refused.status_code == 400
    assert refused.json()["errorCode"] == "AURELIUS-400-00-001"
    assert embedder.requests == []
