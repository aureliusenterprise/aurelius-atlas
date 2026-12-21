"""The search door of the view family over the entity index (AVR-02..09, AVR-11, AVR-13, VDR-13).

Every test opens the door over a fake store holding the entities it names, typed by the data dictionary's
models, and asks it in the door's own shapes (DD-584). The last test sets the door over the sample catalogue:
its counts are 14.4's, plus the entities the engine never derived and the door opens on (AVR-11, DD-586).
"""

import asyncio
from typing import Any, cast

import pytest
from aurelius_atlas_core.app_search_answer import AppSearchEngine
from aurelius_atlas_core.app_search_document import StoredVerdict, own_document
from aurelius_atlas_core.documents_es import ElasticsearchEntityDocuments
from aurelius_atlas_core.entity_store import EntityStore
from aurelius_atlas_core.search_fields import search_fields
from aurelius_atlas_core.stored_entity import (
    StoredDimensionTotals,
    StoredEntity,
    StoredQualityTotals,
)
from aurelius_atlas_core.type_alias_store import StoredTypeAlias
from aurelius_atlas_core.view_search import (
    FRAGMENT_MIN_LENGTH,
    ViewSearchEngine,
    _fold_pairs,
    _rewrite_alias_filters,
    door_fields,
    fragment_paths,
    fragments,
    query_fields,
)
from aurelius_atlas_model.errors import AtlasError, AtlasErrorCode
from aurelius_atlas_model.instance import EntityStatus
from aurelius_atlas_model.typedef import AtlasEntityDef
from aurelius_atlas_store_es.testing.fake import FakeClient
from aurelius_atlas_typesystem.registry import TransientTypeRegistry, TypeRegistry
from elasticsearch import AsyncElasticsearch
from test__app_search_engine import indexed_sample, legacy_counts
from test__app_search_quality import m4i_types

V = "aurelius_atlas_core.view_search"
X = f"{V}.ViewSearchEngine.search"

SCORED = StoredQualityTotals(overall=StoredDimensionTotals(total=4, count=4, score=0.75))
"""A score roll-up of four results averaging three-quarters."""

_FIELDS = ("state", "labels", "quality_totals", "governed", "createTime", "updateTime", "createdBy", "updatedBy")
"""The values ``hold`` gives to the entity itself rather than to its attributes."""


TEST_ASSET, TEST_DATASET = "m4i_test_asset", "m4i_test_dataset"
"""Catalogue types the tests register over Atlas's ``Asset`` and ``DataSet``, so an entity of a plain shape is
still in the door, which holds the ``m4i_`` types only (AVR-14, DD-1031)."""


def view_search_types() -> TypeRegistry:
    """Atlas's and the data dictionary's types (ADR 058) and the two test types, the door's registry."""
    registry = TransientTypeRegistry.copy_of(asyncio.run(m4i_types()).registry)
    registry.add_type(AtlasEntityDef(name=TEST_ASSET, super_types=["Asset"], service_type="atlas_core"))
    registry.add_type(AtlasEntityDef(name=TEST_DATASET, super_types=["DataSet"], service_type="atlas_core"))
    return registry


@pytest.fixture
def m4i() -> TypeRegistry:
    """The door's registry (``view_search_types``)."""
    return view_search_types()


def hold(m4i: TypeRegistry, guid: str, type_name: str = "m4i_data_entity", **values: Any) -> StoredEntity:  # noqa: ANN401
    """A stored entity of ``type_name`` named ``guid``.

    ``values`` are attribute values by name and ``_FIELDS`` of the entity itself; a current document is
    added when ``document`` holds updates for one (AVS-04, DD-518).
    """
    entity_type = m4i.entity_type(type_name)
    assert entity_type is not None
    document = values.pop("document", None)
    values.setdefault("qualifiedName", guid)
    values.setdefault("name", guid.upper())
    held: dict[str, Any] = {}
    attributes: dict[str, Any] = {}
    for name, value in values.items():
        if name in _FIELDS:
            held[name] = value
        elif (defining := entity_type.attribute(name)) is not None:
            attributes[defining.qualified_name] = value
    entity = StoredEntity(guid=guid, type_name=type_name, attributes=attributes, **held)
    entity = entity.model_copy(update={"search": search_fields(entity, entity_type)})
    if document is not None:
        entity = entity.model_copy(update={"app_search": own_document(entity).model_copy(update=document)})
    return entity


async def opened(*entities: StoredEntity, m4i: TypeRegistry) -> ViewSearchEngine:
    """The door over a fake store holding ``entities``."""
    documents = ElasticsearchEntityDocuments(cast("AsyncElasticsearch", FakeClient()))
    await documents.prepare()
    await documents.write([(entity, None) for entity in entities])
    return ViewSearchEngine(documents, m4i)


async def held(door: ViewSearchEngine, body: object) -> list[str]:
    """The GUIDs of a request's cards, in the answer's order."""
    return [card["guid"] for card in (await door.search(body))["cards"]]


async def refused(door: ViewSearchEngine, body: object) -> list[str]:
    """The messages of the door's refusal of ``body`` (AVR-13)."""
    with pytest.raises(AtlasError) as raised:
        await door.search(body)
    assert raised.value.code is AtlasErrorCode.VIEW_REFUSED
    return raised.value.messages or [raised.value.message]


@pytest.mark.covers(X, rules=["AVR-04"])
async def test__query_words_match_the_analysed_names_and_the_other_fields_whole(m4i: TypeRegistry) -> None:
    """A query matches the names as words and the other fields whole.

    Words go over the name, qualified name and description, however many types store them; elsewhere a word
    matches a whole stored value; an empty query matches every document (AVR-04, DD-525, SPA-05).
    """
    door = await opened(
        hold(m4i, "a-1", TEST_ASSET, name="Legacy Orders"),
        hold(m4i, "d-1", description="Finance orders of records"),
        m4i=m4i,
    )

    assert sorted(await held(door, {})) == ["a-1", "d-1"]
    assert sorted(await held(door, {"query": "orders"})) == ["a-1", "d-1"]
    assert await held(door, {"query": "records"}) == ["d-1"]
    assert await held(door, {"query": "legacy"}) == ["a-1"]
    assert await held(door, {"query": "m4i_data_entity"}) == ["d-1"]
    assert await held(door, {"query": "data"}) == []


@pytest.mark.covers(X, rules=["AVR-15"])
async def test__a_word_of_three_letters_also_matches_inside_a_name_or_qualified_name(m4i: TypeRegistry) -> None:
    """``tes`` and ``est`` find ``test``, in any case, inside a name or a qualified name; a whole word ranks first.

    The description keeps whole words, a word shorter than three letters matches whole words only, and a
    ``*`` in the query keeps its prefix meaning without widening the fragment (AVR-15, DD-1032).
    """
    door = await opened(
        hold(m4i, "t-1", name="Test table"),
        hold(m4i, "c-1", name="Contest results"),
        hold(m4i, "q-1", name="Q", qualifiedName="sales.testing@x"),
        hold(m4i, "d-1", name="D", description="a test of things"),
        m4i=m4i,
    )

    inside = ["c-1", "q-1", "t-1"]
    assert sorted(await held(door, {"query": "tes"})) == inside
    assert sorted(await held(door, {"query": "est"})) == inside
    assert sorted(await held(door, {"query": "TES"})) == inside
    ranked = await held(door, {"query": "test"})
    assert ranked[0] == "t-1"  # whole in the name, and inside it
    assert ranked[1] == "d-1"  # whole in the description only
    assert sorted(ranked[2:]) == ["c-1", "q-1"]  # inside a longer word only
    assert await held(door, {"query": "te"}) == []
    assert sorted(await held(door, {"query": "te*"})) == ["d-1", "q-1", "t-1"]  # words beginning with te


@pytest.mark.covers(f"{V}.fragments", f"{V}.fragment_paths", rules=["AVR-15"])
def test__fragments_are_the_query_s_words_of_three_letters_once_over_the_name_paths(m4i: TypeRegistry) -> None:
    """The fragments are the words of at least three letters, lower-cased, once; matched in name and qualified name."""
    assert FRAGMENT_MIN_LENGTH == 3
    assert fragments("Tes te ORDERS tes* a-b") == ("tes", "orders")
    assert fragments("") == ()
    paths = fragment_paths(m4i)
    assert paths
    assert all(path.endswith((".name", ".qualifiedName")) for path in paths)
    assert not any(path.endswith(".description") for path in paths)


@pytest.mark.covers(X, f"{V}.door_fields", rules=["AVR-03"])
async def test__filters_take_values_lists_ranges_and_nested_objects(m4i: TypeRegistry) -> None:
    """A filter takes values, lists, ranges, or nested objects.

    One type or a list of them; a ``{from, to}`` over a quality sub-field, missing as zero (DD-530);
    ``all``, ``any`` and ``none`` nested (AVR-03).
    """
    door = await opened(
        hold(m4i, "a-1", TEST_ASSET, name="Legacy Orders"),
        hold(m4i, "d-1"),
        hold(m4i, "q-1", quality_totals=SCORED),
        m4i=m4i,
    )

    assert await held(door, {"filters": {"typeName": "m4i_data_entity"}}) == ["d-1", "q-1"]
    assert sorted(await held(door, {"filters": {"typeName": [TEST_ASSET, "m4i_data_entity"]}})) == ["a-1", "d-1", "q-1"]
    assert await held(door, {"filters": {"quality.overall.score": {"from": 0.5}}}) == ["q-1"]
    assert await held(door, {"filters": {"quality.overall.score": {"from": 0.0, "to": 0.5}}}) == ["a-1", "d-1"]
    nested = {"filters": {"all": [{"typeName": "m4i_data_entity"}, {"any": [{"name": "D-1"}, {"name": "NOPE"}]}]}}
    assert await held(door, nested) == ["d-1"]
    assert await held(door, {"filters": {"none": [{"typeName": "m4i_data_entity"}]}}) == ["a-1"]


@pytest.mark.covers(X, f"{V}.door_fields", rules=["AVR-05"])
async def test__facets_count_the_matching_values_most_first_empty_left_out(m4i: TypeRegistry) -> None:
    """A facet counts the matching values, most first, empty left out.

    Each asked field's ``{value, count}`` entries; ``size`` caps them; a boolean counts its ``false``;
    a quality score sub-field is one such name (AVR-05, DD-587).
    """
    door = await opened(
        hold(m4i, "a-1", TEST_ASSET, name="Legacy Orders"),
        hold(m4i, "d-1", labels=["important"]),
        hold(m4i, "q-1", quality_totals=SCORED, labels=["important"]),
        m4i=m4i,
    )

    answer = await door.search({"facets": ["labels", "typeName", "governed"], "limit": 1})
    assert list(answer["facets"]) == ["labels", "typeName", "governed"]
    assert answer["facets"]["labels"] == [{"value": "important", "count": 2}]
    assert answer["facets"]["typeName"] == [
        {"value": "m4i_data_entity", "count": 2},
        {"value": TEST_ASSET, "count": 1},
    ]
    assert answer["facets"]["governed"] == [{"value": False, "count": 3}]
    scored = await door.search({"facets": {"quality.overall.score": {"size": 5}}, "limit": 1})
    assert scored["facets"]["quality.overall.score"] == [
        {"value": 0.0, "count": 2},
        {"value": 0.75, "count": 1},
    ]
    capped = await door.search({"facets": {"labels": {"size": 1}}, "limit": 1})
    assert capped["facets"]["labels"] == [{"value": "important", "count": 2}]


@pytest.mark.covers(X, rules=["AVR-06"])
async def test__sort_orders_by_a_field_or_score_with_ties_by_guid(m4i: TypeRegistry) -> None:
    """A sort orders by a field or score, ties by GUID.

    ``createTime`` both ways; by default score down, ties by GUID; ``name`` sorts when ``filters.typeName``
    names one type (AVR-06, DD-586).
    """
    door = await opened(
        hold(m4i, "t-1", createTime=100),
        hold(m4i, "t-2", createTime=100),
        hold(m4i, "t-3", createTime=50),
        m4i=m4i,
    )

    assert await held(door, {"sort": {"createTime": "desc"}}) == ["t-1", "t-2", "t-3"]
    assert await held(door, {"sort": [{"createTime": "asc"}]}) == ["t-3", "t-1", "t-2"]
    assert await held(door, {"sort": {"createTime": "desc"}, "limit": 2}) == ["t-1", "t-2"]
    assert await held(door, {}) == ["t-1", "t-2", "t-3"]

    typed = await opened(
        hold(m4i, "n-1", "m4i_data_domain", name="Beta"),
        hold(m4i, "n-2", "m4i_data_domain", name="Alpha"),
        m4i=m4i,
    )
    assert await held(typed, {"filters": {"typeName": "m4i_data_domain"}, "sort": {"name": "asc"}}) == ["n-2", "n-1"]


@pytest.mark.covers(X, rules=["AVR-07"])
async def test__limit_and_offset_cut_the_page_and_total_counts_every_hit(m4i: TypeRegistry) -> None:
    """Ten cards by default; ``limit`` and ``offset`` move the window; ``total`` is the whole count (AVR-07)."""
    door = await opened(*(hold(m4i, f"t-{number}") for number in range(1, 13)), m4i=m4i)

    answer = await door.search({"limit": 2, "offset": 2})
    assert answer["total"] == 12
    assert [card["guid"] for card in answer["cards"]] == ["t-11", "t-12"]
    assert len((await door.search({}))["cards"]) == 10
    assert (await door.search({"limit": 100, "offset": 12}))["cards"] == []


@pytest.mark.covers(X, f"{V}._card", rules=["AVR-08"])
async def test__the_answer_holds_cards_facets_and_a_total(m4i: TypeRegistry) -> None:
    """The answer holds cards, facets, and a total.

    A card is 16.1's: its own fields, the derived ones, the roll-up per dimension (AVR-08, AVS-01).
    """
    door = await opened(
        hold(m4i, "d-1", description="Finance orders of records", labels=["important"], quality_totals=SCORED),
        m4i=m4i,
    )

    answer = await door.search({"facets": ["typeName"]})
    assert set(answer) == {"cards", "facets", "total"}
    assert answer["total"] == 1
    (card,) = answer["cards"]
    assert card["guid"] == card["qualifiedName"] == "d-1"
    assert card["name"] == card["displayText"] == "D-1"
    assert card["typeName"] == "m4i_data_entity"
    assert card["definition"] == "Finance orders of records"
    assert card["labels"] == ["important"]
    assert card["status"] == "ACTIVE"
    assert card["breadcrumb"] == []
    assert card["relations"] == []
    assert [entry["dimension"] for entry in card["quality"]] == [
        "accuracy",
        "completeness",
        "timeliness",
        "uniqueness",
        "validity",
        "overall",
    ]
    assert card["quality"][-1]["score"] == 0.75
    assert answer["facets"]["typeName"] == [{"value": "m4i_data_entity", "count": 1}]


@pytest.mark.covers(X, f"{V}._card", rules=["VDR-13", "AVS-11"])
async def test__a_card_carries_the_verdicts_the_door_joined(m4i: TypeRegistry) -> None:
    """The door joins each card's refused governance verdicts from the verdicts index (VDR-13, AVS-11, DD-838).

    One read of the verdicts index answers the whole page, the way the propagated classifications do (VDR-12);
    an entity with no verdict documents answers the field empty, and a door without a store answers it empty
    for every card.
    """
    documents = ElasticsearchEntityDocuments(cast("AsyncElasticsearch", FakeClient()))
    await documents.prepare()
    await documents.write([(entity, None) for entity in (hold(m4i, "d-1"), hold(m4i, "d-2"))])
    refused = [
        StoredVerdict(
            id="d-1--r-z", entity_guid="d-1", guid="r-z", name="Zeta", compliant="0", noncompliant_message="no value"
        ),
        StoredVerdict(
            id="d-1--r-a",
            entity_guid="d-1",
            guid="r-a",
            name="Alpha",
            compliant="0",
            noncompliant_message="not carried",
        ),
        StoredVerdict(id="d-1--r-p", entity_guid="d-1", guid="r-p", name="Passes", compliant="1"),
    ]
    await documents.replace_verdicts({"d-1": refused})

    answer = await ViewSearchEngine(documents, m4i, EntityStore(m4i, documents)).search({"limit": 10})
    by_guid = {card["guid"]: card["verdicts"] for card in answer["cards"]}

    assert by_guid["d-1"] == [
        {"rule": "r-a", "name": "Alpha", "message": "not carried"},
        {"rule": "r-z", "name": "Zeta", "message": "no value"},
    ]  # refused only, by rule name (AVS-11)
    assert by_guid["d-2"] == []  # no verdict documents: the field is there and empty (AVS-05)
    bare = await ViewSearchEngine(documents, m4i).search({"limit": 10})
    assert all(card["verdicts"] == [] for card in bare["cards"])  # a door without a store joins none (VDR-13)


@pytest.mark.covers(X, f"{V}._card", f"{V}.door_fields", rules=["RPS-06"])
async def test__a_card_answers_has_parent_and_a_filter_takes_it(m4i: TypeRegistry) -> None:
    """``hasParent`` is the stored boolean: true on a parented document, false without one, filterable (RPS-06)."""
    door = await opened(
        hold(m4i, "d-1", document={"hasparent": True}),
        hold(m4i, "d-2", document={}),
        hold(m4i, "d-3"),
        m4i=m4i,
    )

    answer = await door.search({"limit": 10})
    by_guid = {card["guid"]: card["hasParent"] for card in answer["cards"]}

    assert by_guid == {"d-1": True, "d-2": False, "d-3": False}
    assert await held(door, {"filters": {"hasParent": False}}) == ["d-2", "d-3"]
    assert await held(door, {"filters": {"hasParent": True}}) == ["d-1"]


@pytest.mark.covers(X, f"{V}.door_fields", rules=["RPS-06", "DCP-06"])
async def test__the_picker_filter_finds_only_datasets_no_collection_holds(m4i: TypeRegistry) -> None:
    """The collection's ``datasets`` picker filters on ``hasParent`` false, so a dataset a collection already
    holds drops out of its sibling's search and a free one stays (DCP-06, RPS-07).
    """  # noqa: D205 - one sentence
    door = await opened(
        hold(m4i, "s-1", "m4i_dataset", document={"hasparent": True}),
        hold(m4i, "s-2", "m4i_dataset", document={"hasparent": False}),
        hold(m4i, "c-1", "m4i_collection", document={"hasparent": False}),
        m4i=m4i,
    )

    free = await door.search({"filters": {"typeName": "m4i_dataset", "hasParent": False}, "limit": 10})

    assert [card["guid"] for card in free["cards"]] == ["s-2"]


@pytest.mark.covers(X, rules=["AVR-09"])
async def test__only_active_entities_are_in_the_door_marking_stale_documents(m4i: TypeRegistry) -> None:
    """A deleted entity is out; a stale document is answered with its mark and filters by it (AVR-09, AVS-06)."""
    door = await opened(
        hold(m4i, "d-1", document={}),
        hold(m4i, "s-1", document={"stale": True}),
        hold(m4i, "x-9", state=EntityStatus.DELETED),
        m4i=m4i,
    )

    assert sorted(await held(door, {})) == ["d-1", "s-1"]
    answer = await door.search({})
    assert {card["guid"]: card["stale"] for card in answer["cards"]} == {"d-1": False, "s-1": True}
    assert await held(door, {"filters": {"stale": True}}) == ["s-1"]
    assert await held(door, {"filters": {"stale": False}}) == ["d-1"]


@pytest.mark.covers(X, f"{V}.door_fields", rules=["AVR-11", "AVR-14"])
async def test__an_m4i_entity_without_a_document_is_in_the_door_and_no_other_type_is(m4i: TypeRegistry) -> None:
    """Only the catalogue's ``m4i_`` types are in the door; one without a document still is.

    An ``m4i_`` entity with no document matches an empty query and its own name, and answers empty derived
    fields, marked stale as one awaiting its document (AVR-11, AVS-02, ASD-04). An entity of a type outside
    the catalogue (Atlas's ``Asset``, the server's own ``__AtlasMetricsStat`` and ``__AtlasAuditEntry``) is
    in no answer, no facet and no total, even when ``filters.typeName`` names its type (AVR-14, DD-1031).
    """
    door = await opened(
        hold(m4i, "a-1", TEST_ASSET, name="Legacy Orders"),
        hold(m4i, "d-1"),
        hold(m4i, "x-1", "Asset", name="Other Orders"),
        hold(m4i, "x-2", "__AtlasMetricsStat"),
        hold(m4i, "x-3", "__AtlasAuditEntry"),
        m4i=m4i,
    )

    answer = await door.search({"query": "orders"})
    (card,) = answer["cards"]
    assert card["guid"] == "a-1"
    assert card["breadcrumb"] == []
    assert card["relations"] == []
    assert card["quality"] == []
    assert card["stale"] is True
    everything = await door.search({"facets": ["typeName"]})
    assert sorted(card["guid"] for card in everything["cards"]) == ["a-1", "d-1"]
    assert everything["total"] == 2
    assert {entry["value"] for entry in everything["facets"]["typeName"]} == {TEST_ASSET, "m4i_data_entity"}
    assert await held(door, {"filters": {"typeName": TEST_ASSET}}) == ["a-1"]
    assert await held(door, {"filters": {"typeName": ["Asset", "__AtlasMetricsStat", "__AtlasAuditEntry"]}}) == []


@pytest.mark.covers(f"{V}.parse", f"{V}._refuse", rules=["AVR-02", "AVR-05", "AVR-07", "AVR-13"])
async def test__a_request_the_door_refuses_is_answered_with_one_message_per_problem(m4i: TypeRegistry) -> None:
    """A request the door refuses names every problem.

    Unknown options, kinds and bounds; a facet of a number or of a field of no single value; each problem
    named once, all of them (AVR-02, AVR-05, AVR-07, AVR-13).
    """
    door = await opened(
        hold(m4i, "d-1", name="Beta"),
        hold(m4i, "n-1", "m4i_data_domain"),
        m4i=m4i,
    )

    assert await refused(door, []) == ["The request body must be a JSON object"]
    assert await refused(door, {"bogus": 1, "query": 7}) == [
        "The request holds an unknown option: bogus",
        "Query must be a string",
    ]
    assert await refused(door, {"limit": 0, "offset": 10_001}) == [
        "Limit must be between 1 and 100",
        "Offset must be between 0 and 10000",
    ]
    assert await refused(door, {"filters": {"nope": "x"}}) == ["Filters contains an unknown field: nope"]
    assert await refused(door, {"facets": ["createTime"]}) == [
        "Facet for createTime: number fields hold no values to count"
    ]
    assert await refused(door, {"facets": {"typeName": {"size": 251}}}) == [
        "Facet size for typeName must be between 1 and 250"
    ]
    assert await refused(door, {"sort": {"name": "asc"}}) == [
        "Sort by name needs one stored value: filters.typeName must name one type"
    ]
    assert await refused(door, {"facets": {"name": {}}}) == ["Facet for name: the field holds no single value to count"]
    assert await held(door, {"facets": {"name": {}}, "filters": {"typeName": "m4i_data_domain"}}) == ["n-1"]


@pytest.mark.covers(f"{V}.name_paths", f"{V}.door_fields", f"{V}.query_fields", rules=["AVR-03", "AVR-04"])
def test__one_type_narrows_what_every_type_holds_under_its_own_name(m4i: TypeRegistry) -> None:
    """One type narrows what every type holds under its own name.

    Un-narrowed, ``name`` holds every defining type's path; narrowed, one path and its analysed sub-field;
    the query reaches both, the exact fields whole (AVR-03, AVR-04, DD-586).
    """
    untyped = door_fields(m4i)
    typed = door_fields(m4i, "m4i_data_domain")

    assert untyped["name"].path is None
    assert "search.keyword.Asset.name" in (untyped["name"].paths or ())
    assert typed["name"].path == "search.keyword.m4i_data_domain.name"
    assert typed["name"].text == "search.keyword.m4i_data_domain.name.text"
    assert typed["description"].path is None
    fields = query_fields(m4i)
    assert fields["typeName"] == 1.0
    assert fields["classificationNames"] == 1.0
    assert "search.keyword.Asset.name.text" in fields


@pytest.fixture(scope="module")
def sample_door() -> tuple[ViewSearchEngine, AppSearchEngine]:
    """The sample catalogue imported and indexed once: the door and 14.4's engine over it."""
    documents = asyncio.run(indexed_sample())
    registry = asyncio.run(m4i_types()).registry
    return ViewSearchEngine(documents, registry), AppSearchEngine(documents)


@pytest.mark.covers(X, f"{V}.door_fields", rules=["AVR-05", "AVR-08", "AVR-11"])
def test__the_sample_answers_what_14_4_answered_plus_the_entities_it_left_out(
    sample_door: tuple[ViewSearchEngine, AppSearchEngine],
) -> None:
    """The door answers what 14.4 answered, plus what it left out.

    The engine's 654 documents (DV-185, DV-195) plus the active source entities it never derived and, from 12.9,
    the 42 score entities the sample ships (DD-500, DD-858); each type's facet count is what ``atlas-dev``
    counted for the same sample (AVR-11, DD-586).
    """
    door, engine = sample_door
    answer = asyncio.run(door.search({"facets": {"typeName": {"size": 250}}, "limit": 1}))
    held_by_engine = asyncio.run(engine.search({"query": "", "facets": {"typename": {"type": "value", "size": 250}}}))

    counted = {entry["value"]: entry["count"] for entry in answer["facets"]["typeName"]}
    expected = legacy_counts("typename")
    assert answer["total"] == 699
    assert held_by_engine["meta"]["page"]["total_results"] == 654
    for value, count in expected.items():
        assert counted[value] == count
    assert set(counted) - set(expected) == {"m4i_source", "m4i_dq_score"}
    assert counted["m4i_dq_score"] == 42


@pytest.mark.covers(X, f"{V}.door_fields", f"{V}._service_types", rules=["VSR-01"])
async def test__owner_counts_the_owners_and_service_type_sums_the_types_by_service(m4i: TypeRegistry) -> None:
    """``owner`` counts Asset's owners; ``serviceType`` sums the type counts by service type.

    Each is asked as any other facet; the roll-up counts every matched entity's type and not the page of
    cards, most first, ties by name, a service type counted none left out; ``size`` caps each (VSR-01,
    DD-093, DD-599).
    """
    # The shipped metamodel is one service, so the roll-up's second service rides a
    # type the test registers on its own copy of the registry.
    two_services = TransientTypeRegistry.copy_of(m4i)
    two_services.add_type(AtlasEntityDef(name="m4i_test_bucket", super_types=["DataSet"], service_type="aws"))
    door = await opened(
        hold(two_services, "a-1", TEST_ASSET, owner="alice"),
        hold(two_services, "g-1", TEST_DATASET, owner="bob"),
        hold(two_services, "w-1", "m4i_test_bucket"),
        m4i=two_services,
    )

    assert (await door.search({"facets": ["owner"]}))["facets"]["owner"] == [
        {"value": "alice", "count": 1},
        {"value": "bob", "count": 1},
    ]
    roll_up = await door.search({"facets": ["serviceType"], "limit": 1})
    assert roll_up["facets"]["serviceType"] == [
        {"value": "atlas_core", "count": 2},
        {"value": "aws", "count": 1},
    ]
    short = await door.search({"facets": {"typeName": {"size": 1}, "serviceType": {"size": 2}}})
    assert len(short["facets"]["typeName"]) == 1
    assert short["facets"]["serviceType"] == [{"value": "atlas_core", "count": 2}, {"value": "aws", "count": 1}]


@pytest.mark.covers(X, f"{V}._facets", rules=["VSR-01"])
async def test__the_two_facet_names_are_always_accepted_and_answer_empty_where_there_is_nothing(
    m4i: TypeRegistry,
) -> None:
    """The two names are always accepted and answer empty where the registry or the entities hold nothing.

    A registry without Asset's owner attribute knows the name and counts no one, as DD-093 does; only the
    asked size is ever refused, as with any facet (VSR-01, DD-599).
    """
    door = await opened(hold(m4i, "d-1"), m4i=m4i)
    assert (await door.search({"facets": ["owner", "serviceType"]}))["facets"]["owner"] == []

    documents = ElasticsearchEntityDocuments(cast("AsyncElasticsearch", FakeClient()))
    await documents.prepare()
    bare = await ViewSearchEngine(documents, TypeRegistry()).search({"facets": ["owner", "serviceType"]})
    assert bare == {"cards": [], "facets": {"owner": [], "serviceType": []}, "total": 0}

    assert await refused(door, {"facets": {"serviceType": {"size": 0}}}) == [
        "Facet size for serviceType must be between 1 and 250"
    ]
    assert await refused(door, {"facets": {"owner": {"size": 251}}}) == [
        "Facet size for owner must be between 1 and 250"
    ]


@pytest.mark.covers(X, rules=["VSR-02"])
async def test__the_new_facet_names_leave_every_other_answer_as_it_was(m4i: TypeRegistry) -> None:
    """The two new names change no card, no total and no other facet, and unknown names stay refused.

    The same query asked with or without them answers the same cards; a name near them is still no field
    of the door (VSR-02).
    """
    door = await opened(hold(m4i, "a-1", TEST_ASSET, owner="alice"), hold(m4i, "d-1"), m4i=m4i)

    plain = await door.search({})
    asked = await door.search({"facets": ["owner", "serviceType"]})
    assert asked["cards"] == plain["cards"]
    assert asked["total"] == plain["total"]
    assert list(asked["facets"]) == ["owner", "serviceType"]
    assert await refused(door, {"facets": ["ownern"]}) == ["Facets contains an unknown field: ownern"]


@pytest.mark.covers(X, f"{V}._fold_pairs", rules=["VSR-11"])
async def test__the_alias_facet_counts_each_type_and_alias_pair(m4i: TypeRegistry) -> None:
    """``typeAlias`` counts the pair of type and alias: one row each, most counted first, no alias left out.

    An entity without an alias counts in no pair; the same alias under two types is two rows; the order is
    count down, then alias, then type; the type facet answers as it did without the new name (VSR-11).
    """
    door = await opened(
        hold(m4i, "k-1", "m4i_dataset", typeAlias="Kafka Topic"),
        hold(m4i, "k-2", "m4i_dataset", typeAlias="Kafka Topic"),
        hold(m4i, "p-1", "m4i_dataset", typeAlias="Postgres Table"),
        hold(m4i, "c-1", "m4i_collection", typeAlias="Kafka Topic"),
        hold(m4i, "b-1", "m4i_dataset"),
        hold(m4i, "e-1", "m4i_dataset", typeAlias=""),
        m4i=m4i,
    )

    answer = await door.search({"facets": ["typeName", "typeAlias"], "limit": 1})

    assert list(answer["facets"]) == ["typeName", "typeAlias"]
    assert answer["facets"]["typeAlias"] == [
        {"value": "Kafka Topic", "count": 2, "typeName": "m4i_dataset"},
        {"value": "Kafka Topic", "count": 1, "typeName": "m4i_collection"},
        {"value": "Postgres Table", "count": 1, "typeName": "m4i_dataset"},
    ]  # count down, then alias, then type; an entity with no alias, or an empty one, counts nowhere (VSR-11)
    assert answer["facets"]["typeName"] == [
        {"value": "m4i_dataset", "count": 5},
        {"value": "m4i_collection", "count": 1},
    ]  # the type facet answer is unchanged (VSR-11)
    capped = await door.search({"facets": {"typeAlias": {"size": 2}}, "limit": 1})
    assert len(capped["facets"]["typeAlias"]) == 2


@pytest.mark.covers(X, f"{V}._rewrite_alias_filters", f"{V}._fold_pairs", rules=["TGA-04", "TGA-06"])
async def test__vocabulary_aliases_resolve_cards_facets_and_legacy_filters(m4i: TypeRegistry) -> None:
    """Known GUIDs answer labels and stored identifiers; legacy text filters match both storage forms."""
    guid = "00000000-0000-4000-8000-000000000001"
    unknown = "00000000-0000-4000-8000-000000000099"
    aliases = [StoredTypeAlias(guid=guid, type_name="m4i_dataset", alias="Kafka Topic", normalized="kafka topic")]
    documents = ElasticsearchEntityDocuments(cast("AsyncElasticsearch", FakeClient()))
    await documents.prepare()
    await documents.write(
        [
            (
                hold(
                    m4i,
                    "k-1",
                    "m4i_dataset",
                    typeAlias=guid,
                ),
                None,
            ),
            (hold(m4i, "k-2", "m4i_dataset", typeAlias="Kafka Topic"), None),
            (hold(m4i, "x-1", "m4i_dataset", typeAlias=unknown), None),
        ]
    )
    door = ViewSearchEngine(documents, m4i, type_aliases=aliases)

    answer = await door.search({"facets": ["typeAlias"]})
    assert {card["guid"]: card.get("typeAlias") for card in answer["cards"]} == {
        "k-1": "Kafka Topic",
        "k-2": "Kafka Topic",
        "x-1": unknown,
    }
    assert answer["facets"]["typeAlias"] == [
        {"value": "Kafka Topic", "count": 2, "typeName": "m4i_dataset", "guid": guid},
        {"value": unknown, "count": 1, "typeName": "m4i_dataset"},
    ]
    assert await held(door, {"filters": {"typeAlias": guid}}) == ["k-1"]
    assert await held(door, {"filters": {"typeAlias": unknown}}) == ["x-1"]
    assert await held(door, {"filters": {"typeAlias": "Kafka Topic"}}) == ["k-1", "k-2"]
    assert await held(
        door,
        {"filters": {"all": [{"typeName": "m4i_dataset"}, {"typeAlias": "Kafka Topic"}]}},
    ) == ["k-1", "k-2"]


@pytest.mark.covers(f"{V}._rewrite_alias_filters", rules=["TGA-06"])
def test__alias_filter_rewriting_preserves_values_and_type_hierarchy(m4i: TypeRegistry) -> None:
    """Display aliases are type-scoped; stored GUIDs and non-string values remain unchanged."""
    dataset_guid = "00000000-0000-4000-8000-000000000001"
    collection_guid = "00000000-0000-4000-8000-000000000002"
    unknown_guid = "00000000-0000-4000-8000-000000000099"
    aliases = [
        StoredTypeAlias(guid=dataset_guid, type_name="m4i_dataset", alias="Kafka Topic", normalized="kafka topic"),
        StoredTypeAlias(
            guid=collection_guid, type_name="m4i_collection", alias="Kafka Topic", normalized="kafka topic"
        ),
    ]

    rewritten = _rewrite_alias_filters(
        {
            "filters": {
                "all": [
                    {
                        "typeName": "m4i_dataset",
                        "typeAlias": [
                            " Kafka Topic ",
                            dataset_guid,
                            collection_guid,
                            unknown_guid,
                            42,
                            None,
                            "Kafka Topic",
                        ],
                    },
                ]
            }
        },
        aliases,
        m4i,
    )

    assert rewritten == {
        "filters": {
            "all": [
                {
                    "typeName": "m4i_dataset",
                    "typeAlias": [
                        dataset_guid,
                        " Kafka Topic ",
                        collection_guid,
                        unknown_guid,
                        42,
                        None,
                        "Kafka Topic",
                    ],
                },
            ]
        }
    }
    assert _rewrite_alias_filters({"filters": {"typeAlias": "Kafka Topic"}}, [], m4i) == {
        "filters": {"typeAlias": ["Kafka Topic"]}
    }
    # A one-element string list names one type; a longer list remains unscoped.
    assert _rewrite_alias_filters(
        {"filters": {"typeName": ["m4i_dataset"], "typeAlias": "Kafka Topic"}}, aliases, m4i
    ) == {
        "filters": {
            "typeName": ["m4i_dataset"],
            "typeAlias": [dataset_guid, "Kafka Topic"],
        }
    }
    assert _rewrite_alias_filters(
        {"filters": {"typeName": ["m4i_dataset", "m4i_collection"], "typeAlias": "Kafka Topic"}}, aliases, m4i
    ) == {
        "filters": {
            "typeName": ["m4i_dataset", "m4i_collection"],
            "typeAlias": [dataset_guid, collection_guid, "Kafka Topic"],
        }
    }
    assert _rewrite_alias_filters(None, aliases, m4i) is None
    assert _rewrite_alias_filters({"filters": {"typeAlias": "Kafka Topic"}}, None, m4i) == {
        "filters": {"typeAlias": "Kafka Topic"}
    }


@pytest.mark.covers(f"{V}._rewrite_alias_filters", rules=["TGA-06"])
def test__alias_filter_type_scope_flows_through_any_and_none(m4i: TypeRegistry) -> None:
    """An enclosing type scopes nested alias expansion, while a child type and legacy values keep their meaning."""
    dataset_guid = "00000000-0000-4000-8000-000000000001"
    collection_guid = "00000000-0000-4000-8000-000000000002"
    unknown = "00000000-0000-4000-8000-000000000099"
    legacy = "Legacy Topic"
    aliases = [
        StoredTypeAlias(guid=dataset_guid, type_name="m4i_dataset", alias="Kafka Topic", normalized="kafka topic"),
        StoredTypeAlias(
            guid=collection_guid, type_name="m4i_collection", alias="Kafka Topic", normalized="kafka topic"
        ),
    ]

    # ``typeName`` is a sibling of ``any`` in the same conjunction, so only the dataset GUID applies.
    assert _rewrite_alias_filters(
        {
            "filters": {
                "typeName": "m4i_dataset",
                "any": [{"typeAlias": ["Kafka Topic", legacy, unknown]}],
            }
        },
        aliases,
        m4i,
    ) == {
        "filters": {
            "typeName": "m4i_dataset",
            "any": [{"typeAlias": [dataset_guid, "Kafka Topic", legacy, unknown]}],
        }
    }
    assert _rewrite_alias_filters(
        {"filters": {"typeName": "m4i_dataset", "none": [{"typeAlias": "Kafka Topic"}]}}, aliases, m4i
    ) == {"filters": {"typeName": "m4i_dataset", "none": [{"typeAlias": [dataset_guid, "Kafka Topic"]}]}}
    # A child type overrides the inherited type instead of expanding into the parent's vocabulary.
    assert _rewrite_alias_filters(
        {
            "filters": {
                "typeName": "m4i_dataset",
                "any": [{"typeName": "m4i_collection", "typeAlias": "Kafka Topic"}],
            }
        },
        aliases,
        m4i,
    ) == {
        "filters": {
            "typeName": "m4i_dataset",
            "any": [{"typeName": "m4i_collection", "typeAlias": [collection_guid, "Kafka Topic"]}],
        }
    }
    # A type in a sibling branch of the same ``all`` conjunction scopes the alias branch too.
    assert _rewrite_alias_filters(
        {"filters": {"all": [{"typeName": "m4i_dataset"}, {"typeAlias": "Kafka Topic"}]}}, aliases, m4i
    ) == {"filters": {"all": [{"typeName": "m4i_dataset"}, {"typeAlias": [dataset_guid, "Kafka Topic"]}]}}


@pytest.mark.covers(f"{V}._fold_pairs", rules=["VSR-11", "TGA-04"])
def test__alias_facet_rows_keep_unknown_uuid_shaped_legacy_text(m4i: TypeRegistry) -> None:
    """Known GUIDs resolve to labels; unknown UUID-shaped values remain rows without a GUID."""
    guid = "00000000-0000-4000-8000-000000000001"
    unknown = "00000000-0000-4000-8000-000000000099"
    aliases = [StoredTypeAlias(guid=guid, type_name="m4i_dataset", alias="Kafka Topic", normalized="kafka topic")]
    buckets = [
        {"key": {"type": "m4i_dataset", "alias": guid}, "doc_count": 2},
        {"key": {"type": "m4i_dataset", "alias": unknown}, "doc_count": 5},
        {"key": {"type": "m4i_dataset", "alias": "Legacy Topic"}, "doc_count": 1},
    ]

    assert _fold_pairs(buckets, 10, aliases, m4i) == [
        {"value": unknown, "count": 5, "typeName": "m4i_dataset"},
        {"value": "Kafka Topic", "count": 2, "typeName": "m4i_dataset", "guid": guid},
        {"value": "Legacy Topic", "count": 1, "typeName": "m4i_dataset"},
    ]
    assert _fold_pairs(buckets, 10, [], m4i) == [
        {"value": unknown, "count": 5, "typeName": "m4i_dataset"},
        {"value": guid, "count": 2, "typeName": "m4i_dataset"},
        {"value": "Legacy Topic", "count": 1, "typeName": "m4i_dataset"},
    ]
    # Without a supplied vocabulary, UUID-shaped values are not shown as raw legacy text.
    assert _fold_pairs(buckets, 10, None, m4i) == [
        {"value": "Legacy Topic", "count": 1, "typeName": "m4i_dataset"},
    ]


@pytest.mark.covers(f"{V}._fold_pairs", rules=["VSR-11", "TGA-04"])
def test__legacy_uuid_shaped_facet_identity_uses_exact_stored_text(m4i: TypeRegistry) -> None:
    """Legacy UUID-shaped facet values differing only by case remain distinct rows (DD-1049)."""
    lower = "00000000-0000-4000-8000-00000000000a"
    upper = lower.upper()
    aliases = [
        StoredTypeAlias(
            guid="00000000-0000-4000-8000-000000000001",
            type_name="m4i_dataset",
            alias="Kafka Topic",
            normalized="kafka topic",
        )
    ]
    buckets = [
        {"key": {"type": "m4i_dataset", "alias": lower}, "doc_count": 1},
        {"key": {"type": "m4i_dataset", "alias": upper}, "doc_count": 2},
    ]

    assert _fold_pairs(buckets, 10, aliases, m4i) == [
        {"value": upper, "count": 2, "typeName": "m4i_dataset"},
        {"value": lower, "count": 1, "typeName": "m4i_dataset"},
    ]


@pytest.mark.covers(f"{V}._fold_pairs", rules=["VSR-11", "TGA-04"])
def test__alias_facet_omits_a_known_guid_outside_the_type_hierarchy(m4i: TypeRegistry) -> None:
    """A known vocabulary GUID outside the entity's type hierarchy is not legacy text (DD-1049)."""
    guid = "00000000-0000-4000-8000-000000000001"
    aliases = [StoredTypeAlias(guid=guid, type_name="m4i_collection", alias="Kafka Topic", normalized="kafka topic")]
    buckets = [{"key": {"type": "m4i_dataset", "alias": guid}, "doc_count": 3}]

    assert _fold_pairs(buckets, 10, aliases, m4i) == []


@pytest.mark.covers(f"{V}._rewrite_alias_filters", rules=["TGA-06"])
def test__known_inapplicable_guid_filter_expands_applicable_alias_label_candidates(m4i: TypeRegistry) -> None:
    """A known GUID outside the type scope keeps its forms and still expands applicable label candidates."""
    guid = "00000000-0000-4000-8000-000000000002"
    label_guid = "00000000-0000-4000-8000-000000000001"
    aliases = [
        StoredTypeAlias(
            guid=guid,
            type_name="m4i_collection",
            alias="Kafka Topic",
            normalized="kafka topic",
        ),
        StoredTypeAlias(
            guid=label_guid,
            type_name="m4i_dataset",
            alias=guid,
            normalized=guid.casefold(),
        ),
    ]

    assert _rewrite_alias_filters({"filters": {"typeName": "m4i_dataset", "typeAlias": guid}}, aliases, m4i) == {
        "filters": {
            "typeName": "m4i_dataset",
            "typeAlias": [guid, label_guid],
        }
    }


@pytest.mark.covers(f"{V}._rewrite_alias_filters", rules=["TGA-06"])
def test__unknown_uuid_shaped_filter_stays_legacy_text(m4i: TypeRegistry) -> None:
    """An unknown UUID-shaped filter keeps its stored text and is not rewritten as a GUID-only filter."""
    aliases = [
        StoredTypeAlias(
            guid="00000000-0000-4000-8000-000000000001",
            type_name="m4i_dataset",
            alias="Kafka Topic",
            normalized="kafka topic",
        )
    ]
    legacy = "00000000-0000-4000-8000-00000000000A"

    assert _rewrite_alias_filters({"filters": {"typeAlias": legacy}}, aliases, m4i) == {
        "filters": {"typeAlias": [legacy]}
    }
    assert _rewrite_alias_filters({"filters": {"typeAlias": legacy.lower()}}, aliases, m4i) == {
        "filters": {"typeAlias": [legacy.lower()]}
    }


@pytest.mark.covers(X, f"{V}._rewrite_alias_filters", f"{V}._fold_pairs", rules=["TGA-04", "TGA-06"])
async def test__guid_comparisons_are_case_insensitive(m4i: TypeRegistry) -> None:
    """Upper-case stored and filter GUIDs resolve the same vocabulary entry (DD-1047)."""
    guid = "00000000-0000-4000-8000-000000000001"
    aliases = [StoredTypeAlias(guid=guid, type_name="m4i_dataset", alias="Kafka Topic", normalized="kafka topic")]
    documents = ElasticsearchEntityDocuments(cast("AsyncElasticsearch", FakeClient()))
    await documents.prepare()
    await documents.write(
        [
            (hold(m4i, "k-1", "m4i_dataset", typeAlias=guid), None),
            (hold(m4i, "k-2", "m4i_dataset", typeAlias=guid.upper()), None),
        ]
    )
    door = ViewSearchEngine(documents, m4i, type_aliases=aliases)

    answer = await door.search({"facets": ["typeAlias"]})
    assert {card["guid"]: card.get("typeAlias") for card in answer["cards"]} == {
        "k-1": "Kafka Topic",
        "k-2": "Kafka Topic",
    }
    assert answer["facets"]["typeAlias"] == [
        {"value": "Kafka Topic", "count": 2, "typeName": "m4i_dataset", "guid": guid}
    ]
    assert await held(door, {"filters": {"typeAlias": guid.upper()}}) == ["k-1", "k-2"]


@pytest.mark.covers(f"{V}._rewrite_alias_filters", rules=["TGA-06"])
def test__an_uppercase_guid_filter_keeps_its_canonical_form(m4i: TypeRegistry) -> None:
    """A GUID filter is rewritten with its canonical lower-case form beside the stored text (DD-1047)."""
    guid = "00000000-0000-4000-8000-00000000000a"
    upper = guid.upper()
    aliases = [StoredTypeAlias(guid=guid, type_name="m4i_dataset", alias="Kafka Topic", normalized="kafka topic")]

    assert _rewrite_alias_filters({"filters": {"typeAlias": upper}}, aliases, m4i) == {
        "filters": {"typeAlias": [guid, upper]}
    }
    # A lower-case GUID and legacy text keep their existing rewriting.
    assert _rewrite_alias_filters({"filters": {"typeAlias": guid}}, aliases, m4i) == {"filters": {"typeAlias": [guid]}}
    assert _rewrite_alias_filters({"filters": {"typeAlias": "Kafka Topic"}}, aliases, m4i) == {
        "filters": {"typeAlias": [guid, "Kafka Topic"]}
    }


@pytest.mark.covers(X, f"{V}.alias_path", f"{V}.door_fields", rules=["VSR-12"])
async def test__the_alias_filter_takes_the_whole_value_and_a_registry_without_one_answers_empty(
    m4i: TypeRegistry,
) -> None:
    """A ``typeAlias`` filter takes the whole value; a registry that defines no such attribute answers the
    facet empty rather than refused, and its path is whatever type the registry defines it under (VSR-12).
    """  # noqa: D205 - one sentence
    door = await opened(
        hold(m4i, "k-1", "m4i_dataset", typeAlias="Kafka Topic"),
        hold(m4i, "p-1", "m4i_dataset", typeAlias="Postgres Table"),
        hold(m4i, "b-1", "m4i_dataset"),
        m4i=m4i,
    )

    assert await held(door, {"filters": {"typeAlias": "Kafka Topic"}}) == ["k-1"]
    assert await held(door, {"filters": {"typeAlias": "kafka"}}) == []  # whole values only, never words
    assert await held(door, {"filters": {"typeAlias": ["Kafka Topic", "Postgres Table"]}}) == ["k-1", "p-1"]
    assert door_fields(m4i)["typeAlias"].path == "search.keyword.m4i_referenceable.typeAlias"

    documents = ElasticsearchEntityDocuments(cast("AsyncElasticsearch", FakeClient()))
    await documents.prepare()
    bare = await ViewSearchEngine(documents, TypeRegistry()).search({"facets": ["typeAlias"]})
    assert bare == {"cards": [], "facets": {"typeAlias": []}, "total": 0}  # accepted, not refused (VSR-12)


@pytest.mark.covers(X, f"{V}.ViewSearchEngine._pair_rows", rules=["VSR-13"])
async def test__the_pair_count_pages_until_the_pairs_run_out_and_the_size_caps_them(m4i: TypeRegistry) -> None:
    """The pair count pages past one page of pairs, and the asked size caps the answer (VSR-13).

    More pairs than a page: every pair is still counted, so the composite was paged to its end; the asked
    size caps the rows, most counted first.
    """
    aliased = [hold(m4i, f"a-{number}", "m4i_dataset", typeAlias=f"Alias {number:03d}") for number in range(120)]
    door = await opened(*aliased, m4i=m4i)

    answer = await door.search({"facets": {"typeAlias": {"size": 250}}, "limit": 1})

    assert len(answer["facets"]["typeAlias"]) == 120  # 120 pairs: the 100-pair page was paged (VSR-13)
    assert answer["facets"]["typeAlias"][0] == {"value": "Alias 000", "count": 1, "typeName": "m4i_dataset"}
    capped = await door.search({"facets": {"typeAlias": {"size": 7}}, "limit": 1})
    assert len(capped["facets"]["typeAlias"]) == 7
