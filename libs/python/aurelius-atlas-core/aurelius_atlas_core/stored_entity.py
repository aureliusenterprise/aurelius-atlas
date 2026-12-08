"""``StoredEntity``: an entity as stored, its system properties and its attribute values (ENS-03, DD-043).

What ``EntityGraphMapper`` and ``GraphHelper`` keep on an entity's vertex: the GUID, type and super type names,
state, times, users, version and the attribute values, here under their qualified names.
"""

from datetime import UTC, datetime, timedelta
from typing import Any, Self

from aurelius_atlas_model.base import AtlasModel
from aurelius_atlas_model.instance import AtlasEntity, EntityStatus
from aurelius_atlas_model.typedef import TypeCategory
from aurelius_atlas_typesystem.array_type import ArrayType
from aurelius_atlas_typesystem.atlas_type import resolved
from aurelius_atlas_typesystem.entity_type import EntityType
from aurelius_atlas_typesystem.map_type import MapType
from pydantic import Field

from aurelius_atlas_core.unique_key import UniqueKey

_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
_MILLISECOND = timedelta(milliseconds=1)


class StoredEmbedding(AtlasModel):
    """An entity's embedding: its vector, the model that computed it, and the hash of its text (VEC-02, DD-434)."""

    vector: list[float]
    model: str
    source_hash: str


class StoredAppSearch(AtlasModel):
    """An entity's App Search document: what ``atlas-dev`` held of it, under the engine's field names (DD-498).

    ``source_hash`` is the hash of the entity's own fields the document was derived with (DD-499); ``stale`` that
    a write changed them since, until the indexer replaces the document (ASU-01, DD-518). Each derived relation is
    a pair of lists, the other ends' names and, at the same positions, their GUIDs (LAS-05).
    """

    source_hash: str
    stale: bool = False
    derivation_version: int = 1
    """The derivation rules the document was made under, folded into ``source_hash`` (ASD-07, DD-628).

    One stands for 14.2's documents, which carry no mark; a document of another version than the
    indexer's is what its round has to derive again."""
    governed_by: str | None = None
    """The digest of the type's governance rules the entity was judged by; a document derived again has none
    (ASG-06, DD-535)."""
    governed_source: str | None = None
    """The hash of what the verdicts read on the entity; a write that changes it drops both marks (DD-535)."""
    name: str | None = None
    referenceablequalifiedname: str
    definition: str = ""
    email: str | None = None
    sourcetype: str = ""
    breadcrumbguid: list[str] = Field(default_factory=list)
    breadcrumbname: list[str | None] = Field(default_factory=list)
    breadcrumbtype: list[str] = Field(default_factory=list)
    parentguid: str | None = None
    hasparent: bool = False
    """Whether the entity holds any parent (RPS-06, DD-758).

    ``parentguid`` alone cannot answer a search filter for it: an entity with no parent has no
    ``parentguid`` in the document, and Elasticsearch reads a missing field as neither true nor false.
    """
    deriveddatadomain: list[str | None] = Field(default_factory=list)
    deriveddatadomainguid: list[str] = Field(default_factory=list)
    deriveddataentity: list[str | None] = Field(default_factory=list)
    deriveddataentityguid: list[str] = Field(default_factory=list)
    deriveddataattribute: list[str | None] = Field(default_factory=list)
    deriveddataattributeguid: list[str] = Field(default_factory=list)
    derivedfield: list[str | None] = Field(default_factory=list)
    derivedfieldguid: list[str] = Field(default_factory=list)
    deriveddataset: list[str | None] = Field(default_factory=list)
    deriveddatasetguid: list[str] = Field(default_factory=list)
    derivedcollection: list[str | None] = Field(default_factory=list)
    derivedcollectionguid: list[str] = Field(default_factory=list)
    derivedsystem: list[str | None] = Field(default_factory=list)
    derivedsystemguid: list[str] = Field(default_factory=list)
    derivedperson: list[str | None] = Field(default_factory=list)
    derivedpersonguid: list[str] = Field(default_factory=list)
    derivedprocess: list[str | None] = Field(default_factory=list)
    derivedprocessguid: list[str] = Field(default_factory=list)
    deriveddomainlead: list[str | None] = Field(default_factory=list)
    deriveddomainleadguid: list[str] = Field(default_factory=list)
    """The ends of the ``domainLead`` relationship attribute, names and GUIDs (ASD-06); the legacy mapping
    declared the GUID field, its pipeline never filled it (DD-626)."""
    deriveddataowner: list[str | None] = Field(default_factory=list)
    deriveddataownerguid: list[str] = Field(default_factory=list)
    """The ends of the ``businessOwner`` relationship attribute (ASD-06)."""
    deriveddatasteward: list[str | None] = Field(default_factory=list)
    deriveddatastewardguid: list[str] = Field(default_factory=list)
    """The ends of the ``steward`` relationship attribute (ASD-06)."""


class StoredQualityResult(AtlasModel):
    """A score entity's quality result: what ``atlas-dev-quality`` holds of it, under the engine's names (DD-528).

    Read from the score, its rule, and the rule's fields in the scored dataset (ASQ-02).
    """

    qualityguid: str
    qualityqualifiedname: str = ""
    name: str = ""
    expression: str = ""
    dataqualityruledescription: str = ""
    dataqualityruledimension: str = ""
    businessruleid: float = 0.0
    fieldguid: list[str] = Field(default_factory=list)
    fieldqualifiedname: list[str] = Field(default_factory=list)
    datadomainname: str = ""
    dqscore: float = 0.0


class StoredDimensionTotals(AtlasModel):
    """One dimension's totals on a document: the sum of the scores, their count, the one over the other, and the
    rules' GUIDs on a field (LAS-12, ASQ-04).
    """  # noqa: D205 - one sentence

    total: float = 0.0
    count: float = 0.0
    score: float = 0.0
    rules: list[str] = Field(default_factory=list)


class StoredQualityTotals(AtlasModel):
    """A document's score totals per dimension and overall, held only where a result reaches (DD-529, DD-530)."""

    accuracy: StoredDimensionTotals = Field(default_factory=StoredDimensionTotals)
    completeness: StoredDimensionTotals = Field(default_factory=StoredDimensionTotals)
    timeliness: StoredDimensionTotals = Field(default_factory=StoredDimensionTotals)
    uniqueness: StoredDimensionTotals = Field(default_factory=StoredDimensionTotals)
    validity: StoredDimensionTotals = Field(default_factory=StoredDimensionTotals)
    overall: StoredDimensionTotals = Field(default_factory=StoredDimensionTotals)


class StoredEntity(AtlasModel):
    """One document of the entity index; ``write_id`` names the write that last wrote it (DD-046)."""

    guid: str
    type_name: str
    super_type_names: list[str] = Field(default_factory=list)
    state: EntityStatus = EntityStatus.ACTIVE
    create_time: int = 0
    update_time: int = 0
    created_by: str | None = None
    updated_by: str | None = None
    version: int = 0
    is_incomplete: bool = False
    is_proxy: bool | None = None
    provenance_type: int = 0
    home_id: str | None = None
    labels: list[str] | None = None
    custom_attributes: dict[str, str] | None = None
    attributes: dict[str, Any] = Field(default_factory=dict)
    references: list[str] | None = None
    relationship_guids: list[str] | None = None
    classification_guids: list[str] | None = None
    pending_tasks: list[str] | None = None
    search: dict[str, Any] | None = None
    """The search fields, written by the store (DD-088)."""
    write_id: str | None = None
    embedding: StoredEmbedding | None = None
    """The embedding of the entity's text, kept only while that text is unchanged (VEC-05, DD-435)."""
    app_search: StoredAppSearch | None = None
    """The entity's App Search document, marked stale once its own fields change (ASD-03, ASU-01, DD-518)."""
    quality_result: StoredQualityResult | None = None
    """A score entity's quality result, derived each round (ASQ-02, DD-528)."""
    quality_totals: StoredQualityTotals | None = None
    """The score totals of the entity's App Search document, derived each round (ASQ-04, DD-529)."""
    governed: bool | None = None
    """Whether the entity has governance verdicts, until a round takes them away (ASG-06, DD-535)."""

    @classmethod
    def of(cls, entity: AtlasEntity, entity_type: EntityType, *, guid: str, now: int, user: str | None) -> Self:
        """A new entity as stored (``createVertexWithGuid``): ``ACTIVE``, both times ``now``, ``version`` its own.

        Attributes the type does not have are left out; the others are stored under their qualified names.
        """
        return cls(
            guid=guid,
            type_name=str(entity_type.type_name),
            super_type_names=list(entity_type.all_super_types),
            create_time=now,
            update_time=now,
            created_by=user,
            updated_by=user,
            version=entity.version or 0,
            is_incomplete=bool(entity.is_incomplete),
            is_proxy=entity.is_proxy,
            provenance_type=entity.provenance_type or 0,
            home_id=entity.home_id,
            labels=entity.labels,
            custom_attributes=entity.custom_attributes,
            attributes=stored_attributes(entity.attributes or {}, entity_type),
        )

    def touched(self, *, now: int, user: str | None) -> Self:
        """This entity, changed at ``now`` by ``user`` (``updateModificationMetadata``)."""
        return self.model_copy(update={"update_time": now, "updated_by": user})

    def listing(self, relationship_guid: str) -> Self:
        """This entity listing relationship ``relationship_guid`` as one it is an end of (DD-061)."""
        guids = list(self.relationship_guids or [])
        if relationship_guid not in guids:
            guids.append(relationship_guid)
        return self.model_copy(update={"relationship_guids": guids})

    def unlisting(self, relationship_guids: set[str]) -> Self:
        """This entity no longer listing these relationships (DD-061)."""
        guids = [guid for guid in self.relationship_guids or [] if guid not in relationship_guids]
        return self.model_copy(update={"relationship_guids": guids or None})

    def unique_keys(self, entity_type: EntityType) -> list[UniqueKey]:
        """The unique values this entity holds: those of its unique attributes with a value, while ``ACTIVE``."""
        if self.state is not EntityStatus.ACTIVE:
            return []
        keys = []
        for attribute in entity_type.unique_attributes.values():
            value = self.attributes.get(attribute.qualified_name)
            if value is not None:
                keys.append(UniqueKey(self.type_name, attribute.qualified_name, value))
        return keys

    def reference_guids(self, entity_type: EntityType) -> list[str]:
        """The GUIDs this entity's references name, each once (EDL-10, DD-057).

        Its own object id attributes and the elements and values of its arrays and maps of object ids; not soft
        references, nor references in structs, which Atlas keeps as properties rather than edges.
        """
        guids: dict[str, None] = {}
        for attribute in entity_type.all_attributes.values():
            value = self.attributes.get(attribute.qualified_name)
            if value is None or attribute.attribute_def.is_soft_referenced():
                continue
            type_ = attribute.attribute_type
            if type_.category is TypeCategory.OBJECT_ID_TYPE:
                guids[str(value)] = None
            elif isinstance(type_, ArrayType | MapType):
                guids.update((str(item), None) for item in _reference_items(type_, value))
        return list(guids)

    def to_entity(self, entity_type: EntityType) -> AtlasEntity:
        """The entity with its system properties and the stored attribute values by attribute name (ERD-03).

        ``labels`` is a list even when empty, as Java's ``getLabels`` returns a set; ``EntityRetriever`` reads the
        attribute values as Atlas answers them.
        """
        attributes = {
            name: self.attributes[attribute.qualified_name]
            for name, attribute in entity_type.all_attributes.items()
            if attribute.qualified_name in self.attributes
        }
        return AtlasEntity(
            guid=self.guid,
            type_name=self.type_name,
            status=self.state,
            create_time=_EPOCH + self.create_time * _MILLISECOND,
            update_time=_EPOCH + self.update_time * _MILLISECOND,
            created_by=self.created_by,
            updated_by=self.updated_by,
            version=self.version,
            is_incomplete=self.is_incomplete,
            is_proxy=self.is_proxy,
            provenance_type=self.provenance_type,
            home_id=self.home_id,
            labels=self.labels or [],
            custom_attributes=self.custom_attributes,
            attributes=attributes,
            pending_tasks=self.pending_tasks,
        )


def _reference_items(type_: ArrayType | MapType, value: object) -> list[object]:
    """The object ids held in an array or map value, empty when it holds none (EDL-10, DD-057)."""
    element = resolved(type_.element_type if isinstance(type_, ArrayType) else type_.value_type)
    if element.category is not TypeCategory.OBJECT_ID_TYPE:
        return []
    if isinstance(value, dict):
        items = value.values()
    elif isinstance(value, list):
        items = value
    else:
        items = []
    return [item for item in items if item is not None]


def stored_attributes(attributes: dict[str, Any], entity_type: EntityType) -> dict[str, Any]:
    """Attribute values keyed by qualified name; names the type does not have are left out (DD-043)."""
    stored: dict[str, Any] = {}
    for name, value in attributes.items():
        attribute = entity_type.all_attributes.get(name)
        if attribute is not None:
            stored[attribute.qualified_name] = value
    return stored
