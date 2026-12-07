# helm/

The umbrella chart of the system (ADR 057), at the **workspace root**: the
umbrella deploys the whole system, so it sits next to the whole repo
(DD-292). Component charts live **next to the project they deploy** —
`apps/<app>/helm/`, `infra/<name>/helm/` (DD-290, ADR-066). Every chart in the tree is
a `helm/` directory; `charts/` is gone. Workspace-wide rules, including the
conversion workflow, live in the root `AGENTS.md`. Increment 10.1 is the
foundation (charts, plugin, CI); 10.2 landed the stateful charts
(elasticsearch, keycloak); 10.3a lands the app charts (server, webapp, the
three aux APIs) and the umbrella's Gateway-API edge; 10.3b is the
observability workloads; 10.4 secrets + publish; 10.5 cluster validation;
10.6 network segmentation.

## Layout

- `helm/` (this directory) — the umbrella `aurelius-atlas`: the edge
  (Gateway + HTTPRoutes), the trust issuers, the generated secrets, and the
  `global.*` contract (CHT-03). Its `environments/{minikube,gke}.yaml` are
  the tested environment overlays (CHT-04 — environment = values, never a
  chart fork).
- Component charts (the map; each project's `AGENTS.md` covers its own):
  `atlas-server` + `atlas-webapp` in `apps/aurelius-atlas-{server,webapp}/helm`,
  the three aux APIs in `apps/aurelius-atlas-{data2model,lineage-model,validate-entity}/helm`,
  the MCP front door in `apps/aurelius-atlas-mcp/helm` (21.2 — the aux chart
  shape without the credential join, DD-893),
  `atlas-elasticsearch` in `infra/elasticsearch/helm`, `atlas-keycloak` in
  `infra/keycloak/helm`, `atlas-observability` in `infra/observability/helm`.
- Every chart ships `tests/values.test.yaml` (its CHT-06 render inputs) and a
  `Chart.yaml` whose `version:`/`appVersion:` are release-managed (DD-288,
  `tools/plugins/chart-yaml-version-actions.ts`). A chart is **not a project**
  (DD-293): the plugin infers its targets onto the OWNING project (the chart
  dir's parent — the root project for the umbrella), keyed at the owner's
  root, and wires the composite release module there. The umbrella's
  `dependencies:` block doubles as its implicitDependencies on the owning
  projects (chart → `repository:` path → owner). No `*-chart` projects, no
  per-chart `project.json`.

## The values contract

Each chart declares the FULL `global.*` shape in its own `values.yaml` with
empty defaults, so it renders standalone; through the umbrella, Helm's
`global` merge passes the umbrella's values down, and the umbrella is the
source of truth. Deep access into a missing value map panics the Go template
(nil pointer) — a chart that reads `global.x.y` must ship the whole shape.
The contract: `namespace`, `labels`, `image{registry,namespace,tag,pullSecrets}`,
`storageClass`, `domain`, `realm` (CHT-74: the Keycloak realm every issuer URL
names and the Keycloak chart imports `files/<realm>.json` from — default
`aurelius-atlas`, first-boot-immutable like the issuer; `master` is the dev
escape hatch, DD-273; the KC chart additionally declares `hosts.{app,
dashboard}.host` for the realm asset's browser-host substitution, CHT-77,
CHT-135),
`issuer.url`, `dnsResolver`, and
`trust.issuerRef` (`{name, kind}` — the issuer every component `Certificate`
signs against; with `trust.createIssuer` on (the default) the umbrella
renders the chain itself — bootstrap self-signed `Issuer` → `isCA` root
`Certificate` → `ca` `Issuer` — all namespaced, because a `ClusterIssuer`
cannot read a CA Secret in the app namespace (DD-259); off means the
operator brings their own issuer).

Names: a release prefixes its charts (`<release>-<chart>`); the fullname
helper drops the prefix when the release name already starts with it, so the
release `atlas` keeps names bare (`atlas-server`) and service DNS matches
what the components' settings reference.

## The edge (CHT-29..32, 126..130)

`global.gateway.enabled` (default on) renders: one `Gateway` named after the
release, one HTTPS listener per **enabled browser host** (`global.hosts.*`
gated on the owning component's `enabled` — `aurelius-atlas.edge.listeners`
in `_helpers.tpl` builds the list once and `gateway.yaml`/`httproutes.yaml`
both loop the same `fromJsonArray`), and one HTTPRoute per listener with a
single coarse `backendRef` (DD-285 — no per-path split; the webapp's nginx is
the path router). TLS backends (`atlas-server`, `atlas-keycloak`) also get a
`BackendTLSPolicy` (v1) pinning `validation.caCertificateRefs` to the
`<release>-backend-ca` **ConfigMap** (CHT-127, DD-644 — GKE's Gateway
implementation resolves only ConfigMap refs; a Secret ref renders as
"no-valid-refs") and `validation.hostname` to the Service name — the Gateway
verifies the leaf the same way an in-cluster client does. The same ConfigMap
feeds any implementation that verifies backends. The chart does not render
that ConfigMap: it renders a cluster-scoped trust-manager `Bundle` named
`<release>-backend-ca` (`ca-bundle.yaml`, CHT-131, DD-652 — supersedes the
DD-644 hook Job) and the trust-manager controller (a cluster prerequisite,
runbook §0, installed with `app.trust.namespace` set to the release
namespace) owns and keeps the target ConfigMap in sync from the CA Secret —
cert-manager's ConfigMap injection does not work at the tested version, and
the CA bytes do not exist at template time. The
browser leaf
`atlas-edge-tls` covers
the app/dashboard/o11y hosts (CHT-135; the admin host joins it while the
operator door is on, CHT-165); the keycloak listener reuses
`<release>-keycloak-tls` (the keycloak chart owns that Certificate — never
re-issue another name for the same hostname, SAN duplication is not free),
or `<release>-keycloak-edge-tls` when an edge issuer is set (below; the
`aurelius-atlas.keycloakEdgeSecret` helper is the single mapping).
`atlas-collector-legacy` (CHT-31) is the webapp's browser-side OTLP token,
generated like every other credential (DD-254) and gated on either consumer.
`<release>-grafana-oauth` (CHT-83, 10.8) is the same two-consumer shape: the
realm import's `${GRAFANA_CLIENT_SECRET}` placeholder (keycloak chart, non-
master only) and the observability chart's `GF_AUTH_GENERIC_OAUTH_CLIENT_
SECRET`; disabling observability alone keeps it (the import still needs it),
master plus no-observability drops it.`<release>-server-client` (CHT-109, 10.12) is 6.1a's server-auth credential:
the realm import's `${ATLAS_SERVER_CLIENT_SECRET}` placeholder (both shipped
assets carry the client — master's since 6.1a/DD-250 — so this one is **not**
realm-gated, unlike grafana's) and the server chart's
`AURELIUS_ATLAS_SERVER_AUTH_CLIENT_SECRET` join. Either consumer (keycloak or
server) keeps it; disabling both drops it. Override with
`secrets.serverClient.clientSecret`.`<release>-validate-entity-client` (CHT-113, 12.7) is the validate-entity
app's service credential (VEV-04, DD-499): the master realm import's
`${VALIDATE_ENTITY_CLIENT_SECRET}` placeholder (the **master** asset carries
the client — the prod realm's join lands with 12.3 — so the import consumer is
realm-gated, unlike the server credential) and the app chart's
`AURELIUS_ATLAS_VALIDATE_ENTITY_SERVER_CLIENT_SECRET` join. The app alone
keeps it (a prod-realm cluster boots the leg without the realm client: the
mint is refused, VEV-06 answers 502); master's import alone keeps it; neither
consumer drops it. Override with `secrets.validateEntityClient.clientSecret`.
`<release>-otel-clients` is **realm-shaped** (CHT-88, DD-277, 10.9): the
hardened realm gets one key per ingest client id (`otel-atlas-server`, …,
each generated/preserved/overridden independently via
`secrets.otelClients.clients.<client-id>`), `master` keeps the single
`OTEL_INGEST_CLIENT_SECRET` key with `secrets.otelClients.secret` as its
override. The keycloak StatefulSet's import envs and every producer's
`OTEL_CLIENT_SECRET` join follow the same realm gate — keep the three
spellings and the asset's placeholders derived from one roster (the
umbrella suite pins them; `atlas-keycloak.otelClients` is the chart-local
copy).
`global.realm` is the one-value retarget for all of them (CHT-74):
chart-local `atlas-keycloak.realm.name=master` alone flips the Secret but
not the producers' joins, so a mixed render dangles — set `global.realm`
when retargeting.
The chart **never renders a GatewayClass** — it is a runbook prerequisite
(the cluster's Gateway API implementation is the deployment's choice).
`global.gateway.enabled=false` must take the edge cert with it (a leaf with
no listener is a dangling SAN). With the gateway on and no host resolving to
an enabled component, the render `fail`s — silence here is a misinstall.
The two-hop client-IP trust (DD-261/CHT-32): stock renders trust nothing
(loopback / empty); the `environments/*.yaml` name their pod CIDRs in
`atlas-webapp.nginx.trustedProxyCIDRs` and `atlas-server.forwardedAllowIps`.
That value composes into `AURELIUS_ATLAS_WEBAPP_REALIP_BLOCK` **on one line**
— it is `sed`-substituted into nginx at pod start, and a newline breaks the
substitution.
The browser trust split (CHT-126, DD-643): `global.gateway.edge.issuerRef`
(default `""`) names a public issuer for the browser leaves **only** — the
edge Certificate and the companion keycloak browser leaf move there, every
internal Service leaf stays on `global.trust.issuerRef` (a public CA cannot
mint `.svc.cluster.local`). `edge.certificate.privateKey.algorithm` picks
the key type of the browser leaves. Let's Encrypt counts new certificates
by name rather than by key type, so the value does not move that limit.
`ECDSA` gives a smaller and faster leaf that every current browser trusts,
and `""` keeps RSA 2048 and the stock render. Backend health checks
(CHT-128, DD-645): `global.gateway.healthCheck.enabled` (default off,
because `HealthCheckPolicy` is the GKE implementation's CRD) renders one
per TLS-backend listener with `config.type: HTTPS` and the values' path —
the plain-HTTP default probe never passes a TLS-only backend, and the LB
then answers 500s from a synthetic failure backend. The TLS Services
(webapp/server/keycloak) carry `appProtocol: HTTPS` on the https port
(CHT-129, DD-646) — the Gateway reads it to pick the backend wire protocol.

Helpers are chart-local by design (DD-290): each chart's `templates/_helpers.tpl`
carries the helpers its templates use, following the same naming convention
(`<chart>.fullname`, `<chart>.labels`, …). The convention is the dedupe, not a
shared library — a library chart is a component with no runtime, which is the
abstraction this tree rejects.

## The operator door (CHT-161..170, 10.21)

`global.hosts.admin.enabled` (default off, ADR 075's R10) renders one
oauth2-proxy pod (`deployment-operator-door.yaml`, two containers:
`observability-door` :4180 → Grafana, `console-door` :4181 → Keycloak) and
retargets the edge through it: the admin listener answers from the console
door, the o11y listener's backend becomes the observability door, and the
auth listener's HTTPRoute gains `/admin` + `/oauth2` prefix rules before its
catch-all (DD-977 — the one exception to DD-285's coarse rule; the door is
the path router for those two prefixes). One helper,
`aurelius-atlas.doorEnabled`, gates every consumer (workload, Secret,
listener, SAN, route split, edge-peer retarget, door policies, keycloak
peer), so a half-door render cannot exist. The credential Secret
(`<release>-operator-door`) brings its own `client-secret` (an identity
provider app lives outside the cluster — the render `fail`s without it) and
generates/preserves the `cookie-secret` (DD-980). Both containers mount the
`<release>-backend-ca` ConfigMap and pass `--provider-ca-file` +
`--use-system-trust-store=true`, which trusts the private serving CA and the
public IdP at once (DD-979). The door's two netpol legs ride 10.19's egress
contract: the Grafana dial gets its companion allow and the IdP's token
exchange gets the CHT-159 public-443 shape (DD-981). The keycloak chart
answers with `KC_HOSTNAME_ADMIN` + the full-URL `KC_HOSTNAME` pair while
`global.hosts.admin.enabled` (DD-982 — the issuer keeps reading the sign-in
host; verified on Keycloak 26.7), and its 8443 allow admits the door pods
behind `networkPolicy.peers.operatorDoor`. With health checks on, the door
Service carries one chart-made `/ping` policy and the per-listener loop
skips door-backed backends (DD-978). Runbook §0 names the prerequisites: a
public DNS record for the admin host and the identity-provider registration.

## Image digests and chart signing (CHT-92..97)

Every image block in every `values.yaml` carries a `digest` field and every
image helper branches on it: `<base>@<digest>` when set, `<base>:<tag>`
Otherwise — the digest always wins (CHT-92). The ten third-party dhi.io
pins carry **committed digests** (CHT-93): bump `tag` and `digest` together,
or `uv run python tools/images/chart_digests.py --check` (weekly workflow +
dispatchable refresh PR, CHT-96) fails CI's drift job. A new pin needs its
digest in the values file and in `conftest.PINNED` (the umbrella guard,
CHT-97, classifies every rendered image against that map). A pin whose
workload is default-off joins `conftest.DEFAULT_OFF_PINNED` too — the stock
render carries no image for it, and its edge scenario test asserts the
digest instead (10.21's `dhi.io/oauth2-proxy`).
stay tag-referenced** — their `digest: ""` is a deliberate non-pin (DD-278:
own tags are written only by the signed publish chain, and the published
chart version is immutable and cosign-signed), so keep those fields empty;
an operator override sets them per deployment. The same plugin infers
`helm-sign`/`helm-verify` (keyless cosign over the pushed OCI chart, the
image chain's identity contract, CHT-95) — publish.yaml runs the pair after
`helm-publish`; nothing bakes digests into the chart tree at release time.

## Network segmentation (CHT-60..73, 153..159)

Two owners, never overlapping (DD-271): the umbrella renders the namespace
default-denies (`<release>-deny-all-ingress` and, since 10.19, its mirror
`<release>-deny-all-egress`, both `podSelector: {}`) plus one browser-edge
allow per enabled listener (`<release>-edge-<host>`, the same
`edge.listeners` gate as the HTTPRoutes — no allow exists for an unrouted
backend); every chart renders only **additive** ingress allows for its own
pods, gated by its own `networkPolicy.enabled`. A chart's switch never
opens the namespace — the denies are the umbrella's alone.

The egress half is umbrella-owned (DD-966/967): beside the deny it
renders `<release>-allow-egress-dns` (CoreDNS on 53, UDP+TCP) and
`<release>-allow-egress-cluster` (this namespace's own pods, by
`kubernetes.io/metadata.name`), so the east-west chains need no per-chart
egress lists — NetworkPolicy opens traffic only when both directions
allow, so the ingress rules stay the gate. The one external path a stock
install opens is Grafana's first-boot plugin download (DD-657): the
observability chart renders the sole component-owned egress,
`<fullname>-grafana-plugins-egress` — 443/TCP to the public internet minus
private and link-local, Grafana pods only (CHT-159, DD-969); an air-gapped
cluster turns it off and prefills the plugin PVC. Beyond that nothing
legitimate dials out (DD-968), so `networkPolicy.egress.allowExternal`
ships empty. A future dial-out sets the hatch and adds a DD naming caller
and destination.

Peers join by **pod** labels — `app.kubernetes.io/name` is the chart-name
constant (`atlas-server`, never release-prefixed) and
`app.kubernetes.io/instance` the release; the observability workloads share
one name and split on `app.kubernetes.io/component`; the pullers and the
bundled Postgres carry fullname-derived name labels (release-prefixed under
a non-matching release). The Service-name joins (`atlas.service` et al.)
rename Services, not pods — never feed them a selector; renaming a peer for
a policy is `networkPolicy.peers.<peer>`. Policies are `<fullname>-ingress`
(one per chart workload-set), Ingress-only (the egress posture is the
umbrella's, DD-966), and the peer sets are the **verified call graph**: read them off
`helm template` renders, not from docs. Probe ports (collector 13133,
Keycloak management 9000) get no rule — kubelet and port-forward ride the
CNI's node path (CHT-71). `networkPolicy.gatewayNamespaces` (default `[]` =
all namespaces) pins the edge allows' source (DD-272). The contract suite
(`tests/test__charts_*.py`) names every rule id with exact peer sets and
ports — widen a rule and a named rule breaks.

## Gotchas (all hit, all verified on helm 4.3.1)

- `.helmignore` must NOT list `charts/` or `*.tgz` — Helm loads dependency
  archives through the same ignore rules, and the umbrella renders empty.
  `helm/.helmignore-shared` is the curated copy; keep the copies in sync.
- Block sequences: `- name: x` followed by siblings indented to the dash
  (2 columns) is malformed YAML — put the first key 2 columns right of the
  dash (`-   name:`), all siblings aligned.
- Go templates have no `nil` literal — "nil is not a command". Use `""` for
  absent.
- `range` over a missing key throws (nil pointer) — guard with `with`. Deep
  access (`index .Values "x"`).enabled`panics the same way when the map is
absent; read optional component blocks as`index .Values "x" | default dict`.
- On helm 4.3.1, `fromJson` **mis-decodes arrays of objects**: each element
  comes back as a string, so `{{ $l.name }}` fails with "can't evaluate field
  name in type interface {}". Use `fromJsonArray` for lists (elements are
  proper maps) and `index $l "key"` for field access. Single-object
  `fromJson` is fine.
- A chart's `required:` guard fires on BARE renders by design (CHT-02: the
  deployment supplies). Tests/CI pass the chart's `tests/values.test.yaml`.
- `Chart.lock` is committed; resolved dependency tarballs (`**/helm/charts/`)
  are gitignored — `helm dep update` regenerates them. The template/publish
  targets run it first, so a hand-edited component chart is picked up; a bare
  `helm template` against the umbrella is not.

## Adding a chart

1. Create `helm/` inside the owning project (`apps/<app>/helm/`); copy the
   nearest sibling chart's shape.
2. `Chart.yaml`: `name:` is the chart's name (Helm's, for the artifact and
   OCI repository); quote the `description` (an em-dash + colon breaks YAML);
   `version: 0.1.0`, `appVersion: "latest"` (the release rewrites both). No
   `project.json` — the plugin merges `helm-lint`/`helm-template`/
   `helm-config-scan`/`helm-publish`/`helm-sign`/`helm-verify` onto the
   owning project from the `Chart.yaml` glob (DD-293). `helm-config-scan`
   needs the explicit-executor form — Nx silently drops `command:`-sugar
   targets that carry `configurations` (DD-282).
   The owner needs no release config when it has a `pyproject.toml` (python.ts
   wires the composite module); chart-only owners (no pyproject) set
   `release.version.versionActions: tools/plugins/chart-yaml-version-actions.ts`
   in their `project.json`.
3. Register the component in the umbrella: `Chart.yaml` dependency
   (`version: "=0.1.0"`, `repository: "file://../<owner project>/helm"`,
   CHT-07 pin-equal) and values toggle — the dependency row doubles as the
   umbrella's implicitDependency on the OWNING project (DD-293: the release
   plan and the publish cascade speak in owner names).
4. Copy `helm/.helmignore-shared` to `<chart>/.helmignore`; add
   `tests/values.test.yaml`; run `npx nx run-many -t helm-lint helm-template`
   (CHT-06).

> [!NOTE]
> A standalone chart skips step 3 on purpose. The batch scanner charts
> (`apps/aurelius-atlas-{quality,kafka,db}-scanner/helm`, DD-508) deploy to
> customer environments on their own release cycle, so the umbrella never
> carries a dependency row for them: no `atlas-<name>.enabled` toggle, no
> umbrella values passthrough. They declare the full `global.*` contract with
> empty defaults (CHT-03) and publish to their own OCI repositories like every
> other chart. Nothing here provisions what they sign in with either: no
> scanner client enters the realm asset, and no scanner Secret enters the
> generated set (CHT-118/119, DD-509) — the deployment registers the client
> in its own issuer and places the credential Secret the chart's
> `auth.secretName` names.

## Removing a slice

A removable component's slice: its `helm/` directory, the umbrella's
dependency row, values toggle, host block, and secret block, and the
deployment reference's topology-table row. The umbrella's dependency row
doubles as its implicitDependency (DD-291), so removing it unwires the
cascade too. Removing a chart leaves its `Chart.lock` entry stale in the
umbrella — run `helm dep update helm` after.

## Commands

```bash
npx nx run-many -t helm-lint helm-template   # the CHT-06 gate
npx nx run-many -t helm-config-scan          # Trivy misconfig scan (DD-282; CI runs -c sarif)
npx nx run <owner-project>:helm-template     # one chart (on its owner, DD-293)
helm template atlas helm -f helm/environments/minikube.yaml -n atlas
helm dep update helm                         # refresh snapshots (gitignored)
```
