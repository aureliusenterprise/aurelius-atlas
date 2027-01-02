# 24.5 Design decisions

## Entries

### DD-1090. Entity changes reach every replica through Redis pub/sub

- **Status:** Proposed
- **Increment:** 24.5
- **Date:** 2027-01-01
- **Relates to:** RT-01 to RT-06

**Decision.** Each replica publishes committed entity changes to a tenant-scoped Redis pub/sub channel.
Every replica subscribes and forwards changes to its own SSE streams. Sticky routing is not required.

**Reason.** A client stays connected to one replica, but its write can arrive at another. A shared channel
carries the notification across replicas without session affinity.

**Alternatives.** In-memory pub/sub avoids Redis but cannot cross replicas. Sticky routing avoids Redis but
requires every API call for a user to reach the same replica and can lose notifications during failover.

**Consequences.** Deployments need a Redis service reachable by every API replica. Redis failure drops
notifications but does not reject committed writes.

### DD-1091. SSE streams use at-most-once delivery and client resynchronization

- **Status:** Proposed
- **Increment:** 24.5
- **Date:** 2027-01-01
- **Relates to:** RT-05, RT-07, RT-08

**Decision.** The event stream provides no replay or acknowledgement. Each connection has a bounded queue.
After reconnection or queue loss, the webapp resynchronizes its visible state. A committed create and update
(including a partial update) publish as `update`, so one write produces one operation-level invalidation.

**Reason.** Invalidation is idempotent and the entity API remains the source of truth. Resynchronization
recovers changes missed while disconnected without retaining a change log.

**Alternatives.** SSE replay and cursors provide delivery history but require durable ordering and retention.
Acknowledged delivery adds client and server state without changing the refresh behavior.

**Consequences.** A disconnected client can remain stale until it reconnects or explicitly refreshes.

### DD-1092. Events carry invalidations, not entity contents

- **Status:** Proposed
- **Increment:** 24.5
- **Date:** 2027-01-01
- **Relates to:** RT-02, RT-09

**Decision.** Events carry tenant scope, GUIDs and the operation. The browser evicts cached views and reads
entities through the existing authorized API. It does not refresh an entity being edited.

**Reason.** Small invalidations reduce payload size and keep entity authorization in the REST read path.
Edit protection prevents a remote update from destroying a draft.

**Alternatives.** Full entity events avoid a follow-up read but duplicate entity data and need separate
authorization on the event stream. Replacing an open editor's draft loses unsaved work.

**Consequences.** A visible entity or search can show stale data until its invalidation or resync arrives.

### DD-1093. The webapp uses ngx-sse-client with Angular HttpClient

- **Status:** Proposed
- **Increment:** 24.5
- **Date:** 2027-01-01
- **Relates to:** RT-07, RT-09

**Decision.** The realtime service uses `ngx-sse-client`. Its Angular `HttpClient` request uses the existing
bearer-token interceptor. The service publishes parsed events through signals and closes the stream on
sign-out or tenant switch.

**Reason.** `HttpClient` keeps bearer authentication in the existing interceptor chain. The package supports
the workspace's Angular version and exposes an observable that the service can cancel.

**Alternatives.** Native `EventSource` cannot attach the bearer header. A custom `fetch` stream avoids the
dependency but requires separate authentication, parsing and cancellation code.

**Consequences.** The realtime service owns reconnection, event validation and teardown. Stream heartbeats
remain comments and do not appear as application events.
