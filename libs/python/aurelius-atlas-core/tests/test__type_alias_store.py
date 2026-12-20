"""The tenant's curated type alias vocabulary on the fake Elasticsearch client (TAL-01 to TAL-06)."""

from typing import Any, cast

import pytest
from aurelius_atlas_core.type_alias_store import (
    TYPE_ALIASES_SUFFIX,
    StoredTypeAlias,
    TypeAliasStore,
    normalize_alias,
)
from aurelius_atlas_model.errors import AtlasError, AtlasErrorCode
from aurelius_atlas_model.typedef import AtlasEntityDef, AtlasTypesDef
from aurelius_atlas_store_es.testing.fake import FakeClient, already_exists
from aurelius_atlas_typesystem.registry import TypeRegistry
from elasticsearch import ApiError, AsyncElasticsearch, ConflictError

INDEX = f"test-{TYPE_ALIASES_SUFFIX}"
S = "aurelius_atlas_core.type_alias_store.TypeAliasStore"
OTHER_GUID = "00000000-0000-4000-8000-000000000002"


@pytest.fixture
def registry() -> TypeRegistry:
    """Two entity types, so aliases can be compared within and across base types."""
    types = TypeRegistry()
    with types.update() as transient:
        transient.add_types(
            AtlasTypesDef(
                entity_defs=[
                    AtlasEntityDef(name="dataset"),
                    AtlasEntityDef(name="process"),
                ]
            )
        )
    return types


@pytest.fixture
def client() -> FakeClient:
    """A fake Elasticsearch client."""
    return FakeClient()


@pytest.fixture
def aliases(client: FakeClient, registry: TypeRegistry) -> TypeAliasStore:
    """The alias vocabulary on the fake client."""
    return TypeAliasStore(cast("AsyncElasticsearch", client), INDEX, registry)


async def create(store: TypeAliasStore, type_name: str, alias: str) -> StoredTypeAlias:
    """Create one alias through the prepared store."""
    await store.prepare()
    return await store.create(type_name, alias)


@pytest.mark.covers(f"{S}.prepare", rules=["TAL-01"])
async def test__prepare_creates_the_index_behind_its_alias_once(client: FakeClient, aliases: TypeAliasStore) -> None:
    """The alias points at a versioned index, and preparing again leaves it alone."""
    await aliases.prepare()
    await aliases.prepare()

    assert client.aliases == {INDEX: f"{INDEX}-000001"}
    assert client.index_mappings[f"{INDEX}-000001"]["properties"]["normalized"] == {"type": "keyword"}


@pytest.mark.covers(f"{S}.create", f"{S}.list", rules=["TAL-02", "TAL-03", "TAL-04"])
async def test__create_and_list_normalizes_sorts_and_enforces_the_per_type_key(
    aliases: TypeAliasStore,
) -> None:
    """The display text is trimmed and compared case-insensitively; another type may reuse it."""
    kafka = await create(aliases, " dataset ", "  Kafka Topic  ")
    postgres = await create(aliases, "dataset", "Postgres Table")
    other = await create(aliases, "process", "kafka topic")

    assert kafka.type_name == "dataset"
    assert kafka.alias == "Kafka Topic"
    assert kafka.normalized == "kafka topic"
    assert normalize_alias("  Kafka Topic ") == kafka.normalized
    assert await aliases.list() == sorted([kafka, postgres, other], key=lambda entry: (entry.type_name, entry.alias))

    with pytest.raises(AtlasError) as duplicate:
        await aliases.create("dataset", "kafka topic")
    assert duplicate.value.code is AtlasErrorCode.TYPE_ALIAS_ALREADY_EXISTS
    assert await aliases.list() == sorted([kafka, postgres, other], key=lambda entry: (entry.type_name, entry.alias))


@pytest.mark.covers(f"{S}.create", rules=["TAL-03"])
@pytest.mark.parametrize(
    ("type_name", "alias", "code"),
    [
        ("dataset", "   ", AtlasErrorCode.BAD_REQUEST),
        ("dataset", "x" * 201, AtlasErrorCode.BAD_REQUEST),
        ("   ", "Valid", AtlasErrorCode.BAD_REQUEST),
        ("missing", "Valid", AtlasErrorCode.TYPE_NAME_NOT_FOUND),
    ],
)
async def test__create_refuses_invalid_type_and_alias_text(
    aliases: TypeAliasStore, type_name: str, alias: str, code: AtlasErrorCode
) -> None:
    """Blank or long text and an unknown type are refused before anything is written."""
    with pytest.raises(AtlasError) as refused:
        await aliases.create(type_name, alias)

    assert refused.value.code is code
    assert await aliases.list() == []


@pytest.mark.covers(f"{S}.create", rules=["TAL-04"])
async def test__create_maps_elasticsearch_conflicts_but_reraises_other_errors(
    client: FakeClient, aliases: TypeAliasStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Both Elasticsearch conflict shapes mean the alias already exists; unrelated failures propagate."""
    await aliases.prepare()
    original = client.index

    async def conflict(**kwargs: Any) -> dict[str, object]:  # noqa: ANN401 - Elasticsearch client arguments
        await original(**kwargs)
        error = ApiError("already exists", already_exists().meta, {"error": "already exists"})
        raise error

    monkeypatch.setattr(client, "index", conflict)
    with pytest.raises(AtlasError) as conflict_error:
        await aliases.create("dataset", "Kafka Topic")
    assert conflict_error.value.code is AtlasErrorCode.TYPE_ALIAS_ALREADY_EXISTS

    async def unrelated(**kwargs: Any) -> dict[str, object]:  # noqa: ANN401 - Elasticsearch client arguments
        del kwargs
        message = "bad mapping"
        raise ApiError(message, already_exists().meta, {"error": {"type": "mapper_parsing_exception"}})

    monkeypatch.setattr(client, "index", unrelated)
    with pytest.raises(ApiError):
        await aliases.create("dataset", "Postgres Table")


@pytest.mark.covers(f"{S}.rename", f"{S}.delete", rules=["TAL-05", "TAL-10"])
async def test__rename_moves_the_key_and_delete_removes_the_entry(
    aliases: TypeAliasStore,
) -> None:
    """A rename keeps the public GUID while replacing the per-type key; delete uses that same key."""
    kafka = await create(aliases, "dataset", "Kafka Topic")
    postgres = await create(aliases, "dataset", "Postgres Table")

    renamed = await aliases.rename(kafka.guid, "  Kafka Stream  ")
    assert renamed.guid == kafka.guid
    assert renamed.alias == "Kafka Stream"
    assert renamed.normalized == "kafka stream"
    assert await aliases.list() == sorted([renamed, postgres], key=lambda entry: (entry.type_name, entry.alias))

    unchanged = await aliases.rename(renamed.guid, "kafka stream")
    assert unchanged.alias == "kafka stream"
    assert await aliases.list() == sorted([unchanged, postgres], key=lambda entry: (entry.type_name, entry.alias))

    with pytest.raises(AtlasError) as duplicate:
        await aliases.rename(unchanged.guid, "postgres table")
    assert duplicate.value.code is AtlasErrorCode.TYPE_ALIAS_ALREADY_EXISTS

    await aliases.delete(unchanged.guid)
    assert await aliases.list() == [postgres]
    with pytest.raises(AtlasError) as missing:
        await aliases.delete(OTHER_GUID)
    assert missing.value.code is AtlasErrorCode.TYPE_ALIAS_NOT_FOUND


@pytest.mark.covers(f"{S}.rename", rules=["TAL-10"])
async def test__rename_maps_conflicts_and_reraises_other_errors(
    client: FakeClient, aliases: TypeAliasStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A colliding rename leaves the old entry; other indexing failures propagate."""
    kafka = await create(aliases, "dataset", "Kafka Topic")
    await create(aliases, "dataset", "Postgres Table")
    original = client.index

    async def conflict(**kwargs: Any) -> dict[str, object]:  # noqa: ANN401 - Elasticsearch client arguments
        if (
            kwargs.get("op_type") == "create"
            and str(kwargs.get("document", {}).get("alias")).casefold() == "postgres table"
        ):
            error = ConflictError("version_conflict_engine_exception", already_exists().meta, {"status": 409})
            raise error
        return await original(**kwargs)

    monkeypatch.setattr(client, "index", conflict)
    with pytest.raises(AtlasError) as duplicate:
        await aliases.rename(kafka.guid, "postgres table")
    assert duplicate.value.code is AtlasErrorCode.TYPE_ALIAS_ALREADY_EXISTS
    assert [entry.alias for entry in await aliases.list()] == ["Kafka Topic", "Postgres Table"]

    async def unrelated(**kwargs: Any) -> dict[str, object]:  # noqa: ANN401 - Elasticsearch client arguments
        del kwargs
        message = "bad mapping"
        raise ApiError(message, already_exists().meta, {"error": {"type": "mapper_parsing_exception"}})

    monkeypatch.setattr(client, "index", unrelated)
    with pytest.raises(ApiError):
        await aliases.rename(kafka.guid, "Kafka Stream")
    assert [entry.alias for entry in await aliases.list()] == ["Kafka Topic", "Postgres Table"]

    async def api_conflict(**kwargs: Any) -> dict[str, object]:  # noqa: ANN401 - Elasticsearch client arguments
        if (
            kwargs.get("op_type") == "create"
            and str(kwargs.get("document", {}).get("alias")).casefold() == "postgres table"
        ):
            error = ApiError("already exists", already_exists().meta, {"error": "already exists"})
            raise error
        return await original(**kwargs)

    monkeypatch.setattr(client, "index", api_conflict)
    with pytest.raises(AtlasError) as api_duplicate:
        await aliases.rename(kafka.guid, "postgres table")
    assert api_duplicate.value.code is AtlasErrorCode.TYPE_ALIAS_ALREADY_EXISTS
