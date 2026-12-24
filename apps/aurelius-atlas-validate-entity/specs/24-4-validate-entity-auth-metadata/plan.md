# Plan: 24.4 The validate-entity API advertises its auth metadata

Spec: `apps/aurelius-atlas-validate-entity/specs/24-4-validate-entity-auth-metadata/spec.md` ·
Design: `apps/aurelius-atlas-validate-entity/specs/24-4-validate-entity-auth-metadata/design.md` · Status:
approved for implementation

## Overview

Add validate-entity's anonymous RFC 9728 root metadata route, configured public-resource selection, and
`resource_metadata` on its gated `POST /` bearer `401` responses. Derive the chart resource
`https://<app host>/validate-entity`, allow `atlas-validate-entity.resourceUrls` to replace it, set the
standalone resource to `https://localhost:9000/validate-entity`, and add the same exact nginx metadata
location to the app template, chart byte-copy, standalone static config, and webapp e2e twin. VE-06 through
VE-12 receive focused `@pytest.mark.covers` tests plus regressions for the existing verdict, tenant,
OpenAPI, and failure behavior.

Canonicalize each configured resource URL once at the settings boundary. Parse it, remove every trailing `/`
character from the end of its path, and use `/` if that leaves an empty path; otherwise retain the resulting path.
Do not normalize internal path segments or the authority. Thus `https://host/validate-entity/` and
`https://host/validate-entity` both canonicalize to `https://host/validate-entity`, while `https://host`,
`https://host/`, and `https://host//` all canonicalize to `https://host/`. `resources` returns those canonical
strings in configured order. `metadata_url` parses that canonical resource and applies `parts.path.rstrip("/")`
when inserting `/.well-known/oauth-protected-resource` (idempotent after settings normalization): a root path
produces `/.well-known/oauth-protected-resource`, and `/validate-entity` produces
`/.well-known/oauth-protected-resource/validate-entity`. The document's `resource` is the canonical selected
resource identifier, not the metadata URL; the challenge derives from that same canonical value. Clients and
deployments must use that exact canonical identifier for VE-07, DD-1061, and RFC 9728 section 3.3; a different
trailing-slash form is not a separate advertised resource and must not be accepted as an exact match. This is
configuration normalization, not a request-URL rewrite. The server/data2model/MCP metadata helpers use `rstrip("/")`;
lineage-model and the other settings helpers preserve a non-root trailing slash, so sibling behavior is not uniform.
This increment follows the explicit user-selected canonicalization rule and documents those exceptions. The direct
e2e proof uses the next unused ladder port, `127.0.0.1:21012:21003`, with exact root resource
`["https://localhost:21012/"]`; that allocation is the user-confirmed DD-1074 proposal. The existing
validate-entity certificate already includes `localhost` and `127.0.0.1`, so the fixed
loopback proof needs no new SAN. DD-1074 is the user-confirmed proposal; after this latest plan version is
re-approved, T8a records it as **Proposed**; T8b/T8c then record DD-1075/DD-1076, and T8 implements the
allocation afterward.

DD-1070 and DD-1071 remain **Proposed**. Their decision bodies and statuses stay unchanged; only the three
DD-435-to-DD-445 citation corrections across the spec and their two `Relates to` lines in T0 are necessary.
T0b corrects the broader ordinary comment cleanup. No architecture decision or Accepted status is proposed.
The accepted DD-893/DD-894 citation defects are superseded only through the user-confirmed Proposed records
DD-1075 and DD-1076. After this latest plan version is re-approved, T8b and T8c append those records in
consecutive order to MCP 21.2's `design.md`;
the accepted DD-893/DD-894 decision bodies remain unchanged; only their status metadata lines are annotated
to name the supersede records.

## Assumptions

- Follow the in-worktree 24.1/24.2/24.3 discovery pattern without editing those increments: app-owned
  `discovery.py` and `routes/discovery.py`, the composition root in `app.py`, the existing injectable
  `auth`/`atlas` seams, and the chart-local helper convention (DD-209, DD-290).
- Register only the app's exact root `GET /.well-known/oauth-protected-resource`, with
  `include_in_schema=False`, outside `build_router(auth)` and outside `auth.require_auth`. The public
  `/validate-entity` path form is exposed by nginx rewriting to that root route, not by a second FastAPI
  route (DD-1071).
- Keep `libs/python/aurelius-atlas-auth/` unchanged. In `app.py`, mark the existing validation router with
  `Depends(_mark_gated)` and add a local Starlette `HTTPException` handler that delegates to FastAPI's
  default handler, replacing `WWW-Authenticate` only for a gated `401` when a resource is configured. This
  covers both FastAPI's missing-credential response and verification failures while leaving `400`, `502`,
  issuer `503`, and `200` responses unchanged.
- `ValidateEntitySettings.issuer` derives `<auth_server_url>/realms/<realm>`, matching
  `KeycloakAuth.base_url`; the metadata route reads settings and never calls the issuer.
- `resource_urls` is a JSON list parsed once with the existing prefixed settings channel. Enforce VE-09's
  HTTPS, no-query/fragment, and case-insensitive duplicate-host rules at startup. Canonicalize once at this
  boundary: remove every trailing `/` from each parsed path, then use `/` when that leaves an empty path.
  Preserve list order in `resources`; root resources retain one `/`, and non-root resources have no trailing
  slash. An empty list disables both discovery and challenge augmentation. Reject every URL containing
  userinfo (a username and/or password), following the server, data2model, and lineage-model validators and
  the majority of sibling auxiliary APIs; this settled user answer removes any conditional validator wording.
- The metadata helper follows the server/data2model/MCP `metadata_url` implementation: parse the canonical
  resource and use `parts.path.rstrip("/")` when inserting `/.well-known/oauth-protected-resource`. Empty and
  root paths produce the root well-known URL; the canonical `/validate-entity` path produces
  `/.well-known/oauth-protected-resource/validate-entity`. The document keeps the canonical selected resource
  text, including the root slash, rather than substituting the metadata URL. Lineage-model preserves a non-root
  trailing slash, so do not claim that every sibling or public OAuth helper is identical.
- The chart follows the lineage-model derivation: explicit `resourceUrls` wins; otherwise derive one URL
  from `global.hosts.app.host` or `global.domain`, read with `dig`/`default dict`, and render no environment
  variable when neither a host nor a list exists. No umbrella values edit is needed because Helm's global
  merge already supplies `global.domain` and `global.hosts.app`.
- The webapp chart already has the validate-entity upstream pair
  (`AURELIUS_ATLAS_WEBAPP_VALIDATE_ENTITY_UPSTREAM` and `_UPSTREAM_NAME`), its FQDN default, and the
  `atlas_validate_entity` zone. Reuse them; do not add placeholders or change the existing
  `/validate-entity/` location.
- The webapp e2e stack has a fixed public origin `https://localhost:18444`. Its validate-entity service
  must override any inherited standalone resource with
  `["https://localhost:18444/validate-entity"]`; its direct app e2e proof remains separate.
- The direct validate-entity e2e suite currently discovers an ephemeral host port and inherits the
  standalone resource setting. Replace only that consumer's publish with `ports: !override` and the sole
  mapping `127.0.0.1:21012:21003`, and set
  `AURELIUS_ATLAS_VALIDATE_ENTITY_RESOURCE_URLS: '["https://localhost:21012/"]'`. The suite's app/base URL is
  exactly `https://localhost:21012/`; its metadata URL is
  `https://localhost:21012/.well-known/oauth-protected-resource`, and its issuer comes from the configured
  auth server and realm. The container listener remains `21003`; the shared e2e base, certificates, and
  catalogue networking stay unchanged. This follows the direct data2model (`21010`) and lineage-model
  (`21011`) convention and is the next unused ladder position after them. Port `21012` and DD-1074 were absent
  from the tracked and in-worktree records during planning, and no listener was present on `21012`; recheck
  availability immediately before implementation. T8a records the confirmed allocation as Proposed; this
  planning revision does not write it.
- The worktree contains unrelated in-progress 24.1/24.2/24.3 changes. Implementation must preserve them;
  this planning change writes only this `plan.md`.

## Open questions

None. The user resolved both prior questions: resource URLs containing userinfo are rejected, and the DD-435
browser-proxy citation cleanup is in scope. This revision adds T8b/T8c after the prior approval, so
implementation requires re-approval of this latest plan version. The trailing-slash rule is also settled:
canonicalize each configured resource once at the settings
boundary (remove all trailing path slashes, retaining one `/` for a root resource), then use that same
canonical resource in the document and derive the metadata path with `parts.path.rstrip("/")`. The
lineage-model exception is documented in the assumptions and does not change this increment's chosen rule.

## Decisions

- Existing records that govern this feature:
    - **ADR 007 — one shared identity provider** (Accepted): **still holds**. The metadata names the same
      Keycloak issuer used by the existing verifier; no new provider or client is introduced.
    - **ADR 018 — settings arrive at startup through one channel** (Accepted): **still holds**. The new
      prefixed JSON setting is parsed and validated once by `ValidateEntitySettings`.
    - **ADR 046 — the catalogue keeps its public contract** (Accepted): **still holds**. Validate-entity is
      an Aurelius-native surface outside the Apache Atlas REST contract; existing verdict and failure answers
      stay unchanged, and the spec declares no new deviation.
    - **ADR 051 — the conversion proceeds in specified increments** (Accepted): **still holds**. VE-06..VE-12
      are implemented from this spec with focused tests and records kept in the increment's `design.md`.
    - **ADR 055 — the lineage chain is a named data surface** (Proposed): **still holds**. Validate-entity
      remains an auxiliary API using the shared auth library and deployment conventions.
    - **ADR 056 — behaviour is proven by executed tests** (Accepted): **still holds**. Every new public
      function and every VE-06..VE-12 rule gets a focused executed test naming it through
      `@pytest.mark.covers`; the trace check is a local aid, not a CI gate.
    - **ADR 057 — the system ships as Helm charts** (Accepted): **still holds**. The existing component chart
      and existing webapp chart are edited in place; no new chart or ingress is created.
    - **ADR 061 — the governance banner answers live verdicts** (Proposed): **still holds**. Token
      verification, audience checks, tenant handling, verdict assembly, and the catalogue leg are untouched.
    - **ADR 063 — each tenant is an organization** (Proposed): **still holds**. The `organization` scope is
      advertised because the existing tenant-selection code reads that claim; tenancy behavior does not change.
    - **ADR 065 — compose stacks deploy from their owning scope** (Proposed): **still holds**. Changes stay
      in the validate-entity and webapp compose pieces and their consumers.
    - **ADR 069 / ADR 074 — hostname-per-surface remains an option; one hostname with paths is the default**
      (both Proposed): **still hold**. The derived public resource uses the umbrella app host and the existing
      `/validate-entity` path; no new hostname is introduced.
    - **DD-197 — the auxiliary APIs share one foundation** (Proposed,
      `libs/python/aurelius-atlas-auth/specs/8-0-auxiliary-api-foundation/design.md`): **still holds**. The
      shared verifier remains unchanged.
    - **DD-201 / DD-209 — validate-entity's injectable verifier and provider/route layout** (Accepted /
      Proposed, `apps/aurelius-atlas-validate-entity/specs/8-3-validate-entity-api/design.md` and
      `apps/aurelius-atlas-data2model/specs/8-1-data2model-api/design.md`): **still hold**. New discovery
      code follows the existing composition-root and route-module pattern and preserves the test seams.
    - **DD-223 — e2e suites never restart shared dev infrastructure** (Accepted,
      `docs/architecture/conversion/design-log.md`): **still holds**. E2E changes use the existing stacks and
      leave shared `infra/*` services running.
    - **DD-290 / DD-294 — component charts and aux TLS wiring** (Accepted,
      `helm/specs/10-1-chart-foundation/design.md`, `helm/specs/10-3-app-edge-charts/design.md`): **still
      hold**. The chart gets its own helper/value and additive environment setting; existing TLS mounts and
      certificate names are reused.
    - **DD-384 / DD-445 — aux APIs reach the browser through their own nginx paths** (Proposed,
      `apps/aurelius-atlas-webapp/specs/7-22a-lineage-data-path/design.md` and
      `apps/aurelius-atlas-webapp/specs/7-24-dq-rules-governance-banner/design.md`): **still hold**. DD-445,
      not the unrelated DD-435 source-hash record, governs the validate-entity `/validate-entity/` browser
      proxy. The new exact metadata location reuses that upstream, TLS verification, and limiter. T0 and T0b
      correct citations only; no DD-445 body or status is changed.
    - **DD-435 — source hashes decide whether embeddings remain current** (Proposed,
      `libs/python/aurelius-atlas-core/specs/11-3-entity-vectors/design.md`): **does not govern this feature**.
      Its record, body, status, and every legitimate entity-vector citation remain untouched.
    - **DD-509 / DD-674 / DD-897 / DD-899 — e2e compose ownership and fixed-port ladder** (Proposed / Accepted,
      `apps/aurelius-atlas-validate-entity/specs/12-7-governance-verdicts/design.md`,
      `specs/17-1-infra-root/design.md`, `apps/aurelius-atlas-mcp/specs/21-2-mcp-deployment/design.md`,
      `apps/aurelius-atlas-mcp/specs/21-3-mcp-e2e/design.md`): **still hold; no supersede**. The ladder records
      `21005`–`21008`, MCP `21009`, data2model `21010` (DD-1072), and lineage-model `21011` (DD-1073). T8a
      confirms and T8 implements the next direct validate-entity position, `21012`, without editing any of
      those records. The user confirmed DD-1074; the ordered implementation sequence is T8a (record DD-1074),
      T8b (record DD-1075), T8c (record DD-1076), then T8.
    - **DD-1058 — the bearer gate stays; it learns to point at the metadata** (Proposed,
      `apps/aurelius-atlas-mcp/specs/21-7-mcp-oauth-discovery/design.md`): **still holds**. The existing gate
      remains; validate-entity adds discovery at its own boundary.
    - **DD-1061 — the resource follows the address the client used, from a fixed list** (Proposed, same
      design.md): **still holds**. Only configured URLs are selected by request host, with first-URL fallback;
      no resource URL is built from an unconfigured `Host`.
    - **DD-1064 / DD-1065, DD-1066 / DD-1067, DD-1068 / DD-1069, DD-1072 / DD-1073** (Proposed, the 24.1–24.3
      increment designs): **related patterns, not governing records for validate-entity**. Their pure-function,
      route, challenge, chart, nginx, and e2e patterns are reused only where they match VE-06..VE-12; no body
      or status is edited.
    - **DD-1070 / DD-1071 — validate-entity discovery and its `/validate-entity` prefix** (Proposed, this
      increment's `design.md`): **remain Proposed as written**. They are implemented without body/status edits
      and are not marked Accepted. T0 changes only their three `Relates to` citations, DD-435 to DD-445.
    - **DD-893 / DD-894 — MCP deployment without credentials and its webapp proxy** (Accepted,
      `apps/aurelius-atlas-mcp/specs/21-2-mcp-deployment/design.md`): **partially superseded by confirmed
      Proposed DD-1075 and DD-1076**. DD-893's no-credential decision and DD-894's surviving webapp-proxy
      decision remain valid; DD-894's dedicated-host and proxy-path clauses were already superseded by DD-960
      and DD-1057. The three wrong DD-435 citations (lines 35, 50, and 55) are historical citation errors,
      not changed technical decisions. T8b supersedes only DD-893's line-35 citation through DD-1075; T8c
      supersedes only DD-894's line-50 and line-55 citations through DD-1076. The accepted decision bodies
      are not edited; only their status metadata lines gain the new supersede annotations.
- New records to write:
    - **DD-1074 — the validate-entity e2e stack uses a fixed loopback root resource address** (design.md
      entry; **Status: Proposed**, proposal confirmed by the user). **One-line decision.** Only the
      direct validate-entity e2e consumer pins `127.0.0.1:21012:21003` and configures
      `AURELIUS_ATLAS_VALIDATE_ENTITY_RESOURCE_URLS` as exactly `["https://localhost:21012/"]`, deriving the
      suite base, metadata, and challenge expectations from that address while the shared base and webapp
      consumer remain unchanged. DD-1074 is the next unused number after DD-1073. **Litmus test answer: no** —
      the concrete port and URL are deployment/test wiring and remain arbitrary if the implementation
      technology changes; durable compose ownership, port-ladder, and resource-selection decisions remain
      governed by ADR 065, DD-674, DD-897/DD-899, and DD-1061. This is a design.md entry, not an architecture
      decision record. The user has confirmed this proposal; after re-approval of this latest plan version,
      T8a records it as Proposed, and this planning revision does not write `design.md` or mark it Accepted.
    - The metadata route, fixed configured-list selection, path-prefix choice, and challenge augmentation are
      already recorded in DD-1070/DD-1071. Exact environment names, JSON fields, helper names, header
      formatting, and nginx syntax are design details (litmus test answer: **no** — they do not remain
      meaningful if the implementation technology changes). The slash rule follows RFC 9728 section 3.1 and
      the server/data2model/MCP pattern. **Litmus test answer: no** — exact URL spelling is implementation and
      protocol data, not a durable technology-independent architectural choice; it is recorded here as a design
      detail rather than a new ADR. No ADR or accepted-record body edit is required.
- New supersede records to write (design.md entries; user-confirmed), in consecutive order after DD-1074:
    - **DD-1075 — Correct the DD-893 browser-proxy citation** (design.md entry in MCP 21.2;
      **Status: Proposed**, user confirmation given for superseding only DD-893's incorrect citation).
      **One-line decision.** DD-893's validate-entity audience/proxy comparison cites DD-445 (with AUX-04),
      not DD-435; DD-893's no-credential decision and every other clause stand. **Supersedes:** only the
      DD-893 citation at `apps/aurelius-atlas-mcp/specs/21-2-mcp-deployment/design.md` line 35, not its
      technical decision. **Litmus test answer: no** — a citation identifier is record metadata and remains
      arbitrary if the implementation technology changes; no new architectural choice is made. T8b writes it
      after T8a and before T8c, and does not mark it Accepted.
    - **DD-1076 — Correct the DD-894 proxy citations** (design.md entry in MCP 21.2;
      **Status: Proposed**, user confirmation given for superseding only DD-894's two incorrect citations).
      **One-line decision.** DD-894's auxiliary-API webapp proxy pattern cites DD-445 for validate-entity
      (and DD-384 for lineage-model), not DD-435; DD-894's surviving proxy posture and the clauses already
      superseded by DD-960/DD-1057 remain unchanged. **Supersedes:** only the two DD-894 citations at
      `apps/aurelius-atlas-mcp/specs/21-2-mcp-deployment/design.md` lines 50 and 55, not its proxy,
      streaming, TLS, rate-limit, or other decisions. **Litmus test answer: no** — the correction changes
      citation metadata, not a technology-independent architectural decision. T8c writes it immediately
      after T8b, and does not mark it Accepted.

## Tasks

### T0 — Correct the 24.4 proxy record citations

- Files: `apps/aurelius-atlas-validate-entity/specs/24-4-validate-entity-auth-metadata/spec.md`;
  `apps/aurelius-atlas-validate-entity/specs/24-4-validate-entity-auth-metadata/design.md`
- Do: Change only these three browser-proxy citations from `DD-435` to `DD-445`: the spec's **Records**
  line 6 (`DD-1058, DD-1061, and DD-435` becomes `DD-1058, DD-1061, and DD-445`), DD-1070's **Relates to**
  line 10, and DD-1071's **Relates to** line 32. DD-445 is the Proposed record titled “The browser reaches
  validate-entity as 7.22a reaches lineage-model” in
  `apps/aurelius-atlas-webapp/specs/7-24-dq-rules-governance-banner/design.md`; DD-435 is the unrelated
  entity source-hash record in `libs/python/aurelius-atlas-core/specs/11-3-entity-vectors/design.md`.
  Do not change DD-1070/DD-1071 decision bodies, dates, increments, statuses, or any other record. Do not
  edit `docs/architecture/conversion/design-log.md` or the accepted DD-893/DD-894 bodies in MCP 21.2.
- Acceptance: all three 24.4 citations name DD-445; no DD-435 citation remains in the 24.4 spec/design;
  DD-1070 and DD-1071 remain Proposed with unchanged decision bodies. The broader cleanup is T0b; the
  legitimate source-hash citations and accepted DD-893/DD-894 bodies are not edited here.
- Verify:

```bash
npx prettier --check \
  apps/aurelius-atlas-validate-entity/specs/24-4-validate-entity-auth-metadata/spec.md \
  apps/aurelius-atlas-validate-entity/specs/24-4-validate-entity-auth-metadata/design.md
```

and

```bash
uv run pre-commit run markdownlint --files \
  apps/aurelius-atlas-validate-entity/specs/24-4-validate-entity-auth-metadata/spec.md \
  apps/aurelius-atlas-validate-entity/specs/24-4-validate-entity-auth-metadata/design.md
```

(level 0, documentation only).

### T0b — Correct every ordinary validate-entity/webapp nginx proxy citation

- Files: change only `DD-435` to `DD-445` at these 16 ordinary tracked occurrences in 13 files:
    - `apps/aurelius-atlas-validate-entity/docker/compose.yaml` line 3 (1);
    - `apps/aurelius-atlas-validate-entity/helm/values.yaml` lines 4, 115, and 133 (3);
    - `apps/aurelius-atlas-validate-entity/helm/templates/networkpolicy.yaml` line 2 (1);
    - `apps/aurelius-atlas-webapp/nginx.conf.template` line 330 (1);
    - `apps/aurelius-atlas-webapp/helm/files/nginx.conf.template` line 330 (1);
    - `docker/webapp/nginx.conf` line 307 (1);
    - `apps/aurelius-atlas-webapp/e2e/config/nginx.conf` line 187 (1);
    - `apps/aurelius-atlas-webapp/e2e/docker-compose.yaml` line 129 (1);
    - `apps/aurelius-atlas-webapp/helm/values.yaml` lines 135 and 181 (2);
    - `apps/aurelius-atlas-webapp/helm/templates/deployment.yaml` line 122 (1);
    - `apps/aurelius-atlas-webapp/helm/templates/_helpers.tpl` line 107 (1);
    - `apps/aurelius-atlas-webapp/helm/templates/configmap-config.yaml` line 35 (1);
    - `apps/aurelius-atlas-mcp/helm/templates/networkpolicy.yaml` line 7 (1).
      These comments describe the 7.24/EDT-22 validate-entity browser path, so DD-445 is the correct sibling;
      DD-384 remains the lineage-model citation where already present. Apply these as citation-only edits atop
      the existing in-worktree changes; do not reset or overwrite unrelated edits. Change no proxy behavior,
      values, mounts, counts, or unrelated wording.
- Acceptance: all 16 occurrences name DD-445; the app webapp template and chart nginx copy remain byte-identical;
  a tracked-source citation scan at this stage finds `DD-435` only in the legitimate entity-vector record/citations,
  the three accepted DD-893/DD-894 citations awaiting T8b/T8c, and this plan's explanatory text. No accepted
  decision body or legitimate core citation changes. After T8c, those three historical citations remain only as
  quoted citation defects inside the new Proposed supersede records.
- Generated duplicates are enumerated for completeness but are **not manual edit targets**: root
  `.helm-rendered.yaml` line 5587 and `apps/aurelius-atlas-webapp/.helm-rendered.yaml` line 338 (current line
  numbers) contain the same webapp nginx comment. Both are gitignored derived output. Preserve their existing
  worktree state; do not hand-edit or commit them. A later normal `helm-config-scan` regeneration will pick up
  the corrected source template automatically.
- Verify (at this stage, before T8b/T8c): `git grep -n 'DD-435' -- . ':(exclude)apps/aurelius-atlas-validate-entity/specs/24-4-validate-entity-auth-metadata/plan.md'`
  returns exactly the nine legitimate entity-vector occurrences and the three accepted MCP 21.2 citations;
  after T8c, the MCP 21.2 hits are confined to the unchanged DD-893/DD-894 citation text and their new Proposed
  supersede records; `cmp apps/aurelius-atlas-webapp/nginx.conf.template apps/aurelius-atlas-webapp/helm/files/nginx.conf.template`;
  `uv run pytest tests/test__charts_aux.py tests/test__charts_webapp.py tests/test__standalone_webapp.py`
  (level 0, offline); `npx nx run aurelius-atlas-webapp:helm-template`,
  `npx nx run aurelius-atlas-validate-entity:helm-template`, and
  `npx nx run aurelius-atlas-mcp:helm-template` (Helm render/lint, no cluster and no generated-file edit).

### T1 — Add and validate the public resource setting

- Files: `apps/aurelius-atlas-validate-entity/aurelius_atlas_validate_entity/settings.py`;
  `apps/aurelius-atlas-validate-entity/tests/test__aurelius_atlas_validate_entity_settings.py`
- Do: Add `resource_urls: list[HttpUrl] = Field(default_factory=list)` under the existing
  `AURELIUS_ATLAS_VALIDATE_ENTITY_` prefix. Follow the data2model/lineage-model `_https_resources` validator:
  reject non-HTTPS URLs, queries, fragments (including empty delimiters), and case-insensitive duplicate
  hosts with an error naming `AURELIUS_ATLAS_VALIDATE_ENTITY_RESOURCE_URLS`. Canonicalize once here: remove
  every trailing `/` from each parsed path and use `/` when that leaves an empty path. Preserve list order in
  `resources`; root resources retain one `/`, and non-root resources have no trailing slash. Add `issuer` as
  `<auth_server_url with trailing slash removed>/realms/<auth_realm>`. Do not change existing auth, catalogue,
  TLS, or telemetry settings. Do not add a second slash normalization in the route; T2 derives the metadata
  path from that canonical resource. Reject userinfo in both its forms — `parts.username is not None` or
  `parts.password is not None` — as well as non-HTTPS URLs, queries/fragments (including empty delimiters),
  and case-insensitive duplicate hosts, with an error naming
  `AURELIUS_ATLAS_VALIDATE_ENTITY_RESOURCE_URLS`. This is the user's explicit majority-sibling rule; MCP's
  narrower validator is not copied as an exception.
- Acceptance: default/empty input yields no resources; a valid prefixed JSON list round-trips in order with
  canonical root and non-root text; `https://host/validate-entity/` canonicalizes to
  `https://host/validate-entity`, host-only/root inputs canonicalize to `https://host/`, and repeated trailing
  slashes are removed; invalid schemes, username-only/password-only userinfo, query/fragment, and duplicate
  hosts raise `ValidationError`; `issuer` names the configured realm. Tests name VE-09 and VE-10 through
  `@pytest.mark.covers`, including both userinfo forms.
- Verify: `uv run pytest apps/aurelius-atlas-validate-entity/tests/test__aurelius_atlas_validate_entity_settings.py`
  (level 0, offline).

### T2 — Implement pure discovery helpers and their focused tests

- Files: new `apps/aurelius-atlas-validate-entity/aurelius_atlas_validate_entity/discovery.py`; new
  `apps/aurelius-atlas-validate-entity/tests/test__aurelius_atlas_validate_entity_discovery.py`
- Do: Mirror the app-local discovery modules without changing the shared auth library:
    - `METADATA_PATH = "/.well-known/oauth-protected-resource"` and
      `RESOURCE_NAME = "Aurelius Atlas validate-entity API"`;
    - robust Host parsing and `resource_for(resource_urls, host)`, matching configured host case-insensitively
      with or without a port and returning the first configured URL for absent, unknown, or malformed hosts;
    - `metadata_url(resource)`, following the server/data2model/MCP implementation: parse the canonical
      resource and remove all trailing `/` characters from its path before inserting the well-known path. Empty
      path and `/` both produce `/.well-known/oauth-protected-resource`; the canonical `/validate-entity` path
      produces `/.well-known/oauth-protected-resource/validate-entity`. Settings canonicalization means a configured
      `/validate-entity/` is normalized before this helper is called. Use that same canonical selected resource
      text in `metadata_document`, never replace it with the metadata URL; this distinction is required by VE-07
      and RFC 9728 section 3.3. Record the lineage-model exception explicitly in the test rationale rather than
      claiming all siblings behave identically; the non-root canonicalization follows the
      server/data2model/MCP rule selected by the user's decision (1);
    - `metadata_document(resource, issuer)` with exactly `resource`, `authorization_servers: [issuer]`,
      `scopes_supported: ["openid", "organization"]`, `bearer_methods_supported: ["header"]`, and the specified
      `resource_name`;
    - `challenge(resource)` returning exactly `Bearer resource_metadata="<metadata-url>"`, or `None` when no
      resource is configured, with no `scope` parameter.
- Acceptance: focused tests name each public function and VE-06..VE-10: per-host selection/fallback and
  forged/malformed Host safety; metadata URL derivation for root, non-root, and repeated trailing slashes;
  the document retains the canonical selected resource while the challenge uses the derived metadata URL; exact
  document fields including `organization` and the issuer; and the no-resource `None` result.
- Verify: `uv run pytest apps/aurelius-atlas-validate-entity/tests/test__aurelius_atlas_validate_entity_discovery.py`
  (level 0, offline).

### T3 — Mount the anonymous root metadata route

- Files: `apps/aurelius-atlas-validate-entity/aurelius_atlas_validate_entity/app.py`; new
  `apps/aurelius-atlas-validate-entity/aurelius_atlas_validate_entity/routes/discovery.py`; update
  `apps/aurelius-atlas-validate-entity/aurelius_atlas_validate_entity/routes/__init__.py`; new
  `apps/aurelius-atlas-validate-entity/tests/test__aurelius_atlas_validate_entity_discovery_routes.py`
- Do: Add `build_discovery_router(settings)` with one anonymous
  `GET /.well-known/oauth-protected-resource`, `include_in_schema=False`, exported through `routes/__init__.py`
  and mounted by `create_app` outside the validation and health routers. Select the resource from
  `settings.resources` and the request `Host`; return `404` for an empty list, otherwise `200 application/json`
  with the document and `settings.issuer`. Do not register a blanket well-known route or a path-form FastAPI
  route.
- Acceptance: anonymous matching and fallback Hosts return the exact document; an empty list returns `404`;
  no token or issuer call is required; the development OpenAPI document does not contain the route. Tests name
  `build_discovery_router` and VE-06, VE-07, VE-09, VE-10 through `@pytest.mark.covers`.
- Verify:

```bash
uv run pytest \
  apps/aurelius-atlas-validate-entity/tests/test__aurelius_atlas_validate_entity_app.py \
  apps/aurelius-atlas-validate-entity/tests/test__aurelius_atlas_validate_entity_openapi.py \
  apps/aurelius-atlas-validate-entity/tests/test__aurelius_atlas_validate_entity_discovery_routes.py
```

(level 0, offline).

### T4 — Add `resource_metadata` only to gated bearer `401` responses

- Files: `apps/aurelius-atlas-validate-entity/aurelius_atlas_validate_entity/app.py`; update
  `apps/aurelius-atlas-validate-entity/tests/test__aurelius_atlas_validate_entity_app.py`; new
  `apps/aurelius-atlas-validate-entity/tests/test__aurelius_atlas_validate_entity_auth_challenge.py`
- Do: Mount `build_router(verifier)` with `dependencies=[Depends(_mark_gated)]`, leaving `routes/validate.py`
  and `providers/auth.py` unchanged. Add a local `HTTPException` handler delegating to FastAPI's default;
  only a `401` marked gated selects the request-host resource and replaces `WWW-Authenticate` when the
  challenge helper returns a value. Delegate all other statuses/routes and preserve unrelated headers and
  empty-list behavior exactly. Do not edit `libs/python/aurelius-atlas-auth/`.
- Acceptance: missing and invalid tokens on `POST /` both carry the expected challenge when configured;
  Host selection agrees with the metadata route; empty configuration preserves the original missing-token
  `Bearer` header and invalid-token header absence; a non-gated `401`, issuer `503`, draft `400`, catalogue
  `502`, valid `200`, and tenant verdict behavior remain unchanged. Tests name VE-08 and VE-09.
- Verify:

```bash
uv run pytest \
  apps/aurelius-atlas-validate-entity/tests/test__aurelius_atlas_validate_entity_app.py \
  apps/aurelius-atlas-validate-entity/tests/test__aurelius_atlas_validate_entity_tenancy.py \
  apps/aurelius-atlas-validate-entity/tests/test__aurelius_atlas_validate_entity_auth_challenge.py
```

(level 0, offline).

### T5 — Render the validate-entity chart's derived or explicit resource URLs

- Files: `apps/aurelius-atlas-validate-entity/helm/values.yaml`;
  `apps/aurelius-atlas-validate-entity/helm/templates/_helpers.tpl`;
  `apps/aurelius-atlas-validate-entity/helm/templates/deployment.yaml`;
  `apps/aurelius-atlas-validate-entity/helm/tests/values.test.yaml` only if a new render input is needed;
  `tests/test__charts_aux.py`
- Do: Add `resourceUrls: []` with the VE-11/DD-1071 derivation comment. Add an
  `atlas-validate-entity.resourceUrls` helper following the lineage-model pattern: a non-empty explicit list
  wins; the shipped empty list is the unset sentinel and derives `https://<app host>/validate-entity` from
  `global.hosts.app.host` or `global.domain`, using `dig`/`default dict` for a standalone chart without
  `global.hosts`; render nothing without a host/list. In the Deployment, conditionally render
  `AURELIUS_ATLAS_VALIDATE_ENTITY_RESOURCE_URLS` as JSON only for a non-empty result. Do not change the
  umbrella values or any other chart.
- Acceptance: test values and an explicitly empty list render `["https://atlas.test/validate-entity"]`; an
  explicit app host renders that host; a non-empty explicit list replaces derivation; no domain/host and no
  list renders no variable; a standalone render without `global.hosts` does not fail. New assertions name
  VE-11 through `@pytest.mark.covers`.
- Verify: `uv run pytest tests/test__charts_aux.py` and
  `npx nx run aurelius-atlas-validate-entity:helm-template` (level 0 for the contract test; Helm tooling for
  the render).

### T6 — Add the exact validate-entity metadata location to all nginx copies

- Files: `apps/aurelius-atlas-webapp/nginx.conf.template`;
  `apps/aurelius-atlas-webapp/helm/files/nginx.conf.template`;
  `docker/webapp/nginx.conf`;
  `apps/aurelius-atlas-webapp/e2e/config/nginx.conf`;
  `tests/test__charts_webapp.py`; `tests/test__standalone_webapp.py`
- Do: Add exact-match
  `location = /.well-known/oauth-protected-resource/validate-entity` beside the existing
  `/validate-entity/` location in the three shipped copies, plus the webapp e2e test twin. Reuse
  `$validate_entity_upstream` and the existing
  `AURELIUS_ATLAS_WEBAPP_VALIDATE_ENTITY_UPSTREAM` / `_UPSTREAM_NAME` placeholders in the template/chart
  copies, and `https://proxy:21003` / `aurelius-atlas-validate-entity` in the standalone copy; in the e2e twin
  use `aurelius-atlas-validate-entity` and port `21003`. Rewrite `^` to
  `/.well-known/oauth-protected-resource` with `break`, proxy with `proxy_pass`, forward
  `proxy_set_header Host $host`, and copy the `/validate-entity/` location's HTTP headers and TLS directives:
  `proxy_ssl_server_name on`, `proxy_ssl_verify on`, the same trusted CA, and the same upstream `proxy_ssl_name`.
  Apply `limit_req zone=atlas_validate_entity burst=100 nodelay`; reuse the existing zone and do not change
  any other well-known or API location. Keep the chart file a byte-copy of the app template.
- Acceptance: every copy contains exactly one new location with the root rewrite, public Host forwarding,
  the same upstream certificate verification, and the `atlas_validate_entity` limit; the app template and
  chart copy remain byte-identical; no other `/.well-known` path changes. In the shipped template/chart copies,
  update the existing total well-known-location count from `3` to `4`; in the standalone static copy, update
  that total from `3` to `4` and its trusted-CA count from `8` to `9`. The webapp e2e twin has its own existing
  counts; add the new location and CA assertion there without changing unrelated counts. Preserve unrelated
  per-increment counts and add the new per-path assertions. New tests name VE-12 through `@pytest.mark.covers`
  and include the e2e twin.
- Verify: `uv run pytest tests/test__charts_webapp.py tests/test__standalone_webapp.py` (level 0, offline).

### T7 — Configure the standalone public URL and its contract tests

- Files: `apps/aurelius-atlas-validate-entity/docker/compose.yaml`;
  `tests/test__standalone_aux_pieces.py`; `tests/test__standalone_host.py`;
  `tests/test__standalone_webapp.py` (static-location assertions from T6)
- Do: Add to the standalone validate-entity service environment:
  `AURELIUS_ATLAS_VALIDATE_ENTITY_RESOURCE_URLS: '["https://localhost:9000/validate-entity"]'`, with a comment
  naming VE-11 and the webapp path. Add focused assertions for the exact value and static metadata location;
  extend the localhost-surface assertion to include the new public URL. Do not change the service's network,
  issuer, catalogue leg, certificates, or e2e base `compose.validate-entity.yaml`.
- Acceptance: the standalone piece carries exactly
  `["https://localhost:9000/validate-entity"]`; the standalone nginx has the VE-12 location; existing standalone
  posture and host assertions still pass. Tests name VE-11 and VE-12.
- Verify:

```bash
uv run pytest \
  tests/test__standalone_webapp.py \
  tests/test__standalone_aux_pieces.py \
  tests/test__standalone_host.py
```

(level 0, offline; uses Compose rendering without a daemon).

### T8a — Record the confirmed fixed direct-e2e allocation as Proposed DD-1074

- Files: `apps/aurelius-atlas-validate-entity/specs/24-4-validate-entity-auth-metadata/design.md`;
  only the `Records:` metadata line in `apps/aurelius-atlas-validate-entity/specs/24-4-validate-entity-auth-metadata/spec.md`
- Do: **After re-approval of this latest plan version and the user's confirmation of DD-1074**, append
  one entry using the increment's existing
  DD skeleton (`Status`, `Increment`, `Date`, `Relates to`, then Decision/Reason/Alternatives/Consequences).
  Use `Status: Proposed`, increment `24.4`, and state that only the direct validate-entity e2e consumer pins
  `127.0.0.1:21012:21003` and sets `AURELIUS_ATLAS_VALIDATE_ENTITY_RESOURCE_URLS` to exactly
  `["https://localhost:21012/"]`; the shared base and webapp consumer remain unchanged. Relate it to VE-06
  through VE-10, DD-509, DD-674, DD-897, DD-899, DD-1061, DD-1072, DD-1073, and ADR 065. Update only the
  spec's `Records:` line to include `DD-1074 (Proposed)` alongside DD-1070 and DD-1071 while preserving
  T0's DD-445 correction; do not change the spec's semantics, scope, status, or acceptance text. Do not edit
  DD-1070, DD-1071, any accepted record, MCP 21.2 `design.md`, or `design-log.md`. T8b and T8c follow this task
  in that order; T8 does not start before all three record-writing tasks.
- Acceptance: DD-1074 exists as a Proposed design.md entry with the fixed loopback mapping, exact root
  resource JSON, unchanged shared-base scope, and the webapp consumer's distinct `18444/validate-entity`
  override; the spec's Records metadata names DD-1070, DD-1071, DD-1074, and the T0-corrected DD-445 reliance
  without any other spec change. DD-1070 and DD-1071 remain Proposed with unchanged decision bodies and statuses;
  only T0's citation metadata differs. No ADR is created and no record is marked Accepted.
- Verify:

```bash
npx prettier --check \
  apps/aurelius-atlas-validate-entity/specs/24-4-validate-entity-auth-metadata/design.md \
  apps/aurelius-atlas-validate-entity/specs/24-4-validate-entity-auth-metadata/spec.md
```

and

```bash
uv run pre-commit run markdownlint --files \
  apps/aurelius-atlas-validate-entity/specs/24-4-validate-entity-auth-metadata/design.md \
  apps/aurelius-atlas-validate-entity/specs/24-4-validate-entity-auth-metadata/spec.md
```

(level 0, documentation only).

### T8b — Record confirmed Proposed DD-1075 for the DD-893 citation

- Files: `apps/aurelius-atlas-mcp/specs/21-2-mcp-deployment/design.md` only
- Do: **After re-approval of this latest plan version and completion of T8a**, append `## DD-1075 — Correct
the DD-893 browser-proxy citation` after DD-897, using MCP 21.2's heading/metadata style and the
  Decision/Reason/Alternatives/Consequences skeleton. Use `Status: Proposed`, increment `21.2`, the actual
  writing date, and these exact relations: `MCP-18, MCP-22, MCP-23, DV-208, ADR 072, DD-890, DD-196, CHT-109,
DD-893, DD-445, AUX-04`. The **Supersedes** field must say: only DD-893's incorrect DD-435 citation in the
  validate-entity audience/proxy comparison at line 35; DD-893's no-credential decision and every other clause
  stand. **Decision:** that comparison cites DD-445 (with AUX-04), not DD-435. **Reason:** DD-435 is the
  unrelated entity source-hash record, while DD-445 governs the validate-entity browser path.
  **Alternatives:** editing the accepted DD-893 body is prohibited; a broad supersession would unnecessarily
  change valid no-credential decisions. **Consequences:** readers use DD-1075 for the corrected citation, with
  no deployment or authentication behavior change. Confirm DD-1075 is still the next unused number before
  appending; do not renumber it. In the existing DD-893 record, change only its **Status** metadata line to
  retain `accepted` and add that the line-35 DD-435 citation is superseded by DD-1075 (Proposed), while the
  no-credential decision stands. Do not edit DD-893's body, its line-35 citation, its `Relates to` line,
  DD-894, any other record, or `design-log.md`.
- Acceptance: DD-1075 is present as a Proposed entry with the exact line-35-only supersede relation,
  DD-445/AUX-04 decision, reason, alternatives, and consequences; DD-1074 remains Proposed in the 24.4 design.
  DD-893 remains accepted, with only its status line annotated; its body and line-35 text are byte-for-byte
  unchanged. DD-894 and all other records are unchanged, and no record is marked Accepted by this task.
- Verify:

```bash
npx prettier --check apps/aurelius-atlas-mcp/specs/21-2-mcp-deployment/design.md
uv run pre-commit run markdownlint --files apps/aurelius-atlas-mcp/specs/21-2-mcp-deployment/design.md
git diff --check -- apps/aurelius-atlas-mcp/specs/21-2-mcp-deployment/design.md
```

(level 0, documentation only).

### T8c — Record confirmed Proposed DD-1076 for the DD-894 citations

- Files: `apps/aurelius-atlas-mcp/specs/21-2-mcp-deployment/design.md` only
- Do: **Immediately after T8b**, append `## DD-1076 — Correct the DD-894 proxy citations` directly after
  DD-1075, using the same MCP 21.2 heading/metadata and Decision/Reason/Alternatives/Consequences skeleton.
  Use `Status: Proposed`, increment `21.2`, the actual writing date, and these exact relations: `MCP-19,
CHT-30, DD-142, DD-270, ADR 069, R6 (ADR 072), DD-894, DD-384, DD-445, DD-960, DD-1057`. The **Supersedes**
  field must say: only DD-894's two incorrect DD-435 proxy citations at line 50 (its `Relates to` metadata)
  and line 55 (the proxy-pattern sentence); DD-894's surviving proxy posture and the DD-960/DD-1057
  supersessions stand. **Decision:** the auxiliary-API webapp proxy pattern cites DD-445 for validate-entity
  and DD-384 for lineage-model, not DD-435, in those two citations. **Reason:** DD-435 is the unrelated entity
  source-hash record; DD-445 and DD-384 are the respective browser-path records. **Alternatives:** editing the
  accepted DD-894 body is prohibited, and superseding its valid streaming, TLS, rate-limit, or proxy decisions
  would exceed the confirmed correction. **Consequences:** readers use DD-1076 for the corrected citations; no
  proxy behavior changes. Confirm DD-1076 is still the next unused number after DD-1075 before appending; do
  not renumber it. In the existing DD-894 record, change only its existing multiline **Status** metadata to
  retain `accepted`, the DD-960 and DD-1057 supersessions, and the standing proxy posture, and add that the
  two line-50/line-55 DD-435 citations are superseded by DD-1076 (Proposed). Do not edit DD-894's body, its
  line-50 `Relates to` text, its line-55 citation, DD-893, DD-1075, any other record, or `design-log.md`.
- Acceptance: DD-1076 immediately follows DD-1075 and is Proposed, with the exact line-50-and-line-55-only
  supersede relation, DD-445/DD-384 decision, reason, alternatives, and consequences. DD-1074 and DD-1075
  remain Proposed. DD-894 remains accepted with its prior DD-960/DD-1057 status annotations preserved and only
  the DD-1076 status annotation added; its body and both original citation locations are byte-for-byte
  unchanged. No accepted decision body is edited and no new record is marked Accepted.
- Verify:

```bash
npx prettier --check apps/aurelius-atlas-mcp/specs/21-2-mcp-deployment/design.md
uv run pre-commit run markdownlint --files apps/aurelius-atlas-mcp/specs/21-2-mcp-deployment/design.md
git diff --check -- apps/aurelius-atlas-mcp/specs/21-2-mcp-deployment/design.md
```

(level 0, documentation only).

### T8 — Configure and prove discovery in the direct validate-entity e2e stack

- Files: `apps/aurelius-atlas-validate-entity/e2e/docker-compose.yaml`;
  `apps/aurelius-atlas-validate-entity/e2e/conftest.py`;
  `apps/aurelius-atlas-validate-entity/e2e/test__aurelius_atlas_validate_entity_e2e.py`
- Do: **After T8a–T8c have recorded DD-1074, DD-1075, and DD-1076 as Proposed in that order**, follow the direct
  data2model/lineage-model consumer pattern. Replace the
  inherited ephemeral publish with `ports: !override` whose sole scalar is `127.0.0.1:21012:21003`, and set
  `AURELIUS_ATLAS_VALIDATE_ENTITY_RESOURCE_URLS: '["https://localhost:21012/"]'` exactly. Define the suite's
  app/resource base as `https://localhost:21012/`, metadata as
  `https://localhost:21012/.well-known/oauth-protected-resource`, and derive the issuer from the configured
  auth server and realm. Yield that fixed base URL after Compose readiness rather than discovering an
  ephemeral mapped port. Keep container port `21003`, certificates, catalogue networking, and the shared base
  unchanged; do not edit `compose.validate-entity.yaml` or the webapp consumer. Add CA-verified anonymous
  metadata and missing/invalid-token `401` checks while preserving every existing verdict, tenant, liveness,
  chain, and trace test. Do not add a proxy or path-form FastAPI route to this direct stack.
- Acceptance: the merged Compose render has only `127.0.0.1:21012:21003` for the app publish and the exact
  resource `["https://localhost:21012/"]`; anonymous HTTPS metadata returns resource
  `https://localhost:21012/`, the configured dev issuer, and the specified scopes/name; both bearer failure
  paths name `https://localhost:21012/.well-known/oauth-protected-resource`; existing e2e verdict checks remain
  green. Tests name VE-06 through VE-10 where exercised.
- Verify (level 0 render, then level 2): `docker compose -f apps/aurelius-atlas-validate-entity/e2e/docker-compose.yaml
config --no-interpolate`, then `npx nx e2e aurelius-atlas-validate-entity -c ci`. The spec names the target
  without `-c ci`, while the repository requires `ci` for test tasks and this target defines that
  configuration.

### T9 — Configure and prove discovery through the webapp e2e proxy

- Files: `apps/aurelius-atlas-webapp/e2e/docker-compose.yaml`;
  `apps/aurelius-atlas-webapp/e2e/config/nginx.conf` (location from T6);
  new `apps/aurelius-atlas-webapp/e2e/test__aurelius_atlas_webapp_validate_entity.py`
- Do: In the webapp e2e stack's `aurelius-atlas-validate-entity` service, override the inherited standalone
  key with `AURELIUS_ATLAS_VALIDATE_ENTITY_RESOURCE_URLS:
'["https://localhost:18444/validate-entity"]'`; keep `ports: !reset null` and all existing audience/leg
  settings. Add focused Playwright request tests through `root_url`: anonymous
  `/.well-known/oauth-protected-resource/validate-entity` returns the exact document with resource
  `https://localhost:18444/validate-entity` and `KEYCLOAK_ISSUER`; an anonymous `POST /validate-entity/`
  with a valid draft body such as `{"typeName":"m4i_dataset","attributes":{}}` reaches the auth gate before verdict
  assembly and returns the app's `401` with
  `Bearer resource_metadata="https://localhost:18444/.well-known/oauth-protected-resource/validate-entity"`.
  Preserve existing browser, governance-banner, lineage, and chain tests and do not alter the direct e2e stack.
- Acceptance: the webapp service has no host publish and the exact `18444/validate-entity` override; the
  metadata path answers anonymously through nginx; the proxied `401` names the matching metadata URL; existing
  tests remain green. Tests name VE-06..VE-10 and VE-12 through `@pytest.mark.covers` where exercised.
- Verify (level 0 Compose render): `docker compose -f apps/aurelius-atlas-webapp/e2e/docker-compose.yaml
config --no-interpolate`; then the repository's level-2 target `npx nx e2e aurelius-atlas-webapp` (this
  target has no `ci` configuration).

### T10 — Update increment documentation and ledger metadata

- Files: `apps/aurelius-atlas-validate-entity/README.md`;
  `apps/aurelius-atlas-validate-entity/AGENTS.md`;
  `apps/aurelius-atlas-webapp/README.md`; `docker/README.md`;
  `docs/architecture/conversion/index.md`; `docs/architecture/conversion/java-map.md`
- Do: Add the anonymous root metadata endpoint and `RESOURCE_URLS` setting to the validate-entity README
  endpoint table and the new modules to its AGENTS layout/wiring notes. Mention the exact webapp metadata
  location in the webapp README deployment notes and the standalone public URL in `docker/README.md` where the
  proxy paths are described. Change only the 24.4 status in `index.md` for the implementation PR and add a
  24.4 Aurelius-native row to `java-map.md`, following the 24.1–24.3 pattern and naming
  `aurelius_atlas_validate_entity.discovery`, `routes.discovery`, `settings`, and `app`. Keep the existing
  `spec-map.md` row; add no `deviations.md` entry because the spec declares `Deviations: None`; do not edit
  `design-log.md` or any accepted record. T0/T0b, not this documentation task, own every DD-435-to-DD-445
  citation correction, including the broader ordinary chart/nginx/compose comments; preserve all unrelated
  in-worktree edits.
- Acceptance: the new surface and setting are documented; only the 24.4 roadmap status and java-map row change;
  spec-map and deviations remain unchanged; no accepted decision body is edited. T0/T0b own every citation
  correction, including the 16 ordinary chart/nginx/compose comments. T8b/T8c separately write confirmed Proposed
  DD-1075/DD-1076 and annotate only DD-893/DD-894 status metadata; no accepted decision body or legitimate
  source-hash citation is rewritten here. Documentation gates pass.
- Verify:

```bash
npx prettier --check "docs/**/*.md" mkdocs.yaml
uv run zensical build --strict
uv run pre-commit run markdownlint --files \
  apps/aurelius-atlas-validate-entity/README.md \
  apps/aurelius-atlas-validate-entity/AGENTS.md \
  apps/aurelius-atlas-webapp/README.md \
  docker/README.md \
  docs/architecture/conversion/index.md \
  docs/architecture/conversion/java-map.md
```

### T11 — Run the full focused regression, lint, type, and trace checks

- Files: none (verification only)
- Do: Run the spec's exact acceptance commands after T0/T0b, T1–T7, and T9/T10, plus the relevant lint/type commands.
  Include the direct e2e command from T8 only after T8a–T8c have recorded DD-1074/DD-1075/DD-1076 in order; run
  the webapp e2e target from T9 for the proxy proof. Re-run the T8b/T8c Prettier, markdownlint, and diff checks
  before the documentation gates in T10. Do not run the whole workspace acceptance suite as part of this increment.
- Acceptance: VE-06..VE-12 each have focused executed tests; existing verdict, tenant, settings, OpenAPI,
  failure, chart, and standalone tests remain green; lint/typecheck report no new issues; trace gaps are
  reviewed locally rather than treated as a CI gate.
- Verify:

```bash
uv run pytest apps/aurelius-atlas-validate-entity/tests
uv run pytest \
  apps/aurelius-atlas-validate-entity/tests/test__aurelius_atlas_validate_entity_app.py \
  apps/aurelius-atlas-validate-entity/tests/test__aurelius_atlas_validate_entity_settings.py
uv run pytest \
  tests/test__charts_aux.py \
  tests/test__charts_webapp.py \
  tests/test__standalone_webapp.py
uv run pytest tests/test__standalone_aux_pieces.py tests/test__standalone_host.py
npx nx lint aurelius-atlas-validate-entity
npx nx typecheck aurelius-atlas-validate-entity
npx nx lint aurelius-atlas-webapp
uv run aurelius-atlas-trace check
```

(level 0 for the listed offline checks; level 1 with `npx nx test aurelius-atlas-validate-entity -c ci`
when the registered SOPS key is available; level 2 for T8/T9 e2e).

## Tests

- **Settings (offline):** `test__aurelius_atlas_validate_entity_settings.py` — prefixed JSON list, empty
  default, HTTPS/query/fragment/duplicate-host validation, fallback order, and issuer (VE-09, VE-10); userinfo
  cases reject both username-only and password-only userinfo, and root/non-root URL text cases pin the
  settings contract.
- **Pure discovery (offline):** new `test__aurelius_atlas_validate_entity_discovery.py` — Host selection and
  fallback, malformed-Host safety, root and non-root trailing-slash metadata derivation, exact document
  including `organization`, issuer, and challenge/no-resource behavior (VE-06 through VE-10); the slash cases
  record the chosen rule and the lineage-model exception.
- **Application routes/auth (offline):** new discovery-route and auth-challenge tests plus the existing app,
  tenancy, and OpenAPI tests — anonymous metadata, empty-list `404`, both `401` paths, unchanged empty-list
  headers, and unchanged `400`/`502`/`503`/`200` behavior (VE-06 through VE-10).
- **Chart contracts (offline/root):** `tests/test__charts_aux.py` — derived app-host URL, explicit override,
  and no-domain/no-list absence (VE-11).
- **Webapp and standalone contracts (offline/root):** `tests/test__charts_webapp.py`,
  `tests/test__standalone_webapp.py`, `tests/test__standalone_aux_pieces.py`, and
  `tests/test__standalone_host.py` — the exact location in every nginx copy, byte-copy preservation, rewrite,
  Host forwarding, TLS verification, rate limit, and standalone resource (VE-11, VE-12).
- **Direct e2e (level 2, after T8a–T8c record DD-1074/DD-1075/DD-1076 as Proposed in order):** the
  validate-entity e2e suite at
  `127.0.0.1:21012:21003`
  with exact resource `["https://localhost:21012/"]`, configured HTTPS metadata, and matching
  missing/invalid-token challenges without changing existing verdict checks.
- **Webapp proxy e2e (level 2):** new validate-entity webapp e2e tests — anonymous metadata and matching `401`
  through the fixed `18444` origin (VE-06 through VE-10 and VE-12).
- Every new public function and every VE-06..VE-12 rule is named by at least one test through
  `@pytest.mark.covers`, per ADR 056.

## Docs impact

- `apps/aurelius-atlas-validate-entity/README.md` and `AGENTS.md` — document the metadata endpoint, setting,
  and new modules.
- `apps/aurelius-atlas-webapp/README.md` and `docker/README.md` — document the exact metadata proxy location
  and standalone public resource.
- `docs/architecture/conversion/index.md` — update only the 24.4 status.
- `docs/architecture/conversion/java-map.md` — add the 24.4 Aurelius-native row.
- `docs/architecture/conversion/spec-map.md` — no change; its 24.4 row already exists.
- `docs/architecture/conversion/deviations.md` — no change; the spec explicitly declares no deviations.
- `docs/architecture/conversion/design-log.md` — read-only; no edit.
- `apps/aurelius-atlas-mcp/specs/21-2-mcp-deployment/design.md` — T8b appends user-confirmed Proposed DD-1075,
  superseding only DD-893's line-35 citation; T8c then appends user-confirmed Proposed DD-1076, superseding only
  DD-894's line-50 and line-55 citations. Only DD-893/DD-894 status metadata lines are annotated; their decision
  bodies and original citations remain unchanged. DD-1074, DD-1075, and DD-1076 are all `Status: Proposed`.
- T0 corrects the three 24.4 citations; T0b corrects the 16 ordinary tracked chart/nginx/compose citations.
  DD-1070 and DD-1071 remain Proposed with unchanged decision bodies and statuses. No ADR is created and no
  record is marked Accepted. T8a writes confirmed DD-1074 as Proposed after re-approval of this latest plan
  version; T8b/T8c then write the confirmed DD-1075/DD-1076 supersede records in consecutive order.
- The legitimate DD-435 source-hash record and its eight other DD-435 occurrences in
  `libs/python/aurelius-atlas-core/` (nine total including the record heading) remain untouched;
  `docs/architecture/conversion/design-log.md` is read-only. Ignored `.helm-rendered.yaml` files may be
  refreshed by later normal Helm scan targets; this plan neither hand-edits nor commits them.

## Out of scope

- Changes to token verification, audience checks, tenant handling, verdict assembly, the catalogue leg, or
  circuit breakers.
- A new Keycloak client, realm change, RFC 8707 resource indicators, or a `scope` challenge parameter.
- Metadata for the embedder or any other `/.well-known` path.
- A path-form FastAPI metadata route or a blanket well-known authentication bypass; nginx alone exposes the
  public `/validate-entity` path form.
- Changes to the REST server, data2model, lineage-model, MCP, or their in-progress 24.1–24.3 implementations
  outside the shared webapp and standalone carriers named by this increment.
- Editing DD-1070/DD-1071 bodies/statuses, any accepted ADR/DD decision body, or the design-log archive.
- Implementing the direct e2e fixed port/resource before T8a–T8c record DD-1074/DD-1075/DD-1076 in that order;
  T8a/T8b/T8c are the recording tasks and T8 is the implementation task. No design.md edit is made by this
  planning revision.
- Editing the accepted DD-893/DD-894 decision bodies or their original line-35/line-50/line-55 citations.
  T8b/T8c change only their status metadata lines to name the new Proposed supersede records; DD-1075/DD-1076
  enter as Proposed and are never marked Accepted by this plan.
