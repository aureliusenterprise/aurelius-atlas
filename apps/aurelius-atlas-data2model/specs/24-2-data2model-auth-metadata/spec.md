# 24.2 The data2model API advertises its auth metadata

- **Status:** planned
- **Pull request:** pending
- **Records:** DD-1066 (Proposed), DD-1067 (Proposed), DD-1072 (Proposed). Relies on DTM-10, AUX-04,
  AUX-05, MCP-41 to MCP-45, DD-1058, and DD-1061.

## Scope

The data2model API verifies Keycloak bearer tokens on `POST /extract` (DTM-10), but it does not
advertise its authorization server or metadata address. This increment adds the RFC 9728
protected-resource metadata route, resource selection, and a `resource_metadata` parameter on its
bearer failures. The data2model chart has no public host or ingress, so its stock render leaves
metadata disabled until an operator names a public URL.

| Carrier                                                     | What lands                                                                    |
| ----------------------------------------------------------- | ----------------------------------------------------------------------------- |
| `apps/aurelius-atlas-data2model/aurelius_atlas_data2model/` | The metadata route, resource selection, and the `resource_metadata` challenge |
| `apps/aurelius-atlas-data2model/helm/`                      | `resourceUrls` and its render into `AURELIUS_ATLAS_DATA2MODEL_RESOURCE_URLS`  |
| `apps/aurelius-atlas-data2model/tests/`                     | Tests that name DTM-13 to DTM-18                                              |

This increment does not deliver:

- a public ingress or webapp proxy for data2model;
- a change to token verification, audience checks, extraction behavior, or the `503` issuer outage
  answer;
- a new Keycloak client;
- RFC 8707 resource indicators.

## Semantics

The rules use the data2model DTM series. Each one has a focused test that names it through
`@pytest.mark.covers` when the increment is implemented.

- DTM-13. The app answers `GET /.well-known/oauth-protected-resource` at its own root with `200
application/json`, without a token and outside the `/extract` auth dependency. The public path form
  derived from a resource URL is exposed only by the deployment's proxy; this increment adds no proxy
  for data2model. The body carries `resource` (DTM-14), `authorization_servers` (DTM-17),
  `scopes_supported` `["openid"]`, `bearer_methods_supported` `["header"]`, and `resource_name`
  `Aurelius Atlas data2model API`. The app does not read the organization claim, so it does not
  advertise `organization`. With no resource URL configured, the root route answers `404`.
- DTM-14. The root metadata route selects the configured public URL whose host equals the
  request's `Host`, with the first configured URL as the fallback. The app never builds a resource
  URL from a `Host` it was not configured with (DD-1061). A client must reject a document whose
  `resource` differs from the URL it used (RFC 9728 section 3.3), so deployments must list every
  public data2model host they expose.
- DTM-15. Every `401` from the auth dependency carries
  `WWW-Authenticate: Bearer resource_metadata="<url>"` when a resource URL is configured. `<url>` is
  the RFC 9728 metadata address of DTM-14's resource, with
  `/.well-known/oauth-protected-resource` inserted between its host and its path. A missing token and
  a token that fails verification both carry the challenge. No new `scope` challenge parameter is
  added. The `503` for an unreachable issuer stays unchanged. With no resource URL configured, the
  existing challenge behavior stays unchanged.
- DTM-16. The public URLs arrive as `AURELIUS_ATLAS_DATA2MODEL_RESOURCE_URLS`, a JSON list of
  `https` URLs without a query or fragment and with at most one URL per host. Duplicate hosts are
  rejected at start-up because the host alone cannot select between them. The first URL is the
  fallback. An empty list turns the metadata route into `404` and leaves the challenge unchanged.
- DTM-17. `authorization_servers` holds one entry: the issuer the gate accepts tokens from,
  `<auth server URL>/realms/<realm>` (DTM-10, AUX-05). The metadata route does not call the issuer
  and answers without a token.
- DTM-18. The data2model chart renders `resourceUrls` into
  `AURELIUS_ATLAS_DATA2MODEL_RESOURCE_URLS` only when the list is set. It derives no URL because it
  exposes no public host. An explicit list alone turns the app route on. A path-bearing resource URL
  also needs an exact deployment proxy to its root metadata route; this increment does not add that
  proxy.

## Java origin

Not a port. The data2model API is an Aurelius-native surface (ADR 055). Apache Atlas 2.4.0 has no
RFC 9728 protected-resource metadata surface.

## Deviations

None. The route is an Aurelius addition outside the Apache Atlas REST contract. Existing `401` and
`503` statuses stay unchanged.

## Acceptance

- `uv run pytest apps/aurelius-atlas-data2model/tests`: the metadata route, the per-host resource,
  the `401` challenge, the empty-list behavior, and the issuer field name DTM-13 to DTM-17 through
  `@pytest.mark.covers`.
- `uv run pytest apps/aurelius-atlas-data2model/tests/test__aurelius_atlas_data2model_settings.py
apps/aurelius-atlas-data2model/tests/test__aurelius_atlas_data2model_app.py`: the setting and
  existing authentication behavior still pass.
- `uv run pytest tests/test__charts_aux.py`: the chart renders `resourceUrls` only when set and
  derives no URL DTM-18.
- `nx e2e aurelius-atlas-data2model`: existing valid-token and missing-token checks pass, and a
  configured deployment answers the metadata route over HTTPS.
