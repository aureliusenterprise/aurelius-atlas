# 21.7 MCP OAuth protected-resource discovery

- **Status:** planned
- **Pull request:** —
- **Records:** ADR 072 (Proposed), DD-887, DD-888 (accepted), DD-960 (accepted), DD-1057 (Proposed),
  DD-1058 (Proposed); cites [21.1](../21-1-mcp-api/spec.md) (MCP-01, MCP-02, MCP-15/MCP-38, MCP-16, MCP-40),
  [21.4](../21-4-mcp-public-host/spec.md) (MCP-33 to MCP-37),
  [21.5](../21-5-mcp-liveness-200/spec.md) (MCP-38), and
  [21.6](../21-6-mcp-type-alias-tools/spec.md) (MCP-39). RFC 9728 and the MCP authorization specification.

The MCP front door must let an OAuth client discover its authorization server. A request without a valid
bearer token currently receives `401` with the bare `WWW-Authenticate: Bearer` challenge. There is no
protected-resource metadata document.

This increment adds the discovery challenge and metadata route required by
[RFC 9728](https://www.rfc-editor.org/rfc/rfc9728) and the MCP authorization specification. It keeps the
existing token verification and the caller-token forwarding rules unchanged.

## Scope

In scope:

- A `401` discovery challenge on MCP requests that `BearerGate` refuses for a missing or invalid bearer
  token.
- An anonymous `GET` route at the RFC 9728 well-known path that answers protected-resource metadata.
- The metadata values that identify the MCP resource and its authorization server.
- Unit tests for the challenge, metadata response, settings, and unchanged gate behaviour.

The app requires one full absolute public MCP resource URL through the
`AURELIUS_ATLAS_MCP_RESOURCE_URL` environment variable, read as `McpSettings.resource_url` under the
`AURELIUS_ATLAS_MCP_` prefix rule. The setting is required with no default. The production MCP Helm chart
requires the `resourceUrl` value with no automatic fallback and never derives it from `global.domain`.
The deployment must configure both values for the same single resource identifier.

A deployment has one resource identifier per MCP surface, never simultaneous dedicated-host and legacy-alias
identifiers. The dedicated host uses its full root URL, for example `https://mcp.example.com/`. A deployment
that still uses the deprecated legacy `/mcp` surface configures that surface's full URL through Helm, for
example `https://app.example.com/mcp`. The app never derives a resource URL from `Host` or forwarded headers.

Out of scope:

- Changing token verification, token audiences, write authorization, or forwarding the caller's token.
- Implementing the authorization server, dynamic client registration, or the browser OAuth flow. Keycloak
  remains the authorization server.
- Changing `/liveness`, the dedicated-host listener, certificate, route, or NetworkPolicy.
- Adding an Atlas-compatible Java behaviour or a deviations-ledger entry.
- Deriving a resource URL from `Host` or forwarded headers, or advertising two resource identifiers
  simultaneously for the dedicated host and the legacy `/mcp` surface.

## Semantics

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| ------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| MCP-41 | A missing or invalid bearer token on a gated MCP request receives `401` with `WWW-Authenticate: Bearer` and a `resource_metadata` parameter naming the absolute URL of the protected-resource metadata document. The refusal keeps its existing JSON body and occurs before any MCP session or catalogue call. The challenge derives its URL from the same configured/normalized resource URL, never from `Host` or forwarded headers.                                                                                                                                                                                                                                                                                      |
| MCP-42 | An anonymous `GET` request at the RFC 9728 well-known path for the configured MCP resource receives `200`, `Content-Type: application/json`, and a JSON document with `resource` equal to the canonical absolute resource identifier supplied by the separate string property from `McpSettings.resource_url` (preserving the normalized trailing slash on a root URL) and `authorization_servers` containing the issuer identifier derived from the existing `auth_server_url` and `auth_realm` settings. The document omits `scopes_supported` and `bearer_methods_supported` unless their values are explicitly configured later. The metadata route never requires a bearer token and never calls a catalogue upstream. |

MCP-41 and MCP-42 continue the MCP rule series after MCP-40. The metadata path follows RFC 9728 section 3.

The app keeps `McpSettings.resource_url` as a required Pydantic `HttpUrl`; Pydantic normalizes a root URL with
a trailing slash (`https://mcp.example.com/`). A separate canonical string property supplies the public
resource value from that normalized URL and preserves the trailing slash, so Pydantic root-URL reparsing never
changes the advertised `resource` value.

The RFC 9728 metadata URL is derived from that configured/normalized URL by removing the terminating slash
after the host and inserting `/.well-known/oauth-protected-resource` between the host and the path or query
(RFC 9728 section 3.1). Configured/canonical resource `https://mcp.example.com/` -> metadata URL
`https://mcp.example.com/.well-known/oauth-protected-resource`; configured resource
`https://app.example.com/mcp` -> metadata URL
`https://app.example.com/.well-known/oauth-protected-resource/mcp`. The metadata document's `resource` is the
canonical string value. The challenge's `resource_metadata` URL is derived from that same configured URL.

## Java origin

Aurelius-native. Apache Atlas 2.4.0 has no MCP server or OAuth protected-resource discovery counterpart. This
increment ports no Java class and adds no Java-to-Python map row. ADR 072 governs the MCP service and its
caller-token posture.

## Deviations

None new. The MCP service already has no Apache Atlas counterpart, and DV-208 covers its caller-token posture.
This increment adds no deviations-ledger entry.

## Acceptance

Run the offline unit suite from the repository root:

```bash
uv run pytest apps/aurelius-atlas-mcp/tests
```

| Test file                 | Proves                                                                                                                                                                                                                                             |
| ------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `tests/test__app.py`      | MCP-41 and MCP-42: the discovery challenge, anonymous metadata response including the root resource trailing slash and derived metadata URLs, metadata fields, and unchanged liveness and MCP behaviour                                            |
| `tests/test__settings.py` | MCP-16 and the configuration needed by MCP-41 and MCP-42, including required `AURELIUS_ATLAS_MCP_RESOURCE_URL` / `McpSettings.resource_url` validation with no default and the separate canonical string property preserving a root trailing slash |

Each new or changed test names its function and rule with
`@pytest.mark.covers(..., rules=["MCP-NN"])`. Existing tests for MCP-02, MCP-15/MCP-38, and MCP-40 remain in
the suite and must continue to pass except where MCP-41 explicitly extends the `401` challenge. No Java parity
scenario is applicable because this increment ports no Java behaviour.
