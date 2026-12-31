# 16.10a The search door counts and filters by source and by related entity

- **Status:** proposed
- **Pull request:** pending
- **Records:** DD-1090 to DD-1092. Relies on AVR-03, AVR-05, AVR-08, AVR-14, VSR-01, VSR-11 to VSR-13,
  AVS-02, LAS-03, LAS-05, HYB-06, ASV-04. The results sidebar that shows the new facets is 16.10b.

## Why

The legacy results sidebar had a section per kind of related entity. A search for a technical term listed the
data entities, systems and collections its matches belong to, each with a count, and a tick narrowed the
results to one of them. It also split the matches into Technical and Business.

The search door cannot do this yet. Every entity's search document already stores what the sidebar needs: its
source type (LAS-03) and the names and GUIDs of its related domains, entities, datasets, systems, collections
and people (LAS-05). The door's field table (AVR-03) names none of them, so no facet can count them and no
filter can narrow by them.

## Scope

| Carrier                                                             | What lands                                                        |
| ------------------------------------------------------------------- | ----------------------------------------------------------------- |
| `libs/python/aurelius-atlas-core` (`view_search.py`)                | The new door fields, their facets and their filters               |
| `libs/angular/aurelius-atlas-data-access` (the search door's types) | The facet entry's optional `guid`, the new facet and filter names |
| Tests in core and the server                                        | Each rule id below, and an Elasticsearch test of the facets       |

| Not delivered                                      | Where                                                                    |
| -------------------------------------------------- | ------------------------------------------------------------------------ |
| The sidebar sections and their ticks               | 16.10b                                                                   |
| A facet over an entity's data attributes or fields | Not planned: the legacy sidebar had none, and a search lists them itself |
| Self-faceting (a facet ignoring its own filter)    | Not planned: counts narrow with every filter, as DV-143 records          |

## Semantics

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                                                                        |
| ------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| RLF-01 | The door accepts `sourceType` as a facet and filter name. It reads the document's source type: `Technical` or `Business` (LAS-03). An entity with an empty source type, or without a document, counts in no `sourceType` entry, and a filter of `sourceType` never matches it.                                                                                                                              |
| RLF-02 | The door accepts six **relation names** as facet and filter names: `related.dataDomain`, `related.dataEntity`, `related.dataset`, `related.system`, `related.collection` and `related.person`. Each reads the document's GUID list of that relation (LAS-05): `deriveddatadomainguid`, `deriveddataentityguid`, `deriveddatasetguid`, `derivedsystemguid`, `derivedcollectionguid` and `derivedpersonguid`. |
| RLF-03 | A relation facet counts, for each related entity, the matched entities that list it, and answers one entry per related entity as `{value, count, guid}`: `guid` is the related entity's GUID, and `value` its name as the matched entities' documents list it. Two related entities with the same name are two entries. Entries are ordered by count, descending, then by `value` and `guid`, ascending.    |
| RLF-04 | A filter of a relation name takes GUIDs: a value or a list matches the entities that list any of them in that relation, and AVR-03's `all`, `any` and `none` combine them as for every other field. A GUID that no entity lists matches nothing; it is not refused.                                                                                                                                         |
| RLF-05 | The new facets follow AVR-05 and VSR-13: `size` 1 to 250, 10 by default; an empty list is left out. They count in every mode what the mode's `total` counts: the keyword matches, the kNN hits of a `semantic` search (ASV-04), every answered entity of a `hybrid` search (HYB-06).                                                                                                                        |
| RLF-06 | The door holds only the `m4i_` entities (AVR-14): a related entity of another type is never an entry, and a filter naming one matches nothing.                                                                                                                                                                                                                                                              |
| RLF-07 | No other answer changes. `typeName`, `typeAlias`, `status`, `owner` and `serviceType` answer as before (VSR-01, VSR-11), the cards are unchanged (AVS-01, AVS-02), and no Apache Atlas or App Search answer changes (AVR-12).                                                                                                                                                                               |

The facet entry's `guid` is new. Entries of every other facet answer as before, without it.

## Java origin

Not a port. The search door and its facets are Aurelius's own (ADR 064, 16.2). Apache Atlas 2.4.0's quick
search has no relation facets.

The Aurelius origin is the legacy webapp's facet request: `entity-search.service.ts`'s `ENTITY_SEARCH_FACETS`
asks App Search for `sourcetype`, `supertypenames` and `deriveddatadomain`, `deriveddataentity`,
`deriveddataset`, `derivedsystem`, `derivedcollection` and `derivedperson`, each of size 100.

## Deviations

None from Apache Atlas: no Atlas answer changes (RLF-07).

Against the Aurelius product: the legacy facets counted relation names, so two related entities of the same
name merged into one entry, and a tick filtered by name. Here an entry and a filter are one related entity,
by GUID (DD-1091). 16.10b records this as DV-223 with the sidebar that shows it.

## Acceptance

- Unit tests in `libs/python/aurelius-atlas-core/tests` pin:
    - the field table's new names and paths (RLF-01, RLF-02);
    - the request body of each new facet and filter, alone and combined with `typeName` (RLF-03, RLF-04);
    - the answer's entries, two same-named related entities included (RLF-03);
    - an unknown relation name refused, as any unknown field is (AVR-03).
- Server tests pin the facets through `POST /api/aurelius/v1/search` and the unchanged answers (RLF-07).
- An Elasticsearch test stores two data entities named `Orders` (different GUIDs), a system, and fields under
  them. A search counts both `Orders` entries apart, and a filter of one GUID answers only its fields. A
  hybrid search's relation counts are the same on page 1 and page 2 (RLF-05, HYB-06).
- `uv run aurelius-atlas-trace check` reports no gap for RLF-01 to RLF-07.
