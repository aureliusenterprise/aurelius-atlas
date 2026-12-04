# 10.20 Ingress peer completion

- **Status:** in review
- **Pull request:** (this PR)
- **Records:** CHT-160 (adds), DD-970 (adds). Relies on
  10.6 (CHT-60, CHT-66, CHT-70, CHT-71, CHT-72) and supersedes
  CHT-65's peer-set half.

## Scope

10.6 built the ingress allow-lists from the call graph of its day. Two
east-west callers landed later and nobody widened the lists. Increment 12.7
gave validate-entity a rules leg to the server (CHT-113), and increment
21.2 gave the MCP server legs to the same endpoint. On a cluster where the
CNI enforces policies, the namespace deny (CHT-60) drops those dials in
silence. The failure surfaced on atlas-dev (2026-12-04): the editor's
governance-banner call returned 502 after a 30-second client timeout. The
trace showed `atlas-validate-entity` failing to open a TCP connection to the
server Service. The compose dev stacks run no policies, so they stayed
green. This increment brings the two allow-lists in line with the verified
call graph. It is a deployment-plane increment (no Atlas behaviour, no REST
surface).

This increment delivers:

- Two more pod selectors on the server's ingress allow: `atlas-validate-entity`
  and `atlas-mcp`, each behind a `networkPolicy.peers.<peer>` rename key
  (CHT-160).
- One more pod selector on the validate-entity chart's ingress allow:
  `atlas-mcp`, its verdict-tool caller (CHT-160).
- Contract-suite peer sets updated to the four-member and two-member graphs,
  so a future caller that lands unlisted breaks a named rule.

This increment does not deliver: scanner CronJob selectors on the server's
allow, egress policies (the scope of 10.19), or new per-component policy
files. The batch scanners dial the server too, but they are standalone
charts, not umbrella subcharts, and they dial an operator-supplied URL. A
deployment that co-locates one places the pod label itself with the
existing `networkPolicy.peers.<peer>` rename. No stock install runs them.

## Semantics

The model is unchanged from 10.6. The umbrella carries the namespace
default-deny. Component charts carry purely additive ingress allows. Peers
join by pod labels (CHT-70). Probe ports stay ruleless (CHT-71).
`networkPolicy.enabled=false` drops exactly the policies of the scope
(CHT-72). Only the peer sets grow, and they grow to exactly the callers a
stock umbrella install runs.

| Id      | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| ------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CHT-160 | The server's ingress allow admits four peers on its port: the webapp and lineage-model (CHT-65's set), validate-entity (its rules leg, 12.7), and the MCP server (its tool legs, 21.2). The validate-entity chart's ingress allow admits two peers: the webapp (EDT-22) and the MCP server. Each peer sits behind a `networkPolicy.peers.<peer>` rename key that defaults to the chart-name constant. Every member dials the port through a chart-rendered `siblingService` join. |

## Java origin

None. This increment ports no Apache Atlas behaviour. The reference is
10.6's ingress model and the atlas-dev trace of 2026-12-04.

## Deviations

None against Atlas. Against 10.6: CHT-65's admit set is superseded by
CHT-160. Its gateway-edge half stands unchanged (DD-970).

## Acceptance

- `npx nx run-many -t helm-lint helm-template` is green (the server and
  validate-entity chart owners).
- `tests/test__charts_server.py` names CHT-160 with the four-peer set, and
  `tests/test__charts_aux.py` names CHT-160 with the two-peer
  validate-entity set. Each test pins the exact selectors, so a widened
  rule breaks a named rule, not a snapshot.
- Hand check on atlas-dev (reported in the PR): after the redeploy, the
  editor's governance-banner call to `/validate-entity/` returns 200 with
  verdicts. The trace's server-side span shows the rules leg completing.
