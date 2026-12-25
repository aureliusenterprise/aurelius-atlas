# aurelius-atlas-lineage-model

The lineage-graph API of the ADR 055 lineage chain (increment 8.2). This file covers
wiring specific to this app; workspace-wide rules, including the conversion workflow,
live in the root `AGENTS.md`.

## Layout

The structure follows the FastAPI example app (DD-207): providers build
collaborators, routes serve, `app.py` composes.

- `aurelius_atlas_lineage_model/app.py` — the composition root:
  `create_app(settings, auth=None, atlas=None, d2m=None)` builds the verifier,
  the upstream clients and their breakers, mounts the routers and the discovery
  route, wires the upstream-error/400 handlers (LM-05/LM-07, DV-72..DV-80, LM-12's
  open-circuit 502 — the mapping is the app's own contract, kept at the root) and
  the telemetry. Its `HTTPException` handler adds `resource_metadata` to a `401`
  from the gated lineage router when a resource URL is configured (LM-18, 24.3).
  The `auth`/`atlas`/`d2m` arguments are injectable for tests (DD-200); the
  lifespan closes the httpx2 pools the app built (DD-205).
- `aurelius_atlas_lineage_model/providers/` — the factories: `auth.py` (the
  shared `aurelius-atlas-auth` verifier, DD-197), `upstreams.py` (the httpx2
  pools, the per-upstream breakers with the `is_upstream_fact` exclude, the
  clients — LM-11/LM-13), `telemetry.py` (the native OTel providers + the
  OTLP ingest leg, the shared `aurelius-atlas-otel` lib: `otel-lineage-model`,
  DD-196/DD-197/DD-210; the FastAPI + httpx2 instrumentors stitch the chain —
  the caller's `traceparent` rides the upstream calls, DD-210).
- `aurelius_atlas_lineage_model/routes/` — `lineage.py` (`build_router(auth)`:
  the gated `GET /` composes the use case — fetch → flatten → extract → answer
  verbatim (LM-01), each upstream call behind its `pybreaker` breaker via the
  `calling()` seam (8.5, DD-206), failures mapped to `UpstreamError`;
  LM-01/LM-08), `discovery.py` (`build_discovery_router(settings)`: the anonymous
  `GET /.well-known/oauth-protected-resource`, LM-16), `health.py` (the anonymous
  liveness, LM-09).
- `aurelius_atlas_lineage_model/globals.py` / `errors.py` — the name, logger
  and wire constants; `UpstreamError` and the Atlas-shaped `atlas_error` body.
- `aurelius_atlas_lineage_model/discovery.py` — the pure RFC 9728 helpers:
  `METADATA_PATH`, `RESOURCE_NAME`, `resource_for`, `metadata_url`,
  `metadata_document` and `challenge` (LM-16 to LM-20, 24.3, DD-1068).
- `aurelius_atlas_lineage_model/settings.py` — `LineageModelSettings`
  (`AURELIUS_ATLAS_LINEAGE_MODEL_` prefix; `atlas_base_url`/`data2model_url` required, LM-10;
  `breaker_fail_max`/`breaker_reset_timeout`, LM-15 — the auth library's issuer-breaker shape).
  `resource_urls` (`AURELIUS_ATLAS_LINEAGE_MODEL_RESOURCE_URLS`) is a JSON list of
  the API's public `https` URLs, one per host and empty by default. `resources` and
  `issuer` feed the discovery document (LM-19, LM-20).
- `aurelius_atlas_lineage_model/lineage.py` — the 12-column flattener
  (`flatten_relations`, LM-02/LM-03), the legacy `LINEAGE_RULES` document
  verbatim (LM-04); re-exports the `api/atlas/v2/lineage` contract models (the
  client lib's, 8.4) and `UpstreamError` so their import paths stay
- `aurelius_atlas_lineage_model/__main__.py` — the uvicorn entry point (port 21002)
- `scenarios/` — the parity scenario, read from the Aurelius source; `scenarios/fixtures/`
  are generated (scratch tool, not CI) and committed: `graph.lineage.json` (the canned
  Atlas answer), `graph.extract.json` (the 8.1 engine's bytes for the same rows). The
  graph is the 8.1 scenario's rows inverted: a dataset → process → dataset lineage.
- `tests/` — unit tests, one file per module (ADR 056 names every public
- `helm/` — the `atlas-lineage-model` chart (its own section below)
  function): the flattener, the chain, the providers, the routes, the app
  wiring and breakers — all on a fake issuer and a recording fake upstream
  (`tests/fake_upstream.py`); `e2e/` — the chain: this image + the real
  data2model container + a canned-file fixture Atlas (DD-200), Keycloak-minted tokens

## Rules the app keeps

The LM rules live in
`apps/aurelius-atlas-lineage-model/specs/8-2-lineage-model-api/spec.md`; the circuit-breaker
rules (LM-11..LM-15) in
`apps/aurelius-atlas-lineage-model/specs/8-5-lineage-model-circuit-breakers/spec.md`; the discovery
rules (LM-16..LM-22) in
`apps/aurelius-atlas-lineage-model/specs/24-3-lineage-model-auth-metadata/spec.md`; tests cite
them with `@pytest.mark.covers(..., rules=["LM-NN"])` (ADR 056). The legacy reference is
`.scratch/aurelius` (`backend/m4i-lineage-model/m4i_lineage_model/lineage_model.py`):
cite the file in any behaviour change — the 12 column names (`m4i_*_process`, LM-03)
and the `LINEAGE_RULES` ids (LM-04) are the webapp lineage screen's parser's input.

## Wiring Checklist

- `project.json` — `serve` depends on dev Keycloak (tokens) + observability (the OTLP
  leg); `test`/`build`/`docker-*`/`decrypt` are inferred by `tools/plugins/python.ts`.
  The `e2e` target overrides `dependsOn` to add the **data2model** project's `certgen`
    - `docker-build` (its container runs in this suite).
- Auth is the shared lib (`aurelius-atlas-auth`, DD-197): `auth.require_auth` +
  `auth.require_bearer` on the route — the caller's **raw** token is forwarded to both
  upstreams (LM-04). Audience `aurelius` (the webapp's client id, AUX-04): the chain
  forwards browser tokens, so this app verifies them for that audience (LM-08, DV-74).
- Discovery needs an explicit public URL (24.3, LM-16 to LM-22, DD-1068, DD-1069). Set
  `AURELIUS_ATLAS_LINEAGE_MODEL_RESOURCE_URLS` to a JSON list of the API's public `https`
  URLs, the fallback first, without a query or fragment and with one URL per host. The
  anonymous `GET /.well-known/oauth-protected-resource` route answers `404` when the list
  is empty, and the gated lineage `401` challenge then stays unchanged. The public resource
  carries the webapp's `/lineage-model` prefix, so its metadata address is
  `/.well-known/oauth-protected-resource/lineage-model`. The webapp's nginx rewrites that
  path to the app root; the app registers no path-form route (LM-22). The chart derives
  `https://<app host>/lineage-model` from the umbrella's globals, and its `resourceUrls`
  value replaces the derived list (LM-21).
- The upstreams are settings, never hosts (DV-69): `atlas_base_url` (the server's
  lineage feed, 5.1) and `data2model_url` (the 8.1 app).
- Each upstream is guarded by its own `pybreaker` breaker (8.5, LM-11..LM-14, DV-77,
  DD-206): the documented `with breaker.calling():` seam at each call site, the callable
  `exclude` predicate (4xx is a fact, not an outage — the auth library's AUX-02 shape),
  one breaker per integration point. The breakers live in the app, not the client
  libraries (DD-205 keeps the libs transport-only). pybreaker's `call_async` is
  tornado-only — do not use it.
- OTLP export is app-owned (DD-196/DD-197): `otel_*` settings, `otel-lineage-model`
  client, collector leg `https://localhost:4319`. Unset = no OTLP export (AUX-03, DD-210).
- The chain is one trace (DD-210): `HTTPX2ClientInstrumentor` carries the caller's W3C
  `traceparent` on the Atlas fetch and the `/extract` call (LM-04), so browser →
  lineage-model → data2model share a trace id in Tempo. The e2e stitch probe reads
  that trace back from Tempo (published loopback :3200, CIA-03).
- `.env.enc` — dev settings (`nx encrypt aurelius-atlas-lineage-model` after changing
  `.env`); `OTEL_CLIENT_SECRET` mirrors the server's `OTEL_INGEST_CLIENT_SECRET` (DD-196).
- `tls.json` — the app's certificate (`nx certgen`), used by `serve` and `e2e`. The SANs
  cover the compose service names, so the in-network TLS calls verify (e2e).
- `Dockerfile` — installs the wheel `nx build` makes (workspace libs bundled), nonroot,
  liveness healthcheck.
- `e2e/docker-compose.yaml` — the 8.2 chain (DD-200): this app, the **real** data2model,
  and a fixture Atlas (`python -m http.server` over `e2e/fixtures/`, where
  `api/atlas/v2/lineage/<guid>` is the canned graph, named for the fixed UUID guid the
  scenario fixtures carry (DV-78, DD-308)); the collector on the observability network,
  Keycloak through `keycloak.localhost:host-gateway`. This app's service `extends` the
  piece `../docker/compose.yaml` (DD-674), resets `network_mode` back onto its own
  network, and states only the e2e differences (the host-mapped issuer, the in-network
  data2model and Atlas fixture addresses, the OTel leg, the fixed publish). It replaces the
  inherited ephemeral publish with `127.0.0.1:21011:21002` and sets
  `AURELIUS_ATLAS_LINEAGE_MODEL_RESOURCE_URLS` to `["https://localhost:21011/"]` (DD-1073).
  The shared base keeps its ephemeral publish for the webapp consumer. The
  data2model service `extends` the owner's e2e base
  (`../aurelius-atlas-data2model/e2e/compose.data2model.yaml`) and states its
  default-network ride, its export cadence, and the OTel secret under this project's
  `.env` name; the base's cert mount rebases to the owner's `certs/` (this project's
  `tls.json` copy of the data2model leaf is no longer mounted).
- `docker/compose.yaml` — this project's piece of the standalone stack (ADR 065,
  DD-674), included by `docker/docker-compose.yaml` at the root: the app in the proxy's
  network, its issuer `https://localhost:9000/auth/`, the realm `aurelius-atlas`, the
  audience pair of the chart (DD-385), and the public resource
  `https://localhost:9000/lineage-model` (LM-21). Not runnable on its own — run the umbrella.

## Helm chart

`helm/` — the `atlas-lineage-model` chart (CHT-02, workloads in 10.3a):
port 21002, probes, the `AURELIUS_ATLAS_LINEAGE_MODEL_` settings env, the
Keycloak audience (`aurelius-atlas-lineage-model`), the `resourceUrls` value,
and the OTLP ingest identity. `resourceUrls` renders
`AURELIUS_ATLAS_LINEAGE_MODEL_RESOURCE_URLS` when it is set or derived. Empty
derives `https://<app host>/lineage-model` from the umbrella's globals, and an
explicit list replaces the derived value. Without a domain or an explicit host,
and without a list, nothing renders and the app serves no metadata (LM-21,
DD-1069). Its deployment/service/sa/pdb/certificate templates are the shipped
aux-API shape, kept as a copy per chart by design (DD-290) — no shared
library chart. The `Certificate` (CHT-27) carries SANs = the Service name +
FQDNs and its whole Secret (tls.crt/key + ca.crt) mounts at
`/etc/aurelius-atlas/tls` (DD-294's closure). The two upstream URLs
(CHT-28) — `ATLAS_BASE_URL`/`DATA2MODEL_URL`, both required by settings with
no defaults — are joins to the co-deployed Services (`atlas.service`/
`data2model.service` values override the name-rule join). Chart-contract
tests: `tests/test__charts_aux.py`. Conventions: `helm/AGENTS.md`.

```bash
npx nx run aurelius-atlas-lineage-model:helm-template
```

Removing the app removes `helm/` too — plus the umbrella's dependency and
values-toggle rows (`helm/AGENTS.md`).

## Removal

The app is one ADR 055 surface: remove `apps/aurelius-atlas-lineage-model`, its root
`pyproject.toml` entries (member, dev group, uv source), the `otel-lineage-model` client
in `infra/keycloak/import/master.json`, and the 8.2 roadmap/spec rows. `aurelius-atlas-auth`
and `aurelius-atlas-otel` stay — 8.3 uses them; `aurelius-atlas-data2model` stays (8.1).
