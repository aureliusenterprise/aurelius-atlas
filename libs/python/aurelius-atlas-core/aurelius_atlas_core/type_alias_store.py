"""The tenant's curated type alias vocabulary (7.72, TAL-01..TAL-06).

A type alias is the friendly name an entity carries in its ``typeAlias`` attribute (MMS-09). Each
entry names the entity type it belongs to and has its own GUID. The per-type, case-insensitive key
is the Elasticsearch document id, so duplicate prevention stays atomic; the GUID is the public
identity used by rename and delete.
"""

import asyncio
import hashlib
import logging
from dataclasses import dataclass
from secrets import token_hex
from typing import Any
from uuid import UUID, uuid4

from aurelius_atlas_model import codec
from aurelius_atlas_model.errors import AtlasError, AtlasErrorCode
from aurelius_atlas_typesystem.registry import TypeRegistry
from elasticsearch import ApiError, AsyncElasticsearch, ConflictError, NotFoundError

from aurelius_atlas_core.index_setup import WRITE_REFRESH
from aurelius_atlas_core.typedef_document import INDEX_SETTINGS, ensure_index

LOGGER = logging.getLogger(__name__)

__all__ = ["TYPE_ALIASES_SUFFIX", "StoredTypeAlias", "TypeAliasStore", "canonical_guid", "normalize_alias"]

TYPE_ALIASES_SUFFIX = "type-aliases"
"""The suffix of the tenant's type alias index, after its prefix."""

TYPE_ALIASES_MAPPING: dict[str, Any] = {
    "dynamic": "strict",
    "properties": {
        "guid": {"type": "keyword"},
        "type_name": {"type": "keyword"},
        "alias": {"type": "keyword"},
        "normalized": {"type": "keyword"},
    },
}
"""The mapping of the type alias index."""

MAX_ALIAS_LENGTH = 200
"""The longest alias the vocabulary accepts."""

ALIAS_PAGE = 1000
"""How many aliases one search page holds."""

CACHED_RELOAD_ATTEMPTS = 3
"""How often ``cached()`` reloads when writes keep landing while its pages are read (DD-1050)."""

_GENERATION_ID = "__type_alias_generation__"
"""The reserved document id of the tenant vocabulary's shared generation (DD-1050)."""

type _Generation = tuple[int, int] | None
"""The generation document's sequence number and primary term, or none before its first write (DD-1050)."""


def normalize_alias(alias: str) -> str:
    """The comparison form of an alias: trimmed and lower-cased (TAL-03)."""
    return alias.strip().casefold()


def canonical_guid(value: str) -> str:
    """The comparison form of a vocabulary GUID: lower-case UUID text (DD-1047).

    A value that is not UUID text is returned unchanged, so legacy display text is never rewritten.
    """
    try:
        return str(UUID(value))
    except ValueError:
        return value


def _key(type_name: str, alias: str) -> str:
    """The document id of one alias in one base type."""
    return hashlib.sha256(codec.dumps([type_name, normalize_alias(alias)])).hexdigest()


@dataclass(frozen=True)
class StoredTypeAlias:
    """One alias of the vocabulary and the base type it names."""

    guid: str
    type_name: str
    alias: str
    normalized: str


class TypeAliasStore:
    """The tenant's curated type alias vocabulary, over its ``type-aliases`` index (TAL-01..TAL-06)."""

    def __init__(self, client: AsyncElasticsearch, index: str, registry: TypeRegistry) -> None:
        self._client = client
        self._index = index
        self._registry = registry
        self._lock = asyncio.Lock()
        self._cached: list[StoredTypeAlias] | None = None
        self._cached_generation: _Generation | None = None

    async def prepare(self) -> None:
        """Create the index behind its alias unless it exists (TAL-01)."""
        if not await self._client.indices.exists_alias(name=self._index):
            await ensure_index(
                self._client,
                index=f"{self._index}-000001",
                aliases={self._index: {"is_write_index": True}},
                mappings=TYPE_ALIASES_MAPPING,
                settings=INDEX_SETTINGS,
            )

    async def list(self) -> list[StoredTypeAlias]:
        """Every alias of the tenant, sorted by base type and stored text (TAL-02)."""
        found: list[StoredTypeAlias] = []
        after: list[Any] | None = None
        while True:
            answer = await self._client.search(
                index=self._index,
                size=ALIAS_PAGE,
                query={"bool": {"must_not": [{"ids": {"values": [_GENERATION_ID]}}]}},
                sort=[{"type_name": "asc"}, {"alias": "asc"}, {"guid": "asc"}, {"_id": "asc"}],
                search_after=after,
            )
            hits = answer["hits"]["hits"]
            found += [self._stored(hit["_source"]) for hit in hits]
            if len(hits) < ALIAS_PAGE:
                return found
            after = hits[-1]["sort"]

    async def cached(self) -> list[StoredTypeAlias]:
        """The tenant vocabulary, reloaded when its shared generation changes (DD-1050).

        The snapshot belongs to this store. The generation document belongs to the tenant index, so a write
        through another store or process invalidates this snapshot without sharing vocabulary entries.
        """
        async with self._lock:
            found: list[StoredTypeAlias] = []
            for attempt in range(1, CACHED_RELOAD_ATTEMPTS + 1):
                generation = await self._generation()
                if self._cached is not None and self._cached_generation == generation:
                    return list(self._cached)
                found = await self.list()
                if generation == await self._generation():
                    self._cached = found
                    self._cached_generation = generation
                    return list(found)
                if attempt == CACHED_RELOAD_ATTEMPTS:
                    break  # a write kept landing while the pages were read; answer the latest snapshot
            return list(found)

    async def create(self, type_name: str, alias: str) -> StoredTypeAlias:
        """Add one alias to a base type (TAL-03, TAL-04).

        Raises:
            AtlasError: ``BAD_REQUEST`` for invalid text; ``TYPE_NAME_NOT_FOUND`` for an unknown
                entity type; ``TYPE_ALIAS_ALREADY_EXISTS`` for a duplicate in that type.
        """
        type_name, trimmed = self._validate(type_name, alias)
        stored = StoredTypeAlias(str(uuid4()), type_name, trimmed, normalize_alias(trimmed))
        await self._invalidate()
        try:
            await self._client.index(
                index=self._index,
                id=_key(type_name, trimmed),
                document=self._document(stored),
                op_type="create",
                refresh=WRITE_REFRESH,
            )
        except ConflictError as error:
            raise AtlasError(AtlasErrorCode.TYPE_ALIAS_ALREADY_EXISTS, trimmed) from error
        except ApiError as error:
            if "version_conflict" in repr(error.body) or "already exists" in repr(error.body):
                raise AtlasError(AtlasErrorCode.TYPE_ALIAS_ALREADY_EXISTS, trimmed) from error
            raise
        finally:
            await self._invalidate()
        return stored

    async def rename(self, guid: str, alias: str) -> StoredTypeAlias:
        """Rename one alias by GUID without changing its base type (7.73, TAL-10).

        Raises:
            AtlasError: ``BAD_REQUEST`` for invalid text; ``TYPE_NAME_NOT_FOUND`` for an unknown
                entity type; ``TYPE_ALIAS_NOT_FOUND`` for an unknown GUID;
                ``TYPE_ALIAS_ALREADY_EXISTS`` for a duplicate in the same type.
        """
        found = await self._get(guid)
        _, trimmed = self._validate(found.type_name, alias)
        stored = StoredTypeAlias(found.guid, found.type_name, trimmed, normalize_alias(trimmed))
        old_key = _key(found.type_name, found.alias)
        new_key = _key(found.type_name, trimmed)
        if old_key == new_key:
            await self._invalidate()
            try:
                await self._client.index(
                    index=self._index,
                    id=old_key,
                    document=self._document(stored),
                    refresh=WRITE_REFRESH,
                )
            finally:
                await self._invalidate()
            return stored
        await self._invalidate()
        try:
            await self._client.index(
                index=self._index,
                id=new_key,
                document=self._document(stored),
                op_type="create",
                refresh=WRITE_REFRESH,
            )
        except ConflictError as error:
            raise AtlasError(AtlasErrorCode.TYPE_ALIAS_ALREADY_EXISTS, trimmed) from error
        except ApiError as error:
            if "version_conflict" in repr(error.body) or "already exists" in repr(error.body):
                raise AtlasError(AtlasErrorCode.TYPE_ALIAS_ALREADY_EXISTS, trimmed) from error
            raise
        finally:
            await self._invalidate()
        await self._invalidate()
        try:
            await self._client.delete(index=self._index, id=old_key, refresh=WRITE_REFRESH)
        except Exception as error:
            try:
                await self._client.delete(index=self._index, id=new_key, refresh=WRITE_REFRESH)
            except NotFoundError:
                pass  # the rollback found the new key already gone; the original failure stands
            except Exception:
                LOGGER.exception("Could not roll back the new type alias key %s", new_key)
            if isinstance(error, NotFoundError):
                raise AtlasError(AtlasErrorCode.TYPE_ALIAS_NOT_FOUND, guid) from error
            raise
        finally:
            await self._invalidate()
        return stored

    async def delete(self, guid: str) -> None:
        """Remove one alias by GUID (TAL-05).

        Raises:
            AtlasError: ``TYPE_ALIAS_NOT_FOUND`` when the GUID is not stored.
        """
        found = await self._get(guid)
        await self._invalidate()
        try:
            await self._client.delete(index=self._index, id=_key(found.type_name, found.alias), refresh=WRITE_REFRESH)
        except NotFoundError as error:
            raise AtlasError(AtlasErrorCode.TYPE_ALIAS_NOT_FOUND, guid) from error
        finally:
            await self._invalidate()

    async def _generation(self) -> _Generation:
        """The shared generation of this tenant's vocabulary, or none before the first write (DD-1050)."""
        try:
            response = await self._client.get(index=self._index, id=_GENERATION_ID, source=False)
        except NotFoundError:
            return None
        return int(response["_seq_no"]), int(response["_primary_term"])

    async def _invalidate(self) -> None:
        """Advance the tenant generation and drop this store's snapshot (DD-1050).

        Advancing the generation is best-effort: a failure is logged and never changes the outcome of the
        vocabulary write that called it.
        """
        self._cached = None
        self._cached_generation = None
        try:
            await self._client.update(
                index=self._index,
                id=_GENERATION_ID,
                doc={"alias": token_hex(16)},
                doc_as_upsert=True,
                refresh=WRITE_REFRESH,
                retry_on_conflict=3,
            )
        except Exception:
            LOGGER.exception("Could not advance the type alias generation of %s", self._index)

    def _validate(self, type_name: str, alias: str) -> tuple[str, str]:
        """Validate the base type and alias text before anything is written."""
        type_name = type_name.strip()
        trimmed = alias.strip()
        if trimmed == "":
            raise AtlasError(AtlasErrorCode.BAD_REQUEST, "The alias must not be blank")
        if len(trimmed) > MAX_ALIAS_LENGTH:
            raise AtlasError(AtlasErrorCode.BAD_REQUEST, f"The alias must be at most {MAX_ALIAS_LENGTH} characters")
        if type_name == "":
            raise AtlasError(AtlasErrorCode.BAD_REQUEST, "The base type must not be blank")
        if self._registry.entity_type(type_name) is None:
            raise AtlasError(AtlasErrorCode.TYPE_NAME_NOT_FOUND, type_name)
        return type_name, trimmed

    async def _get(self, guid: str) -> StoredTypeAlias:
        """Read one entry by its public GUID, compared in canonical lower-case form (DD-1047, DD-1048)."""
        answer = await self._client.search(
            index=self._index,
            size=2,
            query={"term": {"guid": canonical_guid(guid)}},
            sort=[{"type_name": "asc"}, {"alias": "asc"}, {"guid": "asc"}],
        )
        hits = answer["hits"]["hits"]
        if not hits:
            raise AtlasError(AtlasErrorCode.TYPE_ALIAS_NOT_FOUND, guid)
        if len(hits) > 1:
            raise AtlasError(AtlasErrorCode.INTERNAL_ERROR, f"the GUID {guid} is stored more than once")
        return self._stored(hits[0]["_source"])

    @staticmethod
    def _stored(source: dict[str, Any]) -> StoredTypeAlias:
        """Read one stored document into its public shape."""
        return StoredTypeAlias(
            guid=source["guid"],
            type_name=source["type_name"],
            alias=source["alias"],
            normalized=source["normalized"],
        )

    @staticmethod
    def _document(stored: StoredTypeAlias) -> dict[str, str]:
        """The Elasticsearch document of one entry."""
        return {
            "guid": stored.guid,
            "type_name": stored.type_name,
            "alias": stored.alias,
            "normalized": stored.normalized,
        }
