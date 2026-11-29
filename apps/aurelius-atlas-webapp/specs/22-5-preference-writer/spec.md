# 22.5 One writer for stored preferences

- **Status:** in review
- **Pull request:** [#504](https://github.com/aureliusenterprise/aurelius-atlas/pull/504)
- **Records:** THM-01 to THM-03 new; DD-927 to DD-929; relies on 7.14 (SPL-04,
  SPL-09, SPL-10, DD-160, DD-161), 7.15 (SPL-15, DD-542), 7.23 (CHT-112,
  DD-159), and the
  [front end state plan](../../../../docs/architecture/platform/front-end-state-plan.md)
  (finding 6, increment 22.5).

## Scope

`settings/user-preference.ts` is the persistence seam. Its comment states a
rule (SPL-09, DD-160): it is the only code in the app that reads or writes
`localStorage` for settings, and every preference owner writes through it. The
[front end state plan](../../../../docs/architecture/platform/front-end-state-plan.md)
finding 6 reads the codebase and reports three breaks of that rule.

This increment reads the seam again and finds that the app already keeps it.
The three lines the plan names as breaks (`DarkModeService` at
`libs/angular/aurelius-atlas-ui/src/lib/dark-mode/dark-mode.service.ts:68`,
`:112`, `:114`) all write one key, `data-theme`, and the service is not in the
app. It ships from the UI library, and the plan's own scope keeps the theme
owner in the library ("only the theme owner changes there, and only its
persistence call"). The plan offers two shapes: wrap the library service so its
write goes through the seam, or record the exemption.

Wrapping the library service breaks the no-flash theme. `persisted()` stores
JSON, so a theme write would store `"dark"` with quotes. The pre-render in
`index.html` reads that key before Angular runs and checks it against the bare
word `dark`. CSP allows that script only by its hash (CHT-112), so it cannot
learn JSON without a change to the pinned hash. A dark user who wraps the theme
flashes the light scheme on every load. The plan's fallback applies: the theme
keeps its write in the library, and the exemption is recorded where the rule
lives (THM-02).

The rule now has three parts. The seam is the only storage writer in the app,
and a test that walks the source tree proves it (THM-01). The theme owner in the
UI library is the one written exception, with its raw-encoding reason (THM-02).
The tenant key stays in the seam and its comment records that it is a session
fact, not a preference (THM-03).

| Delivered                                  | Holds                                                       |
| ------------------------------------------ | ----------------------------------------------------------- |
| `settings/user-preference.ts`              | the seam, with the theme's exception named (THM-01, THM-02) |
| `settings/user-preference.spec.ts`         | the source-tree guard for THM-01                            |
| `libs/angular/aurelius-atlas-ui/AGENTS.md` | the library names its own exception and its reason (THM-02) |
| `docs/architecture/conversion/index.md`    | the roadmap row                                             |

Not in scope:

| Not delivered                                  | Lands with  | Why                                                                                                                          |
| ---------------------------------------------- | ----------- | ---------------------------------------------------------------------------------------------------------------------------- |
| Route the theme write through `persisted()`    | Not planned | `persisted()` stores JSON, and the pre-render reads the raw word before Angular runs (CHT-112). It flashes the wrong scheme. |
| Move `DarkModeService` into the app            | Not planned | The toggle and its stories ship from the UI library. The plan keeps the theme owner there.                                   |
| Fold the theme into `SettingsService`          | Not planned | The facade already delegates to one owner per category (SPL-10), and the theme already has one.                              |
| Rename `TENANT_KEY` or move it out of the seam | Not planned | The plan keeps it (a rename churns the settings surface for no gain). Its comment states it is a session fact.               |

## Semantics

Each rule the behaviour must obey, with an id that tests name in
`@pytest.mark.covers(..., rules=["THM-NN"])`. This is a TypeScript tree, so the
ids name their Vitest `it()` titles, the convention 8.17 states for this tree.

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                                              |
| ------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| THM-01 | Every preference the app reads or writes goes through `user-preference.ts`. No other file under `apps/aurelius-atlas-webapp/src` calls `localStorage` or `sessionStorage`. A test that walks the source tree names each file that does.                                                                                                                                           |
| THM-02 | The theme owner is the one recorded exception to THM-01. It lives in the UI library, writes `data-theme` itself, and stores the bare word `dark` or `light`, not JSON. `index.html`'s pre-render reads that word before Angular runs, and CSP allows that script by its hash (CHT-112). The seam's comment and the library's `AGENTS.md` both name this exception and its reason. |
| THM-03 | `TENANT_KEY` is the seam's second stored fact, and it is a session fact, not a preference. It carries the tenant the browser last signed in to (TNW-05, DD-634). Its key and its place in the seam stay. Its comment says it is a session fact and why it is not a preference.                                                                                                    |

## Aurelius origin

The front end state plan, finding 6 (one writer for stored preferences). No
Apache Atlas class is involved. The seam, the preference owners, and the theme
owner are all Aurelius code (7.14 and 7.12).

## Deviations

None from Apache Atlas. The settings panel and the theme are Aurelius code.

## Acceptance

| Check                                                                             | Command                               | Level |
| --------------------------------------------------------------------------------- | ------------------------------------- | ----- |
| The source-tree scan finds no storage writer outside the seam (THM-01)            | `nx test aurelius-atlas-webapp -c ci` | 0     |
| The theme owner persists the raw word, and its guard names the exception (THM-02) | `nx test aurelius-atlas-ui -c ci`     | 0     |
| The tenant round-trips through the seam and carries no settings prefix (THM-03)   | `nx test aurelius-atlas-webapp -c ci` | 0     |

The rule ids here are TypeScript, and `uv run aurelius-atlas-trace check` reads
pytest files only, so the THM rules join the check's gap list the way the LGY,
APC, and AEN families already do. Each `THM-NN` id instead names its Vitest
`it()` title, the convention 8.17 states for this tree.

This increment changes no screen. The theme, its pre-render, and the no-flash
behaviour already work (SPL-03, SPL-04, SPL-15, CHT-112), and this increment
does not change them. It guards the seam so a later owner cannot silently widen
it, and it records the one exception with its reason. The plan's scope keeps the
library, so the level-0 suites cover the rules. The theme's visual parity stays
where 7.12 and 7.30 proved it.
