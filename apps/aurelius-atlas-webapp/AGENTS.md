# aurelius-atlas-webapp

The Aurelius Atlas webapp — the legacy Aurelius interface rewritten in Angular
idiom, slice by slice (ADR 053, conversion increments 7.x). This file covers
wiring specific to this app; workspace-wide rules live in the root `AGENTS.md`
and the increment specs in `docs/architecture/conversion/increments/`.

## Layout

- `src/app/` — standalone, zoneless components; `app.config.ts` wires providers
  (config, router, Keycloak auth + bearer interceptor, OpenTelemetry via
  `aurelius-atlas-observability`), `routes.ts` the guarded shell routes
  (`createAuthGuard` + `rootAuthGuard` → Keycloak login), `config.ts` is the
  typed `/config.json` shape
- `src/app/realtime/realtime.service.ts` — `RealtimeService`: opens the authenticated tenant event stream through
  `ngx-sse-client` with the existing bearer-token interceptor. It reconnects with backoff, evicts affected cached
  GUIDs and closes on sign-out or tenant switch. With no Redis URL, the endpoint answers `404` and the service
  reconnects with backoff. `DetailsStore` reloads visible entities unless the editor has an unsaved draft.
  `SearchStore` reloads loaded result cards by GUID with the current query and filters, and restarts the
  visible search after reconnects. `RelatedSectionsStore` re-resolves affected relationship-seeded cards
  and rows without resetting their filters or pagination. The editor registers draft protection
  (RT-07 to RT-09)
- `src/app/tenancy.ts` — the server's tenancy (`GET /api/aurelius/v1/tenancy`), read at start after
  `/config.json` and before signing in (TNW-02, DD-636), and provided as `TENANCY`. With it on, a sign-in asks
  for `openid organization`, the silent check for the remembered tenant's `organization:<alias>` (TNW-04,
  TNW-05, DD-634), the account menu shows the tenant and "Switch tenant" signs in again (TNW-06, DD-635), and
  `canWriteEntities` reads the tenant's groups and the operator cap, never the client roles (TNW-07). **Never
  read the tenant from a URL or a setting**: the remembered alias only picks what the silent check asks for
- `public/silent-check-sso.html` — the silent-SSO redirect page (hash-pinned in
  the nginx CSP; served at the origin root, keyed to it by `keycloakInitOptions()`)
- `src/testing/` — the **test-only** world every screen spec shares (7.42, DD-868):
  `api.ts` the door URLs, `auth.ts` the Keycloak double, `config.ts` the fake
  runtime config and tenancy, `providers.ts` the provider set
  (`provideScreenTest({ keycloak, tenancy })`), `view-fixtures.ts` the entity
  builders, `dom.ts` the whitespace collapse and the typedef-walk settle. Specs
  import it by relative path (`../../../testing/api`) and never the reverse: no
  file under `src/app/` may import from here. The folder is excluded in
  `tsconfig.app.json`, so it never bundles — `nx test` type-checks it and
  `nx build` does not see it. Write a new spec screen test on these providers;
  add a door URL here rather than re-declaring it in a spec
- `src/locale/` — **generated** XLIFF catalogues (the Aurelius dictionary bridge,
  DD-128); regenerate with `node tools/generate-legacy-catalogue.mjs`, never hand-edit
- `tests/fixtures/` — the vendored legacy dictionaries (parity reference, SHL-08)
- `scripts/check-webapp-purity.sh` — the legacy-construct gate (WBP-02) plus the
  search layer boundaries (a feature never imports a sibling, a shared layer never
  imports a feature — DD-869/DD-870); runs as a `dependsOn` of `test`, so CI enforces it
- `dev/config.json` — runtime config, bundled **only** in the development build.
  Its `keycloak.url` must name the **same issuer the server verifies**
  (`AURELIUS_ATLAS_SERVER_AUTH_SERVER_URL`, the TLS `:8443` listener) — tokens
  from the plaintext `:8080` browser listener carry an `iss` the server rejects
  (ADR 039, DD-202); it stays 8443 even though ADR 039 allows `:8080` for
  browsing, because the token store is in-memory so a listener swap costs one
  browser sign-in. Its `atlasClientId` names the Keycloak client whose client
  roles gate the write affordances (the pencil, the `+`): it pairs with the
  server's `AURELIUS_ATLAS_SERVER_AUTH_CLIENT_ID` and the realm's four Atlas
  roles (DD-300, DD-324), and `src/app/config.ts` defaults it to
  `aurelius-atlas-server`. Its `docsRef` points the header's Documentation link
  at the local docs server (`http://localhost:8000/`, `nx docs`), which the
  published site's root cannot reach (SHC-03, DD-886)
- `proxy.conf.json` — dev-server proxy: `/api` → atlas-server :21000 (**no
  rewrite** — the client composes the `/api` prefix, DD-139), `/otel` → 4318
  (HTTPS, CA-verified). The existing `/api` rule forwards the event stream; the shipped nginx copies add an exact
  `/api/aurelius/v1/events` location with buffering off and no browser request-bucket limit
- `e2e/` — pytest + Playwright (chromium, firefox, webkit) against the built
  image, with the real atlas-server container behind nginx `/api/` (DD-142). The Compose fixture reads the
  server's decrypted `.env` too, so the event Redis and server share the development password; the e2e target
  decrypts that project first. Keycloak sign-in via the `authenticated` fixture (APC-10), which replays a
  per-browser session state — one form login per browser, silent check-sso for
  every test, form-login self-heal when the shared session dies (DD-224).
  `e2e/docker-compose.yaml` keeps only the webapp service, which `extends` this
  project's own piece `docker/compose.yaml` and overrides the test's shape
  (`!override` volumes, since the configs supply nginx.conf and config.json);
  the atlas-server, data2model, lineage-model, and validate-entity services
  `extends` their owner project's e2e base, so each carries its own settings
  and mounts its owner's `certs/` (this stack used to mount every project's
  leaf certs), and the aux ports are reset — the browser reaches them only
  through nginx.
- `helm/` — the `atlas-webapp` chart (its own section below)
- `docker/compose.yaml` — this project's piece of the standalone stack (ADR
  065), included by `docker/docker-compose.yaml` at the root; beside it
  `config.json`, the file it mounts. Its nginx configuration is the static
  `docker/webapp/nginx.conf` the stack ships (SPC-04, DD-695: no render one
  shot, no `resolve-nginx.sh`). Not runnable on
  its own — run the umbrella.

## Porting rules (every slice)

- Read the increment spec in `docs/architecture/conversion/increments/` first;
  implement its rule ids with `@pytest.mark.covers`-style traceability on the
  tests (`@pytest.mark.covers` is Python; TS tests cite the rule id in the test name).
- Angular idiom only: signals for state, standalone components, `inject()`,
  zoneless. The purity gate blocks NgModules, `@models4insight/`, ngx-translate,
  `environment.ts`, and state-owning `BehaviorSubject`s — do not loosen it to land code.
- A file that owns mutable state is named `*.store.ts` (NMG-01, DD-930). The old
  `-state.ts` and `.state.ts` spellings are retired, and 22.6 moved the twelve
  stores to the new name. The gate also forbids `Subject`, `ReplaySubject`, and
  `BehaviorSubject` inside a `*.store.ts` (NMG-02, DD-932). A store holds state in
  signals. A service may still publish a `Subject` as an event stream, and
  `SearchModeService` does. That is why the rule is scoped to the suffix, and why
  a new state holder must take the suffix instead of staying a `.service.ts`.
  `src/app/store-naming.spec.ts` pins the set, seventeen since 7.73 (NMG-03).
- The class inside a store carries the file's name: `details.store.ts` exports
  `DetailsStore` (SYM-01, DD-934 — it supersedes DD-931's no-class-renames half).
  No class takes the retired `*State` name (SYM-02); a type that describes a
  state shape keeps it. Both are walks in `store-naming.spec.ts`.
- A class declares its members in one order (ORD-01, DD-935): static fields,
  static methods, then the instance fields — the `inject()` doors first, then
  public, then protected — then the constructor, then accessors and methods
  public, protected, private. The webapp's ESLint config holds it as `error`;
  `src/app/class-order.spec.ts` runs the same rule over the tree. The injected
  doors lead the field band because a field initializer runs top to bottom and
  may only read the fields above it (ORD-04); never alphabetise a field block.
- Search layering: `browse`, `details`, `editor`, `results` are peers and import
  nothing across each other; `shared/` and `meta/` sit under them and import no
  feature. Code two features need moves to `shared/` (DD-869, DD-870) — the gate fails it.
- Dictionary strings: reference the existing XLIFF ids (`@@a.b.c`); never add
  strings to components that aren't in the catalogue — extend the fixtures and
  regenerate when the legacy app gains keys.
- The legacy source for parity comparison is the clone at
  `.scratch/aurelius` — a developer's own clone (git-ignored, never
  committed), pinned to commit `b057389828c10497dd52d9efd4c16547c282c005`
  of `aureliusenterprise/aurelius` (clone it with
  `git clone --filter=blob:none <github-url> .scratch/aurelius`); the 7-0
  spec's porting rules cite it.

## Where state lives

The webapp keeps its state in Angular signals (no NgRx, no Redux, no global
store). Every mutable value sits in exactly one of the places below, and the
place tells you who owns it and when it dies. Read this table before you look
for a value.

| Place                                                | Holds                                                                     | Lifetime                      |
| ---------------------------------------------------- | ------------------------------------------------------------------------- | ----------------------------- |
| `*.store.ts` (the seventeen, below)                  | one feature's server state: the entity, the layout, the boxes             | the DI scope that provides it |
| the URL                                              | the entity address, the search query, the open drawer, the anchor         | survives a reload             |
| `settings/user-preference.ts`                        | the theme, timezone, page size, search mode, telemetry, remembered tenant | survives a sign-out           |
| `shell/sign-out.ts`'s list                           | the root-scoped answers that belong to one person                         | ends at logout                |
| `alerts/alerts.store.ts`, `shell/version.service.ts` | the feed, the version stamp                                               | the page session              |
| `keycloak-login.ts`'s `pending`                      | the sign-in navigation in flight (DD-1028)                                | the page load                 |

The last row is the module's one exception to the suffix rule, and the reason
it needs an exception: the two callers of `signInOnce` sit outside any
component's tree — one is a route guard function — so no DI scope can hold
what they must share. `src/app/store-naming.spec.ts` pins the two files that
may hold module-level `let`; a third needs its own reason and its own row.

A store's class carries its file's name (`details.store.ts` holds `DetailsStore`,
SYM-01, DD-934), so grepping either half finds the other.

The seventeen stores, and who provides them:

| Store                                               | Provides it            | Holds                                                                              |
| --------------------------------------------------- | ---------------------- | ---------------------------------------------------------------------------------- |
| `admin/type-alias-editor.store.ts`                  | `TypeAliasEditor`      | the routed type alias editor's last write (7.73)                                   |
| `search/search.store.ts`                            | `SearchLayout`         | the query, the facets, the pages, the cards                                        |
| `search/details/details.store.ts`                   | `Details`              | the entity view for `:guid`, its loading line, its failure                         |
| `search/details/details-breadcrumb.store.ts`        | `Details`              | the trail the screen renders (fed by the view, no read)                            |
| `search/details/sections/layout.store.ts`           | `Details`              | the typedef walk and the layout it found                                           |
| `search/details/sections/related-sections.store.ts` | `Details`              | the card sections: the seeds, the resolved cards, the pages                        |
| `search/details/sections/gov-quality.store.ts`      | `Details`              | the Governance Quality Rules box                                                   |
| `search/details/sections/rule-verdicts.store.ts`    | `Details`              | the opened rule's verdict rows and score                                           |
| `lineage/lineage-read.store.ts`                     | `Details`              | the lineage call, its loading flag, its release                                    |
| `lineage/lineage.store.ts`                          | **root**               | the model, metadata, selection the routed quickview reads                          |
| `search/editor/editor.store.ts`                     | `EntityEditor`         | the form, its validation, its save state                                           |
| `search/editor/history/audit.store.ts`              | `EntityEditor`         | the audit trail and the open rows                                                  |
| `alerts/alerts.store.ts`                            | **root**               | the alert groups the drawer shows                                                  |
| `search/meta/classification-names.store.ts`         | **root**               | the tenant's classification names (CLD-02; on the sign-out list)                   |
| `search/meta/type-aliases.store.ts`                 | **root**               | the tenant's curated type alias vocabulary (7.73; on the sign-out list)            |
| `classifications/classifications-page.store.ts`     | `ClassificationsTab`   | the Classifications tab's counts and last write (CLD-05)                           |
| `classifications/classification-editor.store.ts`    | `ClassificationEditor` | the routed classification editor's type names, entity types, and last write (7.71) |

Three answers live outside `src/app`, and each is the reason a details question
has no single file:

- the entity itself is cached in `aurelius-atlas-data-access`'s `EntityViewCache`
  (CCH, DD-915) — the door answers a cached guid without a request
- the lineage **read** belongs to the page and the lineage **answer** to the root,
  because the routed quickview sits in the root `drawer` outlet and cannot see a
  page provider (DD-922)
- the layout dispatch caches typedef answers inside `layout.store.ts` and drops a
  read that failed any way other than "no typedef for this name" (TYP-02/03)

To follow one screen's state, read its component's `providers:` array and its
constructor's effects. That is the whole data flow: the URL drives the reads, the
stores hold the answers, and the components read signals.

## Refactoring conventions

- `DetailsStore`: an Angular resource reads through `ViewEntityService`, with the route GUID as its source.
  Evict the cached view before `reload()`. The resource owns request cancellation and stale-response handling.
- `EditorCommands` and `EditorStore`: the command service owns server reads and writes, while the store owns
  form and draft state. Effects remain only for reactive side effects.
- `DialogSession`: the dialog captures a fresh draft when it opens and emits a checked draft or a cancellation.
  The parent owns the write and closes the route outlet after success.
- Router inputs: `withComponentInputBinding()` binds route parameters, query parameters, data, and fragments to
  matching component `input()` signals. Keep query-param orchestration separate when it adds risk, and close aux
  outlets with explicit navigation.

## Commands

```bash
nx serve aurelius-atlas-webapp          # 4300 (nl-NL: -c nl-NL → 4301); long-running, run detached
                                        # serves the pair: atlas-server + keycloak start via dependsOn
nx test aurelius-atlas-webapp -c ci     # never without -c ci (watch mode hangs)
nx run aurelius-atlas-webapp:check-purity
nx lint aurelius-atlas-webapp
nx e2e aurelius-atlas-webapp            # builds webapp + atlas-server images; keycloak/observability/
                                        # elasticsearch stacks up first (needs Docker + SOPS key)
nx extract-i18n aurelius-atlas-webapp   # template catalogue refresh only (bridge files are source of truth)
```

Offline-safe: `test -c ci`, `lint`, `check-purity`, `extract-i18n`,
`docker-build`. Needs the SOPS key: `serve`, `e2e`. Needs Docker: `serve`, `e2e`.

## Conventions

- Components stay presentational; state in signal stores under the feature
  folder (named `*.store.ts`, NMG-01); HTTP only via `aurelius-atlas-data-access`
  services (`TypeDefsService`, `AdminService` — 7.3's live surface; search types
  arrive with 7.4, DD-140).
- Signing out destroys every in-memory answer (CCH-04, DD-918): the header's logout path calls
  `SignOut.clearAll()` (`shell/sign-out.ts`) before `keycloak.logout()`. The list includes `EntityViewCache`,
  `ViewTypeService`, `ClassificationMetadataService`, and every other root-scoped store that holds tenant or user
  data, including `RealtimeService`. Clearing prevents late responses from repopulating a cache. A new
  root-scoped store that keeps another person's answer must join that list and name that rule in its own spec.
  Stores with no person's answer, such
  as the alerts feed, version, session identity, and `localStorage` preferences, stay off it (DD-920). Do not
  add a clear of in-memory state anywhere else; add the store to the list.
- Auth is `keycloak-angular` only: the root guard + `check-sso`/silent-SSO, and
  `includeBearerTokenInterceptor` on `/api`. Never hand-write an `updateToken`
  loop (APC-07) and never store tokens outside keycloak-js's own memory (DD-004).
  The OTLP exporters are the one non-`/api` authenticated leg: they ride the
  user's own token through `createAureliusOtelIngestAuth`'s headers factory
  (aurelius-atlas-observability, DD-193) —
  the collector's browser receiver validates it via OIDC; token-less (logged-out)
  pushes 401 by design.
- Every new component gets a Storybook story (7.2 wires the ui library pattern);
  every new route gets an e2e scenario.
- Template strings carry `i18n="@@legacy.key"` markers matching the catalogue ids.
- The nginx configs (shipped template + `e2e/config/nginx.conf`) are
  **http-context includes**: the hardened image loads `conf.d/*.conf` inside
  its `http{}` block, so http-scoped directives (`otel_exporter`, `map`,
  `geo`, limit zones) belong at file top. Tracing is opted in per location
  (`otel_trace on` on `/api/`, off server-wide, ETR-01); the OTel module and
  its library closure ship in the image (builder stage, DD-239) — do not
  `load_module` from conf.d, it is main-context only and lives in
  `etc/nginx/modules/otel.conf`.

## Helm chart

`helm/` — the `atlas-webapp` chart (10.3a, CHT-23/24/25/26; DD-270): TLS
8080 behind the umbrella's Gateway — the Gateway terminates browser TLS and
dials this listener over TLS too (its BackendTLSPolicy validates the chart's
`Certificate`, Service-name SANs, CHT-22's rule) — with HTTPS probes.
The shipped nginx template rides the chart as a **byte copy**
(`helm/files/nginx.conf.template` — a test asserts it matches this project's
`nginx.conf.template`, so the drift guard is the chart test); Helm never
substitutes a placeholder. The `resolve-nginx-config` init container (same
image, `/bin/sh -ec`) `sed`s the thirteen `${AURELIUS_ATLAS_WEBAPP_*}`
placeholders into the memory-backed emptyDir nginx reads, and `grep`s the output
to fail the pod on any left unresolved (DD-262 — Helm cannot render them without
re-drawing the umbrella's generated token). The thirteen are the chart's join
contract (CHT-25):
`API_UPSTREAM`/`_NAME` (the server Service) and `OTEL_UPSTREAM`/`_NAME` +
`OTLP_ENDPOINT` (the collector legs) default to **cluster FQDNs** — the
template's `proxy_pass` is a variable, which forces nginx's stub resolver, and
that resolver ignores `resolv.conf`'s search list (a short Service name 502s on
`Host not found`; the peer Certificates carry the `.svc.cluster.local` SAN so
`proxy_ssl_name` matches, DD-286). `KEYCLOAK_ORIGINS` (the issuer),
`DNS_RESOLVER`, `TLS_CA_FILE` (the CA mount), `TLS_CERT_FILE`/`TLS_KEY_FILE`
(the listener leaf mount, DD-270 — `tls.certSecretName` brings your own and
the chart's `Certificate` renders nothing), `REALIP_BLOCK` (DD-261, from
`nginx.trustedProxyCIDRs`), `HSTS_HEADER` (CHT-99, the whole
`add_header Strict-Transport-Security` directive from `nginx.hsts.*`, empty when
disabled), and `OTEL_INGEST_TOKEN` — which arrives from the
`<release>-collector-legacy` Secret at pod start, never rendered. `/config.json`
is a ConfigMap rendered from values and mounted at the SPA's bootstrap path
(`config.apiBaseUrl` `/api`, `config.keycloak.url`, `config.otelExporterUrl`).
`uid`/`fsGroup` 65532 with `/run/nginx`, `/var/lib/nginx/tmp`, `/var/log/nginx`
on emptyDirs (the read-only-rootfs nginx needs them writable — and _tmp_
specifically: the image bakes `/var/lib/nginx/logs` and `/var/lib/nginx/modules`
as symlinks, and an emptyDir over `/var/lib/nginx` hides them, which breaks
`load_module` at boot); the `nginx-conf` emptyDir is `medium: Memory` (CHT-98 —
it holds the resolved config with the ingest bearer; the pid/temp/log emptyDirs
carry no secret and stay disk-backed). Chart-contract
tests: `tests/test__charts_webapp.py`. Conventions in `helm/AGENTS.md`.

```bash
npx nx run aurelius-atlas-webapp:helm-template
```

Removing the app removes `helm/` too — plus the umbrella's dependency and
values-toggle rows (`helm/AGENTS.md`).

## Removal

The webapp is a conversion-track app: removing it means stopping the 7.x
roadmap. Remove together: its `mkdocs.yaml` nav entry (none yet), the 7.x
roadmap rows in `docs/architecture/conversion/index.md`, and the clone
reference in `apps/aurelius-atlas-webapp/specs/7-0-webapp-foundation/spec.md`.
Auth removal: the `provideKeycloak`/`INCLUDE_BEARER_TOKEN_INTERCEPTOR_CONFIG`
providers, `createAuthGuard` wrapper and `rootAuthGuard` in `routes.ts`,
`public/silent-check-sso.html`, the Keycloak locations in the nginx configs, the
webapp-port origins on the `aurelius` client in
`infra/keycloak/import/master.json`, and the `authenticated` fixture in
`e2e/conftest.py` (the webapp is that client's only consumer, so its import
entry leaves with the auth wiring).
