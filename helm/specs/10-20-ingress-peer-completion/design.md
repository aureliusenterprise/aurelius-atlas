# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md).
Their [rules](../../../docs/architecture/conversion/design-log.md#rules)
still apply: an accepted entry is never edited except its status line, and a
changed decision is a new entry that supersedes the old one.

## Entries

### DD-970. The allow-list tracks the stock umbrella's callers, and an opt-in caller names itself

- **Status:** Proposed
- **Increment:** 10.20
- **Date:** 2026-12-04

**Context.** The 10.6 ingress allows came from the call graph as it stood
then, and the contract suite pinned that snapshot. Later increments added
callers. Increment 12.7 gave validate-entity a rules leg to the server, and
increment 21.2 gave the MCP server legs to the server and to validate-entity.
Neither increment touched the allow. The chart tests could not catch the
gap, because each test asserts the peer set it was written against. The
compose dev stacks also run no policies at all, so CI stayed green in both
directions. The break appeared only where a CNI enforces the namespace deny.
On atlas-dev (Calico), the editor's governance-banner call returned 502
after the client's timeout, and the trace showed a TCP failure to the server
Service from a pod that had every reason to dial it.

The batch scanners sit on the other side of that line. They dial the server
too, but they are standalone CronJob charts, not umbrella subcharts. Their
`catalogue.serverUrl` is a required operator-supplied value (CHT-116). A
chart cannot name a pod label it never received, and a selector for a label
an operator placed elsewhere is a guess. The scanners are also absent from
every stock umbrella render.

**Decision.** Each chart's allow-list carries exactly the callers a stock
umbrella install runs. The server admits webapp, lineage-model,
validate-entity, and MCP. Validate-entity admits webapp and MCP. The list
does not name a caller the umbrella does not ship. A deployment that
co-locates such a caller uses the existing `networkPolicy.peers.<peer>`
rename to place the label itself. The chart's own values file is the only
place a stock caller's name lives, so the peer set and the deployment graph
cannot drift apart in silence again. The suite's exact-set assertions turn
"the new caller forgot the allow" into a red test rather than a production 502.

**Alternatives.** (a) An in-cluster egress blanket on the server side, the
10.19 shape, so any namespace pod may dial: rejected for ingress, because
10.6's argument is that the ingress gate names who may reach a port. A
blanket would let the pullers and Grafana dial the server API. (b) Widen the
lists with the scanner CronJob pods too: rejected, because their labels are
not chart-fixed (operator URL, standalone chart). The added selector would
be a guessed label that denies nothing today and misleads tomorrow. (c) Drop
the peer sets and rely on the deny alone, which opens all intra-namespace
ingress: rejected, because it deletes the segmentation 10.6 exists to
provide, and it breaks CHT-65's own contract test.

**Verification.** The pod-label constant for each added peer came from the
chart's own `selectorLabels` helper render, not from docs, per the rule in
`helm/AGENTS.md`.
