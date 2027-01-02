# aurelius-atlas-server

The Aurelius Atlas server: the Apache Atlas 2.4.0 REST API, implemented in Python on Elasticsearch
([ADR 046](../../docs/architecture/adr/046-the-catalogue-keeps-its-public-contract.md),
[ADR 047](../../docs/architecture/adr/047-one-search-store-is-the-system-of-record.md)).

Introduced by increment 0.5 with the admin endpoints; every later increment adds the endpoints of its
Atlas resource. What is ported, and how, is tracked in the
[conversion ledger](../../docs/architecture/conversion/index.md).

## Endpoints

| Endpoint                          | Answers                                                                  |
| --------------------------------- | ------------------------------------------------------------------------ |
| `GET /api/atlas/admin/version`    | Name, release and revision of the server                                 |
| `GET /api/atlas/admin/status`     | `{"Status": "ACTIVE"}` while the server runs                             |
| `GET /api/atlas/admin/session`    | The dashboard's settings and the signed-in user                          |
| `GET /api/atlas/admin/liveness`   | `Service is live` while the server runs                                  |
| `GET /api/atlas/admin/readiness`  | `Service is ready to accept requests` while Elasticsearch is healthy     |
| `/api/atlas/v2/types/...`         | The type definitions: read, search, create, update and delete            |
| `GET /api/atlas/v2/entity/...`    | Entities and their headers by GUID or unique attributes, one or many     |
| `POST`/`PUT /api/atlas/v2/entity` | Entities created or updated, in bulk, by unique attributes or by GUID    |
| `DELETE /api/atlas/v2/entity/...` | Entities deleted by GUID, in bulk or by unique attributes                |
| `PUT /api/atlas/admin/purge`      | Deleted entities removed for good                                        |
| `/api/atlas/v2/search/basic`      | Entities by type, attribute filters, sort and paging                     |
| `/api/atlas/v2/search/fulltext`   | Entities by free text, best first, with their scores                     |
| `/api/atlas/v2/search/quick`      | Entities by a query as a prefix, with facets; and term suggestions       |
| `GET /api/atlas/v2/search/dsl`    | Entities, or an attribute table, of a DSL query                          |
| `/api/atlas/v2/search/saved/...`  | The user's saved searches: save, read, rename, run and delete            |
| `/api/atlas/v2/lineage/...`       | A data set's or process's lineage, by GUID or unique attributes          |
| `/api/atlas/v2/glossary/...`      | Glossaries, categories and terms: CRUD; terms assigned to entities       |
| `POST /api/as/v1/engines/...`     | The original webapp's App Search searches: entities, quality, governance |
| `GET /api/aurelius/v1/events`     | Authenticated entity-change notifications, with Redis configured         |

## Entity-change events

`GET /api/aurelius/v1/events` streams small invalidations for the authenticated tenant through
server-sent events (SSE). Each event carries the tenant, the affected entity GUIDs and the operation.
It carries no entity body, audit detail or user identity. The route uses the existing bearer
authentication and accepts no query parameters. The authenticated tenant selects its channel.

The server publishes one event after each committed entity write through the REST API. Every replica
uses the same tenant-scoped Redis pub/sub channel, so a write through one replica reaches the streams
held by every replica. Direct store writes publish no event. A failed write, a Redis publication
failure, or a Redis subscribe/unsubscribe failure does not change the API response or the store-set
lifecycle. The listener reconnects and resubscribes after a Redis failure, and the bus closes its
listener, pub/sub connection and client with `aclose()` at shutdown.

The stream has no replay or event cursor. Delivery is at most once. Each stream has a bounded queue,
and a full queue closes that stream without blocking other streams or API writes. Heartbeat comments
arrive every `AURELIUS_ATLAS_SERVER_EVENTS_HEARTBEAT_SECONDS` seconds (15 by default).
`AURELIUS_ATLAS_SERVER_EVENTS_QUEUE_SIZE` sets the queue size (100 by default).

Set `AURELIUS_ATLAS_SERVER_REDIS_URL` to enable the endpoint. The
`AURELIUS_ATLAS_SERVER_REDIS_PASSWORD` setting supplies the required Redis password and
`AURELIUS_ATLAS_SERVER_REDIS_CA_FILE` supplies a PEM CA for Redis TLS. Without a non-empty Redis URL, the route
answers `404` and entity writes behave as before. The route is excluded from the published OpenAPI document.

See `specs/24-5-entity-change-events/spec.md` and `design.md` for the RT-01 to RT-11 rules and the
DD-1090 to DD-1093 records, and [DV-223](../../docs/architecture/conversion/deviations.md).

## Dashboards

The server also serves the Apache Atlas 2.4.0 dashboards from
[`aurelius-atlas-dashboard`](../aurelius-atlas-dashboard/README.md): `dashboardv2` at `/` and
`dashboardv3` at `/n/`. The API is matched first. The image contains them; outside the image,
`AURELIUS_ATLAS_SERVER_DASHBOARD_DIR` names the built directory, and without it only the API is served.

## Authentication

Every request needs a user, as Apache Atlas with its Keycloak provider does
([6.1a](specs/6-1-authentication/spec.md)), but the status, liveness and readiness endpoints and the
dashboards' static files. A client sends a bearer token of the identity provider ([ADR
007](../../docs/architecture/adr/007-one-shared-identity-provider.md)); a browser on the dashboards is sent to
`login.jsp`, signs in at the provider and keeps the `ATLASSESSIONID` session, and `logout.html` signs it out.
`AURELIUS_ATLAS_SERVER_AUTH_SERVER_URL`, `_AUTH_REALM`, `_AUTH_CLIENT_ID`, `_AUTH_CLIENT_SECRET` and
`_AUTH_AUDIENCES` name the provider, the server's client and the further clients whose tokens are accepted.

API clients also discover the authorization server through RFC 9728 protected-resource metadata (24.1,
AUT-11 to AUT-16, DD-1064, DD-1065). `GET /.well-known/oauth-protected-resource` answers with the document
without a token, outside the user check. The document carries `resource`, `authorization_servers` (the realm
the verifier accepts tokens from), `scopes_supported` (`["openid"]`, or `["openid", "organization"]` while
tenancy is on), `bearer_methods_supported` (`["header"]`) and `resource_name` (`Aurelius Atlas REST API`).
Each configured resource URL also has an exact path-form route, such as
`/.well-known/oauth-protected-resource/api` for `https://<host>/api`. The routes sit outside the REST
routers, are not in the published Atlas OpenAPI document, and no blanket `/.well-known/*` bypass exists.

`AURELIUS_ATLAS_SERVER_RESOURCE_URLS` is a JSON list of the server's public API URLs. Each URL uses `https`,
has no query or fragment, and each host appears once. The first URL is the fallback. The root route selects
the configured URL whose host equals the request's `Host` header, and a path-form route answers only when
its host and path exactly match one configured URL's metadata address. The server never builds a resource
URL from an unconfigured `Host`. With no configured URL, the routes answer `404`.

The server's `401` challenge carries `WWW-Authenticate: Bearer realm="atlas.com",
resource_metadata="<metadata URL>"` when a resource URL is configured. The metadata URL inserts
`/.well-known/oauth-protected-resource` between the resource's host and path. Without a configured URL, the
challenge stays `Bearer realm="atlas.com"`. The browser redirect to `login.jsp`, the `503` for an
unreachable issuer and every other status stay unchanged.

## Type definitions

At start-up the server loads the type definitions stored in Elasticsearch (the `aurelius-atlas-typedefs`
index) into its type registry, through
[`aurelius-atlas-core`](../../libs/python/aurelius-atlas-core/README.md). It checks for another process's type
change at most every `AURELIUS_ATLAS_SERVER_TYPEDEF_REFRESH_SECONDS` (default 5). Then it loads Apache Atlas's
built-in models and applies their patches, as Atlas does from `$ATLAS_HOME/models`: by default the 2.4.0
models shipped with the server, or the directory `AURELIUS_ATLAS_SERVER_MODELS_DIR` names, laid out as
Atlas's. Only new types, newer `typeVersion`s and patches not applied before change anything, so a restart
writes nothing.

After them it loads the m4i data dictionary types (ADR 058): data domains, entities, attributes, fields,
datasets, collections, systems, people, data quality, sources, generic processes, their relationships, and the
classifications `PII`, `key_data`, `low_risk`, `medium_risk` and `high_risk`. They load under the same rules;
`AURELIUS_ATLAS_SERVER_M4I_MODELS_ENABLED=false` leaves them out, and keeps those already stored.

The 26 endpoints of Atlas's `TypesREST` (`aurelius_atlas_server/routes/types.py`) read and change the
definitions through that store. `GET typedefs` and `typedefs/headers` take Atlas's filter parameters (`type`,
`name`, `servicetype`, `supertype`, their `not` forms and `excludeInternalTypesAndReferences`) and list each
kind sorted by name (DD-034).

## Entities

The reads of Atlas's `EntityREST` (`aurelius_atlas_server/routes/entity.py`) answer entities from the entity
store as Atlas does: `guid/{guid}`, `uniqueAttribute/type/{typeName}` with `attr:<name>=<value>`, their
`header` forms, and `bulk` by `guid` or by `attr_<n>:<name>=<value>` sets, with `minExtInfo` and
`ignoreRelationships`. Its writes create and update entities through the entity writer: `POST` with one entity
and those it names, `POST bulk`, `PUT uniqueAttribute/type/{typeName}` and `PUT guid/{guid}?name=<attribute>`,
each answering Atlas's `EntityMutationResponse`. Classifications and business attributes given with an entity
are ignored until their increments. Relationship attribute values, legacy ends among the attributes included,
become relationships, and reads answer them in `relationshipAttributes` (DD-064). An update that drops an
owned entity deletes it, listed under `DELETE` in the response (DD-068).

Classifications are attached, read, changed and removed by `guid/{guid}/classifications`,
`guid/{guid}/classification/{name}`, their `uniqueAttribute` forms and `bulk/classification`; entities read
with them, and an entity create attaches those it gives (DD-070). `bulk/setClassifications` sets entities'
classifications to those of their headers. Classifications propagate over relationships through tasks that a
worker in every server process runs after the request (DD-079, DD-080); entities list theirs in
`pendingTasks`, and `GET`/`DELETE /api/atlas/admin/tasks` read and remove them. With
`AURELIUS_ATLAS_SERVER_TASKS_ENABLED=false` propagation happens within the request instead (DD-077, DD-081).
`bulk/headers` lists the entities whose classifications changed since a time, from their audit events.

Each entity a write, delete or purge changes, and each classification attached, changed, removed or
propagated, gets an audit event in the index behind
`aurelius-atlas-entity-audits`, written once the change has committed (DD-082); `GET {guid}/audit` lists them
newest first from a `startKey`, by `auditAction`, or sorted by `sortBy` and paged by `offset` and `count`, as
the dashboards' audit tab asks.

Its deletes (`DELETE guid/{guid}`, `DELETE bulk`, `DELETE uniqueAttribute/type/{typeName}`) delete an entity
with the entities it owns and change those referring to it; `PUT /api/atlas/admin/purge` removes deleted
entities for good. Deletes are soft unless `AURELIUS_ATLAS_SERVER_DELETE_TYPE` is `hard`; with
`AURELIUS_ATLAS_SERVER_DELETE_TYPE_OVERRIDE=true` a request's `deleteType` chooses (DD-059).

## Relationships

The endpoints of Atlas's `RelationshipREST` (`aurelius_atlas_server/routes/relationship.py`) create, read,
update and delete relationship instances; deleting an entity deletes its relationships with it. An entity
write creates, reuses and deletes the relationships its relationship attributes name, in the same write
(DD-066). Committed relationship changes publish the existing small update invalidation for both active ends
and record full-entity `ENTITY_UPDATE` audits with relationship metadata (RCI-01..RCI-06, DD-1097..DD-1098).

## Search

The basic search endpoints of Atlas's `DiscoveryREST` (`aurelius_atlas_server/routes/discovery.py`) find
entities by type, with sub types or of every type (`_ALL_ENTITY_TYPES`), by attribute filters with Atlas's
operators, by state, sorted and paged by offset or marker: `POST` and `GET search/basic` and `GET
search/attribute`. Entity attributes are searched in typed fields named after the type that defines them
(DD-088). `classification` and `tagFilters` find entities by their attached or propagated classifications and
their attributes (DD-090). `query` and `GET search/fulltext` find entities by free text, weighted by the
attributes' search weights (DD-092). `search/quick` answers a basic search of its query as a prefix with
facets by type, state, owner and service type, and `search/suggestions` the most frequent words of the fields
weighted 8 or more (DD-093, DD-094).
`GET search/dsl` answers a DSL query, parsed by Atlas's grammar (DD-240), with the entities it finds or its
`select`'s attribute table, following references and classification attributes (DD-242, DD-243).

### The original webapp's App Search

`POST /api/as/v1/engines/atlas-dev/search` and `.../search.json` answer the App Search requests of the
original Aurelius Atlas webapp from the entity index (`routes/app_search.py`, ADR 060, 14.4). The webapp's
reverse proxy sends `<base>/elastic` to App Search; point it at the server instead, for example in Apache:

```apache
<Location /atlas/elastic>
ProxyPass "https://atlas-server:21000/api/as/v1/engines/atlas-dev/search.json"
</Location>
```

The proxy passes the user's bearer token on; the user needs `ENTITY_READ` (DD-526).

`atlas-dev-quality` answers the field page's data quality results the same way (14.5): one result per score
of a data quality rule over a dataset, written by the quality scanner (12.2). Its `<base>/data_quality` goes to
that engine:

```apache
<Location /atlas/data_quality>
ProxyPass "https://atlas-server:21000/api/as/v1/engines/atlas-dev-quality/search.json"
</Location>
```

The App Search worker derives the results, and the score totals of `atlas-dev`'s documents, again each round
after the documents (ASQ-07, DD-529).

`atlas-dev-gov-quality` answers the governance cards and lists the same way (14.6): one verdict per governance
rule (`m4i_gov_data_quality`) and active entity of the type its qualified name starts with, met or missed. A rule
of 12.6's vocabulary is judged, and so is a stored expression of the two legacy forms, `completeness('<name>')`
and `length('<name>', 1)`, joined by `|` or not; any other expression is not. The worker judges an entity again
when its attributes, its relationships or its type's rules change (ASG-06, DD-535). Its `<base>/gov_quality`
goes to that engine:

```apache
<Location /atlas/gov_quality>
ProxyPass "https://atlas-server:21000/api/as/v1/engines/atlas-dev-gov-quality/search.json"
</Location>
```

## Lineage

`LineageREST` (`aurelius_atlas_server/routes/lineage.py`) answers the lineage of a data set or process
over the `__Process.inputs` and `__Process.outputs` relationships, by GUID or unique attributes, in a
direction and to a depth (DD-245). Lineage on demand (`POST v2/lineage/{guid}`) answers once
`lineage_on_demand_enabled` is set, as `atlas.lineage.on.demand.enabled` does in Atlas.

## Running it

```bash
npx nx serve aurelius-atlas-server   # builds the dashboards, starts the dev store and observability; https://localhost:21000
```

The image alone, optionally with a sample dataset imported, runs from the standalone stack in
[`docker/`](../../docker/README.md) at the repository root.

The server does not start without its store. Settings are environment variables prefixed
`AURELIUS_ATLAS_SERVER_`; see `aurelius_atlas_server/settings.py` for the full list.
