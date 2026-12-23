# 21.7 Design decisions

## DD-1058 — The bearer gate stays; it learns to point at the metadata

- **Status:** proposed
- **Date:** 2026-12-22
- **Relates to:** MCP-41, MCP-43, MCP-45, MCP-02, MCP-15, DD-888

FastMCP 4.2 ships `RemoteAuthProvider` and, built on it, `KeycloakAuthProvider`. Either serves the
RFC 9728 metadata and adds `resource_metadata` to the challenge, given a token verifier. Adopting one
would put a second verification path beside the app's `BearerGate`, or replace the gate.

The gate stays, and gains the two things the flow needs: the challenge names the metadata URL, and a
custom route serves the document. The reasons:

- The gate verifies through `aurelius-atlas-auth`, the library every service shares. Its rules
  (the `azp`/`aud` union, AUT-10; the issuer's CA, DD-205) and its failure statuses (`503` when the
  issuer cannot be reached, MCP-02) hold for the front door because they hold everywhere. A provider
  would bring FastMCP's own JWT verifier and its own failure answers.
- `KeycloakAuthProvider` assumes Dynamic Client Registration, which this realm does not offer (DD-1059).
- A custom route is already how `/liveness` stays outside the gate (MCP-15), so the metadata route
  follows a pattern the app has.

**Alternatives.** `RemoteAuthProvider` with an adapter that wraps `KeycloakAuth` as a `TokenVerifier`:
the gate's statuses would still change to FastMCP's, and the app would carry an adapter for a few lines
of metadata.

**Consequences.** The document's fields are the app's to keep in step with RFC 9728. The tests pin them.

## DD-1059 — A pre-registered public client, not Dynamic Client Registration

- **Status:** proposed
- **Date:** 2026-12-22
- **Relates to:** MCP-49, MCP-51, MCP-52, DD-581

An MCP client gets its OAuth client either by registering itself (RFC 7591, Dynamic Client
Registration) or by being given a client ID. The Claude app takes a client ID under a custom
connector's advanced settings.

The realm gets one public client, `aurelius-mcp`, and the guide hands out its ID. The reasons:

- Keycloak refuses anonymous registration by default: its "Trusted Hosts" policy admits no host.
  Opening it would let anyone on the internet create clients in the realm.
- A registered client gets only the realm's defaults. The tenant's token needs the `organization`
  scope as a default and the Organization Group Membership mapper on the client (DD-581), which
  registration does not set.
- One client is one place to look for every MCP sign-in, in Keycloak's sessions and events.

**Alternatives.** Registration restricted by a policy to the Claude callback hosts: still one client per
connector added, each without the mapper, and a policy that has to follow every new MCP client.

**Consequences.** A new MCP client with another callback URL needs its redirect URI added to
`aurelius-mcp`, or a client of its own. The client is public and uses PKCE, so it holds no secret to
hand out or rotate.

## DD-1060 — An audience mapper, not one more audience in every service

- **Status:** proposed
- **Date:** 2026-12-22
- **Relates to:** MCP-49, MCP-50, AUT-10, MCP-02

A token the new client gets has `azp` `aurelius-mcp`. The MCP app accepts a token whose `azp` or `aud`
holds `aurelius`, and the server accepts that plus a list of further clients (AUT-10). Something has to
make the new token acceptable.

The client carries an audience mapper that adds `aurelius` to the access token's `aud`. The MCP app and
the server then accept it unchanged. The reasons:

- The token stands for a person signed in, as the webapp's does, with the same tenant and groups. It is
  a browser-class token, and `aurelius` is the audience such tokens carry.
- One mapper in the realm, instead of `aurelius-mcp` in the MCP app's audience, the server's
  `auth.audiences`, and the standalone stack's settings.

**Alternatives.** Adding `aurelius-mcp` to each service's accepted audiences: three settings to keep in
step, and a fourth for each future service the front door forwards to.

**Consequences.** A token of `aurelius-mcp` works wherever a webapp token works, through the API as
much as through MCP. That is the intent: the person's own rights, by either door.

## DD-1061 — The resource follows the address the client used, from a fixed list

- **Status:** proposed
- **Date:** 2026-12-22
- **Relates to:** MCP-42, MCP-44, MCP-47, MCP-48, DD-960, DD-1057

The front door answers at two addresses when the dedicated host is on: `https://<domain>/mcp` through
the webapp's proxy (MCP-37), and `https://mcp.<domain>/` (MCP-33). RFC 9728 has a client check that the
metadata's `resource` is the URL it connected to, so one configured URL would fail clients of the other
address.

The app takes a list of public URLs and answers with the one whose host is the request's `Host`, falling
back to the first. The chart puts the apex URL first: nginx forwards the browser's `Host`, so the apex
matches by name too, and the fallback is the address every install has. The reasons:

- Both addresses work for an OAuth client, as both work today without one.
- The `Host` only selects from the list. A request with a forged `Host` gets the first configured URL,
  never one built from its header, so the metadata cannot be made to point a client elsewhere.
- The app sees no prefix: nginx strips `/mcp` (DD-1057). The list carries the path, so the app need not
  learn it from a header.

**Alternatives.** One URL, the dedicated host's when it is on: the apex address would stop working for
OAuth clients. A URL built from `X-Forwarded-Host` and `X-Forwarded-Prefix`: trusts headers the app
cannot check.

**Consequences.** A new public address for the front door needs its URL in the list; the umbrella derives
the two it knows (MCP-47).

## DD-1062 — The MCP client may hold offline tokens

- **Status:** proposed
- **Date:** 2026-12-23
- **Relates to:** MCP-49, DD-1059

The first sign-in from the Claude app on AKS failed after the person had signed in: Keycloak refused the
code exchange with "Offline tokens not allowed for the user or client". The Claude app asks for
`offline_access`, to keep a refresh token and stay connected. `aurelius-mcp` has full scope off, like the
webapp's client, so a realm role reaches its tokens only through a scope mapping; without one, Keycloak
refuses the whole exchange, not only the refresh token.

The client's scope carries the realm role `offline_access`.

**Alternatives.** Full scope on: every realm role of the person would reach the token. Dropping
`offline_access` from the client's optional scopes: the app's request would still name it and fail.

**Consequences.** A connector stays signed in across Keycloak's session timeouts, until the offline session
idles out (the realm's offline idle timeout) or the person revokes it in the account console. That is how
the person expects a connector to behave; the token still carries only the person's own rights.

## DD-1063 — MCP sign-ins skip the browser session

- **Status:** proposed
- **Date:** 2026-12-23
- **Relates to:** MCP-49, MCP-51, MCP-52

On AKS the person had one account for Aurelius Atlas and another signed in to their browser. Keycloak's
browser flow starts with the SSO cookie, so Connect reused the browser's session and signed the connector
in as the wrong account, without a page to choose on.

`aurelius-mcp` overrides its browser flow with `browser-mcp`: Keycloak's own browser flow of 26.7 for a realm
with organizations, less the cookie step. The identity-provider redirector, the organization step and the
forms stay Keycloak's, so a tenant with its own identity provider still routes there. The realm's browser
flow is unchanged, so the webapp keeps its single sign-on. The realm files carry the flow written out (the
only flows they carry, CHT-75's exception); `add_mcp_client.py` copies the live realm's browser flow, so a
realm whose flow was customised keeps its customisation.

**Alternatives.** `prompt=login` on the authorization request: the Claude app does not let a person add
parameters. Telling people to sign out first: it works once, and it is the first thing a person forgets.

**Consequences.** Every Connect asks for the account, even when the browser's session is the right one. An
identity provider such as Entra ID can still pick its own cached account; its own prompt setting
(`select_account`) governs that, outside this flow.
