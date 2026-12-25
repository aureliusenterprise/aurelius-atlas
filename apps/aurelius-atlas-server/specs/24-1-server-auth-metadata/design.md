# 24.1 Design decisions

## Entries

### DD-1064. The REST API keeps its authentication and gains metadata

- **Status:** Proposed
- **Increment:** 24.1
- **Date:** 2026-12-23
- **Relates to:** AUT-01 to AUT-16, SRV-06, SRV-08, MCP-41 to MCP-45, DD-1058, DD-1061

**Decision.** The REST server serves RFC 9728 protected-resource metadata anonymously and adds
`resource_metadata` to its API `401` challenge. The endpoint is handled outside the REST routers and
is not added to the published Atlas OpenAPI document. Existing bearer tokens, browser sign-in,
sessions, CSRF checks, and the `realm="atlas.com"` challenge value stay unchanged.

**Reason.** A new API client can follow `resource_metadata` to the same Keycloak realm that verifies
its tokens. The metadata endpoint needs no token because the client reads it before it has one. The
existing API and dashboard behavior stays intact.

**Alternatives.** A new OAuth client or provider wrapper would add a second authentication path. A
metadata endpoint behind the existing user check would not help a client that has no token yet.

**Consequences.** Deployments need configured public resource URLs for discovery to appear. The
server's existing `401` challenges gain fields, while browser redirects and `503` answers stay as
they are.

### DD-1065. The REST resource follows its configured public URLs

- **Status:** Proposed
- **Increment:** 24.1
- **Date:** 2026-12-23
- **Relates to:** AUT-12, AUT-14, AUT-16, DD-1061

**Decision.** The server chooses a root metadata resource by request host and requires a path-form
request to match one configured resource exactly. It rejects duplicate hosts and never constructs a
resource URL from an unconfigured `Host` header. Host matching ignores case and port. The optional
dashboard host's `/api` resource uses the same exact path-form route when it is enabled.

**Reason.** The webapp exposes the REST API at `/api`, and the optional dashboard host can expose the
same REST surface directly. RFC 9728 requires the returned `resource` value to match the resource
identifier used to fetch the metadata. The configured list and exact path forms make both public
forms valid without trusting forwarded headers. The dashboard's separate `/atlas2/` sign-in flow is
not part of this REST resource.

**Alternatives.** One hard-coded URL would break the standalone `/api` path or the dedicated
dashboard host. Building URLs from `X-Forwarded-Host` or `X-Forwarded-Prefix` would trust headers
the server cannot verify. Allowing several resources on one host would make the root challenge's
resource ambiguous, so duplicate hosts are refused.

**Consequences.** Operators must configure every public API address they want clients to use, with
at most one address per host. The chart derives the `/api` address for the app host and, when
enabled, the dashboard host. An empty list disables discovery and leaves the old challenge unchanged.
