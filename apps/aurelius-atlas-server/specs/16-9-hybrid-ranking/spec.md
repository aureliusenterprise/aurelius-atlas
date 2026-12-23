# 16.9 A hybrid search: the words find, the meaning adds, the important concepts come first

- **Status:** planned
- **Pull request:** pending
- **Records:** DD-1066 to DD-1069. Supersedes ASV-05 (16.4) for the search door; relies on AVR-04, AVR-07,
  AVR-14, AVR-15, ASV-01 to ASV-04, ASV-06 to ASV-10, DD-442, DD-596, DD-597, DD-1031, DD-1032

## Why

On the AKS install, a hybrid search for `afvalbak` in spl-dev does not show the two concepts named exactly
`Afvalbak` (an `m4i_data_entity` and an `m4i_dataset`) on the first page. Both are active and indexed, and
the keyword mode puts them first and second. The hybrid mode (ASV-05) adds 10 times the vector similarity
to the text score, but only for the `offset + limit` entities nearest by meaning. The embedding model
(`multilingual-e5-small`) gives every entity a similarity between 0.88 and 0.93 to that query, so those ten
nearest score about 9.2 or more from the vector alone. The best text match scores 3.72, so the two
concepts are 11th and 12th. By meaning alone they rank 53rd and 91st of 133. The vector score hardly tells
the entities apart, yet it decides the first page.

Two more problems come from the same rule:

- The answer's total and facets count the text matches plus the nearest `offset + limit`. So they change
  with the page, and a facet cannot show all the matches for the words.
- Every type ranks alike. A data quality rule or a field crowds out the datasets and data entities a user
  looks for.

## Scope

The search door's `hybrid` mode (`POST /api/aurelius/v1/search`, ASV-01) gets a new population, count and
order. The webapp sends this mode by default on the AKS install (`defaultSearchMode: hybrid`).

| Carrier                                                                     | What lands                                                           |
| --------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| `libs/python/aurelius-atlas-core` (`view_search.py`, `app_search_query.py`) | The meaning read, the tiers, the group order, the union query        |
| `apps/aurelius-atlas-server` (`routes/view_search.py`, `settings.py`)       | The meaning size setting; the route hands the door its embedding     |
| Tests in both projects                                                      | Each rule id below, and the `afvalbak` case as an Elasticsearch test |

| Not delivered                                              | Where                                                   |
| ---------------------------------------------------------- | ------------------------------------------------------- |
| A change to the `keyword` or `semantic` mode               | Not planned: ASV-02 to ASV-04 stand                     |
| A change to 11.4's `POST /api/aurelius/v1/search/semantic` | Not planned: SBM-03 and its weight stand there (ASV-10) |
| The similarity cut-off for the meaning set                 | 11.6, which applies to HYB-03's set when it lands       |
| A webapp change                                            | Not needed: the answer keeps AVR-08's shape             |

## Semantics

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| HYB-01 | A `hybrid` search answers the union of two sets, each entity once: the **word matches**, every entity the `keyword` mode matches for the same `query` and filters (AVR-04, AVR-15, HYB-07); and the **meaning set** (HYB-03).                                                                                                                                                                                                                                                                                                                                                               |
| HYB-02 | The answer's `total` counts the whole union, and every facet (`typeName`, `status`, `owner`, `serviceType`, `typeAlias` and the rest AVR-08 answers) counts over the whole union. Both are the same for every `offset` and `limit` of one query and one set of filters.                                                                                                                                                                                                                                                                                                                     |
| HYB-03 | The meaning set is the `AURELIUS_ATLAS_SERVER_HYBRID_MEANING_SIZE` entities (default 20, from 0 to 100; the server refuses to start outside that range) nearest to the query's embedding. They are drawn from those the door holds (AVR-14) and the filters allow, leaving out the types of tier 4 (HYB-04). 0 makes the mode answer the word matches alone.                                                                                                                                                                                                                                |
| HYB-04 | Every catalogue type has a **tier**: 1, `m4i_dataset` and `m4i_data_entity`; 2, `m4i_data_attribute` and `m4i_field`; 4, `m4i_data_quality`, `m4i_gov_data_quality` and `m4i_dq_score`; 3, every other type the door holds (`m4i_generic_process`, `m4i_data_domain`, `m4i_collection`, `m4i_system`, `m4i_person`, `m4i_source`, and any type added later). A subtype takes the tier of the nearest type above it that this rule names. Atlas's own supertypes (`DataSet`, `Process`) give no tier, so the quality types, which are `DataSet` subtypes like `m4i_dataset`, stay in tier 4. |
| HYB-05 | An entity is an **exact name match** when one of its name values (the door's `name` field, AVR-04) equals the query, both trimmed and compared without regard to case. A word match that is not an exact name match is a **word match**; an entity of the meaning set that is neither is a **meaning match**.                                                                                                                                                                                                                                                                               |
| HYB-06 | The answer orders the union in four groups, each group whole before the next: (1) exact name matches of tiers 1 to 3; (2) the other word matches of tiers 1 to 3; (3) meaning matches; (4) every entity of tier 4, its exact name matches first. Within a group: tier, ascending; then for word matches the keyword mode's score, descending; then the vector similarity, descending, with an entity outside the meaning set treated as least similar; then `guid`, ascending.                                                                                                              |
| HYB-07 | A type is never an answer. The door holds no type definition and no type outside `m4i_` (AVR-14 stands). In this mode, a query word that matches only an entity's type (its `typeName` or `superTypeNames`) does not make the entity a word match.                                                                                                                                                                                                                                                                                                                                          |
| HYB-08 | `offset` and `limit` page through HYB-06's order. AVR-07's bounds and ASV-08's window (`offset + limit` at most 1,000) hold. A page past the end answers no cards, with HYB-02's total and facets.                                                                                                                                                                                                                                                                                                                                                                                          |
| HYB-09 | ASV-06, ASV-07 and ASV-09 hold for this mode: a query is required, `_score desc` is the only sort, and a missing or unreachable embedder answers 404 or 503 as before. The `keyword` and `semantic` modes answer exactly as before (ASV-02 to ASV-04). The door no longer reads `AURELIUS_ATLAS_SERVER_HYBRID_VECTOR_WEIGHT`; 11.4's endpoint still does.                                                                                                                                                                                                                                   |

ASV-05 no longer describes the door's hybrid mode; HYB-01 to HYB-08 replace it there. The 16.4 spec gets a
note that points here, and its rule text stays as written.

## Java origin

Not a port. The search door and its meaning modes are Aurelius's own (ADR 064, 16.2, 16.4); Apache Atlas
2.4.0 has no hybrid search.

## Deviations

None from Apache Atlas: no Atlas answer changes (ASV-10).

## Acceptance

- Unit tests in `libs/python/aurelius-atlas-core/tests` pin the tier table (HYB-04, including a `DataSet`
  subtype and a subtype of a named type), the group order (HYB-05, HYB-06) and the request bodies the door
  sends (HYB-01, HYB-03, HYB-07, HYB-08).
- An Elasticsearch test in the server's suite stores the `afvalbak` case with fixed vectors: an
  `m4i_data_entity` and an `m4i_dataset` named `Afvalbak`, 30 `m4i_field`s whose vectors are nearer the
  query vector and whose descriptions mention `afvalbak`, a `m4i_gov_data_quality` named `Afvalbak`, and a
  process near the query by meaning only. The hybrid answer lists the entity and the dataset first, then the
  fields, then the process, then the quality rule. Its `typeName` facet counts all of them (HYB-02), the same
  on page 1 and page 3.
- Tests that name ASV-05 move to name HYB-01 to HYB-06. `uv run aurelius-atlas-trace check` reports no gap
  for HYB-01 to HYB-09.
- On the AKS install, recorded in the PR: the hybrid search for `afvalbak` in spl-dev shows the two concepts
  first.
