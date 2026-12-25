# Plan: 24.2 The data2model API advertises its auth metadata

Spec: `apps/aurelius-atlas-data2model/specs/24-2-data2model-auth-metadata/spec.md` · Design:
`apps/aurelius-atlas-data2model/specs/24-2-data2model-auth-metadata/design.md` · Status: draft

## Overview

Add the data2model API's RFC 9728 protected-resource metadata route, configured public-resource selection, and
`resource_metadata` bearer challenges, following the existing server and MCP discovery patterns. Keep
discovery disabled until an operator supplies public URLs; the data2model chart renders only an explicit
`resourceUrls` list and derives no address from its internal Service. DTM-13 through DTM-18 are implemented in
small, independently verifiable tasks; token verification, extraction behavior, and issuer-outage `503`
responses remain unchanged.

DD-1066 and DD-1067 are already present as **Proposed** entries in the increment's `design.md`; they must be
confirmed as proposals before implementation, but this plan does not edit them or mark them Accepted.

## Assumptions

- DD-1066 and DD-1067 remain Proposed exactly as written. The implementation follows their decisions without
  editing their bodies or changing their status.
- The new app-owned pure functions belong in `aurelius_atlas_data2model/discovery.py`, following
  `aurelius_atlas_server/discovery.py` and `aurelius_atlas_mcp/discovery.py`; the
  provider/route/composition-root layout remains governed by DD-209 and the app's `AGENTS.md`.
- The metadata route is mounted at the app's own root with `include_in_schema=False`, outside
  `build_router(auth)` and outside the `/extract` dependency. No path-form proxy route is added because this
  increment adds no public data2model proxy.
- The shared `aurelius-atlas-auth` library remains unchanged. The app uses a local `HTTPException` handler,
  delegated to FastAPI's default handler, to add the challenge only to `401` responses from the existing gated
  `/extract` route. This covers both FastAPI's missing-credential exception and `KeycloakAuth.user_info()`
  verification exceptions without reimplementing token parsing; non-`401` responses, including issuer `503`s,
  are delegated unchanged.
- `Data2ModelSettings.issuer` is the source of `authorization_servers`, matching `KeycloakAuth.base_url`:
  `<auth_server_url>/realms/<realm>`. The metadata route reads configuration and never calls the issuer.
- DTM-16 requires rejection of non-HTTPS URLs, query/fragment-bearing URLs, and duplicate hosts. The server
  settings validator is the closest complete pattern; the MCP validator covers only the HTTPS scheme and is
  not copied verbatim.
- The root chart-contract suite runs from the repository root with `uv run pytest tests/test__charts_aux.py`;
  app unit tests run offline with `uv run pytest apps/aurelius-atlas-data2model/tests` unless the registered
  SOPS key is required by the Nx test target.
- The user answered Open Question 1 by asking to pin a free port for e2e. T6 therefore pins loopback host port
  `21010` to container port `21001` only in `apps/aurelius-atlas-data2model/e2e/docker-compose.yaml`, using
  `ports: !override` to replace the shared base's ephemeral publish without changing the other chain consumers
  of `compose.data2model.yaml` (lineage-model and webapp). The matching canonical resource is
  `https://localhost:21010/`; `AURELIUS_ATLAS_DATA2MODEL_RESOURCE_URLS` is exactly
  `["https://localhost:21010/"]`, and its metadata URL is
  `https://localhost:21010/.well-known/oauth-protected-resource`. The trailing slash is intentional:
  `Data2ModelSettings.resources` stringifies the root `HttpUrl` in that canonical form, so T1/T2 and T6 use
  the same value. The container's `21001` listener, certificate, and in-network chain addressing stay
  unchanged. Port `21010` is absent from the repository's e2e configuration and was checked free on
  `127.0.0.1`; the fixed host-port ladder already assigns `21001` and `21005`–`21009`.
- The existing worktree contains unrelated modifications, including the in-progress 24.1 server work. Only
  this increment's plan file was created while preparing this plan; those other changes are not inputs to
  edit.

## Open questions

None. Open Question 1 is resolved by the user's explicit answer to pin a free loopback host port: T6 uses
`127.0.0.1:21010:21001` and the exact normalized resource URL `https://localhost:21010/`. No open question
blocks the plan.

## Decisions

- Existing records that govern this feature:
    - **ADR 046 — the catalogue keeps its public contract** (Accepted): **still holds**. The new metadata
      route and challenge are Aurelius-native additions outside the Apache Atlas REST contract; existing
      extraction behavior and statuses remain unchanged. No deviation-body edit is required by this plan
      because the increment spec explicitly says “Deviations: None.”
    - **ADR 007 — one shared identity provider** (Accepted): **still holds**. The metadata names the same
      Keycloak issuer whose tokens the existing verifier accepts; no new provider, client, or sign-in flow is
      introduced.
    - **ADR 018 — settings arrive at startup through one channel** (Accepted): **still holds**.
      `AURELIUS_ATLAS_DATA2MODEL_RESOURCE_URLS` is a prefixed environment setting parsed and validated once by
      `Data2ModelSettings`.
    - **ADR 051 — the conversion proceeds in specified increments** (Accepted): **still holds**.
      DTM-13..DTM-18 are implemented from the increment spec, with focused executed tests and decisions
      recorded with the change.
    - **ADR 055 — the lineage chain is a named data surface** (Proposed): **still holds**. Data2model remains
      an auxiliary API using the shared auth library; this increment does not create a new identity path.
    - **ADR 056 — behavior is proven by executed tests** (Accepted): **still holds**. Every new public
      function and every DTM-13..DTM-18 rule receives a focused test naming it through `@pytest.mark.covers`;
      the trace check remains a local aid, not a CI gate.
    - **ADR 057 — the system ships as Helm charts** (Accepted): **still holds**. The existing component chart
      is edited in place; no new chart or public ingress is introduced.
    - **ADR 065 — compose stacks deploy from their owning scope** (Proposed): **still holds**. Any e2e compose
      change stays in the data2model project's own e2e layer; no system-wide stack is moved or introduced.
    - **DD-197 — the auxiliary APIs share one foundation** (Proposed,
      `libs/python/aurelius-atlas-auth/specs/8-0-auxiliary-api-foundation/design.md`): **still holds**. The
      app continues to consume `aurelius-atlas-auth`; no replacement verifier is introduced.
    - **DD-200 — the 8.2 proxy app injects its upstream HTTP client** (Accepted,
      `apps/aurelius-atlas-lineage-model/specs/8-2-lineage-model-api/design.md`): **still holds in
      principle**. The existing `create_app(settings, auth=None)` test seam remains; no change to the shared
      verifier's HTTP seam is needed.
    - **DD-209 — data2model and validate-entity follow the provider/route layout** (Proposed,
      `apps/aurelius-atlas-data2model/specs/8-1-data2model-api/design.md`): **still holds**. New discovery
      logic follows the app's composition-root and route-module conventions rather than adding a parallel
      application structure.
    - **DD-223 — e2e suites never restart shared dev infrastructure** (Accepted,
      `docs/architecture/conversion/design-log.md`): **still holds**. T6 uses the existing e2e stack and
      leaves shared `infra/*` services running; it does not cycle Keycloak, Elasticsearch, or the collector.
    - **DD-674 — each service owns one compose piece, and the umbrella and its e2e layers both sit on it**
      (Proposed, `specs/17-1-infra-root/design.md`): **still holds**. T6 changes only the data2model project's
      own e2e consumer layer and uses Compose's `!override` to replace the inherited ephemeral port publish;
      the shared `compose.data2model.yaml` base and the other chain consumers (lineage-model and webapp)
      remain unchanged. The fixed host port is an e2e wiring detail, not a new compose-ownership decision.
    - **DD-509 — the validate-entity e2e stack keeps host port `21008`** (Proposed,
      `apps/aurelius-atlas-validate-entity/specs/12-7-governance-verdicts/design.md`): **still holds**. Its
      fixed-port/ladder rationale still applies: host ports are a repository-wide resource and ephemeral ports
      cannot keep a configured public URL and the suite's client in agreement. T6 follows that precedent
      without changing the record.
    - **DD-897 — fixed e2e sidecar port ladder** (Accepted,
      `apps/aurelius-atlas-mcp/specs/21-2-mcp-deployment/design.md`): **still holds for the MCP chain; no
      supersede**. The ladder records `21005`–`21008` as occupied and continues at `21009`, and the MCP app's
      random host port is unchanged. Data2model's new requirement to know its public resource URL at start-up
      makes its fixed port a separate app-specific choice proposed as DD-1072, not an edit to the MCP
      decision.
    - **DD-899 — the MCP chain uses loopback-pinned port `21009`** (Accepted,
      `apps/aurelius-atlas-mcp/specs/21-3-mcp-e2e/design.md`): **still holds**. It confirms the next ladder
      position after `21005`–`21008`; T6 takes the following unused position, `21010`, without changing that
      stack, and keeps the same loopback binding pattern.
    - **DD-290 — component charts live beside their components; helpers are chart-local** (Accepted,
      `helm/specs/10-1-chart-foundation/design.md`): **still holds**. The data2model chart receives its own
      `resourceUrls` value/helper and deployment render; no shared library chart is added.
    - **DD-294 — aux-chart CA/TLS wiring** (Accepted, `helm/specs/10-3-app-edge-charts/design.md`): **still
      holds**. The chart's existing TLS mount and settings paths are unchanged; the new env var is additive.
    - **DD-1058 — the bearer gate stays; it learns to point at the metadata** (Proposed,
      `apps/aurelius-atlas-mcp/specs/21-7-mcp-oauth-discovery/design.md`): **still holds**. The shared
      verifier remains in use; data2model adds discovery at its own boundary rather than replacing
      authentication.
    - **DD-1061 — the resource follows the address the client used, from a fixed list** (Proposed, same
      design.md): **still holds**. Resource selection uses only configured URLs, with request `Host` selecting
      among them and the first URL as fallback; no URL is constructed from an unconfigured `Host`.
    - **DD-1064 / DD-1065 — REST discovery behavior** (Proposed,
      `apps/aurelius-atlas-server/specs/24-1-server-auth-metadata/design.md`): **related pattern, not a
      governing record for data2model**. Their pure-function and route patterns are reused where they match
      DTM-13..DTM-18; data2model has no REST `realm` challenge or path-form proxy requirement.
    - **DD-1066 — data2model shares the REST discovery behavior** (existing Proposed design.md entry):
      **awaiting user confirmation (propose)**. It keeps the shared verifier and existing extraction/outage
      behavior while adding anonymous metadata and the bearer challenge. This is an existing design entry, not
      a new ADR; no body or status edit is scheduled.
    - **DD-1067 — data2model discovery stays off until a public URL is configured** (existing Proposed
      design.md entry): **awaiting user confirmation (propose)**. It requires an explicit operator list and
      forbids deriving a public URL from internal Service names. This is an existing design entry, not a new
      ADR; no body or status edit is scheduled.
- New records to write:
    - **DD-1072 — the data2model e2e stack uses a fixed loopback resource address:** pin only the data2model
      e2e consumer stack to `127.0.0.1:21010:21001`, set `AURELIUS_ATLAS_DATA2MODEL_RESOURCE_URLS` to exactly
      `["https://localhost:21010/"]`, and derive the e2e base URL and expected metadata/challenge URLs from
      that same fixed address; leave the shared base's ephemeral publish and the other chain consumers
      (lineage-model and webapp) unchanged. This records the new allocation on the existing ladder rather than
      changing an accepted decision. **Litmus test answer: no** — the concrete port and URL are
      deployment/test wiring and remain arbitrary if the implementation technology changes, while the existing
      DD-509/DD-897 ladder and DD-1067's explicit-configuration policy govern the durable decisions.
      **awaiting user confirmation (propose)**. The new entry would enter `design.md` with `Status: Proposed`;
      this plan does not write it or mark it Accepted. No ADR or supersede is proposed.
- DD-1066 and DD-1067 remain the existing Proposed entries; DD-1072 is the only additional design.md entry
  proposed for this e2e-only port allocation. No ADR or supersede is proposed. The exact metadata path,
  environment-variable name, JSON fields, header formatting, and Helm value name are design details (litmus
  answer: no). Do not edit an accepted record's body.

## Tasks

### T1 — Add and validate the resource URL setting

- Files: `apps/aurelius-atlas-data2model/aurelius_atlas_data2model/settings.py`;
  `apps/aurelius-atlas-data2model/tests/test__aurelius_atlas_data2model_settings.py`
- Do: Add `resource_urls: list[HttpUrl] = Field(default_factory=list)` using the existing
  `AURELIUS_ATLAS_DATA2MODEL_` settings prefix. Add a start-up model validator that rejects non-HTTPS URLs,
  URLs with a query or fragment, and duplicate hosts (case-insensitive host comparison), with an error naming
  `AURELIUS_ATLAS_DATA2MODEL_RESOURCE_URLS`. Add a `resources` property returning
  `tuple(str(url) for url in self.resource_urls)` in configuration order, preserving Pydantic's canonical root
  slash (`https://localhost:21010/`), and an `issuer` property returning `<auth_server_url>/realms/<realm>`.
  Follow the server settings validator and MCP settings properties, but include all DTM-16 validation rules.
- Acceptance: the default and explicit empty list produce no resources; a valid JSON list is read from the
  prefixed environment variable in order; invalid scheme, query, fragment, and duplicate-host cases raise
  `ValidationError`; `resources` preserves fallback order; `issuer` names the configured realm. Tests name
  DTM-16 and DTM-17 through `@pytest.mark.covers`.
- Verify: `uv run pytest apps/aurelius-atlas-data2model/tests/test__aurelius_atlas_data2model_settings.py`
  (level 0, offline).

### T2 — Implement pure resource selection, metadata URL, document, and challenge helpers

- Files: new `apps/aurelius-atlas-data2model/aurelius_atlas_data2model/discovery.py`; new
  `apps/aurelius-atlas-data2model/tests/test__aurelius_atlas_data2model_discovery.py`
- Do: Create app-owned pure helpers modeled on the server/MCP `discovery.py` modules: `METADATA_PATH`,
  `RESOURCE_NAME = "Aurelius Atlas data2model API"`, `resource_for(resource_urls, host)`,
  `metadata_url(resource)`, `metadata_document(resource, issuer)`, and `challenge(resource)`. Host matching
  must be case-insensitive and ignore a Host port; unknown or malformed Host values select the first
  configured URL, never a URL built from that Host. `metadata_url` inserts
  `/.well-known/oauth-protected-resource` between the configured URL's host and path. The document contains
  exactly the DTM-13 fields, with `scopes_supported = ["openid"]`, no `organization`, and
  `authorization_servers = [issuer]`. `challenge(resource)` returns
  `Bearer resource_metadata="<metadata-url>"` for a configured resource and `None` when no resource is
  configured, meaning T4 must leave the original exception headers untouched rather than synthesizing a new
  challenge.
- Acceptance: focused tests name each public function and cover DTM-13, DTM-14, DTM-15, and DTM-17: per-host
  selection and fallback, forged/malformed Host safety, root and path-bearing metadata URLs, exact document
  fields, challenge text for a configured resource, and the no-resource `None` result with route tests proving
  original headers are preserved.
- Verify: `uv run pytest apps/aurelius-atlas-data2model/tests/test__aurelius_atlas_data2model_discovery.py`
  (level 0, offline).

### T3 — Mount the anonymous root metadata route

- Files: `apps/aurelius-atlas-data2model/aurelius_atlas_data2model/app.py`, new
  `apps/aurelius-atlas-data2model/aurelius_atlas_data2model/routes/discovery.py`, and
  `apps/aurelius-atlas-data2model/aurelius_atlas_data2model/routes/__init__.py`; new
  `apps/aurelius-atlas-data2model/tests/test__aurelius_atlas_data2model_discovery_routes.py`
- Do: Add `build_discovery_router(settings)` in `routes/discovery.py`, returning an `APIRouter` with anonymous
  `GET /.well-known/oauth-protected-resource` and `include_in_schema=False`; export and mount it from
  `create_app`, outside the `/extract` router and outside `auth.require_auth`. The handler selects a resource
  with `resource_for(settings.resources, request.headers.get("host"))`; with no configured resource it answers
  `404`; otherwise it answers `200 application/json` with `metadata_document(resource, settings.issuer)`. Do
  not register a blanket `/.well-known/*` route and do not add path-form proxy handling in this increment.
- Acceptance: an anonymous request answers the exact metadata document and content type; matching and
  non-matching Host headers select the configured resource and fallback; an empty list answers `404`; the
  route does not require a bearer token and does not appear in the development OpenAPI document. The focused
  test names `build_discovery_router` and DTM-13, DTM-14, DTM-16, and DTM-17 through `@pytest.mark.covers`.
- Verify:

```bash
uv run pytest \
  apps/aurelius-atlas-data2model/tests/test__aurelius_atlas_data2model_app.py \
  apps/aurelius-atlas-data2model/tests/test__aurelius_atlas_data2model_openapi.py \
  apps/aurelius-atlas-data2model/tests/test__aurelius_atlas_data2model_discovery_routes.py
```

(level 0, offline; the last path is the new focused route test).

### T4 — Add `resource_metadata` to both bearer `401` paths

- Files: `apps/aurelius-atlas-data2model/aurelius_atlas_data2model/app.py`,
  `apps/aurelius-atlas-data2model/aurelius_atlas_data2model/routes/extract.py`;
  `apps/aurelius-atlas-data2model/tests/test__aurelius_atlas_data2model_app.py` and new
  `apps/aurelius-atlas-data2model/tests/test__aurelius_atlas_data2model_auth_challenge.py`; do not edit
  `libs/python/aurelius-atlas-auth/`
- Do: Register an app-local handler for `starlette.exceptions.HTTPException` in `create_app`, delegating to
  `fastapi.exception_handlers.http_exception_handler`. For a `401` on a route using the existing
  `auth.require_auth` gate (currently `/extract`), select the resource from the request Host. When a resource
  is configured, set `WWW-Authenticate` exactly to `Bearer resource_metadata="<url>"`, replacing FastAPI's
  default bare `Bearer` and preserving unrelated headers; when no resource is configured, delegate with the
  exception's original headers unchanged. Delegate every other status and route unchanged, especially
  issuer-outage `503` responses. This catches both the missing-credential exception raised by `HTTPBearer` and
  verification exceptions raised by `KeycloakAuth.user_info()` without changing the shared auth library or
  response bodies. With a resource, add no `scope` parameter.
- Acceptance: missing-token and invalid-token requests to `POST /extract` both answer `401` with the expected
  challenge when resources are configured; per-Host selection and fallback agree with the metadata route;
  empty configuration preserves each existing challenge/header exactly (including the invalid-token response's
  existing header behavior); an unreachable issuer still answers `503` without the new challenge; existing
  valid-token extraction tests remain green. Tests name DTM-15 and DTM-16.
- Verify:

```bash
uv run pytest \
  apps/aurelius-atlas-data2model/tests/test__aurelius_atlas_data2model_app.py \
  apps/aurelius-atlas-data2model/tests/test__aurelius_atlas_data2model_auth_challenge.py
```

(level 0, offline); run `uv run pytest libs/python/aurelius-atlas-auth/tests` only if a shared-library file is
unexpectedly changed.

### T5 — Render the chart's explicit `resourceUrls` value

- Files: `apps/aurelius-atlas-data2model/helm/values.yaml`,
  `apps/aurelius-atlas-data2model/helm/templates/_helpers.tpl`,
  `apps/aurelius-atlas-data2model/helm/templates/deployment.yaml`; `tests/test__charts_aux.py`
- Do: Add `resourceUrls: []` with a comment stating that the chart derives no public URL because it exposes no
  public host or ingress. Add a chart-local helper that returns the explicit list as JSON only when non-empty;
  do not derive from `global.domain`, the Service name, or other internal addresses. In the Deployment, render
  `AURELIUS_ATLAS_DATA2MODEL_RESOURCE_URLS` only when the helper produces a non-empty value. Follow the MCP
  chart's conditional env rendering and the data2model chart's existing DD-290 local-helper convention.
- Acceptance: the stock/test-values render contains no `AURELIUS_ATLAS_DATA2MODEL_RESOURCE_URLS`; an explicit
  list renders as the expected JSON list; domain-only values do not cause derivation; an explicit empty list
  leaves discovery disabled. New chart-contract assertions name DTM-18.
- Verify: `uv run pytest tests/test__charts_aux.py` and `npx nx run aurelius-atlas-data2model:helm-template`
  (level 0 for the chart-contract test; Helm render requires the repo's chart tooling).

### T5a — Record the e2e fixed-port decision

- Files: `apps/aurelius-atlas-data2model/specs/24-2-data2model-auth-metadata/design.md` and the `Records:`
  metadata line in `apps/aurelius-atlas-data2model/specs/24-2-data2model-auth-metadata/spec.md`
- Do: Only after the user confirms the DD-1072 proposal, add a new entry following the increment's existing DD
  skeleton (`Status`, `Increment`, `Date`, `Relates to`, then Decision/Reason/Alternatives/Consequences). Use
  `Status: Proposed`, increment `24.2`, and the decision that only the data2model e2e consumer stack pins
  `127.0.0.1:21010:21001` and configures `AURELIUS_ATLAS_DATA2MODEL_RESOURCE_URLS` as exactly
  `["https://localhost:21010/"]`; the shared base and the other chain consumers (lineage-model and webapp)
  stay unchanged. Relate it to DTM-13 through DTM-18, DD-509, DD-897, DD-1067, ADR 065, and DD-674. Update
  only the spec's `Records:` line to list DD-1072 (Proposed) alongside DD-1066 and DD-1067; do not change its
  semantics, scope, status, or acceptance text, and do not edit DD-1066, DD-1067, any accepted record, or the
  design-log archive.
- Acceptance: DD-1072 is present as a Proposed design.md entry following the increment's
  Decision/Reason/Alternatives/Consequences skeleton, with the fixed loopback mapping, exact resource JSON,
  and unchanged shared-base scope; the spec's Records metadata names DD-1066, DD-1067, and DD-1072 without any
  other spec change; DD-1066 and DD-1067 remain Proposed and unchanged. No ADR is created.
- Verify:

```bash
npx prettier --check \
  apps/aurelius-atlas-data2model/specs/24-2-data2model-auth-metadata/design.md \
  apps/aurelius-atlas-data2model/specs/24-2-data2model-auth-metadata/spec.md
```

and

```bash
uv run pre-commit run markdownlint --files \
  apps/aurelius-atlas-data2model/specs/24-2-data2model-auth-metadata/design.md \
  apps/aurelius-atlas-data2model/specs/24-2-data2model-auth-metadata/spec.md
```

(level 0, documentation only).

### T6 — Configure and prove discovery in the data2model e2e stack

- Files: `apps/aurelius-atlas-data2model/e2e/docker-compose.yaml`,
  `apps/aurelius-atlas-data2model/e2e/conftest.py`, and
  `apps/aurelius-atlas-data2model/e2e/test__aurelius_atlas_data2model_e2e.py`; do not change
  `apps/aurelius-atlas-data2model/e2e/compose.data2model.yaml` or the other chain consumers
  (`apps/aurelius-atlas-lineage-model/e2e/docker-compose.yaml` and
  `apps/aurelius-atlas-webapp/e2e/docker-compose.yaml`)
- Do: In the data2model project's own e2e consumer stack, replace the inherited ephemeral publish with the
  YAML key `ports: !override` whose sequence contains exactly the scalar `127.0.0.1:21010:21001`
  (equivalently, `ports: !override` followed by `- 127.0.0.1:21010:21001`). Set
  `AURELIUS_ATLAS_DATA2MODEL_RESOURCE_URLS: '["https://localhost:21010/"]'` exactly. Define the suite's
  constants from that same address: app/resource base `https://localhost:21010/` (which is also the `app_url`
  fixture value), metadata `https://localhost:21010/.well-known/oauth-protected-resource`, and issuer
  `https://keycloak.localhost:8443/realms/master`. Update `app_url` to start the same Compose stack and yield
  that fixed base URL after its readiness wait, rather than discovering a random mapped port. Keep container
  port `21001`, its TLS certificate, and in-network chain addressing unchanged; do not edit the shared base or
  the other chain consumers, and do not add a proxy, ingress, or random-port workaround. Add an e2e test using
  the existing CA-verified anonymous client: a missing-token `/extract` request returns `401` with
  `WWW-Authenticate: Bearer resource_metadata="https://localhost:21010/.well-known/oauth-protected-resource"`,
  and fetching `/.well-known/oauth-protected-resource` returns the document naming resource
  `https://localhost:21010/` and the dev issuer. Preserve the existing valid-token and missing-token checks.
- Acceptance: the existing valid-token extraction and missing-token tests still pass; the e2e compose renders
  only `127.0.0.1:21010:21001` for this stack; `AURELIUS_ATLAS_DATA2MODEL_RESOURCE_URLS` has the exact JSON
  value `["https://localhost:21010/"]`; the metadata route answers anonymously over HTTPS at
  `https://localhost:21010/.well-known/oauth-protected-resource`; the `401` challenge names that exact
  metadata URL and the document names `https://localhost:21010/`; no shared-base or other-consumer change,
  proxy, or ingress is introduced. Tests name DTM-13 through DTM-15 and DTM-17 where exercised.
- Verify: `docker compose -f apps/aurelius-atlas-data2model/e2e/docker-compose.yaml config --no-interpolate`
  confirms the merged app publish is host `127.0.0.1`, published port `21010`, target `21001` (level 0,
  Compose render only); then `npx nx e2e aurelius-atlas-data2model -c ci` (level 2, Docker runtime; builds the
  image and starts the required real services). The merge behavior was checked read-only during planning
  without starting the acceptance suite.

### T7 — Update increment documentation and ledger metadata

- Files: `apps/aurelius-atlas-data2model/README.md`, `apps/aurelius-atlas-data2model/AGENTS.md`,
  `docs/architecture/conversion/index.md`, `docs/architecture/conversion/java-map.md`; no content change to
  `docs/architecture/conversion/spec-map.md`, `docs/architecture/conversion/deviations.md`, or
  `docs/architecture/conversion/design-log.md`
- Do: Add the anonymous metadata endpoint and `RESOURCE_URLS` setting to the README endpoint table and AGENTS
  layout/wiring notes. Set only the 24.2 status field in `index.md` to `in review` for the implementation PR;
  add a 24.2 non-Java/Aurelius-native row to `java-map.md` following the 24.1 em-dash pattern, naming the new
  modules and the PR status. Keep the existing 24.2 row in `spec-map.md` unchanged. Do not add a deviation
  entry because the spec declares `Deviations: None`; do not edit `design-log.md` or any accepted decision
  body.
- Acceptance: README and AGENTS describe the new surface; the 24.2 roadmap and java-map entries reflect the
  implementation PR; spec-map, deviations, and design-log are unchanged. The documentation gates pass.
- Verify:

```bash
npx prettier --check "docs/**/*.md" mkdocs.yaml;
uv run zensical build --strict;
uv run pre-commit run markdownlint --files \
  apps/aurelius-atlas-data2model/README.md \
  apps/aurelius-atlas-data2model/AGENTS.md \
  docs/architecture/conversion/index.md \
  docs/architecture/conversion/java-map.md.
```

### T8 — Run focused regression, lint, type, and trace checks

- Files: none (verification only)
- Do: Run the offline acceptance commands from the spec after T1–T5, T5a, and T7: the full data2model unit
  suite, the settings/app regression pair, and the auxiliary chart contract suite. Also run
  `npx nx lint aurelius-atlas-data2model`, `npx nx typecheck aurelius-atlas-data2model`, and
  `uv run aurelius-atlas-trace check` as a local review aid. Run the e2e target as specified in T6 after the
  pinned-port configuration and DD-1072 proposal are in place. Do not run the full workspace acceptance suite
  as part of this plan.
- Acceptance: every DTM-13..DTM-18 rule is named by at least one test; existing settings, authentication,
  extraction, OpenAPI, and chart tests remain green; lint/typecheck report no new issues. The trace result is
  informational rather than a CI gate per ADR 056. The level-2 e2e result covers the exact `21010` resource,
  metadata, and challenge URLs from T6.
- Verify:

```bash
uv run pytest apps/aurelius-atlas-data2model/tests;
uv run pytest \
  apps/aurelius-atlas-data2model/tests/test__aurelius_atlas_data2model_settings.py \
  apps/aurelius-atlas-data2model/tests/test__aurelius_atlas_data2model_app.py;
uv run pytest tests/test__charts_aux.py;
npx nx lint aurelius-atlas-data2model;
npx nx typecheck aurelius-atlas-data2model;
uv run aurelius-atlas-trace check;
```

and

```bash
npx nx e2e aurelius-atlas-data2model -c ci
```

(levels 0, 1/2 as noted by the commands).

## Tests

- **Settings (offline):** `test__aurelius_atlas_data2model_settings.py` — prefixed JSON list, default empty
  list, HTTPS-only validation, query/fragment rejection, duplicate-host rejection, fallback order, and issuer
  field (DTM-16, DTM-17).
- **Pure discovery (offline):** new `test__aurelius_atlas_data2model_discovery.py` — resource selection,
  forged/malformed Host fallback, metadata URL construction, exact document fields, challenge formatting, and
  the no-override result for an empty resource list (DTM-13 through DTM-15, DTM-17).
- **Application routes/auth (offline):** `test__aurelius_atlas_data2model_app.py`, the existing OpenAPI tests,
  and focused route/challenge tests — anonymous metadata, empty-list `404`, per-Host behavior, both `401`
  paths, exact preservation of each existing empty-list header, and unchanged issuer `503` (DTM-13 through
  DTM-17).
- **Chart contracts (offline/root):** `tests/test__charts_aux.py` — explicit `resourceUrls` rendering, no
  derivation, and no stock-render env var (DTM-18).
- **E2E (Docker, level 2):** `apps/aurelius-atlas-data2model/e2e/test__aurelius_atlas_data2model_e2e.py` —
  configured HTTPS metadata and challenge behavior at resource `https://localhost:21010/` and metadata
  `https://localhost:21010/.well-known/oauth-protected-resource`, alongside existing extraction/auth checks;
  the compose publish is exactly `127.0.0.1:21010:21001`.
- Every new public function and every rule DTM-13 through DTM-18 must be named by at least one test with
  `@pytest.mark.covers(..., rules=[...])`, per ADR 056 and the conversion workflow.

## Docs impact

- This planning write changes only `plan.md`; it does not change the spec, design, ledger, or any
  accepted-record body. T5a is the separate implementation task that adds DD-1072 to the increment's
  `design.md` and updates only the spec's `Records:` metadata line, and only after the user confirms that
  proposal; the new entry enters as `Status: Proposed` and never marks the entry Accepted. Do not edit
  `docs/architecture/conversion/design-log.md`; DD-1066 and DD-1067 remain in the increment's `design.md` as
  Proposed unless the user separately directs a record change.
- T7 updates the data2model `README.md` endpoint table and `AGENTS.md` layout/wiring notes to describe the new
  anonymous metadata route and `RESOURCE_URLS` setting, using the three documentation gates from
  `docs/contributor-guide/writing-style.md`: `npx prettier --check "docs/**/*.md" mkdocs.yaml`,
  `uv run zensical build --strict`, and `uv run pre-commit run markdownlint --files <changed docs files>`. The
  spec's carrier table does not require webapp, gateway, standalone nginx, or other deployment documentation
  changes.
- T7 updates only the 24.2 roadmap status and adds the non-Java `java-map.md` row following the 24.1 pattern.
  The existing `spec-map.md` row stays unchanged, and no `deviations.md` row is added because the spec
  declares `Deviations: None`. The increment's `spec.md` and `design.md` change only through T5a's DD-1072
  entry and its `Records:` metadata update; `design-log.md` and accepted decision bodies are not rewritten. No
  new ADR is proposed by this plan.

## Out of scope

- A public ingress, webapp proxy, gateway route, standalone nginx location, or any other public exposure of
  data2model.
- Changes to token verification, audience checks, extraction behavior, request/response models, or the
  issuer-outage `503` answer.
- A new Keycloak client, realm change, RFC 8707 resource indicator, or `scope` challenge parameter.
- Path-form metadata proxy routes or a blanket `/.well-known/*` authentication bypass.
- Deriving a public resource URL from the data2model Service, internal cluster names, or umbrella domain
  globals.
- Changes to the MCP, lineage-model, validate-entity, or REST server implementations; shared
  `aurelius-atlas-auth` changes; or edits to DD-1066/DD-1067 bodies/statuses without separate user direction.
