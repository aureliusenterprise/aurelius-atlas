# 16.7 The search door holds the catalogue's types only

- **Status:** in review
- **Pull request:** [#559](https://github.com/aureliusenterprise/aurelius-atlas/pull/559)
- **Records:** DD-1031 (the search door holds the `m4i_` types only, superseding DD-586's every type; amends
  AVR-11 in place). Relies on AVR-03 and AVR-08 (the door's filters and answer), AVR-09 (active entities
  only), ASD-04 (an entity awaiting its document is stale) and ADR 058 (the data dictionary's `m4i_` types).

## Scope

A tenant without catalogue data showed strange results in the webapp's search: the server's own
bookkeeping entities. On the AKS install, the `acme` tenant's entity index holds 336 `__AtlasMetricsStat`
(the metrics history, `admin/metricsstats`) and 48 `__AtlasAuditEntry` (the admin audits) and no catalogue
entity, so its search page listed those. The search door answered every active entity (AVR-11, DD-586).

This increment narrows the door to the catalogue's own types, the ones whose name starts with `m4i_`, in
every tenant and without tenancy:

- results, totals and every facet leave other types out, the type facet included,
- a filter cannot bring them back: `filters.typeName` naming another type answers nothing,
- the semantic and hybrid modes search within the same population.

This increment does not change:

- the Atlas REST API: `/api/atlas/v2/search/*`, entity reads and writes still answer every type,
- the read door (`GET /api/aurelius/v1/entity/guid/{guid}`): a details page opened by GUID still reads any
  entity,
- what the server stores: the metrics and audit entities stay, as Atlas keeps them.

## Semantics

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                                     |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| AVR-14 | The search door holds only the active entities whose type name starts with `m4i_`. An entity of any other type (Atlas's own types such as `Asset` or `DataSet`, the server's `__AtlasMetricsStat` and `__AtlasAuditEntry`) is in no card, no facet count and no total, in every mode, whatever the request's `filters` ask; a filter naming such a type answers nothing. |

## Java origin

Not a port: the view family is Aurelius's own surface (ADR 064). Apache Atlas's basic search, which the
Atlas REST API keeps, is unchanged.

## Deviations

None against Apache Atlas. Against 16.2: AVR-11's "every type" is narrowed to the `m4i_` types (DD-1031),
recorded there.

## Acceptance

- `libs/python/aurelius-atlas-core/tests/test__view_search.py`: an `m4i_` entity without a document is in
  the door, and an `Asset`, an `__AtlasMetricsStat` and an `__AtlasAuditEntry` are in no answer, facet or
  total, also when a filter names their types (AVR-11, AVR-14).
  `tests/test__view_search_semantic.py`: the semantic and hybrid modes over the same population.
- `apps/aurelius-atlas-server/tests/test__view_family.py` and `test__view_semantic.py` register the sample
  types as catalogue types (`catalogue_typed`), so the doors' HTTP tests run on what the door holds.
- By hand, on the AKS install: the `acme` tenant's search page shows no results while it holds no
  catalogue entity.
