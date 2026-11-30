# 22.7 The store's class carries the file's name

- **Status:** in review
- **Pull request:** #506
- **Records:** SYM-01 to SYM-02 new; DD-934; relies on 22.6 (the file suffix,
  DD-930..933), 22.2 (the read seam, DD-907..914), 22.4 (the lineage split,
  DD-921..926), and the
  [front end state plan](../../../../docs/architecture/platform/front-end-state-plan.md)
  (series 22, after increment 22.6).

## Scope

22.6 gave every state holder one file name: `*.store.ts`. The class inside kept
its own name. Twelve stores therefore carried two names, and none of the three
spellings answered the reader's first question — "where does this screen's state
live?" — on its own:

- grep `State` and you find `DetailsState`, `LineageModelState`, and three types
  that hold no state at all (`AuditState`, `GovFilterState`, `AuditStateParse`).
- grep `Store` and you find twelve files and no class.
- grep `Service` and you find the twelve HTTP doors and the alerts feed, which
  22.6 moved out of that group (DD-931).

The details screen is where this hurts most. `Details` provides seven stores
(`search/details/details.component.ts:97`), two of which live outside
`search/details/`, and their class names share no pattern with their files.
`AuditTrail` and `AlertsService` match neither pattern.

This increment takes one rule, applies it everywhere in the webapp, and guards
it: a store's class carries the same name as its file. `details.store.ts` holds
`DetailsStore`. A test that walks the tree fails on a pair that has drifted
apart, so the pair stays true without a person remembering it.

| Delivered                                            | Holds                                                          |
| ---------------------------------------------------- | -------------------------------------------------------------- |
| twelve renamed classes                               | the class that matches its file (SYM-01)                       |
| `src/app/store-naming.spec.ts`                       | the guard for SYM-01 and SYM-02 (it already held NMG-01..03)   |
| `apps/aurelius-atlas-webapp/AGENTS.md`               | the porting rule and the state map (SYM-01, and 22.6's NMG-01) |
| `docs/architecture/platform/front-end-state-plan.md` | §22.7 and the as-built banner                                  |
| `docs/architecture/conversion/index.md`              | the roadmap row                                                |

The twelve (22.6's file set, with the class each file now holds):

| File                                                | Class                    | Was                        |
| --------------------------------------------------- | ------------------------ | -------------------------- |
| `alerts/alerts.store.ts`                            | `AlertsStore`            | `AlertsService`            |
| `lineage/lineage.store.ts`                          | `LineageStore`           | `LineageModelState`        |
| `lineage/lineage-read.store.ts`                     | `LineageReadStore`       | `LineageReadState`         |
| `search/search.store.ts`                            | `SearchStore`            | `SearchState`              |
| `search/details/details.store.ts`                   | `DetailsStore`           | `DetailsState`             |
| `search/details/details-breadcrumb.store.ts`        | `DetailsBreadcrumbStore` | `DetailsBreadcrumbState`   |
| `search/details/sections/layout.store.ts`           | `LayoutStore`            | `DetailsLayoutState`       |
| `search/details/sections/related-sections.store.ts` | `RelatedSectionsStore`   | `RelatedSectionsState`     |
| `search/details/sections/gov-quality.store.ts`      | `GovQualityStore`        | `DetailsGovQualityState`   |
| `search/details/sections/rule-verdicts.store.ts`    | `RuleVerdictsStore`      | `DetailsRuleVerdictsState` |
| `search/editor/editor.store.ts`                     | `EditorStore`            | `EditorState`              |
| `search/editor/history/audit.store.ts`              | `AuditStore`             | `AuditTrail`               |

Not in scope:

| Not delivered                                              | Lands with  | Why                                                                                  |
| ---------------------------------------------------------- | ----------- | ------------------------------------------------------------------------------------ |
| Rename `DashboardsService`, `Session`, `VersionService`    | Not planned | NMG-03 keeps them services: each holds one signal read from one door (22.6, DD-931). |
| Rename `AuditState` and the other stateless `*State` types | Not planned | They are types, not stores. SYM-02 guards the class case, where the confusion was.   |
| Move a store to another folder                             | Not planned | 22.6 already rejected it: the DI scope is the design, and a folder moves a provider. |
| Rewrite the class names in accepted spec pages             | Not planned | DD-933's rule for names: an accepted record states what was true on its date.        |

## Semantics

Each rule the code must obey, with an id that tests name. This is a TypeScript
tree, so the ids name their Vitest `it()` titles, the convention 8.17 states
for this tree.

| Id     | Rule                                                                                                                                                                                                                                     |
| ------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| SYM-01 | The class a `*.store.ts` file exports carries the file's own name: the file stem in PascalCase plus `Store`. A test that walks the tree names any pair that has drifted apart, including a store that declares no class under that name. |
| SYM-02 | No class under `apps/aurelius-atlas-webapp/src` is named `*State`. A type that describes state keeps its name; only a class's name carries the store question. A test that walks the tree names any class that takes the name.           |

## Aurelius origin

The front end state plan's series 22, following increment 22.6. No Apache Atlas
class is involved: the store classes, their files, and the guard are all
Aurelius code (7.20, 7.45, 7.57, 22.6).

## Deviations

None from Apache Atlas. A class name is not a wire shape, a stored value, or a
rendered pixel.

## Acceptance

| Check                                                  | Command                                     | Level |
| ------------------------------------------------------ | ------------------------------------------- | ----- |
| Every store class matches its file (SYM-01)            | `nx test aurelius-atlas-webapp -c ci`       | 0     |
| No class is named `*State` (SYM-02)                    | `nx test aurelius-atlas-webapp -c ci`       | 0     |
| The rename broke no behaviour: every store's own suite | `nx test aurelius-atlas-webapp -c ci`       | 0     |
| The layers and store gates still hold                  | `nx run aurelius-atlas-webapp:check-purity` | 0     |

The SYM ids are TypeScript, and `uv run aurelius-atlas-trace check` reads pytest
files only, so SYM joins the gap list the way NMG, LGY, THM, APC, and AEN
already do (22.6 states the same note).

Review the rename with rename detection off: every line is a symbol edit, not a
move. The guard tests ride the same commit, because an unguarded rename drifts
back (DD-932's reasoning for the gate copy).
