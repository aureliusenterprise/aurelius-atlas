# 21.4 Design decisions

## DD-960 — The front door gets its own host; the apex proxy stays for the webapp

- **Status:** accepted
- **Date:** 2026-12-03
- **Relates to:** MCP-33, MCP-37, DD-894, ADR 069, ADR 072, CHT-135

DD-894 rejected a dedicated `mcp.<domain>` host for two reasons: the host
roster ADR 069 keeps small, and the fact that an MCP client takes any URL, so
`https://<domain>/mcp` already addressed the app through the webapp proxy. The
reasons still hold on paper. What changed is who uses that apex URL and what
it implies. The apex host is the product surface: the SPA, `/config.json`,
`/api`, `/otel`. Agents dialing `/mcp` on it share an origin, a certificate,
an access log and a rate-limit zone with the browser product, and the coming
webapp AI features (which the `/mcp` route was reserved for) will inherit an
agent crowd they did not ask for. A reviewer reading the apex access log
cannot tell a user session from an agent loop. A dedicated host separates
them: `mcp.aurelius-atlas.<domain>` says "this is the machine door" the same
way `auth.` and `observability.` say theirs.

This supersedes DD-894's rejection of the dedicated host and keeps the rest of
it standing. The webapp's `/mcp` proxy (MCP-19) stays: it costs nothing, the
standalone bundle's edge keeps it, and a same-origin path remains useful if
the webapp's own AI features want it later. The split is by purpose, not by
reachability — both addresses answer, and each has one owner.

The host follows ADR 069's label rule (`mcp.<domain>`), the values key stays
`mcp` (listener, route, and policy names ride the key), and the default is
**off**: unlike o11y, nothing else breaks without it, so deployments opt in
when they create the DNS record. A host with a listener and no DNS answer is
confusing but harmless; a DNS name with no listener 503s, which is worse. The
DNS `A` record for the host points at the same Gateway load-balancer IP as the
other hosts (the runbook step in the spec's Acceptance).

## DD-961 — The host is a pure listener-helper extension; the app chart changes nothing

- **Status:** accepted; the liveness clause is amended by DD-962 (21.5) — the
  path answers 200, not 204
- **Date:** 2026-12-03
- **Relates to:** MCP-33 to MCP-36, DD-895, DD-894, DD-271, DD-285, DD-645, CHT-29/30/61, DD-658

DD-894 worried that a second proxy in front of an aux service had no
NetworkPolicy convention. The umbrella's edge has since grown exactly that
convention: every listener in `aurelius-atlas.edge.listeners` earns its
HTTPRoute, BackendTLSPolicy, HealthCheckPolicy, and `atlas-edge-<name>`
NetworkPolicy from one derivation (DD-285, DD-658), and the server (dashboard
host) and Grafana (o11y) are the precedents for a component whose gateway
allow comes only from the umbrella edge policy, never from its own chart. The
MCP host therefore lands as one more `if` block in the helper plus one entry
in each name-keyed roster (`networkPolicy.yaml`'s `$peers`,
`healthCheck.paths`), with no new kind and no new naming rule. The MCP chart
itself is untouched because DD-895's shape already serves the edge: TLS on
21005 with the chart Certificate (so the BackendTLSPolicy pin validates the
Service-name SAN), and `/liveness` answering 204 without a token (so the
health check never needs credentials, MCP-15).

Two roster choices worth stating. The peer labels are
`app.kubernetes.io/name: atlas-mcp` (the chart-name constant, never the
Service name — a `hosts.mcp.service` override renames the Service while the
pods stay the pods, CHT-70). And `tlsBackend: true`: the backend is TLS like
the server and webapp, unlike Grafana, so the helper marks the hop for the
BackendTLSPolicy and the HTTPS health-check variant, and
`healthCheck.paths.mcp` takes `/liveness`.

The rate limit DD-894 inherited from the webapp nginx does not follow the new
host; the spec's Deviations records that gap and the follow-up instead of
quietly shipping it (the GKE managed Gateway's rate limit is a
BackendConfig-family decision this increment deliberately does not make).
