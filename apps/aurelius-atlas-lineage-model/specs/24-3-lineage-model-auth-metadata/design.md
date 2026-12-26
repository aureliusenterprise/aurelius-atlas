# 24.3 Design decisions

## Entries

### DD-1068. Lineage-model discovery keeps its token-forwarding chain

- **Status:** Proposed
- **Increment:** 24.3
- **Date:** 2026-12-23
- **Relates to:** LM-08, LM-16 to LM-22, MCP-41 to MCP-45, DD-1058, DD-1061, DD-384

**Decision.** The lineage-model API serves RFC 9728 metadata anonymously and adds `resource_metadata`
to its bearer `401` challenge. It keeps verifying the caller's token and forwarding that same token
to Atlas and data2model. Upstream failure answers and circuit breakers stay unchanged.

**Reason.** The webapp calls lineage-model with its own token. Discovery gives that caller the same
authorization server that verifies the token before the lineage chain runs. The metadata advertises
`organization` because the caller's token carries tenant claims to the upstream APIs. The new route is
public only as metadata and does not make the lineage endpoint public. Its challenge keeps the existing
behavior and adds only `resource_metadata`.

**Alternatives.** A provider wrapper would replace the shared verifier and its circuit behavior. A
metadata route behind the lineage gate would not help a caller without a token.

**Consequences.** Lineage-model needs a configured public URL for discovery. Existing `401`, `503`,
`204`, `400`, and `502` behavior stays as it is.

### DD-1069. The lineage resource includes its webapp path prefix

- **Status:** Proposed
- **Increment:** 24.3
- **Date:** 2026-12-23
- **Relates to:** LM-17, LM-19, LM-21, LM-22, DD-1061, DD-384

**Decision.** The public lineage resource is `https://<app host>/lineage-model`. Its metadata address
is `/.well-known/oauth-protected-resource/lineage-model`, and the webapp proxies that path to the
lineage-model app's root metadata route.

**Reason.** RFC 9728 inserts the well-known path between the host and the resource path. The
lineage-model app serves at its root, while nginx exposes it under `/lineage-model/`. The configured
resource therefore carries that prefix instead of the internal root URL.

**Alternatives.** Using only the app's internal root URL would produce metadata that does not match
the public resource identifier. Adding a dedicated public hostname is unnecessary for the current
webapp proxy.

**Consequences.** The chart and standalone stack must derive the same public prefix. Operators with
a different proxy path set `resourceUrls` explicitly.

### DD-1073. The lineage-model e2e stack uses a fixed loopback root resource address

- **Status:** Proposed
- **Increment:** 24.3
- **Date:** 2026-12-24
- **Relates to:** LM-16 to LM-22, DD-509, DD-674, DD-897, DD-899, DD-1061, DD-1072, ADR 065

**Decision.** Only the direct lineage-model e2e consumer pins `127.0.0.1:21011:21002` and configures
`AURELIUS_ATLAS_LINEAGE_MODEL_RESOURCE_URLS` as exactly `["https://localhost:21011/"]`. The shared base
stays unchanged. The webapp e2e consumer uses its own `https://localhost:18444/lineage-model` override.

**Reason.** The direct e2e stack has no nginx path prefix, so its configured resource must be the root
URL that the client uses. A fixed loopback mapping keeps the configured resource and the client used by
the suite in agreement. It also follows the existing e2e port-ladder precedent without changing compose
ownership or another consumer.

**Alternatives.** Discovering a random mapped port after start-up leaves the configured resource and the
expected metadata and challenge URLs without a stable address. Adding a `/lineage-model` suffix to the
direct root resource does not match the URL used by the proxy-less client. Changing the shared base or
the webapp port reset affects consumers outside this allocation.

**Consequences.** The direct e2e base is `https://localhost:21011/`. Its metadata and challenge
expectations use `https://localhost:21011/.well-known/oauth-protected-resource`.
The container listener `21002`, certificate, and in-network chain addressing stay unchanged. Host port
`21011` is allocated to this e2e stack. The shared base keeps its ephemeral publish. The webapp e2e
consumer keeps its port reset and its own `https://localhost:18444/lineage-model` resource override.
