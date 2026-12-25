# 24.1 The REST API advertises its auth metadata

- **Status:** planned
- **Pull request:** pending
- **Records:** DD-1064 (Proposed), DD-1065 (Proposed), DV-220 (planned). Relies on AUT-01 to AUT-10,
  SRV-06, SRV-08, PFX-01 to PFX-04, MCP-41 to MCP-45, DD-1058, and DD-1061.

## Scope

The Atlas REST server accepts bearer tokens and browser sessions, but it does not advertise its
OAuth authorization server to a new API client. Today an API request without a user receives `401`
with `WWW-Authenticate: Bearer realm="atlas.com"` (AUT-04). A browser on a dashboard page instead
follows the sign-in redirect. This increment gives the API surface an RFC 9728 protected-resource
metadata document and adds `resource_metadata` to the API's `401` challenge. It does not change
sign-in, sessions, CSRF checks, or dashboard redirects.

| Carrier                                                                                       | What lands                                                                              |
| --------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| `apps/aurelius-atlas-server/aurelius_atlas_server/`                                           | The metadata route, resource selection, and the `resource_metadata` challenge parameter |
| `apps/aurelius-atlas-server/helm/`                                                            | `resourceUrls` and its render, derived from the umbrella's globals                      |
| `apps/aurelius-atlas-webapp/nginx.conf.template`                                              | The proxy location for the REST resource's metadata path                                |
| `apps/aurelius-atlas-webapp/helm/files/nginx.conf.template`                                   | The chart copy of that location                                                         |
| `docker/webapp/nginx.conf`                                                                    | The standalone copy of that location                                                    |
| `apps/aurelius-atlas-server/docker/compose.yaml`                                              | The standalone server's public API URL                                                  |
| `apps/aurelius-atlas-server/tests/`, `tests/test__charts_*.py`, `tests/test__standalone_*.py` | Tests that name AUT-11 to AUT-16                                                        |

This increment does not deliver:

- a change to browser sign-in, sessions, CSRF checks, or dashboard redirects;
- a change to accepted audiences, token verification, roles, or tenancy;
- a new Keycloak client;
- RFC 8707 resource indicators or audience-restricted tokens;
- metadata for the embedder. The embedder checks no tokens (DD-432), so it is not an OAuth
  protected resource.

## Semantics

The rules use the server's existing AUT series. Each one has a focused test that names it through
`@pytest.mark.covers` when the increment is implemented.

- AUT-11. The app answers `GET /.well-known/oauth-protected-resource` at its own root and the
  exact path form derived from each configured resource URL with `200 application/json`, without a
  token and outside the user check. Only those exact routes are open; no blanket `/.well-known/*`
  bypass exists. The body carries `resource` (AUT-12), `authorization_servers` (AUT-15),
  `scopes_supported` `["openid"]` with tenancy off or `["openid", "organization"]` with tenancy on,
  `bearer_methods_supported` `["header"]`, and `resource_name` `Aurelius Atlas REST API`. With no
  resource URL configured, the root route answers `404`. The endpoints are outside the REST routers
  and are not added to the published Atlas OpenAPI document (OAS-01 to OAS-04).
- AUT-12. The root metadata route selects the configured public API URL whose host equals the
  request's `Host`, with the first configured URL as the fallback. A path-form request answers only
  when its host and path exactly match one configured resource's derived metadata URL; otherwise it
  answers `404`. The server never builds a resource URL from a `Host` it was not configured with
  (DD-1061). A client must reject a document whose `resource` differs from the URL it used (RFC 9728
  section 3.3), so deployments must list every public API host they expose.
- AUT-13. Every `401` from the server's API refusal path carries
  `WWW-Authenticate: Bearer realm="atlas.com", resource_metadata="<url>"` when a resource URL is
  configured. `<url>` is the RFC 9728 metadata address of AUT-12's resource, with
  `/.well-known/oauth-protected-resource` inserted between its host and its path. The existing
  `realm="atlas.com"` value stays. No new `scope` challenge parameter is added. The browser redirect
  to `login.jsp`, the `503` for an unreachable issuer, and every other status stay as AUT-04 states.
- AUT-14. The public URLs arrive as `AURELIUS_ATLAS_SERVER_RESOURCE_URLS`, a JSON list of `https`
  URLs without userinfo, a query or fragment, and with at most one URL per host. Duplicate hosts are
  rejected at start-up because the host alone cannot select between them. The first URL is the fallback.
  An empty list turns the metadata route into `404` and leaves AUT-04's existing challenge behavior unchanged,
  so an install that sets nothing behaves as before.
- AUT-15. `authorization_servers` holds one entry: the issuer the server's verifier accepts
  tokens from, `<auth server URL>/realms/<realm>` (AUT-02, AUT-10). The metadata route does not call
  the issuer and answers without a token.
- AUT-16. The server chart derives `https://<app host>/api` and, while the dashboard host is
  enabled, `https://<dashboard host>/api`. It renders each host once if both names coincide. A list
  set on `atlas-server.resourceUrls` replaces the derived list. Without a domain and without a list,
  nothing renders. The webapp's nginx answers `GET /.well-known/oauth-protected-resource/api` by
  rewriting to the server's root metadata route, with the upstream certificate checked as for `/api/`
  and the `atlas_api` rate limit. The dashboard host's path-form request reaches the server's exact
  path-form route directly. The standalone stack sets `https://localhost:9000/api` and renders the
  same webapp location. No other `/.well-known` path changes, and dashboard sign-in stays unchanged.

## Java origin

Not a port. Apache Atlas 2.4.0 has no RFC 9728 protected-resource metadata surface. The behavior
follows RFC 9728 and RFC 6750.

## Deviations

DV-220 records the new discovery surface and the `resource_metadata` challenge parameter. The metadata
route is an Aurelius addition outside the Apache Atlas REST contract. The existing `realm="atlas.com"`
value stays.

## Acceptance

- `uv run pytest apps/aurelius-atlas-server/tests`: the metadata route, the per-host resource, the
  `401` challenge, the empty-list behavior, and the issuer field name AUT-11 to AUT-15 through
  `@pytest.mark.covers`.
- `uv run pytest tests/test__charts_server.py tests/test__charts_webapp.py
tests/test__standalone_webapp.py tests/test__standalone_paths.py`: the derived URLs and the proxy
  location name AUT-16.
- `uv run pytest apps/aurelius-atlas-server/tests/test__aurelius_atlas_server_authentication.py
apps/aurelius-atlas-server/tests/test__aurelius_atlas_server_root_path.py`: existing sign-in,
  redirect, CSRF, root-path, and challenge behavior still passes.
- `nx e2e aurelius-atlas-server`: over HTTPS, an anonymous API request answers `401` with
  `resource_metadata`, and that metadata URL answers the document.
