# aurelius-atlas-server REST API

This page lists every endpoint the Aurelius Atlas server answers in this version of the docs. It covers the
Apache Atlas 2.4.0 REST API under `/api/atlas`, the Aurelius additions under `/api/aurelius/v1`, and the
App Search engines under `/api/as/v1`.

## The OpenAPI document

Download [aurelius-atlas-server-openapi.json](aurelius-atlas-server-openapi.json). It is an OpenAPI 3.1
document of every operation, with the shapes of its request bodies and responses. Open it in any OpenAPI
viewer, such as Swagger Editor (File, Import file). To call an installation from it, pick a server and give
the viewer an access token.

The document names two servers:

| Server                             | What it is                                                        |
| ---------------------------------- | ----------------------------------------------------------------- |
| `https://azure.aurelius-atlas.com` | The AKS installation                                              |
| `https://localhost:21000`          | The dev server, started with `npx nx serve aurelius-atlas-server` |

The document's version is 2.4.0, the Apache Atlas REST API version the server keeps. The server release is
the version of these docs.

!!! NOTE "An installation does not serve this document"

    A running server serves its own spec only in development, at `/api/atlas/docs` and
    `/api/atlas/openapi.json`. In production both answer 404 (SRV-08). This page and the file are the
    published copy, built from the same routes.

## Signing in

Every operation requires a Keycloak access token of the installation's realm for the server's client, sent
as `Authorization: Bearer <token>`. Without one the API answers 401. The exceptions, marked _No sign-in_
below, are the probes (`admin/status`, `admin/liveness`, `admin/readiness`), the sign-in and sign-out pages,
and the tenancy question the webapp asks before it signs in.

On an installation with tenants, the token's organization picks the tenant whose catalogue the request reads
and writes.

## Endpoints

Each operation description starts with its first paragraph. The rule ids point to the increment specs that
define the behaviour, and the Java method names point to the Apache Atlas 2.4.0 resource it ports.

--8<-- "docs/api-reference/apps/aurelius-atlas-server-endpoints.md"

## Keeping it current

The document and tables are generated. Do not edit them. After changing a route, run:

```bash
npx nx run aurelius-atlas-server:openapi
```

A unit test fails while the committed files differ from the routes (OAS-04).
