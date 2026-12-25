# 24.3 The lineage-model API advertises its auth metadata

- **Status:** planned
- **Pull request:** pending
- **Records:** DD-1068 (Proposed), DD-1069 (Proposed), DD-1073 (Proposed). Relies on LM-08, LM-10,
  AUX-04, AUX-05, MCP-41 to MCP-45, DD-1058, DD-1061, and DD-384.

## Scope

The lineage-model API verifies Keycloak bearer tokens on `GET /` (LM-08), but it does not advertise
its authorization server or metadata address. This increment adds the RFC 9728
protected-resource metadata route, resource selection, and a `resource_metadata` parameter on its
bearer failures. The API is reached through the webapp's `/lineage-model/` proxy, so the chart and
standalone stack also expose its RFC 9728 metadata path.

| Carrier                                                                                              | What lands                                                                      |
| ---------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| `apps/aurelius-atlas-lineage-model/aurelius_atlas_lineage_model/`                                    | The metadata route, resource selection, and the `resource_metadata` challenge   |
| `apps/aurelius-atlas-lineage-model/helm/`                                                            | `resourceUrls` and its render into `AURELIUS_ATLAS_LINEAGE_MODEL_RESOURCE_URLS` |
| `apps/aurelius-atlas-webapp/nginx.conf.template`                                                     | The proxy location for the resource's RFC 9728 path form                        |
| `apps/aurelius-atlas-webapp/helm/files/nginx.conf.template`                                          | The chart copy of that location                                                 |
| `docker/webapp/nginx.conf`                                                                           | The standalone copy of that location                                            |
| `apps/aurelius-atlas-lineage-model/docker/compose.yaml`                                              | The standalone public URL                                                       |
| `apps/aurelius-atlas-lineage-model/tests/`, `tests/test__charts_*.py`, `tests/test__standalone_*.py` | Tests that name LM-16 to LM-22                                                  |

This increment does not deliver:

- a change to token verification, audience checks, the forwarding of the caller's token, upstream
  failure mapping, or circuit breakers;
- a new Keycloak client;
- RFC 8707 resource indicators;
- metadata for the embedder.

## Semantics

The rules use the lineage-model LM series. Each one has a focused test that names it through
`@pytest.mark.covers` when the increment is implemented.

- LM-16. The app answers `GET /.well-known/oauth-protected-resource` at its own root with `200
application/json`, without a token and outside the `/` auth dependency. The body carries `resource`
  (LM-17), `authorization_servers` (LM-20), `scopes_supported` `["openid", "organization"]`,
  `bearer_methods_supported` `["header"]`, and `resource_name` `Aurelius Atlas lineage-model API`.
  The app advertises `organization` because it forwards the caller's token to the tenant-aware Atlas
  and data2model APIs. With no resource URL configured, the root route answers `404`.
- LM-17. The root metadata route selects the configured public URL whose host equals the
  request's `Host`, with the first configured URL as the fallback. The app never builds a resource
  URL from a `Host` it was not configured with (DD-1061). A client must reject a document whose
  `resource` differs from the URL it used (RFC 9728 section 3.3), so deployments must list every
  public lineage-model host they expose.
- LM-18. Every `401` from the auth dependency carries
  `WWW-Authenticate: Bearer resource_metadata="<url>"` when a resource URL is configured. `<url>` is
  the RFC 9728 metadata address of LM-17's resource, with
  `/.well-known/oauth-protected-resource` inserted between its host and its path. A missing token and
  a token that fails verification both carry the challenge. No new `scope` challenge parameter is
  added. The `503` for an unreachable issuer and the upstream `400`, `204`, and `502` answers stay
  unchanged. With no resource URL configured, the existing challenge behavior stays unchanged.
- LM-19. The public URLs arrive as `AURELIUS_ATLAS_LINEAGE_MODEL_RESOURCE_URLS`, a JSON list of
  `https` URLs without a query or fragment and with at most one URL per host. Duplicate hosts are
  rejected at start-up because the host alone cannot select between them. The first URL is the
  fallback. An empty list turns the metadata route into `404` and leaves the challenge unchanged.
- LM-20. `authorization_servers` holds one entry: the issuer the gate accepts tokens from,
  `<auth server URL>/realms/<realm>` (LM-08, AUX-05). The metadata route does not call the issuer and
  answers without a token.
- LM-21. The lineage-model chart derives its resource URLs from the umbrella's globals:
  `https://<app host>/lineage-model` when a domain or an explicit host is set. A list set on
  `atlas-lineage-model.resourceUrls` replaces the derived list. Without a domain and without a list,
  nothing renders. The standalone stack sets `https://localhost:9000/lineage-model`.
- LM-22. The webapp's nginx answers `GET /.well-known/oauth-protected-resource/lineage-model` by
  rewriting to the lineage-model app's root metadata route, with the upstream certificate checked as
  for `/lineage-model/` and the `atlas_lineage_model` rate limit. The chart's webapp pod and the
  standalone webapp configuration render the same location. No other `/.well-known` path changes.

## Java origin

Not a port. The lineage-model API is an Aurelius-native surface (ADR 055). Apache Atlas 2.4.0 has no
RFC 9728 protected-resource metadata surface.

## Deviations

None. The route is an Aurelius addition outside the Apache Atlas REST contract. Existing `401`,
`204`, `400`, `502`, and `503` answers stay unchanged.

## Acceptance

- `uv run pytest apps/aurelius-atlas-lineage-model/tests`: the metadata route, the per-host resource,
  the `401` challenge, the empty-list behavior, and the issuer field name LM-16 to LM-20 through
  `@pytest.mark.covers`.
- `uv run pytest apps/aurelius-atlas-lineage-model/tests/test__aurelius_atlas_lineage_model_app.py
apps/aurelius-atlas-lineage-model/tests/test__aurelius_atlas_lineage_model_settings.py`: existing
  forwarding, audience, and failure behavior still pass.
- `uv run pytest tests/test__charts_aux.py tests/test__charts_webapp.py
tests/test__standalone_webapp.py`: the derived URL and the proxy location name LM-21 and LM-22.
- `nx e2e aurelius-atlas-lineage-model`: existing chain checks pass, and a configured deployment
  answers the metadata route over HTTPS.
