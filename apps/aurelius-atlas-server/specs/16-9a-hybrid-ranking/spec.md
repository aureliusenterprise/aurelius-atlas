# 16.9a A hybrid search ranks by the tenant's factors: type tiers balanced with meaning

- **Status:** in progress
- **Pull request:** pending
- **Records:** DD-1066 to DD-1070. Supersedes ASV-05 (16.4) for the search door. Relies on AVR-04, AVR-07,
  AVR-08, AVR-14, AVR-15, ASV-01 to ASV-04, ASV-06 to ASV-10, TEN-05, DD-442, DD-1031, DD-1032. The admin tab
  that edits the factors is 16.9b.

## Why

On the AKS install, a hybrid search for `afvalbak` in spl-dev does not show the two concepts named exactly
`Afvalbak` (an `m4i_data_entity` and an `m4i_dataset`) on the first page. Both are active and indexed, and
the keyword mode puts them first and second. The hybrid mode (ASV-05) adds 10 times the vector similarity
to the text score, but only for the `offset + limit` entities nearest by meaning. The embedding model
(`multilingual-e5-small`) gives every entity a similarity between 0.88 and 0.93 to that query, so those ten
nearest score about 9.2 or more from the vector alone. The best text match scores 3.72, so the two
concepts are 11th and 12th. By meaning alone they rank 53rd and 91st of 133.

Two more problems come from the same rule:

- The answer's total and facets count the text matches plus the nearest `offset + limit`. So they change
  with the page, and a facet cannot show all the matches for the words.
- Every type ranks alike. A data quality rule or a field crowds out the datasets and data entities a user
  looks for.

What matters most differs per tenant and per catalogue. So the balance is a set of factors that each
tenant's administrator tunes, not a fixed order.

## Scope

| Carrier                                                                                                | What lands                                                                                     |
| ------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------- |
| `libs/python/aurelius-atlas-core` (`view_search.py`, `app_search_query.py`, a new `search_ranking.py`) | The tiers, the score, the population query; the ranking store                                  |
| `apps/aurelius-atlas-server` (`routes/`, `authorization.py`, `tenant_stores.py`)                       | `GET`, `PUT` and `DELETE /api/aurelius/v1/search/ranking`; the privilege; the per-tenant index |
| Tests in both projects                                                                                 | Each rule id below, and the `afvalbak` case as an Elasticsearch test                           |

| Not delivered                                              | Where                                                   |
| ---------------------------------------------------------- | ------------------------------------------------------- |
| The admin tab that edits the factors                       | 16.9b                                                   |
| A preview that ranks a query with unsaved factors          | A later increment, if tuning by saving proves too slow  |
| Moving a type to another tier                              | Not planned: the tiers are fixed (DD-1068)              |
| A change to the `keyword` or `semantic` mode               | Not planned: ASV-02 to ASV-04 stand                     |
| A change to 11.4's `POST /api/aurelius/v1/search/semantic` | Not planned: SBM-03 and its weight stand there (ASV-10) |

## Semantics

### The ranking factors

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                                      |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| RNK-01 | Each tenant has one set of **ranking factors**, kept in its own index `<tenant prefix>-search-ranking`. A tenant whose index holds none ranks with the defaults. With tenancy off the install has one set, as it has one catalogue.                                                                                                                                       |
| RNK-02 | The factors, their defaults and bounds: `tierMultipliers`, one per tier (HYB-01): tier 1 `1.0`, tier 2 `0.7`, tier 3 `0.4`, tier 4 `0.1`, each from 0 to 10. `textWeight` `1.0`, from 0 to 10. `exactNameBonus` `1.0`, from 0 to 10. `semanticWeight` `0.6`, from 0 to 10. `semanticCandidates` `50`, a whole number from 0 to 200. `semanticMinimum` `0.5`, from 0 to 1. |
| RNK-03 | `GET /api/aurelius/v1/search/ranking` answers `{factors, defaults, tiers}`: the tenant's factors, the defaults of RNK-02, and the types of each tier as HYB-01 assigns them for the tenant's registry, each tier's types sorted by name. `m4i_referenceable`, the model's common supertype that no entity has, is in no list.                                             |
| RNK-04 | `PUT /api/aurelius/v1/search/ranking` takes a whole set of factors and stores it, then answers as RNK-03. A body with a missing, unknown or out-of-bounds factor is refused with 400 in the Aurelius error shape, one message per problem, and stores nothing.                                                                                                            |
| RNK-05 | `DELETE /api/aurelius/v1/search/ranking` removes the tenant's factors, so it ranks with the defaults again, and answers as RNK-03.                                                                                                                                                                                                                                        |
| RNK-06 | The three routes need the privilege `SEARCH_RANKING_MANAGE`, which the role `atlas-admin` grants. With tenancy on that is the tenant's `/atlas-admin` group (TEN-05); an operator outside the operator organization holds only `atlas-read` (TEN-06) and is refused. Without the privilege the answer is 403.                                                             |
| RNK-07 | A stored change ranks the tenant's next hybrid search on every server replica within 30 seconds. The search reads the factors from a cache that reloads on a write and at least every 30 seconds.                                                                                                                                                                         |

### The hybrid score

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| HYB-01 | Every catalogue type has a **tier**: 1, `m4i_dataset` and `m4i_data_entity`; 2, `m4i_data_attribute` and `m4i_field`; 4, `m4i_data_quality`, `m4i_gov_data_quality` and `m4i_dq_score`; 3, every other type the door holds (`m4i_generic_process`, `m4i_data_domain`, `m4i_collection`, `m4i_system`, `m4i_person`, `m4i_source`, and any type added later). A subtype takes the tier of the nearest type above it that this rule names. Atlas's own supertypes (`DataSet`, `Process`) give no tier, so the quality types, which are `DataSet` subtypes like `m4i_dataset`, stay in tier 4. |
| HYB-02 | The **meaning candidates** are the `semanticCandidates` entities nearest to the query's embedding. They are drawn from those the door holds (AVR-14) and the filters allow. An entity's **meaning score** is its cosine similarity rescaled over the candidates: `(similarity − lowest) / (highest − lowest)`, 1 when all are equal, 0 outside the candidates.                                                                                                                                                                                                                              |
| HYB-03 | An entity's **text score** is the `keyword` mode's score for the same query (AVR-04, AVR-15, HYB-07) divided by the highest such score of the query and filters, so it lies between 0 and 1; 0 when the keyword mode does not match it. Its **exact name** value is 1 when one of its name values (the door's `name` field) equals the query, both trimmed and compared without regard to case, and 0 otherwise.                                                                                                                                                                            |
| HYB-04 | An entity's **score** is `tierMultiplier × (textWeight × (text score + exactNameBonus × exact name) + semanticWeight × meaning score)`, with the tenant's factors (RNK-01) and the multiplier of the entity's tier.                                                                                                                                                                                                                                                                                                                                                                         |
| HYB-05 | A `hybrid` search answers every entity the keyword mode matches, and every meaning candidate whose meaning score is at least `semanticMinimum`; each entity once. An entity whose score is 0 is not answered. The answer orders them by score, descending, then by `guid`, ascending. No number of places is kept for either kind of match.                                                                                                                                                                                                                                                 |
| HYB-06 | The answer's `total` counts every entity HYB-05 answers, and every facet AVR-08 answers counts over all of them. Both are the same for every `offset` and `limit` of one query and one set of filters.                                                                                                                                                                                                                                                                                                                                                                                      |
| HYB-07 | A type is never an answer. The door holds no type definition and no type outside `m4i_` (AVR-14 stands). In this mode, a query word that matches only an entity's type (its `typeName` or `superTypeNames`) does not give it a text score.                                                                                                                                                                                                                                                                                                                                                  |
| HYB-08 | `offset` and `limit` page through HYB-05's order. AVR-07's bounds and ASV-08's window (`offset + limit` at most 1,000) hold. A page past the end answers no cards, with HYB-06's total and facets.                                                                                                                                                                                                                                                                                                                                                                                          |
| HYB-09 | ASV-06, ASV-07 and ASV-09 hold for this mode: a query is required, `_score desc` is the only sort, and a missing or unreachable embedder answers 404 or 503 as before. The `keyword` and `semantic` modes answer exactly as before (ASV-02 to ASV-04). The door no longer reads `AURELIUS_ATLAS_SERVER_HYBRID_VECTOR_WEIGHT`; 11.4's endpoint still does.                                                                                                                                                                                                                                   |

With the defaults, the `afvalbak` case ranks as follows:

- The `m4i_data_entity` scores `1.0 × (1.0 × (1 + 1.0 × 1))` = 2.0.
- The `m4i_dataset` scores `1.0 × (0.27 + 1.0)` = 1.27.
- The best field, matched on a part of a word and nearest by meaning, scores `0.7 × (0.13 + 0.6 × 1)` = 0.51.
- A quality rule named `Afvalbak` scores `0.1 × 2` = 0.2.

ASV-05 no longer describes the door's hybrid mode; HYB-01 to HYB-08 replace it there. The 16.4 spec has a
note that points here, and its rule text stays as written.

## Java origin

Not a port. The search door, its meaning modes and the ranking factors are Aurelius's own (ADR 064, 16.2,
16.4). Apache Atlas 2.4.0 has no hybrid search.

## Deviations

None from Apache Atlas: no Atlas answer changes (ASV-10).

## Acceptance

- Unit tests in `libs/python/aurelius-atlas-core/tests` pin:
    - the tier table (HYB-01), including a `DataSet` subtype and a subtype of a named type;
    - the rescaling and the score (HYB-02 to HYB-04);
    - the bounds of the factors (RNK-02);
    - the request bodies the door sends (HYB-05, HYB-07, HYB-08).
- Server tests pin:
    - the three routes with their refusals and privilege (RNK-03 to RNK-06);
    - a write that reaches the cache (RNK-07);
    - a tenant's factors that rank only that tenant's search (RNK-01).
- An Elasticsearch test in the server's suite stores the `afvalbak` case with fixed vectors:
    - an `m4i_data_entity` and an `m4i_dataset` named `Afvalbak`;
    - 30 `m4i_field`s whose vectors are nearer the query vector and whose descriptions mention `afvalbak`;
    - an `m4i_gov_data_quality` named `Afvalbak`;
    - a process near the query by meaning only.

    With the defaults, the answer lists the entity and the dataset first and the quality rule after the
    fields. With tier 2's multiplier raised to 5, the fields come first. The `typeName` facet counts every
    answered entity, the same on page 1 and page 3 (HYB-06).

- Tests that name ASV-05 move to name HYB rules. `uv run aurelius-atlas-trace check` reports no gap for
  RNK-01 to RNK-07 and HYB-01 to HYB-09.
- On the AKS install, recorded in the PR: the hybrid search for `afvalbak` in spl-dev shows the two concepts
  first.
