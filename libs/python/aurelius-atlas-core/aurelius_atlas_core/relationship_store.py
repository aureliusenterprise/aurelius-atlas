"""``RelationshipStore``: relationship instances as ``AtlasRelationshipStoreV2`` keeps them (REL-04 to REL-08).

A relationship is a document of its own, and both its ends list its GUID (DD-061); creating, changing and deleting
one writes those documents together, all or nothing (DD-062), and runs again once after a lost race (DD-052).
"""

from collections.abc import Awaitable, Callable
from typing import Any

from aurelius_atlas_model import codec
from aurelius_atlas_model.errors import AtlasError, AtlasErrorCode, java_string
from aurelius_atlas_model.instance import (
    AtlasEntityHeader,
    AtlasObjectId,
    AtlasRelationship,
    AtlasRelationshipWithExtInfo,
    EntityMutationResponse,
    EntityOperation,
    EntityStatus,
    RelationshipStatus,
)
from aurelius_atlas_model.typedef import PropagateTags
from aurelius_atlas_typesystem.builtin.object_id_type import is_assigned_guid
from aurelius_atlas_typesystem.entity_type import EntityType
from aurelius_atlas_typesystem.registry import TypeRegistry
from aurelius_atlas_typesystem.relationship_type import RelationshipType

from aurelius_atlas_core.authorization import ALLOW_ALL, AtlasPrivilege, Authorizer
from aurelius_atlas_core.delete_type import DeleteType
from aurelius_atlas_core.entity_change_notifier import EntityChangeNotifier
from aurelius_atlas_core.entity_documents import VersionedEntity, VersionedRelationship
from aurelius_atlas_core.entity_retriever import EntityRetriever
from aurelius_atlas_core.entity_store import (
    RelationshipChange,
    TaskChange,
    WriteStore,
)
from aurelius_atlas_core.retry import failed_write, internal_error, retry_race
from aurelius_atlas_core.stored_entity import StoredEntity
from aurelius_atlas_core.stored_relationship import StoredRelationship
from aurelius_atlas_core.tag_propagation import Deferral, TagPropagation

ATTEMPTS = 2
"""A request that loses a race is run once more (DD-052)."""

UNKNOWN_TYPE = "unknown relationship type'{name}'"
EMPTY_GUID = " empty/null guid"
NO_SELF_REFERENCE = "noSelfReference"
"""A relationship type option: ``true`` refuses a relationship whose two ends are one entity (EUS-03, DD-998)."""
SELF_REFERENCE = "{name}: an entity cannot be related to itself ({guid})"

_SWAPPED = {PropagateTags.ONE_TO_TWO: PropagateTags.TWO_TO_ONE, PropagateTags.TWO_TO_ONE: PropagateTags.ONE_TO_TWO}


class RelationshipStore:
    """Relationships between entities of ``store``, written as ``user``; ``delete_type`` is the default (EDL-04).

    ``tasks`` defers propagation to tasks (TSK-02); ``notifier`` is told the propagations each change made (CAU-05);
    ``authorizer`` checks each relationship added, updated or removed (AUZ-09).
    """

    def __init__(  # noqa: PLR0913 - the request's options; each a keyword
        self,
        store: WriteStore,
        *,
        user: str | None = None,
        delete_type: DeleteType = DeleteType.SOFT,
        tasks: bool = False,
        notifier: EntityChangeNotifier | None = None,
        authorizer: Authorizer = ALLOW_ALL,
        relationship_updates: bool = False,
    ) -> None:
        self._store = store
        self._user = user
        self._authorizer = authorizer
        self._delete_type = DeleteType.SOFT if delete_type is DeleteType.DEFAULT else delete_type
        self._tasks = tasks
        self._notifier = notifier
        self._relationship_updates = relationship_updates

    async def create(self, relationship: AtlasRelationship) -> AtlasRelationship:
        """``create``: a new relationship between two entities, unless one with its label joins them (REL-04, REL-05).

        Raises:
            AtlasError: ``INVALID_VALUE``, ``RELATIONSHIP_END_IS_NULL``, ``INVALID_RELATIONSHIP_END_TYPE``,
                ``INVALID_PROPAGATION_TYPE``, ``RELATIONSHIP_CRUD_INVALID_PARAMS``, ``RELATIONSHIP_ALREADY_EXISTS`` or
                ``UNAUTHORIZED_ACCESS``.
        """
        return await self._run(lambda: self._create(relationship.model_copy(deep=True)))

    async def update(self, relationship: AtlasRelationship) -> AtlasRelationship:
        """``update``: the given tag propagation and attributes; type and ends may not change (REL-07).

        Raises:
            AtlasError: ``RELATIONSHIP_GUID_NOT_FOUND``, ``RELATIONSHIP_UPDATE_TYPE_CHANGE_NOT_ALLOWED``,
                ``RELATIONSHIP_UPDATE_END_CHANGE_NOT_ALLOWED``, or what ``create`` checks.
        """
        return await self._run(lambda: self._update(relationship.model_copy(deep=True)))

    async def get_by_id(self, guid: str) -> AtlasRelationship:
        """``getById``: the relationship with ``guid``, in any state (REL-06).

        Raises:
            AtlasError: ``RELATIONSHIP_GUID_NOT_FOUND``.
        """
        return await self._answer((await self._found(guid)).relationship)

    async def get_ext_info_by_id(self, guid: str) -> AtlasRelationshipWithExtInfo:
        """``getExtInfoById``: the relationship and the headers of its ends (REL-06).

        Raises:
            AtlasError: ``RELATIONSHIP_GUID_NOT_FOUND``.
        """
        stored = (await self._found(guid)).relationship
        result = AtlasRelationshipWithExtInfo(relationship=await self._answer(stored))
        retriever = EntityRetriever(self._store)
        classified = [c.entity_guid for c in await TagPropagation(self._store).propagatable(stored) if c.entity_guid]
        for end in [*stored.ends(), *classified]:
            if not result.referred_entities_contains(end):
                result.add_referred_entity(end, await retriever.header(end, classifications=False))
        return result

    async def delete_by_id(self, guid: str, delete_type: DeleteType = DeleteType.DEFAULT) -> None:
        """``deleteById``: soft-delete the relationship, or remove it and drop it from its ends (REL-08).

        Raises:
            AtlasError: ``RELATIONSHIP_CRUD_INVALID_PARAMS`` for no GUID, ``RELATIONSHIP_GUID_NOT_FOUND``,
                ``RELATIONSHIP_ALREADY_DELETED``, ``UNAUTHORIZED_ACCESS``.
        """
        if not guid:
            raise AtlasError(AtlasErrorCode.RELATIONSHIP_CRUD_INVALID_PARAMS, EMPTY_GUID)
        hard = (self._delete_type if delete_type is DeleteType.DEFAULT else delete_type) is DeleteType.HARD

        async def delete() -> None:
            found = await self._found(guid)
            stored = found.relationship
            if stored.state is RelationshipStatus.DELETED:
                raise AtlasError(AtlasErrorCode.RELATIONSHIP_ALREADY_DELETED, guid)
            self._authorizer.verify_access(AtlasPrivilege.RELATIONSHIP_REMOVE)
            if not hard:
                deleted = stored.model_copy(
                    update={
                        "state": RelationshipStatus.DELETED,
                        "update_time": self._store.now(),
                        "updated_by": self._user,
                    }
                )
                await self._store.write([], [RelationshipChange(deleted, found.version)])
                await self._notify_ends(deleted)
                return
            ends = await self._store.get_many(list(stored.ends()))
            propagation = TagPropagation(
                self._store, entities={g: (end.entity.unlisting({guid}), end.version) for g, end in ends.items()}
            )
            await propagation.relationship_removed(stored)  # PRO-06
            await self._store.write(
                propagation.entity_changes(ends), [RelationshipChange(stored, found.version, remove=True)]
            )
            await self._notify_ends(stored.model_copy(update={"state": RelationshipStatus.DELETED}))
            await self._notify(propagation)

        await self._run(delete)

    async def _run[T](self, attempt: Callable[[], Awaitable[T]]) -> T:
        """Run once more after a lost race; a second loss or a failed write is ``INTERNAL_ERROR`` (DD-052)."""
        return await retry_race(failed_write(attempt), ATTEMPTS, lost_race=internal_error)

    async def _create(self, relationship: AtlasRelationship) -> AtlasRelationship:
        end1 = await self._end(relationship.end1)
        end2 = await self._end(relationship.end2)
        relationship_type = validate_relationship(
            self._store.registry,
            None if end1 is None else end1.entity,
            None if end2 is None else end2.entity,
            relationship,
        )
        if end1 is None or end2 is None:  # pragma: no cover - validate_relationship raises first
            raise AssertionError
        label = relationship_edge_label(relationship_type, end1.entity, end2.entity)
        listed = await self._store.get_relationships(end1.entity.relationship_guids or [])
        for found in listed.values():
            existing = found.relationship
            if (existing.end1_guid, existing.end2_guid, existing.label) == (end1.entity.guid, end2.entity.guid, label):
                raise AtlasError(
                    AtlasErrorCode.RELATIONSHIP_ALREADY_EXISTS,
                    relationship.type_name,
                    end1.entity.guid,
                    end2.entity.guid,
                )
        if not relationship_type.has_legacy_attribute_end:  # a legacy attribute's end is the entity's update
            self._authorizer.verify_access(AtlasPrivilege.RELATIONSHIP_ADD)
        given = relationship.guid
        stored = created_relationship(
            relationship_type,
            end1.entity,
            end2.entity,
            relationship,
            guid=given if given and is_assigned_guid(given) else self._store.new_guid(),
            now=self._store.now(),
            user=self._user,
        )
        ends = {end1.entity.guid: end1, end2.entity.guid: end2}
        propagation = TagPropagation(
            self._store,
            entities={guid: (end.entity.listing(stored.guid), end.version) for guid, end in ends.items()},
            deferral=self._deferral(),
        )
        stored = await propagation.handle_blocked(stored, relationship.blocked_propagated_classifications)
        await propagation.relationship_created(stored)  # PRO-04, TSK-02
        await self._store.write(propagation.entity_changes(ends), [RelationshipChange(stored)], [], _tasks(propagation))
        await self._notify_ends(stored)
        await self._notify(propagation)
        return await self._answer(stored)

    async def _update(self, relationship: AtlasRelationship) -> AtlasRelationship:
        guid = relationship.guid
        if not guid:
            raise AtlasError(AtlasErrorCode.RELATIONSHIP_GUID_NOT_FOUND, guid)
        found = await self._found(guid)
        stored = found.relationship
        if relationship.type_name and relationship.type_name.lower() != stored.type_name.lower():
            raise AtlasError(
                AtlasErrorCode.RELATIONSHIP_UPDATE_TYPE_CHANGE_NOT_ALLOWED,
                guid,
                stored.type_name,
                relationship.type_name,
            )
        for given, current in ((relationship.end1, stored.end1_guid), (relationship.end2, stored.end2_guid)):
            await self._check_end_unchanged(given, current, stored)
        ends = await self._store.get_many(list(stored.ends()))
        unnamed = not relationship.type_name
        if unnamed:
            relationship.type_name = stored.type_name
        end1, end2 = ends.get(stored.end1_guid), ends.get(stored.end2_guid)
        relationship_type = validate_relationship(
            self._store.registry,
            None if end1 is None else end1.entity,
            None if end2 is None else end2.entity,
            relationship,
        )
        if unnamed:
            relationship.type_name = None
        self._authorizer.verify_access(AtlasPrivilege.RELATIONSHIP_UPDATE)
        update: dict[str, Any] = {"attributes": _updated_attributes(relationship_type, relationship, stored)}
        if relationship.propagate_tags is not None:
            update["propagate_tags"] = relationship.propagate_tags  # DV-29: none given keeps the stored one
        deferral = self._deferral()
        propagation = TagPropagation(self._store, deferral=deferral)
        if deferral is None:
            changed = await propagation.relationship_updated(  # PRO-05
                stored, stored.model_copy(update=update), relationship.blocked_propagated_classifications
            )
        else:
            given = codec.dumps(relationship).decode()
            changed = propagation.defer_update(stored, stored.model_copy(update=update), given)  # TSK-02
        await self._store.write(
            propagation.entity_changes([]), [RelationshipChange(changed, found.version)], [], _tasks(propagation)
        )
        await self._notify_ends(changed)
        await self._notify(propagation)
        return await self._answer(changed)

    async def _notify_ends(self, relationship: StoredRelationship) -> None:
        """Notify both active ends once after a committed relationship write."""
        if not self._relationship_updates or self._notifier is None:
            return
        found = await self._store.get_many(list(relationship.ends()))
        entities = await EntityRetriever(self._store).entities_with_ext_info(
            [guid for guid in relationship.ends() if guid in found and found[guid].entity.state is EntityStatus.ACTIVE]
        )
        response = EntityMutationResponse()
        for entity in entities.entities or []:
            response.add_entity(
                EntityOperation.UPDATE,
                AtlasEntityHeader(guid=entity.guid, type_name=entity.type_name, status=entity.status),
            )
        await self._notifier.on_entities_mutated(
            response,
            user=self._user,
            relationships=[relationship],
        )

    async def _notify(self, propagation: TagPropagation) -> None:
        """``sendNotifications``' ``notifyPropagatedEntities``, once the change is written (CAU-05)."""
        if self._notifier is not None:
            await self._notifier.notify_propagated_entities(propagation.added, propagation.removed, user=self._user)

    def _deferral(self) -> Deferral | None:
        """Tasks for propagation, recorded by the store's user now, when they are enabled (TSK-02, TSK-08)."""
        return Deferral(self._user, self._store.now(), self._store.new_guid) if self._tasks else None

    async def _check_end_unchanged(self, given: AtlasObjectId | None, current: str, stored: StoredRelationship) -> None:
        """An end may not change; one given by unique attributes alone always fails, as Atlas compares GUIDs."""
        if given is None:
            return
        updated = given.guid
        if updated is None:
            found = await self._end(given)
            updated = None if found is None else found.entity.guid
        if updated is not None and (given.guid or "").lower() != current.lower():
            raise AtlasError(
                AtlasErrorCode.RELATIONSHIP_UPDATE_END_CHANGE_NOT_ALLOWED,
                stored.type_name,
                stored.guid,
                current,
                given.guid,
            )

    async def _end(self, end: AtlasObjectId | None) -> VersionedEntity | None:
        """``getVertexFromEndPoint``: by GUID in any state, else the ``ACTIVE`` holder of the unique values."""
        if end is None:
            return None
        if end.guid:
            return await self._store.get(end.guid)
        entity_type = self._store.registry.entity_type(end.type_name) if end.type_name else None
        if entity_type is None or not end.unique_attributes:
            return None
        return await self._store.find_by_unique_attributes(entity_type, end.unique_attributes)

    async def _found(self, guid: str) -> VersionedRelationship:
        found = (await self._store.get_relationships([guid])).get(guid)
        if found is None:
            raise AtlasError(AtlasErrorCode.RELATIONSHIP_GUID_NOT_FOUND, guid)
        return found

    async def _answer(self, stored: StoredRelationship) -> AtlasRelationship:
        """``mapEdgeToAtlasRelationship``: the ends as object ids with their unique values (REL-06)."""
        ends = await self._store.get_many(list(stored.ends()))
        retriever = EntityRetriever(self._store)
        object_ids = []
        for guid in stored.ends():
            found = ends.get(guid)
            object_id = None if found is None else await retriever.object_id_of(found.entity)
            object_ids.append(object_id or AtlasObjectId(guid=guid))
        relationship_type = self._store.registry.relationship_type(stored.type_name)
        names = [] if relationship_type is None else [str(name) for name in relationship_type.all_attributes]
        answer = stored.to_relationship(object_ids[0], object_ids[1], names)
        propagated, blocked = [], []
        for classification in {c.guid: c for c in await TagPropagation(self._store).propagatable(stored)}.values():
            read = await retriever.classification_of(classification)
            (blocked if classification.guid in (stored.blocked_classification_guids or []) else propagated).append(read)
        answer.propagated_classifications, answer.blocked_propagated_classifications = propagated, blocked  # PRO-09
        return answer


def _tasks(propagation: TagPropagation) -> list[TaskChange]:
    return [TaskChange(task) for task in propagation.tasks()]


def validate_relationship(
    registry: TypeRegistry, end1: StoredEntity | None, end2: StoredEntity | None, relationship: AtlasRelationship
) -> RelationshipType:
    """``validateRelationship``: type, ends, end types, tag propagation, then the type's value checks (REL-04).

    A type with the option ``noSelfReference`` refuses one entity on both ends, after the end types (EUS-03).

    Normalises the relationship's attribute values and answers its type.

    Raises:
        AtlasError: ``INVALID_VALUE``, ``RELATIONSHIP_END_IS_NULL``, ``INVALID_RELATIONSHIP_END_TYPE``,
            ``INVALID_PROPAGATION_TYPE`` or ``RELATIONSHIP_CRUD_INVALID_PARAMS``.
    """
    name = relationship.type_name
    relationship_type = registry.relationship_type(name)
    if relationship_type is None:
        raise AtlasError(AtlasErrorCode.INVALID_VALUE, UNKNOWN_TYPE.format(name=java_string(name)))
    end1_type, end2_type = _types(relationship_type)
    if end1 is None:
        raise AtlasError(AtlasErrorCode.RELATIONSHIP_END_IS_NULL, end1_type.type_name)
    if end2 is None:
        raise AtlasError(AtlasErrorCode.RELATIONSHIP_END_IS_NULL, end2_type.type_name)
    name1, name2 = end1.type_name, end2.type_name
    if _of_type(end1_type, name1):
        valid = _of_type(end2_type, name2)
    else:
        valid = _of_type(end2_type, name1) and _of_type(end1_type, name2)
    if not valid:
        raise AtlasError(AtlasErrorCode.INVALID_RELATIONSHIP_END_TYPE, name, end2_type.type_name, name1)
    if end1.guid == end2.guid and relationship_type.relationship_def.get_option(NO_SELF_REFERENCE) == "true":
        raise AtlasError(
            AtlasErrorCode.RELATIONSHIP_CRUD_INVALID_PARAMS, [SELF_REFERENCE.format(name=name, guid=end1.guid)]
        )
    type_propagation = relationship_type.relationship_def.propagate_tags or PropagateTags.NONE
    propagation = relationship.propagate_tags or PropagateTags.NONE
    if (
        propagation is not PropagateTags.NONE
        and type_propagation is not PropagateTags.BOTH
        and propagation is not type_propagation
    ):
        raise AtlasError(AtlasErrorCode.INVALID_PROPAGATION_TYPE, propagation.value, name, type_propagation.value)
    messages: list[str] = []
    relationship_type.validate_value(relationship, str(name), messages)
    if messages:
        raise AtlasError(AtlasErrorCode.RELATIONSHIP_CRUD_INVALID_PARAMS, messages)
    relationship_type.get_normalized_value(relationship)
    return relationship_type


def created_relationship(  # noqa: PLR0913 - Java takes the time and user from the request context
    relationship_type: RelationshipType,
    end1: StoredEntity,
    end2: StoredEntity,
    relationship: AtlasRelationship,
    *,
    guid: str,
    now: int,
    user: str | None,
) -> StoredRelationship:
    """``createRelationship``: the relationship REL-05 creates from ``end1`` to ``end2``, not yet written."""
    return StoredRelationship(
        guid=guid,
        type_name=str(relationship_type.type_name),
        label=relationship_edge_label(relationship_type, end1, end2),
        end1_guid=end1.guid,
        end2_guid=end2.guid,
        propagate_tags=_tag_propagation(relationship_type, end1, end2),
        create_time=now,
        update_time=now,
        created_by=user,
        updated_by=user,
        version=relationship.version or 0,
        provenance_type=relationship.provenance_type,
        home_id=relationship.home_id,
        attributes={
            name: _stored(relationship.get_attribute(name))
            for name in relationship_type.all_attributes
            if relationship.get_attribute(name) is not None
        },
    )


def _types(relationship_type: RelationshipType) -> tuple[EntityType, EntityType]:
    end1_type, end2_type = relationship_type.end1_type, relationship_type.end2_type
    if end1_type is None or end2_type is None:  # pragma: no cover - a registered relationship type has both
        raise AtlasError(AtlasErrorCode.INVALID_VALUE, UNKNOWN_TYPE.format(name=relationship_type.type_name))
    return end1_type, end2_type


def _of_type(entity_type: EntityType, type_name: str) -> bool:
    """``isTypeOrSuperTypeOf``."""
    return type_name == entity_type.type_name or entity_type.is_super_type_of(type_name)


def _type_and_super_types(store_entity: StoredEntity) -> set[str]:
    return {store_entity.type_name, *store_entity.super_type_names}


def relationship_edge_label(
    relationship_type: RelationshipType, from_entity: StoredEntity, to_entity: StoredEntity
) -> str | None:
    """``getRelationshipEdgeLabel``: the label of the relationship attribute of the end ``from_entity`` is (REL-05)."""
    end1_def, end2_def = relationship_type.relationship_def.end_def1, relationship_type.relationship_def.end_def2
    end1_type, end2_type = _types(relationship_type)
    from_types, to_types = _type_and_super_types(from_entity), _type_and_super_types(to_entity)
    attribute = None
    if end1_def is not None and end2_def is not None:
        if end1_def.type in from_types and end2_def.type in to_types:
            attribute = end1_type.relationship_attribute(str(end1_def.name), str(relationship_type.type_name))
        elif end2_def.type in from_types and end1_def.type in to_types:
            attribute = end2_type.relationship_attribute(str(end2_def.name), str(relationship_type.type_name))
    return relationship_type.relationship_label if attribute is None else attribute.relationship_edge_label


def _tag_propagation(
    relationship_type: RelationshipType, from_entity: StoredEntity, to_entity: StoredEntity
) -> PropagateTags:
    """``getRelationshipTagPropagation``: the type's, swapped when end 1 is of the type's end 2 type (REL-05)."""
    definition = relationship_type.relationship_def
    propagation = definition.propagate_tags or PropagateTags.NONE
    end1_def, end2_def = definition.end_def1, definition.end_def2
    if (
        end1_def is not None
        and end2_def is not None
        and end2_def.type in _type_and_super_types(from_entity)
        and end1_def.type in _type_and_super_types(to_entity)
    ):
        return _SWAPPED.get(propagation, propagation)
    return propagation


def _updated_attributes(
    relationship_type: RelationshipType, relationship: AtlasRelationship, stored: StoredRelationship
) -> dict[str, Any]:
    """``updateRelationship``: each given attribute, else a non-empty default; others stay (REL-07)."""
    attributes = dict(stored.attributes)
    for name, attribute in relationship_type.all_attributes.items():
        if relationship.has_attribute(name):
            value = relationship.get_attribute(name)
            if value is None:
                attributes.pop(name, None)
            else:
                attributes[name] = _stored(value)
        elif attribute.attribute_def.default_value:
            default = attribute.attribute_type.create_default_value_of(attribute.attribute_def.default_value)
            if default is not None:
                attributes[name] = _stored(default)
    return attributes


def _stored(value: object) -> Any:  # noqa: ANN401 - a stored value
    """A value as stored: the codec's JSON of it, a date as epoch milliseconds (DD-049)."""
    return codec.loads(codec.dumps(value))
