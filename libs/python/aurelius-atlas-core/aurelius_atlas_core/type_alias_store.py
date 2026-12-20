"""The tenant's curated type alias vocabulary (7.72, TAL-01..TAL-06).

A type alias is the friendly name an entity carries in its ``typeAlias`` attribute (MMS-09). Each
entry names the entity type it belongs to and has its own GUID. The per-type, case-insensitive key
is the Elasticsearch document id, so duplicate prevention stays atomic; the GUID is the public
identity used by rename and delete.
"""

import hashlib
from dataclasses import dataclass
from typing import Any
from uuid import uuid4

from aurelius_atlas_model import codec
from aurelius_atlas_model.errors import AtlasError, AtlasErrorCode
from aurelius_atlas_typesystem.registry import TypeRegistry
from elasticsearch import ApiError, AsyncElasticsearch, ConflictError

from aurelius_atlas_core.index_setup import WRITE_REFRESH
from aurelius_atlas_core.typedef_document import INDEX_SETTINGS, ensure_index

__all__ = ["TYPE_ALIASES_SUFFIX", "StoredTypeAlias", "TypeAliasStore", "normalize_alias"]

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


def normalize_alias(alias: str) -> str:
    """The comparison form of an alias: trimmed and lower-cased (TAL-03)."""
    return alias.strip().casefold()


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
        answer = await self._client.search(
            index=self._index,
            size=10_000,
            query={"match_all": {}},
            sort=[{"type_name": {"order": "asc"}}, {"alias": {"order": "asc"}}],
        )
        return [self._stored(hit["_source"]) for hit in answer["hits"]["hits"]]

    async def create(self, type_name: str, alias: str) -> StoredTypeAlias:
        """Add one alias to a base type (TAL-03, TAL-04).

        Raises:
            AtlasError: ``BAD_REQUEST`` for invalid text; ``TYPE_NAME_NOT_FOUND`` for an unknown
                entity type; ``TYPE_ALIAS_ALREADY_EXISTS`` for a duplicate in that type.
        """
        type_name, trimmed = self._validate(type_name, alias)
        stored = StoredTypeAlias(str(uuid4()), type_name, trimmed, normalize_alias(trimmed))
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
            await self._client.index(
                index=self._index,
                id=old_key,
                document=self._document(stored),
                refresh=WRITE_REFRESH,
            )
            return stored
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
        await self._client.delete(index=self._index, id=old_key, refresh=WRITE_REFRESH)
        return stored

    async def delete(self, guid: str) -> None:
        """Remove one alias by GUID (TAL-05).

        Raises:
            AtlasError: ``TYPE_ALIAS_NOT_FOUND`` when the GUID is not stored.
        """
        found = await self._get(guid)
        await self._client.delete(index=self._index, id=_key(found.type_name, found.alias), refresh=WRITE_REFRESH)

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
        """Read one entry by its public GUID."""
        answer = await self._client.search(
            index=self._index,
            size=1,
            query={"term": {"guid": guid}},
        )
        hits = answer["hits"]["hits"]
        if not hits:
            raise AtlasError(AtlasErrorCode.TYPE_ALIAS_NOT_FOUND, guid)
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
