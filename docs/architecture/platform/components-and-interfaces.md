# Components & Interfaces

The parts of the running system and the interfaces between them. Read this page for the system's shape: what
each part does, what it replaced in the legacy Aurelius platform, and how the parts talk. The cluster's own
shape (charts, ports, the edge's routes, tenants) is in the [deployment reference](../deployment/index.md).

```mermaid
graph LR
    B[Browser] -->|HTTPS| G[Edge]
    A[AI assistant] -->|MCP over HTTPS| G
    G --> W[Webapp and dashboards]
    G --> S[Catalogue service]
    G --> M[MCP front door]
    G --> X[Auxiliary APIs]
    M -->|caller's token| S
    S -->|TLS + credentials| E[(Search store)]
    S -->|text| V[Embedder]
    J[Scanners] -->|service token| S
    B -->|OIDC| K[Identity provider]
    S & M & X & J -.->|signals| O[Signal collector]
```

One service owns the catalogue and one store holds it. Everything else either reads the catalogue through the
service or writes to it through the service. Identity and observation sit beside the path, not on it.

## The parts

| Part              | What it does                                                                                                                                                                                                                                                                                     | Implementation                                                                                                    |
| ----------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------- |
| Webapp            | The Aurelius interface for stewards, analysts and data scientists: search, details, lineage, quality, the editor, the admin menu. English and Dutch ([ADR 053](../adr/053-the-webapp-is-rewritten-in-angular-idiom-slice-by-slice.md))                                                           | `aurelius-atlas-webapp`, Angular served by nginx                                                                  |
| Dashboards        | The Apache Atlas 2.4.0 interfaces, for readers who know Atlas                                                                                                                                                                                                                                    | `aurelius-atlas-dashboard`, vendored `dashboardv2`/`dashboardv3`                                                  |
| Catalogue service | The Apache Atlas 2.4.0 REST API, plus the Aurelius views the webapp reads: search, details, quality verdicts, the tenant's search ranking ([ADR 046](../adr/046-the-catalogue-keeps-its-public-contract.md), [ADR 054](../adr/054-the-server-api-is-the-webapps-one-data-plane.md))              | `aurelius-atlas-server`, FastAPI                                                                                  |
| Search store      | The only store: system of record and search index at once ([ADR 047](../adr/047-one-search-store-is-the-system-of-record.md)). Each tenant has its own indices ([ADR 063](../adr/063-each-tenant-is-an-organization-with-its-own-store.md))                                                      | Elasticsearch 9, reached through `aurelius-atlas-store-es`                                                        |
| Embedder          | Turns text into vectors, so search finds entities by meaning, in English or Dutch. Runs on the CPU, on site ([ADR 059](../adr/059-the-catalogue-searches-by-meaning-with-a-model-that-runs-on-site.md)). Optional: search by words works without it                                              | `aurelius-atlas-embedder`, `multilingual-e5-small`                                                                |
| MCP front door    | Lets AI assistants read and change the catalogue through the Model Context Protocol, with the person's own rights ([ADR 072](../adr/072-the-catalogue-answers-agents-through-mcp.md))                                                                                                            | `aurelius-atlas-mcp`                                                                                              |
| Auxiliary APIs    | The services the legacy webapp called, ported: the lineage graph, the model extraction it draws on, and the live governance verdicts the editor shows ([ADR 055](../adr/055-the-lineage-chain-is-a-named-data-surface.md))                                                                       | `aurelius-atlas-lineage-model`, `aurelius-atlas-data2model`, `aurelius-atlas-validate-entity`                     |
| Scanners          | Batch jobs that register what they find in a source, or score the quality rules, each under its own service identity                                                                                                                                                                             | `aurelius-atlas-db-scanner`, `aurelius-atlas-kafka-scanner`, `aurelius-atlas-quality-scanner`                     |
| Identity provider | The one sign-in for every surface ([ADR 007](../adr/007-one-shared-identity-provider.md)). A tenant is an organization in it, with six role groups ([access management](security/access-management.md))                                                                                          | Keycloak, on its own Postgres                                                                                     |
| Edge              | One HTTPS entry. Each browser surface answers on a hostname of its own ([ADR 069](../adr/069-each-browser-facing-surface-answers-on-its-own-hostname.md)); one hostname with a path per surface is proposed ([ADR 074](../adr/074-the-system-answers-on-one-hostname-each-surface-on-a-path.md)) | Gateway API (Envoy Gateway) on Kubernetes; nginx in the [standalone stack](../../user-guide/standalone-server.md) |
| Signal collector  | The single collection point for traces, metrics and logs ([ADR 034](../adr/034-signals-meet-at-one-replaceable-collection-point.md))                                                                                                                                                             | OpenTelemetry Collector with Prometheus, Tempo, Loki and Grafana (`infra/observability`)                          |

## What replaced the legacy platform

The legacy Aurelius platform ran Apache Atlas (Java) beside Kafka, Flink and a separate search index. This
system keeps the public contract and drops the machinery behind it.

| Legacy part                                  | Now                                                                                                                                                  |
| -------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| Apache Atlas (Java, JanusGraph, Solr)        | The catalogue service, on Elasticsearch alone                                                                                                        |
| Kafka and Flink, copying changes into search | Nothing: the store the service writes is the store search reads                                                                                      |
| Flink data-quality job                       | The quality scanner, a batch run ([DV-146](../conversion/deviations.md))                                                                             |
| Kafka onboarding module                      | The Kafka scanner ([DV-147](../conversion/deviations.md))                                                                                            |
| Schema registration by hooks or CSV import   | The database scanner, which reads the live database ([DV-150](../conversion/deviations.md))                                                          |
| Excel data-dictionary import                 | Not ported; a new catalogue starts with the m4i types it filled ([ADR 058](../adr/058-a-new-catalogue-starts-with-the-m4i-data-dictionary-types.md)) |
| Elasticsearch App Search                     | The Aurelius search view over the one store ([ADR 060](../adr/060-the-app-search-api-returns-as-a-view-over-the-one-store.md))                       |
| Kibana                                       | Grafana, for the system's own signals                                                                                                                |

??? QUESTION "Where is the event plane?"

    Atlas integrations hook a Kafka stream. Hook messages go in, and change notifications go out.
    The catalogue carries no streaming plane
    ([ADR 050](../adr/050-the-system-carries-only-what-the-catalogue-needs.md),
    [DV-01](../conversion/deviations.md)). Every integration is a REST call, and the catalogue's
    change events are its own audit records in the store.

## Interfaces

The REST contract is Atlas 2.4.0's, proven by parity scenarios
([ADR 046](../adr/046-the-catalogue-keeps-its-public-contract.md),
[ADR 052](../adr/052-behaviour-is-specified-by-scenarios-read-from-the-reference-source.md)).
Every call carries a token from the identity provider. The service decides what the token's person may do
([ADR 038](../adr/038-what-a-person-may-do-is-decided-in-one-place-apart-from-who-they-are.md)).
The MCP front door and the lineage-model API forward the caller's own token, so an assistant or a diagram
sees only what the person may see.

- The service reaches the store only through the store library, over HTTPS.
- Signals leave only through the collector ([ADR 034](../adr/034-signals-meet-at-one-replaceable-collection-point.md)).
- Every service-to-service path is TLS with CA verification ([data encryption](security/data-encryption.md)).

The endpoint names, ports and settings for each path are documented by the part that owns it. The server's
knobs are in [its design documentation](../../api-reference/apps/aurelius-atlas-server.md), the store's in
[its library's](../../api-reference/libs/python/aurelius-atlas-store-es.md), and the REST endpoints in the
[REST API reference](../../api-reference/apps/aurelius-atlas-server-rest-api.md).

TLS material is declared, issued, and cleaned per project. Repository material is development-only
([TLS Certificates](../../contributor-guide/tls-certificates.md)). A deployment serves with its own
certificates.
