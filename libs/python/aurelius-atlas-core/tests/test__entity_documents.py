"""``ElasticsearchEntityDocuments`` (ENS-01, ENS-04, ENS-05, ENS-07, ENS-08, ENS-09, ASG-08) on the fake client."""

from decimal import Decimal
from typing import Any, cast

import pytest
from aurelius_atlas_core import documents_es
from aurelius_atlas_core.app_search_document import (
    SCORE_TYPE,
    VERDICT_FIELDS,
    StoredVerdict,
    verdict_mapping,
)
from aurelius_atlas_core.documents_es import ElasticsearchEntityDocuments
from aurelius_atlas_core.entity_documents import (
    EntityDocuments,
    JournalEntry,
    LinkedWrite,
    Reservation,
    StoreDocuments,
)
from aurelius_atlas_core.free_text import TextQuery
from aurelius_atlas_core.index_setup import (
    CLASSIFICATION_MAPPING,
    ENTITY_FIELD_LIMIT,
    ENTITY_MAPPING,
    RELATIONSHIP_MAPPING,
    TASK_MAPPING,
    Linked,
    LinkedKind,
)
from aurelius_atlas_core.search_query import Criterion, Filter, Group, SearchQuery, Test, selects
from aurelius_atlas_core.stored_classification import StoredClassification
from aurelius_atlas_core.stored_entity import StoredEntity, StoredQualityResult
from aurelius_atlas_core.stored_relationship import StoredRelationship
from aurelius_atlas_core.stored_task import StoredTask
from aurelius_atlas_core.testing.memory import MemoryEntityDocuments
from aurelius_atlas_core.typedef_document import DocumentVersion
from aurelius_atlas_model.base import AtlasModel
from aurelius_atlas_model.discovery import Condition
from aurelius_atlas_model.instance import EntityStatus
from aurelius_atlas_model.tasks import TaskStatus
from aurelius_atlas_store_es.testing.fake import FakeClient
from elasticsearch import AsyncElasticsearch

D = "aurelius_atlas_core.entity_documents"
E = "aurelius_atlas_core.documents_es.ElasticsearchEntityDocuments"


def _wire_names(model: type[AtlasModel]) -> set[str]:
    """The names the model's fields answer to on the wire."""
    return {info.alias or name for name, info in model.model_fields.items()}


INDEXED = [
    ("entities", ENTITY_MAPPING, StoredEntity, {"attributes", "customAttributes", "search"}),
    ("relationships", RELATIONSHIP_MAPPING, StoredRelationship, {"attributes"}),
    ("classifications", CLASSIFICATION_MAPPING, StoredClassification, {"attributes"}),
    ("tasks", TASK_MAPPING, StoredTask, set()),
    ("gov-quality", verdict_mapping(), StoredVerdict, set()),
]
"""Each index's mapping, the model its documents are read as, and the fields that hold untyped values."""


@pytest.mark.parametrize("index", INDEXED, ids=[item[0] for item in INDEXED])
def test__every_mapped_field_is_a_field_of_the_stored_model(
    index: tuple[str, dict[str, Any], type[AtlasModel], set[str]],
) -> None:
    """The stored index's fields and the model's names are one contract: an index maps no field the model
    lacks, so a read of a document the store wrote never loses one (DD-560).
    """  # noqa: D205 - one sentence
    _, mapping, model, untyped = index
    mapped = set(mapping["properties"]) - untyped

    assert mapped - _wire_names(model) == set()


@pytest.fixture
def fake() -> FakeClient:
    """An empty fake client."""
    return FakeClient()


@pytest.fixture
async def documents(fake: FakeClient) -> ElasticsearchEntityDocuments:
    """Prepared documents under the prefix ``t``."""
    documents = ElasticsearchEntityDocuments(cast("AsyncElasticsearch", fake), prefix="t")
    await documents.prepare()
    return documents


def entity(guid: str, **attributes: object) -> StoredEntity:
    """A stored ``table``."""
    return StoredEntity(guid=guid, type_name="table", attributes=attributes)


@pytest.mark.covers(
    f"{E}.prepare",
    f"{E}.aliases",
    rules=["ENS-01", "REL-05", "CLS-02", "TSK-02", "ASG-03", "EDS-01", "EDS-02"],
)
async def test__seven_aliases_are_created_once(fake: FakeClient) -> None:
    """An index behind each alias; a second prepare changes nothing."""
    documents = ElasticsearchEntityDocuments(cast("AsyncElasticsearch", fake))

    await documents.prepare()
    await documents.prepare()

    assert documents.aliases == (
        "aurelius-atlas-entities",
        "aurelius-atlas-unique-values",
        "aurelius-atlas-entity-journal",
        "aurelius-atlas-relationships",
        "aurelius-atlas-classifications",
        "aurelius-atlas-tasks",
        "aurelius-atlas-gov-quality",
    )
    assert fake.aliases == {alias: f"{alias}-000001" for alias in documents.aliases}


@pytest.mark.covers(f"{E}.prepare", rules=["ENS-01"])
async def test__prepare_survives_losing_each_create_to_another_server(fake: FakeClient) -> None:
    """Two servers booting on one store make the same indices: each lost create takes the existing path (DD-508).

    The fake loses one create per prepare; the four prepares cover the entity index (with its field limit
    re-applied on the existing path) and the plain ones, and every alias ends whole.
    """
    documents = ElasticsearchEntityDocuments(cast("AsyncElasticsearch", fake))
    for alias in documents.aliases:
        fake.race_lost = f"{alias}-000001"
        await documents.prepare()

    assert fake.aliases == {alias: f"{alias}-000001" for alias in documents.aliases}
    assert fake.index_settings[f"{documents.aliases[0]}-000001"]["index.mapping.total_fields.limit"] == (
        ENTITY_FIELD_LIMIT
    )


@pytest.mark.covers(f"{E}.write", f"{E}.get", rules=["ENS-04", "ENS-08"])
async def test__bulk_writes_create_or_replace_conditionally(documents: ElasticsearchEntityDocuments) -> None:
    """``create`` fails for an existing GUID, ``index`` for a stale version; decimals keep their digits."""
    first = await documents.write([(entity("a", **{"t.size": Decimal("1.10")}), None), (entity("b"), None)])
    read = await documents.get(["a", "b", "missing"])
    stale = DocumentVersion(read["a"].version.seq_no - 1, read["a"].version.primary_term)

    second = await documents.write(
        [(entity("a"), None), (entity("b", x=1), read["b"].version), (entity("a", y=2), stale)]
    )

    assert [(result.guid, result.written) for result in first] == [("a", True), ("b", True)]
    assert set(read) == {"a", "b"}
    assert str(read["a"].entity.attributes["t.size"]) == "1.10"
    assert [(result.written, result.conflict) for result in second] == [(False, True), (True, False), (False, True)]
    assert await documents.get([]) == {}


@pytest.mark.covers(f"{E}.restore", rules=["ENS-07", "ENS-11", "IDX-01"])
async def test__restore_puts_back_or_removes(documents: ElasticsearchEntityDocuments, fake: FakeClient) -> None:
    """A state before is indexed again; an entity that did not exist is deleted, twice without error.

    Every one of these writes carries the refresh (ENS-11).
    """
    await documents.write([(entity("a", x=2), None), (entity("b"), None)])

    await documents.restore("a", entity("a", x=1))
    await documents.restore("b", None)
    await documents.restore("b", None)

    read = await documents.get(["a", "b"])
    assert set(read) == {"a"}
    assert read["a"].entity.attributes == {"x": 1}
    assert set(fake.write_refreshes) == {("t-entities", "true")}
    assert fake.refreshes == []


@pytest.mark.covers(f"{E}.reserve", f"{E}.reservations", f"{E}.release", rules=["ENS-05", "ENS-11", "IDX-01"])
async def test__a_reservation_is_create_only_and_released_by_its_holder(
    documents: ElasticsearchEntityDocuments, fake: FakeClient
) -> None:
    """The second reservation of a key answers the holder; only the holder's GUID releases it.

    Reservations carry no refresh: ``mget`` reads them in real time (ENS-11, ENS-04).
    """
    first = Reservation.model_validate({"key": "k", "guid": "a", "write_id": "w1"})

    assert await documents.reserve(first) is None
    assert await documents.reserve(Reservation.model_validate({"key": "k", "guid": "b", "write_id": "w2"})) == first
    assert await documents.reservations(["k", "missing"]) == {"k": first}
    await documents.release("k", "b")
    assert await documents.reservations(["k"]) == {"k": first}
    await documents.release("k", "a")
    await documents.release("k", "a")
    assert await documents.reservations(["k"]) == {}
    assert await documents.reservations([]) == {}
    assert fake.write_refreshes == []


@pytest.mark.covers(
    f"{E}.reserve_many",
    "aurelius_atlas_core.testing.memory.MemoryEntityDocuments.reserve_many",
    rules=["ENS-05", "ENS-11", "IDX-01"],
)
async def test__many_reservations_rise_one_request_and_answer_the_holders(
    documents: ElasticsearchEntityDocuments, fake: FakeClient
) -> None:
    """A free key is taken by the request; a held one answers its holder, its own holder included; memory agrees.

    The taken keys come back by ``mget``, so the request costs two reads at most and none for an empty list (ENS-11).
    """
    first = Reservation.model_validate({"key": "k", "guid": "a", "write_id": "w1"})
    second = Reservation.model_validate({"key": "m", "guid": "b", "write_id": "w1"})

    assert await documents.reserve_many([first, second]) == {}
    assert await documents.reserve_many(
        [
            Reservation.model_validate({"key": "k", "guid": "b", "write_id": "w2"}),
            Reservation.model_validate({"key": "m", "guid": "b", "write_id": "w2"}),
        ]
    ) == {"k": first, "m": second}
    assert await documents.reserve_many([]) == {}
    assert await documents.reservations(["k", "m"]) == {"k": first, "m": second}
    assert fake.write_refreshes == []

    memory = MemoryEntityDocuments()
    assert await memory.reserve_many([first, second]) == {}
    assert await memory.reserve_many(
        [
            Reservation.model_validate({"key": "k", "guid": "b", "write_id": "w2"}),
            Reservation.model_validate({"key": "m", "guid": "b", "write_id": "w2"}),
        ]
    ) == {"k": first, "m": second}
    assert await memory.reserve_many([]) == {}


@pytest.mark.covers(
    f"{E}.put_journal", f"{E}.journal", f"{E}.get_journal", f"{E}.delete_journal", rules=["ENS-07", "ENS-11", "IDX-01"]
)
async def test__the_journal_holds_writes_in_flight(documents: ElasticsearchEntityDocuments, fake: FakeClient) -> None:
    """Entries are written and deleted without waiting for a refresh (DD-247), read by write id in real time, and
    deleted twice without error.
    """  # noqa: D205 - one sentence
    entry = JournalEntry(write_id="w", lease_until=5, before={"a": None}, reserved=["k"])

    await documents.put_journal(entry)
    listed = await documents.journal()
    found = await documents.get_journal("w")
    await documents.delete_journal("w")
    await documents.delete_journal("w")

    assert listed == [entry]
    assert found == entry
    assert listed[0].before_entity("a") is None
    assert await documents.journal() == []
    assert await documents.get_journal("w") is None
    assert fake.write_refreshes == []
    assert fake.refreshes == []


@pytest.mark.covers(f"{E}.journal", rules=["ENS-07"])
async def test__the_journal_pages_past_one_page_of_entries(
    documents: ElasticsearchEntityDocuments, fake: FakeClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Recovery sees every entry, not only the first page: the read asks again until a page comes back short."""
    monkeypatch.setattr(documents_es, "JOURNAL_PAGE", 4)
    entries = [JournalEntry(write_id=f"w{i:02}", lease_until=i) for i in range(10)]

    for entry in entries:
        await documents.put_journal(entry)

    assert await documents.journal() == entries
    assert fake.write_refreshes == []


@pytest.mark.covers(f"{E}.journal", f"{E}.prepare", rules=["ENS-07", "ENS-01"])
async def test__the_journal_sorts_on_a_field_its_index_maps(
    documents: ElasticsearchEntityDocuments, fake: FakeClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Recovery sorts the journal by ``writeId``, so the index must map it as a keyword.

    Elasticsearch refuses to sort on a field an index does not map, and the fake answers any sort regardless, so
    this reads the sort the paging search asks and checks it against the field the create-time mapping declares.
    """
    await documents.put_journal(JournalEntry(write_id="w", lease_until=1))
    searches: list[dict[str, Any]] = []
    answer = fake.search

    async def recorded(**request: Any) -> dict[str, Any]:  # noqa: ANN401 - Elasticsearch's keyword arguments
        searches.append(request)
        return await answer(**request)

    monkeypatch.setattr(fake, "search", recorded)
    await documents.journal()

    sorted_fields = {field for clause in searches[0]["sort"] for field in clause}
    mapped = set(fake.index_mappings["t-entity-journal-000001"]["properties"])
    assert sorted_fields == {"writeId"}
    assert sorted_fields <= mapped


@pytest.mark.covers(f"{D}.JournalEntry.before_entity", rules=["ENS-07"])
def test__a_journal_entry_keeps_the_state_before() -> None:
    """``before`` holds an entity's JSON, or null for one the write created."""
    entry = JournalEntry(write_id="w", lease_until=0, before={"a": entity("a", x=1).to_json(), "b": None})

    assert entry.before_entity("a") == entity("a", x=1)
    assert entry.before_entity("b") is None


@pytest.mark.covers(f"{E}.count_type", rules=["ENS-09", "ENS-11", "IDX-01"])
async def test__entities_of_a_type_are_counted_on_the_written_index(
    documents: ElasticsearchEntityDocuments, fake: FakeClient
) -> None:
    """Exactly the type, any state (DD-048).

    The count is a search, so the write that made the entities visible carried the refresh (ENS-11) —
    the count itself pays for none.
    """
    deleted = entity("b").model_copy(update={"state": EntityStatus.DELETED})
    await documents.write([(entity("a"), None), (deleted, None)])

    assert await documents.count_type("table") == 2
    assert await documents.count_type("view") == 0
    assert set(fake.write_refreshes) == {("t-entities", "true")}
    assert fake.refreshes == []


@pytest.mark.covers(
    *(
        f"{D}.EntityDocuments.{name}"
        for name in (
            "get",
            "get_linked",
            "without_app_search",
            "naming",
            "unseen_relationships",
            "without_embedding",
            "scores",
            "quality_holders",
            "governance_rules",
            "to_govern",
            "replace_verdicts",
            "write",
        )
    ),
    *(
        f"{D}.StoreDocuments.{name}"
        for name in (
            "prepare",
            "restore",
            "reserve",
            "reserve_many",
            "reservations",
            "release",
            "put_journal",
            "delete_journal",
            "journal",
            "get_journal",
            "count_type",
            "referring",
            "of_types",
            "classified",
            "list_tasks",
            "find_pending_tasks",
            "search",
            "classifications_of_types",
            "terms",
            "restore_linked",
            "count_linked_type",
        )
    ),
    rules=["ENS-07", "EDS-03"],
)
def test__both_implementations_are_entity_documents(documents: ElasticsearchEntityDocuments) -> None:
    """The store takes any ``StoreDocuments``, an indexer any ``EntityDocuments``: ES in the server, memory in tests."""
    assert isinstance(documents, EntityDocuments)
    assert isinstance(MemoryEntityDocuments(), EntityDocuments)
    assert isinstance(documents, StoreDocuments)
    assert isinstance(MemoryEntityDocuments(), StoreDocuments)


@pytest.mark.covers(
    f"{E}.referring", f"{E}.write", f"{E}.prepare", rules=["EDL-09", "EDL-10", "ENS-11", "IDX-01", "ASU-04"]
)
async def test__referring_entities_are_found_page_by_page_and_removals_are_bulk_deletes(
    documents: ElasticsearchEntityDocuments, fake: FakeClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """By ``references``, in pages; a removal is conditional; prepare maps new fields.

    The writes carry the refresh, the referring search pays for none (ENS-11).
    """
    monkeypatch.setattr(documents_es, "REFERRING_PAGE", 1)
    written = [
        entity("a").model_copy(update={"references": ["x"]}),
        entity("b").model_copy(update={"references": ["x", "y"]}),
        entity("c"),
    ]
    await documents.write([(item, None) for item in written])
    found = await documents.get(["c"])

    referring = await documents.referring(["x", "z"])
    removed = await documents.write([], [("c", found["c"].version), ("a", DocumentVersion(99, 1))])
    await documents.prepare()

    assert [item.entity.guid for item in referring] == ["a", "b"]
    assert await documents.referring([]) == []
    assert [(result.guid, result.written, result.conflict) for result in removed] == [
        ("c", True, False),
        ("a", False, True),
    ]
    assert set(await documents.get(["a", "c"])) == {"a"}
    assert set(fake.write_refreshes) == {("t-entities", "true")}
    assert fake.refreshes == []
    assert fake.mapping_updates == ["t-entities", "t-entity-journal", "t-relationships", "t-tasks"]


@pytest.mark.covers(f"{E}.classified", rules=["PRO-07"])
async def test__classified_entities_are_found_by_their_listed_instances(
    documents: ElasticsearchEntityDocuments,
) -> None:
    """By ``classificationGuids``, as referring entities are found (DD-076); the write carries the refresh (ENS-11)."""
    written = [
        entity("a").model_copy(update={"classification_guids": ["k"]}),
        entity("b").model_copy(update={"classification_guids": ["k", "m"]}),
        entity("c"),
    ]
    await documents.write([(item, None) for item in written])

    assert [item.entity.guid for item in await documents.classified(["k"])] == ["a", "b"]
    assert await documents.classified([]) == []


@pytest.mark.covers(f"{E}.list_tasks", rules=["TSK-04", "TSK-06"])
async def test__tasks_are_listed_oldest_first_all_or_open(
    documents: ElasticsearchEntityDocuments, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Oldest first, page by page; the open ones are ``PENDING`` or ``IN_PROGRESS``."""
    monkeypatch.setattr(documents_es, "TASK_PAGE", 1)
    tasks = [
        StoredTask(guid="a", type="t", created_time=1, status=TaskStatus.IN_PROGRESS),
        StoredTask(guid="b", type="t", created_time=2),
        StoredTask(guid="c", type="t", created_time=3, status=TaskStatus.FAILED),
    ]
    await documents.write([], [], {LinkedKind.TASK: LinkedWrite([(task, None) for task in tasks])})

    every = [task.guid for task, _ in await documents.list_tasks(open_only=False)]
    waiting = [task.guid for task, _ in await documents.list_tasks(open_only=True)]

    assert (every, waiting) == (["a", "b", "c"], ["a", "b"])


@pytest.mark.covers(f"{E}.find_pending_tasks", f"{E}.prepare", rules=["TSK-03"])
async def test__pending_tasks_of_one_instance_and_entity_are_found_by_their_parameters(
    documents: ElasticsearchEntityDocuments, fake: FakeClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The ``PENDING`` tasks of both GUIDs, oldest first, in one search of three terms (TSK-03).

    The terms filter the two parameter sub-fields, so the index maps them as keywords; a task of another
    instance, another entity or another status is no match, and none of them is read to find that out.
    """
    parameters = {"classificationVertexId": "k", "entityGuid": "a", "classificationName": "c_pii"}
    tasks = [
        StoredTask(guid="b", type="t", created_time=2, parameters=parameters),
        StoredTask(guid="a", type="t", created_time=1, parameters=parameters),
        StoredTask(guid="c", type="t", created_time=3, parameters={**parameters, "entityGuid": "other"}),
        StoredTask(guid="d", type="t", created_time=4, parameters={**parameters, "classificationVertexId": "other"}),
        StoredTask(guid="e", type="t", created_time=5, parameters=parameters, status=TaskStatus.IN_PROGRESS),
        StoredTask(guid="f", type="t", created_time=6),
    ]
    await documents.write([], [], {LinkedKind.TASK: LinkedWrite([(task, None) for task in tasks])})
    requests: list[dict[str, Any]] = []
    answer = fake.search

    async def recorded(**request: Any) -> dict[str, Any]:  # noqa: ANN401 - Elasticsearch's keyword arguments
        requests.append(request)
        return await answer(**request)

    monkeypatch.setattr(fake, "search", recorded)

    found = await documents.find_pending_tasks(instance_guid="k", entity_guid="a")

    assert [task.guid for task in found] == ["a", "b"]
    assert [task.parameters for task in found] == [parameters, parameters]
    assert await documents.find_pending_tasks(instance_guid="k", entity_guid="nothing") == []
    assert len(requests) == 2
    assert requests[0]["query"] == {
        "bool": {
            "filter": [
                {"term": {"status": "PENDING"}},
                {"term": {"parameters.classificationVertexId": "k"}},
                {"term": {"parameters.entityGuid": "a"}},
            ]
        }
    }
    assert fake.index_mappings["t-tasks-000001"]["properties"]["parameters"] == {
        "type": "object",
        "dynamic": False,
        "properties": {"entityGuid": {"type": "keyword"}, "classificationVertexId": {"type": "keyword"}},
    }


@pytest.mark.covers(
    f"{E}.write",
    f"{E}.get_linked",
    f"{E}.restore_linked",
    f"{E}.count_linked_type",
    rules=["REL-05", "REL-08", "REL-10", "CLS-12", "ENS-11", "IDX-01"],
)
@pytest.mark.parametrize(
    ("kind", "document"),
    [
        (LinkedKind.RELATIONSHIP, StoredRelationship(guid="r", type_name="link", end1_guid="a", end2_guid="b")),
        (LinkedKind.CLASSIFICATION, StoredClassification(guid="r", type_name="link", entity_guid="a")),
    ],
)
async def test__linked_documents_are_written_with_entities_in_one_bulk_request(
    documents: ElasticsearchEntityDocuments, fake: FakeClient, kind: LinkedKind, document: Linked
) -> None:
    """All indices in one request, each result marked by kind; the documents are read, restored and counted.

    The bulk and the restores carry the refresh, the count pays for none (ENS-11).
    """
    results = await documents.write([(entity("a"), None)], [], {kind: LinkedWrite([(document, None)])})
    found = await documents.get_linked(kind, ["r", "nope"])
    removed = await documents.write([], [], {kind: LinkedWrite(removed=[("r", found["r"][1])])})
    await documents.restore_linked(kind, "r", document)
    await documents.restore_linked(kind, "s", None)

    assert [(result.guid, result.kind) for result in results] == [("a", None), ("r", kind)]
    assert list(found) == ["r"]
    assert [(result.guid, result.written) for result in removed] == [("r", True)]
    assert await documents.count_linked_type(kind, "link") == 1
    assert await documents.get_linked(kind, []) == {}
    await documents.restore_linked(kind, "r", None)
    assert await documents.count_linked_type(kind, "link") == 0
    assert set(fake.write_refreshes) == {("t-entities", "true"), (f"t-{kind.value}", "true")}
    assert fake.refreshes == []


def searchable(guid: str, created: int, **fields: object) -> StoredEntity:
    """A stored ``table`` with search fields."""
    base = {
        "keyword.__typeName": "table",
        "keyword.__state": "ACTIVE",
        "keyword.__guid": guid,
        "long.__timestamp": created,
    }
    return entity(guid).model_copy(update={"search": {**base, **fields}})


SEARCHED = [
    searchable("a", 3, **{"keyword.t.name": "alpha", "long.t.n": 1, "keyword.t.tags": ["x", "y"]}),
    searchable("b", 2, **{"keyword.t.name": "a*b", "long.t.n": 2, "keyword.__state": "DELETED"}),
    searchable("c", 1, **{"keyword.t.name": "", "keyword.t.tags": []}),
    entity("d").model_copy(update={"search": {"keyword.__typeName": "view", "long.__timestamp": 0}}),
]

CRITERIA = [
    Criterion("keyword.t.name", Test.EQ, "alpha"),
    Criterion("keyword.t.name", Test.NEQ, "alpha"),
    Criterion("long.t.n", Test.LT, 2),
    Criterion("long.t.n", Test.LTE, 2),
    Criterion("long.t.n", Test.GT, 1),
    Criterion("long.t.n", Test.GTE, 2),
    Criterion("long.t.n", Test.RANGE, 1, 1),
    Criterion("keyword.t.name", Test.STARTS_WITH, "al"),
    Criterion("keyword.t.name", Test.ENDS_WITH, "*b"),
    Criterion("keyword.t.name", Test.CONTAINS, "*"),
    Criterion("keyword.t.name", Test.NOT_CONTAINS, "lp"),
    Criterion("keyword.t.tags", Test.CONTAINS, "x", array=True),
    Criterion("keyword.t.tags", Test.NOT_CONTAINS, "x", array=True),
    Criterion("keyword.t.name", Test.IS_NULL),
    Criterion("long.t.n", Test.NOT_NULL),
    Criterion("keyword.t.name", Test.NOT_EMPTY),
    Criterion("long.t.n", Test.NOT_EMPTY),
    Criterion("long.t.n", Test.NOTHING),
    Criterion("long.t.n", Test.ANYTHING),
    Group(Condition.OR, (Criterion("long.t.n", Test.EQ, 1), Criterion("keyword.t.name", Test.EQ, ""))),
    Criterion("keyword.t.tags", Test.ANY_OF, frozenset({"y", "q"}), array=True),
    Criterion("long.t.n", Test.ANY_OF, frozenset({2}), array=False),
    Criterion("keyword.t.name", Test.MATCHES, "AL*"),
    Criterion("keyword.t.tags", Test.MATCHES, "X", array=True),
    Criterion("keyword.t.name", Test.REGEX, "al.*"),
    Criterion("keyword.t.name", Test.REGEX, "AL.*"),
    Criterion("keyword.t.name", Test.REGEX, "a\\*b"),
    Criterion("keyword.t.tags", Test.REGEX, "[xz]"),
    Criterion("keyword.t.name", Test.WORD_REGEX, "AL.*"),
    Criterion("keyword.t.name", Test.WORD_REGEX, "b"),
    Criterion("keyword.t.tags", Test.WORD_REGEX, "Y"),
    Group(Condition.AND, (Criterion("long.t.n", Test.NOT_NULL), Criterion("keyword.t.name", Test.CONTAINS, "a"))),
]


@pytest.mark.covers(f"{E}.search", "aurelius_atlas_core.search_query.selects", rules=["SRC-05", "SRC-07"])
@pytest.mark.parametrize("criterion", CRITERIA)
async def test__a_search_query_selects_in_elasticsearch_what_it_selects_in_memory(
    documents: ElasticsearchEntityDocuments, criterion: Filter
) -> None:
    """Each test, translated to a query, finds the entities ``selects`` finds (DD-089)."""
    await documents.write([(item, None) for item in SEARCHED])
    query = SearchQuery(type_names=frozenset({"table"}), filter=criterion)

    hits = await documents.search(query)
    found, total = hits.entities, hits.total

    expected = [
        item.guid
        for item in sorted(SEARCHED, key=lambda e: (e.search or {})["long.__timestamp"])
        if selects(query, item.search or {})
    ]
    assert ([item.guid for item in found], total) == (expected, len(expected))


@pytest.mark.covers("aurelius_atlas_core.app_search_document.verdict_mapping", rules=["ASG-03"])
def test__a_verdict_s_document_is_the_legacy_document_s_fields() -> None:
    """The model's wire names are exactly the fields the verdicts' index maps (DD-560)."""
    verdict = StoredVerdict.model_validate(
        {name: ("x" if name != "usedattributes" else ["x"]) for name in VERDICT_FIELDS}
    )

    assert set(verdict.to_json()) == set(VERDICT_FIELDS)


def verdict(entity_guid: str, rule_guid: str, *, compliant: str = "0", message: str = "") -> StoredVerdict:
    """One stored verdict of ``entity_guid`` by the rule ``rule_guid``."""
    return StoredVerdict(
        id=f"{entity_guid}--{rule_guid}",
        entity_guid=entity_guid,
        guid=rule_guid,
        name=rule_guid.upper(),
        compliant=compliant,
        noncompliant_message=message,
    )


@pytest.mark.covers(
    f"{E}.verdicts_by_entity",
    "aurelius_atlas_core.testing.memory.MemoryEntityDocuments.verdicts_by_entity",
    rules=["ASG-08"],
)
async def test__verdicts_are_grouped_by_entity_in_id_order_and_an_empty_request_costs_nothing(
    documents: ElasticsearchEntityDocuments, fake: FakeClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """One paged terms read grouped by entity; none asked costs no search; memory answers the same (ASG-08, DD-838).

    The page is read in ``REFERRING_PAGE``-sized pages like ``_verdict_ids`` does, so a small page size proves the
    paging; compliant and refused verdicts both ride back — the derivation leaves the passed ones out (AVS-11).
    """
    monkeypatch.setattr(documents_es, "REFERRING_PAGE", 1)
    held = {
        "a": [verdict("a", "r-2", message="A fails two"), verdict("a", "r-1", compliant="1")],
        "b": [verdict("b", "r-1", message="B fails one")],
    }
    await documents.replace_verdicts(held)
    memory = MemoryEntityDocuments()
    await memory.replace_verdicts(held)
    requests: list[dict[str, Any]] = []
    answer = fake.search

    async def recorded(**request: Any) -> dict[str, Any]:  # noqa: ANN401 - Elasticsearch's keyword arguments
        requests.append(request)
        return await answer(**request)

    monkeypatch.setattr(fake, "search", recorded)

    grouped = await documents.verdicts_by_entity(["a", "b", "c"])
    paged = len(requests)

    assert {guid: [item.id for item in found] for guid, found in grouped.items()} == {
        "a": ["a--r-1", "a--r-2"],  # the global id sort keeps each entity's group in id order
        "b": ["b--r-1"],
    }  # c holds no verdict documents, so it answers no key
    assert paged > 1  # the three verdicts came back in REFERRING_PAGE-sized pages
    assert await documents.verdicts_by_entity([]) == {}
    assert len(requests) == paged  # an empty request never reached the store
    assert await memory.verdicts_by_entity(["a", "b", "c"]) == grouped


@pytest.mark.covers(
    f"{E}.verdicts_by_rule",
    "aurelius_atlas_core.testing.memory.MemoryEntityDocuments.verdicts_by_rule",
    rules=["ASG-09"],
)
async def test__a_rule_s_verdicts_come_back_in_id_order_from_both_stores(
    documents: ElasticsearchEntityDocuments, fake: FakeClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """One paged terms read over the rule GUID; memory answers the same (ASG-09, DD-845).

    The page is read in ``REFERRING_PAGE``-sized pages like the read by entity does, so a small page size
    proves the paging; compliant and refused verdicts both ride back — the screen splits them (DET-51).
    """
    monkeypatch.setattr(documents_es, "REFERRING_PAGE", 1)
    held = {
        "a": [verdict("a", "r-1", message="A fails one"), verdict("b", "r-1", compliant="1")],
        "c": [verdict("c", "r-2", message="C fails two")],
    }
    await documents.replace_verdicts(held)
    memory = MemoryEntityDocuments()
    await memory.replace_verdicts(held)
    requests: list[dict[str, Any]] = []
    answer = fake.search

    async def recorded(**request: Any) -> dict[str, Any]:  # noqa: ANN401 - Elasticsearch's keyword arguments
        requests.append(request)
        return await answer(**request)

    monkeypatch.setattr(fake, "search", recorded)

    found = await documents.verdicts_by_rule("r-1")
    paged = len(requests)

    assert [item.id for item in found] == ["a--r-1", "b--r-1"]  # id order, the rule's two verdicts only
    assert {item.entity_guid for item in found} == {"a", "b"}
    assert paged > 1  # the two verdicts came back in REFERRING_PAGE-sized pages
    assert await documents.verdicts_by_rule("r-404") == []  # a rule with no verdicts answers none
    assert await memory.verdicts_by_rule("r-1") == found
    assert await memory.verdicts_by_rule("r-404") == []


def score(
    guid: str,
    rule_guid: str,
    *field_guids: str,
    value: float = 1.0,
    state: EntityStatus = EntityStatus.ACTIVE,
    hold_result: bool = True,
) -> StoredEntity:
    """A stored score entity (ASQ-02): its result names ``rule_guid`` and ``field_guids``, unless it holds none."""
    return StoredEntity(
        guid=guid,
        type_name=SCORE_TYPE,
        state=state,
        quality_result=(
            StoredQualityResult(
                qualityguid=rule_guid,
                name=rule_guid.upper(),
                dataqualityruledimension="Accuracy",
                fieldguid=list(field_guids),
                dqscore=value,
            )
            if hold_result
            else None
        ),
    )


@pytest.mark.covers(
    f"{E}.results_by_field",
    "aurelius_atlas_core.testing.memory.MemoryEntityDocuments.results_by_field",
    rules=["ASQ-09"],
)
async def test__a_field_s_results_come_back_in_score_order_from_both_stores(
    documents: ElasticsearchEntityDocuments, fake: FakeClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """One paged read over ``qualityResult.fieldguid``; memory answers the same (ASQ-09, DD-862).

    The scores page in ``REFERRING_PAGE``-sized pages like ``scores()`` does, so a page size of 1 proves the
    paging. An inactive score, a score naming another field, and a score holding no result answer no row, and
    two fields' rows never mix.
    """
    monkeypatch.setattr(documents_es, "REFERRING_PAGE", 1)
    held = [
        score("s-1", "r-2", "f-a", value=0.5),
        score("s-2", "r-1", "f-a", "f-b", value=0.75),
        score("s-3", "r-3", "f-b", value=1.0),
        score("s-4", "r-4", "f-a", state=EntityStatus.DELETED),  # the scanner deleted it
        score("s-5", "r-5", "f-a", hold_result=False),  # a score that never scored anything
        entity("e-1"),  # not a score at all
    ]
    await documents.write([(item, None) for item in held])
    memory = MemoryEntityDocuments()
    await memory.write([(item, None) for item in held])
    requests: list[dict[str, Any]] = []
    answer = fake.search

    async def recorded(**request: Any) -> dict[str, Any]:  # noqa: ANN401 - Elasticsearch's keyword arguments
        requests.append(request)
        return await answer(**request)

    monkeypatch.setattr(fake, "search", recorded)

    found = await documents.results_by_field("f-a")
    paged = len(requests)

    assert [(item.qualityguid, item.dqscore) for item in found] == [("r-2", 0.5), ("r-1", 0.75)]  # score GUID order
    assert paged > 1  # the two rows came back in REFERRING_PAGE-sized pages
    assert [(item.qualityguid, item.dqscore) for item in await documents.results_by_field("f-b")] == [
        ("r-1", 0.75),
        ("r-3", 1.0),
    ]  # the fields' rows never mix
    assert await documents.results_by_field("f-nope") == []  # a field no score names answers none
    assert await memory.results_by_field("f-a") == found
    assert await memory.results_by_field("f-nope") == []


@pytest.mark.covers(f"{E}.prepare", rules=["IDX-02"])
async def test__every_index_expands_its_replicas_to_the_cluster(fake: FakeClient) -> None:
    """At most one replica, none on a single node, for each index; one made before gets it at the next start."""
    await fake.indices.create(index="o-relationships-000001", aliases={"o-relationships": {}})
    await ElasticsearchEntityDocuments(cast("AsyncElasticsearch", fake), prefix="o").prepare()

    replicas = {name: settings.get("index.auto_expand_replicas") for name, settings in fake.index_settings.items()}
    assert replicas == {
        f"o-{name}-000001": "0-1"
        for name in (
            "entities",
            "unique-values",
            "entity-journal",
            "relationships",
            "classifications",
            "tasks",
            "gov-quality",
        )
    }
    assert fake.index_settings["o-entities-000001"]["index.mapping.total_fields.limit"] == ENTITY_FIELD_LIMIT


@pytest.mark.covers(f"{E}.search", f"{E}.prepare", rules=["SRC-07"])
async def test__a_search_sorts_pages_counts_and_keeps_to_active_entities(
    documents: ElasticsearchEntityDocuments, fake: FakeClient
) -> None:
    """By a field descending, missing last; by creation without; a page of it with the total; all types."""
    await documents.write([(item, None) for item in SEARCHED])

    by_name = (
        await documents.search(SearchQuery(type_names=None, sort_field="keyword.t.name", descending=True))
    ).entities
    by_creation = (await documents.search(SearchQuery(type_names=frozenset({"table"})))).entities
    paged = await documents.search(SearchQuery(type_names=None, offset=1, size=2, active_only=True))
    page, total = paged.entities, paged.total
    await documents.prepare()

    assert [item.guid for item in by_name] == ["a", "b", "c", "d"]
    assert [item.guid for item in by_creation] == ["c", "b", "a"]
    assert ([item.guid for item in page], total) == (["a"], 2)
    assert "t-entities" in fake.settings_updates


@pytest.mark.covers(
    f"{E}.search", "aurelius_atlas_core.testing.memory.MemoryEntityDocuments.search", rules=["FTX-02", "FTX-04"]
)
@pytest.mark.parametrize("text", ["alpha", "ALPHA x", "a*", "y view", "nothing"])
async def test__free_text_scores_in_elasticsearch_as_it_scores_in_memory(
    documents: ElasticsearchEntityDocuments, fake: FakeClient, monkeypatch: pytest.MonkeyPatch, text: str
) -> None:
    """A ``simple_query_string`` over the boosted text sub-fields finds and ranks what ``text_matches`` does."""
    requests: list[dict[str, Any]] = []
    answer = fake.search

    async def recorded(**request: Any) -> dict[str, Any]:  # noqa: ANN401 - Elasticsearch's keyword arguments
        requests.append(request)
        return await answer(**request)

    monkeypatch.setattr(fake, "search", recorded)
    memory = MemoryEntityDocuments()
    await documents.write([(item, None) for item in SEARCHED])
    await memory.write([(item, None) for item in SEARCHED])
    weights = {"keyword.t.name": 5, "keyword.t.tags": 3, "keyword.__typeName": 1}
    query = SearchQuery(type_names=None, text=TextQuery(text, weights))

    found = await documents.search(query)
    expected = await memory.search(query)
    request = requests[-1]["query"]["bool"]["must"][0]["simple_query_string"]

    assert [(item.guid, score) for item, score in zip(found.entities, found.scores, strict=True)] == [
        (item.guid, score) for item, score in zip(expected.entities, expected.scores, strict=True)
    ]
    assert found.total == expected.total
    assert request["fields"] == [
        "search.keyword.t.name.text^5",
        "search.keyword.t.tags.text^3",
        "search.keyword.__typeName.text^1",
    ]


@pytest.mark.covers(
    f"{E}.search",
    f"{E}.terms",
    "aurelius_atlas_core.testing.memory.MemoryEntityDocuments.terms",
    rules=["QSR-03", "SUG-01"],
)
@pytest.mark.parametrize("prefix", ["", "a", "x", ".*"])
async def test__facets_and_terms_aggregate_in_elasticsearch_as_they_count_in_memory(
    documents: ElasticsearchEntityDocuments, prefix: str
) -> None:
    """Facets of the matching entities' values, terms of every entity's words with a prefix (DD-093, DD-094)."""
    memory = MemoryEntityDocuments()
    await documents.write([(item, None) for item in SEARCHED])
    await memory.write([(item, None) for item in SEARCHED])
    query = SearchQuery(type_names=None, size=1, facets=("keyword.__typeName", "keyword.t.tags", "keyword.t.none"))
    fields = ["keyword.t.name", "keyword.t.tags", "keyword.__typeName"]

    found, expected = await documents.search(query), await memory.search(query)

    assert found.facets == expected.facets
    assert found.facets["keyword.__typeName"] == [("table", 3), ("view", 1)]
    assert await documents.terms(fields, prefix) == await memory.terms(fields, prefix)
    assert (await documents.search(SearchQuery(type_names=None))).facets == {}


@pytest.mark.covers(f"{E}.classifications_of_types", rules=["CSR-03"])
async def test__classification_instances_are_read_by_type_page_by_page(
    documents: ElasticsearchEntityDocuments, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Of the types given, or of every type (DD-090)."""
    monkeypatch.setattr(documents_es, "CLASSIFICATION_PAGE", 1)
    instances = [
        StoredClassification(guid="k1", type_name="pii", entity_guid="a"),
        StoredClassification(guid="k2", type_name="secret", entity_guid="a"),
        StoredClassification(guid="k3", type_name="pii", entity_guid="b"),
    ]
    await documents.write([], [], {LinkedKind.CLASSIFICATION: LinkedWrite([(item, None) for item in instances])})

    piis = await documents.classifications_of_types(["pii"])
    every = await documents.classifications_of_types(None)

    assert [item.guid for item in piis] == ["k1", "k3"]
    assert [item.guid for item in every] == ["k1", "k2", "k3"]
