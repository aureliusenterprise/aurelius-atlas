# Spec Map

This page gives the location of each increment's specification: `<home>/specs/<N-M-slug>/spec.md`, with its `DD-NNN` records in `design.md` beside it. The home is the project that owns the increment's rule namespace. When an increment's rules are split across two projects, both parts are named and they share one rule table. The trace tool reads them as a single source, so a shared row repeated at different tree depths is the same rule. The columns after the home list the rule namespaces.

This table is the reference for a move: it fixes the home before files are touched. A move PR changes the Status column and nothing else here. Homes follow [ADR 002](<https://aureliusenterprise.github.io/aurelius-atlas/feat-realtime-invalidation-24-5-24-8/architecture/adr/002-modules-are-removable-slices/index.md>). A rule belongs to the project whose code it constrains.

## Moved (0.x to 10.x)

| Increment | Spec | Home | Rules |
| --- | --- | --- | --- |
| 0.1 | Adopt the template | `specs/` (workspace root) | ADO |
| 0.2 | Elasticsearch infrastructure | `infra/elasticsearch` + `libs/python/aurelius-atlas-store-es` | ESD, STO |
| 0.3 | Test report and traceability | `libs/python/aurelius-atlas-trace` | TRC |
| 0.4 | Parity harness | `libs/python/aurelius-atlas-parity` + `libs/python/aurelius-atlas-trace` | SCN, TRC |
| 0.5 | Server skeleton | `apps/aurelius-atlas-server` | ADM, SRV |
| 0.6 | Dashboards served | `apps/aurelius-atlas-dashboard` + `apps/aurelius-atlas-server` | DSH |
| 0.7 | The REST API published | `apps/aurelius-atlas-server` | OAS |
| 1.1 | Typedef models | `libs/python/aurelius-atlas-model` | TDM |
| 1.2 | Type registry | `libs/python/aurelius-atlas-typesystem` | TRG |
| 1.3 | Type hierarchies | `libs/python/aurelius-atlas-typesystem` | THY |
| 1.4 | Typedef store | `libs/python/aurelius-atlas-core` | TDS |
| 1.5 | Built-in models and patches | `libs/python/aurelius-atlas-core` | MDL |
| 1.6 | Types REST | `apps/aurelius-atlas-server` | TYR |
| 2.1a | Entity models | `libs/python/aurelius-atlas-model` | ENT |
| 2.1b | Value types | `libs/python/aurelius-atlas-model` + `libs/python/aurelius-atlas-typesystem` | VAL |
| 2.1c | Entity validation | `libs/python/aurelius-atlas-typesystem` | EVL |
| 2.2 | Entity store | `libs/python/aurelius-atlas-core` | ENS |
| 2.3 | Entity read REST | `apps/aurelius-atlas-server` | ERD |
| 2.4 | Entity write REST | `apps/aurelius-atlas-server` | EWR |
| 2.5 | Delete semantics | `libs/python/aurelius-atlas-core` + `apps/aurelius-atlas-server` | EDL |
| 3.1a | Relationship instances | `libs/python/aurelius-atlas-core` | REL |
| 3.1b | Relationship attributes | `libs/python/aurelius-atlas-core` | REL |
| 3.2 | Ownership cascades | `libs/python/aurelius-atlas-core` | OWN |
| 3.3a | Direct classifications | `libs/python/aurelius-atlas-core` | CLS |
| 3.3b | Bulk classifications | `libs/python/aurelius-atlas-core` | CLA |
| 3.4a | Classification propagation | `libs/python/aurelius-atlas-core` | PRO |
| 3.4b | Propagation tasks | `libs/python/aurelius-atlas-core` | TSK |
| 3.5a | Entity audit | `libs/python/aurelius-atlas-core` | AUD |
| 3.5b | Classification audit | `libs/python/aurelius-atlas-core` | CAU |
| 4.1a | Entity search | `libs/python/aurelius-atlas-core` | SRC |
| 4.1b | Classification search | `libs/python/aurelius-atlas-core` | CSR |
| 4.2a | Free text | `libs/python/aurelius-atlas-core` | FTX |
| 4.2b | Quick search and suggestions | `libs/python/aurelius-atlas-core` | QSR, SUG |
| 4.3 | DSL parser | `libs/python/aurelius-atlas-dsl` | DSL |
| 4.4a | DSL search of entities | `libs/python/aurelius-atlas-core` | DSE |
| 4.4b | DSL projections and traversals | `libs/python/aurelius-atlas-core` | DSP |
| 4.5 | Saved searches and user profile | `libs/python/aurelius-atlas-core` | SVS |
| 5.1 | Lineage | `libs/python/aurelius-atlas-core` | LIN |
| 5.2a | Glossaries and categories | `libs/python/aurelius-atlas-core` | GLS, GCT |
| 5.2b | Glossary terms | `libs/python/aurelius-atlas-core` | GTM |
| 5.2c | Term assignment | `libs/python/aurelius-atlas-core` | GTA |
| 5.2d | Glossary import | `libs/python/aurelius-atlas-core` | GIM |
| 6.1a | Authentication | `apps/aurelius-atlas-server` | AUT |
| 6.1b | The acting user on writes | `apps/aurelius-atlas-server` | USR |
| 6.2a | Authorization: the authorizer, types and admin | `apps/aurelius-atlas-server` | AUZ |
| 6.2b | Authorization: entities and classifications | `apps/aurelius-atlas-server` | AUZ |
| 6.2c | Authorization: search, lineage and type listings | `apps/aurelius-atlas-server` | AUZ |
| 7.0 | Webapp foundation (umbrella) | `apps/aurelius-atlas-webapp` | WBP |
| 7.1 | Webapp shell and localisation | `apps/aurelius-atlas-webapp` | SHL |
| 7.2 | Design system | `libs/angular/aurelius-atlas-ui` | UIC |
| 7.3 | API client and auth wiring | `libs/angular/aurelius-atlas-data-access` + `apps/aurelius-atlas-webapp` | APC |
| 7.4a | Search results | `apps/aurelius-atlas-webapp` + `libs/angular/aurelius-atlas-ui` | SRH, UIC |
| 7.4b | Search discovery: the facet sidebar | `apps/aurelius-atlas-webapp` + `libs/angular/aurelius-atlas-ui` | SDX, UIC |
| 7.5 | Browse landing page | `apps/aurelius-atlas-webapp` | BRW |
| 7.6 | Entity details | `apps/aurelius-atlas-webapp` | DET |
| 7.7a | Entity editor drawer | `apps/aurelius-atlas-webapp` | EDT |
| 7.11 | Shell chrome | `apps/aurelius-atlas-webapp` | SHC |
| 7.12 | Theme, branding and layout | `apps/aurelius-atlas-webapp` | SHM |
| 7.13 | UI components: details set | `libs/angular/aurelius-atlas-ui` | UIC |
| 7.14 | Settings panel | `apps/aurelius-atlas-webapp` | SPL |
| 7.15 | Alerts drawer | `apps/aurelius-atlas-webapp` + `libs/angular/aurelius-atlas-ui` | ALR |
| 7.16 | UI components: details chrome set | `libs/angular/aurelius-atlas-ui` | UIC |
| 7.17 | Collector ingest auth | `libs/python/aurelius-atlas-otel` + `infra/observability` | CIA |
| 7.18 | Collector ingest identity | `libs/python/aurelius-atlas-otel` + `infra/keycloak` + `infra/observability` | CIA |
| 7.19 | Frontend failure UX | `apps/aurelius-atlas-webapp` | – (no new ids, DD-214) |
| 7.20 | Details data spine | `apps/aurelius-atlas-webapp` | DET |
| 7.21a | Details sections: the seven m4i pages | `apps/aurelius-atlas-webapp` + `libs/angular/aurelius-atlas-ui` | DET |
| 7.21b | Details sections: the entity datasets walk | `apps/aurelius-atlas-webapp` | DET |
| 7.21c | Details sections: producers, consumers, the process page | `apps/aurelius-atlas-webapp` | DET |
| 7.23 | Webapp Sonar findings | `apps/aurelius-atlas-webapp` | – (no new ids, except CHT-112; DD-428) |
| 7.30 | Overlay, scheme and accessibility platform fixes | `apps/aurelius-atlas-webapp` + `libs/angular/aurelius-atlas-ui` | SPL-15/16, UIC-40/41, a11y sweep (DD-542..547) |
| 7.31 | Editor drawer room and richer relationship rows | `apps/aurelius-atlas-webapp` + `libs/angular/aurelius-atlas-ui` | UIC-43, EDT-33 (EDT-14 amended, DD-711/712) |
| 7.32 | A dumb relationship picker in the ui library | `libs/angular/aurelius-atlas-ui` + `apps/aurelius-atlas-webapp` | UIC-44 (DD-713/714; EDT-14/33 unchanged) |
| 7.34 | Version and copyright leave the config | `apps/aurelius-atlas-webapp` | VER (DD-725/726, DV-182) |
| 7.35 | Entity editor history tab | `apps/aurelius-atlas-webapp` | HST (DD-816/817, DV-190) |
| 7.36 | History tab infinite scroll | `apps/aurelius-atlas-webapp` | HST (DD-820, DV-190) |
| 7.37 | History change details | `apps/aurelius-atlas-webapp` | HST (DD-821) |
| 7.38 | History attribute restore | `apps/aurelius-atlas-webapp` | HST (DD-822) |
| 7.39 | History change tables | `apps/aurelius-atlas-webapp` | HST (DD-823) |
| 7.40 | History definition diff | `apps/aurelius-atlas-webapp` | HST (DD-825) |
| 7.41 | Editor drops the term-assignment picker | `apps/aurelius-atlas-webapp` | EDT-36 (EDT-13 amended, DD-828, DV-193) |
| 7.42 | Webapp test harness | `apps/aurelius-atlas-webapp` | none (proves AVS-01/06, EDT-09; DD-868) |
| 7.43 | Section config split | `apps/aurelius-atlas-webapp` | none (proves DET-16/56..66, VCF-10/18; DD-869) |
| 7.44 | Search keeps its layers | `apps/aurelius-atlas-webapp` | none (proves EDT-09, VDE-01, WFE-02; DD-870) |
| 7.45 | Stores hold failures, screens alert | apps/aurelius-atlas-webapp | none (proves SDX-01, DET-13/18; DD-871) |
| 7.46 | History pane leaves the editor drawer | apps/aurelius-atlas-webapp | none (proves HST-01..16, LR-002/005; DD-872) |
| 7.47 | Type field leaves the editor drawer | apps/aurelius-atlas-webapp | none (proves EDT-04, DD-330; DD-873) |
| 7.48 | Governance banner leaves the editor drawer | apps/aurelius-atlas-webapp | none (proves EDT-24, VEV-09; DD-874) |
| 7.49 | Field controls leave the editor drawer | apps/aurelius-atlas-webapp | none (proves EDT-03, EDT-20; DD-875) |
| 7.50 | Compliance Chart box leaves the details screen | apps/aurelius-atlas-webapp | none (proves DET-54, DD-849; DD-877) |
| 7.51 | Layout's first row leaves the details screen | apps/aurelius-atlas-webapp | none (proves DET-15/DET-16, DD-518; DD-878) |
| 7.52 | Stats bar leaves the details screen | apps/aurelius-atlas-webapp | none (proves DET-24, DET-40; DD-879) |
| 7.53 | Chips row leaves the details header | apps/aurelius-atlas-webapp | none (proves DET-09, VDR-12; DD-880) |
| 7.54 | Properties accordion leaves the details screen | apps/aurelius-atlas-webapp | none (proves DET-11, DD-154; DD-881) |
| 7.55 | Side navigation leaves the details screen | apps/aurelius-atlas-webapp | none (proves DET-25, DD-381; DD-882) |
| 7.56 | Shared chrome labels move to one module | apps/aurelius-atlas-webapp | none (proves UIC-21, UIC-34; DD-883) |
| 7.57 | Lineage leaves search/ and gets a barrel | apps/aurelius-atlas-webapp | none (proves LDG-09/25; DD-884) |
| 8.0 | Auxiliary API foundation | `libs/python/aurelius-atlas-auth` + `libs/python/aurelius-atlas-otel` | AUX |
| 8.1 | data2model API | `apps/aurelius-atlas-data2model` | DTM |
| 8.2 | lineage-model API | `apps/aurelius-atlas-lineage-model` | LM |
| 8.3 | validate-entity API | `apps/aurelius-atlas-validate-entity` | VE |
| 8.4 | API client libraries | `libs/python/aurelius-atlas-server-client` + `libs/python/aurelius-atlas-data2model-client` + `libs/python/aurelius-atlas-lineage-model-client` + `libs/python/aurelius-atlas-validate-entity-client` | CL |
| 8.5 | lineage-model circuit breakers | `apps/aurelius-atlas-lineage-model` | LM |
| 8.6 | Aux API failure hardening | `apps/aurelius-atlas-data2model` + `apps/aurelius-atlas-lineage-model` + `apps/aurelius-atlas-validate-entity` | – (cites DTM, LM) |
| 8.7 | Client failure contract | `libs/python/aurelius-atlas-server-client` + `libs/python/aurelius-atlas-data2model-client` + `libs/python/aurelius-atlas-lineage-model-client` + `libs/python/aurelius-atlas-validate-entity-client` | CL |
| 8.26 | Client type alias routes | `libs/python/aurelius-atlas-server-client` | CLT |
| 9.1 | Targeted resilience e2e | `apps/aurelius-atlas-webapp` | RSL |
| 9.2 | Server hardening | `apps/aurelius-atlas-server` | SRV (0.5, 9.2, 9.3 share it, by id band) |
| 9.3 | Search cost and client-IP trust | `libs/python/aurelius-atlas-core` + `apps/aurelius-atlas-server` | ENS, SRV |
| 9.4 | Edge tracing | `apps/aurelius-atlas-webapp` | ETR |
| 10.1 | Deployment chart foundation | `helm/` | CHT |
| 10.2 | Stateful platform charts | `helm/` | CHT |
| 10.3a | App and edge charts | `helm/` | CHT |
| 10.3b | Observability chart | `helm/` | CHT |
| 10.6 | Network segmentation | `helm/` | CHT |
| 10.7 | Production identity realm | `helm/` + `infra/keycloak` | CHT |
| 10.8 | Grafana login via the production realm | `helm/` + `infra/observability` | CHT |
| 10.9 | Per-producer ingest credentials | `helm/` + `infra/keycloak` | CHT |
| 10.10 | Digest-pinned images and signed charts | `helm/` | CHT |
| 10.11 | Low-findings hardening | `helm/` | CHT |
| 10.12 | Server authentication, chart wiring | `helm/` | CHT |
| 10.13 | GKE-ready edge: split trust, CA sync, health checks | `helm/` | CHT |
| 10.14 | Grafana at the edge, TLS-internal observability | `helm/` + `infra/observability` + `infra/keycloak` | CHT |
| 10.15 | Browser host names, Grafana role gate | `helm/` + `infra/observability` + `infra/keycloak` | CHT |
| 10.16 | Keycloak database backup | `infra/keycloak` | CHT |
| 10.17 | Identity restore rehearsal | `infra/keycloak` + `apps/aurelius-atlas-server` | CHT + RSR |
| 10.18 | Keycloak theme on the cluster | `infra/keycloak` + `helm/bin` | CHT |
| 10.20 | Ingress peer completion | `helm/` + `apps/aurelius-atlas-server` + `apps/aurelius-atlas-validate-entity` | CHT |
| 10.22 | Keycloak identity-provider egress | `infra/keycloak` + `helm/bin` | CHT |
| 17.1 | Infrastructure components at the root | `specs/17-1-infra-root/` + `infra/` | IRT |
| 17.2 | Standalone host and certificates | `specs/17-2-standalone-host-and-certs/` + `docker/` | SPS |
| 17.3 | The standalone bundle | `specs/17-3-standalone-bundle/` + `docker/` + `tools/` | SBD |
| 17.4 | The standalone stack simplified | `specs/17-4-standalone-simplification/` + `docker/` | SPC |
| 18.1 | Bootstrap only the metamodel the system serves | `specs/18-1-metamodel-scope/` + `libs/python/aurelius-atlas-core` + `apps/aurelius-atlas-server` + `apps/aurelius-atlas-webapp` + `apps/aurelius-atlas-lineage-model` | MMS |
| 18.2 | The metamodel gives every hierarchy child one parent | `specs/18-2-hierarchy-cardinality/` + `libs/python/aurelius-atlas-core` + `libs/python/aurelius-atlas-typesystem` + `apps/aurelius-atlas-server` + `apps/aurelius-atlas-webapp` + `data/atlas-sample` | HCA |
| 18.3 | A child that can sit under two parents picks one | `specs/18-3-parent-mutual-exclusion/` + `libs/python/aurelius-atlas-model` + `libs/python/aurelius-atlas-typesystem` + `libs/python/aurelius-atlas-core` + `apps/aurelius-atlas-server` + `data/atlas-sample` | PME |
| 18.9 | A data entity uses other data entities | `specs/18-9-data-entity-usage/` + `libs/python/aurelius-atlas-core` + `apps/aurelius-atlas-webapp` + `data/atlas-sample` | EUS |
| 19.1 | One query semantics for the store and its fakes | `specs/19-1-query-semantics/` + `libs/python/aurelius-atlas-store-es` + `libs/python/aurelius-atlas-core` | QRY |
| 19.2 | A store the write path can be tested against | `specs/19-2-write-path-seams/` + `libs/python/aurelius-atlas-core` | WRS |
| 19.3 | One owner for the shared classification and parent rules | `specs/19-3-shared-rule-owners/` + `libs/python/aurelius-atlas-core` | RUL |
| 19.4 | One document module set and one narrow engine seam | `specs/19-4-documents-engine-split/` + `libs/python/aurelius-atlas-core` | EDS |
| 19.5 | A server whose routes state their dependencies | `specs/19-5-server-routes/` + `apps/aurelius-atlas-server` | SVC |
| 19.6 | An editor that reports its own outcome | `specs/19-6-webapp-editor/` + `apps/aurelius-atlas-webapp` | WFE |
| 19.7 | Small deletions | `specs/19-7-small-deletions/` + `libs/python/aurelius-atlas-core` | PAR |
| 21.1 | The catalogue answers agents through MCP | `apps/aurelius-atlas-mcp` | MCP |
| 21.2 | The front door deploys with the cluster and the stack | `apps/aurelius-atlas-mcp` + `apps/aurelius-atlas-webapp` + `docker/` + `helm/` | MCP |
| 21.3 | The chain proves the front door live | `apps/aurelius-atlas-mcp` | MCP |
| 21.4 | The front door answers agents on its own host | `apps/aurelius-atlas-mcp` + `helm/` | MCP |
| 21.5 | The liveness answers 200 so the edge can probe it | `apps/aurelius-atlas-mcp` | MCP |
| 21.6 | MCP type alias tools | `apps/aurelius-atlas-mcp` | MCP |
| 21.7 | MCP sign-in discovery | `apps/aurelius-atlas-mcp` | MCP |
| 21.8 | MCP write gates read the tenant's groups | `apps/aurelius-atlas-mcp` | MCP |
| 24.1 | The REST API advertises its auth metadata | `apps/aurelius-atlas-server` + `apps/aurelius-atlas-webapp` + `docker/` + root chart tests | AUT |
| 22.9 | Relationship details offer cards and a table view | `apps/aurelius-atlas-webapp` + `libs/angular/aurelius-atlas-ui` | DET, SPL, UIC |
| 23.2 | Store type aliases as vocabulary GUIDs | `specs/23-2-guid-type-aliases/` + `apps/aurelius-atlas-kafka-scanner` + `apps/aurelius-atlas-db-scanner` + `libs/python/aurelius-atlas-core` + `apps/aurelius-atlas-server` + `apps/aurelius-atlas-webapp` | TGA |
| 24.4 | The validate-entity API advertises its auth metadata | `apps/aurelius-atlas-validate-entity` + `apps/aurelius-atlas-webapp` + `docker/` + `apps/aurelius-atlas-mcp` (DD-1075/DD-1076 citation corrections) | VE |
| 24.2 | The data2model API advertises its auth metadata | `apps/aurelius-atlas-data2model` | DTM |
| 24.5 | Entity change events over SSE | `apps/aurelius-atlas-server` + `apps/aurelius-atlas-webapp` + `infra/redis` + `docker/` + `helm/` | RT |
| 24.6 | Event stream observability | `apps/aurelius-atlas-server` + `apps/aurelius-atlas-webapp` + `infra/redis` + `infra/observability` + `helm/` | EVT |
| 24.8 | Relationship change events | `apps/aurelius-atlas-server` + `apps/aurelius-atlas-webapp` + `libs/python/aurelius-atlas-core` | RCI |
