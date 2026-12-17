"""``TypedefDocument`` and ``EntityDocuments`` in memory, for unit tests that need no Elasticsearch."""

import math
from collections import Counter
from collections.abc import Collection, Mapping, Sequence
from typing import Any

from aurelius_atlas_model import codec
from aurelius_atlas_model.audit import EntityAuditActionV2, EntityAuditEventV2
from aurelius_atlas_model.instance import EntityStatus, RelationshipStatus
from aurelius_atlas_model.tasks import TaskStatus
from aurelius_atlas_model.typedef import AtlasTypesDef

from aurelius_atlas_core.app_search_document import (
    GOV_RULE_TYPE,
    SCORE_TYPE,
    StoredVerdict,
    awaits_document,
    named_guids,
    with_current_app_search,
)
from aurelius_atlas_core.entity_audit_repository import DEFAULT_LIMIT, TAG_ACTIONS, EntityAuditRepository, sort_events
from aurelius_atlas_core.entity_documents import (
    JournalEntry,
    LinkedWrite,
    Reservation,
    StoreDocuments,
    TypeCount,
    VersionedEntity,
    VersionedRelationship,
    WriteResult,
)
from aurelius_atlas_core.entity_embedding import embeddable, with_current_embedding
from aurelius_atlas_core.free_text import field_terms, text_matches
from aurelius_atlas_core.index_setup import LINKED_MODELS, Linked, LinkedKind
from aurelius_atlas_core.search_query import SearchHits, SearchQuery, facet_counts, selects
from aurelius_atlas_core.stored_classification import StoredClassification
from aurelius_atlas_core.stored_entity import StoredEntity, StoredQualityResult
from aurelius_atlas_core.stored_relationship import StoredRelationship
from aurelius_atlas_core.stored_task import StoredTask
from aurelius_atlas_core.typedef_document import DocumentVersion, StoredTypedefs, TypedefDocument, VersionConflictError


class MemoryTypedefDocument(TypedefDocument):
    """Keeps the definitions as JSON, as Elasticsearch would, with a version per write.

    Set ``fail_next_write`` to make the next write raise, or ``conflicts`` to make that many writes conflict.
    """

    def __init__(self) -> None:
        self.json: dict[str, object] | None = None
        self.patches: list[dict[str, object]] = []
        self.seq_no = -1
        self.prepared = False
        self.writes = 0
        self.conflicts = 0
        self.fail_next_write: BaseException | None = None

    async def prepare(self) -> None:
        """Record the call."""
        self.prepared = True

    async def read(self) -> tuple[StoredTypedefs | None, DocumentVersion | None]:
        """The stored definitions and their version."""
        if self.json is None:
            return None, None
        return StoredTypedefs.from_json({"typesDef": self.json, "patches": self.patches}), DocumentVersion(
            self.seq_no, 1
        )

    async def version(self) -> DocumentVersion | None:
        """The version of the stored definitions."""
        return None if self.json is None else DocumentVersion(self.seq_no, 1)

    async def write(self, stored: StoredTypedefs, expected: DocumentVersion | None) -> DocumentVersion:
        """Store the definitions if they are at ``expected``."""
        if self.fail_next_write is not None:
            error, self.fail_next_write = self.fail_next_write, None
            raise error
        if self.conflicts:
            self.conflicts -= 1
            raise VersionConflictError
        if expected != await self.version():
            raise VersionConflictError
        self.writes += 1
        self.seq_no += 1
        source = stored.to_json()
        self.json = source["typesDef"]
        self.patches = source["patches"]
        return DocumentVersion(self.seq_no, 1)

    def store(self, types_def: AtlasTypesDef) -> None:
        """Put definitions in place, as another process would."""
        self.seq_no += 1
        self.json = types_def.to_json()


class SimulatedCrashError(RuntimeError):
    """Raised by ``MemoryEntityDocuments`` to stand for a process dying part-way through a write."""


class MemoryEntityDocuments(StoreDocuments):
    """``StoreDocuments`` in memory, entities and linked documents kept as JSON with a version per document.

    ``fail`` maps a GUID to ``"conflict"`` or ``"error"`` for the next bulk write of it; ``crash_after_write`` makes
    the next bulk write raise ``SimulatedCrashError`` after writing, as if the process died.
    """

    def __init__(self) -> None:
        self.entities: dict[str, tuple[dict[str, object], DocumentVersion]] = {}
        self.linked: dict[LinkedKind, dict[str, tuple[dict[str, object], DocumentVersion]]] = {
            kind: {} for kind in LinkedKind
        }
        self.unique_values: dict[str, Reservation] = {}
        self.verdicts: dict[str, StoredVerdict] = {}
        self.journal_entries: dict[str, dict[str, object]] = {}
        self.prepared = False
        self.fail: dict[str, str] = {}
        self.crash_after_write = False
        self.entity_reads = 0
        """How many reads of entities the store has made (DD-709)."""
        self.linked_reads = 0
        """How many reads of linked documents the store has made (DD-709)."""
        self._seq_no = -1

    def _next_version(self) -> DocumentVersion:
        self._seq_no += 1
        return DocumentVersion(self._seq_no, 1)

    async def prepare(self) -> None:
        """Record the call."""
        self.prepared = True

    async def get(self, guids: Sequence[str]) -> dict[str, VersionedEntity]:
        """The stored entities with these GUIDs."""
        self.entity_reads += 1
        return {
            guid: VersionedEntity(StoredEntity.model_validate(codec.loads(codec.dumps(source))), version)
            for guid in guids
            if (found := self.entities.get(guid)) is not None
            for source, version in [found]
        }

    async def write(
        self,
        items: Sequence[tuple[StoredEntity, DocumentVersion | None]],
        removed: Sequence[tuple[str, DocumentVersion]] = (),
        linked: Mapping[LinkedKind, LinkedWrite] | None = None,
    ) -> list[WriteResult]:
        """Write and remove entities, then each kind's documents, unless they conflict or ``fail`` names them."""
        results: list[WriteResult] = []
        groups: list[
            tuple[
                dict[str, tuple[dict[str, object], DocumentVersion]],
                Sequence[tuple[StoredEntity | Linked, DocumentVersion | None]],
                Sequence[tuple[str, DocumentVersion]],
                LinkedKind | None,
            ]
        ] = [(self.entities, items, removed, None)]
        groups += [(self.linked[kind], write.written, write.removed, kind) for kind, write in (linked or {}).items()]
        for documents, written, gone, kind in groups:
            for document, version in written:
                kept = (
                    with_current_app_search(with_current_embedding(document))
                    if isinstance(document, StoredEntity)
                    else document
                )
                results.append(self._put(documents, kept.guid, kept.to_json(), version, kind=kind))
            for guid, version in gone:
                results.append(self._put(documents, guid, None, version, kind=kind))
                if kind is None and results[-1].written:
                    await self.replace_verdicts({guid: ()})
        if self.crash_after_write:
            self.crash_after_write = False
            raise SimulatedCrashError
        return results

    def _put(
        self,
        documents: dict[str, tuple[dict[str, object], DocumentVersion]],
        guid: str,
        source: dict[str, object] | None,
        version: DocumentVersion | None,
        *,
        kind: LinkedKind | None,
    ) -> WriteResult:
        """Write ``source`` (None removes) unless the version is not the current one or ``fail`` names it."""
        current = documents.get(guid)
        failure = self.fail.pop(guid, None)
        stale = (version is None and current is not None) or (
            version is not None and (current is None or current[1] != version)
        )
        if stale or failure == "conflict":
            return WriteResult(guid, written=False, conflict=True, kind=kind)
        if failure == "error":
            return WriteResult(guid, written=False, kind=kind)
        if source is None:
            del documents[guid]
        else:
            documents[guid] = (codec.loads(codec.dumps(source)), self._next_version())
        return WriteResult(guid, written=True, kind=kind)

    async def get_linked(self, kind: LinkedKind, guids: Sequence[str]) -> dict[str, tuple[Linked, DocumentVersion]]:
        """The stored documents of the kind with these GUIDs."""
        self.linked_reads += 1
        return {
            guid: (LINKED_MODELS[kind].model_validate(codec.loads(codec.dumps(source))), version)
            for guid in guids
            if (found := self.linked[kind].get(guid)) is not None
            for source, version in [found]
        }

    async def restore_linked(self, kind: LinkedKind, guid: str, before: Linked | None) -> None:
        """Put back the document's state before, or delete it."""
        if before is None:
            self.linked[kind].pop(guid, None)
        else:
            self.linked[kind][guid] = (codec.loads(codec.dumps(before.to_json())), self._next_version())

    async def count_linked_type(self, kind: LinkedKind, type_name: str) -> int:
        """Documents of the kind and type."""
        return sum(1 for source, _ in self.linked[kind].values() if source.get("typeName") == type_name)

    async def restore(self, guid: str, before: StoredEntity | None) -> None:
        """Put back the state before, or delete."""
        if before is None:
            self.entities.pop(guid, None)
        else:
            self.entities[guid] = (codec.loads(codec.dumps(before.to_json())), self._next_version())

    async def reserve(self, reservation: Reservation) -> Reservation | None:
        """Create-only."""
        if reservation.key in self.unique_values:
            return self.unique_values[reservation.key]
        self.unique_values[reservation.key] = reservation
        return None

    async def reserve_many(self, reservations: Sequence[Reservation]) -> dict[str, Reservation]:
        """Create-only in order, as one bulk would be; the keys already held, with their holder."""
        held: dict[str, Reservation] = {}
        for reservation in reservations:
            existing = self.unique_values.get(reservation.key)
            if existing is None:
                self.unique_values[reservation.key] = reservation
            else:
                held[reservation.key] = existing
        return held

    async def reservations(self, keys: Sequence[str]) -> dict[str, Reservation]:
        """The reservations that exist."""
        return {key: self.unique_values[key] for key in keys if key in self.unique_values}

    async def release(self, key: str, guid: str) -> None:
        """Delete the reservation if ``guid`` holds it."""
        if (held := self.unique_values.get(key)) is not None and held.guid == guid:
            del self.unique_values[key]

    async def put_journal(self, entry: JournalEntry) -> None:
        """Keep the entry."""
        self.journal_entries[entry.write_id] = codec.loads(codec.dumps(entry.to_json()))

    async def delete_journal(self, write_id: str) -> None:
        """Drop the entry."""
        self.journal_entries.pop(write_id, None)

    async def get_journal(self, write_id: str) -> JournalEntry | None:
        """The entry of the write, None when there is none."""
        source = self.journal_entries.get(write_id)
        return None if source is None else JournalEntry.model_validate(source)

    async def journal(self) -> list[JournalEntry]:
        """Every entry."""
        return [JournalEntry.model_validate(source) for source in self.journal_entries.values()]

    async def referring(self, guids: Sequence[str]) -> list[VersionedEntity]:
        """The entities whose ``references`` hold any of the GUIDs."""
        wanted = set(guids)
        found = [guid for guid, (source, _) in self.entities.items() if wanted & set(source.get("references") or [])]  # type: ignore[arg-type]
        return list((await self.get(found)).values())

    async def of_types(self, type_names: Sequence[str]) -> list[VersionedEntity]:
        """The entities whose ``typeName`` is one of these."""
        wanted = set(type_names)
        found = [guid for guid, (source, _) in self.entities.items() if source.get("typeName") in wanted]
        return list((await self.get(found)).values())

    async def classified(self, guids: Sequence[str]) -> list[VersionedEntity]:
        """The entities whose ``classificationGuids`` hold any of the GUIDs."""
        wanted = set(guids)
        found = [
            guid
            for guid, (source, _) in self.entities.items()
            if wanted & set(source.get("classificationGuids") or [])  # type: ignore[arg-type]
        ]
        return list((await self.get(found)).values())

    async def list_tasks(self, *, open_only: bool) -> list[tuple[StoredTask, DocumentVersion]]:
        """Every task, or the open ones, oldest first."""
        found = await self.get_linked(LinkedKind.TASK, list(self.linked[LinkedKind.TASK]))
        tasks = [(task, version) for task, version in found.values() if isinstance(task, StoredTask)]
        if open_only:
            tasks = [(task, v) for task, v in tasks if task.status in {TaskStatus.PENDING, TaskStatus.IN_PROGRESS}]
        return sorted(tasks, key=lambda item: (item[0].created_time, item[0].guid))

    async def find_pending_tasks(self, *, instance_guid: str, entity_guid: str) -> list[StoredTask]:
        """The ``PENDING`` tasks whose parameters name both these GUIDs, oldest first."""
        found = await self.get_linked(LinkedKind.TASK, list(self.linked[LinkedKind.TASK]))
        tasks = [task for task, _ in found.values() if isinstance(task, StoredTask)]
        wanted = [
            task
            for task in tasks
            if task.status is TaskStatus.PENDING
            and (task.parameters or {}).get("classificationVertexId") == instance_guid
            and (task.parameters or {}).get("entityGuid") == entity_guid
        ]
        return sorted(wanted, key=lambda task: (task.created_time, task.guid))

    async def count_type(self, type_name: str) -> int:
        """Entities of exactly the type."""
        return sum(1 for source, _ in self.entities.values() if source.get("typeName") == type_name)

    async def type_counts(self) -> list[TypeCount]:
        """Entities by type, state and shell flag, by type name."""
        tally = Counter(
            (str(source.get("typeName")), str(source.get("state")), bool(source.get("isIncomplete")))
            for source, _ in self.entities.values()
        )
        return [TypeCount(*key, count) for key, count in sorted(tally.items())]

    async def linked_type_counts(self, kind: LinkedKind) -> dict[str, int]:
        """Documents of the kind by type."""
        return dict(Counter(str(source.get("typeName")) for source, _ in self.linked[kind].values()))

    async def classifications_of_types(self, type_names: Collection[str] | None) -> list[StoredClassification]:
        """The classification instances of the types, or of every type, by GUID."""
        found = await self.get_linked(LinkedKind.CLASSIFICATION, sorted(self.linked[LinkedKind.CLASSIFICATION]))
        return [
            instance
            for instance, _ in found.values()
            if isinstance(instance, StoredClassification) and (type_names is None or instance.type_name in type_names)
        ]

    async def search(self, query: SearchQuery) -> SearchHits:
        """The query evaluated over every entity's search fields; free text as ``text_matches`` reads it (DD-089).

        A vector selects the ``k`` nearest entities with an embedding, scored as Elasticsearch scores cosine,
        ``(1 + cos) / 2``, times the weight; with free text, its matches join them and the scores add (DD-442).
        """
        scores, found, matching = self._search_matches(query)
        for name in reversed(query.tie_break):
            found.sort(key=lambda entity, field=name: _sort_key(entity, field))
        found = self._sort_hits(found, scores, query)
        page = found[query.offset : query.offset + query.size]
        facets = facet_counts(matching, query.facets)
        return SearchHits(page, len(found), [scores.get(entity.guid, 0.0) for entity in page], facets)

    def _search_matches(
        self, query: SearchQuery
    ) -> tuple[dict[str, float], list[StoredEntity], list[dict[str, object]]]:
        """The entities the query selects, each with its score and search fields (DD-089)."""
        nearest = self._nearest(query)
        scores: dict[str, float] = {}
        found: list[StoredEntity] = []
        matching: list[dict[str, object]] = []
        for source, _ in self.entities.values():
            fields: dict[str, object] = source.get("search") or {}  # type: ignore[assignment]
            entity = StoredEntity.model_validate(source)
            text = 0.0 if query.text is None else text_matches(query.text.text, fields, query.text.fields)
            if not _selects_entity(query, entity, fields, nearest, text):
                continue
            if query.text is not None or query.vector is not None:
                scores[entity.guid] = text + nearest.get(entity.guid, 0.0)
            found.append(entity)
            matching.append(fields)
        return scores, found, matching

    def _sort_hits(self, found: list[StoredEntity], scores: dict[str, float], query: SearchQuery) -> list[StoredEntity]:
        """The selected entities in the query's order: by field present-then-absent, or by score (DD-089)."""
        if query.sort_field is not None and query.vector is None:
            return self._sort_by_field(found, query)
        if query.text is not None or query.vector is not None:
            found.sort(key=lambda entity: scores[entity.guid], reverse=True)
        return found

    def _sort_by_field(self, found: list[StoredEntity], query: SearchQuery) -> list[StoredEntity]:
        """The entities with a value for the sort field first, ordered; those without it after (DD-089)."""
        field = str(query.sort_field)
        present = [entity for entity in found if _sort_key(entity, field)[0] == 0]
        absent = [entity for entity in found if _sort_key(entity, field)[0] != 0]
        present.sort(key=lambda entity: _sort_key(entity, field, largest=query.descending), reverse=query.descending)
        return present + absent

    async def without_embedding(
        self, model: str, limit: int, *, wait_for_documents: bool = False
    ) -> list[VersionedEntity]:
        """The entities without an embedding of ``model``, internal types left out, by GUID (VEC-06); with
        ``wait_for_documents``, also those awaiting their App Search document (EMC-04).
        """  # noqa: D205 - one sentence
        found = []
        for guid in sorted(self.entities):
            source, version = self.entities[guid]
            entity = StoredEntity.model_validate(codec.loads(codec.dumps(source)))
            if (
                embeddable(entity.type_name)
                and (entity.embedding is None or entity.embedding.model != model)
                and not (wait_for_documents and awaits_document(entity))
            ):
                found.append(VersionedEntity(entity, version))
        return found[:limit]

    async def without_app_search(self, limit: int) -> list[VersionedEntity]:
        """The entities that should have an App Search document and have none, or have a stale one, by GUID (ASD-04,
        ASU-02).
        """  # noqa: D205 - one sentence
        found = []
        for guid in sorted(self.entities):
            source, version = self.entities[guid]
            entity = StoredEntity.model_validate(codec.loads(codec.dumps(source)))
            if awaits_document(entity):
                found.append(VersionedEntity(entity, version))
        return found[:limit]

    async def naming(self, guids: Sequence[str]) -> list[VersionedEntity]:
        """The entities whose App Search document names one of the GUIDs in its breadcrumb or relations (ASU-03)."""
        wanted = set(guids)
        found = []
        for source, version in self.entities.values():
            entity = StoredEntity.model_validate(codec.loads(codec.dumps(source)))
            if wanted & set(named_guids(entity.app_search)):
                found.append(VersionedEntity(entity, version))
        return found

    async def unseen_relationships(self, limit: int) -> list[VersionedRelationship]:
        """The relationships deleted or restored since their ends' documents saw them, by GUID (ASU-04)."""
        found = []
        relationships = self.linked[LinkedKind.RELATIONSHIP]
        for guid in sorted(relationships):
            source, version = relationships[guid]
            relationship = StoredRelationship.model_validate(codec.loads(codec.dumps(source)))
            deleted = relationship.state is RelationshipStatus.DELETED
            if deleted != (relationship.app_search_state is RelationshipStatus.DELETED):
                found.append(VersionedRelationship(relationship, version))
        return found[:limit]

    async def scores(self) -> list[VersionedEntity]:
        """The active score entities, by GUID (ASQ-02)."""
        return [
            found
            for found in self._all_versioned()
            if found.entity.type_name == SCORE_TYPE and found.entity.state is EntityStatus.ACTIVE
        ]

    async def quality_holders(self) -> list[VersionedEntity]:
        """The entities holding a quality result or score totals, by GUID (ASQ-07)."""
        return [
            found
            for found in self._all_versioned()
            if found.entity.quality_result is not None or found.entity.quality_totals is not None
        ]

    async def results_by_field(self, field_guid: str) -> list[StoredQualityResult]:
        """The active scores' results naming this field, in score GUID order (ASQ-09, DD-862).

        ``scores()``'s filter with the result's ``fieldguid`` added; ``_all_versioned`` already yields GUID
        order, which is the order the Elasticsearch read sorts into.
        """
        return [
            found.entity.quality_result
            for found in self._all_versioned()
            if found.entity.type_name == SCORE_TYPE
            and found.entity.state is EntityStatus.ACTIVE
            and found.entity.quality_result is not None
            and field_guid in found.entity.quality_result.fieldguid
        ]  # fmt: skip

    async def governance_rules(self) -> list[VersionedEntity]:
        """The active governance rule entities, by GUID (ASG-03)."""
        return [
            found
            for found in self._all_versioned()
            if found.entity.type_name == GOV_RULE_TYPE and found.entity.state is EntityStatus.ACTIVE
        ]

    async def to_govern(self, digests: Mapping[str, str], limit: int) -> list[VersionedEntity]:
        """The entities to judge, by GUID: of a ruled type judged otherwise, or with verdicts no longer judged
        (ASG-06, DD-535).
        """  # noqa: D205 - one sentence
        found = []
        for versioned in self._all_versioned():
            entity = versioned.entity
            document = entity.app_search
            judged = entity.state is EntityStatus.ACTIVE and document is not None and entity.type_name in digests
            if (judged and document is not None and document.governed_by != digests[entity.type_name]) or (
                entity.governed and not judged
            ):
                found.append(versioned)
        return found[:limit]

    async def replace_verdicts(self, verdicts: Mapping[str, Sequence[StoredVerdict]]) -> None:
        """Each entity's verdicts in place of those it had (DD-534)."""
        for guid in verdicts:
            for verdict_id in [key for key, held in self.verdicts.items() if held.entity_guid == guid]:
                del self.verdicts[verdict_id]
        self.verdicts.update((verdict.id, verdict) for found in verdicts.values() for verdict in found)

    async def verdicts_by_entity(self, entity_guids: Sequence[str]) -> dict[str, list[StoredVerdict]]:
        """The held verdicts of these entities, grouped by entity GUID in id order (ASG-08, DD-838).

        The store's dict is keyed by verdict id, so the sort the Elasticsearch read gets from its query
        comes from sorting the ids here. An entity with no verdicts answers no key.
        """
        wanted = set(entity_guids)
        grouped: dict[str, list[StoredVerdict]] = {}
        for verdict in (self.verdicts[guid_id] for guid_id in sorted(self.verdicts)):
            if verdict.entity_guid in wanted:
                grouped.setdefault(verdict.entity_guid, []).append(verdict)
        return grouped

    async def verdicts_by_rule(self, rule_guid: str) -> list[StoredVerdict]:
        """The held verdicts of one rule, in id order (ASG-09, DD-845).

        The same held dict filtered over the rule's GUID, sorted by verdict id as the Elasticsearch read sorts.
        """
        return [
            self.verdicts[verdict_id]
            for verdict_id in sorted(self.verdicts)
            if self.verdicts[verdict_id].guid == rule_guid
        ]

    def _all_versioned(self) -> list[VersionedEntity]:
        found = []
        for guid in sorted(self.entities):
            source, version = self.entities[guid]
            found.append(VersionedEntity(StoredEntity.model_validate(codec.loads(codec.dumps(source))), version))
        return found

    def _nearest(self, query: SearchQuery) -> dict[str, float]:
        """The ``k`` selected entities nearest to the query's vector, by GUID, with their weighted scores."""
        if query.vector is None:
            return {}
        target = query.vector.vector
        scored = []
        for source, _ in self.entities.values():
            fields: dict[str, object] = source.get("search") or {}  # type: ignore[assignment]
            entity = StoredEntity.model_validate(source)
            if entity.embedding is None or entity.guid in query.exclude_guids or not selects(query, fields):
                continue
            similarity = _cosine(entity.embedding.vector, target)
            scored.append(((1 + similarity) / 2 * query.vector.weight, entity.guid))
        scored.sort(key=lambda item: (-item[0], item[1]))
        return {guid: score for score, guid in scored[: query.vector.k]}

    async def terms(self, fields: Sequence[str], prefix: str) -> dict[str, list[tuple[str, int]]]:
        """Each field's words as ``field_terms`` reads them over every entity (DD-094)."""
        every: list[dict[str, object]] = [source.get("search") or {} for source, _ in self.entities.values()]  # type: ignore[misc]
        return {name: field_terms(every, name, prefix) for name in fields}


class InMemoryEntityAuditRepository(EntityAuditRepository):
    """``EntityAuditRepository`` in memory: Atlas's ``InMemoryEntityAuditRepository``, ordered by event key."""

    def __init__(self) -> None:
        self.events: list[EntityAuditEventV2] = []

    async def prepare(self) -> None:
        """Nothing to create."""

    async def put_events(self, events: Sequence[EntityAuditEventV2]) -> None:
        """Keep the events without their entity definitions."""
        self.events += [event.model_copy(update={"entity": None, "type": None}) for event in events]

    async def list_events(
        self, entity_id: str, action: EntityAuditActionV2 | None, start_key: str | None, count: int
    ) -> list[EntityAuditEventV2]:
        """The entity's events, newest key first, from ``start_key`` on; ``count`` as the protocol says."""
        if count == 0 or count < -1:
            return []
        found = [
            event
            for event in sorted(self.events, key=lambda event: event.event_key or "", reverse=True)
            if event.entity_id == entity_id
            and (action is None or event.action is action)
            and (start_key is None or (event.event_key or "") <= start_key)
        ]
        return found if count == -1 else found[:count]

    async def list_sorted(  # noqa: PLR0913 - listEventsV2's parameters
        self,
        entity_id: str,
        action: EntityAuditActionV2 | None,
        sort_by: str | None,
        *,
        descending: bool,
        offset: int,
        limit: int,
    ) -> list[EntityAuditEventV2]:
        """The entity's events in the asked order, ``limit`` from ``offset``; the counts as the protocol says.

        Ties keep the newest-key-first order, as the index's event key tail gives them (DD-710).
        """
        events = sort_events(await self.list_events(entity_id, action, None, -1), sort_by, descending=descending)
        start = min(len(events), max(offset, 0))
        limit = DEFAULT_LIMIT if limit < 0 else limit
        end = len(events) if limit == 0 else min(len(events), start + limit)
        return events[start:end]

    async def delete_events(self, entity_id: str, event_keys: Sequence[str]) -> None:
        """Drop the entity's events of these keys."""
        keys = set(event_keys)
        self.events = [event for event in self.events if event.entity_id != entity_id or event.event_key not in keys]

    async def entities_with_tag_changes(self, from_timestamp: int, to_timestamp: int) -> list[str]:
        """The entities with a classification event in the time range, newest key first."""
        events = sorted(self.events, key=lambda event: event.event_key or "", reverse=True)
        return list(
            dict.fromkeys(
                str(event.entity_id)
                for event in events
                if event.action in TAG_ACTIONS and from_timestamp <= event.timestamp < to_timestamp
            )
        )


def _selects_entity(
    query: SearchQuery, entity: StoredEntity, fields: dict[str, object], nearest: dict[str, float], text: float
) -> bool:
    """Whether an entity the query selects: not excluded, its fields match, and its text or vector wanted (DD-089)."""
    if entity.guid in query.exclude_guids or not selects(query, fields):
        return False
    if query.vector is not None and entity.guid not in nearest and not text:
        return False
    return not (query.vector is None and query.text is not None and not text)


def _sort_key(entity: StoredEntity, name: str, *, largest: bool = False) -> tuple[int, Any]:
    """Entities without a value after those with one; an array by its least element, or its largest when sorting
    descending, as Elasticsearch sorts.
    """  # noqa: D205 - one sentence
    value = (entity.search or {}).get(name)
    if isinstance(value, list):
        if not value:
            value = None
        elif largest:
            value = max(value)
        else:
            value = min(value)
    return (1, "") if value is None else (0, value)


def _cosine(left: Sequence[float], right: Sequence[float]) -> float:
    """The cosine similarity of two vectors; 0 for a vector of length 0."""
    dot = sum(a * b for a, b in zip(left, right, strict=True))
    norms = math.sqrt(sum(a * a for a in left)) * math.sqrt(sum(b * b for b in right))
    return dot / norms if norms else 0.0
