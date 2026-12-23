# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). Their
[rules](../../../../docs/architecture/conversion/design-log.md#rules) still apply: an accepted entry is
never edited except its status line, and a changed decision is a new entry that supersedes the old one.

## Entries

### DD-1058. Additional anonymous HTTP routes beside the MCP endpoint

- **Status:** Proposed
- **Increment:** 21.7
- **Date:** 2026-12-22

**Decision.** The MCP endpoint sits beside additional anonymous HTTP routes, specifically the RFC 9728
protected-resource metadata route required by MCP-42. DD-1058 supersedes only the route-count clause of
DD-887, the claim that it exposes exactly one extra HTTP route, `GET /liveness`. All other DD-887 decisions
remain intact.

**Reason.** MCP-41 and MCP-42 require an OAuth client to discover the authorization server through a
`resource_metadata` challenge and an anonymous metadata document. The litmus result is No. FastMCP and
Starlette own the route inventory, so this detail is technology-specific. It belongs in `design.md`, not in
an ADR. No ADR is proposed or superseded.

**Alternatives.** Requiring a bearer token on the metadata route breaks anonymous discovery and contradicts
MCP-42. The single-extra-route limit blocks the RFC 9728 metadata route and leaves MCP-41 and MCP-42 without
a discovery surface. An ADR is too broad because FastMCP and Starlette are replaceable technologies.

**Consequences.** The app gains the derived RFC 9728 metadata route beside `/` and `/liveness`. The metadata
route stays anonymous and makes no catalogue upstream call. `/liveness` keeps its current behavior. The
metadata `resource` value is the canonical string derived from `McpSettings.resource_url`; the setting stays
Pydantic's normalized `HttpUrl` and a separate string property preserves a root URL's trailing slash, so
Pydantic root-URL reparsing cannot change the advertised value. The accepted DD-887 body stays unchanged, and
only its status line records the narrow supersession.
