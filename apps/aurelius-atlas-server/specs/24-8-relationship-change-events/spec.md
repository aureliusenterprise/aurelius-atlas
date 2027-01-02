# 24.8 Relationship change events

- **Status:** in progress
- **Pull request:** to follow
- **Records:** RCI-01 to RCI-06; DD-1097 and DD-1098 (Proposed); DV-225

Committed relationship changes invalidate the visible state of both affected entities through the existing
authenticated event stream. Their audit entries name the relationship on both ends.

## Scope

The server publishes one invalidation after each committed relationship create, update or delete. It carries
the tenant and both entity GUIDs. The webapp reloads a visible details entity when the event names it or one
of its relationship ends, and re-resolves affected related cards. Search results and the editor keep their
existing invalidation behaviour.

Not delivered:

| Not delivered                                        | Lands with            |
| ---------------------------------------------------- | --------------------- |
| Relationship payloads or audit details in SSE events | not planned           |
| Direct Elasticsearch change detection                | not planned           |
| Lineage invalidation                                 | a follow-up increment |
| Refresh while the editor holds changes               | not planned           |

## Semantics

A **relationship change** is a committed create, update, soft delete or hard delete through the relationship
REST API. An **affected entity** is one end of the changed relationship.

| Id     | Rule                                                                                                                                                                                                                                              |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| RCI-01 | The server publishes one `update` invalidation after each committed relationship change. The event contains both affected entity GUIDs in their stored order.                                                                                     |
| RCI-02 | A relationship create, update or soft delete records an `ENTITY_UPDATE` audit event on each affected entity. Its details name the relationship GUID and type and the changed status. A hard delete records the same events with status `DELETED`. |
| RCI-03 | Entity deletion records relationship changes for surviving ends as `ENTITY_UPDATE` events with the relationship removal details. The deleted entity keeps its existing entity-delete audit event.                                                 |
| RCI-04 | The webapp reloads a visible details entity when its GUID or a relationship-end GUID in its current view is affected. It re-seeds the sections so counts and cards use the fresh view.                                                            |
| RCI-05 | Event publication and audit failures do not change the committed REST response. Publication failures use the existing event logging and telemetry rules.                                                                                          |
| RCI-06 | Direct store writes publish no event. Existing entity events, coalescing and reconnect resynchronization are unchanged.                                                                                                                           |

## Java origin

Apache Atlas 2.4.0 publishes entity notifications through Kafka. It does not provide the authenticated SSE
invalidations and relationship audit behaviour added here.

## Deviations

DV-225 records the Aurelius-native relationship invalidation and audit events. The REST response shapes do not
change.

## Acceptance

- Relationship store tests cover publication after commit, both affected GUIDs, audit events on both ends, and
  soft and hard deletes.
- Event tests cover one payload per committed relationship change and no event for a direct store write.
- Details store tests cover reload when the open entity or one of its relationship ends is affected.
- Related-section tests cover removal of a deleted related card and preservation of filters and pagination.
- `uv run pytest libs/python/aurelius-atlas-core/tests apps/aurelius-atlas-server/tests`
  and `npx nx test aurelius-atlas-webapp -c ci` pass in an environment with the SOPS key.
