"""The sample typedefs renamed as catalogue types, for tests that search the sample entities (AVR-14)."""

import pytest
from aurelius_atlas_core.testing.entity_samples import (
    CATALOGUE_PREFIX,
    CLASSIFICATION_TYPES,
    SAMPLE_TYPES,
    catalogue_name,
    catalogue_typed,
    sample_entities,
    sample_registry,
)

SAMPLES = "aurelius_atlas_core.testing.entity_samples"


@pytest.mark.covers(f"{SAMPLES}.catalogue_name", rules=["AVR-14"])
def test__catalogue_name_prefixes_a_sample_entity_type_and_leaves_other_names() -> None:
    """Only the sample entity types take the prefix; built-in and classification names stay as they are."""
    assert catalogue_name("s_table") == f"{CATALOGUE_PREFIX}s_table"
    assert catalogue_name("string") == "string"
    assert catalogue_name("c_tabular") == "c_tabular"


@pytest.mark.covers(f"{SAMPLES}.catalogue_typed", rules=["AVR-14"])
def test__catalogue_typed_renames_a_sample_entity_type_wherever_it_is_named() -> None:
    """Entity, super, attribute (array and map included) and classification entity types all follow."""
    entities = {d["name"]: d for d in catalogue_typed(SAMPLE_TYPES)["entityDefs"]}
    table = entities["m4i_s_table"]
    attributes = {a["name"]: a["typeName"] for a in table["attributeDefs"]}

    assert "s_table" not in entities
    assert table["superTypes"] == ["m4i_s_ref"]
    assert attributes["byName"] == "map<string,m4i_s_column>"
    assert attributes["primary"] == "m4i_s_column"
    assert "array<m4i_s_column>" in attributes.values()

    classifications = {d["name"]: d for d in catalogue_typed(CLASSIFICATION_TYPES)["classificationDefs"]}
    assert classifications["c_tabular"]["entityTypes"] == ["m4i_s_table"]


@pytest.mark.covers(f"{SAMPLES}.catalogue_typed")
def test__catalogue_typed_leaves_the_sample_typedefs_themselves_unchanged() -> None:
    """The renamed typedefs are a copy: other tests still see the sample names."""
    catalogue_typed(SAMPLE_TYPES)

    assert any(d["name"] == "s_table" for d in SAMPLE_TYPES["entityDefs"])


@pytest.mark.covers(f"{SAMPLES}.sample_registry", f"{SAMPLES}.sample_entities", rules=["AVR-14"])
def test__the_sample_entities_can_be_registered_and_made_under_their_catalogue_names() -> None:
    """``catalogue`` registers the renamed types and makes the entities, soft references included, under them."""
    registry = sample_registry(classifications=True, catalogue=True)
    entities = {entity.guid: entity for entity in sample_entities(registry, catalogue=True)}

    assert registry.entity_type("s_table") is None
    assert {entity.type_name for entity in entities.values()} == {"m4i_s_database", "m4i_s_column", "m4i_s_table"}
    assert entities["t"].attributes["m4i_s_table.primary"] == "m4i_s_column:c3"  # stored by its owner type
    assert sample_entities(sample_registry())[0].type_name == "s_database"
