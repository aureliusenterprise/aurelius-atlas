# 7.72 The tenant's curated type alias vocabulary

- **Status:** in progress
- **Pull request:** –
- **Records:** DD-1035 (the vocabulary is a per-tenant index), DD-1036 (the roles `atlas-read` and
  `atlas-aliases` gate the vocabulary), DD-1037 (aliases are compared case-insensitively), DD-1047
  (vocabulary GUIDs are compared in canonical lower-case form), DD-1048 (rename rolls back the new key and
  GUID lookup reports duplicate GUIDs). Relies on ADR 063 (each tenant has its own store set), MMS-09 (the
  `typeAlias` attribute), and AUZ-02 (the role privilege map).

## Scope

A type alias is the friendly name an entity carries in its `typeAlias` attribute (MMS-09). The
vocabulary is a per-tenant list of alias entries, each in the context of a base entity type and
identified by a GUID. This increment delivers the server side:

- **the store:** a `type-aliases` index in each tenant's store set (TAL-01).
- **the routes:** `GET`, `POST`, `PUT`, and `DELETE` under `/api/aurelius/v1/type-aliases` (TAL-02..TAL-05, TAL-10).
- **the roles:** `atlas-read` grants vocabulary reads, and `atlas-aliases` grants vocabulary changes (TAL-06).
- **provisioning:** the tenant groups `/atlas-read` and `/atlas-aliases`, and the client roles, with
  tenant administrators in both groups.

This increment does not deliver:

- the webapp Type aliases tab or the editor picker (7.73),
- a change to the entity `typeAlias` attribute or the search facet (MMS-09, VSR-11 stand).

## Semantics

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| ------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| TAL-01 | Each tenant's store set has a `type-aliases` index: `aurelius-atlas-type-aliases` for the default set and `aurelius-atlas-tenant-<alias>-type-aliases` for another tenant. The index is created when the store set opens and is removed with the tenant's other indices.                                                                                                                                                                                                |
| TAL-02 | `GET /api/aurelius/v1/type-aliases` answers `{aliases: [{guid, typeName, alias}, ...]}` sorted by base type and stored text. A tenant with no aliases answers an empty list.                                                                                                                                                                                                                                                                                            |
| TAL-03 | `POST /api/aurelius/v1/type-aliases` takes `{typeName: "...", alias: "..."}`. The base type must be a registered entity type; an unknown type answers 404 `ATLAS-404-00-001`. The alias is trimmed; a blank alias or one longer than 200 characters is refused with 400. A duplicate in the same base type, compared case-insensitively, is refused with 409 `AURELIUS-409-00-003`. A successful create answers `{aliases: [{guid, typeName, alias}]}`.                 |
| TAL-04 | An alias is stored as one document keyed by its base type and lower-cased alias, so two aliases that differ only in case cannot both exist in one base type. The stored text keeps the case the admin typed. The entry has a UUID.                                                                                                                                                                                                                                      |
| TAL-05 | `DELETE /api/aurelius/v1/type-aliases/{guid}` removes the entry and answers 204. A malformed GUID is refused with 400 `ATLAS-400-00-021` (DV-161). An unknown UUID answers 404 `AURELIUS-404-00-003`.                                                                                                                                                                                                                                                                   |
| TAL-06 | The role `atlas-read` grants `TYPE_ALIAS_READ`. The role `atlas-aliases` grants `TYPE_ALIAS_READ`, `TYPE_ALIAS_CREATE`, `TYPE_ALIAS_UPDATE`, and `TYPE_ALIAS_DELETE`. With tenancy off these are client roles of the Atlas client; with tenancy on they are tenant groups `/atlas-read` and `/atlas-aliases`. Every route checks its privilege and answers 403 `UNAUTHORIZED_ACCESS` without it. Tenant administrators get both groups; stewards and scientists do not. |
| TAL-10 | `PUT /api/aurelius/v1/type-aliases/{guid}` takes `{alias: "..."}` and renames the entry without changing its base type. A blank or over-long alias is refused with 400; a malformed GUID is refused with 400 `ATLAS-400-00-021` (DV-161); an unknown UUID answers 404 `AURELIUS-404-00-003`; a duplicate in the same base type answers 409 `AURELIUS-409-00-003`.                                                                                                       |

## Java origin

Not a port. Apache Atlas has no curated type alias vocabulary; the `typeAlias` attribute is the
Aurelius metamodel's (MMS-09).

## Deviations

- **DV-218 (Type alias vocabulary):** Aurelius adds a per-tenant alias vocabulary and the role
  `atlas-aliases` beside Apache Atlas's type and entity surface. The Atlas REST API is unchanged.

## Acceptance

- `apps/aurelius-atlas-server/tests/test__aurelius_atlas_server_type_aliases.py` asserts TAL-01 to
  TAL-06.
- `apps/aurelius-atlas-server/tests/test__aurelius_atlas_server_realm_tenants.py`,
  `test__aurelius_atlas_server_tenant_people.py`, and `test__aurelius_atlas_server_authentication.py`
  pin the sixth group and the role set.
- `apps/aurelius-atlas-server/tests/test__aurelius_atlas_server_tenant_stores.py` pins the
  `type-aliases` index in every store set.
- Run: `uv run pytest apps/aurelius-atlas-server/tests libs/python/aurelius-atlas-core/tests`.
