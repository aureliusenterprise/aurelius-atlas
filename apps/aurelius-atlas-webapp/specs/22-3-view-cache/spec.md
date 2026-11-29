# 22.3 The view cache has an owner and a sign-out clear

- **Status:** in review
- **Pull request:** [#502](https://github.com/aureliusenterprise/aurelius-atlas/pull/502)
- **Records:** CCH-01 to CCH-06 new; DD-915 to DD-917 (the
  [library part](../../../../libs/angular/aurelius-atlas-data-access/specs/22-3-view-cache/design.md))
  and DD-918 to DD-920 (here);
  relies on 16.5b (VDR-07, DD-605), 7.3 (TNW-02), 15.1 (TDL-08), and the
  [front end state plan](../../../../docs/architecture/platform/front-end-state-plan.md)
  (finding 4, increment 22.3).

This page is the `aurelius-atlas-webapp` part of increment 22.3; its rule table
is the increment's shared set. The other part is with
[`aurelius-atlas-data-access`](../../../../libs/angular/aurelius-atlas-data-access/specs/22-3-view-cache/spec.md).

## Scope

The webapp remembers the last fifty entity views in memory, and nothing clears
that memory when a person signs out. It is safe today only because Keycloak
logout is a full page redirect, and no test or code enforces that. The cache
also sits inside a thin typed client that decides its own size, its own
eviction order, and hands out an `evict`. Separately, two reads of the Atlas API
skip the client: `shell/dashboards.service.ts` injects `HttpClient`, and
`tenancy.ts` fetches raw at bootstrap. The plan calls this finding 4, and it
gives finding 9's two escaped reads a row here.

This increment gives the cache an owner, names what signing out destroys, and
moves both escaped reads into the client.

| Delivered                               | Holds                                         |
| --------------------------------------- | --------------------------------------------- |
| `shell/sign-out.ts`                     | the sign-out list the stores join (CCH-04)    |
| `shell/header.component.ts`             | the logout path that clears the list (CCH-04) |
| `shell/dashboards.service.ts`           | the dashboards read on the client (CCH-05)    |
| `tenancy.ts`                            | the policy half only; the read left (CCH-05)  |
| `AGENTS.md`                             | the sign-out rule for the next root store     |
| `docs/architecture/conversion/index.md` | the roadmap row                               |

Not in scope:

| Not delivered                                                  | Lands with | Why                                                                                                                                                                                                          |
| -------------------------------------------------------------- | ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Tenant-namespaced cache keys                                   | –          | One cache per browser session, emptied at sign-out, is what CCH-03 and CCH-04 give. Namespacing keeps every person's rows for the session and grows without a bound (DD-916)                                 |
| A clear of the alerts drawer                                   | –          | The alert groups are the app's own read failures, not another person's answers, and 7.15's ALR rules never say the feed crosses a sign-out. Changing it needs its own rule (DD-920)                          |
| A clear of `Session`, `VersionService`, or the settings stores | –          | `Session` reads the token from Keycloak on demand, the version is not a person's answer, and the settings stores write `localStorage` on purpose (SPL-07, SPL-11). None holds another person's data (DD-920) |
| Cancelling a read in flight when the person signs out          | –          | The sign-out navigates away, so an in-flight call answers nothing. Angular's `HttpClient` has no abort in this version, the same limit 22.2's seam records (DD-909)                                          |
| Any change to who may see the dashboards link                  | –          | TDL-06 and TDL-07 stay the server's rule. This increment changes only which file sends the call                                                                                                              |

## Semantics

The view cache is the in-memory map of recently read `EntityView`s. The sign-out
list is the set of root-scoped stores that keep an answer in memory past one
person's session. The client is `aurelius-atlas-data-access`, whose rule is that
every Atlas API endpoint gets a typed method there (CCH-05, APC-01). The shared
rule table below is restated in both parts of this increment.

| Id     | Rule                                                                                                                                                                                                                                                                                                   |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| CCH-01 | `EntityViewCache` (`aurelius-atlas-data-access`) owns the in-memory views: the map, its cap, the eviction order, and `clear()`. `ViewEntityService` holds no map of its own. It reads the cache first, asks the door for a guid the cache does not hold, and hands the door's answer to the cache.     |
| CCH-02 | The cap and the order do not change. The last fifty views are kept, the oldest one leaves when the fifty-first arrives, and a re-read moves its view to the front (VDR-07, DD-605).                                                                                                                    |
| CCH-03 | `clear()` empties the cache. The next read of any guid goes to the door, and no answer is served from memory.                                                                                                                                                                                          |
| CCH-04 | Signing out clears every store on the sign-out list before the browser leaves for the provider (SHC-05). The list holds the view cache and the dashboards link. A new root-scoped store that keeps another person's answer joins the list, and its own spec names that rule.                           |
| CCH-05 | Every read of the Atlas API walks a typed method in `aurelius-atlas-data-access` (APC-01). No webapp file injects `HttpClient` or fetches an `/api` URL.                                                                                                                                               |
| CCH-06 | The tenancy read keeps its posture (TNW-02): it runs before sign-in, it carries no bearer token, and a failure stops the start. The dashboards read runs behind the guard with the bearer token, and a failed answer leaves no link and makes no noise (TDL-08, TDL-09). Both read through the client. |

## Aurelius origin

Apache Atlas 2.4.0 has no in-memory view cache, no Aurelius tenancy route, and
no Aurelius dashboards route. The cache is Aurelius's own (ADR 064, DD-605), the
sign-out button is the legacy navbar's, and the view family's read door arrived
with 16.5b. Every CCH rule therefore states Aurelius behaviour. The rules the
increment preserves keep their original ids (VDR-07, TNW-02, TDL-08), and this
spec only names the owner of what those ids relied on.

## Deviations

None from Apache Atlas. This increment changes no wire behaviour and no answer
that leaves the server, so it adds no row to
[Deviations](../../../../docs/architecture/conversion/deviations.md). The tenancy
read still sends no bearer token at bootstrap, which is TNW-02's existing
posture rather than a new deviation.

## Acceptance

| Check                                                          | Command                                     | Level |
| -------------------------------------------------------------- | ------------------------------------------- | ----- |
| The sign-out cases pass and the dashboards cases are unchanged | `nx test aurelius-atlas-webapp -c ci`       | 0     |
| The cache and tenancy cases pass (library part)                | `nx test aurelius-atlas-data-access -c ci`  | 0     |
| The app still type-checks                                      | `npx tsc -p tsconfig.app.json --noEmit`     | 0     |
| Lint clean (0 errors)                                          | `nx lint aurelius-atlas-webapp`             | 0     |
| The purity gate stays green                                    | `nx run aurelius-atlas-webapp:check-purity` | 0     |
| The save and restore round trip still paints the saved view    | `nx e2e aurelius-atlas-webapp`              | 2     |

The rule ids here are TypeScript, and `uv run aurelius-atlas-trace check` reads
pytest files only, so the CCH rules join the check's gap list the way the APC and
AEN families already do. Each `CCH-NN` id instead names its Vitest `it()` title,
the convention 8.17 states for this tree.
