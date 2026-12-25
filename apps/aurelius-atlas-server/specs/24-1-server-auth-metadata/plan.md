# Plan: 24.1 The REST API advertises its auth metadata

Spec: `apps/aurelius-atlas-server/specs/24-1-server-auth-metadata/spec.md` · Design:
`apps/aurelius-atlas-server/specs/24-1-server-auth-metadata/design.md` · Status: draft

## Overview

The Atlas REST server gains an RFC 9728 protected-resource metadata document served anonymously at
its own root and at the exact path form derived from each configured public resource URL, and its
API `401` challenge gains a `resource_metadata` parameter. The public URLs arrive as a new
`AURELIUS_ATLAS_SERVER_RESOURCE_URLS` setting (a JSON list of `https` URLs, at most one per host,
validated at start-up); the server chart derives them from the umbrella's
`global.domain`/`global.hosts` (app host first, optional dashboard host second) with an explicit
`atlas-server.resourceUrls` list replacing the derivation; the webapp's three nginx copies (app
template, chart byte-copy, standalone static) and the standalone gateway gain an exact-match
`/.well-known/oauth-protected-resource/api` proxy location that rewrites to the server's root
metadata route; the standalone server piece sets `https://localhost:9000/api`. Existing bearer-token
verification, browser sign-in, sessions, CSRF checks, dashboard redirects, the `503` issuer-outage
answer, and the `realm="atlas.com"` challenge value all stay unchanged. The metadata routes are
mounted outside the REST routers and never enter the published Atlas OpenAPI document. DD-1064 and
DD-1065 are already written as **Proposed** in the increment's `design.md`; DV-220 is already
recorded in `deviations.md` and the 24.1 row already exists in `java-map.md`, `spec-map.md`, and the
conversion `index.md` — this plan updates those ledgers' status fields in the same PR, it does not
rewrite their bodies.

## Assumptions

- DD-1064 and DD-1065 stay **Proposed** exactly as written in `design.md`; this plan does not edit
  their bodies. A person decides later whether they become Accepted. No ADR supersede is needed: no
  accepted ADR contradicts the feature (ADR 046's public-contract freeze is satisfied because DV-220
  names the new discovery surface as a recorded deviation; ADR 018's one-channel startup settings
  are followed by the new prefixed setting; ADR 057/065's chart/compose placement rules are followed
  by editing the existing chart and compose fragments).
- The MCP front door's 21.7 implementation (`aurelius_atlas_mcp/discovery.py`, its chart
  `resourceUrls` helper, and its nginx metadata location) is the pattern to follow for the pure
  functions, the route, the challenge, the chart derivation, and the proxy location. The server's
  version differs where the spec says so: `realm="atlas.com"` stays first in the challenge, no new
  `scope` parameter is added, `scopes_supported` depends on tenancy, and the path-form route must
  match host **and** path exactly.
- The server's `KeycloakAuth` exposes its issuer as `base_url` (`<auth_server_url>/realms/<realm>`),
  which is what `authorization_servers` names (AUT-15); the metadata route reads it from settings
  and never calls the issuer.
- The webapp chart's nginx template is a byte-copy of the app's `nginx.conf.template` (guarded by
  `test__nginx_asset_is_a_byte_copy_of_the_app_template`); both copies change together, and the
  standalone `docker/webapp/nginx.conf` is their placeholder-free static twin.
- The standalone server shares the proxy's network namespace (`network_mode: service:proxy`), so its
  public API URL is `https://localhost:9000/api` and the gateway's `/api/` location already reaches
  the server with the prefix intact; the new metadata location belongs in the webapp's nginx (which
  the browser reaches at `/`), not in the gateway, because the webapp is the product surface at `/`
  and its `/api/` proxy is the tested data path (DD-142).
- The server e2e suite publishes the server on `127.0.0.1:21001` and talks to it directly (no webapp
  proxy in that stack); to prove AUT-13/AUT-11 over HTTPS the e2e layer sets
  `AURELIUS_ATLAS_SERVER_RESOURCE_URLS` to the address the suite actually uses
  (`https://localhost:21001/api`), and the metadata URL the challenge names is fetched directly from
  the server's root route.
- Root chart-contract tests live in the root `tests/` directory and run under the root project's
  `test` target (`uv run pytest tests`, cwd `.`); the server's own unit tests run under
  `apps/aurelius-atlas-server` (`uv run pytest tests`).

## Open questions

1. **AUT-14 duplicate-host rejection vs. the MCP precedent.** The spec requires the server to reject
   duplicate hosts at start-up ("at most one URL per host"), but the MCP 21.7 implementation
   (`McpSettings._https_resources`) validates only the `https` scheme and does not reject duplicate
   hosts. The plan adds the duplicate-host validator to `ServerSettings` as the spec requires; if
   the team wants the server and MCP to share one validation rule, that is a follow-up, not part of
   this increment.
2. **Where the server e2e suite gets its resource URL.** The spec's acceptance says
   `nx e2e aurelius-atlas-server` proves the `401` challenge and the metadata document over HTTPS.
   The e2e stack has no webapp proxy, so the plan sets `AURELIUS_ATLAS_SERVER_RESOURCE_URLS` in
   `apps/aurelius-atlas-server/e2e/docker-compose.yaml` to `https://localhost:21001/api` (the fixed
   host port the suite publishes). If the team instead wants the e2e proof to run through the
   standalone gateway/webapp path, that needs a different e2e stack and is out of scope here.
3. **The standalone gateway's metadata location.** AUT-16 says "the standalone stack … renders the
   same webapp location" — i.e. the webapp's static nginx, not the gateway. The gateway's `/api/`
   location already passes `/api/` through to the server with the prefix intact, so a browser
   calling `https://localhost:9000/api/...` reaches the server directly; the metadata path form
   `/.well-known/oauth-protected-resource/api` is served by the webapp's nginx at `/`. If the team
   expects the gateway itself to answer the metadata path form, that is an open question — the
   spec's carrier table lists only the webapp's three nginx copies plus the server's compose
   fragment, not `docker/gateway/nginx.conf`.
4. **The `resource_name` value.** The spec fixes it as `Aurelius Atlas REST API` (AUT-11). The MCP
   front door uses `Aurelius Atlas`. The plan uses the spec's exact string; no decision is needed.
5. **OpenAPI exclusion mechanics.** AUT-11 says the metadata endpoints are "not added to the
   published Atlas OpenAPI document (OAS-01 to OAS-04)". The published document is built from
   `ROUTERS` in `published_api.py`; the plan mounts the metadata routes directly on the FastAPI app
   (not in a router in `ROUTERS`), so they never appear in either the dev spec or the published
   document. The existing `test__the_published_document_names_every_route_the_server_serves`
   compares `app.openapi()` against the published document — if mounting routes directly on the app
   makes them appear in `app.openapi()`, the plan adds `include_in_schema=False` to the metadata
   routes so both documents stay clean.

## Decisions

- **Existing records that govern this feature:**
    - ADR 046 (Accepted) — the catalogue keeps its public contract. **Still holds**: the new
      metadata surface is a named deviation (DV-220), and every existing response shape, status, and
      challenge value is preserved except the added `resource_metadata` parameter, which DV-220
      names.
    - ADR 007 (Accepted) — one shared identity provider. **Still holds**: the metadata names the
      same Keycloak issuer the verifier accepts tokens from; no new provider or client is
      introduced.
    - ADR 018 (Accepted) — settings arrive at startup through one channel and fail loudly. **Still
      holds**: `AURELIUS_ATLAS_SERVER_RESOURCE_URLS` is a prefixed env setting validated at start-up
      (duplicate hosts, non-https, query/fragment all rejected).
    - ADR 057 (Accepted) / ADR 065 (Proposed) — charts live beside their component; the standalone
      stack lives at the root with per-project fragments. **Still holds**: the server chart, webapp
      chart, and compose fragments are edited in place.
    - ADR 063 (Proposed) — tenancy is organizations. **Still holds**: `scopes_supported` includes
      `organization` only while `tenancy_enabled` is on, matching the token's organization claim.
    - ADR 069 (Proposed) / ADR 074 (Proposed) — host-per-surface vs. path-per-surface layouts.
      **Still holds**: the chart derives resource URLs from `global.hosts.app` and
      `global.hosts.dashboard`, so both layouts produce correct public URLs; the standalone bundle
      uses the one-host path layout with `https://localhost:9000/api`.
    - DD-250 (Proposed, `apps/aurelius-atlas-server/specs/6-1-authentication/design.md`) — the
      server authenticates requests itself. **Still holds**: the metadata route is open by design
      (the client reads it before it has a token), but all other authentication behavior is
      unchanged.
    - DD-234 / DD-236 (Accepted, `apps/aurelius-atlas-server/specs/9-2-server-hardening/design.md`)
      — TLS always; security headers on every answer. **Still holds**: the metadata route is served
      over the same HTTPS server and passes through `SecurityHeadersMiddleware`.
    - DD-363 (Proposed, `apps/aurelius-atlas-server/specs/9-5-root-path/design.md`) — the server
      under a proxy path prefix. **Still holds**: the metadata route is matched on
      `site_path(request.scope)` (without `root_path`), and the standalone server runs with
      `root_path=/atlas2`; the path-form route must account for the root path when matching.
    - DD-1058 (Proposed, `apps/aurelius-atlas-mcp/specs/21-7-mcp-oauth-discovery/design.md`) — the
      bearer gate stays and learns to point at the metadata. **Still holds**: the server's
      `AuthenticationMiddleware` stays; it gains the `resource_metadata` challenge parameter.
    - DD-1061 (Proposed, same design.md) — the resource follows the address the client used, from a
      fixed list. **Still holds**: the server selects from configured URLs by request `Host`, never
      builds from an unconfigured `Host`, and rejects duplicate hosts.
    - DD-1064, DD-1065 (Proposed, this increment's `design.md`) — the REST API keeps its
      authentication and gains metadata; the REST resource follows its configured public URLs.
      **Proposed as written**; this plan implements them, it does not edit them.

- **New records to write:** none. DD-1064 and DD-1065 are already written as Proposed in the
  increment's `design.md`; DV-220 is already recorded in `deviations.md`. The plan does not propose
  any new ADR or DD entry. (Litmus test applied to each candidate detail: the choice to serve
  metadata anonymously, to select by configured host, and to keep the existing challenge realm are
  technology-independent business/behavior decisions already recorded in DD-1064/DD-1065; the exact
  header format, env var name, and nginx location syntax are design details that live in the spec
  and code, not in new records.)

## Tasks

### T1 — Settings: `resource_urls` on `ServerSettings`

- Files: `apps/aurelius-atlas-server/aurelius_atlas_server/settings.py`,
  `apps/aurelius-atlas-server/tests/test__aurelius_atlas_server_settings.py`
- Do: Add `resource_urls: list[HttpUrl] = Field(default_factory=list)` to `ServerSettings` (env name
  `AURELIUS_ATLAS_SERVER_RESOURCE_URLS`, JSON list). Add a `@model_validator(mode="after")` that
  rejects: any URL whose scheme is not `https`; any URL with a query or fragment; duplicate hosts
  (compare `urlsplit(url).hostname`, case-insensitive, so `EXAMPLE.com` and `example.com` collide).
  Add a `resources` property returning `tuple[str, ...]` (the URL text, fallback first) and an
  `issuer` property returning `f"{str(self.auth_server_url).rstrip('/')}/realms/{self.auth_realm}"`.
  Follow the MCP `McpSettings` pattern (`resource_urls`, `_https_resources` validator,
  `resources`/`issuer` properties) but add the duplicate-host and query/fragment checks the spec
  requires.
- Acceptance: `ServerSettings` reads `AURELIUS_ATLAS_SERVER_RESOURCE_URLS` as a JSON list; empty
  list is the default; non-https, query-bearing, fragment-bearing, and duplicate-host lists raise
  `ValidationError` naming the setting; `resources` and `issuer` return the expected strings. Names
  AUT-14 and AUT-15 through `@pytest.mark.covers`.
- Verify: `uv run pytest apps/aurelius-atlas-server/tests/test__aurelius_atlas_server_settings.py`
  (level 0, offline).

### T2 — Pure discovery functions: resource selection, metadata URL, document, challenge

- Files: new `apps/aurelius-atlas-server/aurelius_atlas_server/discovery.py`, new
  `apps/aurelius-atlas-server/tests/test__aurelius_atlas_server_discovery.py`
- Do: Create `discovery.py` with the pure parts, mirroring `aurelius_atlas_mcp/discovery.py` but
  adapted to the server's rules:
    - `METADATA_PATH = "/.well-known/oauth-protected-resource"`.
    - `resource_for(resource_urls, host)` — the configured URL whose host equals the request's
      `Host` (with or without port, case-insensitive), else the first configured URL; `None` when
      the list is empty. A malformed `Host` selects the fallback, never itself (DD-1061).
    - `metadata_url(resource)` — insert `/.well-known/oauth-protected-resource` between the host and
      the path: `https://host/api` → `https://host/.well-known/oauth-protected-resource/api`; a root
      resource → the well-known path itself.
    - `path_form_matches(resource_urls, host, path)` — whether a path-form request exactly matches
      one configured resource's derived metadata URL (host **and** path both match). Used by the
      route to decide whether a path-form request answers or 404s (AUT-12).
    - `metadata_document(resource, issuer, tenancy_enabled)` — the RFC 9728 body: `resource`,
      `authorization_servers: [issuer]`, `scopes_supported` (`["openid"]` when tenancy off,
      `["openid", "organization"]` when on), `bearer_methods_supported: ["header"]`,
      `resource_name: "Aurelius Atlas REST API"`.
    - `challenge(resource)` — `Bearer realm="atlas.com", resource_metadata="<metadata_url>"` when a
      resource is configured; the existing `Bearer realm="atlas.com"` when none. No `scope`
      parameter is added (AUT-13).
- Acceptance: each function has a focused test naming its rule through
  `@pytest.mark.covers(..., rules=["AUT-11".."AUT-15"])`: host selection with fallback and
  forged-`Host` safety (AUT-12), metadata URL derivation (AUT-13), exact path-form matching
  including host mismatch and path mismatch (AUT-12), document fields including the
  tenancy-dependent scopes (AUT-11, AUT-15), challenge format with and without a resource (AUT-13,
  AUT-14).
- Verify: `uv run pytest apps/aurelius-atlas-server/tests/test__aurelius_atlas_server_discovery.py`
  (level 0, offline).

### T3 — Metadata route mounted outside the REST routers and outside the user check

- Files: `apps/aurelius-atlas-server/aurelius_atlas_server/app.py`,
  `apps/aurelius-atlas-server/aurelius_atlas_server/authentication.py`, new
  `apps/aurelius-atlas-server/tests/test__aurelius_atlas_server_auth_metadata.py`
- Do: In `create_app`/`_mount`, register `GET /.well-known/oauth-protected-resource` and, for each
  configured resource URL with a non-root path, `GET /.well-known/oauth-protected-resource<path>`
  directly on the FastAPI app (not in a router added to `ROUTERS`), with `include_in_schema=False`
  so neither the dev spec nor the published document lists them (AUT-11, OAS-01..04). Add the exact
  root path and each exact path form to `OPEN_PATHS` in `authentication.py` so
  `AuthenticationMiddleware` lets them through without a user (AUT-11); do **not** add a blanket
  `/.well-known/*` prefix — only the exact routes are open. The route handler: if no resource URLs
  are configured, answer `404`; for the root path, select the resource by request `Host` (fallback
  first) and answer the document; for a path-form request, answer only when host and path exactly
  match one configured resource's derived metadata URL, else `404`. The route never calls the
  issuer.
- Acceptance: anonymous `GET` on the root metadata path answers `200 application/json` with the
  document (AUT-11); the exact path form for a configured `/api` resource answers `200` (AUT-11,
  AUT-12); a path-form request with a non-matching host or path answers `404` (AUT-12); with an
  empty list the root route answers `404` (AUT-14); no `/.well-known/*` blanket bypass exists (a
  request to `/.well-known/other` still requires a user); the routes do not appear in
  `app.openapi()` or the published document (AUT-11, OAS-01..04). Each test names AUT-11..AUT-15
  through `@pytest.mark.covers`.
- Verify:
  `uv run pytest apps/aurelius-atlas-server/tests/test__aurelius_atlas_server_auth_metadata.py apps/aurelius-atlas-server/tests/test__aurelius_atlas_server_published_api.py`
  (level 0, offline).

### T4 — `resource_metadata` on the API `401` challenge

- Files: `apps/aurelius-atlas-server/aurelius_atlas_server/authentication.py`,
  `apps/aurelius-atlas-server/tests/test__aurelius_atlas_server_authentication.py`
- Do: Change `_unauthorized()` to take the request (or the selected resource) and build the
  challenge through `discovery.challenge(resource)`: when a resource URL is configured, the `401`
  from the API refusal path carries
  `WWW-Authenticate: Bearer realm="atlas.com", resource_metadata="<url>"` where `<url>` is the
  metadata address of the resource selected by the request's `Host` (AUT-12, AUT-13). When no
  resource URL is configured, the challenge stays exactly `Bearer realm="atlas.com"` (AUT-14). The
  browser redirect to `login.jsp`, the `503` for an unreachable issuer, and every other status stay
  as AUT-04 states. The resource selection for the challenge uses the same `resource_for` function
  as the metadata route, so the challenge and the document always agree.
- Acceptance: an anonymous API request with a configured resource URL answers `401` with
  `Bearer realm="atlas.com", resource_metadata="https://<host>/.well-known/oauth-protected-resource/api"`
  (AUT-13); the same request with an empty list answers `401` with `Bearer realm="atlas.com"`
  exactly as before (AUT-14); a browser request to a dashboard page still redirects to `login.jsp`
  (AUT-04); a request with a bad token still answers `401` with the challenge; the `503`
  issuer-outage path is unchanged. Existing tests in `test__aurelius_atlas_server_authentication.py`
  that pin `Bearer realm="atlas.com"` with no resource URLs configured keep passing unchanged. New
  tests name AUT-13 and AUT-14.
- Verify:
  `uv run pytest apps/aurelius-atlas-server/tests/test__aurelius_atlas_server_authentication.py apps/aurelius-atlas-server/tests/test__aurelius_atlas_server_auth_metadata.py`
  (level 0, offline).

### T5 — Server chart: `resourceUrls` value and derivation

- Files: `apps/aurelius-atlas-server/helm/values.yaml`,
  `apps/aurelius-atlas-server/helm/templates/_helpers.tpl`,
  `apps/aurelius-atlas-server/helm/templates/deployment.yaml`, `tests/test__charts_server.py`
- Do: Add `resourceUrls: []` to the server chart's `values.yaml` with a comment describing the
  derivation. Add an `atlas-server.resourceUrls` helper in `_helpers.tpl` following the
  `atlas-mcp.resourceUrls` pattern: if `.Values.resourceUrls` is set, use it; otherwise derive from
  `global.domain` and `global.hosts`: `https://<app host>/api` first (app host =
  `global.hosts.app.host` or the domain), and while `global.hosts.dashboard.enabled` is true,
  `https://<dashboard host>/api` second (dashboard host = `global.hosts.dashboard.host` or
  `dashboard.<domain>`); render each host once if both names coincide; without a domain and without
  a list, render nothing. In `deployment.yaml`, render `AURELIUS_ATLAS_SERVER_RESOURCE_URLS` from
  the helper when it is non-empty. Note: the server chart's `values.yaml` `global` block does not
  currently declare `hosts` — follow the MCP chart's approach of reading
  `.Values.global.hosts | default dict` with `dig`, so a standalone render without `global.hosts`
  does not fail.
- Acceptance: with the test values (domain `atlas.test`), the render carries
  `AURELIUS_ATLAS_SERVER_RESOURCE_URLS` = `["https://atlas.test/api"]`; with
  `global.hosts.dashboard.enabled=true` it carries
  `["https://atlas.test/api", "https://dashboard.atlas.test/api"]`; with both hosts set to the same
  name it renders each host once; an explicit `resourceUrls` list replaces the derived list; with
  `global.domain=` and no list, no env var renders. New tests in `tests/test__charts_server.py` name
  AUT-16 through `@pytest.mark.covers`.
- Verify: `uv run pytest tests/test__charts_server.py` (level 0, offline; needs `helm` on PATH,
  which the devcontainer provides).

### T6 — Webapp nginx: the metadata proxy location (three copies)

- Files: `apps/aurelius-atlas-webapp/nginx.conf.template`,
  `apps/aurelius-atlas-webapp/helm/files/nginx.conf.template`, `docker/webapp/nginx.conf`,
  `apps/aurelius-atlas-webapp/helm/templates/deployment.yaml`, `tests/test__charts_webapp.py`,
  `tests/test__standalone_webapp.py`
- Do: Add an exact-match location `location = /.well-known/oauth-protected-resource/api` to all
  three nginx copies, following the existing MCP metadata location pattern: rewrite `^` to
  `/.well-known/oauth-protected-resource` (the server's root metadata route), proxy to the server
  upstream (`$api_upstream` / the `AURELIUS_ATLAS_WEBAPP_API_UPSTREAM` placeholder in the template
  and chart copies; `https://proxy:21000` in the standalone static copy), with the upstream
  certificate verified as for `/api/` (`proxy_ssl_verify on`, `proxy_ssl_trusted_certificate`,
  `proxy_ssl_name` matching the `/api/` location) and the `atlas_api` rate limit
  (`limit_req zone=atlas_api burst=100 nodelay`). Forward `Host $host` so the server's host
  selection works. The chart copy must remain a byte-copy of the app template (the existing drift
  guard); the standalone copy is the placeholder-free static twin. In the webapp chart's
  `deployment.yaml` init container, no new placeholder is needed because the location reuses the
  existing `$api_upstream` / `AURELIUS_ATLAS_WEBAPP_API_UPSTREAM` /
  `AURELIUS_ATLAS_WEBAPP_API_UPSTREAM_NAME` placeholders. The dashboard host's path-form request
  reaches the server's exact path-form route directly through the dashboard HTTPRoute (no nginx
  change needed there — the gateway routes the whole host to the server).
- Acceptance: the app template and the chart copy are byte-identical and both contain the exact
  location with the rewrite, the `atlas_api` limit, and the same upstream-verification directives as
  `/api/`; the standalone `docker/webapp/nginx.conf` contains the same location with
  `https://proxy:21000` and `proxy_ssl_name aurelius-atlas-server;`; no other `/.well-known` path
  changes (the MCP location stays the only other one); dashboard sign-in is unchanged. New tests in
  `tests/test__charts_webapp.py` (name AUT-16) and `tests/test__standalone_webapp.py` (name AUT-16)
  assert the location in each copy.
- Verify: `uv run pytest tests/test__charts_webapp.py tests/test__standalone_webapp.py` (level 0,
  offline).

### T7 — Standalone stack: server public URL and webapp location

- Files: `apps/aurelius-atlas-server/docker/compose.yaml`, `docker/webapp/nginx.conf` (covered in
  T6), `tests/test__standalone_webapp.py`, `tests/test__standalone_paths.py`,
  `tests/test__standalone_host.py`
- Do: In the standalone server piece's `environment` anchor (`&server-environment`), add
  `AURELIUS_ATLAS_SERVER_RESOURCE_URLS: '["https://localhost:9000/api"]'` with a comment naming
  AUT-16 and the gateway's `/api/` path. The webapp's static nginx location is added in T6. Update
  the standalone tests that pin the server's environment or the webapp's static config:
  `tests/test__standalone_webapp.py` (the static config test asserts every upstream and the metadata
  locations), `tests/test__standalone_paths.py` (folder-mount guards are unaffected but the suite
  runs), and `tests/test__standalone_host.py` (the "every app dials localhost" test pins the
  server's auth URL; the new resource URL is also a localhost address and should be asserted).
- Acceptance: the standalone server environment carries `AURELIUS_ATLAS_SERVER_RESOURCE_URLS` =
  `["https://localhost:9000/api"]`; the standalone webapp static config contains the metadata
  location; the existing standalone tests still pass. New assertions name AUT-16.
- Verify:
  `uv run pytest tests/test__standalone_webapp.py tests/test__standalone_paths.py tests/test__standalone_host.py`
  (level 0, offline; needs `docker compose config`, no daemon).

### T8 — Server e2e: challenge and metadata over HTTPS

- Files: `apps/aurelius-atlas-server/e2e/docker-compose.yaml`,
  `apps/aurelius-atlas-server/e2e/test__aurelius_atlas_server_dashboards_e2e.py` (or a new e2e test
  file), `apps/aurelius-atlas-server/e2e/conftest.py`
- Do: In the server e2e stack's `docker-compose.yaml`, set
  `AURELIUS_ATLAS_SERVER_RESOURCE_URLS: '["https://localhost:21001/api"]'` on the
  `aurelius-atlas-server` service (the fixed host port the suite publishes). Add an e2e test (or
  extend the existing `test__the_api_needs_a_token_of_the_dev_realm`) that: an anonymous API request
  answers `401` with `WWW-Authenticate` carrying
  `resource_metadata="https://localhost:21001/.well-known/oauth-protected-resource/api"`; fetching
  that metadata URL answers `200` with the document whose `resource` is
  `https://localhost:21001/api` and whose `authorization_servers` names the dev issuer. Follow the
  MCP e2e test pattern (`test__the_image_tells_a_client_where_to_sign_in`). Name AUT-11, AUT-13,
  AUT-15 through `@pytest.mark.covers`.
- Acceptance: `nx e2e aurelius-atlas-server` passes with the new assertions over HTTPS against the
  real image and dev Keycloak.
- Verify: `nx e2e aurelius-atlas-server -c ci` (level 2, Docker runtime; builds the image, starts
  the dev store and Keycloak).

### T9 — Ledger and documentation updates in the same PR

- Files: `docs/architecture/conversion/java-map.md`, `docs/architecture/conversion/deviations.md`,
  `docs/architecture/conversion/index.md`, `docs/architecture/conversion/spec-map.md`,
  `apps/aurelius-atlas-server/README.md`, `apps/aurelius-atlas-server/AGENTS.md`,
  `apps/aurelius-atlas-webapp/README.md`, `docker/README.md`
- Do: The 24.1 rows already exist in `java-map.md` (status `not started`), `deviations.md` (DV-220),
  `index.md` (status `planned`), and `spec-map.md`. In the implementation PR, update only the status
  fields: `java-map.md` 24.1 row → `ported` (or `in progress` until merged); `index.md` 24.1 row →
  `done` (or `in review`); leave `deviations.md` DV-220 and `spec-map.md` as they are (they are
  already correct). Do **not** edit `design-log.md` (read-only history) and do **not** edit the
  bodies of DD-1064/DD-1065. Update the server `README.md` Authentication section to mention the
  metadata route and the `resource_metadata` challenge parameter, and the `AGENTS.md` layout section
  to name the new `discovery.py` module; update the webapp `README.md` Deployment section and
  `docker/README.md` proxy-path description to mention the new metadata location. Follow the docs
  writing gates for any `docs/` page changes.
- Acceptance: the ledger status fields reflect 24.1 as implemented; the READMEs/AGENTS.md describe
  the new surface; no accepted decision body was edited; `design-log.md` is untouched.
- Verify: `npx prettier --check "docs/**/*.md" mkdocs.yaml` and
  `uv run pre-commit run markdownlint --files <changed docs files>` (the three docs gates from
  `docs/contributor-guide/writing-style.md`; `uv run zensical build --strict` if any `docs/` page
  changed).

### T10 — Full verification pass

- Files: none (verification only)
- Do: Run the exact commands from the spec's Acceptance section, plus lint and typecheck:
    1. `uv run pytest apps/aurelius-atlas-server/tests` — the metadata route, per-host resource,
       `401` challenge, empty-list behavior, and issuer field name AUT-11 to AUT-15 through
       `@pytest.mark.covers`.
    2. `uv run pytest tests/test__charts_server.py tests/test__charts_webapp.py
tests/test__standalone_webapp.py tests/test__standalone_paths.py`: the derived URLs and the proxy
       location name AUT-16.
    3. `uv run pytest apps/aurelius-atlas-server/tests/test__aurelius_atlas_server_authentication.py
apps/aurelius-atlas-server/tests/test__aurelius_atlas_server_root_path.py`: existing sign-in, redirect,
       CSRF, root-path, and challenge behavior still passes.
    4. `nx e2e aurelius-atlas-server` — over HTTPS, an anonymous API request answers `401` with
       `resource_metadata`, and that metadata URL answers the document.
    5. `nx lint aurelius-atlas-server` and `nx typecheck aurelius-atlas-server` (level 0).
    6. `uv run aurelius-atlas-trace check` — no new traceability gaps for AUT-11..AUT-16.
- Acceptance: all six commands pass; the existing authentication and root-path tests are green
  unchanged.
- Verify: the commands listed above (levels 0, 1, and 2 as noted).

## Tests

- **Unit (server, offline):** `test__aurelius_atlas_server_settings.py` (AUT-14, AUT-15 — setting
  validation, `resources`, `issuer`), `test__aurelius_atlas_server_discovery.py` (AUT-11..AUT-15 —
  pure functions: host selection, metadata URL, path-form matching, document, challenge),
  `test__aurelius_atlas_server_auth_metadata.py` (AUT-11..AUT-15 — route answers anonymously, exact
  path forms, 404 cases, empty list, OpenAPI exclusion),
  `test__aurelius_atlas_server_authentication.py` (AUT-13, AUT-14 — challenge format with and
  without resource URLs; existing AUT-01..AUT-10 tests unchanged).
- **Chart contracts (root, offline):** `tests/test__charts_server.py` (AUT-16 — derived URLs,
  explicit list override, coinciding hosts, no-domain-no-list), `tests/test__charts_webapp.py`
  (AUT-16 — metadata location in the app template and chart byte-copy, byte-identity guard,
  placeholder resolution).
- **Standalone (root, offline):** `tests/test__standalone_webapp.py` (AUT-16 — static config
  metadata location, no leftover placeholders), `tests/test__standalone_paths.py` (folder-mount
  guards unaffected), `tests/test__standalone_host.py` (AUT-16 — server resource URL is a localhost
  address).
- **E2E (Docker, level 2):** `apps/aurelius-atlas-server/e2e/` — anonymous `401` carries
  `resource_metadata`; the metadata URL answers the document over HTTPS (AUT-11, AUT-13, AUT-15).
- Every new public function and every rule id AUT-11..AUT-16 is named by at least one test through
  `@pytest.mark.covers(..., rules=[...])`, per ADR 056 and the conversion workflow.

## Docs impact

- `apps/aurelius-atlas-server/README.md` — Authentication section: mention the RFC 9728 metadata
  route and the `resource_metadata` challenge parameter; name the new `discovery.py` module in the
  layout list of `AGENTS.md`.
- `apps/aurelius-atlas-webapp/README.md` — Deployment section: mention the
  `/.well-known/oauth-protected-resource/api` proxy location.
- `docker/README.md` — the proxy-path description: mention the webapp's metadata location and the
  server's `AURELIUS_ATLAS_SERVER_RESOURCE_URLS` setting.
- `docs/architecture/conversion/java-map.md` — 24.1 row status update only.
- `docs/architecture/conversion/index.md` — 24.1 row status update only.
- `docs/architecture/conversion/deviations.md` — DV-220 is already recorded; no body change.
- `docs/architecture/conversion/spec-map.md` — 24.1 row already present; no change.
- `docs/architecture/conversion/design-log.md` — **read-only; do not edit.**
- No new `docs/` site page is required; if one is added, validate with the three gates
  (`npx prettier --check "docs/**/*.md" mkdocs.yaml`, `uv run zensical build --strict`,
  `uv run pre-commit run markdownlint --files <changed files>`).

## Out of scope

- Any change to browser sign-in, sessions, CSRF checks, or dashboard redirects (AUT-04..AUT-09
  unchanged).
- Any change to accepted audiences, token verification, roles, or tenancy behavior.
- A new Keycloak client or realm change.
- RFC 8707 resource indicators or audience-restricted tokens.
- Metadata for the embedder (it checks no tokens, DD-432).
- Changes to the MCP front door, data2model, lineage-model, or validate-entity increments (24.2,
  24.3, 24.4).
- Editing the bodies of DD-1064, DD-1065, or any accepted ADR/DD; editing `design-log.md`.
- A blanket `/.well-known/*` authentication bypass (only the exact metadata routes are open).
- Adding the metadata endpoints to the published Atlas OpenAPI document.
- A `scope` challenge parameter on the `401` (explicitly not added, AUT-13).
