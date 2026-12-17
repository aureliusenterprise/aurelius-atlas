"""The type registry and its transient copy (``AtlasTypeRegistry``, TRG-01 to TRG-09, DD-024).

Readers use a ``TypeRegistry``. Writers take a ``TransientTypeRegistry`` from ``lock_for_update``, change it,
and release it with or without committing; until the commit, readers see the registry as it was.
"""

import threading
from collections import deque
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from typing import Self

from aurelius_atlas_model.errors import AtlasError, AtlasErrorCode
from aurelius_atlas_model.typedef import (
    ATTR_OPTION_APPLICABLE_ENTITY_TYPES,
    AtlasBaseTypeDef,
    AtlasBusinessMetadataDef,
    AtlasClassificationDef,
    AtlasEntityDef,
    AtlasRelationshipDef,
    AtlasStructDef,
    AtlasTypesDef,
    TypeCategory,
)

from aurelius_atlas_typesystem.array_type import ArrayType
from aurelius_atlas_typesystem.atlas_type import AtlasType
from aurelius_atlas_typesystem.builtin import PRIMITIVE_TYPES, ObjectIdType
from aurelius_atlas_typesystem.enum_type import EnumType
from aurelius_atlas_typesystem.map_type import MapType
from aurelius_atlas_typesystem.types import (
    CLASSIFICATION_ROOT,
    ENTITY_ROOT,
    BusinessMetadataType,
    ClassificationType,
    EntityType,
    RelationshipType,
    StructType,
    type_of,
)
from aurelius_atlas_typesystem.values import parse_json

DEFAULT_LOCK_TIMEOUT_SECONDS = 15.0
"""Atlas's ``atlas.server.type.update.lock.max.wait.time.seconds`` default."""

_KINDS = (
    TypeCategory.ENUM,
    TypeCategory.STRUCT,
    TypeCategory.CLASSIFICATION,
    TypeCategory.ENTITY,
    TypeCategory.RELATIONSHIP,
    TypeCategory.BUSINESS_METADATA,
)
"""The categories of definitions, in the order Atlas walks them."""


class _Definitions:
    """Every definition and type, by name and GUID (``TypeCache`` and ``TypeDefCache``)."""

    def __init__(self) -> None:
        self.types_by_name: dict[str, AtlasType] = {str(type_().type_name): type_() for type_ in PRIMITIVE_TYPES}
        self.types_by_name[ObjectIdType().type_name or ""] = ObjectIdType()
        self.types_by_guid: dict[str, AtlasType] = {}
        self.service_types: set[str] = {"atlas_core"}
        self.defs_by_name: dict[TypeCategory, dict[str, AtlasBaseTypeDef]] = {kind: {} for kind in _KINDS}
        self.defs_by_guid: dict[TypeCategory, dict[str, AtlasBaseTypeDef]] = {kind: {} for kind in _KINDS}
        self.kind_types: dict[TypeCategory, dict[str, AtlasType]] = {kind: {} for kind in _KINDS}

    def add(self, typedef: AtlasBaseTypeDef) -> None:
        kind = typedef.category
        type_ = type_of(typedef)
        if typedef.guid:
            self.defs_by_guid[kind][typedef.guid] = typedef
            self.types_by_guid[typedef.guid] = type_
        if typedef.name:
            self.defs_by_name[kind][typedef.name] = typedef
            self.kind_types[kind][typedef.name] = type_
            self.types_by_name[typedef.name] = type_
        if type_.service_type:
            self.service_types.add(type_.service_type)

    def remove_by_name(self, kind: TypeCategory, name: str | None) -> None:
        if name is None:
            return
        typedef = self.defs_by_name[kind].pop(name, None)
        self.kind_types[kind].pop(name, None)
        self.types_by_name.pop(name, None)
        if typedef is not None and typedef.guid is not None:
            self.defs_by_guid[kind].pop(typedef.guid, None)
            self.types_by_guid.pop(typedef.guid, None)

    def remove_by_guid(self, kind: TypeCategory, guid: str) -> None:
        typedef = self.defs_by_guid[kind].pop(guid, None)
        self.types_by_guid.pop(guid, None)
        if typedef is not None and typedef.name is not None:
            self.defs_by_name[kind].pop(typedef.name, None)
            self.kind_types[kind].pop(typedef.name, None)
            self.types_by_name.pop(typedef.name, None)

    def typedef_by_name(self, name: str | None) -> AtlasBaseTypeDef | None:
        return next((defs[name] for defs in self.defs_by_name.values() if name in defs), None)

    def typedef_by_guid(self, guid: str | None) -> AtlasBaseTypeDef | None:
        return next((defs[guid] for defs in self.defs_by_guid.values() if guid in defs), None)


class TypeRegistry:
    """The resolved types of the server (``AtlasTypeRegistry``)."""

    def __init__(self, lock_timeout: float = DEFAULT_LOCK_TIMEOUT_SECONDS) -> None:
        self._data = _Definitions()
        self._lock = threading.RLock()
        self._lock_timeout = lock_timeout
        self._under_update: TransientTypeRegistry | None = None
        self._holds = 0
        ENTITY_ROOT._resolve_references(self)  # noqa: SLF001 - every registry resolves the root types; as Java's does
        CLASSIFICATION_ROOT._resolve_references(self)  # noqa: SLF001

    def is_registered(self, type_name: str | None) -> bool:
        """Whether ``type_name`` is a registered type; built array and map names are not (TRG-04)."""
        return type_name in self._data.types_by_name

    def get_type(self, type_name: str | None) -> AtlasType:
        """The type named ``type_name``, building ``array<T>`` and ``map<K,V>`` types on demand (TRG-02, TRG-03).

        Raises:
            AtlasError: ``TYPE_NAME_NOT_FOUND`` when the name, or an element, key or value name, is unknown.
        """
        if type_name is not None and (registered := self._data.types_by_name.get(type_name)) is not None:
            return registered
        built: AtlasType
        if type_name is not None and type_name.startswith("array<") and type_name.endswith(">"):
            built = ArrayType(type_name.removeprefix("array<").removesuffix(">"))
        elif type_name is not None and type_name.startswith("map<") and type_name.endswith(">"):
            key, _, value = type_name.removeprefix("map<").removesuffix(">").partition(",")
            built = MapType(key, value)
        else:
            raise AtlasError(AtlasErrorCode.TYPE_NAME_NOT_FOUND, type_name)
        built._resolve_references(self)  # noqa: SLF001 - a type resolves against its registry
        return built

    def get_type_by_guid(self, guid: str | None) -> AtlasType:
        """The type whose definition has ``guid`` (TRG-03).

        Raises:
            AtlasError: ``TYPE_GUID_NOT_FOUND`` when no definition has it.
        """
        type_ = None if guid is None else self._data.types_by_guid.get(guid)
        if type_ is None:
            raise AtlasError(AtlasErrorCode.TYPE_GUID_NOT_FOUND, guid)
        return type_

    def all_type_names(self) -> list[str]:
        """Every registered type name, built-in ones included (TRG-04)."""
        return list(self._data.types_by_name)

    def all_types(self) -> list[AtlasType]:
        """Every registered type (TRG-04)."""
        return list(self._data.types_by_name.values())

    def all_service_types(self) -> set[str]:
        """The service types of every registered type (TRG-04)."""
        return set(self._data.service_types)

    def typedef_by_name(self, name: str | None) -> AtlasBaseTypeDef | None:
        """The definition named ``name``, of any kind (TRG-04)."""
        return self._data.typedef_by_name(name)

    def typedef_by_guid(self, guid: str | None) -> AtlasBaseTypeDef | None:
        """The definition with ``guid``, of any kind (TRG-04)."""
        return self._data.typedef_by_guid(guid)

    def typedefs(self, kind: TypeCategory) -> list[AtlasBaseTypeDef]:
        """The definitions of one kind, such as every ``ENTITY`` definition (TRG-04)."""
        return list(self._data.defs_by_name[kind].values())

    def typedef_names(self, kind: TypeCategory) -> list[str]:
        """The names of the definitions of one kind (TRG-04)."""
        return list(self._data.defs_by_name[kind])

    def types(self, kind: TypeCategory) -> list[AtlasType]:
        """The types of one kind (TRG-04)."""
        return list(self._data.kind_types[kind].values())

    def enum_type(self, name: str | None) -> EnumType | None:
        """The enum type named ``name``, or None (TRG-04)."""
        return _of_kind(self._kind_type(TypeCategory.ENUM, name), EnumType)

    def struct_type(self, name: str | None) -> StructType | None:
        """The struct type named ``name``, or None (TRG-04)."""
        return _of_kind(self._kind_type(TypeCategory.STRUCT, name), StructType)

    def classification_type(self, name: str | None) -> ClassificationType | None:
        """The classification type named ``name``, or None (TRG-04)."""
        return _of_kind(self._kind_type(TypeCategory.CLASSIFICATION, name), ClassificationType)

    def entity_type(self, name: str | None) -> EntityType | None:
        """The entity type named ``name``, or None (TRG-04)."""
        return _of_kind(self._kind_type(TypeCategory.ENTITY, name), EntityType)

    def relationship_type(self, name: str | None) -> RelationshipType | None:
        """The relationship type named ``name``, or None (TRG-04)."""
        return _of_kind(self._kind_type(TypeCategory.RELATIONSHIP, name), RelationshipType)

    def business_metadata_type(self, name: str | None) -> BusinessMetadataType | None:
        """The business metadata type named ``name``, or None (TRG-04)."""
        return _of_kind(self._kind_type(TypeCategory.BUSINESS_METADATA, name), BusinessMetadataType)

    def _kind_type(self, kind: TypeCategory, name: str | None) -> AtlasType | None:
        return None if name is None else self._data.kind_types[kind].get(name)

    def lock_for_update(self, timeout: float | None = None) -> TransientTypeRegistry:
        """Take the update lock and a transient copy of this registry to change (TRG-05).

        The lock is re-entrant: a thread that holds it gets the same copy again.

        Raises:
            AtlasError: ``FAILED_TO_OBTAIN_TYPE_UPDATE_LOCK`` when the lock is not free within the timeout.
        """
        if not self._lock.acquire(timeout=self._lock_timeout if timeout is None else timeout):
            raise AtlasError(AtlasErrorCode.FAILED_TO_OBTAIN_TYPE_UPDATE_LOCK)
        self._holds += 1
        if self._under_update is None:
            self._under_update = TransientTypeRegistry.copy_of(self)
        return self._under_update

    def release(self, transient: TransientTypeRegistry, *, commit: bool) -> None:
        """Release the update lock; on the last release, make the copy's types the registry's when ``commit``.

        A copy that is not the one handed out is not committed (TRG-05).
        """
        try:
            if self._holds == 1:
                if commit and transient is self._under_update:
                    self._data = transient._data  # noqa: SLF001 - the copy hands its types over
                self._under_update = None
            self._holds -= 1
        finally:
            self._lock.release()

    @contextmanager
    def update(self, timeout: float | None = None) -> Iterator[TransientTypeRegistry]:
        """Change the registry: commit when the block ends normally, discard when it raises (TRG-05, TRG-09)."""
        transient = self.lock_for_update(timeout)
        committed = False
        try:
            yield transient
            committed = True
        finally:
            self.release(transient, commit=committed)


def _of_kind[T: AtlasType](type_: AtlasType | None, kind: type[T]) -> T | None:
    return type_ if isinstance(type_, kind) else None


def _add_type_name(into: set[str], type_name: str | None) -> None:
    """Add every type name held in ``type_name``, descending into ``array<T>`` and ``map<K,V>`` (TRG-09)."""
    if type_name is None:
        return
    if type_name.startswith("array<") and type_name.endswith(">"):
        _add_type_name(into, type_name.removeprefix("array<").removesuffix(">"))
    elif type_name.startswith("map<") and type_name.endswith(">"):
        key, _, value = type_name.removeprefix("map<").removesuffix(">").partition(",")
        _add_type_name(into, key)
        _add_type_name(into, value)
    elif type_name.strip():
        into.add(type_name)


def _applicable_entity_names(typedef: AtlasBaseTypeDef) -> set[str]:
    """The entity types named by the ``applicableEntityTypes`` option of ``typedef``'s attributes (THY-12)."""
    if not isinstance(typedef, AtlasStructDef):
        return set()
    names: set[str] = set()
    for attribute in typedef.attribute_defs:
        option = attribute.get_option(ATTR_OPTION_APPLICABLE_ENTITY_TYPES)
        held = None if option is None else parse_json(option)
        if isinstance(held, list):
            names.update(str(item) for item in held)
    return names


def _names_resolved_with(typedef: AtlasBaseTypeDef) -> set[str]:
    """The type names whose resolution reads from, or writes into, ``typedef``'s type (TRG-09).

    These are the types that have to be resolved in the same pass as ``typedef``'s: a hierarchy type is built
    from its super types and fills their sub type lists, a relationship type adds an attribute to each of its
    ends, and a business metadata type adds its attributes to the entity types they apply to. A classification
    type names the entity types it may be applied to and expands them to their sub types.
    """
    names: set[str] = set()
    if isinstance(typedef, AtlasEntityDef | AtlasClassificationDef):
        names.update(name for name in typedef.super_types if name.strip())
    if isinstance(typedef, AtlasClassificationDef):
        names.update(name for name in typedef.entity_types if name.strip())
    if isinstance(typedef, AtlasRelationshipDef):
        names.update(end.type for end in (typedef.end_def1, typedef.end_def2) if end is not None and end.type)
    if isinstance(typedef, AtlasBusinessMetadataDef):
        names.update(_applicable_entity_names(typedef))
    return names


def _names_mentioned_by(typedef: AtlasBaseTypeDef) -> set[str]:
    """Every type name ``typedef``'s definition holds (TRG-09).

    The fields a resolution writes back — sub types, relationship attributes and business attributes — are left
    out: they name only types that already name this one, so they name no type the definition itself does not.
    """
    names = _names_resolved_with(typedef)
    if isinstance(typedef, AtlasStructDef):
        for attribute in typedef.attribute_defs:
            _add_type_name(names, attribute.type_name)
    return names


def _names_affected_by_change(definitions: Iterable[AtlasBaseTypeDef], changed: Iterable[str]) -> set[str]:
    """The type names a change to the types named by ``changed`` can have affected (TRG-09).

    A type is affected when a changed type is one it refers to, since its reference may now name a type that is
    gone or was rebuilt. A type is affected too when its resolution reads from or writes into an affected type:
    a super type, a relationship end, or an entity type a business metadata attribute applies to. A type left out
    of a pass that writes into it keeps an entry no one will rebuild, and one left out of a pass that rebuilds it
    would read an entry only half rebuilt, so those go both ways, followed to a fixed point. A type that merely
    refers to another, by an attribute's type name, needs re-resolving only when the type it refers to changed:
    referring to an unaffected type is enough, as that type keeps the object it resolved to.
    """
    referrers: dict[str, set[str]] = {}
    tied: dict[str, set[str]] = {}
    for typedef in definitions:
        name = typedef.name
        if name is None or not name.strip():
            continue
        for referred in _names_mentioned_by(typedef):
            referrers.setdefault(referred, set()).add(str(name))
        for other in _names_resolved_with(typedef):
            tied.setdefault(other, set()).add(str(name))
            tied.setdefault(str(name), set()).add(other)
    names = set(changed)
    for referred in tuple(names):
        names.update(referrers.get(referred, ()))
    to_visit = deque(names)
    while to_visit:
        for other in tied.get(to_visit.popleft(), ()):
            if other not in names:
                names.add(other)
                to_visit.append(other)
    return names


type _TypedefLists = Iterable[Iterable[AtlasBaseTypeDef] | None]


def _lists_of(types_def: AtlasTypesDef) -> _TypedefLists:
    return (
        types_def.enum_defs,
        types_def.struct_defs,
        types_def.classification_defs,
        types_def.entity_defs,
        types_def.relationship_defs,
        types_def.business_metadata_defs,
    )


class TransientTypeRegistry(TypeRegistry):
    """A copy of a registry that changes and resolves before it is committed (``AtlasTransientTypeRegistry``)."""

    def __init__(self) -> None:
        super().__init__()
        self.added: list[AtlasBaseTypeDef] = []
        self.updated: list[AtlasBaseTypeDef] = []
        self.deleted: list[AtlasBaseTypeDef] = []
        self._pending: set[str] | None = None
        """The names changed since the last resolution; None until the copy has resolved once, so it resolves all."""

    @classmethod
    def copy_of(cls, registry: TypeRegistry) -> Self:
        """A copy holding the registry's definitions as new, unresolved types (TRG-05)."""
        transient = cls()
        for kind in _KINDS:
            for typedef in registry.typedefs(kind):
                transient._data.add(typedef)
        return transient

    def clear(self) -> None:
        """Drop every definition, keeping the built-in types (``AtlasTransientTypeRegistry.clear``)."""
        self._data = _Definitions()
        self._pending = None

    def add_type(self, typedef: AtlasBaseTypeDef | None) -> None:
        """Add a definition, then resolve every type (TRG-06, TRG-09)."""
        if typedef is not None:
            self._add(typedef)
        self._resolve()

    def add_types(self, typedefs: Iterable[AtlasBaseTypeDef] | AtlasTypesDef | None) -> None:
        """Add definitions, then resolve every type (TRG-06, TRG-09)."""
        for typedef in self._flatten(typedefs):
            self._add(typedef)
        self._resolve()

    def update_type(self, typedef: AtlasBaseTypeDef | None) -> None:
        """Replace the definition with ``typedef``'s GUID, else its name, then resolve (TRG-07, TRG-09)."""
        if typedef is not None:
            self._update(typedef)
        self._resolve()

    def update_type_by_guid(self, guid: str | None, typedef: AtlasBaseTypeDef | None) -> None:
        """Replace the definition with ``guid`` by ``typedef``, then resolve (TRG-07, TRG-09)."""
        if guid is not None and typedef is not None:
            self._replace_by_guid(guid, typedef)
        self._resolve()

    def update_type_by_name(self, name: str | None, typedef: AtlasBaseTypeDef | None) -> None:
        """Replace the definition named ``name`` by ``typedef``, then resolve (TRG-07, TRG-09)."""
        if name is not None and typedef is not None:
            self._replace_by_name(name, typedef)
        self._resolve()

    def update_types(self, typedefs: Iterable[AtlasBaseTypeDef] | AtlasTypesDef | None) -> None:
        """Replace each definition by GUID, else by name, then resolve (TRG-07, TRG-09)."""
        for typedef in self._flatten(typedefs):
            self._update(typedef)
        self._resolve()

    def update_types_without_resolving(self, typedefs: Iterable[AtlasBaseTypeDef] | AtlasTypesDef | None) -> None:
        """Replace each definition by GUID, else by name, and leave resolving to the next change (MDL-03).

        ``updateTypesWithNoRefResolve``: ``createUpdateTypesDef`` replaces the updated definitions first, so
        that the definitions it then creates resolve against them.
        """
        for typedef in self._flatten(typedefs):
            self._update(typedef)

    def remove_types(self, types_def: AtlasTypesDef | None) -> None:
        """Remove each definition by its GUID when it has one, else by its name, then resolve (TRG-08, TRG-09)."""
        if types_def is not None and not types_def.is_empty():
            for typedef in self._flatten(types_def):
                removed = self._data.typedef_by_guid(typedef.guid) if typedef.guid else None
                if removed is None:
                    removed = self._data.typedef_by_name(typedef.name)
                if typedef.guid:
                    self._data.remove_by_guid(typedef.category, typedef.guid)
                else:
                    self._data.remove_by_name(typedef.category, typedef.name)
                self._mark_changed(removed, typedef)
                self.deleted.append(typedef)
        self._resolve()

    def remove_type_by_guid(self, guid: str | None) -> None:
        """Remove the definition with ``guid``, then resolve (TRG-08, TRG-09)."""
        typedef = self.typedef_by_guid(guid)
        if typedef is not None and guid is not None:
            self._data.remove_by_guid(typedef.category, guid)
            self._mark_changed(typedef)
        self._resolve()
        if typedef is not None:
            self.deleted.append(typedef)

    def remove_type_by_name(self, name: str | None) -> None:
        """Remove the definition named ``name``, then resolve (TRG-08, TRG-09)."""
        typedef = self.typedef_by_name(name)
        if typedef is not None:
            self._data.remove_by_name(typedef.category, name)
            self._mark_changed(typedef)
        self._resolve()
        if typedef is not None:
            self.deleted.append(typedef)

    def _add(self, typedef: AtlasBaseTypeDef) -> None:
        self._data.add(typedef)
        self._mark_changed(typedef)
        self.added.append(typedef)

    def _update(self, typedef: AtlasBaseTypeDef) -> None:
        if typedef.guid and typedef.guid.strip():
            self._replace_by_guid(typedef.guid, typedef)
        elif typedef.name and typedef.name.strip():
            self._replace_by_name(typedef.name, typedef)

    def _replace_by_guid(self, guid: str, typedef: AtlasBaseTypeDef) -> None:
        replaced = self._data.typedef_by_guid(guid)
        self._data.remove_by_guid(typedef.category, guid)
        self._data.add(typedef)
        self._mark_changed(replaced, typedef)
        self.updated.append(typedef)

    def _replace_by_name(self, name: str, typedef: AtlasBaseTypeDef) -> None:
        replaced = self._data.typedef_by_name(name)
        self._data.remove_by_name(typedef.category, name)
        self._data.add(typedef)
        self._mark_changed(replaced, typedef)
        self.updated.append(typedef)

    @staticmethod
    def _flatten(typedefs: Iterable[AtlasBaseTypeDef] | AtlasTypesDef | None) -> list[AtlasBaseTypeDef]:
        if typedefs is None:
            return []
        if isinstance(typedefs, AtlasTypesDef):
            return [typedef for typedef_list in _lists_of(typedefs) for typedef in typedef_list or ()]
        return list(typedefs)

    def _mark_changed(self, *typedefs: AtlasBaseTypeDef | None) -> None:
        """Note that ``typedefs`` changed, so that the next resolution covers them and what they affect (TRG-09).

        Nothing is noted before a copy's first resolution: a copy starts out entirely unresolved, so that
        resolution has to cover every type.
        """
        if self._pending is None:
            return
        for typedef in typedefs:
            if typedef is not None:
                if typedef.name:
                    self._pending.add(str(typedef.name))
                # a definition that stops naming a type it used to fill in leaves the entry it made there
                self._pending.update(_names_resolved_with(typedef))

    def _resolve(self) -> None:
        """Resolve every type when the copy has not yet done so, else only those a change can have affected.

        Raises:
            AtlasError: whatever a type raises while resolving; nothing is committed by a failed change.
        """
        pending = self._pending
        types = list(self._data.types_by_name.values()) if pending is None else self._types_affected_by(pending)
        for type_ in types:
            type_._resolve_references(self)  # noqa: SLF001 - the registry drives resolution
        for type_ in types:
            type_._resolve_references_phase2(self)  # noqa: SLF001
        for type_ in types:
            type_._resolve_references_phase3(self)  # noqa: SLF001
        self._pending = set()

    def _types_affected_by(self, changed: Iterable[str]) -> list[AtlasType]:
        """The types of the definitions affected by a change to the types named by ``changed``, in registry order."""
        names = _names_affected_by_change(self._all_typedefs(), changed)
        return [type_ for name, type_ in self._data.types_by_name.items() if name in names]

    def _all_typedefs(self) -> list[AtlasBaseTypeDef]:
        return [typedef for kind in _KINDS for typedef in self._data.defs_by_name[kind].values()]
