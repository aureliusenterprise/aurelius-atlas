# 0.7 The REST API published

- **Status:** in review
- **Pull request:** [#554](https://github.com/aureliusenterprise/aurelius-atlas/pull/554)
- **Records:** no new ADR. DD-1029 in [design.md](./design.md).

## Scope

A running server serves its OpenAPI spec only in development (SRV-08), so no installation shows a reader
which endpoints it answers: on AKS, `/api/atlas/docs` and `/api/atlas/openapi.json` answer 404. This
increment publishes the spec with the docs site instead, built from the routes the server mounts.

This increment delivers:

- `aurelius_atlas_server.published_api`: the document and its endpoint tables, and the command that writes
  them,
- the Nx target `aurelius-atlas-server:openapi`, which writes and formats both,
- the docs page [aurelius-atlas-server REST API](../../../../docs/api-reference/apps/aurelius-atlas-server-rest-api.md),
  with the document to download.

This increment does not deliver:

- the spec served by an installation: production keeps its closed surface (SRV-08, DD-363),
- an interactive viewer on the docs site: it would load a third-party script; the page links the file for
  any viewer,
- a generated client.

## Semantics

| Id     | Rule                                                                                                                                                                                                                                                                |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| OAS-01 | The published document names exactly the operations of a built server, with the same component schemas: it is built from the server's `ROUTERS` and the model shapes they name (DD-556). Its `info.version` is `2.4.0`, the Apache Atlas REST API the server keeps. |
| OAS-02 | The document names the servers, the AKS installation and the dev server, and the bearer scheme `keycloakBearer` as its default security. An operation on a path that needs no user (`is_open`, AUT-01) states an empty security; every other inherits the default.  |
| OAS-03 | The endpoint tables list every operation of the document once, under its first tag in the order the tags first appear: its method, its path and the first paragraph of its description. An operation that needs no sign-in says so.                                 |
| OAS-04 | The docs site's copy of the document and the tables equal what the routes give; a unit test fails otherwise. `nx run aurelius-atlas-server:openapi` writes them again.                                                                                              |

## Java origin

Not a port. Apache Atlas 2.4.0 publishes its REST API as Enunciate-generated pages from its resource
classes; this increment publishes the same kind of reference from the Python routes.

## Deviations

None against Apache Atlas's REST behaviour: no route changes.

## Acceptance

- `apps/aurelius-atlas-server/tests/test__aurelius_atlas_server_published_api.py` asserts OAS-01 to OAS-04.
  Run with `uv run pytest apps/aurelius-atlas-server/tests/test__aurelius_atlas_server_published_api.py`.
- `uv run zensical build --strict` builds the page with its tables and copies the document to the site.
