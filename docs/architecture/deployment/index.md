# Deployment

Aurelius Atlas ships as [Helm charts](../adr/057-the-system-ships-as-helm-charts-that-a-deployment-installs.md):
one chart per deployable component. An umbrella chart composes them, and a
deployment installs the umbrella. This page describes what runs, how the
components are wired, and what a deployment owns. The [runbook](runbook.md)
gives the step-by-step installation.

## Topology

Everything runs in one namespace (default: `atlas`), behind one Gateway API
edge, on one OIDC issuer:

```mermaid
flowchart LR
    browser([Browser]) -->|HTTPS| gw[Gateway<br/>edge]
    gw -->|"/api, TLS"| server[atlas-server]
    gw -->|"app host /, TLS"| webapp[atlas-webapp<br/>nginx]
    gw -->|"auth host, TLS"| keycloak[atlas-keycloak]
    gw -.->|o11y host, optional| grafana[Grafana]

    server --> es[(atlas-elasticsearch)]
    server --> keycloak
    webapp -.->|browser tokens| keycloak
    subgraph aux [Auxiliary APIs]
        d2m[atlas-data2model]
        lm[atlas-lineage-model]
        ve[atlas-validate-entity]
        mcp[atlas-mcp<br/>/ front door]
    end
    aux --> keycloak
    d2m & lm & ve --> es
    webapp -->|"/lineage-model, /validate-entity, /mcp legacy"| aux
    mcp -->|caller's token| server
    mcp --> ve
    server --> coll[atlas-observability<br/>collector]
    d2m & lm & ve --> coll
    webapp -.->|OTLP web| coll
    coll --> prom[(Prometheus)]
    coll --> loki[(Loki)]
    coll --> tempo[(Tempo)]
    prom & loki & tempo --> grafana
```

The table lists the components and their charts.

| Chart                   | Component                                               | Port      | Notes                                                                               |
| ----------------------- | ------------------------------------------------------- | --------- | ----------------------------------------------------------------------------------- |
| `atlas-server`          | The Atlas REST API (FastAPI)                            | 21000/TLS | TLS mandatory in-cluster (SRV-06)                                                   |
| `atlas-webapp`          | The Atlas dashboard (nginx serving the Angular build)   | 8080/TLS  | TLS to the last hop (DD-270); `/config.json` resolved at bootstrap (SHL-02)         |
| `atlas-data2model`      | Natural-language → model API                            | 21001     | audience/client per chart values                                                    |
| `atlas-lineage-model`   | Lineage graph API                                       | 21002     | as above                                                                            |
| `atlas-validate-entity` | Entity validation API                                   | 21003     | as above                                                                            |
| `atlas-mcp`             | MCP front door for agents (ADR 072)                     | 21005     | no service identity (DV-208); serves `/`; the webapp proxies legacy `/mcp` (DD-894) |
| `atlas-elasticsearch`   | Elasticsearch 9 — the system's one store                | 9200/TLS  | single-node now, HA later                                                           |
| `atlas-keycloak`        | Keycloak — the one issuer (ADR 007), bundled Postgres   | 8443      | issuer URL is immutable once entities exist                                         |
| `atlas-observability`   | OTel collector + Prometheus, Loki, Tempo, Grafana       | 4317–4321 | the three ingest legs (DD-193/196/202)                                              |
| `aurelius-atlas`        | Umbrella: edge, trust, secrets, the `global.*` contract | 443       | composes the nine charts above                                                      |

Each component chart lives next to the project it deploys
(`apps/<app>/helm/`, `infra/<name>/helm/`, DD-290, ADR-066). The umbrella
`aurelius-atlas` is the only chart without an owning project. It sits at the
workspace root in `helm/` (DD-292). Helpers are chart-local. The naming
convention avoids duplication. There are no library charts.

## The MCP public surface

Each deployment has one public MCP resource identifier. An OAuth client uses a
`401` discovery challenge and an anonymous RFC 9728 metadata document to find the
authorization server (MCP-41, MCP-42). DD-1058 records the additional anonymous
route as Proposed.

The deployment selects either the dedicated MCP host or the deprecated legacy
path-based surface. It must not advertise both identifiers at the same time. The
current webapp proxy does not forward the legacy surface's metadata path. That
surface retains a known deployment follow-up.

The [deploy to Kubernetes guide](../../user-guide/deployment.md) and
[AKS guide](../../user-guide/deployment-aks.md) give the configuration steps.

## Scanner charts install on their own

The three batch scanner charts are standalone. A deployment installs each one
as its own release. The umbrella never carries them (DD-508).

| Chart                   | Scanner                                 | Workload |
| ----------------------- | --------------------------------------- | -------- |
| `atlas-quality-scanner` | The data-quality scan over file sources | CronJob  |
| `atlas-kafka-scanner`   | The Kafka broker topic scan             | CronJob  |
| `atlas-db-scanner`      | The relational database reflection      | CronJob  |

A scanner chart declares the full `global.*` contract with empty defaults, so
it renders alone (CHT-03). It needs three values from the deployment:

- The catalogue URL (`catalogue.serverUrl`).
- The issuer, from `global.issuer.url` or `global.domain`.
- A client credential in the Secret `<release>-scanner-clients`, under the
  scanner's client-id key (CHT-116).

The deployment registers the scanner's client in its own issuer and places
that Secret itself. No shipped chart registers a scanner client or generates
its credential, because the scanners read customer systems (CHT-118/119,
DD-509).

Register one confidential client per scanner. Name it with the chart's
`auth.clientId` default. Give its service account `atlas-read` and `atlas-write`
on the `aurelius-atlas-server` client. The server accepts a scanner's token by
default. Its `auth.audiences` default names the scanner clients (CHT-120).

The deployment supplies its own schedule. `schedule` is required, so the chart
never scans on a clock nobody picked (CHT-115).

TLS and telemetry are supported but optional (CHT-117, CHT-125). A private CA
arrives through `trust.caSecretName`. A name mounts the Secret. The job
verifies the issuer, the catalogue, the Kafka broker, and an OTLP collector
with it. No name keeps the image's system trust.

The OTLP export is a `telemetry` block, off by default. A batch job exports a
handful of spans per run. When enabled, it names the collector
(`telemetry.endpoint`) and, by default, mints an ingest token with the job's
own client credential. Set `telemetry.auth.enabled: false` for a collector
that asks for no credential.

In both cases, the chart generates nothing. Every credential and CA stays with
the deployment (DD-511).

## The values contract

The umbrella owns what no component can (CHT-03): the edge, the trust
issuers, the generated secrets, and the `global.*` block every chart reads.
This includes the namespace, domain, image registry, image namespace, image
tag, pull secrets, storage class, issuer URL, and per-component enable toggles.

A component chart declares the same `global.*` shape in its own `values.yaml`
with empty defaults, so it renders standalone. Through the umbrella, Helm's
`global` merge passes the umbrella's values down. The umbrella is the source
of truth.

Chart names in a cluster are `<release>-<chart>`. The release `atlas` keeps
them bare (`atlas-server`, `keycloak`, and so on), so service DNS matches what
the components' settings reference.

## Environments are values, not forks

CHT-04: **no chart names a cloud provider.** An environment is a values
overlay. The two shipped overlays are the tested shapes:

- `helm/environments/minikube.yaml` for devcontainer/minikube: the
  `envoy-gateway` GatewayClass, a self-signed issuer, and `*.atlas.test` hosts
  through `minikube tunnel`.
- `helm/environments/gke.yaml` for GKE, the documented target: the GKE Gateway
  class, `standard-rwo` storage, and the org's ACME/CA issuer.

CI renders every chart against both overlays on every change (CHT-06). This
makes "renders on a stock cluster" a gate, not a hope.

## Tenants

Tenancy is off by default, and the server answers as Apache Atlas does. The
server chart's `tenancy.enabled` turns it on (ADR 063, WPT-08). Each request
then acts in the one Keycloak organization its token names, with that
tenant's own indices and background work.

Each tenant listed in `tenancy.tenants` is provisioned by a hook Job after
every install and upgrade. A tenant already there is left as it is (DD-579).
Remove a tenant only with the server's command, `python -m
aurelius_atlas_server.provisioning remove <alias>`. Never remove it by
dropping it from the list.

The command keeps the realm in step as the client
`aurelius-atlas-provisioning` (DD-600). It manages the tenant's organization,
its six role groups, the operators as read members of each tenant that
trusts them, and the rights of each tenant's administrators over its role
groups (DD-602).

A CronJob runs `operators` every 15 minutes, so an operator who joins or
leaves is in step with every tenant (`tenancy.operatorSync.schedule`). A
tenant's members join through a platform administrator or by invitation.
Keycloak does not yet let a tenant administrator list them without reading
every user of the realm.

## Trust

cert-manager signs every certificate (DD-286, corrected by DD-259). The
default posture is the chart-created private root. A self-signed bootstrap
`Issuer` signs one CA `Certificate`. Its Secret is
`global.trust.caSecretName`.

A CA-type `Issuer` of that CA signs every leaf. It is namespaced because a
`ClusterIssuer` cannot read a CA Secret the chart writes into the app
namespace. Every certificate descends from one root, and each component's
mounted `ca.crt` verifies every peer.

A production deployment brings its own issuer (`global.trust.createIssuer: false`,
`issuerRef` to the org's, typically a `ClusterIssuer`) and either the CA secret
name or a literal CA bundle.

**The Keycloak issuer URL is immutable once entities exist.** Tokens embed
the issuer. Changing `global.domain` or `global.issuer.url` after data is
written invalidates every token and every saved reference. Pick the hostname
at first install.

## Secrets

The charts create plain Kubernetes Secrets at deploy time (DD-287). The
umbrella `randAlphaNum`-generates each credential once and _preserves_ it on
upgrade via `lookup`. An upgrade never rotates a live password.

Values may pin a secret explicitly. A deployment that manages secrets with
External Secrets or Vault passes the names in and sets the generator off.

The webapp's legacy dashboard token is browser-reachable by design (DD-239).
Treat it as a public client's secret.

## Prerequisites a deployment installs

The charts install the system, not the cluster. Before the first install, see
the runbook step by step:

1. **cert-manager** (CRDs and controller). The trust model depends on it.
2. **A GatewayClass** for `global.gateway.className`: Envoy Gateway on
   minikube, GKE Gateway on GKE, or any conformant implementation elsewhere.
3. **Pull secrets** when the registries are private: `dhi.io` for the hardened
   base images' registry mirrors and `ghcr.io` for the system's own
   images/charts. Pass them as `global.image.pullSecrets`.

## Versioning

The chart version is the release semver. `appVersion` is the image tag
(`v1.2.3`), so a chart installed by version resolves its component's image by
default (DD-288).

The umbrella pins its component charts `=x.y.z` to its own version. `helm package -u`
embeds the component tarballs. The published umbrella _is_ the tested
combination. Charts publish as OCI artifacts beside the images:
`oci://ghcr.io/aureliusenterprise/charts/<chart>`.
