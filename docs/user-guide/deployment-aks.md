# Deploy to AKS

Use `helm/bin/deploy-aks.sh` to install Aurelius Atlas on Azure Kubernetes Service. The script prepares the
cluster, installs the chart, and waits until the edge answers with a Let's Encrypt certificate. Read
[Deploy to Kubernetes](deployment.md) first. This page covers only what is specific to AKS.

## What the script does

Each step reads the cluster first and changes it only when something is missing
or different. You can therefore run the script again at any time, and steps
already in place are left alone.

| Step            | What it ensures                                                                             |
| --------------- | ------------------------------------------------------------------------------------------- |
| `preflight`     | The tools, the kubectl context and the `az` login; reads the DNS resolver and pod CIDR      |
| `render`        | The chart renders with your settings; reads the browser host names from the render          |
| `namespace`     | The install namespace exists                                                                |
| `envoy-gateway` | Envoy Gateway, the Gateway API implementation that serves the edge                          |
| `public-ip`     | A static public IP in the cluster's node resource group                                     |
| `gatewayclass`  | The GatewayClass `envoy-gateway`, which puts every Gateway of the class on that one IP      |
| `trust-manager` | trust-manager, with your install namespace as its trust namespace                           |
| `cert-manager`  | Gateway API support, and the browser host names pointed at the public IP for its self-check |
| `pull-secrets`  | The `dhi-pull` and `ghcr-pull` Secrets                                                      |
| `coredns`       | `auth.<domain>` resolves to the Keycloak Service inside the cluster                         |
| `http-edge`     | A port-80 Gateway for Let's Encrypt challenges and the redirect to https                    |
| `issuer`        | Your Let's Encrypt ClusterIssuer validates over HTTP-01 through that Gateway                |
| `dns`           | Every browser host name resolves publicly to the public IP                                  |
| `release`       | The chart is installed with the settings; a chart from this checkout also when it changed   |
| `realm-theme`   | The live realm names the Aurelius theme and offers English and Dutch                        |
| `verify`        | Both browser certificates are issued and the site and the issuer answer over trusted HTTPS  |

!!! NOTE "Before you start"

    The cluster needs cert-manager and a Let's Encrypt ClusterIssuer that uses
    the ACME HTTP-01 challenge. Your machine needs `kubectl`, Helm 3.13 or
    newer, `az` (logged in), `dig`, `curl` and `python3` with PyYAML.

## Fill in the settings

All settings live in one file. Copy the example, then fill it in:

```bash
cp helm/environments/aks.env.example helm/environments/aks.env
```

| Setting                                | What to put there                                                                                                                                              |
| -------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `KUBE_CONTEXT`                         | Your kubectl context; the script never switches your current one                                                                                               |
| `AKS_RESOURCE_GROUP`, `AKS_CLUSTER`    | Where the cluster lives in Azure                                                                                                                               |
| `DOMAIN`                               | The final domain; `auth.` and `observability.` are added to it                                                                                                 |
| `MCP_RESOURCE_URL`                     | Required full absolute URL of the deployment's one public MCP surface. The script copies it to `atlas-mcp.resourceUrl` without a `DOMAIN` fallback             |
| `MCP_HOST_ENABLED`                     | `true` publishes the dedicated `mcp.<domain>` host and needs its DNS record. Use `false` with an explicit legacy `/mcp` resource URL                           |
| `CHART_VERSION`                        | The published chart version to install; ignored when `CHART=helm`                                                                                              |
| `CLUSTER_ISSUER`                       | The name of your Let's Encrypt ClusterIssuer                                                                                                                   |
| `DHI_USER`, `DHI_TOKEN`                | A Docker Hub username and access token, for the hardened base images                                                                                           |
| `GHCR_USER`, `GHCR_TOKEN`              | A GitHub username and classic token with `read:packages`                                                                                                       |
| `SERVER_IMAGE_TAG`, `WEBAPP_IMAGE_TAG` | Optional image tags for the server and the webapp; empty takes the chart's version                                                                             |
| `EMBEDDER_ENABLED`                     | `true` runs the embedder, so the search can search by meaning (the Meaning and Both modes); it takes 2 to 4 GiB of memory. Off, those modes fall back to Words |
| `EMBEDDER_IMAGE_TAG`                   | Optional image tag for the embedder; empty takes the chart's version                                                                                           |
| `DEFAULT_SEARCH_MODE`                  | The search mode a browser starts with: `words`, `semantic` (Meaning) or `hybrid` (Both). Empty follows the embedder: `hybrid` when it runs, `words` otherwise  |

`MCP_RESOURCE_URL` is required. The example sets this placeholder and enables the
dedicated host:

```bash
MCP_RESOURCE_URL=https://mcp.azure.aurelius-atlas.com/
MCP_HOST_ENABLED=true
```

The resource URL is a non-production placeholder, not a production URL. Replace it
with your deployment's full absolute MCP resource URL. Use the dedicated host root
when `MCP_HOST_ENABLED=true`. For the deprecated legacy `/mcp` surface, supply that
surface's full URL and set `MCP_HOST_ENABLED=false`. Configure one surface, not
both. The script never derives the URL from `DOMAIN`.

The current webapp nginx does not forward the legacy surface's metadata path.
That remains a known follow-up for a legacy `/mcp` deployment.

`aks.env` is gitignored because it holds the registry tokens. The script uses
the tokens only to create a pull Secret that is missing.

!!! WARNING "The script replaces the ClusterIssuer's solvers"

    After the `issuer` step, the ClusterIssuer validates only through the
    Gateway. Its ACME account stays, but any other solver it had, such as an
    NGINX ingress, is removed. If other certificates rely on that solver, create
    a separate ClusterIssuer for Aurelius Atlas and name it in `CLUSTER_ISSUER`.

## Run it

Check first. `check` changes nothing and reports each step as `ok`,
`WOULD CHANGE` with the reason, or `BLOCKED`:

```bash
helm/bin/deploy-aks.sh check
```

Then apply:

```bash
helm/bin/deploy-aks.sh apply
```

The first `apply` stops at the `dns` step and prints the public IP. Create an A
record for each browser host at your DNS provider, pointing at that IP, then run
`apply` again. It installs the chart and waits, up to about 20 minutes, for the
certificates and the site.

!!! TIP "Why the script stops at DNS"

    Let's Encrypt limits failed validations per host name. The script checks the
    records against a public resolver and installs nothing until every name
    points at the public IP, so Let's Encrypt never sees a failed challenge.

!!! NOTE "A chart from this checkout is upgraded when its templates change"

    With `CHART=helm` the version number stays the same while the templates
    change, so the `release` step also compares what an upgrade deploys (a server-side dry run) with the installed
    release. Run `helm dep update helm` first. Otherwise, the comparison uses the old copies of the component
    charts.

!!! NOTE "The `realm-theme` step needs a chart with the theme"

    Keycloak imports the realm file only at first boot, so an install made
    before increment 10.18 keeps a realm without the Aurelius theme. The step
    sets it on the running Keycloak. It reports `BLOCKED` while the installed
    chart does not ship the theme yet, because a realm that names a missing
    theme breaks the sign-in page.

When `verify` reports `ok`, create the first administrators as
[Deploy to Kubernetes](deployment.md#create-the-first-administrators) describes.

## Why the edge is set up this way

The chart's Gateway listens only on port 443, but the HTTP-01 challenge arrives
on port 80. The script therefore adds a second Gateway on port 80 and has Envoy
merge both onto one public IP. Let's Encrypt reaches the challenge on port 80,
and browsers reach the site on port 443, at the same address.

```mermaid
graph LR
    B[Browser] -->|443| IP[Public IP: Envoy]
    LE[Let's Encrypt] -->|80| IP
    IP -->|chart Gateway| A[Atlas, Keycloak, Grafana]
    IP -->|http-edge Gateway| S[ACME solver]
```

One public IP serves both Gateways, so one A record per host covers the site and
its certificate.

??? QUESTION "Why does cert-manager get host aliases?"

    Before it asks Let's Encrypt to validate, cert-manager fetches the challenge
    itself from inside the cluster. Inside the cluster, `auth.<domain>` resolves
    to the Keycloak Service, which has no port 80. The self-check fails because the service has no port 80.
    The host aliases send cert-manager alone to the public IP for the browser
    host names. Every other pod keeps the in-cluster answer.

## Troubleshooting

| Symptom                                                  | Likely cause and fix                                                                                                                                                                 |
| -------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `dns` stays `BLOCKED` after you set the records          | The provider has not published them yet, or a resolver still caches the old answer. Ask the provider's name server directly.                                                         |
| Pods stay `ImagePullBackOff` on `dhi.io` images          | `dhi-pull` holds the wrong credential, for example a GitHub token. dhi.io needs a Docker Hub username and token.                                                                     |
| `trust-manager` is `BLOCKED`                             | trust-manager serves another namespace. It reads from one namespace per cluster, so the script does not move it.                                                                     |
| `verify` times out with the certificates `Ready`         | A workload is not running yet. Read `kubectl -n atlas get pods` and the events of any pod that is not `Running`.                                                                     |
| The search warns that search by meaning is not available | `EMBEDDER_ENABLED` is not `true`, or the embedder pod is not ready yet. Turn it on and run `apply`; then pick Meaning or Both again in the settings, since the warning stored Words. |
| The site and the issuer answer `500`, Grafana `200`      | trust-manager lost its Role in the namespace, for example after the namespace was deleted. Run `apply` again: the `trust-manager` step restores it.                                  |

To replace a pull Secret, apply a new one over it. The pods pick it up on their
next pull:

```bash
kubectl -n atlas create secret docker-registry dhi-pull --docker-server=dhi.io \
    --docker-username=<user> --docker-password=<token> \
    --dry-run=client -o yaml | kubectl -n atlas apply -f -
```
