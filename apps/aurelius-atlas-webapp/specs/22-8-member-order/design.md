# Design decisions

The `DD-NNN` entry of the increment specified in [`spec.md`](./spec.md). The
[rules](../../../../docs/architecture/conversion/design-log.md#rules) of the
design log apply: an accepted entry is never edited except its status line, and
a changed decision is a new entry that supersedes the old one.

## DD-935. A class declares fields, then the constructor, then methods

- **Status:** Proposed
- **Increment:** 22.8
- **Date:** 2026-11-30
- **Supersedes:** –

**Decision.** Every class under the webapp's `src` declares its members in one
order, held by the webapp's ESLint config as `@typescript-eslint/member-ordering`
at `error`: static fields, static methods, the instance fields, the constructor,
then instance accessors and methods (ORD-01). Every band runs public, then
protected, then private — with one exception: the `inject()` doors lead the field
band, because a field initializer may only read the fields above it (ORD-04).
Within a group, the written order stays the author's — nothing sorts
alphabetically. The rule covers classes only; its `default` is `"never"`, so
interfaces and type literals keep any order (ORD-03). 42 files were reordered
by a one-off script that sorts member text by the exact rank the rule computes,
so the sweep and the rule cannot disagree; the script lives in the git-ignored
`tmp/` and the rule, not the script, is the kept artefact. The tree already
leaned this way: 36 of the 73 classes put a private field before any public
one, and the sweep completed the pattern rather than inventing it.

**Why.** A class is read top to bottom for two questions — where is the state,
and what can I call — and the existing code already answered them that way when
it was consistent: fields first, constructor, methods. The inconsistency
(26 classes interleaving access groups, 11 with a method between fields) makes
each file re-answer the questions from scratch. One order, held by a lint rule,
makes the answer the same everywhere. Public before protected is the direction
the reader wants: the inputs, outputs, and public signals a parent sets sit
above the protected fields the class shows itself, and the public methods a
template calls sit above the private helpers. Field order, however, _executes_:
an initializer runs top to bottom and reads the fields above it, and the webapp's
idiom is a public signal reading the door it reads through
(`readonly loading = this.read.loading`). 23 same-run `this.X` reads across the
tree depend on the doors staying first, so the doors are the field band's one
exception (ORD-04). Methods cannot trip this — nothing between them executes at
construction — so they keep the plain public-to-private direction. Alphabetical
order is the wrong tool for both groups: it sorts names, not meaning, and
applied to fields it would move a field past the initializer that depends on it.

**Considered and rejected.** _The plugin's documented default order, as a plain
`"error"` with no config_ — the simplest reading of the rule's own page, and the
one worth measuring first. Its field band is public before private, and the scan
put it at 23 broken same-run reads (`loading = this.read.loading` landing above
the seam it reads); it also buries a class's static factory methods down with all
the other methods instead of under the static fields they belong to. The config
is 19 strings, so the custom order costs little and buys a working tree. _Fields
fully public before private, doors moved into their access group_ — the mirror of
the methods' rule, and it is the direction that inits 23 fields against the
fields they read. _Order by kind only (all fields, all constructors, all methods)
and leave access to the author_ — keeps the safe half and drops the half that
answers "what can I call" at a glance, which is the finding. _Alphabetise
methods_ — Angular templates read the public API best when it is grouped by what
the template calls, not by name, and alphabetical sorting is where the
initializer hazard lives if anyone extends it to fields. _Warn instead of error_
— a warning in a tree with 285 legacy warnings is decoration; the stores' other
naming gates (DD-932, DD-934) landed at `error` for the same reason. _Ship the
reorder script in `tools/`_ — it rewrites whole class bodies with its own trivia
model; kept, it invites a rerun after the rule has moved on. The rule checks the
fact, the tests check the rule, and nothing here rewrites source from CI.
