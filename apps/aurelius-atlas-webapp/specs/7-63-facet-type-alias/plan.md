# Implementation plan

The plan for the increment specified in [`spec.md`](./spec.md), approved 2026-12-05. The
filter shape was agreed in review: a type tick keeps the VSR-04 pair of legs untouched, and an
alias tick adds one leg of `{all: [{typeAlias: [alias]}, {typeName: [typeName]}]}`.

## Step 1. The door answers the pair facet (VSR-11, VSR-12, VSR-13)

`libs/python/aurelius-atlas-core/aurelius_atlas_core/view_search.py`:

- `alias_path(registry)`: the first keyword `typeAlias` attribute over the registry's entity
  types, as `search.<field_name>` — the shape `door_fields` uses for `owner`. None when no
  entity type defines one.
- `door_fields`: the row `fields[TYPE_ALIAS] = EngineField(Kind.TEXT, path=alias_path(...))`,
  so `filters.typeAlias` reads it and a registry without the attribute answers nothing rather
  than refusing (VSR-12, VSR-01's posture).
- `_facets`: accept `typeAlias` like `serviceType` and `owner`; it never builds a lone terms
  aggregation.
- `_asked`: when `typeAlias` is asked, add a `composite` over (`typeName`, the alias path),
  100 buckets a page. The door pages it through `search_app_search` with the main body's
  `query` and `knn` and `size` 0, until a short page or five pages (VSR-13).
- `search`: fold the buckets to `{value: alias, count, typeName}` entries, drop the empty and
  missing alias, order by count then alias then type, cap at the asked size, and answer them
  under `facets.typeAlias` in request order. The four Atlas facets answer as before (VSR-02).

## Step 2. The door tests

`libs/python/aurelius-atlas-core/tests/test__view_search.py` (rules VSR-11, VSR-12, VSR-13,
`@pytest.mark.covers`): the pair entries, the empty and absent alias left out, the raw
`typeName` answer whole, the no-attribute registry answering empty, and paging past one
composite page.

## Step 3. The client shape

- `libs/angular/aurelius-atlas-data-access/src/lib/atlas/atlas-view.ts`: `FacetEntry` gains
  the optional `typeName` of a pair entry.
- `libs/angular/aurelius-atlas-ui/src/lib/facet-list/facet-list.component.ts`: `FacetItem`
  gains the optional `aliasOfType`, which `toggled` echoes. One facet-list spec pins the echo.
  No markup or style change (DD-971 option A: the label carries the parenthetical).

## Step 4. The store (SDX-12, SDX-13, SDX-14)

`apps/aurelius-atlas-webapp/src/app/search/search.store.ts`:

- `request` asks the fifth facet at the type facet's size and builds the filters: the VSR-04
  pair leg when type names are selected (untouched), then one `all` leg per alias tick.
- `applyFacets` folds `facets.typeAlias` into a seen-set of alias rows (SDX-07's rule), keeps
  only the icon-map types (SDX-10 as extended by DD-973), and leaves `typeAlias` out of the
  other menus.
- `facets` renders the type rows, then the alias rows, labelled `Kafka Topic (Dataset)`
  through `nameDisplay` of the raw type; the alias itself is not translated (MMS-09).
- `toggleType(value, checked, aliasOfType)` routes an alias tick to the pair selection;
  `run`/`explore` clear both selections.

`results.component.ts` hands the echo through. No change to the badges (DD-974), the details
popovers, `TYPE_ICONS`, or `NAME_DISPLAY`.

## Step 5. The store specs

`search.store.spec.ts`: the fifth facet asked; the rows in order with their counts and labels
(SDX-12/13); two types sharing an alias as two rows; an off-map alias row nowhere; the alias
tick's body and the type tick's unchanged VSR-04 body (SDX-14); the seen set keeps alias rows.

## Step 6. The e2e scenario

`test__facet_sidebar_filters_by_type` seeds aliased datasets through the bulk endpoint (the
seed helper gains an optional `typeAlias`), pins the alias rows with the qualified label in
both locales, ticks one alias to the narrowed list, and cleans up by guid. Shared infra is
never restarted (DD-223).

## Step 7. Verify

`uv run pytest libs/python/aurelius-atlas-core/tests/test__view_search.py`,
`nx lint` and `nx typecheck` for the touched Python and Angular projects,
`nx test aurelius-atlas-webapp -c ci`, the ui-lib facet-list test, then
`nx e2e aurelius-atlas-webapp` where Docker is up. Mark the spec `in progress`.
