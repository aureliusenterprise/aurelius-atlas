# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). The
[rules](../../../../docs/architecture/conversion/design-log.md#rules) of the
design log apply: an accepted entry is never edited except its status line, and
a changed decision is a new entry that supersedes the old one.

## DD-930. The store suffix is the name the gate reads

- **Status:** Proposed
- **Increment:** 22.6
- **Date:** 2026-11-29
- **Supersedes:** –

**Decision.** A file that owns mutable state is named `*.store.ts`. The two
retired forms are `-state.ts` and `.state.ts`. The purity gate gets one new
rule, and the rule is written against the suffix: no `*.store.ts` file under a
gate root constructs `Subject`, `ReplaySubject`, or `BehaviorSubject`.

**Why.** The webapp already has a gate that asks whether state lives in signals
(SHL-01), and the gate answers it by grepping `new BehaviorSubject`. That
pattern misses a bare `Subject`, so it is correct only by accident, and the
accident is `SearchModeService` (finding 7). A store is the one place where the
answer matters, because a store is a file whose job is to hold a value. Once
stores carry a name, the gate can scope the question instead of guessing from
one RxJS class name. The suffix is also what a reader needs: nine files said
"state" three different ways, and a tenth said "service" while holding signals.

**Considered and rejected.** _Keep `*.state.ts` and rename only the alerts
feed_ — that fixes the count and leaves the two spellings for a gate to match
on twice, which is the accident in a smaller form. _Name it
`*.signal-store.ts`_ — the word "signal" names today's implementation, and the
suffix carries the role, not the primitive. _Give services a matching
`.service.ts` rule_ — HTTP clients, the session, and the version read are
already correct, and a second rule adds no fact the first one does not already
enforce.

## DD-931. Twelve files join the store set, and no class renames

- **Status:** Superseded by DD-934 (22.7) for its no-class-renames decision; the
  twelve-file set and the NMG-03 boundary stand
- **Increment:** 22.6
- **Date:** 2026-11-29
- **Supersedes:** –

**Decision.** Twelve files take the suffix: the nine that carried a state
suffix, `lineage/lineage-read-state.ts`, which 22.4 added after the plan
counted, and `alerts/alerts.service.ts`, which is a signal owner written as a
service. Class names do not change. `AlertsService`, `AuditTrail`, and
`LineageModelState` keep their names, and `LineageReadState` keeps its
barrel export.

**Why.** The plan named "the ten state holders" and named `alerts.service.ts`
in the same sentence as the third naming way. Ten plus the alerts feed plus the
file 22.4 split out gives twelve. The alerts feed is a store on the plan's own
test: `AGENTS.md` and `sign-out.ts` already discuss it as a store that keeps no
person's answer (DD-920), so the code called it a store while the file name
said otherwise. Class names stay because the plan forbids an edit inside a
moved file, and because a class name is not what the gate reads. A rename that
changes both a file and its symbols makes the move unreadable, which is the
risk this increment's second commit exists to avoid.

**Considered and rejected.** _Rename the classes too_ — it buries a pure move
in a 30-file symbol diff, which is the plan's named risk. _Leave the alerts
feed a service_ — the plan names it as the problem, and its own `providedIn:
"root"` signal fields match the store test. _Rename `DashboardsService`,
`Session`, and `VersionService`_ — each holds one signal read from one door and
owns no feature's state (NMG-03). _Rename `EntityWritten`_ — it is an event
tick, and it documents itself as DD-322's exception, so the store suffix would
claim state it deliberately does not hold.

## DD-932. The gate rule ships with a test copy of itself

- **Status:** Proposed
- **Increment:** 22.6
- **Date:** 2026-11-29
- **Supersedes:** –

**Decision.** NMG-02 ships twice: as a rule in `scripts/check-webapp-purity.sh`
and as a test in `src/app/store-naming.spec.ts` that walks the same tree. The
script rule is the CI-enforced one, because `test` has `check-purity` as a
`dependsOn`. The spec copy names the offending file in a test failure.

**Why.** The gate has no test of its own, and `new BehaviorSubject` shows why
that matters: nothing proves it still fails on a `BehaviorSubject`, and a
pattern edit that silently stopped matching would keep CI green for the whole
webapp. The scan is also the cheaper failure to read. The script prints grep
output, and a Vitest failure names the rule and its id in a test title, the way
22.5's THM-01 scan does.

**Considered and rejected.** _Gate only_ — an untested guard is a comment that
happens to run, and this increment's case for it is exactly that a rule with no
test drifted. _Test only_ — the gate is what CI enforces through `dependsOn`,
and a store rule that lives only in a spec is weaker than the NgModule ban
beside it. _Put the scan in the webapp's `tools/` as a third script_ — two
copies of one fact is the cost of the second option, and a third script raises
it.

## DD-933. Accepted records keep the old file names

- **Status:** Proposed
- **Increment:** 22.6
- **Date:** 2026-11-29
- **Supersedes:** –

**Decision.** The rename touches code, the live code comments that point at a
moved file, the plan page's §22.6, and `AGENTS.md`. It does not rewrite the
thirty-odd accepted spec and design pages that cite `gov-quality.state.ts`,
`layout.state.ts`, or `alerts.service.ts`.

**Why.** An accepted record states what was true on its date, and the design-log
rule forbids editing one. A page that says "22.2 migrated `rule-verdicts.state
.ts`" is still true, and rewriting it makes the page cite a file that did not
exist when the decision was taken. `git log --follow` carries a reader from the
old name to the new one in one command, which is what a rename is for. Three
comments in live code do move, because a pointer inside a source file must
resolve today or it misleads the reader standing in front of it.

**Considered and rejected.** _Rewrite every citation_ — it edits accepted
records, adds roughly forty review lines to a pure-move commit, and makes the
move diff unreadable. _Rewrite only the newest specs_ — the cut is arbitrary,
and 22.2 and 22.4 are exactly the pages a reader of this increment opens. _Add a
mapping table to the docs_ — `git log --follow` and this increment's table of
twelve already give it, and a hand-kept map drifts.
