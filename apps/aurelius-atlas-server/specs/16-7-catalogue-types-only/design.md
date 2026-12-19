# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). Their
[rules](../../../../docs/architecture/conversion/design-log.md#rules) still apply: an accepted entry is
never edited except its status line, and a changed decision is a new entry that supersedes the old one.

## Entries

### DD-1031. The search door holds the catalogue's `m4i_` types only

- **Status:** Proposed
- **Increment:** 16.7
- **Date:** 2026-12-18
- **Supersedes:** DD-586, its "every type" clause (an entity without a document stays in the door)

**Context.** DD-586 opened the search door to every active entity, so that the webapp's browse and pickers
could find Atlas-typed glossary or generic entities. Two things changed. The webapp's screens and pickers
now search the data dictionary's types only: the pickers narrow to an `m4i_` end type, and the glossary
`meanings` picker left with DD-828. And the server writes its own bookkeeping as entities: every tenant
gains `__AtlasMetricsStat` on the metrics schedule and `__AtlasAuditEntry` on every start. A tenant without
catalogue data then shows only those in its search, which reads as broken.

**Decision.** The door's population is every active entity whose type name starts with `m4i_`: one
`prefix` clause on `typeName` beside the `ACTIVE` term, in the door's holds, so results, facets, totals and
the kNN search of the meaning modes all apply it, and no request filter can widen it.

1. **A prefix, not a list of excluded types.** The catalogue is the data dictionary (ADR 058), and its
   types share the prefix. Excluding `__` types alone would still show Atlas's `Asset`, `DataSet` or
   `Process` entities that a REST client writes, which the catalogue's screens cannot show or edit.
2. **In the holds, not in the webapp's request.** Every caller of the door gets the same population, and a
   facet cannot count what the results leave out.
3. **The Atlas surfaces are untouched.** The Atlas REST search and the read door still reach every type,
   so nothing an Atlas client relies on changes.

**Alternatives.**

- Excluding the internal `__` types only: fixes the empty tenant, keeps non-catalogue Atlas entities in the
  catalogue's search.
- Filtering in the webapp: the server would still count the other types in totals and facets, and every
  other caller would need the same filter.
- Not storing metrics and audits as entities: a larger change against Atlas's own model (`admin/audits`,
  `admin/metricsstats` read them back).

**Consequences.** An `m4i_` entity without a document stays in the door and reads as stale until the
indexer derives it (ASD-04). Tests that search their own sample types register them as catalogue types
(`catalogue_typed`).
