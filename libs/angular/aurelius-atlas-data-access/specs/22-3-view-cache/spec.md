# 22.3 The view cache has an owner and a sign-out clear

- **Status:** in review
- **Pull request:** [#502](https://github.com/aureliusenterprise/aurelius-atlas/pull/502)
- **Records:** CCH-01 to CCH-06 new; DD-915 to DD-917 (here) and DD-918 to DD-920
  (the [webapp part](../../../../../apps/aurelius-atlas-webapp/specs/22-3-view-cache/spec.md));
  relies on 16.5b (VDR-07, DD-605), 7.3 (TNW-02, APC-01), 15.1 (TDL-08), and the
  [front end state plan](../../../../../docs/architecture/platform/front-end-state-plan.md)
  (finding 4, increment 22.3).

This page is the `aurelius-atlas-data-access` part of increment 22.3; its rule
table is the increment's shared set. The other part is with
[`aurelius-atlas-webapp`](../../../../../apps/aurelius-atlas-webapp/specs/22-3-view-cache/spec.md).

## Scope

This library owns two of the increment's three problems. The view cache sits
inside `ViewEntityService`, a thin typed client that also decides the cache size,
the eviction order, and hands out an `evict` — the library's own rule says it is
a typed client and nothing else. And two reads of the Atlas API happen outside
the library: the dashboards read injects `HttpClient` in the webapp, and the
tenancy read fetches raw at bootstrap.

| Delivered                                 | Holds                                                    |
| ----------------------------------------- | -------------------------------------------------------- |
| `src/lib/aurelius/entity-view-cache.ts`   | the map, the cap, the order, `evict`, `clear` (CCH-01)   |
| `src/lib/aurelius/view-entity.service.ts` | the read door, now through the cache (CCH-01, CCH-02)    |
| `src/lib/aurelius/tenancy.service.ts`     | `TenancyService.readDashboards()`, `loadTenancyAnswer()` |
| `src/lib/aurelius/atlas-tenancy.ts`       | the two answer shapes (TNW-01, TDL-01)                   |
| `src/index.ts`                            | the three new exports                                    |

Not in scope:

| Not delivered                                                                | Lands with  | Why                                                                                                                                         |
| ---------------------------------------------------------------------------- | ----------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| The sign-out list, and the call that clears it                               | webapp part | The sign-out path is the webapp's shell (SHC-05). The library only owns what it clears (CCH-04, DD-918)                                     |
| A cache that keeps a second person's rows under a different key              | –           | The clear at sign-out is the rule, and a key prefix would keep every row for the session (DD-916)                                           |
| A typed method for the Keycloak account REST (`account-language.service.ts`) | –           | That endpoint is Keycloak's, not the Atlas API, so CCH-05 does not reach it. The library holds only Atlas API clients (its own layout rule) |
| A typed method for `/config.json`                                            | –           | The runtime config is the deployment's file on the webapp's own origin, read before any provider exists (SHL-10)                            |

## Semantics

The shared rule table below is restated in both parts of this increment.

| Id     | Rule                                                                                                                                                                                                                                                                                                   |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| CCH-01 | `EntityViewCache` (`aurelius-atlas-data-access`) owns the in-memory views: the map, its cap, the eviction order, and `clear()`. `ViewEntityService` holds no map of its own. It reads the cache first, asks the door for a guid the cache does not hold, and hands the door's answer to the cache.     |
| CCH-02 | The cap and the order do not change. The last fifty views are kept, the oldest one leaves when the fifty-first arrives, and a re-read moves its view to the front (VDR-07, DD-605).                                                                                                                    |
| CCH-03 | `clear()` empties the cache. The next read of any guid goes to the door, and no answer is served from memory.                                                                                                                                                                                          |
| CCH-04 | Signing out clears every store on the sign-out list before the browser leaves for the provider (SHC-05). The list holds the view cache and the dashboards link. A new root-scoped store that keeps another person's answer joins the list, and its own spec names that rule.                           |
| CCH-05 | Every read of the Atlas API walks a typed method in `aurelius-atlas-data-access` (APC-01). No webapp file injects `HttpClient` or fetches an `/api` URL.                                                                                                                                               |
| CCH-06 | The tenancy read keeps its posture (TNW-02): it runs before sign-in, it carries no bearer token, and a failure stops the start. The dashboards read runs behind the guard with the bearer token, and a failed answer leaves no link and makes no noise (TDL-08, TDL-09). Both read through the client. |

## Aurelius origin

Apache Atlas 2.4.0 has no Aurelius view cache, no `/aurelius/v1/tenancy` route,
and no `/aurelius/v1/tenancy/dashboards` route. Both routes are Aurelius's own
(TNW-01 and TDL-01), and their client methods join the Aurelius family of this
library beside the search door and the verdicts door (DD-917). Every CCH rule
therefore states Aurelius behaviour.

## Deviations

None from Apache Atlas. This increment changes no endpoint, no request, and no
answer, so it adds no row to
[Deviations](../../../../../docs/architecture/conversion/deviations.md). Both new
methods send the same `GET` the webapp sends today, from the same base.

## Acceptance

| Check                                                         | Command                                    | Level |
| ------------------------------------------------------------- | ------------------------------------------ | ----- |
| The cache cases pass, and the view door's cases are unchanged | `nx test aurelius-atlas-data-access -c ci` | 0     |
| The two new client methods' cases pass                        | `nx test aurelius-atlas-data-access -c ci` | 0     |
| The library builds                                            | `nx build aurelius-atlas-data-access`      | 0     |
| Lint clean                                                    | `nx lint aurelius-atlas-data-access`       | 0     |

Each `CCH-NN` id names its Vitest `it()` title, the convention 8.17 states for
this tree. The trace check reads pytest files only, so the CCH rules join its gap
list the way the APC and AEN families already do.
