# Front End State Plan

!!! NOTE "Increments 22.1 to 22.8 shipped; the rest of the page is the plan as written"

    This page turned a 2026-11-29 read of the front end into a sequence of pull requests.
    Increments 22.1 to 22.8 landed (the roadmap in [Conversion](../conversion/index.md)
    carries each row), and the as-built state layout is the webapp's `AGENTS.md` (ADR 003) —
    the "Where state lives" table names every owner. The file names in the findings below are
    the ones that page read on 2026-11-29, kept as written (DD-933): a store's file is now
    `*.store.ts` and its class carries that name (DD-930, DD-934). The sections that carry no
    increment — the details fan-out and the authorization grant — are still open.

The front end keeps its state in Angular signals. It has no global store, no NgRx, and no Redux. State sits in
four partitions, and each partition has one owner: server state sits in a feature store that the screen
provides, panel and tab state sits in the URL, preferences sit in one owner service each, and session events
sit in two root services. That partition is sound, and this plan does not change it.

The problem sits one level below it. Eight stores hand-roll the same machine that turns a request into
signals, and they hand-roll it eight different ways. The read cache lives inside an HTTP client. One shared
service lets a child component start a fetch that its parent renders. One defect caches a failed metamodel
read for the rest of the page session. This plan groups those into six increments, one per pull request, and
orders them so the seam that pays for the rest lands second.

## Scope

This plan covers production code in `apps/aurelius-atlas-webapp` and `libs/angular/aurelius-atlas-data-access`.
It touches no Python, no Helm chart, and no nginx config.

| Out of scope            | Why                                                                          | It lands in |
| ----------------------- | ---------------------------------------------------------------------------- | ----------- |
| New REST routes         | No increment here changes an answer that leaves the server                   | Not planned |
| The Angular UI library  | Only the theme owner changes there, and only its persistence call            | 22.5        |
| The details fan-out     | The per-save request count is parity behaviour, and changing it needs a spec | Later       |
| Storybook and e2e shape | Untouched by every finding                                                   | Not planned |

## What this plan does not do

The review this plan follows praised the current design and did not ask for a rewrite. Keep these out.

1. Do not add a global store, NgRx, or a cache library. The DI-scope lifecycle is the reason the current
   design works, and a library would replace it.
2. Do not merge the details screen's effects into one derived store. The fan-out is deliberate, and the cost
   belongs in a spec of its own.
3. Do not tighten the purity gate by hand before 22.6 names the stores. A rename and a gate change in one
   diff cannot be reviewed.

## Findings mapped to increments

| Increment | Delivers                                          | Findings | Home     |
| --------- | ------------------------------------------------- | -------- | -------- |
| 22.1      | A metamodel read that retries after a failure     | 1        | `webapp` |
| 22.2      | One seam that reads into signals                  | 2, 8     | `webapp` |
| 22.3      | A view cache with an owner and a sign-out clear   | 4        | both     |
| 22.4      | A lineage read the page owns                      | 3        | `webapp` |
| 22.5      | One writer for stored preferences                 | 6        | both     |
| 22.6      | One name for a store, and a gate that can see one | 7        | `webapp` |
| 22.7      | The store's class carries the file's name         | 7        | `webapp` |
| 22.8      | A class declares its members in one order         | —        | `webapp` |

Finding 5 (the details fan-out) and finding 9 (the small notes) are recorded below and carry no increment.
Finding 9's two direct-HTTP calls do get a row, inside 22.3. Finding 7 asked for one name for a state holder.
22.6 gave every store a file name and left the class alone; 22.7 landed the other half of the same finding.
22.8 answers the same reader's next question — a class is open, where is the state and what can I call — and
is a hygiene follow-on the naming work surfaced, not one of the plan's eight findings.

## Sequencing

```mermaid
flowchart LR
  A["22.1 Typedef retry"] --> B["22.2 One read seam"]
  B --> C["22.3 View cache"]
  B --> D["22.4 Lineage split"]
  B --> E["22.5 Preference writer"]
  C --> F["22.6 Naming and gate"]
  D --> F
  E --> F
  F --> G["22.7 Class names"]
  G --> H["22.8 Member order"]
```

Read the arrows as build order. Only two pairs truly block each other. 22.1 and 22.2 both edit
`search/details/sections/layout.state.ts`, so 22.1 must merge first or the two diffs collide. 22.6 renames
files across the whole app, so it must not run beside any other increment in this plan. 22.3, 22.4, and 22.5
touch no shared file once 22.2 has merged, and can run in parallel.

## Open decisions

Settle these in the increment that needs them, and write the answer as a `DD-NNN` entry in that increment's
`design.md`.

- **D1 (22.2): `rxResource()` or a hand-rolled seam. Settled: a hand-rolled seam, DD-907.** Both `resource()`
  and `rxResource()` are stable public API in the Angular version this workspace pins (`@publicApi 22.0`). The
  case for `rxResource()` is that the stores all map an `Observable` and it gives the stale-answer guard, the
  loading flag, and teardown for free. The case against is that this workspace has no `resource` call today,
  so the first use sets a pattern every later screen follows. The deciding fact is that `HttpClient` in this
  version has no abort support (the package carries no `AbortSignal` reference at all), so `resource()` drops
  a superseded answer but cannot cancel the call on the wire. Today's manual `unsubscribe` has the same limit,
  so the seam gains nothing there either way. 22.2 chose the hand-rolled seam: the workspace has no such
  dependency, and DD-907 names what the seam owns and what it must not grow.
- **D2 (22.3): does the view cache stay in `aurelius-atlas-data-access`? Settled: it stays, as its own
  injectable, DD-915.** The cache is a deployment policy, and the library's own rule is that it is a thin
  typed client. Keeping it there is smaller. Moving it to the webapp follows the library's rule. 22.3 chose the
  smaller move: `EntityViewCache` lives in the library as a root-scoped injectable, so `ViewEntityService` keeps
  its door contract and the webapp reaches the cache for the sign-out clear (CCH-04) without owning the map. The
  door's memory is part of the door's contract (VDR-07), so a webapp owner would leave this library unable to
  prove it.
- **D3 (22.4): split the lineage store or keep one. Settled: it splits, and the model stays root-scoped,
  DD-921 and DD-922.** A split into a root-scoped selection and a page-scoped read removes the shared
  surface. A single store with an explicit `release(guid)` is smaller. 22.4 chose the split, with one
  correction to the plan's shape: the model and its metadata cannot move to the page, because the routed
  quickview reads only a root store (DD-415). The read moves and the answer stays. The page-scoped
  `LineageReadState` owns the call, the loading flag, and the release, and it is the only writer of the root
  store's model outside a test. The smaller option names no owner, so any component can start a fetch.

## The increments

### 22.1 Metamodel read retry

**Delivers:** one fix. `DetailsLayoutState` stops caching a failed typedef read as "this type has no
typedef", which today shows the wrong page layout until the person reloads.

**The case this closes.** `search/details/sections/layout.state.ts:115-121` builds a `Promise`, stores it in
the memo map before it settles, and resolves it to `null` on any error. One timeout or one 500 on a
legitimate type is therefore kept for the rest of the page session. The details screen renders the default
layout instead of the m4i one, shows no alert, and retries nothing. The comment justifies caching the error
because the built-in types answer `SYSTEM_TYPE`, and that reason is correct for that one case only.

**Design notes.**

- Cache a resolved value for a success and for the specific unknown-type answer. Drop the map entry for a
  transport failure, so the next arrival asks again.
- Keep the one-read-per-name rule the comment states. A person who walks back and forth over five entities
  must not pay five reads for one name.
- Write the failing case as a test first, on the seam that exists today. This increment does not wait for 22.2.

**Rule ids:** `TYP-01` up to `TYP-04`. **DD:** 904 to 906.

### 22.2 One read seam

**Delivers:** one helper that owns the request lifecycle for a store, and the migration of eight stores onto
it. This is the highest-value increment in the plan, and it is the one every later increment here leans on.

**The case this closes.** Each store independently holds a `loading` signal, a subscription handle, a
stale-answer guard, and a failures list with a `handled()` drain. The guard exists in two incompatible forms:
a `latestGuid` string compare in two stores, and a numeric `generation` counter in three. One store
(`sections/gov-quality.state.ts:129`) carries both, plus a third entity-guid equality. Every new store
re-implements this, and no test fails when one forgets a guard. The eight stores plus their relay total 3,156
lines, and the duplicated part of them is about 200.

**Design notes.**

- The seam owns four things and nothing else: the loading flag, the value, the dropped-late-answer rule, and
  teardown. Each store keeps its own mapping from an answer to its state, because that is the part that
  genuinely differs.
- One guard form wins. Pick the generation counter, because the two stores that compare a `guid` cannot
  express "the same guid, re-asked" and one of them needs it.
- Keep `FailureHolder` and `alertOnFailure` unchanged. That seam is correct, and this increment is the model
  for extracting one concern the way it did.
- Delete the two hand-rolled debounces (`search/editor/entity-editor.component.ts:612` and
  `search/editor/entity-relationship-input.component.ts:202`) only if the seam carries a debounce. If it does
  not, leave them and say so in the design record.
- Move `DestroyRef` teardown into the seam. Today only `search/editor/history/audit-state.ts:80` uses it, so
  every other store lets a request outlive its screen and relies on the guard to swallow the answer.

**Rule ids:** `FCH-01` up to `FCH-08`. **DD:** 907 to 914.

### 22.3 View cache owner

**Delivers:** a named owner for the in-memory entity view cache, a documented clear, and a sign-out path that
calls it.

**The case this closes.** `libs/angular/aurelius-atlas-data-access/src/lib/aurelius/view-entity.service.ts`
is a thin typed client that also decides the cache size (`:9`, 50), the LRU eviction, the staleness posture,
and exposes `evict` (`:48`). Two stores call `evict` by hand on save and restore. Separately,
`shell/header.component.ts:160` signs a person out by calling `keycloak.logout()` and clears nothing. Today
that is safe only because Keycloak logout is a full page redirect. That invariant is enforced by accident,
not by code or a test.

**Design notes.**

- Extract the map, its cap, `evict`, and a `clear()` into `EntityViewCache`. `ViewEntityService` reads through
  it and stays a thin client. Settle the home per decision D2.
- Call `clear()` from the sign-out path. Name the rule in the webapp's `AGENTS.md`: signing out destroys all
  in-memory state, and any new root-scoped store joins the list.
- Pin the rule with a test that signs out and reads the cache. Without the test the next root-scoped store
  will be forgotten.
- Move the two direct reads that escaped the client: `shell/dashboards.service.ts:38` injects `HttpClient`,
  and `tenancy.ts` fetches raw. Both belong in `aurelius-atlas-data-access` under its own rule that every
  endpoint gets a typed method there.

**Rule ids:** `CCH-01` up to `CCH-06`. **DD:** 915 to 920.

### 22.4 Lineage read owner

**Delivers:** a lineage fetch that the page starts, and a selection store the drawer may legitimately share.

**The case this closes.** `LineageModelState` is `providedIn: "root"`, which the routed drawer needs. But the
child box starts the fetch (`lineage/lineage-model.component.ts:110`) while the page renders from the same
signals (`search/details/details.component.ts:552`). Three results follow. The page can render an
unavailable answer for a read it never started. The model, the selection, and the picked colours outlive the
page, so the drawer can serve a previous entity. And the drawer's constructor comment documents an implicit
race: a reload mounts the panel and the page load together, and `load()` clears the selection, so correctness
depends on effect ordering between two components that do not know each other.

**Design notes.**

- Split per decision D3. Keep a small root-scoped selection and colour store, because the drawer genuinely
  shares it. Move the model, the metadata, and the loading flag into a page-scoped store.
- The page already holds a `guid` effect at `search/details/details.component.ts:172`. Start the lineage read
  there, beside the entity read, so one component owns both.
- Clear the shared selection when the page that owns a model leaves. Today `load()` clears it as a side
  effect of a fetch.
- Keep the diagram, the parsers, and the tabs behind the feature barrel. The barrel rule already holds, and
  this increment must not widen it.

**Rule ids:** `LGY-01` up to `LGY-07`. **DD:** 921 to 926.

### 22.5 Preference writer

**Delivers:** one code path that reads and writes `localStorage` for a preference.

**The case this closes.** `settings/user-preference.ts` states that it is the only code in the app that reads
or writes `localStorage` for settings. `DarkModeService` breaks that on three lines
(`libs/angular/aurelius-atlas-ui/src/lib/dark-mode/dark-mode.service.ts:68`, `:112`, `:114`), so the settings
facade routes the theme through a library service and every other category through an app owner. The tenant
alias also sits in the same channel (`TENANT_KEY`), although it stores a session fact and not a preference.

**Design notes.**

- Wrap the library service in an app-side theme owner that persists through `persisted()`. The library keeps
  the DOM effect (the root attribute and the `color-scheme` meta) and loses its storage calls.
- Keep `TENANT_KEY` where it is, and move its comment. Name it the second thing the seam stores, with the
  reason it is not a preference. A rename now would churn the settings surface for no gain.
- If wrapping the library service costs more than it saves, record the exemption in the seam's own comment
  and in `libs/angular/aurelius-atlas-ui/AGENTS.md`. Do not leave the comment in `user-preference.ts` stating
  a rule nothing enforces.

**Rule ids:** `THM-01` up to `THM-03`. **DD:** 927 to 929.

### 22.6 Store naming and gate

**Delivers:** one file-name convention for a state holder, and a purity gate that can tell a state-owning
`Subject` from an event stream.

**The case this closes.** The same role is written three ways: `search-state.ts`, `details-state.ts`,
`gov-quality.state.ts`, `layout.state.ts`, and `alerts.service.ts`. The difference is not only taste. The gate
in `scripts/check-webapp-purity.sh` greps for `new BehaviorSubject`, so `SearchModeService`'s bare `Subject`
(`settings/search-mode.service.ts:26`) passes because it is not a `BehaviorSubject`. It is an event stream, so
the answer is right. The gate cannot tell that for itself.

**Design notes.**

- Rename the state holders to `*.store.ts`. Keep `*.service.ts` for the HTTP clients, the session, and
  the version read. The two suffixes then carry meaning, and a reader knows which files hold mutable state.
  22.6 renamed twelve files, not the ten this plan first counted: 22.4 added
  `lineage/lineage-read-state.ts` after this page was written, and `alerts.service.ts` is a signal owner
  written as a service. DD-931 records the set and the boundary (NMG-03).
- Do the rename as one pure-move commit with no edit inside any file. Review it with rename detection, or the
  diff is unreadable.
- Then tighten the gate in its own commit: forbid any `Subject`, `ReplaySubject`, or `BehaviorSubject` in a
  `*.store.ts` file. An event stream belongs in a service, where the current ones already are.
- Update the webapp's `AGENTS.md` porting rules in the same pull request, so the next increment inherits the
  convention rather than the old name.

**Rule ids:** `NMG-01` up to `NMG-03`. **DD:** 930 to 933.

### 22.7 The store's class carries the file's name

**Delivers:** one name per state holder, and a guard for it. Each of the twelve stores now exports a class
named after its file, so `details.store.ts` holds `DetailsStore`, and no class takes the retired `*State` name.

**The case this closes.** 22.6 stopped at the file name, and a store kept two names. Grep `State` and you find
the classes plus three types that hold no state (`AuditState`, `GovFilterState`, `AuditStateParse`). Grep
`Store` and you find twelve files and no class. Grep `Service` and you find the HTTP doors plus the alerts
feed, which 22.6 moved out of that group. `AuditTrail` and `AlertsService` matched none of the three.

**Design notes.**

- The name is the file stem in PascalCase plus `Store`. The rule is mechanical, so write it as a walk, not a
  convention in a comment: `store-naming.spec.ts` fails on a pair that drifts (SYM-01) and on a class that
  takes the `*State` name back (SYM-02).
- 22.6's reason for leaving the classes alone was that a move and a symbol edit cannot be reviewed together
  (DD-931). That reason is about ordering, not design, and it no longer applies after the move landed. DD-934
  supersedes that half of DD-931; the twelve-file set and the NMG-03 boundary stand.
- Accepted spec pages keep the class names as written, the same rule DD-933 states for file names.

**Rule ids:** `SYM-01` up to `SYM-02`. **DD:** 934.

### 22.8 A class declares its members in one order

**Delivers:** one member order for every class in the webapp, held by a lint rule. A reader meets the class
from the outside in: the static constants, the state (the injected doors first, then the public signals), the
constructor, then the public methods above the private helpers.

**The case this closes.** 22.6 and 22.7 made a store findable by name; a reader who opens one still met 26
classes interleaving access groups, 11 with a method between later fields, and 8 with a field after the
constructor. The state is not where a reader looks first, and the helpers are not where the API belongs.

**Design notes.**

- Every band runs public, protected, private, with one exception (DD-935): the `inject()` doors lead the field
  band. Field order executes — an initializer reads the fields above it — and 23 of the tree's same-run `this.X`
  reads put a public signal above the door it reads, so the doors stay first (ORD-04). The plugin's own default
  order is public fields first and was measured at those 23 breaks; it is not what the tree needs. Nothing between
  methods executes at construction, so the methods keep the plain public-to-private direction.
- Nothing sorts alphabetically. Alphabetical order sorts names, not meaning, and applied to fields it is the
  initializer hazard wearing a tidy hat.
- The rule is `@typescript-eslint/member-ordering` in the webapp's ESLint config, and `default: "never"`
  scopes it to classes — without that it silently inherits its stock order for interfaces and type literals.
- The 42-file sweep was a one-off script in the git-ignored `tmp/`, sorting member text by the exact rank the
  rule computes so sweep and rule cannot disagree. The kept artefacts are the rule and the tests; nothing here
  rewrites source from CI.

**Rule ids:** `ORD-01` up to `ORD-04`. **DD:** 935.

## Recorded, no increment

- **The details fan-out.** The screen wires nine effects and two failure relays (`details.component.ts:168-300`),
  and one editor save re-fires the whole chain: one entity read, one search per 25 seeded guids, two reads for
  the governance box, and one verdict read on the rule page. Three comments in the code state "every arrival
  re-reads" as policy, so it is deliberate. Do not change it here. If it needs to change, write a spec that
  states the per-save request budget and holds the parity tests against it.
- **The authorization grant.** `search/shared/can-write-entities.ts` reads the token once and freezes the
  answer. It is correct while a grant cannot change inside a session. Fold it into one owner with
  `Session.tenant` if that ever stops being true.

## Ledger reservation

Numbers are claimed at merge time, and parallel branches collide. Reserve a block, then re-check against
`origin/main` immediately before each push.

| Ledger | Current max at writing | This plan reserves                                                |
| ------ | ---------------------- | ----------------------------------------------------------------- |
| DD     | 903                    | 904 to 933 (22.1 to 22.6), 934 (22.7), 935 (22.8)                 |
| DV     | none                   | none                                                              |
| ADR    | 072                    | 073, proposed, only if the four-partition rule is written         |
| Rule   | none                   | `TYP`, `FCH`, `CCH`, `LGY`, `THM`, `NMG`, `SYM`, `ORD` (all free) |

Specs go under `apps/aurelius-atlas-webapp/specs/22-N-<slug>/spec.md`, except 22.3, whose data-access half
lives under `libs/angular/aurelius-atlas-data-access/specs/`. Roadmap rows go in
`docs/architecture/conversion/index.md` as series 22. No increment here changes an answer a
parity scenario can see, so expect zero `java-map.md` rows and zero `deviations.md` rows for the whole series.

The four-partition rule is the one part of this work that may need an ADR. It records what the codebase
already does well: which partition owns which state, and why a global store was not chosen. Writing it down
before the next contributor invents a fifth partition is the cheapest time to do it. It starts as `Proposed`,
and only a person marks it `Accepted`.

## Verification

The acceptance gate is unchanged: CI runs commit checks, unit tests, and e2e on every pull request. Use the
cheapest level that covers the increment, and say which you ran. For this app, `nx test aurelius-atlas-webapp
-c ci` is offline-safe, so level 0 covers the unit suites for every increment here.

| Level | Covers                                   | Command                                     |
| ----- | ---------------------------------------- | ------------------------------------------- |
| 0     | 22.1, 22.2, 22.5, 22.6, 22.8 unit suites | `nx test aurelius-atlas-webapp -c ci`       |
| 0     | 22.3, 22.5 lib suites                    | `nx test aurelius-atlas-data-access -c ci`  |
| 0     | The purity gate, every increment         | `nx run aurelius-atlas-webapp:check-purity` |
| 2     | 22.3 save and restore round trip         | `nx e2e aurelius-atlas-webapp`              |
| 2     | 22.4 lineage box and quickview drawer    | `nx e2e aurelius-atlas-webapp`              |

Three standing checks apply to every increment in this plan.

1. Run `uv run aurelius-atlas-trace check` scoped to your own rule ids. It exits 2 offline on `main` for two
   pre-existing collection errors, so compare against your base rather than reading the exit code alone.
2. Run `nx lint aurelius-atlas-webapp` and `nx typecheck aurelius-atlas-webapp`. Zoneless and OnPush make a
   missed signal read hard to see in review, and the type checker catches more of it than a reviewer will.
3. Run the three docs gates on any page you touch: prettier, `zensical build --strict`, markdownlint. This
   page needs no `mkdocs.yaml` nav entry, matching the sibling plan page.

## Risks

| Risk                                                                                   | Mitigation                                                                                                                                                                                              |
| -------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 22.2 rewrites the read path of every screen, and one missed guard ships a stale render | Migrate one store per commit, and keep the store's own tests green at each commit. Start with `rule-verdicts.state.ts` (131 lines), the smallest, and end with `related-sections.state.ts` (870 lines). |
| 22.2's seam drifts into a mini framework, and gains retry, caching, and cancellation   | Four members and no more. Anything else stays in the store. This is the same limit that keeps `FailureHolder` small.                                                                                    |
| 22.4 moves a fetch trigger between two components and changes when the box paints      | Run the lineage e2e before and after, and pin the three states (pending, drawn, at rest) with a unit test on the new page-scoped store.                                                                 |
| 22.6's rename buries the gate change in a 30-file diff                                 | Two commits, move then gate. Prove the move with `git diff -w` and rename detection.                                                                                                                    |
| 22.3's sign-out clear touches auth wiring                                              | Keep it additive: one call in the logout path plus a test. Do not restructure the Keycloak providers in this increment.                                                                                 |

## Rollback

Every increment is a squash-merged pull request on `main`, so rollback is a `git revert` of one SHA.

1. **22.1 and 22.2** revert cleanly, because neither changes a wire shape or a stored value.
2. **22.3** leaves `ViewEntityService` reading through a cache injectable. A revert restores the inline map, and
   the new injectable becomes dead code. Delete it in the same revert, or the next reader finds two caches.
3. **22.4** moves signals between services. A revert restores the old import graph in one commit. Run the
   lineage e2e after the revert, because the drawer's route wiring is the part most likely to conflict.

## Not checked

This plan came from reading source, tests, and the repo's own plan conventions on `main` on 2026-11-29. It
ran no unit test, no e2e, no lint, and no docs build. It did not read the webapp's 2,580-line details spec, the
Storybook stories, the `libs/angular/aurelius-atlas-observability` internals, or the Angular UI library past
its dark-mode service. Every line reference came from reading the file, and the Angular API facts came from
the pinned package's own typings and bundle.
