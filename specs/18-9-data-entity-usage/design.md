# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). The
[rules](../../docs/architecture/conversion/design-log.md#rules) of the design log apply: an accepted entry
is never edited except its status line, and a changed decision is a new entry that supersedes the old one.

## Entries

### DD-997. One association with two set ends on the data entity

- **Status:** Proposed
- **Increment:** 18.9
- **Date:** 2026-12-08
- **Relates to:** EUS-01, EUS-02, EUS-06, ADR 058, MDL-02, HCA-01 (18.2).

**Decision.** The dictionary gains one relationship type, `m4i_data_entity_usage`, in its existing model file.
End 1 is `uses` and end 2 is `usedBy`, both `SET` on `m4i_data_entity`, category `ASSOCIATION`, and no
classification propagates over it. No other type changes version. Both ends are editable.

**Reason.** The link is many-to-many and neither side owns the other, which is what an association with two
set ends says. The using entity sits on end 1 so that the stored edge reads in the order a person says it:
the user uses the used. A set end opposite a set end is not a hierarchy end (HCA-01), so the editor's
parent-side filtering (RPS-07) and the parent groups (PME-03) leave both pickers alone, and the details
page's breadcrumb never follows the link.

The loader creates a type the store lacks at every start (MDL-02), so an existing catalogue and every tenant
gain the type without a migration, and the existing types keep their versions. Keeping both ends editable
lets the owner of either entity record the link; Atlas keeps the other end in step, so one save shows on
both pages.

**Alternatives.**

- **Only `uses` editable.** Simpler to explain, but the owner of a used entity could not record who uses it.
- **A new model file.** It would load after `0010`, and the type would sit apart from the other data entity
  relationships it belongs with.
- **Classification propagation from the used to the user.** A tag such as `PII` on a customer entity says
  nothing about the order that uses it, so propagation would mislabel records.

**Consequences.** `sample_data.zip` and `small.zip` declare the type, because the model test keeps every
bundle's m4i types equal to the model. The webapp gains two card boxes and two labels.

### DD-998. A type refuses a self-reference by its own option

- **Status:** Proposed
- **Increment:** 18.9
- **Date:** 2026-12-08
- **Relates to:** EUS-03, REL-04.

**Decision.** `validate_relationship` refuses a relationship with one entity on both ends when its type's
option `noSelfReference` is `true`, with `RELATIONSHIP_CRUD_INVALID_PARAMS`. The usage type sets the option.

**Reason.** "Order uses Order" says nothing. `validate_relationship` is the one check that every write of an
edge passes through: the wire door's entity writes (`RelationshipMapper`), the relationship endpoint and the
view door's sections (`RelationshipStore.create`). One check there covers all three. Atlas refuses a
self-reference for no type, and other types may rely on that, so an option keeps the change to the types
that ask for it. The option is data in the model file, not a list of type names in the code.

**Alternatives.**

- **Refuse for every type.** It changes Apache Atlas's contract for types this increment does not own.
- **Refuse in the editor only.** The editor already leaves out the edited entity (EDT-14), but a wire client
  could still store the link.

### DD-999. A soft delete ends a usage link from either end

- **Status:** Proposed
- **Increment:** 18.9
- **Date:** 2026-12-08
- **Relates to:** EUS-05, REL-09, DV-211.

**Decision.** The delete handler marks `DELETED` a relationship whose end 2 the delete removes (Atlas's rule),
and also one whose end 1 it removes when the type's option `deleteWithEitherEnd` is `true`. The usage type
sets the option.

**Reason.** Atlas's soft delete leaves the deleted entity's outgoing relationships `ACTIVE`, so the entity at
the other end still lists it as a deleted entity. For the usage link that means a deleted order still counts
under **Used By** of the customer, with no card to show for it (DET-18). A person who deletes an entity
expects its links to go. The option keeps Atlas's behaviour for every other type, including the parent link
of 18.2, and keeps the change visible in the model.

**Alternatives.**

- **Hide deleted ends in the webapp.** It would also change Child Entities and the other boxes, and an API
  client would still read the link as active.
- **Keep Atlas's behaviour.** The link would outlive the entity on one side only.

**Consequences.** DV-211 records the difference. A hard delete is unchanged: it removes every relationship of
the entity, as before.

### DD-1000. The search derivation does not walk usage links

- **Status:** Proposed
- **Increment:** 18.9
- **Date:** 2026-12-08
- **Relates to:** EUS-09, LAS-05, ASD-07.

**Decision.** The App Search document lists `m4i_data_entity_usage` in `UNDERIVED_RELATIONSHIPS`, and the
indexer's graph leaves those edges out. `DERIVATION_VERSION` stays `4`.

**Reason.** The derived relation fields follow every active relationship of an entity (LAS-05), which suits
a hierarchy. A usage link would join each used entity, and through it its attributes and datasets, to the
user's search document, so a filter on one entity would answer records of another. Search over usage is out
of scope for this increment. Leaving the edges out of the walk keeps every existing document as it is, so no
re-derive round runs.

**Alternatives.**

- **Index the usage ends as a field of their own.** That is the later search increment's work, and it takes
  the derivation version to `5`.

**Consequences.** A later increment that searches by usage adds its field and removes the type from
`UNDERIVED_RELATIONSHIPS` only for that field.

### DD-1001. The view door tells an incoming edge from an outgoing one

- **Status:** Proposed
- **Increment:** 18.9
- **Date:** 2026-12-10
- **Relates to:** EUS-10, AVW-09.

**Decision.** Before it creates a sections edge, the view door clears an edge of the same pair under the same
label. For an end that runs into the edited entity it now asks that the stored edge starts at the other end
(`end1` is the other entity), as it already asked for an outgoing end that the edge starts at the edited
entity.

**Reason.** The check for an incoming end compared the wrong end of the stored edge. With two different
entity types the ends set already ruled out a wrong match, so the slip never showed. With one type on both
ends it matched the opposite edge: turning "entity 1 uses entity 2" into "entity 2 uses entity 1" from entity
1's editor deleted the old edge in the `usedBy` step and again in the `uses` step, and the save answered
`RELATIONSHIP_GUID_NOT_FOUND`. It was first seen on the AKS demo tenant.

**Consequences.** The fix also covers the parent link of 18.2, whose two ends sit on the data entity too.
