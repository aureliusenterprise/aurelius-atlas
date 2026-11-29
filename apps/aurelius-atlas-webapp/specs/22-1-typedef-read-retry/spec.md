# 22.1 The layout dispatch stops keeping a failed typedef read

- **Status:** in review
- **Pull request:** [#500](https://github.com/aureliusenterprise/aurelius-atlas/pull/500)
- **Records:** TYP-01 to TYP-04 new; DD-904 to DD-906 (here); relies on 7.21a
  (DET-15, DD-366), 7.3 (APC-01, APC-04, TYR-01), and the front end state plan
  (finding 1, increment 22.1).

## Scope

The details screen chooses its layout from the entity's type (DET-15). When the
type is not one of the seven names, the screen walks the type's super types, and
each step reads that type's definition through
`GET /api/atlas/v2/types/typedef/name/{name}` (`TypeDefsService.getTypeDefByName`,
TYR-01). The walk keeps one answer per name for the page session, which is
DET-15's rule: no second read for a name, no second URL (APC-01).

The walk keeps a failed read as well. `search/details/sections/layout.state.ts`
resolves every error to "this type has no definition" and stores that in the
same cache entry as a real answer. One timeout, one 500, or one gateway hiccup on
a legitimate type is therefore remembered until the person reloads the page. The
details screen renders the DET-01 default layout instead of the entity's own
m4i layout, shows no alert, and never asks again for that type.

The comment in the code justifies keeping errors because the built-in types
answer `SYSTEM_TYPE`, and that reason is correct for that one case alone. The
server distinguishes the two kinds of answer, and the client can too.

| Delivered                                            | Holds                                                          |
| ---------------------------------------------------- | -------------------------------------------------------------- |
| `search/details/sections/layout.state.ts`            | the cache rule: keep a definite answer, drop one that failed   |
| `search/details/sections/layout.state.spec.ts`       | the four new cases, and fixtures that name the real error code |
| `docs/architecture/conversion/index.md`              | the series 22 roadmap rows                                     |
| `docs/architecture/platform/front-end-state-plan.md` | the plan this increment delivers                               |

Not in scope:

| Not delivered                                                            | Lands with | Why                                                                                                                                            |
| ------------------------------------------------------------------------ | ---------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| An alert when a typedef read fails                                       | –          | The screen already has a defined state for an unknown layout (DET-02's default chrome), and a retry that heals itself needs no notice (DD-906) |
| A retry timer, a backoff, or an immediate re-read for the entity in view | –          | The fix is that a later arrival asks again. A timer adds state this store does not have, and DET-15's walk has none                            |
| The one read seam for the eight stores                                   | 22.2       | This increment is small on purpose. It fixes a defect on the seam that exists today, and 22.2 moves it once it is correct                      |
| Any change to DET-15's dispatch, the seven layouts, or the walk order    | –          | DET-15's rule is unchanged. Only what the walk remembers about a failed read changes                                                           |

## Semantics

The ids are new. "A typedef read" is one call to
`GET /api/atlas/v2/types/typedef/name/{name}` for one type name. "The typedef
cache" is the map in `DetailsLayoutState` that DET-15 names. "A walk" is the
super-type search DET-15 describes for one type name.

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| ------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| TYP-01 | The walk reads each type name at most once while its answer stands. The read is kept in the typedef cache before it settles, so a walk that reaches one name twice (a diamond of super types) or two walks that need one name share the one read (DET-15's rule, restated: no second typedef call, no second URL, APC-01). A cached answer is served without a request.                                                                                               |
| TYP-02 | A read that answers that the name has no definition of its own is a definite answer, and the cache keeps it like any other answer. The server answers that way in two cases, and both end the walk's branch: `ATLAS-400-00-024` for a built-in, an array or a map type (`SYSTEM_TYPE`), and `ATLAS-404-00-001` for a name the registry does not hold (`TYPE_NAME_NOT_FOUND`). A third entity whose walk reaches that name is served from the cache without a request. |
| TYP-03 | A read that fails for any other reason is not an answer about the name, and the cache keeps nothing for it. Any other status, an absent or unrecognised body, and a transport failure all fail this way. A later walk that needs the name asks again, and the walk in flight ends its branch on a null answer, exactly as it does today.                                                                                                                              |
| TYP-04 | An entity whose layout came from a read that TYP-03 drops keeps the DET-01 default layout, and the store starts no read of its own to repair it. It also stops claiming that the type is resolved, so the next entity of that type re-walks and the layout repaints when the read lands. No alert reaches the drawer for a dropped read.                                                                                                                              |

## Aurelius origin

Apache Atlas 2.4.0 has no layout dispatch. The seven layouts and their
super-type walk are the Aurelius Angular dashboard's own code
(`apps/atlas/src/app/search/details/`, ported by DET-15 and DD-366), and its
walk had no typedef cache at all: it read through the legacy type service on
every page. The cache, its memo map, and its error posture are all Aurelius
code from 7.21a.

The two error codes this increment names are the ones Aurelius Atlas already
answers for that route. `libs/python/aurelius-atlas-model/aurelius_atlas_model/errors.py`
carries them, and `libs/python/aurelius-atlas-core/aurelius_atlas_core/typedef_store.py`
raises them from `get_by_name` (TYR-01): `SYSTEM_TYPE` for a type the registry
holds without a definition of its own, and `TYPE_NAME_NOT_FOUND` for a name it
does not hold. The client library already parses the body they travel in
(`atlas-error.ts`, `atlasErrorFrom`, APC-04).

## Deviations

None from Apache Atlas. This increment changes what one Aurelius store
remembers about a failed read, and nothing a parity scenario can observe, so it
adds no row to [Deviations](../../../../docs/architecture/conversion/deviations.md).

## Acceptance

| Check                                                         | Command                                           | Level |
| ------------------------------------------------------------- | ------------------------------------------------- | ----- |
| The new cases pass, and DET-15's existing cases are unchanged | `nx test aurelius-atlas-webapp -c ci`             | 0     |
| The app still type-checks                                     | `npx tsc -p tsconfig.app.json --noEmit`           | 0     |
| Lint clean (0 errors)                                         | `nx lint aurelius-atlas-webapp`                   | 0     |
| The purity gate stays green                                   | `nx run aurelius-atlas-webapp:check-purity`       | 0     |
| Every rule id still names a test                              | `uv run aurelius-atlas-trace check`               | 0     |
| The three docs gates on the pages this increment touches      | prettier, `zensical build --strict`, markdownlint | 0     |

The four new cases in `layout.state.spec.ts`:

1. **TYP-02.** A built-in's `ATLAS-400-00-024` body ends the branch, is kept, and a
   second walk reaching that name asks nothing.
2. **TYP-02.** An unknown name's `ATLAS-404-00-001` body behaves the same way.
3. **TYP-03.** A 500 with an unrecognised body is kept by nothing, and the next walk
   that needs the name reads it again.
4. **TYP-04.** After TYP-03's drop, the store starts no read behind the screen's
   back and the entity keeps the default layout, and the next arrival of that type
   re-walks and takes its layout once the read answers.

The existing fixtures that flushed an empty 404 body now flush the Atlas body the
server really sends, so the cases that mean "this type has no definition" say so
(TYP-02) and the new case for a read that did not answer (TYP-03) is the odd one
out.
