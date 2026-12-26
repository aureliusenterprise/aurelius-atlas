# 24.4 Design decisions

## Entries

### DD-1077. Validate-entity uses Pydantic canonical resource URLs

- **Status:** Proposed
- **Increment:** 24.4
- **Date:** 2026-12-26
- **Relates to:** VE-07, VE-09, RFC 9728 sections 3.3 and 6

**Decision.** Validate-entity stores configured resources as standard Pydantic `HttpUrl` values.
Resource selection and metadata use the resulting canonical URL text, matching the other APIs.

**Reason.** The custom URL subclass preserved configured spelling but was unnecessary and triggered
Sonar's `super()` argument analysis. Pydantic canonicalizes host case, default ports and dot segments.
Clients must use that canonical resource identifier when they validate the metadata response.

**Alternatives.** Preserve the configured spelling with a custom URL subclass. This retained behavior
that the sibling APIs do not share and required a Sonar-specific workaround.

**Consequences.** Configured URLs can change when Pydantic canonicalizes them. Clients must compare the
metadata `resource` with the canonical identifier they used, not the unnormalized configuration text.

### DD-1070. Validate-entity discovery leaves verdict and tenant behavior intact

- **Status:** Proposed
- **Increment:** 24.4
- **Date:** 2026-12-23
- **Relates to:** VE-03, VE-06 to VE-12, MCP-41 to MCP-45, DD-1058, DD-1061, DD-445

**Decision.** The validate-entity API serves RFC 9728 metadata anonymously and adds
`resource_metadata` to its bearer `401` challenge. Its token verification, audience checks, tenant
handling, verdict assembly, and catalogue leg stay unchanged.

**Reason.** The editor calls validate-entity with the signed-in user's token. Discovery names the
authorization server that already verifies that token. The metadata route does not read the
catalogue or change how a draft is judged. Its challenge keeps the existing behavior and adds only
`resource_metadata`.

**Alternatives.** Changing the caller gate or catalogue identity would risk unrelated verdict and
tenant behavior. A protected metadata route would fail the discovery request.

**Consequences.** Validate-entity needs a configured public URL for discovery. Existing `401`,
`400`, `502`, and `200` answers stay as they are.

### DD-1071. The validation resource includes its webapp path prefix

- **Status:** Proposed
- **Increment:** 24.4
- **Date:** 2026-12-23
- **Relates to:** VE-07, VE-09, VE-11, VE-12, DD-1061, DD-445

**Decision.** The public validation resource is `https://<app host>/validate-entity`. Its metadata
address is `/.well-known/oauth-protected-resource/validate-entity`, and the webapp proxies that path
to the validate-entity app's root metadata route.

**Reason.** RFC 9728 inserts the well-known path between the host and the resource path. The
validate-entity app serves at its root, while nginx exposes it under `/validate-entity/`. The
configured resource carries that prefix instead of the internal root URL.

**Alternatives.** Using only the app's internal root URL would produce metadata that does not match
the public resource identifier. Adding a dedicated public hostname is unnecessary for the current
webapp proxy.

**Consequences.** The chart and standalone stack must derive the same public prefix. Operators with
a different proxy path set `resourceUrls` explicitly.

### DD-1074. The direct validate-entity e2e stack uses a fixed loopback root resource

- **Status:** Proposed
- **Increment:** 24.4
- **Date:** 2026-12-24
- **Relates to:** VE-06, VE-07, VE-08, VE-09, VE-10, DD-509, DD-674, DD-897, DD-899, DD-1061,
  DD-1072, DD-1073, ADR 065

**Decision.** Only the direct validate-entity e2e consumer pins `127.0.0.1:21012:21003` and sets
`AURELIUS_ATLAS_VALIDATE_ENTITY_RESOURCE_URLS` to exactly `["https://localhost:21012/"]`. The shared
base and webapp consumer remain unchanged; the webapp keeps its distinct
`["https://localhost:18444/validate-entity"]` override.

**Reason.** The direct suite needs a fixed CA-verified root resource after data2model `21010` and
lineage-model `21011`. Its base, metadata, and challenge expectations can derive from that address
without changing deployment or browser-proxy behavior.

**Alternatives.** Keep the inherited ephemeral port and standalone resource. That would leave the
direct proof dependent on discovered ports and a path-form resource rather than the fixed root address.

**Consequences.** The direct suite uses `https://localhost:21012/` and its root well-known metadata
address while the container remains on port `21003`. No shared-base, webapp, certificate, or catalogue
networking change is authorized.
