# 24.2 Design decisions

## Entries

### DD-1066. The data2model API shares the REST discovery behavior

- **Status:** Proposed
- **Increment:** 24.2
- **Date:** 2026-12-23
- **Relates to:** DTM-10, DTM-13 to DTM-18, MCP-41 to MCP-45, DD-1058, DD-1061

**Decision.** The data2model API serves RFC 9728 metadata anonymously and adds `resource_metadata`
to its bearer `401` challenge. Its token verification, audience checks, extraction behavior, and
`503` issuer outage answer stay unchanged.

**Reason.** The lineage-model chain forwards the caller's token to data2model. That caller can use
the same discovery flow as the REST API and MCP front door instead of receiving the existing
challenge without `resource_metadata`.

**Alternatives.** A separate data2model-specific OAuth implementation would duplicate the shared
verifier and could drift on issuer and audience rules. Hiding metadata behind authentication would
fail the first discovery request.

**Consequences.** Data2model needs a configured public URL for discovery to appear. The chart does
not invent one because it exposes no public ingress.

### DD-1067. Data2model discovery stays off until a public URL is configured

- **Status:** Proposed
- **Increment:** 24.2
- **Date:** 2026-12-23
- **Relates to:** DTM-14, DTM-16, DTM-18, DD-1061

**Decision.** The data2model chart renders `resourceUrls` only when an operator sets them. It does
not derive a public URL from internal service names. An empty list disables the metadata route and
leaves the existing challenge unchanged.

**Reason.** Data2model is called by lineage-model over cluster service addresses. Those addresses
do not identify a public OAuth resource and must not be published as one. A configured URL gives the
deployment control over the address its clients actually use.

**Alternatives.** Deriving a URL from the data2model Service would advertise an unreachable or
private address. Adding a public ingress in this increment would broaden deployment scope without a
request for one.

**Consequences.** A deployment that wants discovery must set `resourceUrls` and, if needed, expose a
route to the metadata endpoint. The stock chart remains unchanged otherwise.

### DD-1072. The data2model e2e stack uses a fixed loopback resource address

- **Status:** Proposed
- **Increment:** 24.2
- **Date:** 2026-12-23
- **Relates to:** DTM-13 to DTM-18, DD-509, DD-897, DD-1067, ADR 065, DD-674

**Decision.** Only the data2model e2e consumer stack pins `127.0.0.1:21010:21001` and configures
`AURELIUS_ATLAS_DATA2MODEL_RESOURCE_URLS` as exactly `["https://localhost:21010/"]`. The e2e base,
metadata, and challenge URLs derive from that same fixed address. The shared base keeps its
ephemeral publish, and the lineage-model and webapp consumers stay unchanged.

**Reason.** Data2model reads its public resource URLs at start-up, so an ephemeral host port cannot
keep the configured resource and the suite's client in agreement. A fixed loopback mapping follows
the existing e2e port-ladder precedent while leaving compose ownership and the other chain
consumers unchanged.

**Alternatives.** Discovering a random mapped port after start-up would leave the configured resource
and expected metadata/challenge URLs without a stable address. Deriving the resource from an internal
Service would advertise an unreachable or private address, while changing the shared base or adding
a proxy or ingress would affect consumers outside this increment's scope.

**Consequences.** The e2e base is `https://localhost:21010/`; its metadata and challenge expectations
use `https://localhost:21010/.well-known/oauth-protected-resource`. The container's `21001` listener,
certificate, and in-network chain addressing stay unchanged. Host port `21010` is now allocated to
this e2e stack; the shared base's ephemeral publish and the lineage-model and webapp consumers remain
unchanged.
