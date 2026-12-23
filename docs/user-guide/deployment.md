# Deploy to Kubernetes

Aurelius Atlas runs on Kubernetes and ships as Helm charts. This guide takes an empty cluster to a running
system. It covers the prerequisites, installation, verification, and the first administrators. It covers the two
shapes that the project tests: a local minikube cluster and a GKE cluster.

To run the server on one machine without a cluster, see
[Standalone Server](./standalone-server.md) instead.

## What you install

You install one Helm release into one namespace (default: `atlas`). The
`aurelius-atlas` umbrella composes nine component charts: the Atlas API, the
dashboard, four auxiliary APIs (the extractor, the lineage graph, the entity
validator, and the MCP front door that agents talk to), the Elasticsearch store,
the Keycloak issuer, and the observability stack. The umbrella also owns the
shared edge, the trust issuers, and the generated Secrets.

```mermaid
flowchart LR
    prep[Prepare the cluster] -->|helm install| live[System running]
    live -->|create administrators| users[People sign in]
    live -->|helm upgrade| live
```

Each cluster needs the prerequisites once, and every later change is an upgrade
of the same release.

!!! NOTE "The scanner charts are separate"

    The three batch scanner charts install as their own releases and never
    travel with the umbrella.

## Before you start

A cluster must carry a few things before the first install:

- `kubectl` bound to your cluster context, and Helm.
- cert-manager (CRDs and controller). The whole trust model depends on it.
- A GatewayClass named in `global.gateway.className`.
- trust-manager, whose trust namespace is your install namespace. Without it,
  the install fails on a missing `Bundle` resource.
- Pull Secrets for the private registries (`dhi.io` and `ghcr.io`) when the
  cluster cannot pull them anonymously.
- Public DNS records for each browser host when a public Let's Encrypt edge
  signs them, including `mcp.<domain>` when the dedicated MCP host is enabled.

!!! WARNING "Pick the domain now, because you cannot change it later"

    The Keycloak issuer URL derives from `global.domain`, and every token embeds
    that URL. After the system stores data, a domain change invalidates every
    token and every saved reference. Choose the final hostname before the first
    install. The same rule holds for `global.realm`.

!!! WARNING "In-cluster producers need the issuer's public name"

    With observability on, in-cluster jobs reach Keycloak by its public host
    (`auth.<domain>`), so that name must resolve to the Keycloak Service inside
    the cluster too. Minikube solves this with a CoreDNS rewrite, and GKE with a
    private Cloud DNS zone. On GKE with a public edge, this is a hard
    prerequisite, not an optimization.

## Choose an environment

An environment is a values overlay, not a separate chart. The repository ships
two tested overlays. Copy one, then set `global.domain` to your real domain.

| Overlay         | Gateway class                    | Edge trust                 | Hosts                     | For                         |
| --------------- | -------------------------------- | -------------------------- | ------------------------- | --------------------------- |
| `minikube.yaml` | `envoy-gateway`                  | chart self-signed          | `atlas.test` + subdomains | local/dev, in devcontainer  |
| `gke.yaml`      | `gke-l7-global-external-managed` | Let's Encrypt + private CA | your domain               | GKE (the documented target) |

The minikube and GKE overlays enable the dedicated MCP host. They contain these
explicit non-production placeholders:

- Minikube: `atlas-mcp.resourceUrl: https://mcp.atlas.test/`.
- GKE: `atlas-mcp.resourceUrl: https://mcp.atlas.example.com/`.

These are not production URLs. Real deployments replace them with their own full
absolute resource URLs. When you render GKE with the umbrella test values after
the overlay, later values win. Pass
`--set atlas-mcp.resourceUrl=https://mcp.atlas.example.com/` after those files to
keep the GKE placeholder. The stock umbrella value is empty and requires input.

On AKS, `helm/bin/deploy-aks.sh` prepares the cluster and installs the chart
from one settings file instead of an overlay. See [Deploy to AKS](deployment-aks.md).

On minikube, start `minikube tunnel` in a second terminal and point your hosts
file (`atlas.test` for the product, `auth.atlas.test`, `observability.atlas.test`,
and `mcp.atlas.test`) at `127.0.0.1`. The shipped overlay enables the MCP host.
On GKE, enable the
managed Gateway TLS APIs first: the Certificate Manager API is required or the
edge refuses TLS and health checks. The `gke.yaml` overlay already sets the
health check and the edge certificate key type GKE needs.

## Install

Install the published umbrella with your overlay. Set
`atlas-mcp.resourceUrl` to your full absolute MCP resource URL when `atlas-mcp`
is enabled. The chart requires this value and fails the render when it is empty.
It does not derive the value from `global.domain`.

Use the root URL of the dedicated MCP host, or the full URL of the deprecated
legacy `/mcp` surface. Do not configure both surfaces at the same time. The
current webapp nginx does not forward the legacy surface's metadata path. That
remains a known follow-up for a legacy deployment.

The published chart carries its component charts, so no extra step is needed.

```bash
helm install atlas oci://ghcr.io/aureliusenterprise/charts/aurelius-atlas \
    --version <chart-version> \
    -f <your-overlay>.yaml \
    --namespace atlas
```

To install from a repository checkout instead, resolve the component charts
first with `helm dep update helm`, then run `helm install atlas helm` with the
same flags.

Before you install a version, make sure that the chart carries the project's
publish signature (the same identity its images carry):

```bash
cosign verify ghcr.io/aureliusenterprise/charts/aurelius-atlas:<chart-version> \
    --certificate-identity-regexp '^https://github\.com/aureliusenterprise/aurelius-atlas/\.github/workflows/publish\.yaml@' \
    --certificate-oidc-issuer-regexp '^https://token\.actions\.githubusercontent\.com$'
```

The umbrella generates each credential (the Elasticsearch password, the Keycloak
admin and database passwords, the ingest client Secrets) at the first install,
then keeps it on every upgrade. Read one with `kubectl get secret`.

## Make sure that the install worked

The pods come up, then the edge and the issuer answer.

```bash
kubectl -n atlas get pods                          # all Running or Completed
kubectl -n atlas get gateway,gatewayclass,httproute
curl -k https://<domain>/api/atlas/admin/liveness
curl -k https://auth.<domain>/realms/aurelius-atlas    # issuer reachable
```

!!! TIP "Grafana panels stay blank for the first minute"

    On its first boot, Grafana downloads its Prometheus, Loki, and Tempo
    plugins, so panels answer `plugin.notRegistered` until that download ends.
    This is expected, not a broken setup.

## Create the first administrators

The shipped realm carries no users, so you create the first people through the
Keycloak admin API. Each admin surface reads a different part of the token. Give
a first account the roles for every admin surface that you want it to access.

| Door                 | Opens with the role of                                            |
| -------------------- | ----------------------------------------------------------------- |
| The Atlas API        | `aurelius-atlas-server` (`atlas-read`/`-write`/`-types`/`-admin`) |
| The Keycloak console | `realm-management` (`realm-admin`)                                |
| Grafana              | `grafana` (`admin` or `editor`)                                   |

Read the bootstrap admin credential, mint a token, then create the user with the
roles and a password it must change on first login.

```bash
KC=https://localhost:8444   # after: kubectl port-forward svc/atlas-keycloak 8444:8443
TOKEN=$(curl -sk -X POST "$KC/realms/master/protocol/openid-connect/token" \
    -d grant_type=password -d client_id=admin-cli \
    -d username="$(kubectl -n atlas get secret atlas-keycloak-admin -o jsonpath='{.data.user}' | base64 -d)" \
    -d password="$(kubectl -n atlas get secret atlas-keycloak-admin -o jsonpath='{.data.password}' | base64 -d)" \
    | tr ',' '\n' | sed -n 's/.*"access_token":"\([^"]*\)".*/\1/p')
USER=<username>
curl -sk -X POST "$KC/admin/realms/aurelius-atlas/users" -H "Authorization: Bearer $TOKEN" \
    -H 'Content-Type: application/json' -d "{
  \"username\": \"$USER\", \"enabled\": true,
  \"requiredActions\": [\"UPDATE_PASSWORD\"],
  \"clientRoles\": {\"grafana\": [\"admin\"],
    \"aurelius-atlas-server\": [\"atlas-read\", \"atlas-write\", \"atlas-types\", \"atlas-admin\",
      \"atlas-classifications\"]}
}"
```

!!! WARNING "A wrong role key fails with a 201"

    The `clientRoles` map is keyed by the client's name, not its id. A
    misspelled or id-keyed entry creates the user with no roles and still
    answers `201`. Read the user's role mappings back before you hand over the
    account.

A script that calls the Atlas API uses a service client and a
client-credentials token, not a person's password. The scanners and the
provisioning command already work this way, and the server accepts their tokens
by default.

## Sign in

Open the product at `https://<domain>` and sign in with the Keycloak
button. Open the observability stack at `https://observability.<domain>`. Its Grafana
login also runs through Keycloak, and only the `admin` or `editor` role of the
`grafana` client passes the role check. The generated `atlas-grafana-admin` Secret is
an account-recovery credential, for use only when the realm path is broken.

## Turn on tenancy (optional)

Tenancy is off by default, and the server then answers as Apache Atlas does. Set
`tenancy.enabled` and list your tenants in `tenancy.tenants` to switch it on.
Each tenant is a Keycloak organization with its own store. A provisioning hook
runs after every install and upgrade and leaves an existing tenant alone, so you
remove a tenant with the server's command, never by dropping it from the list.
To add a tenant with its people and a sample, use `helm/bin/tenant.sh`: see
[Add a Tenant on Kubernetes](./kubernetes-tenants.md). For the standalone
server, see [Add a Tenant](./standalone-tenants.md).

## Upgrade

Run the same install command as an upgrade. The umbrella keeps every live
credential, so an upgrade never rotates a password.

```bash
helm upgrade atlas oci://ghcr.io/aureliusenterprise/charts/aurelius-atlas \
    --version <chart-version> \
    -f <your-overlay>.yaml \
    --namespace atlas
```

## If the install gets stuck

!!! WARNING "A `--wait` install can hang the release"

    With `--wait` or `--atomic`, a workload that never reaches `Ready` burns the
    whole timeout and leaves the release at `pending-install`. Every later
    upgrade then fails with "another operation is in progress" until you clear
    it. Read `kubectl -n atlas get pods` and `helm history atlas -n atlas`, fix
    the cause, then `helm uninstall atlas -n atlas` and reinstall.

To remove the system:

```bash
helm uninstall atlas -n atlas
```

The issuer cannot be changed after its first boot. A fresh install on the same
domain re-creates the realm and the credentials from scratch. It does not recover
the previous data.

## Troubleshooting

| Symptom                                      | Likely cause and fix                                                                                                        |
| -------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| Pods stay `ImagePullBackOff`                 | The cluster cannot pull from `dhi.io` or `ghcr.io`. Create the pull Secrets named in [Before you start](#before-you-start). |
| Install fails with a missing `Bundle`        | trust-manager is absent, or its trust namespace is not the install namespace. See [Before you start](#before-you-start).    |
| A browser host's certificate stays `Pending` | DNS-01 cannot see the challenge in public DNS. Confirm the public DNS records.                                              |
| Panels answer `plugin.notRegistered`         | The first-boot plugin download is still running. Wait a minute, then reload the page.                                       |
