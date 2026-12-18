# 16.8 The search door finds a part of a word

- **Status:** in review
- **Pull request:** [#562](https://github.com/aureliusenterprise/aurelius-atlas/pull/562)
- **Records:** DD-1032 (a query word of three letters or more also matches inside a name or qualified name;
  amends AVR-04 in place). Relies on AVR-04 (the query's whole words, DD-525), ASV-01 (the door's modes) and
  DD-092 (a search keyword field and its analysed `.text` sub-field).

## Scope

The webapp's search bar found an entity only by a whole word of its name: `tes` and `est` did not find
`test`. The door matched the query with a `simple_query_string` over the analysed `.text` sub-fields, which
hold whole words, and that query reads only a trailing `*`, so even a rewritten query could not reach
`est` inside `test`.

This increment adds a match inside the value, on the view search door (`POST /api/aurelius/v1/search`):

- a query word of three letters or more is also matched anywhere inside a name or a qualified name, in any
  case,
- in the keyword mode and the text half of the hybrid mode; the semantic mode matches meaning, not words,
  and is unchanged,
- a whole word still ranks above a part of one.

This increment does not change:

- the Atlas REST search and the App Search engine: they match whole words, as Atlas does,
- the description: it keeps whole words, since a part of a word in prose matches too much (`est` in every
  `interest`),
- the index: the match reads the keyword copy every name already has, so nothing is reindexed.

## Semantics

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| AVR-15 | In the keyword and hybrid modes, each word of the query of at least three word characters also matches an entity whose name or qualified name holds it anywhere, in any case. A word is a run of word characters, as the analysed field reads one, so a typed `*` or `?` never widens the match. An entity matching the whole word scores above one matching only a part of it: the part adds a fixed score below the whole word's. Shorter words, the description and the other fields match as AVR-04 says. |

## Java origin

Not a port: the view family is Aurelius's own surface (ADR 064). Apache Atlas's basic search, which the
Atlas REST API keeps, is unchanged.

## Deviations

None against Apache Atlas. Against 16.2: AVR-04's whole words gain the part-of-a-word match for names
(DD-1032), recorded there.

## Acceptance

- `libs/python/aurelius-atlas-core/tests/test__view_search.py`: `tes`, `est` and `TES` find `test` inside a
  name and inside a qualified name; the description keeps whole words; `test` ranks the whole word first;
  `te` finds nothing; `te*` keeps its prefix meaning (AVR-15). The fragments and their paths.
- `tests/test__es_clauses.py`: the wildcard clause, case-insensitive, its own wildcard characters escaped.
- `apps/aurelius-atlas-server/e2e/test__view_family_e2e.py`: a piece from inside a name, in either case,
  finds the entity on Elasticsearch itself, not the fake.
- `apps/aurelius-atlas-webapp/e2e/test__aurelius_atlas_webapp.py`: a piece typed in the hero's search field,
  in capitals, finds the entity.
