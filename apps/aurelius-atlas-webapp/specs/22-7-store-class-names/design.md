# Design decisions

The `DD-NNN` entry of the increment specified in [`spec.md`](./spec.md). The
[rules](../../../../docs/architecture/conversion/design-log.md#rules) of the
design log apply: an accepted entry is never edited except its status line, and
a changed decision is a new entry that supersedes the old one.

## DD-934. A store's class carries the file's name

- **Status:** Proposed
- **Increment:** 22.7
- **Date:** 2026-11-30
- **Supersedes:** DD-931 (its no-class-renames decision only — the twelve-file
  set and the NMG-03 boundary it set stand)

**Decision.** A `*.store.ts` file exports a class with the file's own name: the
stem in PascalCase plus `Store`. The twelve stores take it (`AlertsStore`,
`LineageStore`, `SearchStore`, `DetailsStore`, `LayoutStore`, `GovQualityStore`,
`RuleVerdictsStore`, `AuditStore`, and the rest). Nothing else moves: the file
names, the DI scopes, the providers, and the NMG rules stay as 22.6 landed them.
Two walks in `store-naming.spec.ts` hold the new rule — SYM-01 pins the pair, and
SYM-02 forbids the retired `*State` class name — because the NMG rules already
prove a symbol rule that no test holds drifts back.

**Why.** 22.6 stopped at the file name, and the reason it gave — a move and a
symbol edit cannot be reviewed in one diff (DD-931) — is a sequencing reason, not
a design one. 22.7 lands after the move, so the reason no longer applies, and the
cost it was protecting against (a pure move rendered unreadable) is gone. What
the two-name state leaves behind is worse than the churn: grepping `State`,
`Store`, or `Service` each answers a different question, and none answers "where
does this screen's state live". `AuditTrail` and `AlertsService` matched no
pattern at all. Once the names agree, the file answers the class question and
the class answers the file question, and a reader needs no index for either.

**Considered and rejected.** _Keep DD-931's posture_ — its own text says a class
name is not what the gate reads, which is true and beside the point: the class
name is what a reader greps. _Rename only the three off-pattern classes
(`AlertsService`, `AuditTrail`, `LineageModelState`)_ — a partial rule is the
index-in-your-head problem again, and a reader cannot tell a renamed store from a
name that drifted. _Keep the `Details` prefix on the details stores_ — the folder
already says details, and `DetailsStore` in `details.store.ts` is the shortest
name that resolves; the prefix made `details/store.ts` need two words to mean one
file. _Add a state-map doc and skip the rename_ — the doc is cheap and ships in
this increment too (the webapp README), but it is hand-kept, and a guard test is
the version of the same fact that cannot go stale.
