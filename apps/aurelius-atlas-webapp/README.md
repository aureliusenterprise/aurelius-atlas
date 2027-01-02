# aurelius-atlas-webapp

The Aurelius Atlas webapp: the legacy Aurelius interface (Angular 17,
`aureliusenterprise/aurelius` `apps/atlas`) rewritten in Angular idiom, slice by
slice, on Angular 22. Per [ADR 053](../../docs/architecture/adr/053-the-webapp-is-rewritten-in-angular-idiom-slice-by-slice.md)
this is a rewrite, not a transplant: zoneless, standalone, signals — the
legacy NgModules, `@models4insight/*` libs, custom Redux state, and
ngx-translate are never ported (enforced by `scripts/check-webapp-purity.sh`).

The increment ledger for this track is the 7.x series:
[7-0 foundation](specs/7-0-webapp-foundation/spec.md),
[7-1 shell](specs/7-1-webapp-shell/spec.md),
[7-3 API client + auth](specs/7-3-api-client-auth/spec.md),
[7-5 landing page](specs/7-5-browse-landing/spec.md),
[7-11 shell chrome](specs/7-11-shell-chrome/spec.md),
[7-12 theme, branding and layout](specs/7-12-theme-branding-layout/spec.md).

## Features (slice 7.1 — shell + localisation)

- `bootstrapApplication` + `provideZonelessChangeDetection`; no `NgModule`
- Runtime config: `/config.json` is fetched and validated into the typed
  `AppConfig` at bootstrap (`src/app/config.ts`); a missing or malformed file
  fails loudly. Only the development build bundles it (`dev/config.json`)
- Root component renders the router outlet; `''` redirects to
  `/search/browse` (the Aurelius default destination), `'**'` falls back to it,
  scroll position is restored on back/forward (the bare outlet is framed by the
  shell chrome since 7.11, SHC-01)
- `en-US` and `nl-NL` builds; the full Aurelius dictionary (495 leaves / 105
  key trees) is bridged into XLIFF catalogues keyed by the legacy dotted paths
  (`@@search.browse.description`), verified by `i18n-completeness.spec.ts`
- Static nginx image (`dhi.io/nginx`, TLS 8080) serving the locale tree with
  same-origin `/api/` and `/otel/` proxies, CSP `connect-src 'self'`
- OpenTelemetry: traces and Core Web Vitals metrics exported via
  `otelExporterUrl` (`/otel/v1/traces`), uncaught errors recorded as span
  events, and `traceparent` propagated on HTTP calls — all through
  `aurelius-atlas-observability`, replacing the Aurelius Google Analytics and
  clickstream paths (DD-129). Exports carry the signed-in user's Keycloak
  token (DD-193): the collector's browser leg validates it via OIDC, so
  telemetry is attributed; logged-out pushes are rejected (accepted loss)

Not wired yet by design: the navbar's search bar and nav buttons (7.4, DD-140),
and server-side token verification (6.1 — the bearer token rides from day one
and is inert until then, DD-141).

## Features (slice 7.3 — API client + auth wiring)

- Auth: `keycloak-angular` with `check-sso` + silent-SSO
  (`public/silent-check-sso.html`); every route sits behind a root
  `createAuthGuard` whose guard redirects to Keycloak login with the current
  URL as `redirect_uri` (APC-05, DD-141 — replacing the Aurelius
  `libs/authentication` wholesale)
- Bearer token on `/api` via `includeBearerTokenInterceptor`; refresh is
  keycloak-angular's, the legacy `updateToken` loop is not ported (APC-06,
  APC-07, DD-004's in-memory token store)
- REST client: `aurelius-atlas-data-access`'s `TypeDefsService` and
  `AdminService` type the live server surface (typedefs + admin, DD-140); the
  client composes `${apiBaseUrl}/atlas/v2/...` — the Aurelius
  deployment-proxy coupling is not ported (APC-01, DD-139), so the dev proxy
  and the nginx image forward `/api` untouched (APC-08)
- Keycloak dev origins for 4300/4301 (serve) and 18444 (e2e) on the shared
  `aurelius` client (APC-09)

## Features (slice 7.5 — landing page / browse)

- `/search/browse` renders the Aurelius landing: the hero (`search.browse.title`
  plus the description paragraph, keeping the `#browse-placeholder` id) and the
  three context cards — business, technical, governance — in
  `src/app/search/browse/` (BRW-01)
- Every card's info icon opens its info modal — description paragraph plus the
  legacy static type/role table — composed from the 7.2 `aurelius-atlas-ui`
  `modal` (card anatomy) and `sortable-table` (BRW-03); open state is a
  `model()` signal on the card (BRW-05)
- The page issues zero HTTP requests (BRW-04): all content is static, every
  string carries its `@@search.browse.*` bridge key, and the strings that must
  live in TypeScript use `$localize` with the same ids
- Deferred by design (BRW-06, DD-143): the cards' search fields and explore
  buttons arrive with the search slice (7.4), which is gated on the server
  search API (4.1 + 2.3); the Shell chrome landed with 7.11

## Features (slice 7.11 — shell chrome)

- The root frames every screen: the 7.2 `aurelius-atlas-ui` header above the
  outlet, the footer below it (SHC-01, superseding the bare outlet), as the
  Aurelius root wraps its outlet in `libs/shell`'s chrome (DD-145)
- Navbar, search-free (SHC-02..SHC-05, DD-145): app-name brand, the Aurelius
  Documentation link, the language dropdown, and the account dropdown —
  welcome line, Keycloak account console, and logout over `keycloak-angular`
  (the legacy `libs/authentication` session chrome is not ported)
- Language switch is a full-page navigation into the locale tree the image
  serves (DD-128): `localeHref` strips the active locale prefix and prepends
  the chosen one
- Footer (SHC-06): the app name from `/config.json` (`appName` in `AppConfig`,
  the Aurelius `shell` env block's role moving to `/config.json`, SHL-10), the
  copyright year from the browser's calendar, and the version from
  `admin/version` (VER-01/VER-04 — 7.34 moved the two build-time values out of
  the config)
- The `libs/shell` dictionaries (en, nl) join the XLIFF bridge
  (`@@shell.header.*`, `@@shell.footer.*`, SHC-07) — fixtures, generator, and
  completeness spec all extended

## Running

```bash
nx serve aurelius-atlas-webapp          # http://127.0.0.1:4300 (nl-NL: config nl-NL, port 4301)
```

The serve target starts its pair first: `aurelius-atlas-server` (:21000) and
Keycloak (:8080) come up via `dependsOn`, so a cold `nx serve` lands on the
Keycloak sign-in page and returns to the app after you sign in as
`aurelius-writer` (the dev-keycloak users). The dev server proxies `/api` →
:21000 and `/otel` → 4318 (HTTPS, verified against the local CA via
`NODE_EXTRA_CA_CERTS` from `.env.enc` — ADR 039); `/api` forwards with the
prefix intact (DD-139). `/config.json` is served from `dev/` (development build
only).

## Testing

```bash
nx test aurelius-atlas-webapp -c ci       # Vitest; runs check-purity first, never without -c ci
nx lint aurelius-atlas-webapp
nx run aurelius-atlas-webapp:check-purity # the legacy-construct gate (WBP-02)
nx e2e aurelius-atlas-webapp              # Playwright (chromium, firefox, webkit) against the image
nx extract-i18n aurelius-atlas-webapp     # refresh src/locale/messages.xlf (see below)
```

The XLIFF catalogues under `src/locale/` are **generated** from the vendored
legacy dictionaries (`tests/fixtures/*.json`) by
`tools/generate-legacy-catalogue.mjs` — run that after touching them, and keep
the completeness spec green. `nx extract-i18n` regenerates the template
catalogue from templates only; the bridge files are the source of truth for
dictionary keys (DD-128).

The e2e stack runs the **real** Atlas server container behind the nginx `/api/`
proxy on the dev Elasticsearch network (DD-142), with Keycloak on the host
stack. Its Compose fixture also reads the server's decrypted `.env` for the
matching development Redis password. Every page test signs in through the `authenticated` fixture
(`AURELIUS_ATLAS_WEBAPP_USERNAME`/`_PASSWORD` from `.env.enc`, the
`aurelius-writer` dev user); changing `infra/keycloak/import/master.json` needs a
full keycloak recreation (`docker compose -f infra/keycloak/docker-compose.yaml
down -v && up -d`) — Keycloak imports do not overwrite an existing realm.

## Features (slice 7.12 — theme, branding and layout)

The chrome looks like the legacy demo (SHM-01..06, DD-148). The Aurelius
brand library emits its palette and the legacy type metrics as Bulma 1
custom properties (`--bulma-link: #0073dd`, BlinkMacSystemFont-first
stack, 16px/1.5, `#4a4a4a` ink, 4.25rem navbar), with the tokens Bulma scopes
on components (`.navbar`, `.footer`) re-emitted there. The accent ramp is the
legacy theme's Bootstrap map — link `#0073dd`, info `#17a2b8`, success
`#28a745`, warning `#ffc107`, danger `#dc3545` — while `primary` stays
Bulma's own teal `#00d1b2` (the demo's landing icons) with white solid-fill
ink (DD-152). The mobile burger chrome follows the legacy: the burger
renders in navbar grey with the black hover plate (Bulma 1 tints it from
link), the burger menu's dropdowns blend into the band with no chevron
(Bulma 1 leaves white plates and shows the arrow — 0.9.4's mobile
rendering), and Logout is the legacy `a.navbar-item[role=button]` in
navbar ink, not a red button (DD-153). Bulma 1 re-tinted the
whole grey ramp (221 degrees) and re-weighted title/strong/button, so the
library re-emits Bulma 0.9.4's neutral channels — the `text`/`text-strong`
hue-saturation-lightness triplets and the `.title`/`.button` weights — to
keep headings, boxes and the navbar ink at the demo's `#4a4a4a`/`#363636`
(DD-151). Light mode is forced
via `data-theme="light"` on the document root — no OS dark until a switch
exists; the brand tokens sit outside the scheme machinery so a switch re-skins
without re-branding. The navbar is pinned (`is-fixed-top`, body
`has-navbar-fixed-top`) with its content in a Bulma `container`, branded
with `assets/aurelius-atlas-logo.png` (the ui-lib Header takes
`logo`/`logoCssClass`/`fixed`). The body is a flex column so the blue
`#0073dd` footer sits below the fold (the band is a full viewport, the
legacy `.is-tall-container` verbatim — DD-150), and page content is inset
on Bulma's grid: the landing wraps in `section.section > div.container`
(the legacy page anatomy, DD-150), the footer keeps its `container`, and
the content band between the bars is the demo's full-bleed `#f5f5f5`. The prod build sets
`optimization.styles.inlineCritical: false` (DD-149): Angular's critical-CSS
inliner loads the sheet `media="print"` for a swap script this zoneless CSR
app never runs, so the brand rules on `.navbar`/`.footer` applied in dev only.

## Features (slice 7.62 — History restore)

One rule decides every restore in the entity editor's History tab (HST-11,
DD-956). A line offers a restore exactly when it shows a struck-through old
value that the single-attribute door accepts. Changed attributes, removed
attributes and prose attributes all qualify. Relationships, list values and
added lines show no struck-through value, so they carry no control. The control
is a ghost button that names the value it writes (DD-959). The button shortens
a long label and its accessible name carries the whole value. A line whose old
value the entity already holds offers nothing, so a person cannot press a
restore that changes nothing (DD-957). After a write, the trail re-reads itself
while the tab stays open, so the restore's own row appears without a tab
switch (HST-19, DD-958). The outcome line names the attribute and the value.
The rules live in the increment's spec:
[7-62 History restore is consistent and calm](specs/7-62-restore-consistency/spec.md).

## Entity-change events

`RealtimeService` (`src/app/realtime/realtime.service.ts`) opens
`${apiBaseUrl}/aurelius/v1/events` through `ngx-sse-client` and the existing bearer-token
interceptor. It accepts only events for the signed-in tenant. It reconnects with backoff after a
stream failure and closes on sign-out or tenant switch.

The service evicts the affected GUIDs from `EntityViewCache`. `DetailsStore` reloads a visible
entity when its GUID is affected. The details page re-resolves affected relationship-seeded cards and
rows without resetting their filters or pagination. `SearchStore` reloads only loaded result cards named
by an event, using the current query and filters. Deleted or newly non-matching cards are removed.
Reconnection restarts visible reads because the stream has no replay. An open editor with unsaved changes
is protected from a reload. Heartbeat comments are not application events.

When the server has no Redis URL, the event endpoint answers `404` and the webapp reconnects with
backoff. The nginx proxies disable buffering for this long-lived request and keep it outside the
browser request rate limit.

## Refactoring conventions

- `DetailsStore` uses an Angular resource with the route GUID as its source. `ViewEntityService` is the only HTTP
  and cache door for entity views. Evict the cached view before reloading it.
- The data-access caches coalesce concurrent reads and cache successful responses. Classification writers invalidate
  the affected metadata. `SignOut.clearAll()` clears every root-scoped cache that holds tenant or user data.
- `DialogSession` owns the opening, draft capture, submission, cancellation, and closing contract. The parent
  owns the write and closes the route outlet after success.
- `withComponentInputBinding()` binds route values to matching component `input()` signals. Keep query-param
  orchestration separate when it adds risk, and close aux outlets with explicit navigation.
- `EditorCommands` owns server reads and writes. `EditorStore` owns form and draft state.

See `AGENTS.md` and the data-access `README.md` for implementation details.

## Deployment

The image serves each locale from its own directory with
`<base href="/<locale>/">`; the shipped `nginx.conf.template` (baked at
`/etc/nginx/conf.d/default.conf`) is a **template**: the
`${AURELIUS_ATLAS_WEBAPP_*}` placeholders (API/OTLP/Keycloak upstreams, TLS
names, trust anchor, DNS resolver) are resolved by the deployment, which mounts
a filled-in copy over that path. Unresolved placeholders make nginx fail at
startup instead of serving with template values (same pattern as the example
app; see its README for the envsubst/kustomize recipe). E2E ships such a
filled-in copy at `e2e/config/nginx.conf` (TLS + verified proxies, ADR 039).

The shipped config carries the **browser rate limit** on the `/api/` proxy
(SRV-09, DD-238): a `limit_req` leaky bucket keyed on the client address —
300r/m, burst 100, refusals answered 429 — with the private ranges
allowlisted (`geo`/`map` → empty key), so internal callers reaching the
server directly are never limited and the server itself carries no limiter. A
deployment with internal callers on public addresses extends the geo block
(one `0` entry per range). The e2e override carried a test-sized twin of the
bucket for the live-flood proof; DD-281 retired that proof and the twin with
it (the e2e `/api/` proxy is unlimited, as the shipped geo block leaves
suite traffic anyway).

The shipped config also carries an exact-match
`location = /.well-known/oauth-protected-resource/api` (24.1, AUT-16). A
client that reads its resource as `https://<host>/api` fetches the server's
metadata at that path. The location rewrites the request to the server's root
metadata route, `/.well-known/oauth-protected-resource`, through the `/api/`
upstream with the same certificate verification and `atlas_api` rate limit,
and forwards `Host $host` for resource selection. The dashboard host's path
form reaches the server's exact path-form route directly.

The shipped config also carries an exact-match
`location = /.well-known/oauth-protected-resource/validate-entity` (24.4, VE-12).
A client that reads its resource as `https://<host>/validate-entity` fetches
the validate-entity API's metadata at that path. The location rewrites the
request to the app's root metadata route, `/.well-known/oauth-protected-resource`,
through the validate-entity upstream with the same certificate verification and
`atlas_validate_entity` rate limit, and forwards `Host $host` for resource
selection. The app registers no path-form route.

Both configs also carry **native edge tracing** (SHL-15, DD-239). The image
carries the OTel tracing module (`ngx_otel_module`, built in the Dockerfile's
builder stage on `dhi.io/nginx:1.30-alpine3.24-dev`): every `/api/` request
exports an edge span to the collector's legacy gRPC leg
(`AURELIUS_ATLAS_WEBAPP_OTLP_ENDPOINT` + the stack CA +
`AURELIUS_ATLAS_WEBAPP_OTEL_INGEST_TOKEN` as the static export header, ETR-01).
The module is loaded through `/etc/nginx/modules/otel.conf` — the hardened
base image includes that directory in the main context, the only place
`load_module` is legal. A deployment with no collector points the endpoint at
the leg it owns (the module has no mint: static export headers only, DD-239).
