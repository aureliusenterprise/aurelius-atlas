# aurelius-atlas-mcp

The Aurelius Atlas MCP API: an agent-facing front door over the catalogue. AI
assistants reach the catalogue through the Model Context Protocol (MCP) over
Streamable HTTP instead of learning the raw REST surface
([ADR 072](../../docs/architecture/adr/072-the-catalogue-answers-agents-through-mcp.md),
increment [21.1](specs/21-1-mcp-api/spec.md)).

The app holds no catalogue logic of its own. Sixteen thin tools forward to the
Atlas server and the validate-entity API through the client libraries:
`search_entities`, `get_entity`, `get_lineage`, `search_glossary`, `get_type`,
`list_types`, `list_type_aliases`, `create_type_alias`, `rename_type_alias`,
`delete_type_alias`, `save_entity`, `add_classifications`,
`remove_classification`, `delete_entity`, `validate_entity`, and `server_status`
(MCP-04). Every call carries the **caller's own** bearer token — the app never
signs with a service identity — so the catalogue sees the person behind the agent
(MCP-03, [DV-208](../../docs/architecture/conversion/deviations.md)). A missing or
bad token is refused before any tool runs (MCP-02). Entity write tools require
`atlas-write` (MCP-11); type alias write tools require `atlas-aliases` (MCP-39).

## Surface

| Endpoint                                    | Auth            | Answers                                                            |
| ------------------------------------------- | --------------- | ------------------------------------------------------------------ |
| `POST /`                                    | Keycloak bearer | The MCP Streamable HTTP protocol. Tools answer as MCP tool results |
| `GET /liveness`                             | None            | `200` while the app runs (container healthcheck, MCP-15/MCP-38)    |
| `GET /.well-known/oauth-protected-resource` | None            | The RFC 9728 protected-resource metadata document (MCP-42)         |

A resource with another public path serves its metadata below
`/.well-known/oauth-protected-resource`. For example, a resource at
`https://app.example.com/mcp` serves its document at
`https://app.example.com/.well-known/oauth-protected-resource/mcp`.

A missing or invalid bearer token receives `401` with the existing JSON body and
`WWW-Authenticate: Bearer resource_metadata="<metadata URL>"` (MCP-41). The metadata
document answers anonymously with `resource` and `authorization_servers`. It never
checks a token or calls a catalogue upstream. The extra anonymous route beside
`/` and `/liveness` is DD-1058 (Proposed) in
[`design.md`](specs/21-7-mcp-auth-discovery/design.md).

There is no OpenAPI document. The MCP protocol describes the `POST /` surface
(DD-887).

## Run

```bash
npx nx serve aurelius-atlas-mcp          # https://localhost:21005, dev Keycloak up
uv run pytest apps/aurelius-atlas-mcp/tests   # the unit suite (offline)
```

`nx serve` starts the dev Keycloak; point an MCP client (for example the MCP
inspector) at `https://localhost:21005/` with a bearer token minted for the
webapp's `aurelius` client. The tools call the dev server
(`https://localhost:21000`) and validate-entity (`https://localhost:21003`);
start those with `nx serve` if you want the catalogue answers behind the tools.

## Settings

Every setting is an `AURELIUS_ATLAS_MCP_`-prefixed environment variable read
through pydantic-settings (MCP-16). The dev values live in `.env` (decrypted
from `.env.enc`); `aurelius_atlas_mcp/settings.py` documents each field. The
two required settings are `AURELIUS_ATLAS_MCP_AUTH_SERVER_URL` and
`AURELIUS_ATLAS_MCP_RESOURCE_URL`. The two upstream URLs default to the dev
services.

`AURELIUS_ATLAS_MCP_RESOURCE_URL` names the deployment's one public MCP resource.
It is a full absolute HTTPS URL with no default. The app refuses to start when it
is missing, and it never derives the value from `Host` or forwarded headers. A
deployment configures either its dedicated host root, such as
`https://mcp.example.com/`, or the full URL of its deprecated legacy `/mcp`
surface, such as `https://app.example.com/mcp`. It configures one surface, not
both at the same time.

Pydantic keeps `McpSettings.resource_url` as a normalized `HttpUrl`. A separate
`canonical_resource` string property keeps the normalized trailing slash on a root
URL for the advertised `resource`. The metadata URL follows RFC 9728 section 3.1.
The app removes the root slash after the host only for this derivation and inserts
`/.well-known/oauth-protected-resource` between the host and the resource path or
query. For example, `https://mcp.example.com/` produces
`https://mcp.example.com/.well-known/oauth-protected-resource`. The development
value is `https://localhost:21005/`. The standalone stack configures its legacy
public URL, `https://localhost:9000/mcp`.

## Deployment

The app deploys with the cluster and the standalone stack (increment
[21.2](specs/21-2-mcp-deployment/spec.md)):

- **Kubernetes**: the `atlas-mcp` chart (next to this README, DD-290) joins the
  umbrella like the aux siblings, with no credential join anywhere (DD-893).
  Agents reach it through the dedicated `mcp.<domain>` host at `/` or the
  deprecated legacy webapp `/mcp/` proxy, which strips its prefix and buffers
  nothing so streamed responses flow (DD-894).
- **Standalone stack**: `docker/compose.yaml` is the stack's piece — the
  proxy's network, the stack's issuer/realm/audience, no published port.
  `docker compose -f docker/docker-compose.yaml up -d` starts it with the
  rest of the stack; agents post to `https://localhost:9000/mcp` or directly
  to `https://localhost:21005/` when it is published.
- There is **no Keycloak realm client** and none is planned: the app has no
  service identity (DV-208), the caller's token is the only credential.

The component chart requires `resourceUrl` with no automatic fallback. The
umbrella requires `atlas-mcp.resourceUrl`. Its stock value is an empty required
placeholder. Every render path supplies the full absolute URL explicitly. Neither
chart derives the value from `global.domain`. See the
[Helm README](../../helm/README.md) for the required values in each render path.
Real deployments replace the non-production values in the shipped overlays with
their own resource URL.

The legacy `/mcp` surface remains a deprecated configurable surface. Its metadata
path is not forwarded by the current webapp nginx. A deployment that uses this
legacy surface must configure its full `/mcp` resource URL and handle discovery
without that forwarded metadata path.

## Testing

The unit suite runs offline against a fake issuer and a fake upstream, and
drives a real MCP client session through the gated app (`nx test
aurelius-atlas-mcp -c ci`). The chain suite (increment
[21.3](specs/21-3-mcp-e2e/spec.md)) runs the image beside a real Atlas server
and the real verdicts API (`npx nx e2e aurelius-atlas-mcp -c ci`): it mints
browser tokens like an agent does, probes the realm's write-role claim before
the stack starts, and proves both sides of the write gate live — a writer's
`save_entity` lands, a reader's write refuses before the server sees it
(MCP-25 to MCP-32, DD-898).
