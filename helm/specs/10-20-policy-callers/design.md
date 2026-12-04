# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). Their
[rules](../../../docs/architecture/conversion/design-log.md#rules) still apply: an accepted entry is never
edited except its status line, and a changed decision is a new entry that supersedes the old one.

## Entries

### DD-968. A caller joins a policy in the increment that makes it dial

- **Status:** Proposed
- **Increment:** 10.20
- **Date:** 2026-12-04

**Context.** DD-271 lets in only the pods the deployment graph dials, and CHT-66 rendered no allow for a
caller that did not yet exist. Increments 12.7 and 21.2 added in-cluster calls to the server and to
validate-entity without extending the policies, and no test renders the caller and the policy together, so
the gap first showed on a live cluster.

**Decision.** The server's policy names validate-entity and the MCP server; validate-entity's names the MCP
server. The peers are unconditional, as lineage-model's already is: a selector for a pod the release does
not run matches nothing. A chart that adds an in-cluster call to a sibling extends that sibling's policy and
its peer test in the same increment.

**Consequences.** An install without validate-entity or the MCP server carries a selector that matches
nothing, which opens nothing.
