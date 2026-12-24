# aurelius-atlas-validate-entity

The Aurelius Atlas validate-entity API: an editor draft in, the governance verdicts out —
the validation endpoint the legacy editor called while a record was being edited, ported
from the Aurelius `m4i-validate-entity` service
([ADR 055](../../docs/architecture/adr/055-the-lineage-chain-is-a-named-data-surface.md)).

Introduced by increment 8.3 as the mock the legacy service was
([DV-67](../../docs/architecture/conversion/deviations.md)); made live by 12.7
([ADR 061](../../docs/architecture/adr/061-the-governance-banner-answers-live-verdicts.md),
[DV-153](../../docs/architecture/conversion/deviations.md)). The app reads the ACTIVE
governance rules (`m4i_gov_data_quality`) from the catalogue, keeps the rules of the
draft's own type (the qualified-name prefix of LAS-13, 12.7a), runs each over the draft's
record — its attributes and its picker's picks — with the 12.6 engine, and answers one
boolean verdict per rule — the rule's own guid, name, attribute, dimension, verdict, and
message — plus the rules the vocabulary cannot read (a stored expression of the two legacy
forms reads, 14.6's ASG-02)
([spec](specs/12-7-governance-verdicts/spec.md), amended by
[12.7a](specs/12-7a-governance-verdict-scoping/spec.md)). The code follows the workspace's
example-app layout (DD-209): the collaborators built by `providers/`, the endpoints in
`routes/`, and a thin composition root in `app.py`.

## Endpoints

| Endpoint                                    | Auth            | Answers                                                                   |
| ------------------------------------------- | --------------- | ------------------------------------------------------------------------- |
| `POST /`                                    | Keycloak bearer | `200` the draft's verdicts and unread rules; `400` a draft it cannot read |
| `GET /.well-known/oauth-protected-resource` | –               | RFC 9728 metadata, or `404` without a configured URL (VE-06 to VE-10)     |
| `GET /liveness`                             | –               | `204` while the app runs (the container healthcheck)                      |

The metadata route is anonymous and answers at the app root, outside the `POST /` bearer gate
(VE-06). The app answers `404` when `AURELIUS_ATLAS_VALIDATE_ENTITY_RESOURCE_URLS` is empty. That
setting is a JSON list of the API's public `https` URLs, the fallback first, without userinfo, a
query or fragment, and with one URL per host (VE-09). Each configured URL is canonicalized once:
trailing path slashes are removed, while the authority spelling, host case, default port, and
internal path segments are kept. The app selects a configured URL by the request's `Host` header.
It never derives a public URL from an unconfigured host (VE-07). When a resource URL is
configured, the bearer `401` challenge carries `WWW-Authenticate: Bearer
resource_metadata="<metadata URL>"` (VE-08). The document names the issuer the verifier accepts
tokens from and advertises the `openid` and `organization` scopes (VE-10, VE-06).

The public resource URL carries the webapp's `/validate-entity` path prefix (DD-1071). Its
metadata address is `/.well-known/oauth-protected-resource/validate-entity`. The webapp's nginx
answers that path by rewriting to this app's root metadata route (VE-12). The chart derives
`https://<app host>/validate-entity` from the umbrella's globals, and its `resourceUrls` value
replaces the derived list (VE-11). The standalone stack sets
`https://localhost:9000/validate-entity`. The app registers only the root well-known path.

The rules read signs as the app's **own** service identity (VEV-04), unless the caller acts in
a tenant: then it reads that tenant's rules with the caller's token, and caches them per tenant
([12.7f](specs/12-7f-verdicts-per-tenant/spec.md), DD-820). The catalogue leg travels one
circuit breaker: an unreachable or refusing catalogue — or a cluster without the realm join —
answers `502`, never a no-rules answer (VEV-06).

The app answers its OpenAPI document at `/openapi.json` and the Swagger UI at `/docs` under
development only (`AURELIUS_ATLAS_VALIDATE_ENTITY_ENVIRONMENT=development`, which the dev `.env`
sets), so `npx nx serve` shows both (AUX-07, 8.23). Production answers `404`.

## Run

```bash
npx nx serve aurelius-atlas-validate-entity   # https://localhost:21003, dev Keycloak + collector up
npx nx test aurelius-atlas-validate-entity -c ci
npx nx e2e aurelius-atlas-validate-entity     # the image + a real server, realm tokens, real TLS
```

The e2e suite stands a real Atlas server beside the app (8.2's chain pattern): it seeds
governance rules through the catalogue and reads them back as live verdicts. The `502`
case stays a unit proof on a closed pool (DD-200's seam), never a stopped container
(DD-223).
