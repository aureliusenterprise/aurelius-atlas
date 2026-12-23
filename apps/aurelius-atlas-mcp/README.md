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
With tenancy on, those rights come from the groups of the caller's tenant in the
token's `organization` claim, as the server reads them, and client roles grant
nothing; the app asks the server whether tenancy is on (MCP-53..MCP-57).

## Surface

| Endpoint                                    | Auth            | Answers                                                                                              |
| ------------------------------------------- | --------------- | ---------------------------------------------------------------------------------------------------- |
| `POST /`                                    | Keycloak bearer | The MCP Streamable HTTP protocol; tools answer as MCP tool results                                   |
| `GET /liveness`                             | –               | `200` while the app runs (container healthcheck, MCP-15/MCP-38)                                      |
| `GET /.well-known/oauth-protected-resource` | –               | The RFC 9728 document naming Keycloak as where to sign in (MCP-41); `404` while no public URL is set |

A refused request's `401` names that document in `WWW-Authenticate`
(`resource_metadata`, MCP-43), so an MCP client such as the Claude app finds
the sign-in by the URL alone ([21.7](specs/21-7-mcp-oauth-discovery/spec.md)).
There is no OpenAPI document and no other route: the protocol itself describes
the surface (DD-887).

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
auth block (`AURELIUS_ATLAS_MCP_AUTH_SERVER_URL`) is the only required setting;
the two upstream URLs default to the dev services. `AURELIUS_ATLAS_MCP_RESOURCE_URLS`
(a JSON list of the public MCP URLs, the fallback first) turns on the OAuth
metadata; the chart derives it from the domain (MCP-47).

## Deployment

The app deploys with the cluster and the standalone stack (increment
[21.2](specs/21-2-mcp-deployment/spec.md)):

- **Kubernetes**: the `atlas-mcp` chart (next to this README, DD-290) joins the
  umbrella like the aux siblings, with one difference — no credential join
  anywhere (DD-893). Agents reach it through the dedicated `mcp.<domain>` host
  at `/` or the legacy webapp `/mcp/` proxy, which strips its prefix and buffers
  nothing so streamed responses flow (DD-894).
- **Standalone stack**: `docker/compose.yaml` is the stack's piece — the
  proxy's network, the stack's issuer/realm/audience, no published port.
  `docker compose -f docker/docker-compose.yaml up -d` starts it with the
  rest of the stack; agents post to `https://localhost:9000/mcp` or directly
  to `https://localhost:21005/` when it is published.
- The app has **no service identity** and no client of its own (DV-208): the
  caller's token is the only credential. The realm's public client
  `aurelius-mcp` (21.7, MCP-49) is what an MCP client signs a person in
  through; its tokens carry the browser's audience, so the app accepts them
  unchanged (DD-1060). Setup for people: the user guide's
  "Connect Claude to Aurelius Atlas".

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
