# Connect Claude to Aurelius Atlas

This page connects the Claude app to Aurelius Atlas's MCP front door, so Claude can search the catalogue, read
entities and lineage, and make changes for you with your own rights. You add Aurelius Atlas as a custom
connector by its URL; Claude then sends you to your tenant's sign-in page, and acts as you afterwards.

The install in the examples answers at `azure.aurelius-atlas.com` and its sign-in at
`auth.azure.aurelius-atlas.com`, in the realm `aurelius-atlas`. Replace each with yours throughout.

!!! NOTE "Before you start"

    - You can sign in to the webapp, in a tenant that grants you at least `atlas-read`.
    - The realm has the client `aurelius-mcp`. An install set up from release 21.7 on has it; for an older
      one, an administrator runs [the script below](#add-the-client-to-an-existing-install) once.

## How Claude signs you in

Claude finds the sign-in page by itself. Its first request carries no token, and the front door's refusal
names a document that says where to sign in (RFC 9728). Claude reads it, opens Keycloak in your browser, and
receives a token once you have signed in.

```mermaid
sequenceDiagram
    participant C as Claude
    participant M as MCP front door
    participant K as Keycloak
    C->>M: request without a token
    M->>C: 401, resource_metadata=".../.well-known/oauth-protected-resource/mcp"
    C->>M: GET the metadata
    M->>C: authorization server: auth.../realms/aurelius-atlas
    C->>K: sign in with client aurelius-mcp (your browser)
    K->>C: token: your tenant and its groups
    C->>M: requests with the token
```

The token names your tenant and your groups there, as the webapp's token does. Claude can do what you can do
in the webapp, and nothing more.

## Add the connector

1. In the Claude app, open **Settings** → **Connectors** and choose **Add custom connector**.
2. Enter a name, for example `Aurelius Atlas`, and the URL `https://azure.aurelius-atlas.com/mcp`.
3. Open **Advanced settings** and enter the OAuth client ID `aurelius-mcp`. Leave the client secret empty: the
   client is public and signs in with PKCE.
4. Choose **Add**, then **Connect**. Your browser opens your tenant's sign-in page; sign in as you do for the
   webapp, with Entra ID or a password.

When you belong to more than one tenant, choose the tenant at sign-in. Claude then works in that tenant only;
to switch, disconnect and connect again.

!!! TIP "A dedicated host"

    When the install has the host `mcp.<domain>` turned on, `https://mcp.azure.aurelius-atlas.com/` works as
    the URL too. Both reach the same front door.

## Check the connection

Ask Claude to call the tool `server_status`. It answers the server's version and your session: your user name
and tenant. Then ask for something from the catalogue, for example "search Aurelius Atlas for customer tables".

!!! WARNING "Changes may still be refused"

    The front door's write and type alias tools check your rights the older way, from client roles, while
    tenants hold them in groups. Until that changes, on an install with tenants these tools refuse even when
    your groups allow the change. Reading works.

## When it fails

| What you see                                              | What to check                                                                                                                                                                            |
| --------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Claude says the server needs no sign-in, or 401s          | The install runs a release before 21.7, or its front door has no public URL set: `curl -i https://<domain>/mcp` should name `resource_metadata`                                          |
| Claude says it couldn't register with the sign-in service | The connector was added without the client ID: remove it and add it again with `aurelius-mcp` under **Advanced settings**                                                                |
| You signed in, but Claude says the sign-in failed         | Keycloak refused the token: its log shows `CODE_TO_TOKEN_ERROR` with the reason. "Offline tokens not allowed" means the client lacks the realm role `offline_access`; the script adds it |
| Claude connects as another account of yours               | Your browser's session picked the account: the client's `browser-mcp` flow asks every time; for Entra ID, set the provider's **Prompt** to `select_account` so Microsoft asks too        |
| Keycloak answers `Client not found`                       | The realm lacks `aurelius-mcp`: run the script below                                                                                                                                     |
| Keycloak answers `Invalid parameter: redirect_uri`        | The client lacks Claude's callback address; the script puts it back                                                                                                                      |
| Signed in, but every tool answers 401                     | The token lacks the audience `aurelius`: the client's mapper `aurelius audience` is missing; the script adds it                                                                          |
| Signed in, but `server_status` shows no tenant            | The token lacks the `organization` claim: the scope `organization` or the mapper `organization groups` is missing on the client                                                          |

## Add the client to an existing install

Keycloak reads the realm file once, when it first creates the realm, so an install that already ran keeps
its realm without the new client. An administrator adds it with
[`add_mcp_client.py`](examples/add_mcp_client.py). It asks for Keycloak's administrator (the user of the
Secret `<release>-keycloak-admin`, in the `master` realm) and creates or repairs the client:

```bash
python3 docs/user-guide/examples/add_mcp_client.py --auth-host https://auth.azure.aurelius-atlas.com
```

Running it again changes nothing that is already in place. It sets:

- a public client with the standard flow only and PKCE `S256`;
- the redirect URIs `https://claude.ai/api/mcp/auth_callback` and `https://claude.com/api/mcp/auth_callback`;
- the default scopes, `organization` among them, and the mapper `organization groups`, so the token names the
  tenant;
- the mapper `aurelius audience`, so the front door and the server accept the token;
- the catalogue's client roles in the client's tokens, as the webapp's client has them, and the realm role
  `offline_access`, so Claude can stay connected;
- the browser flow `browser-mcp`, a copy of the realm's browser flow without the SSO cookie, so every
  sign-in asks who signs in.
