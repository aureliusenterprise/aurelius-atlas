# 16.9a Design decisions

## DD-1066 — A hybrid score multiplies by the tier and balances normalized text and meaning

- **Status:** proposed
- **Date:** 2026-12-23
- **Relates to:** HYB-02, HYB-03, HYB-04, HYB-05; supersedes DD-442's weight for the search door

16.4 kept 11.4's sum: text score plus 10 times the vector similarity (DD-442). The two parts were on
different scales. The text score (BM25) is unbounded. The similarity lies in the narrow band the model
answers: with `multilingual-e5-small`, every spl-dev entity lies between 0.88 and 0.93 of the query
`afvalbak`. So the weight added about nine points to any near neighbour, more than any text score.

The new score puts both parts on the same scale before it weighs them:

- The text score is divided by the query's best text score.
- The similarity is rescaled over the meaning candidates, so the nearest scores 1 and the farthest 0,
  whatever band the model answers in.
- The tier multiplies the whole sum, so a tier changes how much both kinds of match count for that type.
- An exact name adds a bonus inside the text part, so a name equal to the query wins within its tier.

Every part is a factor the tenant tunes (RNK-02), and no number of places is kept for either kind of match.

**Alternatives.**

- Fixed groups and places, the first draft of this spec: an exact name first, then the other word matches,
  then 20 meaning matches. It is predictable, but it cannot be tuned. A strong meaning match of a dataset
  can never pass a weak word match of a field.
- Reciprocal rank fusion. Elasticsearch's `rrf` retriever is refused by the install's `basic` licence
  ("non-compliant for Reciprocal Rank Fusion"), and fusing ranks gives no place to the tiers.
- Raw similarity with a smaller weight: the band differs per model, so the weight would need retuning
  whenever the model changes.

**Consequences.**

- The rescaling makes the nearest candidate score 1 even when nothing is close. `semanticMinimum` and
  `semanticWeight` bound what such an entity can reach.
- 11.6's cut-off on the raw similarity can later narrow the candidates.

## DD-1067 — Three requests: the candidates, the best text score, one query of native clauses

- **Status:** proposed
- **Date:** 2026-12-23
- **Relates to:** HYB-02 to HYB-08

1. A kNN search with the door's holds and the request's filters, `k` set to `semanticCandidates`. It
   answers the guids and their kNN scores, `(1 + cosine) / 2`, a monotone image of the similarity, so the
   rescale of HYB-02 gives the same meaning scores. Skipped when `semanticCandidates` or `semanticWeight` is 0.
2. The keyword text clause alone, with the same holds and filters, at `size: 1`. Its first hit's score is
   the best text score. Skipped when `textWeight` is 0.
3. One search of the entity index. It is a `function_score` over a `bool`:

    - `filter`: the holds, the filters, and a `should` of the text clause and an `ids` clause over the
      candidates whose meaning score reaches `semanticMinimum`. Which entities are answered is decided
      here, and a filter adds nothing to the score.
    - `should`: the text clause boosted by `textWeight / best text score`; a `constant_score` over a
      case-insensitive `term` on each name path, boosted by `textWeight × exactNameBonus`; and one
      `constant_score` per candidate, boosted by `semanticWeight × meaning score`. Elasticsearch adds the
      scores of a `bool`'s matching `should` clauses, which gives HYB-04's sum.
    - The `function_score` holds one function per tier: a `terms` filter on the tier's types, weighted by the
      tier's multiplier, with `score_mode: first` and `boost_mode: multiply`. Its `min_score` leaves out an
      entity that scores 0 (HYB-05) from the hits, the total and the aggregations alike.

    The aggregations ride this query, so the facets count every answered entity (HYB-06). Paging is
    Elasticsearch's own `from` and `size` (HYB-08), sorted by `_score` and then `guid`.

**Alternatives.**

- A Painless `script_score`, the first draft of this record. It is one formula in one place, but the door's
  unit tests run on the in-memory fake client, which cannot run Painless. A script would leave the ranking
  tested only on a live Elasticsearch. The query above uses clauses the fake can model, and the e2e suite
  proves the same query on a real Elasticsearch.
- Merging and paging the answers in Python: the facets would then need yet another request over the union,
  and paging would need every word match in memory.

**Consequences.**

- Two more Elasticsearch requests per hybrid search, both small: a kNN of at most 200, and one hit.
- A query of up to 200 `constant_score` clauses, well under Elasticsearch's clause limit.
- The fake client learns `constant_score`, `function_score` (filter weights, `first`, `multiply`,
  `min_score`), the `boost` of `bool` and `simple_query_string`, and a case-insensitive `term`.

## DD-1068 — The tiers are a table in the core library; their multipliers are the tenant's

- **Status:** proposed
- **Date:** 2026-12-23
- **Relates to:** HYB-01, RNK-02, RNK-03

The tiers name the m4i model's types, which ship with the server (`m4i_models_enabled`). A table next to
the door's other per-model knowledge (`CATALOGUE_TYPE_PREFIX`, DD-1031) keeps the grouping reviewable and
tested. What a tenant tunes is how much each tier counts. A type the table does not name falls in tier 3,
so a new model type can be found at once. RNK-03 answers each tier's types, so the admin tab shows what a
multiplier moves.

**Alternatives.** A multiplier per type: finer, but a dozen factors with no guidance, and every new type would
need one. Tiers that each tenant assigns: more to explain and to validate, for a need nobody has stated.

## DD-1069 — The factors are a document in a per-tenant index, read through a cache

- **Status:** proposed
- **Date:** 2026-12-23
- **Relates to:** RNK-01, RNK-04, RNK-05, RNK-07

The type alias vocabulary set the pattern (7.72): one index per tenant, `<prefix>-type-aliases`, opened
with the tenant's other stores (`open_stores`) and read through a cached view. The ranking follows it with
`<prefix>-search-ranking`, holding one document with the id `ranking`. `DELETE` removes the document rather
than storing the defaults, so a later change of a default reaches every tenant that never tuned.

The cache holds the factors for at most 30 seconds and reloads at once after a write on the same replica,
so a search does not read the index each time and other replicas follow within RNK-07's bound.

**Alternatives.** A field on the tenant's document in `aurelius-atlas-tenants`: provisioning owns that
document, and a write from the admin tab would race the tenant command. A server setting: one value for
every tenant, and changing it needs a redeploy.

## DD-1070 — `atlas-admin` tunes the ranking

- **Status:** proposed
- **Date:** 2026-12-23
- **Relates to:** RNK-06

The ranking changes what every user of the tenant finds first, which is a tenant-wide setting like the
import and purge that `atlas-admin` already grants. A new role would need a Keycloak group per tenant, the
tenant command's roster and the realm files to change, for a setting that few people edit. The new privilege
`SEARCH_RANKING_MANAGE` keeps the check in the server's privilege table, so a later role can take it over
without changing the routes.
