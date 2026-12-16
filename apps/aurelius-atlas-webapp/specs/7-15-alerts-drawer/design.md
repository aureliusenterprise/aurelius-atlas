# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md), moved from the [Design
Log](../../../../docs/architecture/conversion/design-log.md). Its
[rules](../../../../docs/architecture/conversion/design-log.md#rules) still apply: an accepted entry is
never edited except its status line, and a changed decision is a new entry that supersedes the old one.

## Entries

### DD-171. The alerts store groups by a quiet window

- **Status:** Accepted
- **Increment:** 7.15
- **Date:** 2026-10-21

**Decision.** `AlertsService` is the app's one alert door (ALR-03): an
in-memory signal list of groups, newest first, capped at 30 (oldest
evicted). Grouping is a quiet window — an alert whose key (severity +
source + message) matches the **newest** group's merges into it while
the window is open (60 s from that group's last alert: `count` +1,
`lastSeen` moves); after the gap, a new group starts. A `newGroups`
counter counts arrivals, not alerts (merges do not move it — ALR-02a's
ring signal). The clock is an injectable token (`ALERT_CLOCK`), not
fake timers.

**Reason.** The user's review of the plan: "Sometimes the same error
occurs multiple times in quick succession. I'd like to be able to group
notifications so the user doesn't get overloaded." A flapping endpoint
fails per retry — ungrouped, one drawer row per failure. Merging by key
shows a burst as one row with a count (×7, 14:20–14:22). The window
bound keeps history honest: merging session-wide would weld an hour-old
error to a new burst of the same message; after the gap the old burst
is context, and the new one needs its own row. The newest-only merge
keeps the store append-only (a burst ends when anything else arrives —
the row's count is the burst's, not the message's total).

**Alternatives.** Merge into any group with the same key, session-wide
(one row per message forever — the user's phrasing "in quick
succession" named a window, and history loses its timestamps).
Timestamp-bucketed grouping (fixed 60 s bins split a burst at a bin
edge). A capped ring of raw alerts, grouped at render (the store then
knows nothing, and every consumer re-derives the same groups; the
bell's ring needs arrival counting, which raw-alert caps lose).
`fakeAsync`/`tick` for the window (the token clock makes the window a
constructor argument of the test, no zone patching under zoneless).

**Consequences.** In-memory: alerts die with the tab — session events,
not preferences; the persisted lane is DD-161's and this stays out of
it. `AlertGroup` (the ui-lib model, ALR-10) is the store's public row;
the merge-key `source` is internal to the store. A 60 s constant;
raising it is a one-line change. The cap's eviction is silent (alerts
are cheap, the drawer is not an archive).

### DD-172. The app's ErrorHandler chains: alert, then trace

- **Status:** Accepted
- **Increment:** 7.15
- **Date:** 2026-10-21

**Decision.** The root `ErrorHandler` is `AlertsErrorHandler`,
composing the trace handler: record the uncaught error as an `error`
alert (source `app`), then delegate to `AureliusTraceErrorHandler`,
which keeps its own delegation to Angular's default (ALR-04).
Recording is wrapped in try/catch — alerting must never break the
error path. The composition is a factory in `app.config.ts`
(`useFactory: alertsErrorHandlerFactory`), not a class the app
subclasses.

**Reason.** SHL-14's telemetry (7.1) owns the root handler; the alerts
drawer (ALR-04) needs the same event. Composition keeps both promises
exactly: the trace handler sees the untouched error, the user sees the
alert. The order is record-first: a delegate that throws (the default
handler re-throws in dev mode) must not cost the user the alert.

**Alternatives.** Subclass the trace handler (`super.handleError` then
record — the user's alert would depend on the delegate surviving, and
the app inherits a library's constructor). A second `ErrorHandler`
provider (DI: one token, one value). `provideEnvironmentInitializer`
with `window.addEventListener("error")` (the listeners are the DI
handler's input, `provideBrowserGlobalErrorListeners` already wires
them; a second listener double-records).

**Consequences.** Every uncaught error is now user-visible — noisy
runtime bugs surface in the drawer (the intent, ALR-04; the store's
window, DD-171, absorbs repeat spam). The trace path is unchanged: the
`app.config.spec.ts` provider-set specs keep SHL-14's shape.

### DD-173. The HTTP reporter: 5xx and network failures on /api

- **Status:** Accepted
- **Increment:** 7.15
- **Date:** 2026-10-21

**Decision.** A functional interceptor, last of the three on
`provideHttpClient`, watches the response and reports the reportable
set (ALR-05): `5xx` responses and status-0 network failures on URLs
matching `/api/` — the bearer interceptor's pattern (APC-06), not a
hardcoded prefix. The message names method, path, and status (`no
response` for status 0) and rides the server's plain `error` message
when it sends one. The interceptor reports and re-throws; the caller's
observable is untouched. 4xx is silent.

**Reason.** The user asked for "any app error messages if they occur"
— a failing catalogue call is the app's most common real error. The
`5xx`-plus-network cut is the plan's standing default, accepted: a 4xx
is a client-side correction the calling feature already handles (its
form, its not-found view), and reporting it would train users to
ignore the drawer. The report is the drawer's, not the caller's:
7.4+ features keep their own `onError` UX; DD-171's window folds the
pairs into one row.

**Alternatives.** Per-call `onError` reporting at each feature (every
slice re-wires it, and un-wired calls go missing). Reporting 4xx too
(the noise the plan asked about; Atlas proxies 404 through the 6.x
ramp). A `HttpInterceptorFn` on the data-access library (the SDK is
feature code's door; the app owns chrome-level alerting — the
interceptor sits in the webapp's provider chain, where the bearer and
OTLP interceptors sit).

**Consequences.** A failed `/api` call is visible twice when the
feature also shows its own error (accepted: the drawer is the
collected record). The status-0 case cannot tell an offline browser
from a refused connection — one message covers both.

### DD-174. The bell: severity badge and ring, one outlet

- **Status:** Accepted
- **Increment:** 7.15
- **Date:** 2026-10-21

**Decision.** The header bell is the gear's pattern (DD-166, DD-167):
a `navbar-item` routerLink to `(drawer:alerts)`, `is-active` while
open, and the one `drawer` outlet swaps the settings panel and the
alerts drawer (ALR-01). It carries the ui-lib `Badge`: a presence dot,
visible while the store is non-empty, coloured by the highest severity
present — presence, not a count, no read-state (ALR-02). The dot is
`aria-hidden`: inside the bell's link it would join the link's
accessible name. New groups animate the bell, a ~650 ms Web Animations
pendulum swing on the icon (the effect watches `newGroups`, so a burst
rings once, ALR-02a); `prefers-reduced-motion: reduce` skips it.

**Reason.** The user asked for a badge "to indicate notifications are
available", the "color of the highest severity notification available",
and "a little animation on the bell whenever an alert becomes
available" — the ring is the arrival, the dot is the presence, the
colour is the worst. Presence beats a count: the store caps at 30 and
merges bursts, so a count badge overflows its own model. The
single-outlet swap is DD-166's mechanism with a second segment (the
URL owns which drawer is open; the locale switch's reload keeps it,
SPL-14's mechanic reused). The ring is WAAPI, not a CSS class: the
animation restarts cleanly mid-swing (a class re-trigger needs a
reflow hack); the pivot (`transform-origin: top center`) is scss on
the icon, the keyframes are the component's.

**Alternatives.** A count badge (Bulma's `.tag`, overflow-prone,
read-state invented for it). An unread-only dot (the user's word was
"available", not "unread"). A CSS `@keyframes` class toggle (the
re-trigger hack; reduced-motion media queries alone cannot skip a
JS-driven replay). `@angular/animations` (not a dependency; the zoneless
app has no animation renderer, WAAPI is the browser's).

**Consequences.** The dot's contrast on the navbar bands is the
Badge's problem (its ring, DD-175's note); the header keeps the
DD-168 slate. The dot is a component, not Bulma's `.badge` idiom (the
lib has no Bulma DOM assumptions). A future read-model (server events,
6.x) adds a source to the store, not a new door.

### DD-706. An expired session signs the user in again

- **Status:** Proposed
- **Increment:** 7.15 (a fix, 2026-11-19)
- **Date:** 2026-11-19

**Decision.** A `401` from a URL that carries a bearer token (APC-06:
`/api`, `/lineage-model`, `/validate-entity`) goes to `SessionExpiry`
(ALR-13). It adds one `warning` alert naming the expired session and calls
`keycloak.login` with the current page as the redirect. A single flag makes
the alert and the sign-in fire once, however many calls report the expiry.
Every other `4xx`, `403` included, stays silent (ALR-05, DD-173).

**Reason.** keycloak-angular refreshes the access token before it sends a
signed call (APC-07). So a `401` the app sees means the refresh failed too:
the session is gone, and only an interactive sign-in recovers it. The root
guard (APC-05) signs a person in on navigation, and a session that dies
between navigations never reaches that guard. Before this fix such a `401`
made no alert at all, because DD-173 keeps every `4xx` silent. That silence
is right for a `400` or a `404`, which the calling feature already handles.
It is wrong for a `401` on a signed URL, where no feature can fix the
response. The header offers Account-security and Logout, never a sign-in, so
the person's only recovery was a reload into the guard.

**Alternatives.** A warning alert with no sign-in (leaves the person stranded
until they reload and hit the guard). A button in the alert row (the
`AlertGroup` model has no action field, and adding one reaches across the ui
lib for one message). `keycloak.updateToken` on the `401` (that refresh runs
before the call already, so a retry repeats the call the server refused). A
silent re-auth through the refresh token (there is none left, which is what
the `401` means).

**Consequences.** One status leaves DD-173's silence, on the signed URLs
only. The sign-in is a navigation, so a half-filled form is lost. The alert
names what is happening before it happens. A `401` that is not a session
loss (a wrong audience) bounces once and then stops, which is what the single
flag buys. A reload lets the guard start a new attempt. The validate-entity
URL joins the auth-aware set, although it stays out of the `5xx` reporting
set.

### DD-1028. One sign-in navigation per page load

- **Status:** Proposed
- **Increment:** 7.15 (a fix, 2026-12-16)
- **Date:** 2026-12-16

**Decision.** The root guard (APC-05) and the expired-session door (ALR-13,
DD-706) both start a sign-in through one shared `signInOnce` helper. It keeps
the first `keycloak.login` in flight and hands the same promise to any caller
that asks while it runs, so a page load navigates to Keycloak once. The lock
is released when that sign-in's promise settles, or after a five-second
navigation window — whichever comes first — because the shipped default
adapter's `login` never settles (`assign(...)` followed by
`await new Promise(() => {})`), so the settle alone could never release it and
a navigation that in fact never left the document would strand the page. Only
the sign-in that owns the lock may clear it, so a late settle cannot release a
later sign-in's lock. Both doors ask for the same scopes: with tenancy on, the
expired-session door passes the organization scope (`SIGN_IN_SCOPE`, TNW-04)
exactly as the guard does, since whoever asks first decides them. The door
re-arms when its sign-in rejects (the IdP unreachable), so a later `401` may
try again rather than find the page silently stuck on a dead session. The
header's "Switch tenant" (DD-635) still calls `keycloak.login` directly: it is
a deliberate second sign-in, not a race.

**Reason.** `keycloak.login` navigates the window and its promise settles only
on Keycloak's page, so a second call while the first is in flight is a second
document request to the same auth URL. Chromium and WebKit let the first
through; Firefox aborts both (`NS_BINDING_ABORTED`) and the page is stranded
where it was. After a sign-out both callers fire on the same boot — the guard
for the missing session, the interceptor for the version read the boot makes
with it gone — which is how the sign-in page never appeared on Firefox and the
logout scenario hung on `/search/browse`.

**Alternatives.** Suppress the interceptor's sign-in while the guard's runs
(needs the two to know about each other). Make `admin/version` an open path
(Apache Atlas 2.4.0 requires auth there, so it would be a deviation, not a
fix). Poll the URL in the test instead (hides the abort; the real page still
never reached the form when both legs aborted).

**Consequences.** A page load starts at most one sign-in navigation per
five-second window — far above the few milliseconds that separate the two
callers on one boot, short enough that a stranded page recovers by itself. The
module-level lock is the one exception to the webapp's "Where state lives"
rule; `store-naming.spec.ts` pins the exceptions by name. The guard's and the
door's redirect URIs differ, so the first caller's target wins — correct,
because the loser's page is leaving anyway, and both now ask for the same
scopes.
