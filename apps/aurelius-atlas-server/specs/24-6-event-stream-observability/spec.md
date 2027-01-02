# 24.6 Event stream observability

- **Status:** implemented
- **Pull request:** to follow
- **Records:** DD-1094 to DD-1096 (Proposed), relying on 24.5

The event stream works, but successful publications, stream connections, reconnects, and Redis health
are not visible in the observability stack. This increment adds focused telemetry without recording
entity contents, user identity, tenant identifiers in metrics, or credentials.

## Scope

| Project                        | What lands                                                   |
| ------------------------------ | ------------------------------------------------------------ |
| `apps/aurelius-atlas-server`   | Publication logs and server event metrics                    |
| `apps/aurelius-atlas-webapp`   | Browser stream telemetry through the existing meter provider |
| `infra/redis`                  | Authenticated Redis exporter and OTLP metrics puller         |
| `infra/observability`, `helm/` | OTLP collector and network-policy joins                      |
| Tests and documentation        | Rule coverage and deployment wiring                          |

Not delivered:

| Not delivered                                                                | Lands with            |
| ---------------------------------------------------------------------------- | --------------------- |
| Per-tenant or per-GUID metric labels                                         | not planned           |
| Entity contents, audit details, users, channels, or credentials in telemetry | not planned           |
| New alert rules or dashboards                                                | a follow-up increment |
| Redis tracing instrumentation                                                | not planned           |

## Semantics

| Id     | Rule                                                                |
| ------ | ------------------------------------------------------------------- |
| EVT-01 | Publication logs contain metadata only                              |
| EVT-02 | Server event metrics use fixed labels                               |
| EVT-03 | Browser stream telemetry uses the existing telemetry gate           |
| EVT-04 | Redis exporter metrics use authenticated connections                |
| EVT-05 | The puller scrapes the exporter without opening Redis to Prometheus |
| EVT-06 | Telemetry failures do not change event delivery                     |

After each successful Redis publication, the server emits one structured INFO log containing `tenant`,
`operation`, `guids_count`, and `receivers_count`. It contains no GUIDs, entity contents, user identity,
channel, URL, or password.

The server exports counters for published events, publication failures, delivered events, dropped streams,
listener failures, and listener reconnects. Metrics carry no tenant, GUID, user, channel, URL, or credential
labels.

The browser exports counters for stream connections, received events, reconnects, malformed events, and
resynchronizations through `AURELIUS_METER`. Telemetry remains disabled when the user disables telemetry or
signs out.

Redis exporter metrics are collected over authenticated Redis connections and exported to the collector over
authenticated OTLP. Metrics contain no tenant, GUID, user, channel, or credential values.

Development and cluster deployments use a metrics puller to scrape only the Redis exporter. Prometheus receives
OTLP-exported metrics and never scrapes Redis or the exporter directly.

Existing event delivery and API behavior remain unchanged. Telemetry failures do not fail entity writes or SSE
streams.

## Java origin

None: Apache Atlas leaves observability to its deployment. This increment instruments Aurelius-native SSE and
Redis pub/sub behavior from 24.5.

## Deviations

DV-224 records the Aurelius-native event telemetry and its privacy boundary. Existing Atlas REST answers are
unchanged.

## Acceptance

- `apps/aurelius-atlas-server/tests/test__aurelius_atlas_server_events.py`: EVT-01 and EVT-02 cover log fields,
  metric counters, failure handling, and label privacy.
- `apps/aurelius-atlas-webapp/src/app/realtime/realtime.service.spec.ts`: EVT-03 and EVT-06 cover connection,
  event, reconnect, malformed-event, resync, and teardown behavior.
- `tests/test__charts_redis.py`, `tests/test__charts_observability.py`, and `tests/test__charts_keycloak.py`:
  EVT-04, EVT-05, and EVT-06 cover authenticated exporter/puller wiring, OTLP collection, network-policy access,
  and telemetry independence.
- Development Prometheus query check: server and browser metrics appear after an entity write and stream
  reconnect. Redis exporter metrics appear through the authenticated OTLP puller after enabling the events profile.
- `uv run pytest apps/aurelius-atlas-server/tests tests/test__charts_redis.py
 tests/test__charts_observability.py`.
- `nx run-many --target=lint typecheck test -c ci --projects=aurelius-atlas-server,aurelius-atlas-webapp`.
