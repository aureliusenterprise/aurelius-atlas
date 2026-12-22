# 21.7 An MCP client finds where to sign in

- **Status:** planned
- **Pull request:** pending
- **Records:** DD-1058, DD-1059, DD-1060, DD-1061 (relies on MCP-01, MCP-02, MCP-15, MCP-16, MCP-19,
  MCP-33, MCP-37, MCP-40, DD-888, DD-894, DD-960, DD-1057, DD-581, AUT-10, ADR 072)

## Scope

An MCP client such as the Claude app adds Aurelius Atlas by its URL alone, `https://<domain>/mcp`, and
signs the person in through Keycloak, with Entra ID or a password as the tenant has it. Today the front
door answers a request without a token with a bare `401 WWW-Authenticate: Bearer`, and
`/.well-known/oauth-protected-resource` falls through to the webapp's page, so a client that follows the
MCP authorization flow has nowhere to go. This increment makes the front door an OAuth 2.0 protected
resource (RFC 9728) that names Keycloak as its authorization server, and adds the Keycloak client such a
client signs in with.

| Carrier                                                     | What lands                                                                        |
| ----------------------------------------------------------- | --------------------------------------------------------------------------------- |
| `apps/aurelius-atlas-mcp/aurelius_atlas_mcp/`               | The metadata route, the challenge's `resource_metadata`, the resource URL setting |
| `apps/aurelius-atlas-mcp/helm/`                             | `resourceUrls`, rendered into `AURELIUS_ATLAS_MCP_RESOURCE_URLS`                  |
| `helm/templates/_helpers.tpl`, `helm/values.yaml`           | The umbrella join that derives the public MCP addresses                           |
| `apps/aurelius-atlas-webapp/nginx.conf.template`            | The apex proxy for the metadata's path form                                       |
| `docker/` (standalone stack)                                | The same proxy and setting in the standalone gateway and MCP piece                |
| `infra/keycloak/helm/files/aurelius-atlas.json`             | The public client `aurelius-mcp`                                                  |
| `docker/keycloak/aurelius-atlas.json`                       | The same client in the standalone realm                                           |
| `docs/user-guide/examples/add_mcp_client.py`                | Creates the client on an existing realm, which a changed realm file never reaches |
| `docs/user-guide/connect-claude.md`                         | The guide: add the connector, enter the client ID, sign in                        |
| `apps/aurelius-atlas-mcp/tests/`, `tests/test__charts_*.py` | Tests that name MCP-41 to MCP-52                                                  |

| Not delivered                                                                                                                                      | It lands in                                                                                            |
| -------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| The write and type-alias gates reading the tenant's groups while tenancy is on (`auth.py`'s `token_roles` reads client roles only, MCP-11, MCP-28) | Separate work, in progress elsewhere; until it lands, write and alias tools refuse on a tenant install |
| Dynamic Client Registration                                                                                                                        | Not planned (DD-1059)                                                                                  |
| Loopback redirect URIs for local clients (an IDE, a command-line agent)                                                                            | A follow-up client, once one is asked for                                                              |
| Binding a token to the MCP resource (RFC 8707 resource indicators)                                                                                 | A follow-up: Keycloak's `resource-indicators` feature is preview in 26.7                               |
| A rate limit in front of the dedicated `mcp.<domain>` host                                                                                         | The gap 21.4 recorded, unchanged                                                                       |

## Semantics

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| ------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| MCP-41 | `GET /.well-known/oauth-protected-resource` answers `200` without a token, outside the bearer gate like `/liveness` (MCP-15), with the RFC 9728 document: `resource` (the public MCP URL, MCP-42), `authorization_servers` (MCP-45), `scopes_supported` `["openid", "organization"]`, `bearer_methods_supported` `["header"]` and `resource_name` `Aurelius Atlas`.                                                                                                                                                                     |
| MCP-42 | The `resource` a request is answered with is the configured public URL whose host equals the request's `Host`; when none matches, the first configured URL. The app never builds a URL from a `Host` it was not configured with (DD-1061).                                                                                                                                                                                                                                                                                              |
| MCP-43 | Every `401` of the bearer gate carries `WWW-Authenticate: Bearer resource_metadata="<url>", scope="openid organization"`, where `<url>` is the RFC 9728 metadata address of MCP-42's resource: `/.well-known/oauth-protected-resource` inserted between its host and its path. The `503` for an unreachable issuer and every other status are unchanged (MCP-02).                                                                                                                                                                       |
| MCP-44 | The public URLs arrive as `AURELIUS_ATLAS_MCP_RESOURCE_URLS`, a list of `https` URLs (MCP-16's channel). Empty, the metadata route answers `404` and the challenge stays a bare `Bearer`, so an install that sets nothing behaves as before.                                                                                                                                                                                                                                                                                            |
| MCP-45 | `authorization_servers` holds one entry: the issuer the gate verifies tokens against, `<auth server URL>/realms/<realm>` (DD-888), so a client signs in exactly where the tokens the gate accepts come from.                                                                                                                                                                                                                                                                                                                            |
| MCP-46 | The webapp's nginx answers `GET /.well-known/oauth-protected-resource/mcp` by proxying to the MCP upstream's `/.well-known/oauth-protected-resource`, with the upstream certificate verified as for `/mcp` (DD-894's reason) and the `atlas_mcp` rate limit. No other `/.well-known` path changes; the chart's webapp pod and the standalone gateway render the same location.                                                                                                                                                          |
| MCP-47 | The umbrella renders `resourceUrls` into the MCP chart: `https://<domain>/mcp` always (the apex proxy, MCP-37), and before it `https://mcp.<domain>/` while `global.hosts.mcp.enabled` (21.4, MCP-33). A value set on `atlas-mcp.resourceUrls` replaces the derived list.                                                                                                                                                                                                                                                               |
| MCP-48 | On the dedicated host, `https://mcp.<domain>/.well-known/oauth-protected-resource` reaches the MCP app through 21.4's route unchanged, and answers MCP-41's document with `resource` `https://mcp.<domain>/`.                                                                                                                                                                                                                                                                                                                           |
| MCP-49 | The realm carries the public client `aurelius-mcp`: standard flow only (no direct grants, no implicit, no service account), PKCE `S256` required, redirect URIs `https://claude.ai/api/mcp/auth_callback` and `https://claude.com/api/mcp/auth_callback`, no web origins, full scope off. Its default client scopes include `organization`; it carries the Organization Group Membership mapper and an audience mapper that adds `aurelius` to the access token (DD-1060). The production realm and the standalone realm both carry it. |
| MCP-50 | A token the client gets names the person's tenant with its groups, in the shape the webapp's token has (DD-581): a person in one tenant gets that tenant; a person in several chooses one at sign-in. The MCP app and the server accept the token without a change to their audiences, because its `aud` holds `aurelius` (AUT-10).                                                                                                                                                                                                     |
| MCP-51 | `add_mcp_client.py` creates or updates `aurelius-mcp` with MCP-49's settings on an existing realm through the Admin REST API, signed in as Keycloak's administrator; a second run changes nothing.                                                                                                                                                                                                                                                                                                                                      |
| MCP-52 | The user guide's page "Connect Claude to Aurelius Atlas" walks a person through adding the custom connector with the MCP URL and the client ID `aurelius-mcp`, signing in, and checking the connection with `server_status`.                                                                                                                                                                                                                                                                                                            |

## Java origin

Not a port. The MCP front door is Aurelius-only (ADR 072). The behaviour follows RFC 9728 (OAuth 2.0
Protected Resource Metadata), RFC 6750 (the bearer challenge) and the MCP specification's authorization
section, which builds on both.

## Deviations

None from Apache Atlas, which has no MCP front door.

## Acceptance

- `uv run pytest apps/aurelius-atlas-mcp/tests`: the metadata route, the per-host resource, the
  challenge and the setting name MCP-41 to MCP-45 through `@pytest.mark.covers`.
- `uv run pytest tests/test__charts_webapp.py tests/test__charts_aux.py tests/test__charts_edge.py
tests/test__charts_keycloak.py tests/test__standalone_webapp.py`: the nginx location, the umbrella join,
  the dedicated host and the realm client name MCP-46 to MCP-49.
- `nx e2e aurelius-atlas-mcp`: over the wire, a request without a token is a `401` whose challenge names
  the metadata URL, and that URL answers the document (MCP-41, MCP-43, MCP-46).
- `add_mcp_client.py` against the dev Keycloak, run twice (MCP-51).
- On the AKS install, recorded in the PR: `curl -i https://<domain>/mcp` answers the challenge;
  `curl https://<domain>/.well-known/oauth-protected-resource/mcp` answers the document; the Claude app
  connects as a custom connector with the client ID `aurelius-mcp`, the person signs in through Entra ID,
  and `server_status` and `list_type_aliases` answer (MCP-50, MCP-52).
