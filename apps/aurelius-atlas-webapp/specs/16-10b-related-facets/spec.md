# 16.10b The results sidebar filters by source and by related entity

- **Status:** in progress
- **Pull request:** pending
- **Records:** DD-1093 to DD-1095; DV-223. Amends VSR-06 (16.5a) and SDX-12 (7.63). Relies on RLF-01 to
  RLF-07 (16.10a), SDX-04, SDX-06, SDX-07, SDX-10, SDX-11, SDX-13, SDX-14, UIC-33, UIC-34, DD-425, DD-426.

## Why

The legacy results sidebar showed, beside the types, where the matches belong: a section per kind of related
entity (Data Entity, System, Collection and the others), each listing the related entities with a count, and a
Source section splitting the matches into Technical and Business. A person searching for a column could tick
the system or the data entity they meant and see only its matches.

The current sidebar shows Type, which a person can tick, and State, Owner and Service Type, which only count.
16.10a lets the search door count and filter by source and by related entity. This increment brings the legacy
sections back on top of it.

## Scope

| Carrier                                                                                     | What lands                                                                     |
| ------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------ |
| `apps/aurelius-atlas-webapp` (`search/search.store.ts`, `search/results/`)                  | The new sections, their ticks, the request, the dropped sections               |
| `apps/aurelius-atlas-webapp/tests/fixtures/{en-US,nl-NL}.json` and the generated catalogues | The section titles and the source values, in English and Dutch                 |
| Tests                                                                                       | Each rule id below; the sidebar e2e on seeded entities (Source and Type ticks) |

| Not delivered                                   | Where                                                        |
| ----------------------------------------------- | ------------------------------------------------------------ |
| The door's facets and filters                   | 16.10a                                                       |
| The selection in the URL                        | Not planned: the selection stays session state (DD-425)      |
| A search box inside a section with many entries | Not planned: "Show more" reveals the rest, as the legacy did |

## Semantics

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                 |
| ------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| RFS-01 | The sidebar shows these sections, in this order: **Source**, **Type**, **Data Domain**, **Data Entity**, **Dataset**, **System**, **Collection** and **People**. State, Owner and Service Type are no longer shown or asked for.                                                                                                                     |
| RFS-02 | The results store asks the door for `sourceType`, `typeName`, `typeAlias` and the six relation names (RLF-02), each of size 100, in the one request that answers the page (VSR-03).                                                                                                                                                                  |
| RFS-03 | Source lists the `sourceType` entries: `Technical` reads "Technical" / "Technisch" and `Business` reads "Business" / "Zakelijk". Type is unchanged: its type rows and alias rows follow SDX-10, SDX-12 to SDX-14.                                                                                                                                    |
| RFS-04 | Each relation section lists one row per entry of its facet: the related entity's name and its count. Two related entities with the same name are two rows, each its own tick (RLF-03).                                                                                                                                                               |
| RFS-05 | Every row of every section is a checkbox. A section shows five rows and then "Show more" / "Meer weergeven", which reveals the rest and turns into "Show less" / "Minder weergeven" (UIC-34).                                                                                                                                                        |
| RFS-06 | Ticks in one section widen: the results hold the entities that match any of them. Ticks in different sections narrow: the results hold the entities that match every section with a tick. A Source tick filters `sourceType`, a relation tick filters its relation name by the related entity's GUID (RLF-04), and Type ticks filter as SDX-14 says. |
| RFS-07 | Counts narrow with the ticks, in every section (DV-143). A row a section has shown for the current query stays visible with its last count when a narrowed answer no longer carries it, so it can be unticked (SDX-07, DD-426).                                                                                                                      |
| RFS-08 | A relation section with no rows for the current query is not shown. Source and Type keep SDX-11's empty body. When every section is empty, the column shows the legacy "No filters available" twin, as before.                                                                                                                                       |
| RFS-09 | The ticks are session state, as the type ticks are (DD-425): a new search from the hero box clears every tick, a change of search mode keeps them (VSR-09), and the URL holds only the query (DD-219).                                                                                                                                               |

RFS-01 amends VSR-06 (16.5a): the sidebar no longer asks `status`, `owner` and `serviceType`, and every
section is selectable. RFS-02 amends SDX-12 (7.63): the sidebar asks nine facets, not five. The door still
answers the three dropped facets to any client that asks (VSR-01).

## Aurelius origin

The Aurelius 17 app (`.scratch/aurelius`, commit pinned by 7-0):

- `apps/atlas/src/app/search/services/search/entity-search.service.ts`: `ENTITY_SEARCH_FACETS`, the eight
  facets of size 100 the legacy search asked for (`sourcetype`, `supertypenames`, `deriveddatadomain`,
  `deriveddataentity`, `deriveddataset`, `derivedsystem`, `derivedcollection`, `derivedperson`);
- `search/services/filter/filter.service.ts`: empty facets dropped, the rest kept as answered (RFS-08);
- `search/components/filter/facet/` and `check-box/`: the section, its five rows and "Show more", and the
  checkbox row that 7.4b ported as `facet-list` (UIC-33, UIC-34).

The legacy Type section read `supertypenames`. This sidebar keeps 7.60's and 7.63's Type section instead: the
types a person can create, with their aliases (SDX-10, SDX-12).

## Deviations

Against Apache Atlas: none. The Atlas dashboard has no facet sidebar.

Against the Aurelius product, in the [deviations](../../../../docs/architecture/conversion/deviations.md):

- **DV-223**: a relation row is one related entity, counted and filtered by GUID. The legacy counted the
  names, so two related entities of the same name were one row, and a tick filtered by the name (DD-1091).
- **DV-143** stands for the new sections: counts narrow with the ticks, where the legacy App Search kept a
  section's own counts while it had ticks.

## Acceptance

- Unit tests in the webapp pin:
    - the section order and the dropped sections (RFS-01);
    - the request's facets (RFS-02) and its filters for ticks in one and in several sections (RFS-06);
    - the source labels in both languages (RFS-03) and two same-named relation rows (RFS-04);
    - five rows and "Show more" (RFS-05), the seen-row rule (RFS-07), a hidden empty relation section (RFS-08);
    - the ticks cleared by a hero search and kept by a mode change (RFS-09).
- The i18n completeness gate passes with the new keys in both catalogues.
- An e2e scenario on the sample catalogue, signed in as a reader: a search for `employee` shows a Data Entity
  section; ticking one of its rows narrows the results and the counts; unticking restores them.
- On the AKS install, recorded in the PR: the sidebar of a search in the demo tenant shows the legacy
  sections.
