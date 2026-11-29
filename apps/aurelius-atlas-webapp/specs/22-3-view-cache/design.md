# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). The
[rules](../../../../docs/architecture/conversion/design-log.md#rules) of the
design log apply: an accepted entry is never edited except its status line, and
a changed decision is a new entry that supersedes the old one. The library holds
this increment's other three entries, DD-915 to DD-917, in
[its own design record](../../../../libs/angular/aurelius-atlas-data-access/specs/22-3-view-cache/design.md).

## DD-918. The sign-out list is a webapp file, and each store joins it

- **Status:** Proposed
- **Increment:** 22.3
- **Date:** 2026-11-29
- **Supersedes:** –

**Decision.** `shell/sign-out.ts` exports `ClearOnSignOut` (one member: `clear()`)
and the root-scoped `SignOut` service, which holds the list and walks it in
`clearAll()`. The view cache and the dashboards link are its two members today.
`ShellHeader.logout()` calls `clearAll()` immediately before `keycloak.logout()`,
so the memory is empty before the browser leaves for the provider (SHC-05). The
webapp's `AGENTS.md` states the rule for the next root-scoped store.

**Why.** The finding is that the sign-out clears nothing and stays safe only by
accident. The fix must be visible in one place, because the next root store is
what breaks it. A list a reader can count does that, and one test over the list
proves each member empties. Putting the call in the logout path, and nowhere else,
means no store has to know about Keycloak. The order does not matter today: both
members empty their own memory and neither reads the other.

**Considered and rejected.** _Let each store subscribe to a Keycloak event_ —
every store would need the auth client, and the list would exist only in
subscribers nobody can list, which is the accident this increment removes. _Clear
in a router guard on the logout route_ — sign-out is not a route in this app; the
button calls `keycloak.logout()` directly (SHC-05, DD-428). _Give the store a
list of class tokens to inject_ — injection order across root singletons is not a
rule anyone wrote down, and an array of `clear()` calls needs none.

## DD-919. Tenancy's read moves to the library, its policy stays in the webapp

- **Status:** Proposed
- **Increment:** 22.3
- **Date:** 2026-11-29
- **Supersedes:** –

**Decision.** `tenancy.ts` keeps `Tenancy`, `TENANCY`, `parseTenancy`, the tenant
claims, and the remembered tenant. The network leaves it: `initialize()` calls the
library function `loadTenancyAnswer(apiBaseUrl)` instead of a local `fetch`, and
still runs the answer through `parseTenancy` (TNW-02). The library owns the URL
and the `GET`; the webapp owns what a readable answer must contain and what a
failure costs. The origin guard moves to the library, where `API_BASE_URL` lives
(APC-01).

**Why.** The read happens before any provider exists, so it cannot inject
`TenancyService`. A function in the library still satisfies CCH-05, because the
endpoint now has a typed method in the client and no webapp file fetches an `/api`
URL. Keeping the validation in the webapp keeps one fact in one place: `Tenancy`
is the webapp's view of the answer, and the server's shape arrives as
`TenancyAnswer` (DD-917).

**Considered and rejected.** _Leave the fetch_ — it is finding 9's escaped read,
and the plan gives it this row. Its same-origin guarantee is worth more as a
library rule than as a webapp helper. _Inject `TenancyService` through
`fetch`-free `HttpClient` at bootstrap_ — `provideHttpClient` runs after the
config and tenancy loads, so the call would need its own `HttpClient` built by
hand. _Move `parseTenancy` into the library_ — the library then exports the webapp
policy type and the token for one caller, and a start failure names a library error
where the message belongs to `initialize()` (TNW-02, SHL-02).

## DD-920. The dashboards link clears, the alerts drawer does not

- **Status:** Proposed
- **Increment:** 22.3
- **Date:** 2026-11-29
- **Supersedes:** –

**Decision.** `DashboardsService` gains `clear()`, and joins the sign-out list. It
reads through `TenancyService.readDashboards()` (DD-917) and keeps its own posture
(TDL-08, TDL-09): tenancy off sends nothing, a refusal or an error leaves no link
and makes no noise. The alerts drawer, `Session`, `VersionService`, and the
settings stores stay off the list.

**Why.** The link is the tenant's answer about what this person may see, so a
second person must not read it from memory. The other four do not hold another
person's answer: the alert groups are the app's own failed reads (ALR-02), the
session identity comes from the live Keycloak token, the version is the release
number (VER-01), and the settings stores write `localStorage` on purpose (SPL-07,
SPL-11). Adding them would turn CCH-04 into a rule that clears state the app wants
kept, and 7.15 never says the feed crosses a sign-out.

**Considered and rejected.** _Clear the alerts too_ — it needs its own rule, since
a person may sign out while reading an alert that explains why. _Clear nothing but
the cache_ — CCH-04 says the list holds what keeps another person's answer, and the
dashboards link is exactly that.
