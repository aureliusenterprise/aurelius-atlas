# 24.4 The validate-entity API advertises its auth metadata

- **Status:** in review
- **Pull request:** pending
- **Records:** DD-1070 (Proposed), DD-1071 (Proposed), DD-1074 (Proposed), DD-1077 (Proposed). Relies on
  VE-03, VE-05, AUX-04, AUX-05, MCP-41 to MCP-45, DD-1058, DD-1061, and DD-445.

## Scope

The validate-entity API verifies Keycloak bearer tokens on `POST /` (VE-03), but it does not
advertise its authorization server or metadata address. This increment adds the RFC 9728
protected-resource metadata route, resource selection, and a `resource_metadata` parameter on its
bearer failures. The API is reached through the webapp's `/validate-entity/` proxy, so the chart and
standalone stack also expose its RFC 9728 metadata path.

| Carrier                                                                                                | What lands                                                                        |
| ------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------- |
| `apps/aurelius-atlas-validate-entity/aurelius_atlas_validate_entity/`                                  | The metadata route, resource selection, and the `resource_metadata` challenge     |
| `apps/aurelius-atlas-validate-entity/helm/`                                                            | `resourceUrls` and its render into `AURELIUS_ATLAS_VALIDATE_ENTITY_RESOURCE_URLS` |
| `apps/aurelius-atlas-webapp/nginx.conf.template`                                                       | The proxy location for the resource's RFC 9728 path form                          |
| `apps/aurelius-atlas-webapp/helm/files/nginx.conf.template`                                            | The chart copy of that location                                                   |
| `docker/webapp/nginx.conf`                                                                             | The standalone copy of that location                                              |
| `apps/aurelius-atlas-validate-entity/docker/compose.yaml`                                              | The standalone public URL                                                         |
| `apps/aurelius-atlas-validate-entity/tests/`, `tests/test__charts_*.py`, `tests/test__standalone_*.py` | Tests that name VE-06 to VE-12                                                    |

This increment does not deliver:

- a change to token verification, audience checks, tenant handling, verdict assembly, or the
  catalogue leg;
- a new Keycloak client;
- RFC 8707 resource indicators;
- metadata for the embedder.

## Semantics

The rules use the validate-entity VE series. Each one has a focused test that names it through
`@pytest.mark.covers` when the increment is implemented.

- VE-06. The app answers `GET /.well-known/oauth-protected-resource` at its own root with `200
application/json`, without a token and outside the `POST /` auth dependency. The body carries
  `resource` (VE-07), `authorization_servers` (VE-10), `scopes_supported`
  `["openid", "organization"]`, `bearer_methods_supported` `["header"]`, and `resource_name`
  `Aurelius Atlas validate-entity API`. The `organization` scope is included because tenant selection
  reads that claim. With no resource URL configured, the root route answers `404`.
- VE-07. The root metadata route selects the configured public URL whose host equals the
  request's `Host`, with the first configured URL as the fallback. The app never builds a resource
  URL from a `Host` it was not configured with (DD-1061). A client must reject a document whose
  `resource` differs from the URL it used (RFC 9728 section 3.3), so deployments must list every
  public validate-entity host they expose.
- VE-08. Every `401` from the auth dependency carries
  `WWW-Authenticate: Bearer resource_metadata="<url>"` when a resource URL is configured. `<url>` is
  the RFC 9728 metadata address of VE-07's resource, with
  `/.well-known/oauth-protected-resource` inserted between its host and its path. A missing token and
  a token that fails verification both carry the challenge. No new `scope` challenge parameter is
  added. The `502` for catalogue failures, the `400` draft refusals, and the `200` verdict answers
  stay unchanged. With no resource URL configured, the existing challenge behavior stays unchanged.
- VE-09. The public URLs arrive as `AURELIUS_ATLAS_VALIDATE_ENTITY_RESOURCE_URLS`, a JSON list of
  `https` URLs without a query or fragment and with at most one URL per host. Duplicate hosts are
  rejected at start-up because the host alone cannot select between them. Pydantic canonicalizes
  each URL, including host case, default ports and path segments. The first URL is the fallback. An
  empty list turns the metadata route into `404` and leaves the challenge unchanged.
- VE-10. `authorization_servers` holds one entry: the issuer the gate accepts tokens from,
  `<auth server URL>/realms/<realm>` (VE-03, AUX-05). The metadata route does not call the issuer and
  answers without a token.
- VE-11. The validate-entity chart derives its resource URLs from the umbrella's globals:
  `https://<app host>/validate-entity` when a domain or an explicit host is set. A list set on
  `atlas-validate-entity.resourceUrls` replaces the derived list. Without a domain and without a list,
  nothing renders. The standalone stack sets `https://localhost:9000/validate-entity`.
- VE-12. The webapp's nginx answers `GET /.well-known/oauth-protected-resource/validate-entity`
  by rewriting to the validate-entity app's root metadata route, with the upstream certificate checked
  as for `/validate-entity/` and the `atlas_validate_entity` rate limit. The chart's webapp pod and the
  standalone webapp configuration render the same location. No other `/.well-known` path changes.

## Java origin

Not a port. The validate-entity API is an Aurelius-native surface (ADR 055). Apache Atlas 2.4.0 has
no RFC 9728 protected-resource metadata surface.

## Deviations

None. The route is an Aurelius addition outside the Apache Atlas REST contract. Existing `401`,
`400`, `502`, and `200` answers stay unchanged.

## Acceptance

- `uv run pytest apps/aurelius-atlas-validate-entity/tests`: the metadata route, the per-host
  resource, the `401` challenge, the empty-list behavior, and the issuer field name VE-06 to VE-10
  through `@pytest.mark.covers`.
- `uv run pytest apps/aurelius-atlas-validate-entity/tests/test__aurelius_atlas_validate_entity_app.py
apps/aurelius-atlas-validate-entity/tests/test__aurelius_atlas_validate_entity_settings.py`:
  existing verdict, tenant, and failure behavior still passes.
- `uv run pytest tests/test__charts_aux.py tests/test__charts_webapp.py
tests/test__standalone_webapp.py`: the derived URL and the proxy location name VE-11 and VE-12.
- `nx e2e aurelius-atlas-validate-entity`: existing verdict checks pass, and a configured deployment
  answers the metadata route over HTTPS.
