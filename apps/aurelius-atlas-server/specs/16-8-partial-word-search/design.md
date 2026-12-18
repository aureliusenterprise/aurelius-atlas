# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). Their
[rules](../../../../docs/architecture/conversion/design-log.md#rules) still apply: an accepted entry is
never edited except its status line, and a changed decision is a new entry that supersedes the old one.

## Entries

### DD-1032. A query word also matches inside a name, through a wildcard on the keyword copy

- **Status:** Proposed
- **Increment:** 16.8
- **Date:** 2026-12-18
- **Amends:** AVR-04 (DD-525's whole words), for names and qualified names

**Context.** Users type a piece of a name in the search bar and expect the entity: `tes` or `est` for
`test`. The door's `simple_query_string` matches the analysed `.text` sub-field, whose terms are whole
words, and that query type reads only a trailing `*`: a prefix could be written, a part from the middle
could not.

**Decision.** The door's text match becomes "either": the existing `simple_query_string` over whole words,
or, for each query word of at least three word characters, a `wildcard` `*word*` with `case_insensitive`
on the keyword copy of every type's `name` and `qualifiedName` (the same paths AVR-04 matches as words).
A wildcard scores a fixed boost of 0.5, so an entity holding the word whole scores the words' score on top
and ranks first. The words are read with the analysed field's own pattern (`\w+`), so a typed `*`, `?` or
backslash is never part of one; the clause escapes them anyway.

1. **Three letters.** One or two letters sit inside nearly every name; below three the match stays whole
   words.
2. **Names only.** A part of a word in a description matches too much prose; the description keeps whole
   words.
3. **The view door only.** The Atlas REST search and the App Search engine keep Atlas's matching
   (`Search.fragments` stays empty for them).

**Alternatives.**

- Rewriting the query with wildcards in `simple_query_string`: it reads only a trailing `*`, so `est` still
  misses `test`.
- `query_string` with leading wildcards: the user's text would be read as query syntax, which fails on
  ordinary input or needs escaping of every operator.
- An n-gram sub-field (or Elasticsearch's `wildcard` field type) on the names: faster on very large indices,
  but a mapping change and a reindex of every tenant. Kept as the path if a leading-wildcard scan of the
  names' term dictionary ever becomes slow; at catalogue sizes it is not.

**Consequences.** A keyword value longer than the field's `ignore_above` (8,191 characters) has no keyword
copy and matches whole words only. The fake Elasticsearch scores a matched `wildcard` by its boost and a
`bool`'s matched `should` clauses, as Elasticsearch does, so the ranking is tested without a cluster.
