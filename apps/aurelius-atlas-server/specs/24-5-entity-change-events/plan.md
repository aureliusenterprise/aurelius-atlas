# Plan: 24.5 Entity change events over SSE

Spec: `apps/aurelius-atlas-server/specs/24-5-entity-change-events/spec.md` · Design:
`apps/aurelius-atlas-server/specs/24-5-entity-change-events/design.md` · Status: draft

## Overview

Committed entity writes through the REST API publish small invalidation events to a tenant-scoped Redis
pub/sub channel; every server replica subscribes and forwards them to authenticated, tenant-selected SSE
streams at `GET /api/aurelius/v1/events`. The webapp opens that stream through `ngx-sse-client` (bearer
token via the existing `/api` interceptor), evicts the affected cached entity views, reloads only visible
state, resynchronizes after reconnect, and never overwrites an entity being edited. Redis, the SSE proxy
rules and the new settings are wired into the server/webapp Helm charts, the standalone compose stack and
the dev/e2e stacks; with no Redis configuration the endpoint returns 404 and writes behave exactly as
before. DD-1090 to DD-1093 are already written as **Proposed** in `design.md`; DV-223 still has to be
recorded in `deviations.md`, and the 24.5 row already exists in `spec-map.md` and the conversion index.

## Assumptions

- DD-1090 to DD-1093 stay **Proposed** exactly as written; this plan implements them and edits no record
  body. No accepted record is superseded.
- **Event seam.** The clean committed-write hook is `EntityChangeNotifier.on_entities_mutated`: the core
  writer awaits it after the store commits, with the pruned `EntityMutationResponse` whose
  `get_entities_by_operation` yields create/update/partial-update/delete/purge GUIDs. A server-side
  `EntityChangeListener` added beside the existing `EntityAuditListener` in `services.notifier()` receives
  only entity content (GUIDs are read from the entities/headers) and never the `user` argument, so no user
  identity can reach the event. Classification/label/business-attribute/term callbacks are deliberately not
  listened to: the spec scopes the event to create/update/soft delete/hard delete/purge, and typedef,
  relationship, search, lineage and audit invalidation are a follow-up (spec "Not delivered").
- **One event per committed API write.** `on_entities_mutated` runs once per write request; the listener
  emits one event per operation with the affected GUID list (create/update/partial-update → `update`;
  delete → `delete`; purge → `purge`). Failed/refused writes raise before any listener runs, so they
  publish nothing (RT-01).
- **Tenant channels.** The channel is derived from the request's authenticated tenant (`request.state.tenant`,
  set by `AuthenticationMiddleware`) via the same `index_prefix()` mapping the store sets use: the default
  tenant/operator organization maps to the default store's channel, other tenants to their alias's channel.
  A new tenant's store set opens on its first request; the events module subscribes to a channel when its
  store set opens (`TenantStoreSets` `opened` hook) and unsubscribes when it closes, so late-provisioned
  tenants are covered without restarting (RT-04).
- **Direct store writes publish nothing.** Publication lives in the server's notifier wiring, never in the
  Elasticsearch store or core writers, so direct store writes (RT-10) and the Java dashboards' own reads
  are unaffected.
- **Disabled behavior.** With `redis_url` unset, `create_app` registers no events router and no Redis
  client; `GET /api/aurelius/v1/events` falls through to the dashboard mount and answers 404, and the
  notifier gains no listener (RT-11). The route is mounted like the metadata routes (`include_in_schema=False`)
  so the published Atlas OpenAPI document is unchanged (OAS-01).
- **Redis client.** Add `redis[hiredis]` (async) to the server's `pyproject.toml` dependencies and
  `uv.lock`; the pub/sub listener and publisher share one async Redis connection pool per replica.
- **ngx-sse-client.** Add the package to the webapp's dependencies (root `package.json` +
  `package-lock.json`); DD-1093 states it supports the workspace's Angular 22 and rides `HttpClient`, so the
  existing bearer interceptor applies to its request. The service is a root-scoped Angular service publishing
  parsed events through signals (a `Subject` event stream is allowed outside `*.store.ts` per the webapp
  porting rules).
- **Edit protection.** The editor's draft lives in the routed `EntityEditor`'s component (`values`,
  `relationshipValues`, create draft) and its `EditorStore.writing()` covers only in-flight writes, not an
  open draft. The invalidation coordinator therefore protects an entity while its editor drawer is open and
  dirty/touched (or in create mode), using the editor component's existing form state; a pristine open editor
  may reload.
- **Search/details invalidation.** `DetailsStore.reload(guid)` already evicts the cached view and re-reads;
  the realtime service calls it for the visible details guid. `SearchStore` re-runs its current query through
  its `ReadIntoSignals` seam when any event arrives for the visible result set (the event carries no result
  membership, so a visible search resynchronizes on every event of its tenant).
- **Redis placement.** ADR 066 puts deployable infrastructure at `infra/<name>/`; Redis gets a new
  `infra/redis/` slice (chart + compose) following the Elasticsearch/Keycloak pattern, joined by the umbrella
  chart and the standalone stack. This is a new slice, so the removal map and docs nav gain entries.
- **E2E.** The two-replica test runs in the server's e2e stack with two server services sharing one Redis
  service on a dedicated compose network; it does not restart shared `infra/*` services (DD-223). The
  webapp e2e stack gains Redis and the server's Redis settings so the browser stream is exercised through
  nginx.

## Open questions

1. **Redis image pin.** The chart's third-party images carry committed digests (`tools/images/chart_digests.py
--check`, CHT-93). Which `dhi.io` Redis image tag/digest should `infra/redis/helm/values.yaml` pin?
2. **Redis authentication.** Does the deployment want Redis with a password/TLS, or is the in-cluster,
   same-namespace, unauthenticated Redis acceptable for this increment? The settings shape
   (`redis_url`/`redis_password`/`redis_ca_file`) supports either; the chart default is the open choice.
3. **Edit-protection signal.** The editor has no single "dirty" boolean today (the signal form exposes no
   dirty flag, per `view-as-entity.ts`). Should protection key on "drawer open" (conservative: never reload
   an open editor) or on actual touched/dirty form state? The plan defaults to the conservative open-drawer
   rule unless the team prefers touched-state tracking.
4. **Search resync scope.** RT-09 says invalidation reloads visible entity state; the plan re-runs the visible
   search on any tenant event. Should events carry enough information (e.g. entity types) to narrow which
   searches reload, or is the broad resync acceptable for this increment?
5. **Standalone stack Redis.** The standalone stack keeps Redis behind the `events` profile and leaves the
   server URL empty by default; setting `AURELIUS_ATLAS_SERVER_REDIS_URL=redis://redis:6379/0` enables events.

## Decisions

- **Existing records that govern this feature:**
    - ADR 046 (Accepted) — the catalogue keeps its public contract. **Still holds**: the new SSE endpoint and
      events are a recorded deviation (DV-223); existing REST answers are unchanged.
    - ADR 007 (Accepted) — one shared identity provider. **Still holds**: the SSE route uses the existing
      bearer authentication; no new identity provider or client.
    - ADR 018 (Accepted) — settings arrive at startup through one channel. **Still holds**: new
      `AURELIUS_ATLAS_SERVER_REDIS_*` settings on `ServerSettings`.
    - ADR 027 (Proposed) — every stream states its delivery guarantee. **Still holds**: DD-1091 states
      at-most-once with client resynchronization; no replay/cursor.
    - ADR 032 (Accepted) — shared streams are named by convention. **Still holds**: the Redis channel is
      tenant-scoped and derived from the store prefix (`aurelius-atlas` / `aurelius-atlas-tenant-<alias>`),
      environment-free.
    - ADR 057 / ADR 065 / ADR 066 (Accepted/Proposed) — charts beside their component, standalone stack at
      the root, infrastructure at `infra/<name>/`. **Still holds**: Redis becomes `infra/redis/` with a
      chart and compose piece, joined by the umbrella and the stack.
    - ADR 063 (Proposed) — tenancy is organizations. **Still holds**: the tenant channel follows
      `request.state.tenant` and `index_prefix()`.
    - DD-084 (audit listener wiring) and DD-576/DD-577 (store-set lifecycle) — **still hold**: the events
      listener is added beside the audit listener; channel subscribe/unsubscribe follows the store-set
      open/close hooks.
    - DD-1090 to DD-1093 (Proposed, this increment's `design.md`) — implemented as written.

- **New records to write:** none. DD-1090 to DD-1093 already cover the technology-independent decisions
  (Redis fan-out, at-most-once delivery, invalidation-only payloads, ngx-sse-client). DV-223 is a deviation
  row, not a new decision record. The Redis image pin and auth posture are deployment values, not architecture
  decisions.

## Tasks

### T1 — Server settings and Redis dependency

- Files: `apps/aurelius-atlas-server/aurelius_atlas_server/settings.py`,
  `apps/aurelius-atlas-server/pyproject.toml`, `uv.lock`,
  `apps/aurelius-atlas-server/tests/test__aurelius_atlas_server_settings.py`
- Do: Add `redis_url: str | None = None`, `redis_password: SecretStr | None = None`, `redis_ca_file:
FilePath | None = None`, `events_heartbeat_seconds: float = 15`, `events_queue_size: int = 100` to
  `ServerSettings` (all under the `AURELIUS_ATLAS_SERVER_` prefix). Add `redis[hiredis]` to the server's
  dependencies and refresh `uv.lock`.
- Acceptance: with no `REDIS_URL` the settings parse and events are disabled; with it set the values are
  read; invalid values name the setting. Tests name RT-11.
- Verify: `uv run pytest apps/aurelius-atlas-server/tests/test__aurelius_atlas_server_settings.py`
  (level 0, offline).

### T2 — Event model, channel naming and Redis publisher/listener

- Files: new `apps/aurelius-atlas-server/aurelius_atlas_server/events.py`,
  new `apps/aurelius-atlas-server/tests/test__aurelius_atlas_server_events.py`
- Do: Define the event payload (`tenant`, `guids`, `operation`) with no entity body, audit detail or user
  identity (RT-02). `tenant_channel(tenant, tenancy)` derives the Redis channel from `index_prefix()`. The
  publisher publishes one JSON event per committed write to the tenant channel; publish/Redis failures are
  logged and dropped without changing the write response (RT-06). The listener subscribes to the tenant
  channels and fans each message out to the streams of that tenant.
- Acceptance: unit tests with a fake Redis cover publish-on-commit, no publish on failure, payload shape,
  tenant channel selection, listener fan-out and failure logging. Tests name RT-01, RT-02, RT-04, RT-06.
- Verify: `uv run pytest apps/aurelius-atlas-server/tests/test__aurelius_atlas_server_events.py`
  (level 0, offline).

### T3 — Committed-write publication through the notifier

- Files: `apps/aurelius-atlas-server/aurelius_atlas_server/services.py`,
  `apps/aurelius-atlas-server/aurelius_atlas_server/tenant_stores.py`,
  `apps/aurelius-atlas-server/aurelius_atlas_server/app.py`
- Do: Add an `EntityChangeListener` implementation that forwards create/update/delete/purge notifications to
  the events publisher, and register it beside `EntityAuditListener` in `services.notifier()` when Redis is
  configured. The listener reads GUIDs from the entities/headers and never the `user` argument. Store-set
  open/close hooks subscribe/unsubscribe the tenant channel (RT-04).
- Acceptance: a committed create/update/delete/purge through the REST API publishes exactly one event with
  the affected GUIDs; a refused write publishes none; direct store writes publish none (RT-01, RT-10).
- Verify: `uv run pytest apps/aurelius-atlas-server/tests -k events` (level 0, offline).

### T4 — Authenticated tenant SSE route with bounded queues and heartbeats

- Files: new `apps/aurelius-atlas-server/aurelius_atlas_server/routes/events.py`,
  `apps/aurelius-atlas-server/aurelius_atlas_server/app.py`,
  `apps/aurelius-atlas-server/aurelius_atlas_server/routes/__init__.py`,
  new `apps/aurelius-atlas-server/tests/test__aurelius_atlas_server_events_route.py`
- Do: Mount `GET /api/aurelius/v1/events` only when Redis is configured. The route uses the existing
  authentication middleware (bearer token; `request.state.tenant` selects the channel, no tenant selector
  accepted — RT-03). Each connection gets a bounded asyncio queue; a full queue closes that stream without
  blocking other streams or API writes (RT-05). Heartbeat comments are sent every
  `events_heartbeat_seconds`. The route is mounted with `include_in_schema=False` so the published OpenAPI
  document is unchanged.
- Acceptance: authenticated stream receives events for its tenant only; anonymous request gets 401; with no
  Redis the path answers 404; a slow consumer's full queue closes only its stream; heartbeats arrive.
  Tests name RT-03, RT-05, RT-11.
- Verify: `uv run pytest apps/aurelius-atlas-server/tests/test__aurelius_atlas_server_events_route.py`
  (level 0, offline).

### T5 — Server e2e: two-replica delivery

- Files: `apps/aurelius-atlas-server/e2e/docker-compose.yaml`,
  `apps/aurelius-atlas-server/e2e/compose.server.yaml`,
  new `apps/aurelius-atlas-server/e2e/test__aurelius_atlas_server_events_e2e.py`
- Do: Add a Redis service to the server e2e stack and a second server replica sharing it. The test writes
  through one replica and reads the event through a stream held by the other (RT-04). It also proves the
  disabled behavior when Redis is unset.
- Acceptance: the cross-replica event arrives; no event on a refused write; 404 with no Redis configuration.
- Verify: `npx nx e2e aurelius-atlas-server -c ci` (level 2, needs Docker + SOPS key).

### T6 — Webapp realtime service with ngx-sse-client

- Files: root `package.json`, `package-lock.json`, new
  `apps/aurelius-atlas-webapp/src/app/realtime/realtime.service.ts`,
  new `apps/aurelius-atlas-webapp/src/app/realtime/realtime.service.spec.ts`
- Do: Add `ngx-sse-client`. The root-scoped service opens `${apiBaseUrl}/aurelius/v1/events` through
  `HttpClient` (bearer token via the existing interceptor), publishes parsed events through signals, reconnects
  with backoff after failure, and closes on sign-out or tenant switch (RT-07). On (re)connect it emits a
  resync signal so visible state reloads (RT-08). Heartbeat comments never surface as events.
- Acceptance: unit tests with a mocked SSE client cover connect, event parsing, reconnect with backoff,
  sign-out close and tenant-switch close. Tests name RT-07, RT-08.
- Verify: `npx nx test aurelius-atlas-webapp -c ci` (level 1, needs SOPS key).

### T7 — Entity cache invalidation with edit protection

- Files: `apps/aurelius-atlas-webapp/src/app/realtime/realtime.service.ts` (or a coordinator beside it),
  `apps/aurelius-atlas-webapp/src/app/search/details/details.store.ts`,
  `apps/aurelius-atlas-webapp/src/app/search/search.store.ts`,
  `apps/aurelius-atlas-webapp/src/app/search/editor/entity-editor.component.ts`,
  `apps/aurelius-atlas-webapp/src/app/shell/sign-out.ts`,
  `libs/angular/aurelius-atlas-data-access/src/lib/aurelius/entity-view-cache.ts` (only if a bulk-evict
  helper is needed)
- Do: On each event, evict the affected GUIDs from `EntityViewCache` and reload the visible details entity
  through `DetailsStore.reload()`; re-run the visible search. Skip reload for any entity whose editor drawer
  is open with unsaved changes (RT-09). On sign-out, close the stream and clear state (`SignOut.clearAll()`).
- Acceptance: unit tests cover eviction + reload of visible state, resync after reconnect, and edit
  protection (an open dirty editor's draft is not overwritten). Tests name RT-08, RT-09.
- Verify: `npx nx test aurelius-atlas-webapp -c ci` (level 1).

### T8 — Proxy and dev wiring (nginx, dev proxy)

- Files: `apps/aurelius-atlas-webapp/nginx.conf.template`,
  `apps/aurelius-atlas-webapp/helm/nginx.conf.template` (byte-copy),
  `docker/webapp/nginx.conf`, `apps/aurelius-atlas-webapp/e2e/config/nginx.conf`,
  `apps/aurelius-atlas-webapp/proxy.conf.json`
- Do: The existing `/api/` location already forwards `/api/aurelius/v1/events` intact; add the SSE-specific
  proxy settings needed for long-lived streams (`proxy_buffering off`, `proxy_read_timeout` long enough for
  heartbeats, `Connection ""`/HTTP 1.1 as the other locations use) and keep the browser rate limit from
  throttling the stream. Mirror the change into all nginx copies and the dev proxy config.
- Acceptance: the shipped template, chart byte-copy, standalone static config and e2e config all carry the
  SSE proxy rules; the dev proxy forwards `/api` to the server.
- Verify: `uv run pytest tests/test__standalone_webapp.py tests/test__charts_webapp.py` (level 0, offline).

### T9 — Helm: Redis chart and server/webapp joins

- Files: new `infra/redis/` (chart + compose), `helm/Chart.yaml`, `helm/values.yaml`,
  `apps/aurelius-atlas-server/helm/values.yaml`,
  `apps/aurelius-atlas-server/helm/templates/deployment.yaml`,
  `apps/aurelius-atlas-server/helm/templates/_helpers.tpl`,
  `apps/aurelius-atlas-webapp/helm/values.yaml`, `tests/test__charts_server.py`,
  `tests/test__charts_umbrella.py`, new `tests/test__charts_redis.py`
- Do: Add the Redis chart (Deployment + Service, optional persistence) following the existing component-chart
  pattern; join it from the umbrella; render `AURELIUS_ATLAS_SERVER_REDIS_URL` on the server Deployment when
  Redis is enabled. Chart tests name RT-04 (every replica reaches Redis) and RT-11 (no Redis → no setting,
  endpoint disabled).
- Acceptance: standalone and umbrella renders include Redis when enabled and omit it when disabled; the
  server pods get the Redis settings; network policies admit server → Redis.
- Verify: `npx nx run aurelius-atlas-server:helm-template` and
  `uv run pytest tests/test__charts_redis.py tests/test__charts_server.py tests/test__charts_umbrella.py`
  (level 0, offline).

### T10 — Standalone compose: Redis service and settings

- Files: new `infra/redis/docker-compose.yaml`, `docker/docker-compose.yaml`,
  `apps/aurelius-atlas-server/docker/compose.yaml`, `docker/.env.example`, `docker/README.md`
- Do: Add the Redis piece to the standalone stack (included from the umbrella), wire
  `AURELIUS_ATLAS_SERVER_REDIS_URL` into the server piece, and document setting it with the `events` profile
  in the README. Leaving it empty preserves the disabled behavior (RT-11).
- Acceptance: `docker compose -f docker/docker-compose.yaml config --quiet` resolves; the stack tests parse
  the new piece; the bundle includes Redis when enabled.
- Verify: `uv run pytest tests/test__standalone_*.py` and
  `docker compose -f docker/docker-compose.yaml config --quiet` (level 0, offline).

### T11 — Webapp e2e: browser stream through nginx

- Files: `apps/aurelius-atlas-webapp/e2e/docker-compose.yaml`,
  `apps/aurelius-atlas-webapp/e2e/config/nginx.conf`,
  new `apps/aurelius-atlas-webapp/e2e/test__aurelius_atlas_webapp_events_e2e.py`
- Do: Add Redis and the server's Redis settings to the webapp e2e stack so the browser stream works through
  nginx. The test signs in, opens the details page, writes the entity through the API as another user, and
  asserts the visible state refreshes without a manual reload (RT-07 to RT-09).
- Acceptance: the browser receives the event through the nginx proxy and the visible entity reloads; an open
  dirty editor is not overwritten.
- Verify: `npx nx e2e aurelius-atlas-webapp -c ci` (level 2, needs Docker + SOPS key).

### T12 — Ledger, docs and traceability

- Files: `docs/architecture/conversion/deviations.md`, `docs/architecture/conversion/java-map.md`,
  `apps/aurelius-atlas-server/README.md`, `apps/aurelius-atlas-webapp/README.md`,
  `infra/redis/README.md`, `mkdocs.yaml`
- Do: Record DV-223 (the new Aurelius-native event stream and its at-most-once behavior) in `deviations.md`;
  add the Java-map row for the new notification surface (the Atlas notification module stays dropped, DV-01);
  document the new endpoint, settings and deployment wiring in both READMEs and the standalone docs; add the
  Redis slice to the removal map and docs nav.
- Acceptance: DV-223 is recorded; the 24.5 spec-map row is accurate; `uv run aurelius-atlas-trace check`
  reports no RT rule gaps.
- Verify: `uv run aurelius-atlas-trace check` (level 0, offline).

### T13 — Full verification gate

- Files: none (verification only)
- Do: Run the full gate from the spec's Acceptance section.
- Acceptance: `npx nx run-many --target=lint typecheck test -c ci --projects=aurelius-atlas-server,aurelius-atlas-webapp`
  passes with the SOPS key; the two-replica e2e run passes with Docker and Redis.
- Verify: `npx nx run-many --target=lint typecheck test -c ci --projects=aurelius-atlas-server,aurelius-atlas-webapp`
  (level 1) and `npx nx e2e aurelius-atlas-server -c ci` + `npx nx e2e aurelius-atlas-webapp -c ci`
  (level 2).

## Tests

- Server unit: `tests/test__aurelius_atlas_server_events.py`, `tests/test__aurelius_atlas_server_events_route.py`,
  settings tests — name RT-01 to RT-06, RT-10, RT-11 via `@pytest.mark.covers`.
- Webapp unit: `realtime.service.spec.ts`, details/editor specs — name RT-07 to RT-09 in test names.
- Chart/standalone: `tests/test__charts_redis.py`, `tests/test__charts_server.py`,
  `tests/test__standalone_*.py` — name RT-04 and RT-11.
- E2E: two-replica server test (write on one, read on the other) and the webapp browser-stream test.

## Docs impact

- `apps/aurelius-atlas-server/README.md`: the new `GET /api/aurelius/v1/events` endpoint and Redis settings.
- `apps/aurelius-atlas-webapp/README.md`: the realtime service and invalidation behavior.
- `infra/redis/README.md` and `docker/README.md`: the Redis slice and how to enable events in the standalone
  stack.
- `docs/architecture/conversion/deviations.md`: DV-223.
- `mkdocs.yaml` nav: the Redis slice and any new docs pages.

## Out of scope

- Entity payloads, audit details or user identity in events.
- Replay, event cursors or exactly-once delivery.
- Direct Elasticsearch change detection.
- Typedef, relationship, search, lineage and audit invalidation (follow-up increment).
- Refresh while the editor holds changes (edit protection instead).
- The Atlas notification module's Kafka behavior (DV-01).
