# 24.8 Design decisions

## Entries

### DD-1097. Relationship changes invalidate both entities in one event

- **Status:** Proposed
- **Increment:** 24.8
- **Date:** 2027-01-02
- **Relates to:** RCI-01, RCI-04

**Decision.** A committed relationship change publishes one `update` event containing both affected entity
GUIDs. The webapp reloads an open details entity when either affected GUID is its own GUID or one of its
relationship ends.

**Reason.** The parent view supplies relationship membership, section seeds and counts. Re-reading it after
any affected end changes keeps those values consistent without adding relationship payloads to SSE.

**Alternatives.** Separate events for each end duplicate notifications. Reusing the relationship GUID would
not identify the parent views that must reload. Including relationship contents in events duplicates data and
requires separate authorization.

**Consequences.** Coalescing can combine the GUIDs with other updates. Details reloads preserve the existing
editor draft protection.

### DD-1098. Relationship audit events use entity updates

- **Status:** Proposed
- **Increment:** 24.8
- **Date:** 2027-01-02
- **Relates to:** RCI-02, RCI-03

**Decision.** Each affected entity receives an `ENTITY_UPDATE` audit event whose details contain its full
entity JSON and a `relationshipChanges` list with the relationship GUID, type, ends and new status. Entity
deletion also records removal details for surviving ends.

**Reason.** Existing audit readers and History state comparison already understand `ENTITY_UPDATE` and entity
JSON. Relationship details make the change visible without adding a new audit action or changing REST
responses.

**Alternatives.** A new relationship audit action would require new UI behaviour and dictionary entries.
Putting only the relationship GUID in details would not let the History change list compare relationship
attributes.

**Consequences.** Audit details retain the full entity body for History and add relationship metadata.
Existing entity audit events remain unchanged.
