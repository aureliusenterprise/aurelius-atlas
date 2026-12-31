"""The search door's relation facets on the dev Elasticsearch (RLF-03, RLF-04, RLF-05), in an index per test.

What only a real Elasticsearch shows: a ``terms`` count over a document's GUID list with a ``top_hits`` per
bucket whose filtered ``_source`` still holds the parallel name list, so each related entity is named from the
documents (DD-1091), and the hybrid query's population counted alike on every page (HYB-06).
"""

from typing import Any

import pytest
from aurelius_atlas_core.app_search_document import own_document
from aurelius_atlas_core.documents_es import ElasticsearchEntityDocuments
from aurelius_atlas_core.entity_embedding import source_hash
from aurelius_atlas_core.entity_store import EntityChange, EntityStore
from aurelius_atlas_core.stored_entity import StoredEmbedding, StoredEntity
from aurelius_atlas_core.view_search import ViewSearchEngine
from aurelius_atlas_store_es import ElasticsearchStore
from test__view_search_semantic_e2e import NEAR, m4i_registry

# The async fixtures run on the module loop (asyncio_default_fixture_loop_scope); so must async tests.
pytestmark = pytest.mark.asyncio(loop_scope="module")

ORDERS_A, ORDERS_B, KAFKA = "e-orders-a", "e-orders-b", "s-kafka"

FIELDS: dict[str, tuple[str, list[tuple[str, str]], list[tuple[str, str]], list[float]]] = {
    "f-1": ("order_id", [(ORDERS_A, "Orders")], [(KAFKA, "Kafka Broker")], [1.0, 0.0]),
    "f-2": ("order_date", [(ORDERS_A, "Orders")], [], [0.9, 0.1]),
    "f-3": ("order_total", [(ORDERS_B, "Orders")], [(KAFKA, "Kafka Broker")], [0.0, 1.0]),
    "f-4": ("invoice_id", [("e-billing", "Billing")], [], [-1.0, 0.0]),
}
"""Four fields: name, data entities, systems and embedding. Two data entities are both named ``Orders``."""


async def related_door(dev_store: ElasticsearchStore, prefix: str) -> ViewSearchEngine:
    """The door over :data:`FIELDS` in indices of ``prefix``, each with its relations and embedding stored."""
    registry = await m4i_registry()
    documents = ElasticsearchEntityDocuments(dev_store.client, prefix, embedding_dimensions=2)
    store = EntityStore(registry, documents)
    await store.prepare()
    field_type = registry.entity_type("m4i_field")
    assert field_type is not None
    name = field_type.attribute("name")
    assert name is not None
    await store.write(
        [
            EntityChange(
                StoredEntity(
                    guid=guid,
                    type_name="m4i_field",
                    attributes={"Referenceable.qualifiedName": guid, name.qualified_name: field_name},
                )
            )
            for guid, (field_name, _, _, _) in FIELDS.items()
        ]
    )
    for guid, (_, entities, systems, vector) in FIELDS.items():
        found = (await documents.get([guid]))[guid]
        document = own_document(found.entity).model_copy(
            update={
                "deriveddataentity": [n for _, n in entities],
                "deriveddataentityguid": [g for g, _ in entities],
                "derivedsystem": [n for _, n in systems],
                "derivedsystemguid": [g for g, _ in systems],
            }
        )
        embedding = StoredEmbedding(vector=vector, model="m", source_hash=source_hash(found.entity))
        updated = found.entity.model_copy(update={"app_search": document, "embedding": embedding})
        await documents.write([(updated, found.version)])
    return ViewSearchEngine(documents, registry)


def cards(answer: dict[str, Any]) -> list[str]:
    """The GUIDs of the door's cards, sorted."""
    return sorted(card["guid"] for card in answer["cards"])


@pytest.mark.critical
@pytest.mark.covers(rules=["RLF-03", "RLF-04", "RLF-05"])
async def test__relation_facets_name_each_related_entity_and_filter_by_guid(
    dev_store: ElasticsearchStore, entity_prefix: str
) -> None:
    """Two ``Orders`` entries apart, each named; a GUID filter answers its own fields; hybrid counts hold per page."""
    door = await related_door(dev_store, entity_prefix)

    answer = await door.search({"facets": ["related.dataEntity", "related.system", "sourceType"]})
    one = await door.search({"filters": {"related.dataEntity": ORDERS_B}})
    both = await door.search(
        {"filters": {"all": [{"related.dataEntity": [ORDERS_A, ORDERS_B]}, {"related.system": KAFKA}]}}
    )
    hybrid = {"query": "order", "mode": "hybrid", "limit": 1, "facets": ["related.dataEntity"]}
    first = await door.search(hybrid, vector=NEAR)
    second = await door.search(hybrid | {"offset": 1}, vector=NEAR)

    assert answer["facets"]["related.dataEntity"] == [
        {"value": "Orders", "count": 2, "guid": ORDERS_A},
        {"value": "Billing", "count": 1, "guid": "e-billing"},
        {"value": "Orders", "count": 1, "guid": ORDERS_B},
    ]
    assert answer["facets"]["related.system"] == [{"value": "Kafka Broker", "count": 2, "guid": KAFKA}]
    assert answer["facets"]["sourceType"] == [{"value": "Technical", "count": 4}]
    assert cards(one) == ["f-3"]
    assert cards(both) == ["f-1", "f-3"]
    assert first["facets"] == second["facets"]
    assert sum(entry["count"] for entry in first["facets"]["related.dataEntity"]) >= 3  # the order_ matches
