"""The view mutation door over the in-memory store (AVW-01 to AVW-12)."""

import pytest
from aurelius_atlas_core.entity_store import EntityChange, EntityStore
from aurelius_atlas_core.stored_entity import StoredEntity
from aurelius_atlas_core.testing.memory import MemoryEntityDocuments
from aurelius_atlas_core.type_alias_store import StoredTypeAlias
from aurelius_atlas_core.view_mutation import ViewMutationDoor, ViewVersionConflictError
from aurelius_atlas_model.typedef import AtlasAttributeDef, AtlasEntityDef, AtlasTypesDef
from aurelius_atlas_typesystem.registry import TypeRegistry
from test__entity_store import Clock

D = "aurelius_atlas_core.view_mutation.ViewMutationDoor"
GUID = "00000000-0000-4000-8000-000000000001"
ALIAS = StoredTypeAlias(guid=GUID, type_name="dataset", alias="Kafka Topic", normalized="kafka topic")


@pytest.fixture
def registry() -> TypeRegistry:
    """A dataset with a unique name and a type alias attribute."""
    types = TypeRegistry()
    with types.update() as transient:
        transient.add_types(
            AtlasTypesDef(
                entity_defs=[
                    AtlasEntityDef(
                        name="dataset",
                        attribute_defs=[
                            AtlasAttributeDef(name="qualifiedName", type_name="string", is_unique=True),
                            AtlasAttributeDef(name="typeAlias", type_name="string", is_optional=True),
                        ],
                    )
                ]
            )
        )
    return types


@pytest.fixture
def store(registry: TypeRegistry) -> EntityStore:
    """An entity store over the in-memory documents."""
    return EntityStore(registry, MemoryEntityDocuments(), clock=Clock())


def stored(registry: TypeRegistry, guid: str, alias: str, update_time: int = 1_000_000_000) -> StoredEntity:
    """One stored dataset with its attributes in the store's qualified-name form."""
    entity_type = registry.entity_type("dataset")
    assert entity_type is not None
    return StoredEntity(
        guid=guid,
        type_name="dataset",
        attributes={
            "dataset.qualifiedName": f"dataset@{guid}",
            "dataset.typeAlias": alias,
        },
        create_time=update_time,
        update_time=update_time,
    )


@pytest.mark.covers(f"{D}.apply", f"{D}._create", f"{D}._view", rules=["AVW-07", "TGA-04"])
async def test__a_create_answers_the_alias_display_name_without_changing_its_stored_guid(
    store: EntityStore,
) -> None:
    """The create response resolves a vocabulary GUID for display but keeps the stored attribute unchanged."""
    door = ViewMutationDoor(store, type_aliases=[ALIAS])

    view = await door.apply({"typeName": "dataset", "attributes": {"qualifiedName": "orders", "typeAlias": GUID}})

    assert view.guid is not None
    assert view.type_alias == "Kafka Topic"
    assert view.attributes["typeAlias"] == GUID
    found = await store.get(view.guid)
    assert found is not None
    assert found.entity.attributes["dataset.typeAlias"] == GUID


@pytest.mark.covers(f"{D}.apply", f"{D}._update", f"{D}._view", rules=["AVW-07", "TGA-04"])
async def test__an_update_answers_the_alias_display_name(store: EntityStore) -> None:
    """An update through the door also resolves the vocabulary alias in its fresh response."""
    entity = stored(store.registry, GUID, GUID)
    await store.write([EntityChange(entity)])
    door = ViewMutationDoor(store, type_aliases=[ALIAS])

    view = await door.apply(
        {
            "guid": GUID,
            "typeName": "dataset",
            "updateTime": entity.update_time,
            "attributes": {"qualifiedName": entity.attributes["dataset.qualifiedName"], "typeAlias": GUID},
        }
    )

    assert view.type_alias == "Kafka Topic"
    assert view.attributes["typeAlias"] == GUID


@pytest.mark.covers(f"{D}.apply", f"{D}._conflict", rules=["AVW-04", "TGA-04"])
async def test__a_stale_update_answers_the_conflict_with_the_alias_display_name(
    store: EntityStore,
) -> None:
    """The conflict carries the stored entity's current alias, resolved with the door's vocabulary."""
    entity = stored(store.registry, GUID, GUID)
    await store.write([EntityChange(entity)])
    door = ViewMutationDoor(store, type_aliases=[ALIAS])

    with pytest.raises(ViewVersionConflictError) as conflict:
        await door.apply(
            {
                "guid": GUID,
                "typeName": "dataset",
                "updateTime": entity.update_time - 1,
                "attributes": {"qualifiedName": entity.attributes["dataset.qualifiedName"], "typeAlias": GUID},
            }
        )

    assert conflict.value.view.type_alias == "Kafka Topic"
    assert conflict.value.view.attributes["typeAlias"] == GUID
    assert conflict.value.view.stale is False
