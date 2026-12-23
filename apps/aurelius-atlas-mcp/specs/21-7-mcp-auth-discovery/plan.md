# Plan: 21.7 MCP OAuth protected-resource discovery

Spec: [spec.md](./spec.md) · Design: [design.md](./design.md) (DD-1058, Proposed) · Status: draft

Approval: explicit user re-approval is required before Coder starts because the T6 scope and carrier
values changed in this revision.

## Overview

Add RFC 9728 protected-resource discovery for MCP-41/MCP-42: one configured absolute resource URL read
through `McpSettings`, an anonymous metadata `GET` at the RFC 9728 path derived from it, and a
`resource_metadata` parameter on the existing `401` challenge. Reuse `create_app`, `BearerGate`, and the
`_liveness` custom-route pattern. The setting stays Pydantic's normalized `HttpUrl`; a separate canonical
string property carries the advertised `resource` value with its trailing slash intact. One configured URL
identifies the deployment's own public MCP surface; dedicated host and legacy `/mcp` are not simultaneous
aliases. The overlays use the dedicated root surface, with explicit non-production placeholder values that
real deployments override. Token verification, forwarding, `/liveness`, upstreams, listeners, and
authorities stay unchanged.

## Assumptions

- Run from the repository root. Offline pytest is Level 0; `npx nx test/e2e ... -c ci` at Levels 1/2 needs
  the documented SOPS/Docker prerequisites (root `AGENTS.md`).
- Confirmed setting: `AURELIUS_ATLAS_MCP_RESOURCE_URL` (`McpSettings.resource_url`), **required with no
  default**, so a deployment never advertises a guessed URL. It accepts the FULL absolute URL. The app
  refuses to start when it is missing.
- Confirmed production configuration: the MCP chart value `resourceUrl`, the full absolute URL,
  **required with no automatic fallback**. Neither the component chart nor the umbrella may derive a
  resource URL from `global.domain` (no `https://mcp.<domain>/` or `https://<domain>/mcp` default,
  unlike `atlas-mcp.issuerUrl`), and rendering fails when `resourceUrl` is empty. The deployment
  supplies the explicit full URL of its one MCP surface: the dedicated host (for example
  `https://mcp.example.com/`) or, for a deployment still using the deprecated legacy `/mcp` surface,
  that surface's full URL (for example `https://app.example.com/mcp`). There is one resource URL per
  deployment/surface, never two simultaneously, and never a URL derived from request headers.
- User-approved T6 scope expansion: the umbrella carrier is part of this increment, not an optional
  follow-up. Following the existing CHT-02 required-value pattern, the stock umbrella value is an empty
  required placeholder, not a URL default or fallback. Every umbrella test, environment overlay, and AKS
  render path must provide the full `atlas-mcp.resourceUrl` explicitly whenever `atlas-mcp` is enabled.
  The approved replacement for the attempted fixed `https://atlas.localhost/mcp` stock value is
  `resourceUrl: ""` in `helm/values.yaml`; that value is a required-input placeholder, never a fallback.
  The component and umbrella helpers and fail-on-empty guard pass the configured string through unchanged;
  neither may synthesize a URL from `global.domain`, `DOMAIN`, or request headers.
- Approved overlay placeholders (not production URLs): umbrella test values use
  `https://mcp.atlas.test/`; minikube uses `https://mcp.atlas.test/`; GKE uses
  `https://mcp.atlas.example.com/`; the AKS example uses
  `https://mcp.azure.aurelius-atlas.com/`. The minikube and GKE YAML overlays opt into the existing
  dedicated MCP host with `global.hosts.mcp.enabled: true`, and the AKS example sets
  `MCP_HOST_ENABLED=true`; their URLs are the dedicated root surface. The stock umbrella and umbrella test
  values leave that optional host at its existing default. Real deployments replace these explicit
  placeholders with their own full absolute URL, and a legacy `/mcp` deployment may instead configure that
  surface's full URL. There is exactly one configured resource URL per deployment/surface.
- Approved AKS setting: `MCP_RESOURCE_URL` in `helm/environments/aks.env.example`, required by
  `helm/bin/deploy-aks.sh` with `: "${MCP_RESOURCE_URL:?...}"` and copied verbatim into the generated
  umbrella overlay as `atlas-mcp.resourceUrl`. It has no default and is never derived from `DOMAIN`.
  `MCP_HOST_ENABLED` independently controls only the dedicated host. The example selects the dedicated root
  surface; tests cover that case and an explicitly supplied legacy `/mcp` override with the host disabled,
  without advertising two resource identifiers in one deployment.
- Existing Coder changes are inputs to inspect, not Planner edits: the component chart's required
  `resourceUrl`, helper, environment join, fail-on-empty guard, test value, and tests are already partly
  present. The next Coder must review and complete or correct them within T6, and must remove or replace
  the attempted fixed umbrella value rather than preserve it.
- Helm verification distinction: the current component helper and fail-on-empty guard make `helm template`
  fail for an empty resource URL, while `helm lint` reports missing required values but exits zero. T6's
  required-value acceptance therefore uses render failures and chart tests; lint remains a separate gate,
  not proof of the guard.
- Accepted normalization contract (option 1 for the T3 blocker): `McpSettings.resource_url` remains a
  required Pydantic `HttpUrl` with no default and may be normalized by Pydantic, including a trailing
  slash on a root URL (`https://mcp.example.com/`). A separate canonical string property/helper supplies
  the protected-resource metadata document's `resource` value and preserves the normalized trailing slash
  on a root URL; the root slash is not removed. The separate string property avoids Pydantic root-URL
  reparsing changing the advertised `resource` value.
- RFC 9728 section 3.1 metadata URL derivation from that configured/normalized URL: remove the
  terminating slash after the host and insert `/.well-known/oauth-protected-resource` between the host and
  the path or query. Examples: configured/canonical resource `https://mcp.example.com/` -> metadata URL
  `https://mcp.example.com/.well-known/oauth-protected-resource`; configured resource
  `https://app.example.com/mcp` -> metadata URL
  `https://app.example.com/.well-known/oauth-protected-resource/mcp`. The metadata `resource` is the
  canonical string property value; the challenge's `resource_metadata` URL is derived from the same
  configured/normalized URL, never from `Host` or forwarded headers.
- Keep the composition/gate seams, ASGI state, verifier, relay, lifespan, and tools (DD-888). Use the real
  ASGI app with the fake issuer, `FakeUpstream`, and `httpx.ASGITransport`. Issuer derivation matches
  `KeycloakAuth.base_url`: `<auth_server_url without trailing slash>/realms/<auth_realm>`. No Java parity,
  map, or deviation work applies.

## Open questions

None. Real deployment resource URLs are supplied by the deployment at install time; this plan does not
invent production values. The legacy `/mcp` proxy metadata-path forwarding remains an out-of-scope
follow-up, not a planning question.

## Decisions

- Existing records still hold: ADR 013, 018, 056, 057, 069, 072, 074 at their recorded statuses; DD-888,
  DD-890, DD-892, DD-894, DD-960, DD-962 (Accepted) and DD-1057 (Proposed). DD-894's proxy posture and its
  already superseded clauses are unchanged; DD-960's dedicated-host/legacy-proxy posture is unchanged.
  ADR 069 and ADR 074 remain Proposed as indexed; this plan changes neither their status nor their bodies.
  **No ADR is proposed or superseded.**
- DD-887 conflicts only on its route-count clause ("It exposes exactly one extra HTTP route,
  `GET /liveness`"). DD-1058 narrowly supersedes that clause; DD-887's accepted body stays untouched and only
  its status line may change — **awaiting user confirmation (supersede DD-887)**. DD-1058 remains `Proposed`.
  The current working-tree status-line edit is already present but is not authorization to proceed; the next
  Coder must preserve the body and may inspect or correct only that line after the required confirmation.
- New record DD-1058 in 21.7 `design.md`, entering as `Status: Proposed` — **awaiting user confirmation
  (propose)**: allow additional anonymous HTTP routes beside the MCP endpoint, specifically the RFC 9728
  metadata route, and state the narrow supersession of DD-887's route-count clause alone. Its Consequences
  also carry the
  accepted normalization choice: `McpSettings.resource_url` stays Pydantic's normalized `HttpUrl` and a
  separate canonical string property preserves a root URL's trailing slash for the advertised `resource`.
  Litmus test: **No** — FastMCP and Starlette route inventory and Pydantic URL normalization are
  technology-specific, so this is a `design.md` entry, not an ADR. DD-1058 stays Proposed; the DD-887
  route-count supersession is unchanged. The repository's committed records reach DD-1057; DD-1058 is the
  proposed next number. The already-present status-line edit and untracked 21.7 design draft reference it;
  T2 must preserve DD-1058 as Proposed unless the user later requests a decision change.
- No new record is proposed for the carrier/no-fallback rule: the spec and the user's confirmed contract
  already govern it, so this plan does not invent a decision or edit an accepted record body. The selected
  overlay surface and placeholder values are environment-specific configuration, not a new architecture
  decision: replacing the stack or Helm does not change why these test/deployment values are placeholders.
  They are stated here for implementation and verification, not proposed as another record.

## Tasks

### T1 — Apply the approved spec revision

- Files: `apps/aurelius-atlas-mcp/specs/21-7-mcp-auth-discovery/spec.md` only.
- Do: Replace the Scope paragraph on the unsettled canonical URL with the confirmed contract: full absolute
  URL through `AURELIUS_ATLAS_MCP_RESOURCE_URL` (`McpSettings`, `AURELIUS_ATLAS_MCP_` prefix rule),
  required with no default; production configurability through the MCP Helm chart value `resourceUrl`,
  required with no automatic fallback (no derivation from `global.domain`); one resource identifier per
  deployment/surface (not simultaneous dedicated-host and legacy aliases); deprecated legacy `/mcp`
  supported by configuring its full URL through Helm; RFC 9728 section 3.1 metadata URL derivation from
  the configured/normalized URL (terminating slash after the host removed only when building the metadata
  URL); and no URL from request headers. State the accepted option-1 normalization: `resource_url` stays a
  required Pydantic `HttpUrl` and a separate canonical string property preserves a root URL's trailing
  slash for the advertised `resource` (the root slash is not removed; it keeps Pydantic root-URL reparsing
  from changing the advertised value). Replace the Out of scope bullet that forbids selecting the URL or
  trusting headers with: no `Host`/forwarded-header-derived URL and no two simultaneous identifiers.
  Replace the Semantics sentence leaving the legacy metadata path open with the exact metadata path/URL,
  normalization, and examples for root and `/mcp` resources (`https://mcp.example.com/` -> metadata URL
  `https://mcp.example.com/.well-known/oauth-protected-resource`; `https://app.example.com/mcp` -> metadata
  URL `https://app.example.com/.well-known/oauth-protected-resource/mcp`), plus the challenge URL derived
  from the same configured resource URL. Replace "once its open question is answered" in the Acceptance
  `test__settings.py` row with the setting and validation requirement. Add DD-1058 (Proposed) and DD-887 to
  the Records line.
- Acceptance: The spec states the required configured resource URL (no default) kept as a normalized
  `HttpUrl`, the separate canonical string property preserving the root trailing slash, the required Helm
  `resourceUrl` (no fallback), the derived metadata route, the challenge URL, and the one-identifier rule,
  with no stale open question and no slash-removal requirement for `resource`.
- Verify (Level 0): `uv run pre-commit run markdownlint --files
apps/aurelius-atlas-mcp/specs/21-7-mcp-auth-discovery/spec.md`.

### T2 — Complete DD-1058 and preserve DD-887's accepted body

- Files: inspect and, only as needed, complete `apps/aurelius-atlas-mcp/specs/21-7-mcp-auth-discovery/design.md`;
  inspect `apps/aurelius-atlas-mcp/specs/21-1-mcp-api/design.md` and change only DD-887's status line if the
  existing edit needs correction, after the supersede confirmation in Decisions.
- Do: Review the already-attempted DD-1058 rather than rewriting it blindly. Keep `Status: Proposed`,
  Increment 21.7, Date 2026-12-22, and the design-log entry skeleton. Permit additional anonymous HTTP
  routes, specifically the RFC 9728 metadata route, and state explicitly that DD-1058 supersedes ONLY
  DD-887's "exactly one extra HTTP route, `GET /liveness`" clause; DD-887's other decisions remain intact.
  In DD-1058's Consequences, record only the accepted normalization choice (`McpSettings.resource_url` stays
  Pydantic's normalized `HttpUrl`; a separate canonical string property preserves a root URL's trailing
  slash for the metadata `resource`). Do not add a carrier decision to this record. Keep DD-1058 Proposed,
  create no second DD, and do not edit DD-887's body. Preserve
  or correct only DD-887's status line to record that narrow supersession. Never append to
  `docs/architecture/conversion/design-log.md`.
- Acceptance: DD-1058 exists as Proposed with the narrow supersession and normalization note stated;
  DD-887's body matches its accepted version byte-for-byte; only DD-887's status line may differ; no record
  is marked Accepted.
- Verify (Level 0): `uv run pre-commit run markdownlint --files
apps/aurelius-atlas-mcp/specs/21-7-mcp-auth-discovery/design.md
apps/aurelius-atlas-mcp/specs/21-1-mcp-api/design.md`, `npx prettier --check
apps/aurelius-atlas-mcp/specs/21-7-mcp-auth-discovery/design.md
apps/aurelius-atlas-mcp/specs/21-1-mcp-api/design.md`, and
  `git diff -- apps/aurelius-atlas-mcp/specs/21-1-mcp-api/design.md` must show only the status-line change.

### T3 — Add the resource URL setting and RFC 9728 derivation

- Files: `apps/aurelius-atlas-mcp/aurelius_atlas_mcp/settings.py`, `globals.py`,
  `apps/aurelius-atlas-mcp/tests/test__settings.py`, `apps/aurelius-atlas-mcp/tests/conftest.py`; dev values
  in `apps/aurelius-atlas-mcp/.env` (re-encrypt `.env.enc` with `npx nx encrypt aurelius-atlas-mcp`) and
  `apps/aurelius-atlas-mcp/docker/compose.yaml`. Review the attempted changes already in these files and
  complete or correct only what T3 requires.
- Do: Add required `resource_url: HttpUrl` read from `AURELIUS_ATLAS_MCP_RESOURCE_URL` through `McpSettings`,
  with **no default**: declare it as a required `HttpUrl` field (as `auth_server_url` already is), so startup
  fails when the variable is unset. Leave Pydantic's normalization intact, including the trailing slash on a
  root URL (`https://mcp.example.com/`). At startup also reject a non-`https` URL, a missing host, and a
  fragment (RFC 9728 resource identifier). Add one separate canonical string property/helper on the settings
  that returns the public `resource` value from the normalized URL and preserves the root trailing slash;
  do not strip it, because Pydantic 2.14.4 reparses a slashless `HttpUrl` root as
  `https://host/` and reparsing must not change the advertised value. Derive the metadata URL from that
  configured/normalized URL by removing the terminating slash after the host and inserting
  `/.well-known/oauth-protected-resource` between host and path/query (RFC 9728 section 3.1) in one small
  tested helper/properties, with the constant in `globals.py`. Derive `authorization_servers` exactly as
  `KeycloakAuth.base_url` does. Do not read `Host` or forwarded headers. Add dev values: `.env` root URL
  `https://localhost:21005/`, standalone compose piece its legacy public URL
  `https://localhost:9000/mcp`. Re-encrypt `.env.enc` if `.env` changed; never commit secrets.
- Acceptance: An unset, missing, or malformed value fails loudly at startup (no default is used);
  `resource_url` stays a normalized `HttpUrl`; the canonical string property preserves the root trailing
  slash (`https://mcp.example.com/`); metadata URL derivation matches
  `https://mcp.example.com/` -> `https://mcp.example.com/.well-known/oauth-protected-resource` and
  `https://app.example.com/mcp` -> `https://app.example.com/.well-known/oauth-protected-resource/mcp`,
  with port and query cases handled per RFC 9728 section 3.1; issuer derivation matches
  `KeycloakAuth.base_url`; tests name MCP-16/MCP-41/MCP-42 as applicable.
- Verify (Level 0): `uv run pytest apps/aurelius-atlas-mcp/tests/test__settings.py`, then
  `npx nx lint aurelius-atlas-mcp` and `npx nx typecheck aurelius-atlas-mcp`.
- Standalone regression: `uv run pytest tests/test__standalone_aux_pieces.py
tests/test__standalone_host.py`; update those assertions only if T3 changes the standalone environment
  contract. Run `npx nx run-many -t helm-template helm-lint` for the affected charts after T6 as well.

### T4 — Publish the anonymous metadata route (MCP-42)

- Files: `apps/aurelius-atlas-mcp/aurelius_atlas_mcp/app.py`, `globals.py`, `tests/test__app.py`,
  `tests/conftest.py` only if a fixture needs the value.
- Do: Register an anonymous `GET` custom route at the metadata route path derived from the configured
  resource URL, following `_liveness`. Return `200`, `Content-Type: application/json`, and JSON with
  `resource` equal to the separate canonical string property (preserving the trailing slash on a root
  URL, for example `https://mcp.example.com/`) and `authorization_servers` containing the derived issuer;
  omit `scopes_supported` and `bearer_methods_supported`. Add that path to the anonymous allow-list
  `create_app` passes to `BearerGate`. Make no verifier or catalogue-upstream call. Keep `/` and `/liveness`
  unchanged; DD-1058 permits the extra anonymous route.
- Acceptance: Anonymous `GET` at the derived path answers exactly the MCP-42 document for root and `/mcp`
  configured resources, with `resource` keeping a root resource's trailing slash and the metadata URL
  keeping its RFC 9728 path/query construction; no upstream request; route inventory retains `/`,
  `/liveness`, and applicable 404 checks; liveness stays 200.
- Verify (Level 0): `uv run pytest apps/aurelius-atlas-mcp/tests/test__app.py`.

### T5 — Extend only the 401 challenge (MCP-41)

- Files: `apps/aurelius-atlas-mcp/aurelius_atlas_mcp/auth.py`, `app.py`, `tests/test__app.py`.
- Do: Pass the metadata URL derived from the configured/normalized resource URL into `BearerGate` from
  `create_app`. For a missing or invalid bearer, keep the existing 401 JSON body and emit
  `WWW-Authenticate: Bearer resource_metadata="<derived metadata URL>"`. Keep issuer-down 503 without a
  challenge. Do not change verification, claims, state keys, write roles, forwarding, or header trust.
- Acceptance: The challenge occurs before any MCP session or catalogue call; the header is exactly the URL
  derived from the configured/normalized resource URL (for a root resource,
  `https://mcp.example.com/.well-known/oauth-protected-resource`); bad token, unchanged body, no upstream
  request, issuer-down 503, and valid-token flow are proven; tests name `BearerGate.__call__` with
  MCP-02/MCP-41.
- Verify (Level 0): `uv run pytest apps/aurelius-atlas-mcp/tests/test__app.py`.

### T6 — Inspect and complete the component and umbrella carriers

- Files: inspect and complete or correct the attempted changes in `apps/aurelius-atlas-mcp/helm/values.yaml`,
  `apps/aurelius-atlas-mcp/helm/templates/_helpers.tpl`, `apps/aurelius-atlas-mcp/helm/templates/deployment.yaml`,
  `apps/aurelius-atlas-mcp/helm/templates/validate.yaml`, `apps/aurelius-atlas-mcp/helm/tests/values.test.yaml`,
  and `tests/test__charts_aux.py`. Change the umbrella carriers `helm/values.yaml`, `helm/tests/values.test.yaml`,
  `helm/environments/minikube.yaml`, `helm/environments/gke.yaml`, `helm/environments/aks.env.example`, and
  `helm/bin/deploy-aks.sh`. Update `tests/test__charts_umbrella.py` and `tests/test__charts_edge.py`, and add
  focused `tests/test__deploy_aks.py` using the existing `helm/bin/tenant.sh` fake-command test pattern to
  exercise `write_overlay`/`check_render` without a cluster. Also run `tests/test__charts_embedder.py` and
  `tests/test__tenancy_chart.py` as regression coverage because they consume the umbrella fixture; edit them
  only if their assertions need the new carrier value. Do not hand-edit `helm/Chart.yaml` or
  `helm/Chart.lock`; use the existing Helm dependency targets to refresh generated artifacts and include any
  resulting lockfile change.
- Do: Inspect the existing component guard/helper/env/test-value edits and complete or correct them within
  this task. Keep the component chart's `resourceUrl` required with no fallback and pass it unchanged to
  `AURELIUS_ATLAS_MCP_RESOURCE_URL`; retain the `validate.yaml` fail-on-empty guard. Do **not** derive
  `https://mcp.<domain>/` or `https://<domain>/mcp` in either chart and do not add a second umbrella URL key.
  Remove the attempted fixed `https://atlas.localhost/mcp` from `helm/values.yaml` and set the approved empty
  required placeholder `atlas-mcp.resourceUrl: ""`, with a comment that it is not a production default or
  fallback. Supply the exact approved placeholders, all explicitly labeled non-production values: umbrella
  test values `atlas-mcp.resourceUrl: https://mcp.atlas.test/`; minikube `atlas-mcp.resourceUrl:
https://mcp.atlas.test/`; GKE `atlas-mcp.resourceUrl: https://mcp.atlas.example.com/`. The minikube and
  GKE overlays also set `global.hosts.mcp.enabled: true` to select the dedicated root surface; the stock
  umbrella and umbrella
  test values leave that optional host at its existing default. These values name the dedicated root
  resource identifier only; do not otherwise change stock edge listeners, certificates, routes, or
  NetworkPolicy in this task. The overlays' URLs are explicit non-production placeholders, not derived
  values, and real deployments override them.
- For the GKE edge render that passes `helm/environments/gke.yaml` followed by `helm/tests/values.test.yaml`,
  pass an explicit later override `atlas-mcp.resourceUrl=https://mcp.atlas.example.com/` in that test
  invocation so Helm's later-file precedence cannot replace the GKE placeholder with the umbrella test value.
  Add a regression assertion for that exact precedence; do not silently change the GKE value or make the
  shared umbrella test values depend on a different environment.
- AKS: add `MCP_RESOURCE_URL=https://mcp.azure.aurelius-atlas.com/` as a clearly labeled placeholder in
  `helm/environments/aks.env.example`, beside `DOMAIN` and `MCP_HOST_ENABLED`, with instructions that real
  deployments replace it with their full absolute resource URL. Require it in `deploy-aks.sh` with
  `: "${MCP_RESOURCE_URL:?...}"`; never default it or derive it from `DOMAIN`. In `write_overlay`, emit
  `atlas-mcp.resourceUrl: "$MCP_RESOURCE_URL"` verbatim (quote the YAML scalar), so both `check_render` and
  `apply_release` use the same explicit value. The example sets `MCP_HOST_ENABLED=true`; tests cover that
  dedicated-root case and an explicitly supplied legacy `/mcp` override with the host disabled, without
  deriving either from `DOMAIN` or advertising both identifiers in one deployment.
- Follow CHT-02/CHT-03/CHT-04/CHT-06 and DD-290; add no credential or webapp proxy change. The only edge
  change allowed is the minikube/GKE overlays' explicit `global.hosts.mcp.enabled: true` opt-in and its
  render assertions; do not change stock listeners, certificates, routes, or NetworkPolicy. The Planner does
  not edit these carrier files; the next Coder inspects and completes or corrects the attempted changes
  within this approved scope.
- Acceptance: Component and umbrella **template renders** fail when `resourceUrl` is empty; each approved
  carrier renders its exact configured full URL into `AURELIUS_ATLAS_MCP_RESOURCE_URL`, including the
  dedicated-root overlays and the AKS dedicated/legacy cases; no render derives the URL from `global.domain`,
  `DOMAIN`, or request headers; the stock umbrella value is exactly `resourceUrl: ""` and is never a
  cross-domain fallback; the fixed `https://atlas.localhost/mcp` value is absent from the carrier defaults;
  existing no-credential, liveness, network, and upstream behavior is unchanged. Every umbrella-rendering
  suite named above is updated or proven compatible with the new required carrier value. Helm lint may warn
  on an empty required value but is not treated as a failing guard; the render/tests prove failure.
- Verify (Level 0): `uv run pytest tests/test__charts_aux.py tests/test__charts_umbrella.py
tests/test__charts_edge.py tests/test__charts_embedder.py tests/test__tenancy_chart.py
tests/test__deploy_aks.py`, `npx nx run aurelius-atlas-mcp:helm-template`,
  `npx nx run aurelius-atlas-mcp:helm-lint`, `npx nx run aurelius-atlas:helm-template`,
  `npx nx run aurelius-atlas:helm-lint`, `npx nx run aurelius-atlas:test -c ci`, and
  `bash -n helm/bin/deploy-aks.sh` (plus `shellcheck helm/bin/deploy-aks.sh` when available). Prove the
  required-value guard with `helm dep update helm && helm template atlas helm --namespace atlas -f
helm/tests/values.test.yaml --set atlas-mcp.resourceUrl= >/dev/null` failing, and repeat the empty-value
  render check for each minikube/GKE overlay. Also render each overlay alone and with its intended test
  values, asserting the exact placeholder in the MCP Deployment environment. Do not run a live AKS apply.

### T7 — Update unit, chart, and e2e assertions

- Files: `apps/aurelius-atlas-mcp/tests/test__app.py`, `apps/aurelius-atlas-mcp/tests/test__settings.py`,
  `apps/aurelius-atlas-mcp/e2e/test__aurelius_atlas_mcp_e2e.py`, `apps/aurelius-atlas-mcp/e2e/compose.mcp.yaml`,
  `tests/test__charts_aux.py`, `tests/test__charts_umbrella.py`, `tests/test__charts_edge.py`, and
  `tests/test__deploy_aks.py`; include `tests/test__standalone_aux_pieces.py` and
  `tests/test__standalone_host.py` when the T3 standalone environment value needs assertion updates. Run
  `tests/test__charts_embedder.py` and `tests/test__tenancy_chart.py` as regression coverage. Add files only
  as T3/T6 need.
- Do: Replace the bare-`Bearer` assertions with the exact
  `Bearer resource_metadata="<derived URL>"` challenge. Add the now-required
  `AURELIUS_ATLAS_MCP_RESOURCE_URL` to every settings/chart fixture that constructs `McpSettings` or renders
  the chart, including `e2e/compose.mcp.yaml` and the chart test values. Set the e2e layer's configured
  resource URL to the chain's public root surface (`https://localhost:21005/`) and assert the derived
  challenge and an anonymous metadata `GET` (MCP-42) over the wire, with `resource` equal to
  `https://localhost:21005/` (trailing slash kept) and the metadata URL equal to
  `https://localhost:21005/.well-known/oauth-protected-resource`; keep liveness, session, and tool
  assertions unchanged, and do not restart shared infrastructure (DD-223). Keep regression coverage for
  MCP-02, MCP-15/MCP-38, MCP-40, caller forwarding, and write gates. Assert that starting without the
  resource URL fails; assert the root resource trailing slash is preserved and never slash-removed; every
  new/changed test names its function and rule with `@pytest.mark.covers`.
- Acceptance: Unit and chart assertions require and match the explicit configured URL (no default, no
  fallback) and assert the normalized root trailing slash on the metadata `resource`; the required-value
  failure is proven; e2e challenge and metadata assertions pass over the image; existing behavior stays
  green except MCP-41's extended challenge.
- Verify: Level 0 `uv run pytest apps/aurelius-atlas-mcp/tests` and
  `uv run pytest tests/test__charts_aux.py tests/test__charts_umbrella.py tests/test__charts_edge.py
tests/test__charts_embedder.py tests/test__tenancy_chart.py tests/test__deploy_aks.py
tests/test__standalone_aux_pieces.py tests/test__standalone_host.py`;
  Level 2 (registered SOPS key and Docker) `npx nx e2e aurelius-atlas-mcp -c ci`.

### T8 — Update docs, roadmap, and spec map

- Files: `apps/aurelius-atlas-mcp/README.md`, `apps/aurelius-atlas-mcp/AGENTS.md`,
  `docs/architecture/conversion/spec-map.md`, `docs/architecture/conversion/index.md`, and the existing
  carrier documentation affected by T6: `helm/README.md`, `docs/architecture/deployment/index.md`,
  `docs/architecture/deployment/runbook.md`, `docs/user-guide/deployment.md`, and
  `docs/user-guide/deployment-aks.md`.
- Do: Document the metadata route, MCP-41 challenge, `AURELIUS_ATLAS_MCP_RESOURCE_URL` (full absolute URL,
  required with no default, one per deployment, kept as Pydantic's normalized `HttpUrl` with a separate
  canonical string property preserving a root trailing slash), the Helm `resourceUrl` value (required with
  no automatic fallback) and legacy `/mcp` configuration, and DD-1058. Document the umbrella
  `atlas-mcp.resourceUrl` carrier and its empty stock placeholder, the explicit values required in each
  render path, and the AKS setting in the existing Helm/deployment/runbook pages listed above. Add the
  21.7 spec-map row (`apps/aurelius-atlas-mcp`, MCP) and roadmap row in the existing table shapes. Do not
  edit the design-log archive, `java-map.md`, or `deviations.md`.
- Acceptance: Docs match the implemented contract and cite MCP-41/MCP-42 and DD-1058, including the
  trailing-slash-preserving canonical string property and the RFC 9728 metadata URL derivation.
- Verify: `npx prettier --check "docs/**/*.md" mkdocs.yaml`, `uv run zensical build --strict`, and
  `uv run pre-commit run markdownlint --files <changed Markdown files>`.

### T9 — Final verification and diff review

- Files: none; review every changed caller, test, fixture, configuration, and export.
- Do: Run the complete MCP suite, lint, and type checking; run every umbrella-rendering chart test and
  Helm render/lint for both charts, including the test values and minikube/GKE overlays. The umbrella Nx
  `helm-template` target renders test values, GKE, and minikube separately; do not replace that with one
  stacked render. Confirm `__init__.py` still exports only `McpSettings` and `create_app`, and review the
  diff for unintended auth, tool, relay, listener, certificate, route, or NetworkPolicy changes. Include
  the standalone environment regression tests affected by T3 and the focused AKS script tests.
- Acceptance: MCP-41/MCP-42 and existing regression rules have executed coverage; `AURELIUS_ATLAS_MCP_RESOURCE_URL`
  and Helm `resourceUrl` are required with no default and no fallback, and a render without `resourceUrl`
  fails; the metadata `resource` preserves a root URL's trailing slash and no test requires slash removal;
  DD-1058 is Proposed, DD-887's body is untouched, and no ADR was changed.
- Verify (Level 0): `uv run pytest apps/aurelius-atlas-mcp/tests`,
  `uv run pytest tests/test__charts_aux.py tests/test__charts_umbrella.py tests/test__charts_edge.py
tests/test__charts_embedder.py tests/test__tenancy_chart.py tests/test__deploy_aks.py
tests/test__standalone_aux_pieces.py tests/test__standalone_host.py`, `uv run pytest tests`,
  `npx nx lint aurelius-atlas-mcp`, `npx nx typecheck aurelius-atlas-mcp`,
  `npx nx run aurelius-atlas-mcp:helm-template`, `npx nx run aurelius-atlas-mcp:helm-lint`,
  `npx nx run aurelius-atlas:helm-template`, `npx nx run aurelius-atlas:helm-lint`, and
  `npx nx run aurelius-atlas:test -c ci`; run `uv run aurelius-atlas-trace check` as a local aid. Use
  `npx nx test aurelius-atlas-mcp -c ci` at Level 1 when the SOPS key is registered, and the Level 2 e2e
  command from T7 when its prerequisites are available. AKS overlay verification is the focused
  `tests/test__deploy_aks.py` command from T6; do not run a live AKS apply.

## Tests

- `tests/test__settings.py`: required `resource_url` (fails when unset — no default) as a normalized
  `HttpUrl`; `https`/host/fragment validation; the separate canonical string property preserves a root
  trailing slash (`https://mcp.example.com/`); metadata URL derivation for configured/canonical
  `https://mcp.example.com/` -> `https://mcp.example.com/.well-known/oauth-protected-resource` and
  `https://app.example.com/mcp` -> `https://app.example.com/.well-known/oauth-protected-resource/mcp`,
  with port and query cases handled per RFC 9728 section 3.1; and issuer derivation matching
  `KeycloakAuth.base_url` (MCP-16, MCP-41/MCP-42).
- `tests/test__app.py`: MCP-41 exact challenge (`resource_metadata` derived from the configured/normalized
  URL), unchanged body, no upstream, issuer-down 503, valid-token flow; MCP-42 anonymous metadata fields and
  omissions, root and `/mcp` configured paths with the root `resource` trailing slash preserved, no upstream
  call; `/`, `/liveness` (MCP-15/MCP-38), MCP-40 regressions.
- `tests/test__tools_read.py`, `tests/test__tools_write.py`: unchanged caller-forwarding, write-gate, and
  alias coverage; no production changes there.
- `tests/test__charts_aux.py`: the component's approved test value `https://mcp.atlas.test/` renders into
  `AURELIUS_ATLAS_MCP_RESOURCE_URL`; an empty `resourceUrl` fails rendering (no fallback derived from
  `global.domain`); a legacy override renders its full URL; a root `resourceUrl` retains its trailing slash
  through the env value.
- `tests/test__charts_umbrella.py`, `tests/test__charts_edge.py`, `tests/test__charts_embedder.py`, and
  `tests/test__tenancy_chart.py`: the umbrella's test values and minikube/GKE overlays render with the exact
  approved placeholders (`https://mcp.atlas.test/` for umbrella test values and minikube;
  `https://mcp.atlas.example.com/` for GKE); changing `global.domain` does not change that value; an empty
  carrier value fails the umbrella template render. Cover the GKE-overlay-then-test-values precedence case;
  assert the YAML overlays' dedicated-host opt-in and exact resource URL while retaining the stock umbrella
  default. Update or retain other assertions as T6 requires, including the MCP deployment env assertion in
  the umbrella realm/roster coverage.
- `tests/test__deploy_aks.py`: the AKS example and generated overlay carry `MCP_RESOURCE_URL` as
  `https://mcp.azure.aurelius-atlas.com/` (labeled placeholder) and pass it verbatim as
  `atlas-mcp.resourceUrl`; the fake Helm render sees that value for the dedicated-root case and for an
  explicitly supplied legacy `/mcp` override. Missing/empty `MCP_RESOURCE_URL` fails before render, and no
  domain-derived fallback is used. Every new test names its function and rule with `@pytest.mark.covers`
  where a rule applies.
- `tests/test__standalone_aux_pieces.py` and `tests/test__standalone_host.py`: retain the standalone MCP
  legacy public resource URL `https://localhost:9000/mcp` and its environment assertions; these are dev
  values, not umbrella or production placeholders.
- `e2e/test__aurelius_atlas_mcp_e2e.py`: exact challenge and anonymous metadata `GET` over the wire, using
  the e2e layer's configured root resource URL (`https://localhost:21005/`), asserting the preserved
  trailing slash and the derived metadata URL. Every new or changed test carries `covers`.

## Docs impact

`spec.md` changes in T1; DD-1058 in 21.7 `design.md` (including the normalization note) and DD-887's status
line in T2; MCP README/AGENTS surface, settings, Helm, and discovery text plus the 21.7 spec-map and
roadmap rows in T8. Document the umbrella `atlas-mcp.resourceUrl` carrier and the AKS setting in the
existing Helm/deployment/runbook pages listed in T8, without choosing any environment-specific URL there.
Docs state that `AURELIUS_ATLAS_MCP_RESOURCE_URL` and Helm `resourceUrl` are
required with no default and no fallback, that `resource_url` stays Pydantic's normalized `HttpUrl`, and
that a separate canonical string property preserves a root URL's trailing slash for the advertised
`resource`. Do not update the design-log archive, `java-map.md`, or `deviations.md`; do not supersede an
ADR. Validate changed docs with the three gates in T8.

## Out of scope

- Changing bearer verification, audiences, write/alias authorization, caller-token forwarding, or adding a
  service identity, client secret, or realm client.
- Implementing the authorization server, dynamic client registration, browser OAuth flow, scopes, DPoP, or
  metadata beyond MCP-41/MCP-42.
- Deriving advertised URLs from `Host`/forwarded headers, serving two resource identifiers simultaneously, or
  changing `/liveness`, stock listeners, certificates, Gateway routes, or NetworkPolicy. The only permitted
  edge change is the minikube/GKE overlays' explicit MCP host opt-in in T6.
- Forwarding the legacy metadata path through the webapp nginx (review item 3, deployment follow-up).
- Stripping a root resource's trailing slash from `McpSettings.resource_url` or the advertised `resource`
  value; the accepted option is to keep Pydantic's normalized `HttpUrl` and preserve the slash in the
  separate canonical string property.
- Proposing or superseding an ADR; editing an accepted record body; editing the design-log archive;
  Java parity/map/deviation work.
