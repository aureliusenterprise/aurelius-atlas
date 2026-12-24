# aurelius-atlas-data2model

The Aurelius Atlas data2model API: tabular data plus element/relation/view rules in,
an [archimate3](specs/8-1-data2model-api/spec.md)
model string out — the model-extraction API the legacy lineage graph drew on, ported
from the Aurelius `m4i-data2model` service
([ADR 055](../../docs/architecture/adr/055-the-lineage-chain-is-a-named-data-surface.md)).

Introduced by increment 8.1. The rules are pydantic models and the extraction is
plain Python — the port carries no pandas (DD-198) and no `m4i-analytics` (DV-68).
The code follows the workspace's example-app layout (DD-209): the collaborators
built by `providers/`, the endpoints in `routes/` (the extract route calls the
engine directly), and a thin composition root in `app.py`.

## Endpoints

| Endpoint                                    | Auth            | Answers                                                                 |
| ------------------------------------------- | --------------- | ----------------------------------------------------------------------- |
| `POST /extract`                             | Keycloak bearer | `{metadata: […], model: "<ar3 JSON string>"}` (DTM-01)                  |
| `GET /.well-known/oauth-protected-resource` | –               | RFC 9728 metadata, or `404` without a configured URL (DTM-13 to DTM-17) |
| `GET /liveness`                             | –               | `204` while the app runs (the container healthcheck)                    |

The metadata route is anonymous and answers at the app root, outside the `/extract` bearer gate
(DTM-13). The app answers `404` when `AURELIUS_ATLAS_DATA2MODEL_RESOURCE_URLS` is empty. That setting
is a JSON list of the API's public `https` URLs, the fallback first, without a query or fragment, and
with one URL per host (DTM-16). The app selects a configured URL by the request's `Host` header. It
never derives a public URL from an unconfigured host. When a resource URL is configured, the bearer
`401` challenge carries `WWW-Authenticate: Bearer resource_metadata="<metadata URL>"` (DTM-15).

The chart renders its `resourceUrls` value into `AURELIUS_ATLAS_DATA2MODEL_RESOURCE_URLS` only when
an operator sets it. The chart derives no public URL because it exposes no public host or ingress
(DTM-18). A path-bearing resource URL also needs an exact deployment proxy to the root metadata
route. Increment 24.2 adds no proxy.

The app answers its OpenAPI document at `/openapi.json` and the Swagger UI at `/docs` under
development only (`AURELIUS_ATLAS_DATA2MODEL_ENVIRONMENT=development`, which the dev `.env` sets),
so `npx nx serve` shows both (AUX-07, 8.23). Production answers `404`.

## Run

```bash
npx nx serve aurelius-atlas-data2model   # https://localhost:21001, dev Keycloak + collector up
npx nx test aurelius-atlas-data2model -c ci
npx nx e2e aurelius-atlas-data2model
```
