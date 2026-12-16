# aurelius-atlas-server REST API

Every endpoint the Aurelius Atlas server answers, from the code of this version of the docs. It is the
Apache Atlas 2.4.0 REST API under `/api/atlas`, plus the Aurelius additions under `/api/aurelius/v1` and the
App Search engines under `/api/as/v1`.

## The OpenAPI document

Download [aurelius-atlas-server-openapi.json](aurelius-atlas-server-openapi.json), an OpenAPI 3.1 document of
every operation, with the shapes of its bodies and answers. To browse it, open it in any OpenAPI viewer, for
example the Swagger Editor (File, Import file). To call an installation from it, pick a server and give the
viewer an access token.

The document names two servers:

| Server                             | What it is                                                        |
| ---------------------------------- | ----------------------------------------------------------------- |
| `https://azure.aurelius-atlas.com` | The AKS installation                                              |
| `https://localhost:21000`          | The dev server, started with `npx nx serve aurelius-atlas-server` |

The document's version is 2.4.0, the Apache Atlas REST API the server keeps; the release of the server is
the version of these docs.

!!! NOTE "An installation does not serve this document"

    A running server serves its own spec only in development, at `/api/atlas/docs` and
    `/api/atlas/openapi.json`; in production both answer 404 (SRV-08). This page and the file are the
    published copy, built from the same routes.

## Signing in

Every operation needs a Keycloak access token of the installation's realm for the server's client, sent as
`Authorization: Bearer <token>`. Without one the API answers 401. The exceptions, marked _No sign-in_ below,
are the probes (`admin/status`, `admin/liveness`, `admin/readiness`), the sign-in and sign-out pages and the
tenancy question the webapp asks before it signs in.

On an installation with tenants, the token's organization picks the tenant whose catalogue the request reads
and writes.

## Endpoints

The first paragraph of each operation's description; the rule ids point at the increment specs that define
it, and the Java method names at the Apache Atlas 2.4.0 resource it ports.

--8<-- "docs/api-reference/apps/aurelius-atlas-server-endpoints.md"

## Keeping it current

The document and the tables are generated, never edited. After changing a route, run:

```bash
npx nx run aurelius-atlas-server:openapi
```

A unit test fails while the committed files differ from the routes (OAS-04).
