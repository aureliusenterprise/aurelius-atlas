# Plan: 24.3 The lineage-model API advertises its auth metadata

Spec: `apps/aurelius-atlas-lineage-model/specs/24-3-lineage-model-auth-metadata/spec.md` · Design:
`apps/aurelius-atlas-lineage-model/specs/24-3-lineage-model-auth-metadata/design.md` · Status: draft

## Overview

Add the lineage-model API's RFC 9728 protected-resource metadata route, configured public-resource
selection, and `resource_metadata` bearer challenges, following the existing server (24.1), data2model
(24.2), and MCP (21.7) discovery patterns. The chart derives `https://<app host>/lineage-model` from the
umbrella's globals; the standalone stack sets `https://localhost:9000/lineage-model`. The webapp nginx
gets an exact-match location for `/.well-known/oauth-protected-resource/lineage-model` that rewrites to
the app's root metadata route. LM-16 through LM-22 are implemented in small, independently verifiable
tasks; token verification, audience checks, token forwarding, upstream failure mapping, and circuit
breakers remain unchanged. The proxy-less lineage-model e2e stack pins `127.0.0.1:21011:21002` and uses
the direct root resource `https://localhost:21011/`; the existing public `/lineage-model` resource prefix
and proxy behavior remain unchanged, with the metadata locations added alongside them.

DD-1068 and DD-1069 are confirmed by the user as **Proposed** entries in the increment's `design.md`.
They remain exactly as written: this plan does not edit their bodies or statuses and does not mark them
Accepted. The fixed e2e allocation is a separate new proposal, DD-1073, described below.

## Assumptions

- DD-1068 and DD-1069 remain Proposed exactly as written. The implementation follows their decisions
  without editing their bodies or changing their status.
- The new app-owned pure functions belong in `aurelius_atlas_lineage_model/discovery.py`, following
  `aurelius_atlas_server/discovery.py`, `aurelius_atlas_data2model/discovery.py`, and
  `aurelius_atlas_mcp/discovery.py`; the provider/route/composition-root layout remains governed by
  DD-207/DD-208 and the app's `AGENTS.md`.
- The metadata route is mounted at the app's own root with `include_in_schema=False`, outside
  `build_router(auth)` and outside the `/` auth dependency. Unlike the server (24.1), the lineage-model
  app serves only the root well-known path — the public path form
  `/.well-known/oauth-protected-resource/lineage-model` is exposed only by the webapp's nginx proxy
  (DD-1069), which rewrites to the app's root route. No path-form route is registered directly on the
  FastAPI app.
- The shared `aurelius-atlas-auth` library remains unchanged. The app uses a local `HTTPException`
  handler, delegated to FastAPI's default handler, to add the challenge only to `401` responses from the
  existing gated `GET /` route. This covers both FastAPI's missing-credential exception and
  `KeycloakAuth.user_info()` verification exceptions without reimplementing token parsing; non-`401`
  responses, including issuer `503`s and upstream `400`/`204`/`502`s, are delegated unchanged.
- `LineageModelSettings.issuer` is the source of `authorization_servers`, matching
  `KeycloakAuth.base_url`: `<auth_server_url>/realms/<realm>`. The metadata route reads configuration and
  never calls the issuer.
- LM-19 requires rejection of non-HTTPS URLs, query/fragment-bearing URLs, and duplicate hosts. The
  data2model settings validator (`_https_resources`) is the closest complete pattern; it is copied with
  the lineage-model prefix and error message.
- The root chart-contract suite runs from the repository root with
  `uv run pytest tests/test__charts_aux.py tests/test__charts_webapp.py tests/test__standalone_webapp.py`;
  app unit tests run offline with `uv run pytest apps/aurelius-atlas-lineage-model/tests` unless the registered
  SOPS key is required by the Nx test target.
- The lineage-model e2e stack (`apps/aurelius-atlas-lineage-model/e2e/`) is proxy-less and extends
  `compose.lineage-model.yaml`. In its own `e2e/docker-compose.yaml`, `ports: !override` replaces only
  the inherited ephemeral publish with `127.0.0.1:21011:21002`, and
  `AURELIUS_ATLAS_LINEAGE_MODEL_RESOURCE_URLS` is exactly `["https://localhost:21011/"]`. The matching
  `app_url` is `https://localhost:21011/`, and the root metadata URL is
  `https://localhost:21011/.well-known/oauth-protected-resource`. The trailing slash is intentional:
  `LineageModelSettings.resources` stringifies the root `HttpUrl` in that canonical form, matching the
  e2e fixture and the client's empty-path request. The root resource, not a `/lineage-model` resource,
  is required for this direct stack: there is no nginx path prefix, and LM-17/RFC 9728 require the
  document's `resource` to match the URL the client used. DD-1069's existing public resource prefix and
  webapp/chart/standalone proxy behavior are unchanged; only the metadata location is added. The container
  listener `21002`, its certificate, and in-network chain addressing stay unchanged.
- The shared `compose.lineage-model.yaml` base and the data2model base remain unchanged. The webapp
  e2e consumer's lineage service already resets inherited ports with `ports: !reset null`; its fixed
  webapp publish remains `18444`. The fixed `21011` mapping belongs only to the direct lineage-model
  e2e consumer. The repository's fixed host-port ladder allocates `21001` to the server e2e stack,
  `21005`/`21006`/`21007` to the quality/kafka/db scanners, `21008` to validate-entity, `21009` to the
  MCP server sidecar, and `21010` to data2model. `21011` is absent from those allocations and from the
  webapp's `18444`/`18445` pair, and was free on `127.0.0.1` during planning. DD-1073 records this
  allocation as a separate proposal.
- The standalone lineage piece's new `9000/lineage-model` environment value is inherited by both e2e
  layers through the project compose piece. Each consumer must override that key explicitly: the direct
  lineage-model e2e consumer uses `["https://localhost:21011/"]`, and the webapp e2e consumer uses
  `["https://localhost:18444/lineage-model"]`. This is required so the webapp's public proxy URL, not
  the standalone `9000` address, is advertised in the webapp suite. The new metadata location must forward
  the original public `Host`; the existing `/lineage-model/` location keeps its current behavior, and the
  single configured e2e URL makes the fallback deterministic.
- The existing worktree contains unrelated modifications, including the in-progress 24.1 server work and
  the in-review 24.2 data2model work. Only this increment's plan file is edited while preparing/revising
  this plan; those other changes are not inputs to edit. Implementation must preserve those unrelated
  modifications and must not discard them with checkout, restore, or clean operations.

## Open questions

None. Open Question 1 is resolved by the user's choice of option (a): the lineage-model e2e consumer
pins `127.0.0.1:21011:21002` and configures the direct root resource `https://localhost:21011/`.
The shared bases are untouched. The webapp e2e consumer keeps its inherited port reset and gets its own
`18444/lineage-model` resource override; the direct root address is deliberate only for the proxy-less
lineage-model e2e stack, where DD-1069's nginx path prefix does not exist.

The new DD-1073 record is separately **awaiting user confirmation (propose)**, as marked under
Decisions. It enters only as `Status: Proposed` when T8a is implemented; this plan does not write it or
mark it Accepted. No technical question blocks the draft plan; implementation of T8a and the fixed-port
T8 must wait for that separate confirmation.

## Decisions

- Existing records that govern this feature:
    - **ADR 046 — the catalogue keeps its public contract** (Accepted): **still holds**. The new metadata
      route and challenge are Aurelius-native additions outside the Apache Atlas REST contract; existing
      lineage behavior and statuses remain unchanged. No deviation-body edit is required because the
      increment spec explicitly says "Deviations: None."
    - **ADR 007 — one shared identity provider** (Accepted): **still holds**. The metadata names the same
      Keycloak issuer whose tokens the existing verifier accepts; no new provider, client, or sign-in flow
      is introduced.
    - **ADR 018 — settings arrive at startup through one channel** (Accepted): **still holds**.
      `AURELIUS_ATLAS_LINEAGE_MODEL_RESOURCE_URLS` is a prefixed environment setting parsed and validated
      once by `LineageModelSettings`.
    - **ADR 051 — the conversion proceeds in specified increments** (Accepted): **still holds**.
      LM-16..LM-22 are implemented from the increment spec, with focused executed tests and decisions
      recorded with the change.
    - **ADR 055 — the lineage chain is a named data surface** (Proposed): **still holds**. Lineage-model
      remains an auxiliary API using the shared auth library; this increment does not create a new identity
      path.
    - **ADR 056 — behavior is proven by executed tests** (Accepted): **still holds**. Every new public
      function and every LM-16..LM-22 rule receives a focused test naming it through
      `@pytest.mark.covers`; the trace check remains a local aid, not a CI gate.
    - **ADR 057 — the system ships as Helm charts** (Accepted): **still holds**. The existing component
      chart is edited in place; no new chart or public ingress is introduced.
    - **ADR 065 — compose stacks deploy from their owning scope** (Proposed): **still holds**. Any e2e
      compose change stays in the lineage-model project's own e2e layer; no system-wide stack is moved or
      introduced.
    - **DD-197 — the auxiliary APIs share one foundation** (Proposed,
      `libs/python/aurelius-atlas-auth/specs/8-0-auxiliary-api-foundation/design.md`): **still holds**.
      The app continues to consume `aurelius-atlas-auth`; no replacement verifier is introduced.
    - **DD-200 — the 8.2 proxy app injects its upstream HTTP client** (Accepted,
      `apps/aurelius-atlas-lineage-model/specs/8-2-lineage-model-api/design.md`): **still holds in
      principle**. The existing `create_app(settings, auth=None, atlas=None, d2m=None)` test seam remains;
      no change to the shared verifier's HTTP seam is needed.
    - **DD-207 / DD-208 — the lineage-model app follows the example app's provider/route layout** (Accepted,
      `apps/aurelius-atlas-lineage-model/specs/8-5-lineage-model-circuit-breakers/design.md`; DD-208's
      chain-class dissolution supersedes DD-207's `chain.py` section): **still holds**. New discovery
      logic follows the app's composition-root and route-module conventions rather than adding a parallel
      application structure. No record body or status is changed by this plan.
    - **DD-223 — e2e suites never restart shared dev infrastructure** (Accepted,
      `docs/architecture/conversion/design-log.md`): **still holds**. T8 uses the existing e2e stack and
      leaves shared `infra/*` services running; it does not cycle Keycloak, Elasticsearch, or the collector.
    - **DD-290 — component charts live beside their components; helpers are chart-local** (Accepted,
      `helm/specs/10-1-chart-foundation/design.md`): **still holds**. The lineage-model chart receives its
      own `resourceUrls` value/helper and deployment render; no shared library chart is added.
    - **DD-294 — aux-chart CA/TLS wiring** (Accepted, `helm/specs/10-3-app-edge-charts/design.md`):
      **still holds**. The chart's existing TLS mount and settings paths are unchanged; the new env var is
      additive.
    - **DD-384 — the aux API reaches the browser at `/lineage-model/`** (Proposed,
      `apps/aurelius-atlas-webapp/specs/7-22a-lineage-data-path/design.md`): **still holds**. The webapp's
      nginx already proxies `/lineage-model/` to the lineage-model app; this increment adds an exact-match
      location for the metadata path form that rewrites to the app's root metadata route, reusing the same
      upstream and TLS verification.
    - **DD-674 — each service owns one compose piece, and the umbrella and its e2e layers both sit on it**
      (Proposed, `specs/17-1-infra-root/design.md`): **still holds**. T8 changes only the lineage-model
      project's own e2e consumer layer; the shared bases keep their existing shape. T8b changes only the
      webapp e2e consumer's inherited resource setting and its e2e nginx twin, not its port reset or the
      shared base. The fixed host port is an e2e wiring allocation, not a compose-ownership change.
    - **DD-1058 — the bearer gate stays; it learns to point at the metadata** (Proposed,
      `apps/aurelius-atlas-mcp/specs/21-7-mcp-oauth-discovery/design.md`): **still holds**. The shared
      verifier remains in use; lineage-model adds discovery at its own boundary rather than replacing
      authentication.
    - **DD-1061 — the resource follows the address the client used, from a fixed list** (Proposed, same
      design.md): **still holds**. Resource selection uses only configured URLs, with request `Host`
      selecting among them and the first URL as fallback; no URL is constructed from an unconfigured
      `Host`.
    - **DD-1064 / DD-1065 — REST discovery behavior** (Proposed,
      `apps/aurelius-atlas-server/specs/24-1-server-auth-metadata/design.md`): **related pattern, not a
      governing record for lineage-model**. Their pure-function and route patterns are reused where they
      match LM-16..LM-22; lineage-model has no REST `realm` challenge or direct path-form route requirement.
    - **DD-1066 / DD-1067 — data2model discovery behavior** (Proposed,
      `apps/aurelius-atlas-data2model/specs/24-2-data2model-auth-metadata/design.md`): **related pattern,
      not a governing record for lineage-model**. The implementation demonstrates the `_https_resources`
      validator and `HTTPException` handler pattern; lineage-model has its own rules (LM-16..LM-22) and
      chart derivation (LM-21).
    - **DD-1072 — the data2model e2e stack uses a fixed loopback resource address** (Proposed, same
      design.md): **related pattern, still holds for data2model**. Its `127.0.0.1:21010:21001` allocation
      belongs to the data2model e2e consumer. Its statement that the lineage-model and webapp consumers
      stayed unchanged describes increment 24.2's completed scope; it does not prohibit a later increment
      from making its own scoped allocation. T8 changes the direct lineage-model consumer's fixed port and
      resource override; T8b gives the webapp consumer its required resource-URL override and additive
      e2e nginx/test updates while leaving its port reset and shared bases unchanged. DD-1072's own
      data2model decision is not edited or superseded.
    - **DD-897 / DD-899 — the fixed e2e sidecar port ladder and MCP chain port `21009`** (Accepted,
      `apps/aurelius-atlas-mcp/specs/21-2-mcp-deployment/design.md` and
      `apps/aurelius-atlas-mcp/specs/21-3-mcp-e2e/design.md`): **still hold; no supersede**. The ladder
      records `21005`–`21009` as occupied. T8 takes the next unused position, `21011`, after DD-1072's
      `21010`, rather than editing either accepted record.
    - **DD-509 — the validate-entity e2e stack keeps host port `21008`** (Proposed,
      `apps/aurelius-atlas-validate-entity/specs/12-7-governance-verdicts/design.md`): **still holds**.
      It supports treating host ports as a repository-wide resource with no allocator other than the
      naming comment; T8 adds `21011` without changing that record.
    - **DD-1068 — Lineage-model discovery keeps its token-forwarding chain** (existing Proposed design.md
      entry, confirmed by the user): **remains Proposed**. It keeps the shared verifier and existing
      lineage/upstream behavior while adding anonymous metadata and the bearer challenge. This is an
      existing design entry, not a new ADR; no body or status edit is scheduled and it is not marked Accepted.
    - **DD-1069 — The lineage resource includes its webapp path prefix** (existing Proposed design.md
      entry, confirmed by the user): **remains Proposed**. It requires the webapp-exposed public resource to
      carry the `/lineage-model` path prefix and the webapp to proxy the metadata path form. This is an
      existing design entry, not a new ADR; no body or status edit is scheduled and it is not marked Accepted.
- New records to write:
    - **DD-1073 — the lineage-model e2e stack uses a fixed loopback root resource address (design.md
      entry):** **Decision (one line).** Pin only
      `apps/aurelius-atlas-lineage-model/e2e/docker-compose.yaml` to `127.0.0.1:21011:21002` and set
      `AURELIUS_ATLAS_LINEAGE_MODEL_RESOURCE_URLS` to exactly `["https://localhost:21011/"]` (including
      the canonical root slash), deriving the direct e2e base, metadata, and challenge expectations from
      that address while the shared base remains unchanged and the webapp e2e consumer keeps its own
      `18444/lineage-model` override. `DD-1073` is the next available number because tracked repository
      references end at DD-1072 and DD-1073 is unused. **Litmus test answer: no** — the concrete port and
      URL are deployment/test wiring and remain arbitrary if the
      implementation technology changes; durable compose ownership, port-ladder, and resource-selection
      decisions remain governed by ADR 065, DD-674, DD-897/DD-899, and DD-1061. This is a design.md entry,
      not an architecture decision record. **awaiting user confirmation (propose)**. The entry would enter
      `design.md` with `Status: Proposed`; this plan does not write it or mark it Accepted.
    - No ADR or supersede is proposed. DD-1068 and DD-1069 remain the user-confirmed Proposed entries;
      their bodies and statuses are not edited. The exact metadata path, environment-variable name, JSON
      fields, header formatting, Helm value name, and nginx location are design details (litmus test
      answer: no — they remain arbitrary if the implementation technology changes). Do not edit an
      accepted record's body.

## Tasks

### T1 — Add and validate the resource URL setting

- Files: `apps/aurelius-atlas-lineage-model/aurelius_atlas_lineage_model/settings.py`;
  `apps/aurelius-atlas-lineage-model/tests/test__aurelius_atlas_lineage_model_settings.py`
- Do: Add `resource_urls: list[HttpUrl] = Field(default_factory=list)` to `LineageModelSettings` (env name
  `AURELIUS_ATLAS_LINEAGE_MODEL_RESOURCE_URLS`, JSON list). Add a `@model_validator(mode="after")` that
  rejects: any URL whose scheme is not `https`; any URL with userinfo, a query, or a fragment; duplicate
  hosts (compare `urlsplit(url).hostname`, case-insensitive). Follow the data2model `_https_resources`
  validator pattern, with the lineage-model prefix in the error message. Add a `resources` property
  returning `tuple[str, ...]` (the URL text, fallback first) and an `issuer` property returning
  `f"{str(self.auth_server_url).rstrip('/')}/realms/{self.auth_realm}"`.
- Acceptance: `LineageModelSettings` reads `AURELIUS_ATLAS_LINEAGE_MODEL_RESOURCE_URLS` as a JSON list;
  empty list is the default; non-https, userinfo, query-bearing, fragment-bearing, and duplicate-host lists
  raise `ValidationError` naming the setting; `resources` preserves fallback order; `issuer` names the
  configured realm. Tests name LM-19 and LM-20 through `@pytest.mark.covers`.
- Verify: `uv run pytest apps/aurelius-atlas-lineage-model/tests/test__aurelius_atlas_lineage_model_settings.py`
  (level 0, offline).

### T2 — Pure discovery functions: resource selection, metadata URL, document, challenge

- Files: new `apps/aurelius-atlas-lineage-model/aurelius_atlas_lineage_model/discovery.py`; new
  `apps/aurelius-atlas-lineage-model/tests/test__aurelius_atlas_lineage_model_discovery.py`
- Do: Create `discovery.py` with the pure parts, mirroring `aurelius_atlas_data2model/discovery.py` but
  adapted to the lineage-model rules:
    - `METADATA_PATH = "/.well-known/oauth-protected-resource"`.
    - `RESOURCE_NAME = "Aurelius Atlas lineage-model API"`.
    - `_host_name(host)` — normalized request host name, or None for absent/malformed Host (follow the
      data2model robust parsing: reject whitespace, userinfo, empty port, path/query/fragment in the Host).
    - `resource_for(resource_urls, host)` — the configured URL whose host equals the request's `Host`
      (with or without port, case-insensitive), else the first configured URL; `None` when the list is
      empty. A malformed `Host` selects the fallback, never itself (DD-1061).
    - `metadata_url(resource)` — insert `/.well-known/oauth-protected-resource` between the host and the
      path: `https://host/lineage-model` →
      `https://host/.well-known/oauth-protected-resource/lineage-model`; a root resource → the well-known
      path itself.
    - `metadata_document(resource, issuer)` — the RFC 9728 body: `resource`,
      `authorization_servers: [issuer]`, `scopes_supported: ["openid", "organization"]`,
      `bearer_methods_supported: ["header"]`, `resource_name: "Aurelius Atlas lineage-model API"`.
      The `organization` scope is advertised because the app forwards the caller's token to the
      tenant-aware Atlas and data2model APIs (LM-16).
    - `challenge(resource)` — `Bearer resource_metadata="<metadata-url>"` for a configured resource and
      `None` when no resource is configured, meaning the auth boundary leaves the original exception
      headers untouched. No `scope` parameter is added (LM-18).
- Acceptance: each function has a focused test naming its rule through `@pytest.mark.covers(..., rules=["LM-16".."LM-20"])`:
  host selection with fallback and forged/malformed Host safety (LM-17), metadata URL derivation (LM-18),
  exact document fields including the `organization` scope (LM-16, LM-20), challenge format with and without
  a resource (LM-18, LM-19).
- Verify: `uv run pytest apps/aurelius-atlas-lineage-model/tests/test__aurelius_atlas_lineage_model_discovery.py`
  (level 0, offline).

### T3 — Mount the anonymous root metadata route

- Files: `apps/aurelius-atlas-lineage-model/aurelius_atlas_lineage_model/app.py`, new
  `apps/aurelius-atlas-lineage-model/aurelius_atlas_lineage_model/routes/discovery.py`, and
  `apps/aurelius-atlas-lineage-model/aurelius_atlas_lineage_model/routes/__init__.py`; new
  `apps/aurelius-atlas-lineage-model/tests/test__aurelius_atlas_lineage_model_discovery_routes.py`
- Do: Add `build_discovery_router(settings)` in `routes/discovery.py`, returning an `APIRouter` with
  anonymous `GET /.well-known/oauth-protected-resource` and `include_in_schema=False`; export and mount it
  from `create_app`, outside the `/` router and outside `auth.require_auth`. The handler selects a resource
  with `resource_for(settings.resources, request.headers.get("host"))`; with no configured resource it
  answers `404`; otherwise it answers `200 application/json` with
  `metadata_document(resource, settings.issuer)`. Do not register a blanket `/.well-known/*` route and
  do not register any path-form
  route directly on the FastAPI app — the public path form is exposed only by the webapp nginx proxy
  (DD-1069).
- Acceptance: an anonymous request answers the exact metadata document and content type; matching and
  non-matching Host headers select the configured resource and fallback; an empty list answers `404`; the
  route does not require a bearer token and does not appear in the development OpenAPI document. The
  focused test names `build_discovery_router` and LM-16, LM-17, LM-19, LM-20 through `@pytest.mark.covers`.
- Verify:

```bash
uv run pytest \
  apps/aurelius-atlas-lineage-model/tests/test__aurelius_atlas_lineage_model_app.py \
  apps/aurelius-atlas-lineage-model/tests/test__aurelius_atlas_lineage_model_openapi.py \
  apps/aurelius-atlas-lineage-model/tests/test__aurelius_atlas_lineage_model_discovery_routes.py
```

(level 0, offline; the last path is the new focused route test).

### T4 — Add `resource_metadata` to the bearer `401` challenge

- Files: `apps/aurelius-atlas-lineage-model/aurelius_atlas_lineage_model/app.py`;
  `apps/aurelius-atlas-lineage-model/tests/test__aurelius_atlas_lineage_model_app.py` and new
  `apps/aurelius-atlas-lineage-model/tests/test__aurelius_atlas_lineage_model_auth_challenge.py`; do not
  edit `libs/python/aurelius-atlas-auth/` or the existing lineage route module
- Do: Follow the data2model gated-route pattern. Mount the existing `build_router(verifier)` with a
  router-level `Depends(_mark_gated)` in `create_app`; `_mark_gated` sets `request.state.gated`, so the
  handler can distinguish the gated `GET /` route from unrelated routes without inspecting dependency
  internals. The route module itself needs no edit. Register
  an app-local handler for `starlette.exceptions.HTTPException` in `create_app`, delegating to
  `fastapi.exception_handlers.http_exception_handler`. For a `401` with `request.state.gated` set, select the
  resource from the request Host. When a resource is configured, set `WWW-Authenticate` exactly to
  `Bearer resource_metadata="<url>"`, replacing FastAPI's default bare `Bearer` and preserving unrelated
  headers; when no resource is configured, delegate with the exception's original headers unchanged.
  Delegate every other status and route unchanged, especially issuer-outage `503` responses and upstream
  `400`/`204`/`502` answers. This catches both the missing-credential exception raised by `HTTPBearer` and
  verification exceptions raised by `KeycloakAuth.user_info()` without changing the shared auth library or
  response bodies. With a resource, add no `scope` parameter.
- Acceptance: missing-token and invalid-token requests to `GET /` both answer `401` with the expected
  challenge when resources are configured; per-Host selection and fallback agree with the metadata route;
  empty configuration preserves each existing challenge/header exactly; an unreachable issuer still answers
  `503` without the new challenge; existing valid-token lineage tests remain green. Tests name LM-18 and
  LM-19.
- Verify:

```bash
uv run pytest \
  apps/aurelius-atlas-lineage-model/tests/test__aurelius_atlas_lineage_model_app.py \
  apps/aurelius-atlas-lineage-model/tests/test__aurelius_atlas_lineage_model_auth_challenge.py
```

(level 0, offline); run `uv run pytest libs/python/aurelius-atlas-auth/tests` only if a shared-library file
is unexpectedly changed.

### T5 — Render the chart's derived `resourceUrls` value

- Files: `apps/aurelius-atlas-lineage-model/helm/values.yaml`,
  `apps/aurelius-atlas-lineage-model/helm/templates/_helpers.tpl`,
  `apps/aurelius-atlas-lineage-model/helm/templates/deployment.yaml`; `tests/test__charts_aux.py`
- Do: Add `resourceUrls: []` to the lineage-model chart's `values.yaml` with a comment describing the
  derivation. Add an `atlas-lineage-model.resourceUrls` helper in `_helpers.tpl` following the
  `atlas-server.resourceUrls` pattern (simpler: only the app host, no dashboard host): if `.Values.resourceUrls`
  is set, use it; otherwise derive from `global.domain`: `https://<app host>/lineage-model` where app host =
  `global.hosts.app.host` or the domain (read `global.hosts` with `dig` and `default dict` so a standalone
  render without `global.hosts` does not fail). Without a domain and without a list, render nothing. In the
  Deployment, render `AURELIUS_ATLAS_LINEAGE_MODEL_RESOURCE_URLS` from the helper when it is non-empty.
  Follow the server chart's conditional env rendering and the lineage-model chart's existing DD-290
  local-helper convention.
- Acceptance: with the test values (domain `atlas.test`), the render carries
  `AURELIUS_ATLAS_LINEAGE_MODEL_RESOURCE_URLS` = `["https://atlas.test/lineage-model"]`; with
  `global.hosts.app.host=www.example.com` it carries `["https://www.example.com/lineage-model"]`; an explicit
  `resourceUrls` list replaces the derived list; with `global.domain=` and no list, no env var renders. New
  chart-contract assertions in `tests/test__charts_aux.py` name LM-21 through `@pytest.mark.covers`.
- Verify: `uv run pytest tests/test__charts_aux.py` and
  `npx nx run aurelius-atlas-lineage-model:helm-template` (level 0 for the chart-contract test; Helm render
  requires the repo's chart tooling).

### T6 — Webapp nginx: the metadata proxy location (shipped copies and e2e twin)

- Files: `apps/aurelius-atlas-webapp/nginx.conf.template`,
  `apps/aurelius-atlas-webapp/helm/files/nginx.conf.template`, `docker/webapp/nginx.conf`,
  `apps/aurelius-atlas-webapp/e2e/config/nginx.conf`, `tests/test__charts_webapp.py`, and
  `tests/test__standalone_webapp.py`
- Do: Add an exact-match location `location = /.well-known/oauth-protected-resource/lineage-model` to the
  three shipped nginx copies and to the webapp e2e twin, following the existing MCP metadata location
  pattern: rewrite `^` to `/.well-known/oauth-protected-resource` (the lineage-model app's root metadata
  route), proxy to the lineage-model upstream (`$lineage_model_upstream` / the
  `AURELIUS_ATLAS_WEBAPP_LINEAGE_MODEL_UPSTREAM` placeholder in the template and chart copies;
  `https://proxy:21002` in the standalone static copy; in the e2e twin use the existing variable pattern
  `set $lineage_model_upstream aurelius-atlas-lineage-model;` and
  `proxy_pass https://$lineage_model_upstream:21002;`), with the upstream certificate verified as for
  `/lineage-model/` (`proxy_ssl_verify on`,
  `proxy_ssl_trusted_certificate`, `proxy_ssl_name` matching the `/lineage-model/` location) and the
  `atlas_lineage_model` rate limit (`limit_req zone=atlas_lineage_model burst=100 nodelay`). Forward
  `Host $host` in every metadata location so LM-17 resource selection uses the public hostname (the port is
  ignored by LM-17's host matching). Do not change the existing `/lineage-model/` locations or their
  `proxy_ssl_name` values; the new metadata location is the only new proxy behavior. The chart copy must
  remain a byte-copy of the app template (the existing drift guard); the
  standalone copy is the placeholder-free static twin. No new placeholder is needed because the location
  reuses the existing `$lineage_model_upstream` / `AURELIUS_ATLAS_WEBAPP_LINEAGE_MODEL_UPSTREAM` /
  `AURELIUS_ATLAS_WEBAPP_LINEAGE_MODEL_UPSTREAM_NAME` placeholders already resolved by the webapp chart's
  `deployment.yaml` init container.
- Acceptance: the app template and chart copy are byte-identical and both contain the exact location with
  the rewrite, the `atlas_lineage_model` limit, and the same upstream-verification directives as
  `/lineage-model/`; the standalone `docker/webapp/nginx.conf` contains the same location with
  `https://proxy:21002` and `proxy_ssl_name aurelius-atlas-lineage-model;`; the e2e twin contains the same
  location with `set $lineage_model_upstream aurelius-atlas-lineage-model;` and
  `proxy_pass https://$lineage_model_upstream:21002;`, plus
  `proxy_ssl_name aurelius-atlas-lineage-model;`; every metadata copy forwards `Host $host`; no existing
  API/MCP location changes. Update the existing count assertions in `tests/test__charts_webapp.py` (both
  well-known counts from `2` to `3`) and `tests/test__standalone_webapp.py` (the well-known count from `2`
  to `3` and the `proxy_ssl_trusted_certificate` count from `7` to `8`) for the added location, while
  preserving the API/MCP assertions from unrelated increments. New tests in `tests/test__charts_webapp.py`
  (name LM-22) and `tests/test__standalone_webapp.py` (name LM-22) assert the location in each copy,
  including the e2e twin and the metadata location's Host forwarding.
- Verify: `uv run pytest tests/test__charts_webapp.py tests/test__standalone_webapp.py` (level 0, offline).

### T7 — Standalone stack: lineage-model public URL

- Files: `apps/aurelius-atlas-lineage-model/docker/compose.yaml`;
  `tests/test__standalone_webapp.py`, `tests/test__standalone_aux_pieces.py`, `tests/test__standalone_host.py`
- Do: In the standalone lineage-model piece's `environment` (the service
  `aurelius-atlas-lineage-model` in `docker/compose.yaml`), add
  `AURELIUS_ATLAS_LINEAGE_MODEL_RESOURCE_URLS: '["https://localhost:9000/lineage-model"]'` with a comment
  naming LM-21 and the webapp's `/lineage-model/` path. The webapp's static nginx location is added in T6.
  Update the standalone tests that pin the lineage-model environment or the webapp's static config:
  `tests/test__standalone_aux_pieces.py` (the lineage-model piece's environment), `tests/test__standalone_webapp.py`
  (the static config test), and `tests/test__standalone_host.py` (the "every app dials localhost" test — the
  new resource URL is also a localhost address). Explicitly account for the fact that this piece is extended
  by both e2e layers: T8 and T8b must override the inherited key with their own public URLs rather than
  inheriting the standalone `9000` address.
- Acceptance: the standalone lineage-model environment carries
  `AURELIUS_ATLAS_LINEAGE_MODEL_RESOURCE_URLS` = `["https://localhost:9000/lineage-model"]`; the standalone
  webapp static config contains the metadata location; the existing standalone tests still pass. New
  assertions name LM-21 and LM-22, including the exact environment value and the updated static-location
  assertions.
- Verify:
  `uv run pytest tests/test__standalone_webapp.py tests/test__standalone_aux_pieces.py tests/test__standalone_host.py`
  (level 0, offline; needs `docker compose config`, no daemon).

### T8a — Record the fixed e2e port as a Proposed design decision

- Files: `apps/aurelius-atlas-lineage-model/specs/24-3-lineage-model-auth-metadata/design.md`;
  only the `Records:` metadata line in `apps/aurelius-atlas-lineage-model/specs/24-3-lineage-model-auth-metadata/spec.md`
- Do: **Only after the user confirms the DD-1073 proposal**, append a new entry using the increment's
  existing DD skeleton (`Status`, `Increment`, `Date`, `Relates to`, then Decision/Reason/Alternatives/
  Consequences). Use `Status: Proposed`, increment `24.3`, and record that only the direct lineage-model
  e2e consumer pins `127.0.0.1:21011:21002` and configures `AURELIUS_ATLAS_LINEAGE_MODEL_RESOURCE_URLS`
  as exactly `["https://localhost:21011/"]`; the shared base stays unchanged, and the webapp e2e consumer
  uses its own `https://localhost:18444/lineage-model` override. Relate it to LM-16 through LM-22, DD-509,
  DD-674, DD-897, DD-899, DD-1061, DD-1072, and ADR 065. Update only the spec's `Records:` line to include
  DD-1073 (Proposed); do not change its semantics, scope, status, or acceptance text, and do not edit
  DD-1068, DD-1069, DD-1072, any accepted record, or `design-log.md`.
- Acceptance: DD-1073 exists as a Proposed design.md entry following the Decision/Reason/Alternatives/
  Consequences skeleton, with the fixed loopback mapping, exact root resource JSON, unchanged shared-base
  scope, and the webapp consumer's distinct override; the spec's Records metadata names DD-1068,
  DD-1069, and DD-1073 without any other spec change. DD-1068 and DD-1069 remain Proposed and unchanged.
  No ADR is created and no record is marked Accepted.
- Verify:

```bash
npx prettier --check \
  apps/aurelius-atlas-lineage-model/specs/24-3-lineage-model-auth-metadata/design.md \
  apps/aurelius-atlas-lineage-model/specs/24-3-lineage-model-auth-metadata/spec.md
```

and

```bash
uv run pre-commit run markdownlint --files \
  apps/aurelius-atlas-lineage-model/specs/24-3-lineage-model-auth-metadata/design.md \
  apps/aurelius-atlas-lineage-model/specs/24-3-lineage-model-auth-metadata/spec.md
```

### T8 — Configure and prove discovery in the lineage-model e2e stack

- Files: `apps/aurelius-atlas-lineage-model/e2e/docker-compose.yaml`,
  `apps/aurelius-atlas-lineage-model/e2e/conftest.py`, and
  `apps/aurelius-atlas-lineage-model/e2e/test__aurelius_atlas_lineage_model_e2e.py`. Do **not** change
  `apps/aurelius-atlas-lineage-model/e2e/compose.lineage-model.yaml` or the shared data2model base
  (`apps/aurelius-atlas-data2model/e2e/compose.data2model.yaml`). The webapp e2e consumer is handled
  separately in T8b because it inherits the standalone resource key and has its own nginx override.
- Do: In the lineage-model project's own e2e consumer stack, follow DD-1072's pattern: replace the
  inherited ephemeral publish with `ports: !override` whose sole scalar is `127.0.0.1:21011:21002`, and
  set `AURELIUS_ATLAS_LINEAGE_MODEL_RESOURCE_URLS: '["https://localhost:21011/"]'` exactly. Define the
  suite constants from that same canonical address (including the root trailing slash): root resource/app
  base `https://localhost:21011/`, metadata
  `https://localhost:21011/.well-known/oauth-protected-resource`, and dev issuer
  `https://keycloak.localhost:8443/realms/master`. Add `auth_server_url` and `auth_realm` to the e2e
  `Settings`, derive `ISSUER_URL` with the data2model `_issuer_url` pattern, and use that value in the
  metadata assertion without changing the mint behavior. Update `app_url` to start the same Compose stack
  and yield the fixed base URL after readiness, rather than discovering the mapped port through
  `get_service_port(SERVICE, 21002)`.
  Keep container port `21002`, its certificate, and in-network addressing unchanged. This is a direct,
  proxy-less root resource: do not use a `/lineage-model` resource or metadata URL in this stack, and do
  not add a proxy or path-form FastAPI route. Add focused e2e tests using the existing CA-verified
  `anonymous_client` for the missing-token case and a CA-verified client with a deliberately invalid bearer
  for the invalid-token case: a missing-token `GET /` returns `401` with exactly
  `WWW-Authenticate: Bearer resource_metadata="https://localhost:21011/.well-known/oauth-protected-resource"`;
  the invalid token carries the same challenge; fetching `/.well-known/oauth-protected-resource` anonymously
  returns `200 application/json` with resource `https://localhost:21011/`, the dev issuer, and
  `scopes_supported = ["openid", "organization"]`. Preserve all existing valid-token, missing-token,
  liveness, chain, and trace tests. Name LM-16 through LM-20 through `@pytest.mark.covers` where exercised.
- Acceptance: the existing chain tests still pass; Compose renders only `127.0.0.1:21011` -> container
  `21002` for the lineage-model app in this stack; the resource setting is exactly
  `["https://localhost:21011/"]`; the root metadata route answers anonymously over HTTPS at
  `https://localhost:21011/.well-known/oauth-protected-resource`; both missing and invalid token `401`s
  name that exact metadata URL; the document names the configured root resource and dev issuer; the shared
  bases and the webapp consumer's port mapping are unchanged, and no proxy or path-form FastAPI route is
  added.
- Verify (level 0, Compose render only, no daemon):

```bash
docker compose -f apps/aurelius-atlas-lineage-model/e2e/docker-compose.yaml config --no-interpolate
```

Confirm the merged app publish is host `127.0.0.1`, published port `21011`, target `21002`, and the
resource setting is the exact root URL. The override must replace, not merge with, the standalone
`9000/lineage-model` key inherited from the project piece.

Then run the level-2 suite (builds the image and starts the required real services):

```bash
npx nx e2e aurelius-atlas-lineage-model -c ci
```

T8 implements the fixed-port wiring only after T8a records the confirmed DD-1073 proposal; it does not
write the DD-1073 entry itself.

### T8b — Configure and prove discovery through the webapp e2e proxy

- Order: after T8a and T7, and independently of T8's direct e2e suite.
- Files: `apps/aurelius-atlas-webapp/e2e/docker-compose.yaml`,
  `apps/aurelius-atlas-webapp/e2e/config/nginx.conf`, and
  `apps/aurelius-atlas-webapp/e2e/test__aurelius_atlas_webapp_lineage_model.py`; use the existing
  `apps/aurelius-atlas-webapp/e2e/conftest.py` fixtures. Do not change the fixed direct lineage-model e2e
  stack or its shared base.
- Do: In the webapp e2e consumer's `aurelius-atlas-lineage-model` service, override the inherited
  standalone resource key with `AURELIUS_ATLAS_LINEAGE_MODEL_RESOURCE_URLS: '["https://localhost:18444/lineage-model"]'`.
  Keep its existing `ports: !reset null`; the browser reaches
  this app only through nginx at the fixed webapp origin `https://localhost:18444/`. In the e2e nginx twin
  added by T6, use the exact metadata location `/.well-known/oauth-protected-resource/lineage-model`, the
  lineage upstream, TLS verification, rate limit, rewrite to the app root, and `Host $host`. Add a focused
  anonymous e2e test in the existing lineage-model webapp suite: request that path through `root_url`,
  assert `200 application/json`, resource `https://localhost:18444/lineage-model`, the existing
  `KEYCLOAK_ISSUER` value, and the organization scope; also assert an anonymous `/lineage-model/` request
  returns the app's `401` with the
  matching `resource_metadata` challenge. Preserve the existing lineage browser and chain tests. Name
  LM-16 through LM-20 and LM-22 through `@pytest.mark.covers` where exercised.
- Acceptance: the webapp e2e lineage service has no host publish and carries the exact `18444/lineage-model`
  override; the metadata path answers anonymously through nginx with the configured resource and issuer;
  the app's `401` challenge names `https://localhost:18444/.well-known/oauth-protected-resource/lineage-model`;
  existing browser and chain tests remain green. No direct e2e stack, shared base, or port mapping is changed.
- Verify (level 0, Compose render only, no daemon):

```bash
docker compose -f apps/aurelius-atlas-webapp/e2e/docker-compose.yaml config --no-interpolate
```

Confirm the lineage service has no `ports` entry and carries the exact `18444/lineage-model` resource
override. Then run the repository's documented level-2 webapp e2e target (its `project.json` has no `ci`
configuration, so do not invent `-c ci` for this target):

```bash
npx nx e2e aurelius-atlas-webapp
```

### T9 — Update increment documentation and ledger metadata

- Files: `apps/aurelius-atlas-lineage-model/README.md`, `apps/aurelius-atlas-lineage-model/AGENTS.md`,
  `docs/architecture/conversion/index.md`, `docs/architecture/conversion/java-map.md`; no content change
  to `docs/architecture/conversion/spec-map.md`, `docs/architecture/conversion/deviations.md`, or
  `docs/architecture/conversion/design-log.md`
- Do: Add the anonymous metadata endpoint and `RESOURCE_URLS` setting to the README endpoint table and
  AGENTS layout/wiring notes. Set only the 24.3 status field in `index.md` to `in review` for the
  implementation PR; add a 24.3 non-Java/Aurelius-native row to `java-map.md` following the 24.1/24.2
  em-dash pattern, naming the new modules (`aurelius_atlas_lineage_model.discovery`,
  `aurelius_atlas_lineage_model.routes.discovery`, `aurelius_atlas_lineage_model.settings`,
  `aurelius_atlas_lineage_model.app`) and the PR status. Keep the existing 24.3 row in `spec-map.md`
  unchanged. Do not add a deviation entry because the spec declares `Deviations: None`; do not edit
  `design-log.md` or any accepted decision body.
- Acceptance: README and AGENTS describe the new surface; the 24.3 roadmap and java-map entries reflect the
  implementation PR; spec-map, deviations, and design-log are unchanged. The documentation gates pass.
- Verify:

```bash
npx prettier --check "docs/**/*.md" mkdocs.yaml;
uv run zensical build --strict;
uv run pre-commit run markdownlint --files \
  apps/aurelius-atlas-lineage-model/README.md \
  apps/aurelius-atlas-lineage-model/AGENTS.md \
  docs/architecture/conversion/index.md \
  docs/architecture/conversion/java-map.md.
```

### T10 — Run focused regression, lint, type, and trace checks

- Files: none (verification only)
- Do: Run the offline acceptance commands from the spec after T1–T7, T8a, and T9: the full lineage-model
  unit suite, the settings/app regression pair, and the chart/standalone contract suites. Also run
  `npx nx lint aurelius-atlas-lineage-model`, `npx nx typecheck aurelius-atlas-lineage-model`, and
  `uv run aurelius-atlas-trace check` as a local review aid. Run the level-2 direct e2e target separately
  as specified in T8 and the webapp e2e target separately as specified in T8b.
- Acceptance: every LM-16..LM-22 rule is named by at least one test; existing settings, authentication,
  lineage, OpenAPI, and chart tests remain green; lint/typecheck report no new issues. The trace result is
  informational rather than a CI gate per ADR 056. The level-2 e2e results (T8 and T8b) cover the direct
  root resource and the webapp proxy resource, metadata, and challenge URLs.
- Verify:

```bash
uv run pytest apps/aurelius-atlas-lineage-model/tests;
uv run pytest \
  apps/aurelius-atlas-lineage-model/tests/test__aurelius_atlas_lineage_model_app.py \
  apps/aurelius-atlas-lineage-model/tests/test__aurelius_atlas_lineage_model_settings.py;
uv run pytest tests/test__charts_aux.py tests/test__charts_webapp.py tests/test__standalone_webapp.py;
npx nx lint aurelius-atlas-lineage-model;
npx nx typecheck aurelius-atlas-lineage-model;
uv run aurelius-atlas-trace check;
```

and, for the level-2 checks:

```bash
npx nx e2e aurelius-atlas-lineage-model -c ci
npx nx e2e aurelius-atlas-webapp
```

(levels 0, 1/2 as noted by the commands; the webapp e2e target has no `ci` configuration).

## Tests

- **Settings (offline):** `test__aurelius_atlas_lineage_model_settings.py` — prefixed JSON list, default
  empty list, HTTPS-only validation, userinfo/query/fragment rejection, duplicate-host rejection, fallback
  order, and issuer field (LM-19, LM-20).
- **Pure discovery (offline):** new `test__aurelius_atlas_lineage_model_discovery.py` — resource selection,
  forged/malformed Host fallback, metadata URL construction, exact document fields including the
  `organization` scope, challenge formatting, and the no-override result for an empty resource list
  (LM-16 through LM-20).
- **Application routes/auth (offline):** `test__aurelius_atlas_lineage_model_app.py`, the existing OpenAPI
  tests, and focused route/challenge tests — anonymous metadata, empty-list `404`, per-Host behavior, both
  `401` paths (missing and invalid token), exact preservation of each existing empty-list header, and
  unchanged issuer `503` and upstream `400`/`204`/`502` (LM-16 through LM-20).
- **Chart contracts (offline/root):** `tests/test__charts_aux.py` — derived `resourceUrls` from the domain,
  explicit list override, and no derivation without a domain or list (LM-21).
- **Webapp proxy (offline/root):** `tests/test__charts_webapp.py` and `tests/test__standalone_webapp.py` —
  the exact-match metadata location in the three shipped nginx copies and the webapp e2e twin, reusing the
  lineage-model upstream, TLS verification, rate limit, and public Host forwarding; existing well-known and
  standalone CA-count assertions are updated for the added location (LM-22).
- **Standalone stack (offline/root):** `tests/test__standalone_aux_pieces.py` and
  `tests/test__standalone_host.py` — the standalone lineage-model environment carries the public resource
  URL `https://localhost:9000/lineage-model` (LM-21).
- **Direct E2E (level 2):** `apps/aurelius-atlas-lineage-model/e2e/test__aurelius_atlas_lineage_model_e2e.py`
  — the fixed `21011` publish, anonymous root metadata, and missing/invalid-token `401` challenges naming
  the root metadata URL (LM-16 through LM-20).
- **Webapp proxy E2E (level 2):** `apps/aurelius-atlas-webapp/e2e/test__aurelius_atlas_webapp_lineage_model.py`
  — the `18444/lineage-model` resource override, anonymous metadata through the e2e nginx twin, and the
  matching `401` challenge (LM-16 through LM-20 and LM-22).

## Docs impact

- `apps/aurelius-atlas-lineage-model/README.md` — add the metadata endpoint to the endpoint table and
  mention the `RESOURCE_URLS` setting.
- `apps/aurelius-atlas-lineage-model/AGENTS.md` — name the new `discovery.py` module and
  `routes/discovery.py` in the layout section; note the chart's `resourceUrls` value in the Helm section.
- `docs/architecture/conversion/index.md` — update only the 24.3 status field.
- `docs/architecture/conversion/java-map.md` — add the 24.3 non-Java/Aurelius-native row.
- No changes to `docs/architecture/conversion/spec-map.md`, `docs/architecture/conversion/deviations.md`
  (the spec declares `Deviations: None`), or `docs/architecture/conversion/design-log.md` (read-only).
- The webapp README and `docker/README.md` may need a mention of the new metadata proxy location; assess
  during T6/T9.
- T8a is the only planned change to the increment's `design.md` and to the spec's `Records:` metadata line;
  this planning revision does not write either file. DD-1073 enters only as `Status: Proposed` after the
  user confirms that proposal.

## Out of scope

- A change to token verification, audience checks, the forwarding of the caller's token, upstream failure
  mapping, or circuit breakers.
- A new Keycloak client.
- RFC 8707 resource indicators.
- Metadata for the embedder.
- A path-form route registered directly on the FastAPI app (the public path form is exposed only by the
  webapp nginx proxy, per DD-1069).
- Any edit to accepted ADR or DD record bodies; DD-1068 and DD-1069 remain Proposed and are not edited.
- The direct e2e fixed-port and resource override are implemented only after the separate DD-1073 proposal
  is confirmed; DD-1073 and DD-1068/DD-1069 remain Proposed and are not marked Accepted by this plan.
