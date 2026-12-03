# 21.4 The MCP front door answers on its own host

- **Status:** in progress
- **Pull request:** pending
- **Records:** DD-960, DD-961 (relies on DD-893, DD-894's rationale, DD-895,
  DD-285, DD-645, CHT-29/30/61, ADR 069, ADR 072)

## Scope

An MCP client (an agent, an IDE plugin) connects to one public URL that names
the service, the way `auth.` and `observability.` name theirs. This increment
adds a browser host for the front door to the umbrella chart: a Gateway
listener, one HTTPRoute to the MCP Service, a SAN on the edge certificate, a
health-check policy, and an edge NetworkPolicy allow. The DNS record for
`mcp.<domain>` is an operator step (runbook), same as the other hosts.

| Carrier                                | What lands                                                                     |
| -------------------------------------- | ------------------------------------------------------------------------------ |
| `helm/templates/_helpers.tpl`          | The `mcpHost` helper and the mcp entry in `aurelius-atlas.edge.listeners`      |
| `helm/values.yaml`                     | `global.hosts.mcp` (off by default) and `global.gateway.healthCheck.paths.mcp` |
| `helm/templates/certificate-edge.yaml` | The mcp host joins the edge leaf's SANs when enabled                           |
| `helm/templates/networkpolicy.yaml`    | The `mcp` peer in the edge allow roster                                        |
| `tests/test__charts_edge.py`           | Render tests that name MCP-33 to MCP-37                                        |

| Not delivered                                 | It lands in                                                                                                   |
| --------------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| The Cloud DNS A record for the host           | Operator runbook step (this increment's Acceptance records the command)                                       |
| A rate limit in front of the dedicated host   | Follow-up (see Deviations): the dedicated host bypasses the webapp nginx `limit_req` the `/mcp` proxy carries |
| Any change to `apps/aurelius-atlas-mcp/helm/` | None needed: the chart's Service, Certificate, and probes already serve the edge (DD-895)                     |

## Semantics

| Id     | Rule                                                                                                                                                                                                                                                                                                                                              |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| MCP-33 | With `global.hosts.mcp.enabled` and the MCP chart enabled, the Gateway renders an `mcp` HTTPS listener for `mcp.<domain>` (or `global.hosts.mcp.host`) terminating from `<release>-edge-tls`, and one HTTPRoute hostname-pinned to it with a single backend: the MCP Service on port 21005 with a BackendTLSPolicy pin (CHT-29/30 shape, DD-285). |
| MCP-34 | The edge Certificate `<release>-edge-tls` carries the mcp host as a SAN exactly when the listener renders (one derivation with the listener set, CHT-29).                                                                                                                                                                                         |
| MCP-35 | With `global.gateway.healthCheck.enabled`, the mcp listener gets an HTTPS HealthCheckPolicy on `/liveness` — the same path the pod's own readiness probe answers (DD-645, MCP-15).                                                                                                                                                                |
| MCP-36 | With `networkPolicy.enabled`, the umbrella renders `atlas-edge-mcp` admitting the Gateway data plane to the MCP pods on 21005; the MCP chart's own NetworkPolicy keeps its webapp-pod peer and gains nothing (the umbrella-only gateway precedent, DD-271).                                                                                       |
| MCP-37 | The webapp's `/mcp` proxy on the app host keeps working unchanged: the dedicated host is additive, and the apex path stays reserved for the webapp's own AI features (DD-894's proxy stays; this increment touches no webapp file).                                                                                                               |

## Java origin

Not a port. The MCP front door is Aurelius-only (ADR 072); the edge shape it
copies is the umbrella's own (CHT-29/30, DD-285).

## Deviations

None from Apache Atlas (no Atlas counterpart). Deliberate operational gaps:

- The dedicated host is not behind the webapp nginx, so the nginx
  `limit_req zone=atlas_mcp` rate limit (DD-894) does not cover it. The app's
  own per-token gate and the platform LB bound abuse today. Follow-up before
  production: a backend-policy rate limit on the mcp route (GKE BackendConfig
  or equivalent), tracked with this spec.

## Acceptance

`uv run pytest tests/test__charts_edge.py` — the mcp render tests name
MCP-33 to MCP-37 via `@pytest.mark.covers`. Default renders stay
byte-identical: the host is off by default, so the existing edge assertions
proving that are the regression gate for MCP-37's "additive" claim. Deploy
check on atlas-dev (manual, recorded in the PR): `curl -i -X POST
https://mcp.<domain>/mcp` answers `401` with `www-authenticate: Bearer`, and
the Gateway lists the `mcp` listener as `Accepted`/`Programmed`.
