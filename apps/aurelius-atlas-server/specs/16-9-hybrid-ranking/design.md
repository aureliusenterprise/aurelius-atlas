# 16.9 Design decisions

## DD-1066 — A hybrid search orders by groups and tiers, not by adding scores

- **Status:** proposed
- **Date:** 2026-12-23
- **Relates to:** HYB-05, HYB-06; supersedes DD-442's weight for the search door

16.4 kept 11.4's sum: text score plus 10 times the vector similarity (DD-442). The sum assumes that the
similarity spreads the entities apart. With `multilingual-e5-small` it does not. On spl-dev every entity
lies between 0.88 and 0.93 of the query `afvalbak`, so the weight adds 8.8 to 9.3 to any entity among the
nearest, more than any text score. The nearest by meaning therefore always fill the first page.

The door now orders by what a user can act on. A name equal to the query first. Then the other word
matches. Then what only the meaning found. The quality types come last whatever matched. Within each
group the tier decides, and the scores only break ties.

**Alternatives.**

- A smaller weight, or a similarity rescaled to the band the model answers. That needs tuning per model and
  per catalogue, and still lets a near neighbour outrank an exact name.
- Reciprocal rank fusion. Elasticsearch's `rrf` retriever needs a licence the stack does not carry, and
  fusing two rankings still gives no place to the tiers.
- A boost per type added to the score. Text scores are unbounded, so no boost keeps a tier above the next
  for every query.

**Consequences.** The order is predictable and testable: the `afvalbak` case becomes a test. A word that
only a field's description holds still ranks that field below every dataset matching the word. That is the
intent of the tiers.

## DD-1067 — Two requests: the meaning set first, then one query with a scripted sort

- **Status:** proposed
- **Date:** 2026-12-23
- **Relates to:** HYB-01, HYB-02, HYB-03, HYB-06, HYB-08

1. A kNN search with the door's holds and the request's filters, tier 4 left out, and `k` set to the
   meaning size. It answers the guids and their similarities only (`_source: false`).
2. One search of the entity index, with `filter` holding the holds and filters. `must` is a `bool` with
   two `should` clauses: the keyword mode's text clause (AVR-04, AVR-15, without the type fields, HYB-07),
   and an `ids` clause over the meaning set at boost 0. A meaning match so scores 0, and a word match more.
   The aggregations ride this query, so the facets count the union (HYB-02).

    The sort is: a Painless script giving the group (HYB-06) from the type's tier (a parameter map of type
    name to tier), the name keyword values compared with the lower-cased query (a parameter list of the name
    paths), and whether `_score` is above 0; a script for the tier; `_score` descending; a script reading the
    similarity from a parameter map of guid to similarity (missing as -1); `guid` ascending. Paging is
    Elasticsearch's own `from` and `size` over this sort (HYB-08).

The tier map is built from the registry on each request: every entity type the door holds, each mapped to
its tier by HYB-04.

**Alternatives.** Merging and paging the two answers in Python: the facets would then need a third request
over the union, and paging would need every word match in memory. A `function_score` with fixed offsets per
group: text scores are unbounded, so an offset cannot keep the groups apart.

**Consequences.** One more Elasticsearch request per hybrid search, a kNN of at most 100. Script sorts read
doc values only, and every name and type field is a keyword with doc values (the `search.keyword.*`
template).

## DD-1068 — The tiers are a table in the core library, not a setting

- **Status:** proposed
- **Date:** 2026-12-23
- **Relates to:** HYB-04

The tiers name the m4i model's types, which ship with the server (`m4i_models_enabled`). A table next to
the door's other per-model knowledge (`CATALOGUE_TYPE_PREFIX`, DD-1031) keeps the rule reviewable and
tested. A setting would be one more value per install to keep in step with the model. A type the table
does not name falls in tier 3, so a new model type is findable at once and never outranks the datasets.

**Consequences.** Changing a tier is a code change with a test. A per-tenant ranking is out of scope.

## DD-1069 — The meaning set has a fixed size of 20, a setting, and leaves out tier 4

- **Status:** proposed
- **Date:** 2026-12-23
- **Relates to:** HYB-02, HYB-03

The size no longer follows `offset + limit` (ASV-05). So the total and the facets stay the same from page to
page, and a page deep in the word matches does not drag more neighbours in. Twenty is two pages of the
webapp's ten: enough to add what the words miss, few enough that the facets mostly show the word matches.
The setting (0 to 100) lets an install tune it, and 0 gives the word matches alone.

The quality types are left out of the meaning set because a user can rarely act on a rule found only by
meaning. The word matches still find them (HYB-06's group 4).

**Consequences.** Without a cut-off (11.6), the twenty nearest are added even when none is close. They rank
in group 3, after every word match of tiers 1 to 3, so they never hide what the words found.
