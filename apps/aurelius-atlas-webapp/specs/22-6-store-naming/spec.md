# 22.6 One name for a store, and a gate that can see one

- **Status:** in review
- **Pull request:** [#505](https://github.com/aureliusenterprise/aurelius-atlas/pull/505)
- **Records:** NMG-01 to NMG-03 new; DD-930 to DD-933; relies on 7.45 (alerts feed
  out of the stores, DD-604), 7.57 (lineage promote, DD-884), 22.2 (the read seam,
  DD-907..914), 22.4 (the lineage split, DD-921..926), 22.5 (the seam guard shape,
  DD-927), and the
  [front end state plan](../../../../docs/architecture/platform/front-end-state-plan.md)
  (finding 7, increment 22.6).

## Scope

A store is a file that owns mutable state: an `@Injectable` whose fields are
signals the file writes. The webapp wrote that role three ways. Nine files ended
in `-state.ts` or `.state.ts`, and one signal owner ended in `.service.ts`
(`alerts/alerts.service.ts`). The suffix carried no fact, so a reader learned a
file's role by opening it.

The missing suffix also left the purity gate blind. `check-webapp-purity.sh`
greps for `new BehaviorSubject`, because signals are the state primitive
(SHL-01). `SearchModeService` holds a bare `Subject`
(`settings/search-mode.service.ts:29`) and passes. It passes for the right
reason: that `Subject` is an event stream, not state. The gate cannot tell an
event stream from state on its own. Giving stores one name is what lets the
gate scope its question to the files where a `Subject` is wrong (DD-932).

The plan names "the ten state holders". It wrote that count before 22.4 landed,
and 22.4 added `lineage/lineage-read-state.ts`. The plan also names
`alerts.service.ts` in the same sentence as the third naming way. Twelve files
therefore land with the store suffix (DD-931). A file that owns no feature state
keeps its name: the HTTP clients, the session, the version read, the preference
owners, the settings facade, and the write tick (`search/shared/entity-written.ts`).
That boundary is NMG-03, and it is the rule a reviewer should push on.

| Delivered                                            | Holds                                                 |
| ---------------------------------------------------- | ----------------------------------------------------- |
| twelve `*.store.ts` files                            | the stores, moved by name only (NMG-01)               |
| `src/app/store-naming.spec.ts`                       | the naming guard for NMG-01, NMG-02, NMG-03           |
| `scripts/check-webapp-purity.sh`                     | the gate rule for NMG-02                              |
| `apps/aurelius-atlas-webapp/AGENTS.md`               | the porting rule the next increment inherits (NMG-01) |
| `docs/architecture/conversion/index.md`              | the roadmap row                                       |
| `docs/architecture/platform/front-end-state-plan.md` | §22.6 updated to the names as they landed (DD-931)    |

The twelve:

| Was                                  | Now                                  | Class (unchanged)          |
| ------------------------------------ | ------------------------------------ | -------------------------- |
| `search-state.ts`                    | `search.store.ts`                    | `SearchState`              |
| `details-state.ts`                   | `details.store.ts`                   | `DetailsState`             |
| `details-breadcrumb-state.ts`        | `details-breadcrumb.store.ts`        | `DetailsBreadcrumbState`   |
| `sections/gov-quality.state.ts`      | `sections/gov-quality.store.ts`      | `DetailsGovQualityState`   |
| `sections/layout.state.ts`           | `sections/layout.store.ts`           | `DetailsLayoutState`       |
| `sections/related-sections.state.ts` | `sections/related-sections.store.ts` | `RelatedSectionsState`     |
| `sections/rule-verdicts.state.ts`    | `sections/rule-verdicts.store.ts`    | `DetailsRuleVerdictsState` |
| `editor-state.ts`                    | `editor.store.ts`                    | `EditorState`              |
| `history/audit-state.ts`             | `history/audit.store.ts`             | `AuditTrail`               |
| `lineage-state.ts`                   | `lineage.store.ts`                   | `LineageModelState`        |
| `lineage-read-state.ts`              | `lineage-read.store.ts`              | `LineageReadState`         |
| `alerts.service.ts`                  | `alerts.store.ts`                    | `AlertsService`            |

Not in scope:

| Not delivered                                           | Lands with  | Why                                                                                                    |
| ------------------------------------------------------- | ----------- | ------------------------------------------------------------------------------------------------------ |
| Rename the classes to `*Store`                          | Not planned | The plan forbids an edit inside a moved file. The suffix is what the gate reads, and the class is not. |
| Rename `DashboardsService`, `Session`, `VersionService` | Not planned | They hold a signal read from one door, not a feature's state. NMG-03 states the boundary.              |
| Ban `Subject` in every file                             | Not planned | `SearchModeService`'s stream is correct. A tree-wide ban pushes state back out of signals.             |
| Move the store set into one folder                      | Not planned | The DI scope is the design (22.4, DD-922). A folder change moves the providers.                        |

## Semantics

Each rule the behaviour must obey, with an id that tests name in
`@pytest.mark.covers(..., rules=["NMG-NN"])`. This is a TypeScript tree, so the
ids name their Vitest `it()` titles, the convention 8.17 states for this tree.

| Id     | Rule                                                                                                                                                                                                                                                |
| ------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| NMG-01 | A file that owns mutable state in the webapp is named `*.store.ts`. The suffixes `-state.ts` and `.state.ts` are retired, and no file under `apps/aurelius-atlas-webapp/src` carries either. A test that walks the tree names any file that does.   |
| NMG-02 | A `*.store.ts` file constructs no `Subject`, `ReplaySubject`, or `BehaviorSubject`. An event stream belongs in a service, where the current ones already are. Both the purity gate and a test that walks the tree enforce this.                     |
| NMG-03 | The store set is the twelve this spec names. A file that owns no feature state keeps its name and its reason: the HTTP clients, the session, the version read, the preference owners, the settings facade, and the write tick. A test pins the set. |

## Aurelius origin

The front end state plan, finding 7 (one name for a state holder). No Apache
Atlas class is involved. The stores, the alerts feed, and the purity gate are all
Aurelius code (7.3, 7.15, 7.45).

## Deviations

None from Apache Atlas. The file names are Aurelius code, and no wire shape,
stored value, or rendered pixel moves here.

## Acceptance

| Check                                                                        | Command                                     | Level |
| ---------------------------------------------------------------------------- | ------------------------------------------- | ----- |
| No file carries a retired state suffix, and the twelve stores exist (NMG-01) | `nx test aurelius-atlas-webapp -c ci`       | 0     |
| No store constructs an RxJS Subject, in the gate and in the test (NMG-02)    | `nx run aurelius-atlas-webapp:check-purity` | 0     |
| The store set is exactly the named twelve (NMG-03)                           | `nx test aurelius-atlas-webapp -c ci`       | 0     |
| Every store keeps its own behaviour, in its own suite                        | `nx test aurelius-atlas-webapp -c ci`       | 0     |

The rule ids here are TypeScript, and `uv run aurelius-atlas-trace check` reads
pytest files only, so the NMG rules join the check's gap list the way the LGY,
THM, APC, and AEN families already do.

The move is one commit and changes no line inside a file. Review it with rename
detection (`git show -M --stat`) — without it the diff reads as 24 deleted files
and 24 new ones. The gate change is the second commit, and `AGENTS.md` rides it.
Accepted spec pages keep the old file names (DD-933): the design-log rule says an
accepted record is never edited, and the store's whole history follows one
`git log --follow`.
