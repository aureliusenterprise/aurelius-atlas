"""The search door's source and relation facets and filters (RLF-01..07, 16.10a).

Every test opens the door over a fake store holding entities whose documents list their relations, as the
indexer stores them (LAS-05): each relation's names and GUIDs in two parallel lists (AVS-02).
"""

from typing import Any

import pytest
from aurelius_atlas_core.view_search import RELATIONS, SOURCE_TYPE, _relation_rows, door_fields
from aurelius_atlas_typesystem.registry import TypeRegistry
from test__view_search import hold, opened, refused, view_search_types
from test__view_search_semantic import QUERY_VECTOR, embedded

V = "aurelius_atlas_core.view_search"
X = f"{V}.ViewSearchEngine.search"

ORDERS_A, ORDERS_B, KAFKA = "e-orders-a", "e-orders-b", "s-kafka"
"""Two data entities both named ``Orders``, and one system."""


@pytest.fixture
def m4i() -> TypeRegistry:
    """The door's registry (``view_search_types``)."""
    return view_search_types()


def related(m4i: TypeRegistry, guid: str, type_name: str = "m4i_field", **lists: list[tuple[str, str]]) -> Any:  # noqa: ANN401
    """A stored entity whose document lists ``lists``: per relation field, its ``(guid, name)`` pairs."""
    document: dict[str, list[str]] = {}
    for relation, pairs in lists.items():
        document[relation] = [name for _, name in pairs]
        document[f"{relation}guid"] = [ref for ref, _ in pairs]
    return hold(m4i, guid, type_name, document=document)


async def catalogue(m4i: TypeRegistry) -> Any:  # noqa: ANN401 - the door
    """Four fields under two same-named data entities and one system, a domain, and a process with no source."""
    return await opened(
        related(
            m4i,
            "f-1",
            deriveddataentity=[(ORDERS_A, "Orders")],
            derivedsystem=[(KAFKA, "Kafka Broker")],
        ),
        related(m4i, "f-2", deriveddataentity=[(ORDERS_A, "Orders")]),
        related(m4i, "f-3", deriveddataentity=[(ORDERS_B, "Orders")], derivedsystem=[(KAFKA, "Kafka Broker")]),
        related(m4i, "f-4", deriveddataentity=[("e-billing", "Billing")]),
        related(m4i, "d-1", "m4i_data_domain"),
        related(m4i, "p-1", "m4i_generic_process"),
        m4i=m4i,
    )


@pytest.mark.covers(f"{V}.door_fields", rules=["RLF-01", "RLF-02"])
def test__the_door_names_the_source_type_and_the_relation_guid_lists(m4i: TypeRegistry) -> None:
    """``sourceType`` reads the document's source type and each relation name its GUID list (RLF-01, RLF-02)."""
    fields = door_fields(m4i)

    assert fields[SOURCE_TYPE].path == "appSearch.sourcetype"
    assert {name: fields[name].path for name in RELATIONS} == {
        "related.dataDomain": "appSearch.deriveddatadomainguid",
        "related.dataEntity": "appSearch.deriveddataentityguid",
        "related.dataset": "appSearch.deriveddatasetguid",
        "related.system": "appSearch.derivedsystemguid",
        "related.collection": "appSearch.derivedcollectionguid",
        "related.person": "appSearch.derivedpersonguid",
    }


@pytest.mark.covers(X, rules=["RLF-01"])
async def test__the_source_facet_counts_technical_and_business_and_its_filter_narrows(m4i: TypeRegistry) -> None:
    """Fields are Technical, a domain Business, a process neither: it counts in no entry and no filter (RLF-01)."""
    door = await catalogue(m4i)

    answer = await door.search({"facets": [SOURCE_TYPE]})
    assert answer["facets"][SOURCE_TYPE] == [
        {"value": "Technical", "count": 4},
        {"value": "Business", "count": 1},
    ]
    business = await door.search({"filters": {SOURCE_TYPE: "Business"}})
    assert [card["guid"] for card in business["cards"]] == ["d-1"]


@pytest.mark.covers(X, f"{V}._relation_agg", f"{V}._relation_rows", rules=["RLF-03", "RLF-05"])
async def test__a_relation_facet_answers_one_entry_per_related_entity(m4i: TypeRegistry) -> None:
    """Two data entities named ``Orders`` are two entries; count down, then name, then GUID; the size caps."""
    door = await catalogue(m4i)

    answer = await door.search({"facets": ["related.dataEntity", "related.system", "related.person"]})

    assert answer["facets"]["related.dataEntity"] == [
        {"value": "Orders", "count": 2, "guid": ORDERS_A},
        {"value": "Billing", "count": 1, "guid": "e-billing"},
        {"value": "Orders", "count": 1, "guid": ORDERS_B},
    ]  # same-named entities stay apart (RLF-03)
    assert answer["facets"]["related.system"] == [{"value": "Kafka Broker", "count": 2, "guid": KAFKA}]
    assert answer["facets"]["related.person"] == []  # an empty list is left out (RLF-05)
    capped = await door.search({"facets": {"related.dataEntity": {"size": 1}}})
    assert capped["facets"]["related.dataEntity"] == [{"value": "Orders", "count": 2, "guid": ORDERS_A}]


@pytest.mark.covers(X, rules=["RLF-04"])
async def test__a_relation_filter_takes_guids_and_combines_with_the_other_filters(m4i: TypeRegistry) -> None:
    """A GUID filters its related entity alone; a list widens; ``all`` narrows with another field (RLF-04)."""
    door = await catalogue(m4i)

    async def matched(filters: dict[str, Any]) -> list[str]:
        return sorted(card["guid"] for card in (await door.search({"filters": filters}))["cards"])

    assert await matched({"related.dataEntity": ORDERS_A}) == ["f-1", "f-2"]  # not ORDERS_B's f-3
    assert await matched({"related.dataEntity": [ORDERS_A, ORDERS_B]}) == ["f-1", "f-2", "f-3"]
    assert await matched({"all": [{"related.dataEntity": [ORDERS_A, ORDERS_B]}, {"related.system": KAFKA}]}) == [
        "f-1",
        "f-3",
    ]
    assert await matched({"related.system": "no-such-guid"}) == []  # matches nothing, not refused


@pytest.mark.covers(X, rules=["RLF-05"])
async def test__the_relation_counts_follow_the_mode_population(m4i: TypeRegistry) -> None:
    """A semantic search counts its kNN hits, a hybrid one every answered entity, alike on every page (RLF-05)."""
    door = await opened(
        embedded(related(m4i, "near", deriveddataentity=[(ORDERS_A, "Orders")]), [1.0, 0.0]),
        embedded(related(m4i, "far", deriveddataentity=[(ORDERS_B, "Orders")]), [-1.0, 0.0]),
        m4i=m4i,
    )

    nearest = await door.search(
        {"query": "x", "mode": "semantic", "limit": 1, "facets": ["related.dataEntity"]}, vector=QUERY_VECTOR
    )
    assert nearest["facets"]["related.dataEntity"] == [{"value": "Orders", "count": 1, "guid": ORDERS_A}]
    hybrid = {"query": "near", "mode": "hybrid", "limit": 1, "facets": ["related.dataEntity"]}
    first = await door.search(hybrid, vector=QUERY_VECTOR)
    second = await door.search(hybrid | {"offset": 1}, vector=QUERY_VECTOR)
    assert first["facets"] == second["facets"]


@pytest.mark.covers(X, rules=["RLF-02"])
async def test__an_unknown_relation_name_is_refused_as_any_unknown_field(m4i: TypeRegistry) -> None:
    """``related.dataAttribute`` is no door name: a facet or filter of it is refused (RLF-02, AVR-03)."""
    door = await catalogue(m4i)

    assert any(
        "related.dataAttribute" in message for message in await refused(door, {"facets": ["related.dataAttribute"]})
    )
    assert any(
        "related.dataAttribute" in message
        for message in await refused(door, {"filters": {"related.dataAttribute": "x"}})
    )


@pytest.mark.covers(X, rules=["RLF-06"])
async def test__the_door_counts_only_the_entities_it_holds(m4i: TypeRegistry) -> None:
    """An entity outside ``m4i_`` counts in no relation entry, whatever it lists (RLF-06, AVR-14)."""
    door = await opened(
        related(m4i, "f-1", deriveddataentity=[(ORDERS_A, "Orders")]),
        hold(m4i, "a-1", "DataSet", document={"deriveddataentity": ["Orders"], "deriveddataentityguid": [ORDERS_B]}),
        m4i=m4i,
    )

    answer = await door.search({"facets": ["related.dataEntity"]})
    assert answer["facets"]["related.dataEntity"] == [{"value": "Orders", "count": 1, "guid": ORDERS_A}]


@pytest.mark.covers(X, rules=["RLF-07"])
async def test__the_other_facets_and_the_cards_answer_as_before(m4i: TypeRegistry) -> None:
    """``typeName`` entries keep ``{value, count}`` and request order holds with the new names (RLF-07)."""
    door = await catalogue(m4i)

    answer = await door.search({"facets": ["related.system", "typeName", SOURCE_TYPE], "limit": 1})

    assert list(answer["facets"]) == ["related.system", "typeName", SOURCE_TYPE]
    assert all(set(entry) == {"value", "count"} for entry in answer["facets"]["typeName"])
    assert set(answer["cards"][0]) >= {"guid", "typeName", "relations"}


@pytest.mark.covers(f"{V}._relation_rows", rules=["RLF-03"])
def test__a_guid_the_lists_do_not_name_answers_its_guid() -> None:
    """An unpaired or unnamed GUID answers the GUID as its name; an empty key is no entry (RLF-03)."""

    def bucket(key: str, names: list[str | None], guids: list[str]) -> dict[str, Any]:
        source = {"appSearch": {"derivedsystem": names, "derivedsystemguid": guids}}
        return {"key": key, "doc_count": 1, "named": {"hits": {"hits": [{"_source": source}]}}}

    rows = _relation_rows(
        "related.system",
        {"buckets": [bucket("s-1", [], ["s-1"]), bucket("s-2", [None], ["s-2"]), bucket("", ["X"], [""])]},
        10,
    )
    assert rows == [{"value": "s-1", "count": 1, "guid": "s-1"}, {"value": "s-2", "count": 1, "guid": "s-2"}]
