# 21.5 Design decisions

## DD-962 — An edge-probed backend answers 200, so liveness stops answering 204

- **Status:** accepted
- **Date:** 2026-12-03
- **Relates to:** MCP-38, MCP-15, MCP-32, MCP-35, DD-960, DD-961, DD-894, VE-04, DV-76, CHT-128, DD-645

21.4 gave the front door its own host and the umbrella its `atlas-mcp`
HealthCheckPolicy, and the render was correct: the listener was Accepted, the
route attached, the certificate issued the new SAN, and the NEG carried the
pod's endpoint. Yet every request answered 503. The load balancer had declared
the backend unhealthy, so it had no healthy upstream to route to.

The probe and the app disagreed about what "alive" looks like.
`gcloud compute health-checks describe` showed GKE's managed Gateway had built
an HTTPS check on `/liveness` with **no** `healthyHttpCodes` field, and the
Compute default accepts only HTTP **200**. The MCP app answers `/liveness` with
**204** (MCP-15, "VE-04's posture"). A 204 is a perfectly good container
health answer — Kubernetes probes and the image's own `HEALTHCHECK` accept any
2xx — so nothing on the pod side had ever cared. The contrast with the sibling
edge backends is exact: same chart, same HTTPS probe, webapp `/config.json` and
server `/readiness` answer 200 and read HEALTHY, while MCP's 204 reads
UNHEALTHY. MCP is the first service with a non-200 health path ever placed
directly behind the managed edge; the other 204-answering aux APIs stay
proxy-only (DD-894), so their health check is never GKE's, and their 204 stays.

Three ways out existed. Teach the load balancer to accept 204: impossible here,
because the `networking.gke.io/v1` `HealthCheckPolicy` CRD the cluster installs
does not expose `healthyHttpCodes` (a patch to that field is rejected as an
unknown field, no change). Add a second, 200-answering health endpoint and point
the edge at it: it works, but it puts two health paths on a headless service
whose whole posture (DD-887) is "one route beside the MCP endpoint", and the
204 one then answers to nobody. Change `/liveness` to 200: it aligns the front
door with the four other edge backends and with the legacy's own
`GET /heartbeat` → `200 {"success": true}`, and it keeps one health path. It
was the choice. The 204 was a copy of the proxy-only aux posture (VE-04,
DV-76), not a requirement; the edge probe is the constraint that first made the
choice matter.

Two things stay put, and saying so is the point. The other aux services keep
answering 204 — they are never edge-probed, so a 200 there would be a change
with no reason, against the "one change, one reason" posture. And MCP-15's
other two claims survive: `/liveness` is still the open path (no token) and
still the container's healthcheck path; only its status moves, now named
`LIVENESS_STATUS` so the answer is a value with a reason, not a literal. DD-961
recorded that the chart needed no change for the host; that stands for the
chart, and it was right — the gap was never in the render.
