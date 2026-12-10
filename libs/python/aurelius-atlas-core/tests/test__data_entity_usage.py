"""A data entity uses other data entities, and is used by them (18.9, EUS-01 to EUS-06).

The m4i dictionary's ``m4i_data_entity_usage`` joins two data entities: ``uses`` on the using entity and
``usedBy`` on the used one. Both ends are editable, an entity never uses itself, and deleting either entity ends
the link without touching the other entity.
"""

import json
import zipfile
from pathlib import Path
from typing import Any

import pytest
import test__app_search_quality as quality
from aurelius_atlas_core.app_search_document import attribute_value
from aurelius_atlas_core.delete_type import DeleteType
from aurelius_atlas_core.entity_store import EntityStore
from aurelius_atlas_core.entity_writer import EntityWriter
from aurelius_atlas_core.import_service import ImportService
from aurelius_atlas_core.import_writer import ImportWriter
from aurelius_atlas_core.index_setup import LinkedKind
from aurelius_atlas_core.model_loader import BUILTIN_MODELS_DIR, M4I_MODELS_DIR, ModelLoader
from aurelius_atlas_core.relationship_store import RelationshipStore
from aurelius_atlas_core.testing.memory import MemoryEntityDocuments
from aurelius_atlas_model.errors import AtlasError, AtlasErrorCode
from aurelius_atlas_model.impexp import AtlasImportRequest
from aurelius_atlas_model.instance import AtlasRelationship, EntityStatus
from test__app_search_indexer import indexed
from test__m4i_models import MODEL, SAMPLES, _typesdef, loaded, m4i_of
from test__relationship_attributes import GUIDS, entity, g, read, ref, relationships, write

USAGE = "m4i_data_entity_usage"
ENTITY = "m4i_data_entity"
V = "aurelius_atlas_core.relationship_store.validate_relationship"
W = "aurelius_atlas_core.entity_writer.EntityWriter.create_or_update"


@pytest.fixture(autouse=True)
def _guids() -> None:
    GUIDS.clear()


@pytest.fixture
async def m4i_store() -> EntityStore:
    """A store of Atlas's and the data dictionary's types (ADR 058)."""
    return EntityStore((await quality.m4i_types()).registry, MemoryEntityDocuments())


def data_entity(guid: str, name: str, relationships: dict[str, Any] | None = None) -> dict[str, Any]:
    """A data entity named ``name``, with its qualified name derived from it."""
    return entity(ENTITY, guid, relationships, qualifiedName=f"{name.lower()}@cl", name=name)


def ends(found: dict[str, Any], attribute: str) -> list[str]:
    """The GUIDs of the active ends ``attribute`` lists on a read entity."""
    listed = found["entity"].get("relationshipAttributes", {}).get(attribute) or []
    return sorted(end["guid"] for end in listed if end.get("relationshipStatus", "ACTIVE") == "ACTIVE")


async def active(store: EntityStore, guid: str) -> list[tuple[str, str]]:
    """The ends of the active usage relationships ``guid`` lists."""
    return [
        (found.end1_guid, found.end2_guid)
        for found in await relationships(store, guid)
        if found.type_name == USAGE and found.state.value == "ACTIVE"
    ]


@pytest.mark.covers("aurelius_atlas_core.model_loader.ModelLoader.load", rules=["EUS-01"])
def test__the_dictionary_joins_two_data_entities_by_usage() -> None:
    """Both ends are sets on the data entity: ``uses`` and ``usedBy``, an association that propagates no tag,
    refuses a self-reference and ends with either entity (EUS-01).
    """  # noqa: D205 - one sentence
    model = json.loads(MODEL.read_text(encoding="utf-8"))
    (definition,) = [found for found in model["relationshipDefs"] if found["name"] == USAGE]

    assert (definition["endDef1"]["name"], definition["endDef1"]["type"], definition["endDef1"]["cardinality"]) == (
        "uses",
        ENTITY,
        "SET",
    )
    assert (definition["endDef2"]["name"], definition["endDef2"]["type"], definition["endDef2"]["cardinality"]) == (
        "usedBy",
        ENTITY,
        "SET",
    )
    assert definition["relationshipCategory"] == "ASSOCIATION"
    assert definition["propagateTags"] == "NONE"
    assert definition["options"] == {"deleteWithEitherEnd": "true", "noSelfReference": "true"}
    assert not definition["endDef1"].get("constraints")
    assert not definition["endDef2"].get("constraints")
    entities = {found["name"]: found for found in model["entityDefs"]}
    assert {"uses", "usedBy"}.isdisjoint(a["name"] for a in entities[ENTITY]["attributeDefs"])


@pytest.mark.covers("aurelius_atlas_core.model_loader.ModelLoader.load", rules=["EUS-06"])
async def test__a_store_loaded_before_the_usage_type_gains_it_at_its_next_start(tmp_path: Path) -> None:
    """A store holding the dictionary without the usage type creates it on the next load and keeps the rest
    (EUS-06).
    """  # noqa: D205 - one sentence
    older = json.loads(MODEL.read_text(encoding="utf-8"))
    older["relationshipDefs"] = [found for found in older["relationshipDefs"] if found["name"] != USAGE]
    (tmp_path / MODEL.name).write_text(json.dumps(older), encoding="utf-8")
    store = await loaded(BUILTIN_MODELS_DIR, tmp_path)
    assert store.registry.relationship_type(USAGE) is None

    result = await ModelLoader(store).load(M4I_MODELS_DIR)

    assert result.failed_files == []
    assert store.registry.relationship_type(USAGE) is not None
    entity_type = store.registry.entity_type(ENTITY)
    assert entity_type is not None
    assert {"uses", "usedBy", "parentEntity", "childEntity"} <= set(entity_type.relationship_attributes)


@pytest.mark.covers(W, rules=["EUS-02"])
async def test__a_link_saved_from_either_side_reads_back_on_both(m4i_store: EntityStore) -> None:
    """``uses`` saved on the using entity and ``usedBy`` saved on the used one both make one relationship, which
    each entity reads back on its own end (EUS-02).
    """  # noqa: D205 - one sentence
    store = m4i_store
    await write(
        store,
        data_entity("-1", "Order"),
        data_entity("-2", "Customer"),
        data_entity("-3", "Invoice"),
    )

    await write(store, data_entity(g("-1"), "Order", {"uses": [ref("-2", ENTITY)]}))
    await write(store, data_entity(g("-2"), "Customer", {"usedBy": [ref("-1", ENTITY), ref("-3", ENTITY)]}))

    order, customer, invoice = [await read(store, g(guid)) for guid in ("-1", "-2", "-3")]
    assert ends(order, "uses") == [g("-2")]
    assert ends(customer, "usedBy") == sorted([g("-1"), g("-3")])
    assert ends(invoice, "uses") == [g("-2")]
    assert sorted(await active(store, g("-2"))) == sorted([(g("-1"), g("-2")), (g("-3"), g("-2"))])


@pytest.mark.covers(V, W, rules=["EUS-03"])
async def test__an_entity_that_uses_itself_is_refused_and_nothing_is_written(m4i_store: EntityStore) -> None:
    """A save naming the entity on its own ``uses`` or ``usedBy``, and a relationship create with one entity on
    both ends, are refused, and the entity holds no usage afterwards (EUS-03).
    """  # noqa: D205 - one sentence
    store = m4i_store
    await write(store, data_entity("-1", "Order"))

    for attribute in ("uses", "usedBy"):
        with pytest.raises(AtlasError) as raised:
            await write(store, data_entity(g("-1"), "Order", {attribute: [ref("-1", ENTITY)]}))
        assert raised.value.code is AtlasErrorCode.RELATIONSHIP_CRUD_INVALID_PARAMS, attribute
        assert f"{USAGE}: an entity cannot be related to itself ({g('-1')})" in raised.value.message, attribute

    with pytest.raises(AtlasError) as raised:
        await RelationshipStore(store).create(
            AtlasRelationship.model_validate(
                {"typeName": USAGE, "end1": {"guid": g("-1")}, "end2": {"guid": g("-1")}, "attributes": {}}
            )
        )
    assert raised.value.code is AtlasErrorCode.RELATIONSHIP_CRUD_INVALID_PARAMS

    assert await active(store, g("-1")) == []


@pytest.mark.covers(V, rules=["EUS-03"])
async def test__a_type_without_the_option_still_relates_an_entity_to_itself(m4i_store: EntityStore) -> None:
    """The refusal is the usage type's option, not a rule of every relationship: a self parent is not refused by
    it (EUS-03).
    """  # noqa: D205 - one sentence
    store = m4i_store
    await write(store, data_entity("-1", "Order"))

    await write(store, data_entity(g("-1"), "Order", {"parentEntity": ref("-1", ENTITY)}))

    assert ends(await read(store, g("-1")), "childEntity") == [g("-1")]


@pytest.mark.covers(W, rules=["EUS-04"])
async def test__two_entities_may_use_each_other(m4i_store: EntityStore) -> None:
    """A cycle is allowed: Order uses Customer and Customer uses Order are two relationships (EUS-04)."""
    store = m4i_store
    await write(store, data_entity("-1", "Order"), data_entity("-2", "Customer"))

    await write(store, data_entity(g("-1"), "Order", {"uses": [ref("-2", ENTITY)]}))
    await write(store, data_entity(g("-2"), "Customer", {"uses": [ref("-1", ENTITY)]}))

    order = await read(store, g("-1"))
    assert ends(order, "uses") == [g("-2")]
    assert ends(order, "usedBy") == [g("-2")]
    assert sorted(await active(store, g("-1"))) == sorted([(g("-1"), g("-2")), (g("-2"), g("-1"))])


@pytest.mark.covers("aurelius_atlas_core.entity_writer.EntityWriter.delete_by_id", rules=["EUS-05"])
@pytest.mark.parametrize("delete_type", [DeleteType.SOFT, DeleteType.HARD])
async def test__deleting_an_entity_ends_its_uses_and_used_by_links(
    m4i_store: EntityStore, delete_type: DeleteType
) -> None:
    """Deleting the middle of Order uses Customer uses Address ends both of its links: Order no longer lists it
    on ``uses``, Address no longer on ``usedBy``, and both stay active with their other links intact (EUS-05).
    A soft delete keeps the two relationships as ``DELETED``; a hard delete removes them.
    """  # noqa: D205 - one sentence
    store = m4i_store
    await write(
        store,
        data_entity("-1", "Order"),
        data_entity("-2", "Customer"),
        data_entity("-3", "Address"),
        data_entity("-4", "Invoice"),
    )
    await write(store, data_entity(g("-1"), "Order", {"uses": [ref("-2", ENTITY), ref("-4", ENTITY)]}))
    await write(store, data_entity(g("-2"), "Customer", {"uses": [ref("-3", ENTITY)]}))
    linked = [found.guid for found in await relationships(store, g("-2")) if found.type_name == USAGE]
    assert len(linked) == 2

    await EntityWriter(store, delete_type=delete_type).delete_by_id(g("-2"), delete_type)

    order, address = await read(store, g("-1")), await read(store, g("-3"))
    assert order["entity"]["status"] == EntityStatus.ACTIVE.value
    assert address["entity"]["status"] == EntityStatus.ACTIVE.value
    assert ends(order, "uses") == [g("-4")]
    assert ends(address, "usedBy") == []
    assert await active(store, g("-1")) == [(g("-1"), g("-4"))]
    assert await active(store, g("-3")) == []
    stored = await store.get_relationships(linked)
    if delete_type is DeleteType.HARD:
        assert stored == {}
        assert await store.get(g("-2")) is None
    else:
        assert {found.relationship.state.value for found in stored.values()} == {"DELETED"}


SAMPLE_LINKS = {
    ("Personnel", "Job"),
    ("Job", "Organization"),
    ("Organization", "Cost Centre"),
    ("Company Contacts", "Company Information"),
    ("Order Processing and Fulfillment", "Customer Order"),
    ("Inventory and Capacity Planning", "Order Processing and Fulfillment"),
    ("Production Performance", "hourly data"),
    ("Production Performance", "downtime events"),
}
"""The usage links ``sample_data.zip`` ships, as (user, used) names (EUS-07)."""


@pytest.mark.covers("aurelius_atlas_core.import_service.ImportService.run", rules=["EUS-07"])
async def test__the_sample_bundle_imports_its_usage_links_on_both_ends() -> None:
    """``sample_data.zip`` declares the usage type as the model does and its import writes the eight links, each
    read back on ``uses`` of the user and ``usedBy`` of the used entity (EUS-07).
    """  # noqa: D205 - one sentence
    types = await loaded(BUILTIN_MODELS_DIR, M4I_MODELS_DIR)
    store = EntityStore(types.registry, MemoryEntityDocuments())
    content = (SAMPLES / "sample_data.zip").read_bytes()

    result = await ImportService(store, types, ImportWriter(store, user="importer")).run(
        content, AtlasImportRequest(), "importer", "h", "ip"
    )
    assert result.operation_status.value == "SUCCESS"

    with zipfile.ZipFile(SAMPLES / "sample_data.zip") as archive:
        names = {
            found["entity"]["guid"]: found["entity"]["attributes"]["name"]
            for entry in archive.namelist()
            if entry.endswith(".json") and not entry.startswith("atlas-")
            if (found := json.loads(archive.read(entry)))["entity"]["typeName"] == ENTITY
        }
    uses: set[tuple[str, str]] = set()
    used_by: set[tuple[str, str]] = set()
    for guid, name in names.items():
        found = await read(store, guid)
        uses |= {(name, names[end]) for end in ends(found, "uses")}
        used_by |= {(names[end], name) for end in ends(found, "usedBy")}

    assert uses == SAMPLE_LINKS
    assert used_by == SAMPLE_LINKS
    assert m4i_of(_typesdef(SAMPLES / "sample_data.zip"))[USAGE] == m4i_of(json.loads(MODEL.read_text()))[USAGE]


@pytest.mark.covers("aurelius_atlas_core.app_search_indexer.AppSearchIndexer.derive", rules=["EUS-09"])
def test__the_search_derivation_walks_no_usage_link() -> None:
    """The indexed sample keeps each data entity's relation fields free of the entities it uses or is used by:
    a usage link is no hierarchy, so it joins no derived relation (EUS-09).
    """  # noqa: D205 - one sentence
    found = indexed()
    entities = found.entities()
    derived = found.derived()
    by_name = {attribute_value(entity, "name"): guid for guid, entity in entities.items() if entity.type_name == ENTITY}

    linked = found.documents.linked[LinkedKind.RELATIONSHIP].values()
    assert sum(1 for source, _ in linked if source.get("typeName") == USAGE) == len(SAMPLE_LINKS)
    for user, used in SAMPLE_LINKS:
        assert by_name[used] not in derived[by_name[user]].deriveddataentityguid, (user, used)
        assert by_name[user] not in derived[by_name[used]].deriveddataentityguid, (user, used)


@pytest.mark.covers(W, rules=["EUS-10"])
async def test__one_save_turns_used_by_into_uses(m4i_store: EntityStore) -> None:
    """Entity 1 is used by entity 2; one save of entity 1 that empties ``usedBy`` and names entity 2 on ``uses``
    turns the link around, and nothing is left of the old direction (EUS-10).
    """  # noqa: D205 - one sentence
    store = m4i_store
    await write(store, data_entity("-1", "One"), data_entity("-2", "Two"))
    await write(store, data_entity(g("-1"), "One", {"usedBy": [ref("-2", ENTITY)]}))
    assert await active(store, g("-1")) == [(g("-2"), g("-1"))]

    await write(store, data_entity(g("-1"), "One", {"usedBy": [], "uses": [ref("-2", ENTITY)]}))

    one, two = await read(store, g("-1")), await read(store, g("-2"))
    assert (ends(one, "uses"), ends(one, "usedBy")) == ([g("-2")], [])
    assert (ends(two, "uses"), ends(two, "usedBy")) == ([], [g("-1")])
    assert await active(store, g("-1")) == [(g("-1"), g("-2"))]
    assert await active(store, g("-2")) == [(g("-1"), g("-2"))]
