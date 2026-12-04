# 21.5 The liveness answers 200 so the edge can probe it

- **Status:** in progress
- **Pull request:** pending
- **Records:** DD-962 (amends MCP-15 of [21.1](../21-1-mcp-api/spec.md) and MCP-32
  of [21.3](../21-3-mcp-e2e/spec.md); continues
  [21.4](../21-4-mcp-public-host/spec.md), MCP-35)

## Scope

The dedicated MCP host (21.4) reaches the Gateway but the load balancer marks
the backend unhealthy and answers 503. GKE's managed Gateway treats only HTTP
200 as a healthy health-check response, and this increment places `/liveness`
behind that probe. The health answer moves from 204 to 200, so the front door
joins the webapp, the server, Keycloak, and Grafana as an edge-probed backend.

| Carrier                                                       | What lands                                                                        |
| ------------------------------------------------------------- | --------------------------------------------------------------------------------- |
| `apps/aurelius-atlas-mcp/aurelius_atlas_mcp/globals.py`       | The health answer named as `LIVENESS_STATUS` = 200 (the dead `NO_CONTENT` leaves) |
| `apps/aurelius-atlas-mcp/aurelius_atlas_mcp/app.py`           | `/liveness` answers `LIVENESS_STATUS`                                             |
| `apps/aurelius-atlas-mcp/tests/test__app.py`                  | The liveness test names MCP-38 and pins 200                                       |
| `apps/aurelius-atlas-mcp/e2e/test__aurelius_atlas_mcp_e2e.py` | The over-the-wire liveness pin moves to 200                                       |
| `apps/aurelius-atlas-mcp/README.md`                           | The endpoint table row reads 200                                                  |

| Not delivered                                                      | It lands in                                                                                                                                       |
| ------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| The `204` answer on the other aux APIs (`/liveness`, `/readiness`) | Not planned. Those services are never probed by the managed edge (proxy-only), so 204 costs them nothing. MCP is the only front door on the edge. |
| A `healthyHttpCodes` setting on the umbrella's `HealthCheckPolicy` | Not possible on this cluster: the `networking.gke.io/v1` CRD does not expose the field (DD-962). The backend answers 200 instead.                 |

## Semantics

| Id     | Rule                                                                                                                                                                                                                                                                                                                            |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| MCP-38 | `GET /liveness` answers `200` without a token. The four other edge backends answer 200 on their health path; GKE's managed Gateway marks a non-200 backend (a 204 included) unhealthy, so an edge-probed service must answer 200 (DD-962). The container and Kubernetes probes accept any 2xx, so the move is neutral for them. |

This amends MCP-15 (21.1) and MCP-32 (21.3): the answer they name, 204,
becomes 200. The rest of both rules stands — the path is open (no token)
and it is the container's healthcheck path.

## Java origin

Not a port. The MCP front door is Aurelius-only (ADR 072). The legacy
counterpart leans the same way: the platform's original heartbeat answered
`200 {"success": true}`.

## Deviations

None added to the deviations ledger. The MCP app has no Apache Atlas
counterpart (21.4's "Java origin": Not a port), so its health status is not a
deviation from Atlas.

## Acceptance

`uv run pytest apps/aurelius-atlas-mcp/tests/test__app.py` — the liveness test
names MCP-38 and asserts 200. `uv run pytest apps/aurelius-atlas-mcp/e2e` over
the image asserts 200. Deploy check on atlas-dev (manual, recorded in the PR):
`gcloud compute backend-services get-health <mcp-backend>` reports
`healthState: HEALTHY` for port 21005, and `curl -i -X POST
https://mcp.<domain>/mcp` answers `401` (not 503).
