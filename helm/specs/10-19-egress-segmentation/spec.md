# 10.19 Egress segmentation

- **Status:** in review
- **Pull request:** (this PR)
- **Records:** CHT-153 to CHT-159 (adds), DD-966 to DD-969 (adds). Relies on
  10.6 (CHT-60, CHT-70, CHT-72) and supersedes CHT-73.

## Scope

10.6 segmented **ingress** only. Every policy it shipped is
`policyTypes: [Ingress]`, and CHT-73 made open egress a deliberate choice
("a deny-by-default-egress posture is a cluster-policy decision, not a
chart one"). That left one gap: a pod in the `atlas` namespace can dial the
GCE metadata server (`169.254.169.254`) and the public internet. Today that
is latent, because no `atlas` service account carries a Workload Identity
binding, so the metadata token has no real grant. It becomes a live lateral
path the day a GCS or Secret Manager binding is added.

A sibling deployment, the `aurelius-search` MCP stack on the same
atlas-dev cluster, isolates **both** directions: a namespace-wide
`default-deny-egress` plus a DNS allow, and it holds with no external
egress path at all. This increment brings the same posture to the chart.
It is a deployment-plane increment (no Atlas behaviour, no REST surface).

This increment delivers:

- A namespace-wide `default-deny-egress` policy in the umbrella
  (`helm/templates/networkpolicy.yaml`, beside the existing
  `atlas-deny-all-ingress`), gated on the same `networkPolicy.enabled`
  (CHT-153).
- A DNS egress allow so name resolution survives the deny
  (`kube-system`/`kube-dns`, UDP and TCP 53) (CHT-154).
- An in-cluster egress allow (the namespace's own pods, by the
  `kubernetes.io/metadata.name` label) so the east-west chains that 10.6
  already segments on ingress keep working without per-peer enumeration
  (CHT-155).
- A documented extension point, `networkPolicy.egress.allowExternal`, that
  renders `ipBlock` egress rules for a deployment that later needs outbound
  traffic. It ships empty, so the only external path a stock install opens
  is Grafana's plugin catalog (CHT-157, CHT-159).
- Grafana's plugin-catalog egress, owned by the observability chart: the
  bundled plugins download at first boot (DD-657), so the stock install
  ships that one public path (443/TCP, private and link-local excepted)
  and an air-gapped cluster turns it off (CHT-159).

This increment does **not** deliver: per-component egress allow-lists (the
in-cluster blanket rule replaces them, DD-967), a separate `networkPolicy.egress.enabled`
knob (the egress half rides `networkPolicy.enabled`, DD-966), or changes
to the ingress policies 10.6 shipped. It changes no compose stack: policies
are cluster-only resources and the dev shapes stay byte-identical.

## Semantics

The egress model follows the 10.6 principle that the namespace contract
belongs to the umbrella and component policies are purely additive. Here the
whole egress half sits in the umbrella: the deny, the DNS allow, and the
in-cluster allow all apply to every pod in the namespace with one
`podSelector: {}` set, so no component chart gains a policy file.

A NetworkPolicy is **stateful**. The return traffic of an allowed ingress
flows even under a deny-all-egress, and the reply to a DNS query flows once
the query itself is allowed. That is why the Gateway health checks (which
arrive as ingress from Google's ranges and ride `gatewaySourceRanges`) and
the DNS replies need no egress rule of their own.

| Id      | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| ------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CHT-153 | The umbrella renders exactly one namespace-wide egress default-deny (`<release>-deny-all-egress`, `podSelector: {}`, `policyTypes: [Egress]`, no egress rules) while `networkPolicy.enabled` (default true). No component chart renders an egress default-deny. It is the mirror of CHT-60 on the other direction.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| CHT-154 | The umbrella renders one DNS egress allow (`<release>-allow-egress-dns`, `podSelector: {}`, one egress rule) so pods resolve names under the deny: the rule targets `kube-system`/`kube-dns` (a `namespaceSelector` on `kubernetes.io/metadata.name: kube-system` plus a `podSelector` on `k8s-app: kube-dns`) on port 53 over both UDP and TCP. DNS is the one egress path every pod needs, so it is not opt-in.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| CHT-155 | The umbrella renders one in-cluster egress allow (`<release>-allow-egress-cluster`, `podSelector: {}`) that admits egress from any namespace pod to the namespace's own pods, by a `namespaceSelector` on `kubernetes.io/metadata.name` equal to the rendered namespace (`global.namespace` or the release namespace). It keeps the east-west chains (server to store, the producer legs, Keycloak to its Postgres, the pullers to the issuer Service) working without naming each peer. Ingress still gates which of those a peer accepts, so the blanket adds no reach the ingress allow-lists did not already grant (DD-967).                                                                                                                                                                                                                                                                                                          |
| CHT-156 | A stock install opens exactly one external egress path: the Grafana plugin-catalog rule of CHT-159. With `networkPolicy.egress.allowExternal` empty (default), the umbrella itself renders no `ipBlock` rule, and no pod other than Grafana reaches `169.254.0.0/16` (the metadata server) or any public address. The verification that Grafana's catalog download is the only legitimate dial-out (the issuer hairpin resolves to the Keycloak Service in-cluster, the observability targets are `static_configs`, and no pod pulls a model at run time) is stated in DD-968 and re-checked by the acceptance hand check.                                                                                                                                                                                                                                                                                                                |
| CHT-157 | `networkPolicy.egress.allowExternal` (default `[]`) names `ipBlock` destinations, and the umbrella renders them as extra egress rules on a separate `<release>-allow-egress-external` policy for every pod. The list is empty by default, so a stock render carries only the CHT-159 catalog path. An operator who later needs outbound traffic for one workload sets a destination here rather than editing a template. The key mirrors `gatewaySourceRanges` in shape.                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| CHT-158 | `networkPolicy.enabled=false` removes the egress policies beside the ingress ones (this extends CHT-72) — the umbrella's denies, allows, and `allowExternal` rules together with the observability chart's CHT-159 catalog policy. Every other resource renders byte-identically.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| CHT-159 | The observability chart renders one external egress for Grafana's plugin catalog (`<fullname>-grafana-plugins-egress`) when `grafana.enabled` and `grafana.plugins.catalog.enabled` (default true) and its `networkPolicy.enabled`: it selects only the Grafana pods (`app.kubernetes.io/component: grafana`) and admits egress to `0.0.0.0/0` excepting the private and link-local ranges of `grafana.plugins.catalog.except` (RFC1918 plus `169.254.0.0/16`), on port 443/TCP (DD-969). Grafana's bundled prometheus/loki/tempo plugins download from the catalog at first boot (DD-657); the catalog is a DNS name, not fixed CIDRs, so the rule restricts public egress rather than allow-listing it, and the except keeps the path from doubling as an east-west or cloud-metadata route. The switch off — the air-gapped shape, whose plugin PVC is prefilled (DD-657) — renders no such policy and the blanket denies Grafana too. |

## Java origin

None — this increment ports no Apache Atlas behaviour. The reference is
10.6's ingress model and the `aurelius-search` stack's both-direction
posture on the same cluster.

## Deviations

None against Atlas. Against 10.6: CHT-73's "egress unrestricted by choice"
is superseded by DD-966. The compose dev stacks still run with no policies
at all, so the byte-identical-dev-shape half of CHT-73 stands; only the
cluster shape gains the egress half.

## Acceptance

- `npx nx run-many -t helm-lint helm-template` green (the umbrella owner).
- `tests/test__charts_umbrella.py` names CHT-153 (the deny renders with
  `policyTypes: [Egress]` and no rules), CHT-154 (the DNS rule's peers and
  both 53 protocols), CHT-155 (the in-cluster selector carries the
  rendered namespace name), CHT-156 (the stock install opens only the
  Grafana catalog path — one `ipBlock` egress policy, the umbrella's own
  policies carry none), CHT-157 (an empty list adds no policy, a set list
  renders the `ipBlock` rules), and CHT-158
  (`networkPolicy.enabled=false` removes exactly the egress set, everything
  else byte-identical). `tests/test__charts_observability.py` names
  CHT-159 (the Grafana catalog rule's selector, public-minus-private
  `ipBlock`, and 443/TCP port; the switch off drops it). Each test pins the
  exact selectors and ports, so a widened rule breaks a named rule, not a
  snapshot.
- Hand check on atlas-dev (reported in the PR): before the change, a probe
  pod in `atlas` reaches `169.254.169.254` and `1.1.1.1:443`; after, both
  are denied, while the 10.3b leg round-trip still passes, a mint through
  the Keycloak Service still yields the canonical `iss`, and the edge still
  serves (Google-ranged health checks stay green, so the `iss` hairpin and
  the ingress replies confirm statefulness).
- CI: `nx affected -t test e2e -c ci` green (the compose suites are
  unchanged).
