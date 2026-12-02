# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). The
[rules](../../../../docs/architecture/conversion/design-log.md#rules) of the
design log apply: an accepted entry is never edited except its status line, and
a changed decision is a new entry that supersedes the old one.

## DD-953. The type facet is filtered in the webapp store, not the door

- **Status:** Proposed
- **Increment:** 7.60
- **Date:** 2026-12-02
- **Supersedes:** –

**Decision.** `SearchStore.applyFacets` (`search.store.ts`) drops the type-facet
rows whose value is an internal or base-model type, using the same boundary the
create picker uses (`type-icons.ts` `TYPE_ICONS`, the metamodel set EDT-04/MMS-07
names). The door's `facets.typeName` answer is left whole.
**Why.** The reviewer asked to hide the `_`-prefixed types from the facet, and
wondered whether it was a frontend or a backend fix. The door deliberately answers
Atlas parity: the `typeName` aggregation counts every matched type, so the classic
Atlas `SearchAggregatorImpl` surface is the parity oracle and stripping it there
is a real deviation with a parity cost. The webapp already owns the "what a person
can create" set in the icon map and already filters facet rows there (`applyFacets`
drops non-string entries today). Filtering the display set in the store keeps the
parity answer intact, reuses the boundary the editor proved, and needs no
`deviations.md` row. The spec's Deviations clause stands only if the seam later
moves into the door.

**Alternatives considered.** _Filter in the door._ It is one filter for every
consumer, but it breaks the facet-count parity the 14.x corpus freezes and needs a
DV row. _Name an allow-list of internal prefixes._ The store filter is a deny by
icon-map membership, which is the same rule the picker uses. A prefix test would
drift from the metamodel as types are added. The icon map is the source of truth
for "a type a person sees".

## DD-954. An empty facet keeps its title with an empty body

- **Status:** Proposed
- **Increment:** 7.60
- **Date:** 2026-12-02
- **Supersedes:** –

**Decision.** The results sidebar renders a facet the door returned empty as its
title over the legacy empty body, and keeps the "No filters available" twin only
for the case where every facet is empty. This narrows SDX-03's "empty facets are
not rendered" rule and is a deliberate deviation from the legacy `FilterService`,
which drops an empty facet (SDX-03, the ported rule). It is recorded in
`deviations.md` when the increment lands.

**Why.** The reviewer read the sidebar as a missing feature because, for the
queries they ran, the facets the corpus does not populate (`owner`, `serviceType`)
came back empty and, per the dropped-facet rule, the column collapsed to the
legacy no-filters text. The column looked broken when it was correct-but-empty.
Aurelius chooses to keep the title with an empty body so the person sees the
filter exists and has nothing to choose. The legacy drops it, so this is a
product choice for legibility, not a parity restore, and it earns a DV row.

**Alternatives considered.** _Keep the legacy drop rule._ That is what the
reviewer mistook for a bug, so the increment rejects it. _Populate the demo owners
so no facet is empty._ That hides the layout behind the sample data and does
nothing for a real store where an owner genuinely has no value.
