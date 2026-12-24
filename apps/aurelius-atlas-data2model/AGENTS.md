# aurelius-atlas-data2model

The model-extraction API of the ADR 055 lineage chain (increment 8.1). This file covers
wiring specific to this app; workspace-wide rules, including the conversion workflow,
live in the root `AGENTS.md`.

## Layout

The app follows the workspace's example-app layout (DD-207/DD-208's shape,
DD-209): providers build collaborators, routes serve requests, `app.py` wires.

- `aurelius_atlas_data2model/app.py` — the composition root: `create_app(settings,
auth=None)` builds the verifier, mounts the routers and the discovery route, installs the error
  handlers (the app's own contract, kept at the root), and configures the telemetry. The error
  handlers shape the `400` body and add `resource_metadata` to gated bearer `401` answers when a
  resource URL is configured (DTM-15). `auth` is injectable for tests (DD-200's seam).
- `aurelius_atlas_data2model/globals.py` — `NAME`, `LOGGER`, the status and error-code
  constants (DTM-01, DTM-11)
- `aurelius_atlas_data2model/discovery.py` — pure RFC 9728 helpers: `METADATA_PATH`,
  `RESOURCE_NAME`, `resource_for`, `metadata_url`, `metadata_document`, and `challenge`
  (DTM-13 to DTM-15, DTM-17)
- `aurelius_atlas_data2model/providers/` — `auth.py` (`build_auth`, the shared
  `aurelius-atlas-auth` verifier mapped from the settings, DD-197) and `telemetry.py`
  (`ingest_pipeline`/`configure_telemetry` — the app-owned OTLP leg, the shared
  `aurelius-atlas-otel` lib: `otel-data2model`, DD-196/DD-197)
- `aurelius_atlas_data2model/routes/` — `extract.py` (`build_router(auth)`: the gated
  `POST /extract`, the route calling the engine and answering its bytes, DTM-01),
  `discovery.py` (`build_discovery_router(settings)`: the anonymous
  `GET /.well-known/oauth-protected-resource`, DTM-13) and `health.py` (the anonymous `/liveness`)
- `aurelius_atlas_data2model/settings.py` — `Data2ModelSettings` (`AURELIUS_ATLAS_DATA2MODEL_` prefix).
  `resource_urls` (`AURELIUS_ATLAS_DATA2MODEL_RESOURCE_URLS`) is a JSON list of `https` public URLs,
  one per host and empty by default. `resources` and `issuer` feed the discovery document (DTM-16, DTM-17).
- `aurelius_atlas_data2model/rules.py` — the request contract as pydantic models
  (`ExtractionRequest`…; DTM-11/DTM-12, DD-198: no pandas, `data` is plain row maps)
- `aurelius_atlas_data2model/types.py` — the Archimate element/relationship type tables
  (ported from `m4i-analytics` `Concepts.py` as data)
- `aurelius_atlas_data2model/extract.py` — the extraction engine: per-rule node/edge/metadata
  parse (DTM-02..DTM-05), view selection (DTM-07), the native LR/ BT layout (DTM-08, DV-68),
  the ar3 writer (DTM-09)
- `aurelius_atlas_data2model/__main__.py` — the uvicorn entry point
- `scenarios/` — parity scenarios, read from the Aurelius source (the lineage caller's
  fixed rules are the payload); run by `tests/`
- `tests/` — unit tests (rules + engine + app wiring on a fake issuer); `e2e/` — the image
- `helm/` — the `atlas-data2model` chart (its own section below)
  over HTTPS, Keycloak-minted tokens

## Rules the app keeps

The DTM rules live in
`apps/aurelius-atlas-data2model/specs/8-1-data2model-api/spec.md`; tests cite them with
`@pytest.mark.covers(..., rules=["DTM-NN"])` (ADR 056). The legacy reference is
`.scratch/aurelius` (`backend/m4i-data2model`, `libs/m4i-analytics`): cite the file in
any behaviour change — the browser contract (`{model, metadata}`, the ar3 shape) is
the webapp's parser's input.

## Wiring Checklist

- `project.json` — `serve` depends on dev Keycloak (tokens) + observability (the OTLP
  leg); `test`/`e2e`/`build`/`docker-*`/`decrypt` are inferred by `tools/plugins/python.ts`.
- Auth is the shared lib (`aurelius-atlas-auth`, DD-197): `auth.require_auth` on the
  route, audience `aurelius`. That is the webapp's client, because the lineage chain
  forwards the user's token (AUX-04). Every runnable context sets it: `.env`, the
  compose piece, and the chart. The settings default `aurelius-atlas-data2model` (the
  app's own client id) serves only the unit tests. `/extract` is read-only, so no write
  role.
- Discovery needs an explicit public URL. To enable it, set
  `AURELIUS_ATLAS_DATA2MODEL_RESOURCE_URLS` to a JSON list of the API's public `https` URLs, the
  fallback first, without a query or fragment and with one URL per host (DTM-13 to DTM-17, DD-1066,
  DD-1067). The anonymous `GET /.well-known/oauth-protected-resource` route answers `404` when the
  list is empty, and the chart renders `resourceUrls` into the setting only when an operator sets it.
  The chart derives no public URL because it exposes no public host or ingress (DTM-18). A
  path-bearing resource URL also needs an exact deployment proxy to the root metadata route.
- OTLP export is app-owned (DD-196/DD-197): `otel_*` settings, `otel-data2model` client,
  collector leg `https://localhost:4319`. Unset = no OTLP export (AUX-03, DD-210).
- Every HTTP call is visible (DD-210): `HTTPX2ClientInstrumentor` covers the httpx2
  calls the auth library makes to the issuer (token verification, JWKS fetch),
  so even the JWKS request appears as a client span in Tempo.
- `.env.enc` — dev settings (`nx encrypt aurelius-atlas-data2model` after changing `.env`);
  `OTEL_INGEST_CLIENT_SECRET` mirrors `apps/aurelius-atlas-server/.env`.
- `tls.json` — the app's certificate (`nx certgen`), used by `serve` and `e2e`.
- `Dockerfile` — installs the wheel `nx build` makes (workspace libs bundled), nonroot,
  liveness healthcheck.
- `e2e/docker-compose.yaml` — the app on the observability network (`otel-collector:4319`),
  Keycloak reached through `keycloak.localhost:host-gateway` (the loopback-pinned mint).
  It `extends` `compose.data2model.yaml` beside it, replaces the inherited ephemeral publish with
  `127.0.0.1:21010:21001`, sets `AURELIUS_ATLAS_DATA2MODEL_RESOURCE_URLS` to
  `["https://localhost:21010/"]`, and states its OTel client secret (guarded under this project's
  `.env` name) (DD-1072). The base's ephemeral publish stays for the lineage-model and webapp consumers.
- `e2e/compose.data2model.yaml` — this app's e2e service as a **base**: the chain stacks
  that run the real extraction beside their app (lineage-model's 8.2, the webapp) extend
  it. It extends this project's piece `../docker/compose.yaml` (DD-674), resets
  `network_mode` back onto its own network, and states only the e2e differences (the
  host-mapped issuer, the OTel leg, the published port). The cert mount (`../certs`)
  rebases to the piece, so the chain verifies this project's own leaf; the OTel client
  secret is deliberately not guarded in the base (each consumer names it from its own
  `.env`).
- `docker/compose.yaml` — this project's piece of the standalone stack (ADR 065,
  DD-674), included by `docker/docker-compose.yaml` at the root: the app in the proxy's
  network, its issuer `https://localhost:9000/auth/`, the realm `aurelius-atlas`, the
  audience `aurelius`. Not runnable on its own — run the umbrella.

## Helm chart

`helm/` — the `atlas-data2model` chart (CHT-02, workloads in 10.3a):
port 21001, probes, the `AURELIUS_ATLAS_DATA2MODEL_` settings env, the
Keycloak audience (`aurelius`, the webapp's client. See the auth bullet above
and `test__charts_aux.py`), the `resourceUrls` value, and the OTLP ingest identity.
`resourceUrls` renders `AURELIUS_ATLAS_DATA2MODEL_RESOURCE_URLS` only when an operator sets it.
The chart derives no public URL because it exposes no public host or ingress (DTM-18, DD-1067). Its
deployment/service/sa/pdb/certificate templates are the shipped
aux-API shape, kept as a copy per chart by design (DD-290) — no shared
library chart. The `Certificate` (CHT-27) carries SANs = the Service name +
FQDNs and its whole Secret (tls.crt/key + ca.crt) mounts at
`/etc/aurelius-atlas/tls`, which is where the AUTH_CA_FILE/OTEL_CA_FILE
config paths point (DD-294's closure — the dead caConfigMap pair is gone).
10.6 adds the ingress allow (CHT-66): 21001 from the lineage-model pods only.
Chart-contract tests: `tests/test__charts_aux.py`. Conventions:
`helm/AGENTS.md`.

```bash
npx nx run aurelius-atlas-data2model:helm-template
```

Removing the app removes `helm/` too — plus the umbrella's dependency and
values-toggle rows (`helm/AGENTS.md`).

## Removal

The app is one ADR 055 surface: remove `apps/aurelius-atlas-data2model`, its root
`pyproject.toml` entries (member, dev group, uv source), the `otel-data2model` client in
`infra/keycloak/import/master.json`, and the 8.1 roadmap/spec rows. `aurelius-atlas-auth`
and `aurelius-atlas-otel` stay — 8.2/8.3 use them.
