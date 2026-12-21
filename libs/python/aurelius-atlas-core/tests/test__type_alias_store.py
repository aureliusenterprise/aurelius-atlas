"""The tenant's curated type alias vocabulary on the fake Elasticsearch client (TAL-01 to TAL-06)."""

import logging
from typing import Any, cast
from uuid import UUID

import pytest
from aurelius_atlas_core import type_alias_store
from aurelius_atlas_core.type_alias_store import (
    TYPE_ALIASES_SUFFIX,
    StoredTypeAlias,
    TypeAliasStore,
    canonical_guid,
    normalize_alias,
)
from aurelius_atlas_model.errors import AtlasError, AtlasErrorCode
from aurelius_atlas_model.typedef import AtlasEntityDef, AtlasTypesDef
from aurelius_atlas_store_es.testing.fake import FakeClient, already_exists, response_meta
from aurelius_atlas_typesystem.registry import TypeRegistry
from elasticsearch import ApiError, AsyncElasticsearch, ConflictError, NotFoundError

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


@pytest.mark.covers(f"{S}.list", rules=["TAL-02"])
@pytest.mark.parametrize(("entry_count", "page_lengths"), [(4, [2, 2, 0]), (5, [2, 2, 1])])
async def test__list_pages_all_aliases_in_order_across_page_boundaries(
    client: FakeClient,
    aliases: TypeAliasStore,
    monkeypatch: pytest.MonkeyPatch,
    entry_count: int,
    page_lengths: list[int],
) -> None:
    """Every entry comes back in TAL-02 order, with the GUID breaking ties across pages."""
    monkeypatch.setattr(type_alias_store, "ALIAS_PAGE", 2)
    entries = [
        StoredTypeAlias("00000000-0000-4000-8000-000000000001", "dataset", "Alpha", "alpha"),
        StoredTypeAlias("00000000-0000-4000-8000-000000000002", "dataset", "Beta", "beta"),
        StoredTypeAlias("00000000-0000-4000-8000-000000000003", "dataset", "Beta", "beta"),
        StoredTypeAlias("00000000-0000-4000-8000-000000000004", "process", "Alpha", "alpha"),
        StoredTypeAlias("00000000-0000-4000-8000-000000000005", "process", "Beta", "beta"),
    ][:entry_count]
    await aliases.prepare()
    for number, entry in enumerate(reversed(entries)):
        await client.index(
            index=INDEX,
            id=str(number),
            document={
                "guid": entry.guid,
                "type_name": entry.type_name,
                "alias": entry.alias,
                "normalized": entry.normalized,
            },
        )
    original = client.search
    requests: list[dict[str, Any]] = []
    responses: list[dict[str, Any]] = []

    async def search(**kwargs: Any) -> dict[str, Any]:  # noqa: ANN401 - Elasticsearch client arguments
        requests.append(kwargs)
        response = await original(**kwargs)
        responses.append(response)
        return response

    monkeypatch.setattr(client, "search", search)

    assert await aliases.list() == entries
    assert [len(response["hits"]["hits"]) for response in responses] == page_lengths
    assert [request["size"] for request in requests] == [2, 2, 2]
    assert all(
        request["sort"] == [{"type_name": "asc"}, {"alias": "asc"}, {"guid": "asc"}, {"_id": "asc"}]
        for request in requests
    )
    assert requests[0]["search_after"] is None
    assert requests[1]["search_after"] == ["dataset", "Beta", entries[1].guid, str(entry_count - 2)]
    assert requests[2]["search_after"] == ["process", "Alpha", entries[3].guid, str(entry_count - 4)]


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


@pytest.mark.covers("aurelius_atlas_core.type_alias_store.normalize_alias", rules=["TAL-03"])
def test__normalize_alias_trims_and_case_folds() -> None:
    """The comparison form trims surrounding whitespace and case-folds (TAL-03)."""
    assert normalize_alias("  Kafka Topic  ") == "kafka topic"
    assert normalize_alias("KAFKA TOPIC") == "kafka topic"
    assert normalize_alias("Kafka Topic") == normalize_alias(" kafka topic ")


@pytest.mark.covers("aurelius_atlas_core.type_alias_store.canonical_guid", rules=["TAL-04", "TAL-05"])
def test__canonical_guid_lowercases_uuid_text_and_keeps_other_values() -> None:
    """The comparison form is the lower-case UUID; legacy display text is never rewritten (DD-1047)."""
    assert canonical_guid("00000000-0000-4000-8000-00000000000A".upper()) == "00000000-0000-4000-8000-00000000000a"
    assert canonical_guid("00000000-0000-4000-8000-000000000001") == "00000000-0000-4000-8000-000000000001"
    assert canonical_guid("Kafka Topic") == "Kafka Topic"


@pytest.mark.covers(f"{S}.rename", f"{S}.delete", rules=["TAL-05", "TAL-10"])
async def test__rename_and_delete_accept_an_uppercase_guid(
    aliases: TypeAliasStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An upper-case GUID addresses the stored lower-case entry (DD-1047)."""
    fixed = UUID("00000000-0000-4000-8000-00000000000a")
    monkeypatch.setattr("aurelius_atlas_core.type_alias_store.uuid4", lambda: fixed)
    kafka = await create(aliases, "dataset", "Kafka Topic")
    assert kafka.guid == "00000000-0000-4000-8000-00000000000a"

    renamed = await aliases.rename(kafka.guid.upper(), "Kafka Stream")
    assert renamed.guid == kafka.guid
    assert renamed.alias == "Kafka Stream"

    await aliases.delete(kafka.guid.upper())
    assert await aliases.list() == []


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


@pytest.mark.covers(f"{S}.delete", rules=["TAL-05"])
async def test__guid_lookup_uses_a_deterministic_order(
    client: FakeClient, aliases: TypeAliasStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The GUID read asks for two hits in a stable order so a duplicate cannot be hidden."""
    kafka = await create(aliases, "dataset", "Kafka Topic")
    original = client.search
    asked: dict[str, Any] = {}

    async def search(**kwargs: Any) -> dict[str, Any]:  # noqa: ANN401 - Elasticsearch client arguments
        asked.update(kwargs)
        return await original(**kwargs)

    monkeypatch.setattr(client, "search", search)
    await aliases.delete(kafka.guid)

    assert asked["size"] == 2
    assert asked["sort"] == [{"type_name": "asc"}, {"alias": "asc"}, {"guid": "asc"}]
    assert asked["query"] == {"term": {"guid": kafka.guid}}


@pytest.mark.covers(f"{S}.delete", rules=["TAL-05"])
async def test__duplicate_guids_are_an_internal_error(aliases: TypeAliasStore, monkeypatch: pytest.MonkeyPatch) -> None:
    """Two entries with one GUID are a consistency failure, not an arbitrary first hit (DD-1048)."""
    fixed = UUID("00000000-0000-4000-8000-00000000000a")
    monkeypatch.setattr("aurelius_atlas_core.type_alias_store.uuid4", lambda: fixed)
    await create(aliases, "dataset", "Kafka Topic")
    await create(aliases, "dataset", "Postgres Table")

    with pytest.raises(AtlasError) as duplicate:
        await aliases.delete(str(fixed))

    assert duplicate.value.code is AtlasErrorCode.INTERNAL_ERROR
    assert len(await aliases.list()) == 2


@pytest.mark.covers(f"{S}.rename", rules=["TAL-10"])
async def test__rename_rolls_back_the_new_key_when_the_old_delete_fails(
    client: FakeClient, aliases: TypeAliasStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A failed old-key delete removes the new key and re-raises the original failure (DD-1048)."""
    kafka = await create(aliases, "dataset", "Kafka Topic")
    original = client.delete
    calls = 0
    failure = RuntimeError("old key delete failed")

    async def fail_old(**kwargs: Any) -> dict[str, object]:  # noqa: ANN401 - Elasticsearch client arguments
        nonlocal calls
        calls += 1
        if calls == 1:
            raise failure
        return await original(**kwargs)

    monkeypatch.setattr(client, "delete", fail_old)
    with pytest.raises(RuntimeError, match="old key delete failed"):
        await aliases.rename(kafka.guid, "Kafka Stream")

    assert calls == 2
    assert await aliases.list() == [kafka]


@pytest.mark.covers(f"{S}.rename", rules=["TAL-10"])
async def test__rename_maps_a_concurrent_delete_and_rolls_back(
    client: FakeClient, aliases: TypeAliasStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A concurrent old-key delete answers not found and leaves neither key behind (DD-1048)."""
    kafka = await create(aliases, "dataset", "Kafka Topic")
    original = client.delete
    calls = 0
    missing_document = NotFoundError("document_missing", response_meta(404), {"found": False})

    async def concurrent_delete(**kwargs: Any) -> dict[str, object]:  # noqa: ANN401 - Elasticsearch client arguments
        nonlocal calls
        calls += 1
        if calls == 1:
            await original(**kwargs)
            raise missing_document
        return await original(**kwargs)

    monkeypatch.setattr(client, "delete", concurrent_delete)
    with pytest.raises(AtlasError) as missing:
        await aliases.rename(kafka.guid, "Kafka Stream")

    assert missing.value.code is AtlasErrorCode.TYPE_ALIAS_NOT_FOUND
    assert calls == 2
    assert await aliases.list() == []


@pytest.mark.covers(f"{S}.rename", rules=["TAL-10"])
async def test__rename_ignores_a_not_found_rollback_delete(
    client: FakeClient, aliases: TypeAliasStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A rollback delete that finds the new key already gone does not replace the old failure."""
    kafka = await create(aliases, "dataset", "Kafka Topic")
    original = client.delete
    calls = 0
    failure = RuntimeError("old key delete failed")
    missing_document = NotFoundError("document_missing", response_meta(404), {"found": False})

    async def fail_old_and_rollback(**kwargs: Any) -> dict[str, object]:  # noqa: ANN401 - client arguments
        nonlocal calls
        calls += 1
        if calls == 1:
            raise failure
        await original(**kwargs)
        raise missing_document

    monkeypatch.setattr(client, "delete", fail_old_and_rollback)
    with pytest.raises(RuntimeError, match="old key delete failed"):
        await aliases.rename(kafka.guid, "Kafka Stream")

    assert calls == 2
    assert await aliases.list() == [kafka]


@pytest.mark.covers(f"{S}.rename", rules=["TAL-10"])
async def test__rename_preserves_the_old_delete_error_when_rollback_also_fails(
    client: FakeClient,
    aliases: TypeAliasStore,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A non-not-found rollback failure is logged and does not replace the original rename failure."""
    kafka = await create(aliases, "dataset", "Kafka Topic")
    original = client.delete
    calls = 0
    old_failure = RuntimeError("old key delete failed")
    rollback_failure = RuntimeError("rollback delete failed")

    async def fail_twice(**kwargs: Any) -> dict[str, object]:  # noqa: ANN401 - Elasticsearch client arguments
        nonlocal calls
        calls += 1
        if calls == 1:
            raise old_failure
        await original(**kwargs)
        raise rollback_failure

    monkeypatch.setattr(client, "delete", fail_twice)
    with caplog.at_level(logging.ERROR), pytest.raises(RuntimeError, match="old key delete failed"):
        await aliases.rename(kafka.guid, "Kafka Stream")

    assert calls == 2
    assert "Could not roll back the new type alias key" in caplog.text
    assert [entry.alias for entry in await aliases.list()] == ["Kafka Topic"]


@pytest.mark.covers(f"{S}.create", f"{S}.rename", f"{S}.delete", rules=["TAL-03", "TAL-05", "TAL-10"])
async def test__generation_invalidation_failure_does_not_mask_write_outcomes(
    client: FakeClient,
    aliases: TypeAliasStore,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A failure advancing the generation is logged and does not change create, rename, or delete results."""
    original = client.update

    async def fail_generation(**kwargs: Any) -> dict[str, object]:  # noqa: ANN401 - client arguments
        del kwargs
        message = "generation update failed"
        raise RuntimeError(message)

    monkeypatch.setattr(client, "update", fail_generation)
    with caplog.at_level(logging.ERROR):
        created = await create(aliases, "dataset", "Kafka Topic")
        renamed = await aliases.rename(created.guid, "Kafka Stream")
        await aliases.delete(created.guid)

    assert renamed.alias == "Kafka Stream"
    assert await aliases.list() == []
    assert "Could not advance the type alias generation" in caplog.text
    monkeypatch.setattr(client, "update", original)


@pytest.mark.covers(f"{S}.delete", rules=["TAL-05"])
async def test__delete_maps_a_concurrent_not_found(
    client: FakeClient, aliases: TypeAliasStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A document removed between lookup and delete answers TYPE_ALIAS_NOT_FOUND (TAL-05)."""
    kafka = await create(aliases, "dataset", "Kafka Topic")
    original = client.delete
    missing_document = NotFoundError("document_missing", response_meta(404), {"found": False})

    async def concurrent_delete(**kwargs: Any) -> dict[str, object]:  # noqa: ANN401 - Elasticsearch client arguments
        await original(**kwargs)
        raise missing_document

    monkeypatch.setattr(client, "delete", concurrent_delete)
    with pytest.raises(AtlasError) as missing:
        await aliases.delete(kafka.guid)

    assert missing.value.code is AtlasErrorCode.TYPE_ALIAS_NOT_FOUND
    assert await aliases.list() == []


@pytest.mark.covers(f"{S}.cached", rules=["TGA-04", "TGA-06"])
async def test__cached_reads_reuse_a_warm_snapshot(
    client: FakeClient, aliases: TypeAliasStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A warm cached read does not repeat the vocabulary search."""
    kafka = await create(aliases, "dataset", "Kafka Topic")
    original = client.search
    searches = 0

    async def counted(**kwargs: Any) -> dict[str, Any]:  # noqa: ANN401 - Elasticsearch client arguments
        nonlocal searches
        searches += 1
        return await original(**kwargs)

    monkeypatch.setattr(client, "search", counted)

    assert await aliases.cached() == [kafka]
    assert await aliases.cached() == [kafka]
    assert searches == 1  # the second cached read reuses the warm snapshot


@pytest.mark.covers(f"{S}.cached", f"{S}.create", f"{S}.rename", f"{S}.delete", rules=["TGA-04", "TGA-06"])
async def test__cached_reads_invalidate_after_each_vocabulary_write(
    aliases: TypeAliasStore,
) -> None:
    """Create, rename, and delete each make the next cached read observe the new vocabulary."""
    kafka = await create(aliases, "dataset", "Kafka Topic")
    assert [entry.alias for entry in await aliases.cached()] == ["Kafka Topic"]

    postgres = await create(aliases, "dataset", "Postgres Table")
    assert [entry.alias for entry in await aliases.cached()] == ["Kafka Topic", "Postgres Table"]

    renamed = await aliases.rename(kafka.guid, "Kafka Stream")
    assert [entry.alias for entry in await aliases.cached()] == ["Kafka Stream", "Postgres Table"]

    await aliases.delete(postgres.guid)
    assert await aliases.cached() == [renamed]


@pytest.mark.covers(f"{S}.cached", rules=["TGA-04", "TGA-06"])
async def test__cached_reloads_when_a_write_lands_during_pagination(
    client: FakeClient,
    aliases: TypeAliasStore,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A generation change between the pages drops the mixed snapshot and answers the fresh one (DD-1050)."""
    kafka = await create(aliases, "dataset", "Kafka Topic")
    postgres = await create(aliases, "dataset", "Postgres Table")
    original = client.search
    injected = False

    async def search_with_concurrent_write(**kwargs: Any) -> dict[str, Any]:  # noqa: ANN401 - client arguments
        nonlocal injected
        response = await original(**kwargs)
        if not injected and kwargs.get("search_after") is None:
            injected = True
            await client.index(
                index=INDEX,
                id="concurrent",
                document={
                    "guid": OTHER_GUID,
                    "type_name": "dataset",
                    "alias": "Concurrent",
                    "normalized": "concurrent",
                },
            )
            await client.update(
                index=INDEX,
                id=type_alias_store._GENERATION_ID,  # noqa: SLF001 - the reserved document the store reads
                doc={"alias": "next"},
                doc_as_upsert=True,
            )
        return response

    monkeypatch.setattr(client, "search", search_with_concurrent_write)

    found = await aliases.cached()
    assert [entry.alias for entry in found] == ["Concurrent", "Kafka Topic", "Postgres Table"]
    assert sorted([kafka.guid, postgres.guid, OTHER_GUID]) == sorted(entry.guid for entry in found)


@pytest.mark.covers(f"{S}.cached", rules=["TGA-04", "TGA-06"])
async def test__cached_retries_are_bounded_and_answer_the_latest_snapshot(
    client: FakeClient,
    aliases: TypeAliasStore,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Writes landing on every attempt stop after CACHED_RELOAD_ATTEMPTS and answer the latest snapshot."""
    await create(aliases, "dataset", "Kafka Topic")
    original = client.search
    searches = 0

    async def changing_generation(**kwargs: Any) -> dict[str, Any]:  # noqa: ANN401 - client arguments
        nonlocal searches
        searches += 1
        response = await original(**kwargs)
        await client.update(
            index=INDEX,
            id=type_alias_store._GENERATION_ID,  # noqa: SLF001 - the reserved document the store reads
            doc={"alias": str(searches)},
            doc_as_upsert=True,
        )
        return response

    monkeypatch.setattr(client, "search", changing_generation)

    found = await aliases.cached()

    assert [entry.alias for entry in found] == ["Kafka Topic"]
    assert searches == type_alias_store.CACHED_RELOAD_ATTEMPTS


@pytest.mark.covers(f"{S}.cached", f"{S}.create", rules=["TGA-04", "TGA-06"])
async def test__cached_reads_invalidate_across_independent_stores_sharing_an_index(
    client: FakeClient, registry: TypeRegistry
) -> None:
    """A write through another store instance invalidates the first store's warm snapshot."""
    first = TypeAliasStore(cast("AsyncElasticsearch", client), INDEX, registry)
    second = TypeAliasStore(cast("AsyncElasticsearch", client), INDEX, registry)
    await first.prepare()
    await create(first, "dataset", "Kafka Topic")
    assert [entry.alias for entry in await first.cached()] == ["Kafka Topic"]
    assert [entry.alias for entry in await second.cached()] == ["Kafka Topic"]

    await create(second, "dataset", "Postgres Table")

    assert [entry.alias for entry in await first.cached()] == ["Kafka Topic", "Postgres Table"]
    assert [entry.alias for entry in await second.cached()] == ["Kafka Topic", "Postgres Table"]
