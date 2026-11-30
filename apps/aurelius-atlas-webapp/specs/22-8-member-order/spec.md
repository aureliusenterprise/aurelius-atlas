# 22.8 A class declares its members in one order

- **Status:** in review
- **Pull request:** #507
- **Records:** ORD-01 to ORD-04 new; DD-935; relies on 22.6 and 22.7 (the store
  names, DD-930..934) and the
  [front end state plan](../../../../docs/architecture/platform/front-end-state-plan.md)
  (series 22, a follow-on increment after 22.7).

## Scope

A reader opens a component or a store and wants one answer fast: where is the
state, and what can I call? The webapp had no answer. Of the 73 classes under
`src/app` (specs aside), 57 mixed public, protected, and private members, 26
interleaved them (a `private` field between two publics), 11 sat a method
between two later fields, and 8 declared a field after the constructor. 22.6
and 22.7 made a store's name findable; this increment makes a class's shape
findable.

The order is the one the code already used when it was consistent: the static
constants, then the fields — the `inject()` doors first, then the public
signals, then the protected display fields — then the constructor, then the
methods with the public API first and the private helpers last. Every band runs
public before protected before private, and the doors are the single exception,
because field order executes (ORD-04). The plugin's own [documented default
order](https://typescript-eslint.io/rules/member-ordering/) puts public fields
first and was measured at 23 broken same-run reads, so the order ships as a
config (DD-935). 42 files needed no judgement — the order was applied
mechanically, member text and all, by a one-off script — and the ESLint rule
`@typescript-eslint/member-ordering` now holds it.

| Delivered                                            | Holds                                                  |
| ---------------------------------------------------- | ------------------------------------------------------ |
| `apps/aurelius-atlas-webapp/eslint.config.mjs`       | the order itself, as `error` (ORD-01, ORD-03)          |
| `src/app/class-order.spec.ts`                        | the guard: the tree passes, the harness bites (ORD-02) |
| the same spec                                        | the initializer invariant the order protects (ORD-04)  |
| 42 reordered files                                   | every class under `src/app` in the order               |
| `apps/aurelius-atlas-webapp/AGENTS.md`               | the porting rule                                       |
| `docs/architecture/platform/front-end-state-plan.md` | §22.8 and the ledger row                               |
| `docs/architecture/conversion/index.md`              | the roadmap row                                        |

The sweep moves text only. No member is added, removed, renamed, or edited; no
behaviour changes; the 1,101 unit tests and both typechecks prove it.

Not in scope:

| Not delivered                            | Lands with  | Why                                                                                                                                  |
| ---------------------------------------- | ----------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| Alphabetical order within a group        | Not planned | Field order is load-bearing: an initializer reads the fields above it. An alphabetical sort breaks that on purpose (DD-935, ORD-04). |
| The same rule for the Angular libraries  | Not planned | This increment answers "where is the webapp's state, what can I call". The libs get it when a reader asks the same question there.   |
| Interfaces and type literals             | Not planned | Their member order says nothing about a class; the rule covers classes only (ORD-03).                                                |
| Enforcing member order in Python or Java | Not planned | A different language, a different tool. Ruff and the Java gate own their files.                                                      |

## Semantics

Each rule the code must obey, with an id that tests name. This is a TypeScript
tree, so the ids name their Vitest `it()` titles, the convention 8.17 states
for this tree.

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| ------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ORD-01 | The webapp's ESLint config ships `@typescript-eslint/member-ordering` as `error`, with the order in `CLASS_MEMBER_ORDER`: static fields, static methods, then the instance fields with the `inject()` doors first and public before protected, the constructor, then the instance accessors and methods public, protected, private. A test reads the config, fails on a changed or softened entry, and pins public before protected.     |
| ORD-02 | Every class in every `.ts` file under `apps/aurelius-atlas-webapp/src` passes that rule today and from now on. The unit suite runs the real rule over the real tree through ESLint's linting API — the same check `nx lint` makes, one commit earlier — and the test proves its own harness bites by flagging a class written out of order.                                                                                              |
| ORD-03 | The rule covers classes only: its `default` is `"never"`, so an interface or type literal keeps any member order. Without it the rule silently inherits its stock order for those shapes. A test pins the option and shows an out-of-order interface passes.                                                                                                                                                                             |
| ORD-04 | No field initializer reads `this.X` of a field or getter declared after it. Field order is the one thing in the class a reorder can break — initializers run top to bottom — so a test walks every class and names any read that looks downward. This is why the `inject()` doors lead the field band while everything else runs public to private, and why methods — where nothing executes at construction — keep the plain direction. |

## Aurelius origin

The user's class-hygiene pass after 22.7, follow-on to the front end state
plan's series 22. No Apache Atlas class is involved: ordering a class is not a
wire shape, a stored value, or a rendered pixel (the same reasoning 22.6 and
22.7 give for their naming rules).

## Deviations

None from Apache Atlas.

## Acceptance

| Check                                                                | Command                               | Level |
| -------------------------------------------------------------------- | ------------------------------------- | ----- |
| Every class passes the order (ORD-02), harness bites (ORD-02)        | `nx test aurelius-atlas-webapp -c ci` | 0     |
| The config holds the order and the class-only scope (ORD-01, ORD-03) | `nx test aurelius-atlas-webapp -c ci` | 0     |
| No downward `this` read in a field initializer (ORD-04)              | `nx test aurelius-atlas-webapp -c ci` | 0     |
| The tree is clean under the real lint task                           | `nx lint aurelius-atlas-webapp`       | 0     |
| The reorder changed no behaviour                                     | `nx test aurelius-atlas-webapp -c ci` | 0     |

The ORD ids are TypeScript, and `uv run aurelius-atlas-trace check` reads pytest
files only, so ORD joins the gap list the way NMG, SYM, LGY, and THM already do.

Review the sweep with whitespace and rename detection off: the interesting
question per file is only _which member moved_, so `git diff --stat` and the
rule are better guides than the line diff. The reorder script was a one-off in
the git-ignored `tmp/` — it is not part of the repo, the lint rule is (DD-935).
