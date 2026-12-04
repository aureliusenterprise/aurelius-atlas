# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md).
Their [rules](../../../docs/architecture/conversion/design-log.md#rules)
still apply: an accepted entry is never edited except its status line, and a
changed decision is a new entry that supersedes the old one.

## Entries

### DD-966. The chart owns the egress deny, superseding CHT-73

- **Status:** Proposed
- **Increment:** 10.19
- **Date:** 2026-12-04

**Context.** CHT-73 in 10.6 kept every policy `policyTypes: [Ingress]` only.
Its reasoning was that a deny-by-default-egress posture is a cluster-policy
decision, not a chart one. The measured reality on atlas-dev (Calico,
2026-12-04) is that a pod in the namespace reaches the GCE metadata server
and the public internet, while the sibling `aurelius-search` namespace on
the same cluster denies both by default and still works. The metadata token
is worthless only as long as no Workload Identity binding exists, which is
an operational accident, not a design.

**Decision.** The umbrella renders a namespace-wide
`<release>-deny-all-egress` beside the existing `<release>-deny-all-ingress`,
gated on the same `networkPolicy.enabled`. 10.6's "a default-deny belongs to
the umbrella, not a component chart" argument (CHT-60) is directional and
carries over unchanged. CHT-73 is superseded for the deny half. The compose
dev stacks keep no policies at all, so the byte-identical-dev-shape half of
its reasoning stands.

**Alternatives.** (a) Leave CHT-73 as is and call egress an operator's job:
rejected — the search stack proves the chart can carry the deny without
breaking anything, and an opt-in operator posture nobody turns on is the
status quo restated. (b) A separate `networkPolicy.egress.enabled` knob:
rejected — a chart that segments ingress but not egress under one switch
sells half a promise, and CHT-72's single knob already owns "the policies
of this scope". (c) AdminNetworkPolicy for the deny: rejected for the same
reason 10.6 rejected it (DD-271 alternative d) — a namespaced
`NetworkPolicy` is portable across the CNIs this project runs.

**Consequences.** `networkPolicy.enabled` now means the stronger promise on
both directions, so a cluster that relied on wide egress must set the
extension point (DD-968) or turn the knob off. The chart suite gains the
mirror rules in `test__charts_umbrella.py`. The runbook's prerequisite list
mentions nothing new: DNS and in-cluster traffic are allowed by rules, not
by operator setup.

### DD-967. One in-cluster egress blanket replaces per-peer enumeration

- **Status:** Proposed
- **Increment:** 10.19
- **Date:** 2026-12-04

**Context.** The search stack enumerates egress per workload
(gateway-to-firecrawl, firecrawl-to-searxng, and so on). Copying that into
the atlas charts means a second policy file per component chart that mirrors
the peer lists its ingress policy already states, and every future join
costs two rules instead of one. 10.6 chose ingress-only partly to avoid
exactly that duplication.

**Decision.** The umbrella renders one egress rule that admits traffic from
any namespace pod to the namespace's own pods (`namespaceSelector` on
`kubernetes.io/metadata.name`), plus the DNS rule. The east-west set stays
what 10.6's ingress allow-lists define, because a NetworkPolicy only opens
traffic when **both** directions allow it: the blanket makes egress
permissive inside the namespace, and the ingress rules remain the gate.
The value of the change is what is denied: the metadata server, every other
namespace, and the internet. The in-cluster blanket costs no exposure the
ingress side did not already carry, and no per-peer enumeration in nine
component charts.

**Alternatives.** (a) Per-component egress allow-lists mirroring ingress:
rejected — nine files of duplicated peer lists, and the security gain over
the blanket is nil for east-west (an unpermitted peer is already denied by
its ingress side). It would matter only for east-west traffic the namespace
must not _initiate_, and none exists. (b) No blanket, deny everything not
listed: rejected — the issuer hairpin and every Service DNS name must go
through CoreDNS to a Service, and a Service VIP is not a pod, so listing
peers by pod selector misses the hairpin paths unless every consumer dials
pod IPs. The blanket keeps Service DNS as the dial target, which is what
the app configuration assumes.

**Consequences.** The namespace becomes the blast radius: a compromised pod
can still reach any pod in `atlas`, exactly as 10.6 left it on the ingress
side, and no more. Narrowing the blanket to per-peer lists is a later
decision that only the blanket's existence makes cheap to change, because
the ingress rules already carry the truth.

### DD-968. Zero external egress paths, with a documented escape hatch

- **Status:** Proposed
- **Increment:** 10.19
- **Date:** 2026-12-04

**Context.** A default-deny-egress needs an answer to "what must dial
out?". Each candidate was checked against the charts and the live
atlas-dev cluster rather than assumed.

**Decision.** Nothing by default. The chart ships no external egress rule,
and `networkPolicy.egress.allowExternal` defaults to empty. The one real
run-time dial-out found is Grafana's first-boot plugin download, and it has
a path that needs no policy (a prefilled PVC, DD-657). The checked
candidates:

- Token verification: the issuer hairpin resolves in-cluster. On GKE a
  private Cloud DNS zone answers `auth.<domain>` with the Keycloak Service
  ClusterIP (DD-651, verified live 2026-12-04: the record carries
  `34.118.234.133`, the Service's address). It is egress to a Service in
  the namespace, which the CHT-155 blanket allows.
- Model downloads: the embedder pulls its HuggingFace model at **build**
  time (its `Dockerfile` `MODEL_URL`), not at run time.
- Observability: Prometheus targets are `static_configs` naming in-cluster
  Services, the collector exports to Loki and Tempo Services, and Grafana
  reads Prometheus, Loki and Tempo in-cluster. The `aureliusenterprise.github.io`
  URL in the alerting rules is a documentation link, not a dial target.
- Backup jobs: the Keycloak DB backup writes to a PVC, no cloud storage.
- Health checks and DNS replies: stateful return traffic, exempt by design.
- Grafana's plugins: Grafana 13 ships prometheus/loki/tempo as external
  plugins and installs the missing ones at startup (DD-657, proved live),
  downloading them from the public catalog once into the PVC's plugin path.
  This is the one genuine run-time dial-out, so it is the one external
  path the stock install ships — the observability chart's CHT-159 rule
  (DD-969). An air-gapped cluster turns the switch off and prefills the
  plugin directory (DD-657), which returns the install to zero external
  egress.

**Alternatives.** (a) Whitelist `auth.<domain>`'s IP as an egress rule:
rejected — the Service ClusterIP is ephemeral across installs, and the
blanket already covers it. (b) Ship the allow-list pre-filled with
`0.0.0.0/0 except private ranges` like the search stack needs: rejected —
search's workloads (searxng, playwright) exist to reach the internet,
atlas's do not, and an unused rule states a need that does not exist.

**Consequences.** If a future workload must dial out (a webhook, a cloud
API), it sets `networkPolicy.egress.allowExternal` and its PR records the
destination in this entry's spirit (a new DD that names the caller and the
destination). Grafana's catalog is the exception that shipped as a named
rule instead (DD-969) because it is a stock-install need, not a
deployment-specific one. The acceptance hand check on atlas-dev proves the
claim end-to-end: metadata and internet denied for every pod but Grafana's
443 catalog path, while boot, mint, and the edge all stay green.

### DD-969. Grafana's plugin catalog is the one default external egress

- **Status:** Proposed
- **Increment:** 10.19
- **Date:** 2026-12-04

**Context.** DD-968 settled that nothing dials out except Grafana's
first-boot plugin download: the hardened Grafana image
(`dhi.io/grafana`, DD-657) fetches the bundled prometheus, loki and tempo
plugins from Grafana's public catalog, over HTTPS, once per install into
the plugin PVC. The download is what makes the stock dashboards work, so
making operators prefill the PVC to keep egress closed trades a security
posture for a broken default. The catalog is served from CDN hostnames
behind rotating IPs — there is no CIDR list to allow-list — while the
sibling `aurelius-search` namespace on the same cluster solved the same
problem with `0.0.0.0/0` excepting the private and link-local ranges.

**Decision.** The observability chart renders
`<fullname>-grafana-plugins-egress`: it selects only the Grafana pods
(`app.kubernetes.io/component: grafana`), admits 443/TCP to `0.0.0.0/0`
excepting the `grafana.plugins.catalog.except` ranges — the RFC1918
private ranges plus `169.254.0.0/16` — and nothing else. It lives in the
observability chart, not the umbrella, because the component charts are
additive and this policy names a workload only that chart owns. The
umbrella's blanket (CHT-153) stays the backstop: with the chart's
`networkPolicy.enabled` off, Grafana loses the path too, which is the
honest meaning of that switch (CHT-158).

**Alternatives.** (a) Prefill the plugin PVC and ship no path (the runbook
shape): rejected as a stock default — every install that misses the
prefill gets blank dashboards with no error at the edge, and DD-657
proved the download is the image's own behaviour. (b) Set
`allowExternal` on the umbrella (CHT-157): rejected — that rule selects
every pod in the namespace, so it would hand the metadata-server-adjacent
range and public 443 to the server and aux pods too, and the hatch is
documented as a per-deployment escape, not a per-workload default. (c)
Allow-list the catalog's IPs: rejected — they are CDN-fronted and rotate,
so the rule would rot; the except-list states the intent (public HTTPS,
never east-west, never metadata) instead.

**Consequences.** `grafana.plugins.catalog.enabled=false` is the
air-gapped switch: the install prefills the plugin PVC (DD-657) and the
stock zero-external-egress claim returns. The except-list is values-owned,
so a cluster with an egress proxy can pin the catalog's address there
instead of disabling the path. The CHT-156 test pins that the catalog
policy is the only `ipBlock` egress in a stock umbrella render, so a
second default path fails a named rule.
