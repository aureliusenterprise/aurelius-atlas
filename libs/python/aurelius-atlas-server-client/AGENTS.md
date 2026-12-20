# aurelius-atlas-server-client

The Atlas metadata API contract and async client (8.4, DD-203, DD-204).
This file covers wiring specific to this lib; workspace-wide rules live in the
root `AGENTS.md` and `libs/python/AGENTS.md`. See `README.md` for what it is.

## Layout

- `aurelius_atlas_server_client/models.py` — admin DTOs and `AtlasErrorInfo`
- `aurelius_atlas_server_client/lineage.py` — the `api/atlas/v2/lineage/{guid}`
  body models (`LineageInfo` et al., moved here from the 8.2 app by CL-12)
- `aurelius_atlas_server_client/aurelius.py` — the client-side shapes of the
  Aurelius-native routes (`SemanticSearchParameters`, `QualityKind`,
  `QualityVocabulary`, `QualityRuleCheck`, CAV-01..CAV-04, DD-562; the type alias
  vocabulary's `TypeAlias`, `TypeAliasAnswer`, `TypeAliasRequest` and
  `TypeAliasRenameRequest`, CLT-01..CLT-04, DD-1042; the view door's
  `ViewSearchRequest`/`ViewSearchAnswer`, CLV-01, DD-812). The server keeps its
  own copies in `aurelius_atlas_server/models.py`
- `aurelius_atlas_server_client/client.py` — `AtlasClient` (`admin` / `types` /
  `entity` / `glossary` / `relationship` / `search` / `lineage` / `aurelius` /
  `type_aliases` / `view` / `with_token`,
  plus the `get_lineage` alias of `lineage.get`), `AtlasClientError`,
  `ViewVersionConflictError`,
  `KIND_PATHS`;
  `search` mirrors `routes/discovery.py` (CL-13 by 8.4, plus CSD-01..CSD-06,
  8.12 — the DSL search and the saved searches, the 204 of a missing profile
  read as `None`; its Angular twin is `SearchService`, ACS-01..06 of 8.13,
  where the 204 rides the body as `null` per DD-314), GET parameters as query
  parameters with the Java defaults (false, 0) left out;
  `entity` mirrors `routes/entity.py` (CLE-01..CLE-12, 8.9 — bodies from
  `aurelius-atlas-model`, `attr:`/`attr_<n>:` parameters, the client's own
  `DeleteType` per DD-311);
  `glossary` mirrors `routes/glossary.py` (CLG-01..CLG-09, 8.10 — the `_page`
  parameters as absence, the client's own `GlossarySort` per DD-312, the
  import pair as bytes per DD-310);
  `relationship` mirrors `routes/relationship.py` (CLR-01..CLR-04, 8.11);
  `admin` mirrors `routes/admin.py` (the five 8.4 reads plus CLW-01..CLW-07,
  8.11 — the export/import ZIP pair as bytes per DD-310, the import's
  `request` part as a form field per DD-313 — plus CLW-08..CLW-12, 8.24: the
  metrics reads, the audit pair and the replication reads; `mininfo` travels
  on every `metricsstats` call per DD-561, and the 204 of an aging that
  queued nothing reads as `None`);
  `lineage` mirrors `routes/lineage.py` (CL-61..CL-63, 8.8);
  `aurelius` mirrors `routes/quality.py` and `routes/search_by_meaning.py`
  (CAV-01..CAV-04, 8.24 — bodies from `aurelius.py`, DD-562; its Angular
  twins are `SearchByMeaningService` and `QualityRuleService`);
  `type_aliases` mirrors `routes/type_aliases.py` (CLT-01..CLT-04, 8.26,
  DD-1042 — list, create, rename and delete the tenant's curated alias
  vocabulary; its Angular twin is `TypeAliasesService`);
  `view` mirrors `routes/view_search.py` and `routes/view_entity.py`
  (CLV-01..CLV-04, 20.1, DD-812 — `search` and `read` typed, `save` a raw
  `Mapping` because the door reads `meanings` the read wire never carries,
  the stale-save 409 raised as `ViewVersionConflictError` carrying the
  stored `EntityView`)
- `specs/<increment>/spec.md` — the per-module coverage matrices (DD-307): a
  change to a server `routes/*.py` updates its spec's matrix in the same PR.
  The type alias routes are covered by `specs/8-26-client-type-alias-routes/`.

## Wiring Checklist

- Registered in root `pyproject.toml` (members, dev group, `uv.sources`).
- Apps build the client in `create_app` — `AtlasClient(http, token)` over an
  `httpx2.AsyncClient` of their own, whose **pool they close** in the lifespan
  (the client exposes no close, DD-205); the token
  source is `str | Callable[[], str]` — a route forwarding the caller's token
  uses `with_token(token)` per request (shares the pool, closes nothing).
- The roots mirror the server's mounted prefixes, lineage included
  (`LINEAGE_ROOT = api/atlas/v2/lineage`, CL-60, DD-308). The 8.2 app's
  unit/scenario stubs and its e2e `fixture-atlas` answer that path.

## Conventions

- No env vars (CL-01); the `httpx2.AsyncClient` is provided externally (CL-02);
  bearer on every request (CL-03); `AtlasClientError` on >=400 with
  `status_code` and `.info` (CL-04);
  transport failures propagate as `httpx2` errors (CL-05). The type alias
  resource keeps CLT-01..CLT-04 (8.26).
- `routes/admin.py` / `routes/types.py` / `routes/entity.py` /
  `routes/glossary.py` / `routes/relationship.py` / `routes/discovery.py` /
  `routes/lineage.py` / `routes/type_aliases.py` / `routes/view_search.py` /
  `routes/view_entity.py` of the server are the source of truth for paths — mirror
  changes here, and the module spec's matrix, in the
  same PR (the server's
  `e2e/test__aurelius_atlas_server_search_e2e.py` proves the discovery paths
  against the container, and
  `e2e/test__view_family_e2e.py` / `e2e/test__view_mutation_e2e.py` the view
  doors).

## Commands

```bash
uv run pytest libs/python/aurelius-atlas-server-client/tests
```

## Removal

The lineage-model app (8.2) imports `AtlasClient`, `LineageInfo` and
`Direction` from here, and the lineage-model client lib imports `Direction`;
remove those wirings first.
