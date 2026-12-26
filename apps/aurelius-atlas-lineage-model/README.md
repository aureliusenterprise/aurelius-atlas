# aurelius-atlas-lineage-model

The Aurelius Atlas lineage-model API: an entity guid in, the entity's lineage
graph fetched from the Atlas metadata API, flattened, and extracted through the
[data2model](../aurelius-atlas-data2model/README.md) API — the AR3 model string the
legacy lineage graph drew, ported from the Aurelius `m4i-lineage-model` service
([ADR 055](../../docs/architecture/adr/055-the-lineage-chain-is-a-named-data-surface.md)).

Introduced by increment 8.2. The app is a proxy with a flattener: it calls the
Atlas `api/atlas/v2/lineage` feed and the 8.1 data2model API, forwarding the caller's
bearer token to both, and answers the extraction verbatim
([spec](specs/8-2-lineage-model-api/spec.md)).
Each upstream is guarded by its own circuit breaker (increment 8.5, DV-77):
repeated outages open the circuit and the 502 arrives fast, without calling the
upstream, until a half-open trial closes it again
([spec](specs/8-5-lineage-model-circuit-breakers/spec.md)).
The code follows the workspace's example-app layout (DD-207, DD-208): the
collaborators built by `providers/`, the endpoints in `routes/` (the lineage
route composes the fetch → flatten → extract flow), and a thin composition
root in `app.py`.

## Endpoints

| Endpoint                                    | Auth            | Answers                                                                    |
| ------------------------------------------- | --------------- | -------------------------------------------------------------------------- |
| `GET /`                                     | Keycloak bearer | the data2model answer, verbatim (`{metadata: […], model: "<ar3 string>"}`) |
| `GET /`                                     | Keycloak bearer | `204` when the guid has no lineage; `400`/`502` on upstream failures       |
| `GET /`                                     | Keycloak bearer | `502` fast, without the upstream call, while a circuit is open (8.5)       |
| `GET /.well-known/oauth-protected-resource` | –               | RFC 9728 metadata, or `404` without a configured URL (LM-16 to LM-20)      |
| `GET /liveness`                             | –               | `204` while the app runs (the container healthcheck)                       |

The metadata route is anonymous and answers at the app root, outside the `/` bearer gate
(LM-16). The app answers `404` when `AURELIUS_ATLAS_LINEAGE_MODEL_RESOURCE_URLS` is empty. That
setting is a JSON list of the API's public `https` URLs, the fallback first, without a query or
fragment, and with one URL per host (LM-19). The app selects a configured URL by the request's
`Host` header. It never derives a public URL from an unconfigured host (LM-17). When a resource URL
is configured, the bearer `401` challenge carries `WWW-Authenticate: Bearer resource_metadata="<metadata
URL>"` (LM-18). The document names the issuer the verifier accepts tokens from and advertises the
`openid` and `organization` scopes (LM-20, LM-16).

The public resource URL carries the webapp's `/lineage-model` path prefix (DD-1069). Its metadata
address is `/.well-known/oauth-protected-resource/lineage-model`. The webapp's nginx answers that
path by rewriting to this app's root metadata route (LM-22). The chart derives
`https://<app host>/lineage-model` from the umbrella's globals, and its `resourceUrls` value
replaces the derived list (LM-21). The standalone stack sets
`https://localhost:9000/lineage-model`. The app registers only the root well-known path.

The app answers its OpenAPI document at `/openapi.json` and the Swagger UI at `/docs` under
development only (`AURELIUS_ATLAS_LINEAGE_MODEL_ENVIRONMENT=development`, which the dev `.env`
sets), so `npx nx serve` shows both (AUX-07, 8.23). Production answers `404`.

## Run

```bash
npx nx serve aurelius-atlas-lineage-model   # https://localhost:21002, dev Keycloak + collector up
npx nx test aurelius-atlas-lineage-model -c ci
npx nx e2e aurelius-atlas-lineage-model     # the chain: app + real data2model + fixture Atlas
```

The Atlas lineage feed is the server's (5.1, DV-69); until it lands, the e2e
chain points the app at a canned-file fixture Atlas (DD-200).
