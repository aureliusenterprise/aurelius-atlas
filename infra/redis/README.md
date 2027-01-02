# aurelius-atlas-infra-redis

Redis pub/sub for the entity-change event streams (24.5, RT-04/RT-11). It is optional. Without a
non-empty `AURELIUS_ATLAS_SERVER_REDIS_URL`, the server keeps its existing API behavior and the event
endpoint answers `404`.

## Services

| Service        | Image                                                   | Development host port | Notes                                           |
| -------------- | ------------------------------------------------------- | --------------------- | ----------------------------------------------- |
| redis          | `dhi.io/redis:8-alpine3.23`                             | `127.0.0.1:6379`      | Password required; named `redis-data` volume    |
| redis-exporter | `dhi.io/redis-exporter:1.97.0`                          | –                     | Authenticated Redis metrics                     |
| metrics-puller | `dhi.io/opentelemetry-collector:0.164-debian13-contrib` | –                     | Scrapes exporter and exports authenticated OTLP |

The Helm chart is `helm/` (`atlas-redis`). It is off by default in the umbrella. Enable `atlas-redis.enabled`
and `atlas-server.events.enabled` to install Redis and give every server replica its connection URL;
`atlas-redis.telemetry.enabled` enables the exporter and authenticated OTLP puller. The puller scrapes only
the exporter; Prometheus receives OTLP-exported metrics and never scrapes Redis.

The development stack starts Redis with `nx run aurelius-atlas-infra-redis:up`; the server's `.env` points to
`redis://localhost:6379/0`. `infra/redis/.env` holds the generated local `REDIS_PASSWORD`, and the server's
encrypted `.env` holds the same value as `AURELIUS_ATLAS_SERVER_REDIS_PASSWORD`; both are SOPS-encrypted in
`.env.enc`. Redis keeps protected mode enabled and its port loopback-only. Re-run `nx encrypt
aurelius-atlas-infra-redis` and `nx encrypt aurelius-atlas-server` after changing either plaintext env file.

The standalone stack includes Redis behind the `events` profile. Set `REDIS_PASSWORD` and
`AURELIUS_ATLAS_SERVER_REDIS_URL=redis://redis:6379/0` in `docker/.env`; the server receives the same password
as `AURELIUS_ATLAS_SERVER_REDIS_PASSWORD`. In a checkout, the server's encrypted env can supply the matching
development password instead of setting `REDIS_PASSWORD`.

```bash
nx run aurelius-atlas-infra-redis:up
# Standalone events, from the checkout (create docker/.env from docker/.env.example first):
docker compose -f docker/docker-compose.yaml \
    --env-file apps/aurelius-atlas-server/.env --env-file infra/keycloak/.env \
    --env-file infra/elasticsearch/.env --env-file infra/redis/.env --env-file docker/.env --profile events up -d
```
