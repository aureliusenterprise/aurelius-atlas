# 8.26 Client type alias routes

- **Status:** in progress
- **Pull request:** —
- **Records:** CLT-01..CLT-04; cites 8.4 (CL-01..CL-08, CL-10..CL-13), 8.8 (DD-307), and the server's
  rules TAL-02..TAL-06, TAL-10.

The server's curated type alias vocabulary (7.72) answers four routes under
`/api/aurelius/v1/type-aliases`. The Python client had no resource for them, while
the Angular data-access library already had `TypeAliasesService`. This increment
adds the Python twin.

## Scope

In scope:

- `AtlasClient.type_aliases` — list, create, rename and delete the tenant's alias
  vocabulary (CLT-01..CLT-04).
- The client library's own alias models in `aurelius_atlas_server_client/aurelius.py`
  (DD-562).

Out of scope:

- Server behaviour (TAL-01..TAL-06, TAL-10 stay in the server's spec, cited not
  restated).
- The Angular twin — already delivered by `TypeAliasesService` (7.73).

## Semantics

The 8.4 rules (CL-01..CL-08, CL-10..CL-13) apply to every new method and are not
restated.

| Id     | Rule                                                                                                                                                                                                                                                                                                        |
| ------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CLT-01 | `AtlasClient.type_aliases.list()` answers `GET /api/aurelius/v1/type-aliases` and returns a `TypeAliasAnswer` holding the tenant's aliases (TAL-02).                                                                                                                                                        |
| CLT-02 | `AtlasClient.type_aliases.create(type_name, alias)` answers `POST /api/aurelius/v1/type-aliases` with `{typeName, alias}` and returns the added alias in a `TypeAliasAnswer` (TAL-03, TAL-04). The client validates no alias text; the server answers `BAD_REQUEST` or `TYPE_ALIAS_ALREADY_EXISTS` (CL-12). |
| CLT-03 | `AtlasClient.type_aliases.rename(guid, alias)` answers `PUT /api/aurelius/v1/type-aliases/{guid}` with `{alias}` and returns the renamed alias in a `TypeAliasAnswer` (TAL-10).                                                                                                                             |
| CLT-04 | `AtlasClient.type_aliases.delete(guid)` answers `DELETE /api/aurelius/v1/type-aliases/{guid}` and returns `None` on the 204 (TAL-05).                                                                                                                                                                       |

### The coverage matrix

`routes/type_aliases.py` (4 routes):

| Method and path                               | Server function     | Client method                   | Rule   |
| --------------------------------------------- | ------------------- | ------------------------------- | ------ |
| `GET /api/aurelius/v1/type-aliases`           | `list_type_aliases` | `type_aliases.list` (covered)   | CLT-01 |
| `POST /api/aurelius/v1/type-aliases`          | `create_type_alias` | `type_aliases.create` (covered) | CLT-02 |
| `PUT /api/aurelius/v1/type-aliases/{guid}`    | `rename_type_alias` | `type_aliases.rename` (covered) | CLT-03 |
| `DELETE /api/aurelius/v1/type-aliases/{guid}` | `delete_type_alias` | `type_aliases.delete` (covered) | CLT-04 |

## Java origin

Not a port. Apache Atlas has no curated type alias vocabulary; the server's
`routes/type_aliases.py` is Aurelius-native (DV-218).

## Deviations

None new. DV-218 covers the server surface.

## Acceptance

- `libs/python/aurelius-atlas-server-client/tests/test__aurelius_atlas_server_client_type_aliases.py`
  asserts CLT-01..CLT-04 on the recording transport.
- Run: `uv run pytest libs/python/aurelius-atlas-server-client/tests`.
