"""The semantic door on the dev Elasticsearch (ASV-03, ASV-04, HYB-03..06), in an index of its own per test.

The sample entities get two-dimension embeddings, so the nearest are known: ``t`` at ``[1, 0]``, ``c1`` near
it, ``c3`` between, ``c2`` across, ``d`` opposite. What only a real Elasticsearch shows: the door's kNN clause
carrying its filters inside, its hits paged by ``from`` and faceted over (DD-596, DD-597, DD-598 — 11.4's e2e
draws the same vectors), and the hybrid query's ``function_score``, ``constant_score`` and case-insensitive
``term`` scoring the tiers and the exact names (HYB-03..06, DD-1067).
"""

from typing import Any

import pytest
from aurelius_atlas_core.documents_es import ElasticsearchEntityDocuments
from aurelius_atlas_core.entity_embedding import source_hash
from aurelius_atlas_core.entity_store import EntityChange, EntityStore
from aurelius_atlas_core.model_loader import BUILTIN_MODELS_DIR, M4I_MODELS_DIR, ModelLoader
from aurelius_atlas_core.search_ranking import RankingFactors
from aurelius_atlas_core.stored_entity import StoredEmbedding, StoredEntity
from aurelius_atlas_core.testing.entity_samples import sample_entities, sample_registry
from aurelius_atlas_core.testing.memory import MemoryTypedefDocument
from aurelius_atlas_core.typedef_store import TypedefStore
from aurelius_atlas_core.view_search import ViewSearchEngine
from aurelius_atlas_store_es import ElasticsearchStore
from aurelius_atlas_typesystem.registry import TypeRegistry

# The async fixtures run on the module loop (asyncio_default_fixture_loop_scope); so must async tests.
pytestmark = pytest.mark.asyncio(loop_scope="module")

VECTORS = {"t": [1.0, 0.0], "c1": [0.9, 0.1], "c3": [0.5, 0.5], "c2": [0.0, 1.0], "d": [-1.0, 0.0]}
NEAR = [1.0, 0.0]


async def embedded_door(dev_store: ElasticsearchStore, prefix: str) -> ViewSearchEngine:
    """The door over the sample entities in indices of ``prefix``, each with its two-dimension embedding."""
    documents = ElasticsearchEntityDocuments(dev_store.client, prefix, embedding_dimensions=2)
    store = EntityStore(sample_registry(catalogue=True), documents)  # the door holds m4i_ types (AVR-14)
    await store.prepare()
    await store.write([EntityChange(entity) for entity in sample_entities(store.registry, catalogue=True)])
    registry = store.registry
    for guid, vector in VECTORS.items():
        found = (await documents.get([guid]))[guid]
        embedding = StoredEmbedding(vector=vector, model="m", source_hash=source_hash(found.entity))
        await documents.write([(found.entity.model_copy(update={"embedding": embedding}), found.version)])
    return ViewSearchEngine(documents, registry)


def cards(answer: dict[str, Any]) -> list[str]:
    """The GUIDs of the door's cards, in its order."""
    return [card["guid"] for card in answer["cards"]]


@pytest.mark.critical
@pytest.mark.covers(rules=["ASV-03", "ASV-04"])
async def test__the_nearest_come_first_filtered_paged_and_faceted(
    dev_store: ElasticsearchStore, entity_prefix: str
) -> None:
    """Nearest first; a type inside the kNN search; a page of the hits; ``total`` and facets over them."""
    door = await embedded_door(dev_store, entity_prefix)

    first = await door.search(
        {"query": "anything", "mode": "semantic", "limit": 3, "facets": ["typeName"]}, vector=NEAR
    )
    columns = await door.search(
        {"query": "anything", "mode": "semantic", "filters": {"typeName": "m4i_s_column"}, "limit": 3}, vector=NEAR
    )
    paged = await door.search({"query": "anything", "mode": "semantic", "offset": 1, "limit": 2}, vector=NEAR)

    assert cards(first) == ["t", "c1", "c3"]
    assert first["total"] == 3  # the answer's hits, not the population of five (ASV-04)
    assert first["facets"]["typeName"] == [
        {"value": "m4i_s_column", "count": 2},
        {"value": "m4i_s_table", "count": 1},
    ]
    assert cards(columns) == ["c1", "c3", "c2"]  # the filter applies before the nearest are picked (ASV-03)
    assert cards(paged) == ["c1", "c3"]


async def m4i_registry() -> TypeRegistry:
    """Atlas's and the data dictionary's models, as the server loads them (ADR 058)."""
    types = TypedefStore(TypeRegistry(), MemoryTypedefDocument())
    await types.load()
    for models_dir in (BUILTIN_MODELS_DIR, M4I_MODELS_DIR):
        await ModelLoader(types).load(models_dir)
    return types.registry


AFVALBAK: dict[str, tuple[str, dict[str, str], list[float]]] = {
    "entity": ("m4i_data_entity", {"name": "Afvalbak"}, [0.0, 1.0]),
    "dataset": ("m4i_dataset", {"name": "Afvalbak"}, [-0.2, 1.0]),
    "field-a": ("m4i_field", {"name": "type_afval", "description": "Soort afvalbak"}, [0.9, 0.3]),
    "field-b": ("m4i_field", {"name": "bak_id", "description": "Nummer van de afvalbak"}, [0.8, 0.5]),
    "process": ("m4i_generic_process", {"name": "Legen"}, [1.0, 0.0]),
    "rule": ("m4i_gov_data_quality", {"name": "Afvalbak"}, [-1.0, 0.0]),
    "other": ("m4i_data_entity", {"name": "Boom"}, [-0.9, -0.4]),
}
"""16.9a's case: two concepts named the query but far by meaning, fields mentioning it nearer, a quality rule
named it, a process near by meaning only, and one entity far from everything (HYB-04)."""


async def afvalbak_door(dev_store: ElasticsearchStore, prefix: str) -> ViewSearchEngine:
    """The door over :data:`AFVALBAK` in indices of ``prefix``, each entity with its embedding."""
    registry = await m4i_registry()
    documents = ElasticsearchEntityDocuments(dev_store.client, prefix, embedding_dimensions=2)
    store = EntityStore(registry, documents)
    await store.prepare()
    entities = []
    for guid, (type_name, values, _) in AFVALBAK.items():
        entity_type = registry.entity_type(type_name)
        assert entity_type is not None
        attributes: dict[str, Any] = {"Referenceable.qualifiedName": guid}
        for name, value in values.items():
            defining = entity_type.attribute(name)
            assert defining is not None
            attributes[defining.qualified_name] = value
        entities.append(StoredEntity(guid=guid, type_name=type_name, attributes=attributes))
    await store.write([EntityChange(entity) for entity in entities])
    for guid, (_, _, vector) in AFVALBAK.items():
        found = (await documents.get([guid]))[guid]
        embedding = StoredEmbedding(vector=vector, model="m", source_hash=source_hash(found.entity))
        await documents.write([(found.entity.model_copy(update={"embedding": embedding}), found.version)])
    return ViewSearchEngine(documents, registry)


@pytest.mark.critical
@pytest.mark.covers(rules=["HYB-03", "HYB-04", "HYB-05", "HYB-06"])
async def test__hybrid_ranks_the_exact_names_first_and_counts_every_answer(
    dev_store: ElasticsearchStore, entity_prefix: str
) -> None:
    """With the defaults the two concepts named ``Afvalbak`` lead and the rule trails; a tier factor turns the
    order; the total and facets count every answered entity on every page.
    """  # noqa: D205 - one sentence
    door = await afvalbak_door(dev_store, entity_prefix)
    asked = {"query": "afvalbak", "mode": "hybrid", "limit": 10, "facets": ["typeName"]}

    ranked = await door.search(asked, vector=NEAR)
    tuned = await door.search(asked, vector=NEAR, ranking=RankingFactors(tier_multipliers=(1.0, 5.0, 0.4, 0.1)))
    page = await door.search(asked | {"limit": 2, "offset": 4}, vector=NEAR)

    assert sorted(cards(ranked)[:2]) == ["dataset", "entity"]
    assert sorted(cards(ranked)[2:4]) == ["field-a", "field-b"]  # their order is the text and meaning's
    assert cards(ranked)[4:] == ["process", "rule"]
    assert "other" not in cards(ranked)  # far below the minimum, and no word of the query (HYB-05)
    assert sorted(cards(tuned)[:2]) == ["field-a", "field-b"]
    assert ranked["total"] == page["total"] == 6
    assert ranked["facets"] == page["facets"]
    assert cards(page) == ["process", "rule"]
