# 7.60 The results sidebar keeps its filters and stops listing internal types

- **Status:** in progress
- **Pull request:** [#516](https://github.com/aureliusenterprise/aurelius-atlas/pull/516)
- **Records:** DD-953, DD-954 (here). New rule ids SDX-10 and SDX-11. SDX-03
  amended in place (7-4b's spec: an empty facet the answer named keeps its
  title) and DV-210 added to the deviations ledger. Cites SDX-04 (the type
  facet is interactive) and EDT-04/MMS-07 (the icon-map metamodel boundary).

## Scope

Two facets reports came from the deployed webapp's results page
(`search/results`).

1. "Filters on the left side of the results are missing." The sidebar renders the
   four facets the door is asked for (`typeName`, `status`, `owner`,
   `serviceType`, `search.store.ts` `request`). On a query whose answer has no
   owner set and one type, three of the four come back empty and the store drops
   every empty facet (SDX-03), so the column reads as the legacy "No filters
   available" twin even though a `status` of ACTIVE and a handful of owners do
   exist for other queries. The reviewer read the empty column as a lost feature.
2. "In the search facets there are several types starting with an `_`, which
   should be filtered out." The type facet counts every matched entity's type,
   and the Atlas internal types and the base-model supertypes a person never
   creates surface as rows there, the way the create picker already hides them
   (EDT-04, the icon-map boundary).

It does **not** deliver: a new facet the legacy never had, a change to what a tick
filters (SDX-04/07), the classic quick-search facets (a different door), or the
editor (7.61).

## Semantics

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                                        |
| ------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| SDX-10 | The type facet lists only the types a person can meaningfully filter: the metamodel types the create picker shows (the icon-map boundary, EDT-04/MMS-07). The Atlas internal types (`_`/`__` prefixed) and the base-model supertypes (`Asset`, `DataSet`, `Process`, `Referenceable`) do not appear as type-facet rows. A tick of a listed type filters as before (SDX-04). |
| SDX-11 | A facet that the answer returns empty keeps its title and shows the legacy empty body ("No values" / the read-only empty state), so a person sees the filter exists and simply has nothing to pick, rather than the whole column collapsing to "No filters available". The column collapses to that legacy twin only when every facet is empty.                             |

## Java origin

Apache Atlas 2.4.0's `FilterService` and `SearchAggregatorImpl` render the facets
the answer carries (`__typeName`, `__state`, `Asset.owner`, `ServiceType`). The
port already exists and is specced (SDX-01..09, QSR-03/QSR-04, DD-426). This
increment narrows which type values the sidebar shows and how an empty facet
renders, so `java-map.md` gains no row.

## Deviations

DV-210: a facet the answer left empty keeps its title over an empty body, where
the legacy `FilterService` drops it. The collapsed "No filters available" twin
survives for the case where no facet has a value at all.

SDX-10 is no deviation: the type filter runs in the webapp store (DD-953), so
the door's `facets.typeName` answer stays exactly what Atlas counts. Had the
seam been the door, dropping internal and base-model types there would have
been a deviation from the facet-count parity the 14.x corpus freezes — the
column would have answered differently for every consumer, not just this one.

## Acceptance

- `apps/aurelius-atlas-webapp/src/app/search/search.store.spec.ts` — an answer
  whose facet rows include an internal (`__`-prefixed) type or a base supertype
  renders neither in the type facet (SDX-10), while a metamodel type still ticks
  and filters (SDX-04).
- the results component spec — an answer with `status` present and `owner`/
  `serviceType` empty renders the `status` facet and the empty facets' titles with
  their empty bodies, and shows "No filters available" only when all are empty
  (SDX-11).
- the core unit tests (level 0) pin the door's facet answer if SDX-10 lands there.
- Run: `nx test aurelius-atlas-webapp -c ci`; if SDX-10 lands in the door,
  `uv run pytest libs/python/aurelius-atlas-core/tests` for the facet answer.
