# 24.5 Entity change events over SSE

- **Status:** planned
- **Pull request:** to follow
- **Records:** DD-1090 to DD-1093 (Proposed); DV-223 (planned)

The webapp refreshes entity state after another user changes it. This increment streams small change
notifications from the REST server to the browser. It sends no entity contents and keeps every read behind
the existing authorized API.

## Scope

The server publishes entity changes through a shared Redis pub/sub channel. Each replica forwards changes
for the authenticated tenant to its own server-sent event streams. The webapp connects with `ngx-sse-client`
and invalidates or reloads only the state it displays.

| Carrier                 | What lands                                                                              |
| ----------------------- | --------------------------------------------------------------------------------------- |
| `aurelius-atlas-server` | Event publication, tenant channels, the authenticated SSE route, settings and lifecycle |
| `aurelius-atlas-webapp` | The realtime service, entity invalidation and proxy settings                            |
| `helm`, `docker/`       | The Redis service, connection settings and SSE proxy rules                              |
| Both projects' tests    | Unit and end-to-end coverage for delivery, isolation and resynchronization              |

Not delivered:

| Not delivered                                                            | Lands with            |
| ------------------------------------------------------------------------ | --------------------- |
| Entity payloads or audit details in events                               | not planned           |
| Replay, event cursors or exactly-once delivery                           | not planned           |
| Direct Elasticsearch change detection                                    | not planned           |
| Typedef, relationship membership, search, lineage and audit invalidation | a follow-up increment |
| Refresh while the editor holds changes                                   | not planned           |

## Semantics

An **entity change** is a committed create, update, soft delete, hard delete or purge through the REST API.
A **tenant channel** is the Redis channel selected from the authenticated user's tenant. The default tenant
uses the channel of the default store set.

| Id    | Rule                                                                                                                                                                                                          |
| ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| RT-01 | The server publishes one entity change event after each successful committed API write. A failed or refused write publishes none. Create and update (including partial update) collapse to `update`.          |
| RT-02 | An event carries the tenant scope, the affected GUIDs and the operation. It carries no entity body, audit detail or user identity.                                                                            |
| RT-03 | The endpoint `GET /api/aurelius/v1/events` requires the existing bearer authentication. It selects the channel from the authenticated tenant and accepts no tenant selector.                                  |
| RT-04 | Every replica subscribes to the tenant channels. A change written through one replica reaches streams held by every replica.                                                                                  |
| RT-05 | Each stream sends heartbeat comments. A full outbound queue closes or invalidates that stream without blocking other streams or API writes.                                                                   |
| RT-06 | Publishing or Redis failures do not change the API write response. The server logs the failure and drops the notification.                                                                                    |
| RT-07 | The webapp reconnects with backoff after a stream failure and closes the stream on sign-out or tenant switch.                                                                                                 |
| RT-08 | After a reconnect or dropped stream, the webapp resynchronizes its visible state. No replay or cursor is required.                                                                                            |
| RT-09 | An invalidation evicts cached views and reloads visible entity state. Relationship-seeded cards and rows re-resolve without losing their filters or pagination. It does not overwrite an entity being edited. |
| RT-10 | A direct Elasticsearch write publishes no event because it does not pass through the REST write path.                                                                                                         |
| RT-11 | With no Redis configuration, entity writes and existing API behavior remain unchanged. The event endpoint is disabled and returns `404`.                                                                      |

## Java origin

Apache Atlas 2.4.0 has no browser SSE event surface. The notification module's Kafka behavior remains out
of scope (DV-01). This increment adds an Aurelius-native invalidation surface without changing Atlas REST
answers.

## Deviations

DV-223 records the new Aurelius-native event stream and its at-most-once behavior.

## Acceptance

- Server unit tests name RT-01 to RT-06 and RT-10 through `@pytest.mark.covers`.
- Webapp unit tests name RT-07 to RT-09 and cover reconnect, sign-out, tenant switching and edit protection.
- Chart and standalone tests name RT-04 and RT-11 for Redis and proxy wiring.
- The two-replica end-to-end test publishes through one server and reads through the other.
- `uv run aurelius-atlas-trace check` reports the RT-07 to RT-09 gaps as expected. Those rules are
  TypeScript-only, and the trace check reads pytest files only; their Vitest `it()` titles name them.
- `nx run-many --target=lint typecheck test -c ci --projects=aurelius-atlas-server,aurelius-atlas-webapp`
  passes in an environment with the SOPS key. The two-replica end-to-end run needs Docker and Redis.
