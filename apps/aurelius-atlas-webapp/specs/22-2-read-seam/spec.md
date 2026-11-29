# 22.2 One seam reads a request into signals

- **Status:** in review
- **Pull request:** [#501](https://github.com/aureliusenterprise/aurelius-atlas/pull/501)
- **Records:** FCH-01 to FCH-08 new; DD-907 to DD-914 (here); relies on 7.45
  (DD-871), 7.20 (DET-08), and the front end state plan (findings 2 and 8,
  increment 22.2).

## Scope

Eight webapp stores turn a request into signals, and each one writes the same
machine by hand: a loading flag, a pending subscription, a guard that drops a
late answer, and a rule for what happens when the screen goes away. The guard
exists in two incompatible shapes. Two stores compare a guid, three count the
asks, and one store (`gov-quality.state.ts`) carries both shapes at once. A new
store copies one shape or invents a third, and no test fails when it forgets the
guard. The plan calls this finding 2, with finding 8 (teardown) inside it.

This increment builds one seam that owns the machine, and moves the stores
whose read fits it. The seam owns four things: the loading flag, the rule that
drops a late answer, the teardown, and the dispatch of an answer or an error to
the store. The store keeps its own mapping from an answer to its state, because
that mapping is the part that genuinely differs.

| Delivered                                        | Holds                                        |
| ------------------------------------------------ | -------------------------------------------- |
| `search/shared/read-into-signals.ts`             | the seam: loading, guard, teardown, dispatch |
| `search/shared/read-into-signals.spec.ts`        | the cases for FCH-01 to FCH-08               |
| `search/details/sections/rule-verdicts.state.ts` | the first store on the seam                  |
| `search/details/details-state.ts`                | the details read on the seam                 |
| `search/details/sections/gov-quality.state.ts`   | the box's two reads on two seams (FCH-07)    |
| `docs/architecture/conversion/index.md`          | the roadmap row                              |

Not in scope:

| Not delivered                                                                                                                                                              | Lands with | Why                                                                                                                                                                                                                                                                                                        |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| The five stores whose read needs more than the seam's four things (`audit-state.ts`, `related-sections.state.ts`, `layout.state.ts`, `editor-state.ts`, `search-state.ts`) | later      | One pages by appending and blocks a re-ask while one runs, one resolves chunks concurrently, one reads through Promises, one holds ten different requests, and one accumulates pages behind its own end-of-list guard. Each needs a fifth thing, and the plan's risk row forbids growing the seam (DD-914) |
| Cancelling a superseded ask on the wire                                                                                                                                    | –          | A superseded ask drops the answer, not the request. Today's stores let the request run, and aborting it changes what the server sees without a spec that asks for it (DD-909)                                                                                                                              |
| Deleting the editor's two hand-rolled debounces                                                                                                                            | –          | The plan deletes them only if the seam carries a debounce. The seam does not delay an ask (FCH-08), so the deletes do not happen here (DD-913)                                                                                                                                                             |
| Any change to the failure relay                                                                                                                                            | –          | `FailureHolder` and `alertOnFailure` stay exactly as 7.45 built them. A failed read still reaches the store's own handler, and the store keeps its own posture (DD-911)                                                                                                                                    |

## Semantics

"A store asks" means the store hands the seam one `Observable`. "The current
ask" is the newest ask of that seam. "A late answer" is an answer to an ask
that is no longer the current ask. The seam is
`ReadIntoSignals` in `search/shared/read-into-signals.ts`, and it sits in the
shared layer because features read down into `shared/` (DD-869, DD-870).

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| FCH-01 | The newest ask is the current ask. A late answer paints nothing: when it lands, the seam calls neither store handler, and no store signal moves. The current ask stays in flight, and its loading flag stands until its own answer lands.                                                                                                                                                                                                                                                                     |
| FCH-02 | A re-ask of a key the store already answered reads again. The guard counts asks, not keys, so one entity asked twice sends two requests, and the second answer paints. This is the rule the two guid-comparing stores could not express (DD-908).                                                                                                                                                                                                                                                             |
| FCH-03 | The seam's loading flag is true from the ask until the current ask's answer lands, on the success path and the failure path alike. A late answer leaves the flag alone. A drop (FCH-04) clears it.                                                                                                                                                                                                                                                                                                            |
| FCH-04 | The seam can drop its pending ask without making a new one. After the drop nothing paints, records, or alerts: no handler call, no failure. The drop clears the loading flag, because the ask it belonged to can no longer answer. A store calls it when it reaches a state with nothing to read, and a superseded ask's answer drops the same way (DD-909). When the seam's provider is destroyed, the seam also aborts the read still in flight, because the screen it would have painted no longer exists. |
| FCH-05 | The seam never alerts and never touches `FailureHolder`. A failed read calls the store's failure handler with the raw error, and the store decides: hold a failure for the screen's relay, stay quiet, or clear its value. The three migrated stores keep the posture each had before the seam.                                                                                                                                                                                                               |
| FCH-06 | The seam maps nothing. The store's handlers receive the raw answer and the raw error, and every migrated store writes exactly the state it wrote for the same answer or error before the migration. No visible behaviour changes for DET-08, DET-13, DET-51, DET-55, DET-42, or DET-44.                                                                                                                                                                                                                       |
| FCH-07 | One store may hold two seams, one per read. The seams run independently: an ask on one never supersedes an ask on the other, and each keeps its own loading flag and its own guard. The governance box's rule read and verdict read use this (DD-520's two calls).                                                                                                                                                                                                                                            |
| FCH-08 | The seam never delays. An ask subscribes and reads immediately, with no debounce and no minimum loading time. A debounced ask keeps its debounce in front of the seam, outside it, where the editor's two debounced asks already keep theirs (EDT-23 unchanged).                                                                                                                                                                                                                                              |

## Aurelius origin

Apache Atlas 2.4.0 has no read seam. Its Angular client keeps fetch state in
per-service subscriptions with ad-hoc unsubscribe rules, and the stores here
carry the legacy dashboard's own guards, among them the `latestEntityId` stale
guard DET-08 names. The seam therefore has no Java original, and every FCH rule
states Aurelius behaviour. The history of each migrated store's rule stays with
its original ids (DET-08, DET-51, DET-42); this spec only restates the shared
mechanism those ids relied on.

## Deviations

None from Apache Atlas. This increment changes no wire behaviour and no answer
that leaves the server, so it adds no row to
[Deviations](../../../../docs/architecture/conversion/deviations.md).

## Acceptance

| Check                                                                | Command                                     | Level |
| -------------------------------------------------------------------- | ------------------------------------------- | ----- |
| The seam's cases pass, and each migrated store's cases are unchanged | `nx test aurelius-atlas-webapp -c ci`       | 0     |
| The app still type-checks                                            | `npx tsc -p tsconfig.app.json --noEmit`     | 0     |
| Lint clean (0 errors)                                                | `nx lint aurelius-atlas-webapp`             | 0     |
| The purity gate stays green                                          | `nx run aurelius-atlas-webapp:check-purity` | 0     |
| Every rule id still names a test                                     | `uv run aurelius-atlas-trace check`         | 0     |
