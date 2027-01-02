# aurelius-atlas-infra-redis

Optional Redis pub/sub for entity-change events (24.5). This file covers wiring
specific to this slice; workspace-wide rules live in the root `AGENTS.md`.

## Layout

- `docker-compose.yaml` — the `redis` service, started automatically for development and behind the standalone
  `events` profile, with the `redis-data` named volume, a loopback-only development port, protected mode and a
  required password. The `redis-exporter` and `metrics-puller` collect authenticated Redis metrics
  and export OTLP to observability; Prometheus never scrapes Redis. The healthcheck uses
  `REDISCLI_AUTH`; `.env` holds generated local defaults and `.env.enc` is the committed encrypted form.
- `config/metrics-puller.yaml` — the puller scrapes only `redis-exporter:9121` and exports authenticated OTLP.
- `helm/` — the `atlas-redis` chart, following the component-chart conventions in the root and `helm/AGENTS.md`:
  committed image digests, generated/preserved `<release>-redis` Secret (key `password`), optional credential
  overrides, exporter/puller workloads, and ingress-only network policies. Redis admits server and exporter pods;
  Prometheus never receives direct Redis access.
- `project.json` — the Nx project identity; chart targets are inferred by the workspace plugin

## Commands

```bash
nx run aurelius-atlas-infra-redis:up
# Standalone only (from the checkout; create docker/.env from docker/.env.example first):
docker compose -f docker/docker-compose.yaml \
    --env-file apps/aurelius-atlas-server/.env --env-file infra/keycloak/.env \
    --env-file infra/elasticsearch/.env --env-file docker/.env --profile events up -d
```

## Removal

Removing this slice also removes its umbrella dependency and values toggle, the standalone include
and `events` profile, the server's Redis settings and event route, and the webapp realtime and proxy
wiring. No shared infra service is restarted by the event tests.
