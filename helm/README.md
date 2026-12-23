# helm/

The umbrella Helm chart of Aurelius Atlas (ADR 057). Each deployable component
owns a chart — the container image, ports, probes, settings, and identity of
that component — and the chart lives **next to the project it deploys**
(`apps/<app>/helm/`, `infra/<name>/helm/`, DD-290, ADR-066). This directory holds the
`aurelius-atlas` umbrella — the one chart without an owning project — which
composes them into one installable system: the edge (Gateway API), the trust
model (cert-manager issuers), the generated Secrets, and the `global.*`
values contract every chart reads.

The system's shape — topology, environments, trust, secrets, versioning — is
documented in the
[deployment reference](../docs/architecture/deployment/index.md);
the install sequence in the
[runbook](../docs/architecture/deployment/runbook.md).
On AKS, `bin/deploy-aks.sh` runs that sequence from one settings file
(`environments/aks.env.example`); see the
[AKS guide](../docs/user-guide/deployment-aks.md). `bin/tenant.sh` adds a
tenant with its people on any cluster with tenancy on; see
[Add a Tenant on Kubernetes](../docs/user-guide/kubernetes-tenants.md).

## The MCP resource URL carrier

The umbrella carries the MCP front door's public resource URL as
`atlas-mcp.resourceUrl`. The stock value is `resourceUrl: ""`, an empty required
placeholder. It is not a production default or fallback. The component chart's
`resourceUrl` is required in the same way. Neither chart derives the value from
`global.domain`.

The stock umbrella and its test values leave `global.hosts.mcp.enabled` at its
existing default, `false`. The minikube and GKE overlays enable it explicitly.

The deployment supplies one full absolute URL for its one public MCP surface.
Use the dedicated host root when that surface is enabled, or the full URL of the
deprecated legacy `/mcp` surface. Do not configure both surfaces at the same
time. A legacy deployment must also handle the fact that the current webapp
nginx does not forward its metadata path.

Every render path supplies this value explicitly when `atlas-mcp` is enabled:

- The component chart's `apps/aurelius-atlas-mcp/helm/tests/values.test.yaml`
  supplies `resourceUrl: https://mcp.atlas.test/`.
- The umbrella test values in `helm/tests/values.test.yaml` use the non-production
  placeholder `atlas-mcp.resourceUrl: https://mcp.atlas.test/`.
- `helm/environments/minikube.yaml` enables `global.hosts.mcp.enabled` and uses
  `atlas-mcp.resourceUrl: https://mcp.atlas.test/`.
- `helm/environments/gke.yaml` enables `global.hosts.mcp.enabled` and uses
  `atlas-mcp.resourceUrl: https://mcp.atlas.example.com/`.
- The AKS example settings file supplies `MCP_RESOURCE_URL` as
  `https://mcp.azure.aurelius-atlas.com/` and `MCP_HOST_ENABLED=true`. The
  script copies `MCP_RESOURCE_URL` verbatim into `atlas-mcp.resourceUrl`.

These values are explicit non-production placeholders. Real deployments replace
them with their own full absolute resource URLs. An empty component or umbrella
value fails the chart template render. See the
[MCP application README](../apps/aurelius-atlas-mcp/README.md) for MCP-41, MCP-42,
and the discovery behavior.

## Contents

| Chart                   | Lives in                                   | What it ships                                         |
| ----------------------- | ------------------------------------------ | ----------------------------------------------------- |
| `aurelius-atlas`        | `helm/` (here)                             | Umbrella: edge, trust, secrets, global contract       |
| `atlas-server`          | `apps/aurelius-atlas-server/helm`          | The Atlas REST API (FastAPI on Elasticsearch)         |
| `atlas-webapp`          | `apps/aurelius-atlas-webapp/helm`          | The Atlas dashboard (nginx + Angular, `/config.json`) |
| `atlas-data2model`      | `apps/aurelius-atlas-data2model/helm`      | Natural-language → model API                          |
| `atlas-lineage-model`   | `apps/aurelius-atlas-lineage-model/helm`   | Lineage graph API                                     |
| `atlas-validate-entity` | `apps/aurelius-atlas-validate-entity/helm` | Entity validation API                                 |
| `atlas-mcp`             | `apps/aurelius-atlas-mcp/helm`             | The MCP front door and its public resource setting    |
| `atlas-embedder`        | `apps/aurelius-atlas-embedder/helm`        | The embedder for search by meaning (off by default)   |
| `atlas-elasticsearch`   | `infra/elasticsearch/helm`                 | Elasticsearch 9 (the system's one store)              |
| `atlas-keycloak`        | `infra/keycloak/helm`                      | Keycloak (the one issuer) + bundled Postgres          |
| `atlas-observability`   | `infra/observability/helm`                 | OTel collector, Prometheus, Loki, Tempo, Grafana      |

Quick start (prerequisites and the full sequence in the runbook; commands run
from the repository root):

```bash
helm dep update helm
helm install atlas ./helm \
    -f helm/environments/minikube.yaml --namespace atlas
```

Contributors: read [`AGENTS.md`](AGENTS.md) first — the values contract, the
gotchas, and how to add or remove a chart.
