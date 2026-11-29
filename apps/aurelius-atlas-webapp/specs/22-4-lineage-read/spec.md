# 22.4 The details page owns the lineage read

- **Status:** in review
- **Pull request:** [#503](https://github.com/aureliusenterprise/aurelius-atlas/pull/503)
- **Records:** LGY-01 to LGY-07 new; DD-921 to DD-926; supersedes DD-400;
  settles D3; relies on 7.22d (LDG-09, LDG-10, DD-400, DD-415), 7.22e
  (LDG-19..23), 22.2 (FCH-01..04), and the
  [front end state plan](../../../../docs/architecture/platform/front-end-state-plan.md)
  (finding 3, increment 22.4).

## Scope

`LineageModelState` is one root-scoped class. The routed quickview drawer
needs a root scope (DD-415), so the model, the metadata, the loading flag,
the selection, and the picked colours all ride it — and the diagram's child
box starts the read (7.22d's DD-400). Three results follow (the plan's
finding 3). The page renders an answer for a read it never started. The
model, the selection, and the colours outlive the page, so a quickview that
opened against one entity can answer from it after the person leaves. And a
reload mounts the panel and the page's read together, so whether the URL's
concept paints depends on effect ordering between two components that do not
know each other.

This increment splits the store in two. The details page owns the read, and
the app-root singleton keeps the shared surface: the selection, the drawn view,
the colours, and the model the drawer may read (DD-922).

| Delivered                               | Holds                                            |
| --------------------------------------- | ------------------------------------------------ |
| `lineage/lineage-read-state.ts`         | the page-scoped read (LGY-02, LGY-03, LGY-06)    |
| `lineage/lineage-state.ts`              | the shared selection, drawn view, and colours    |
| `lineage/lineage-model.component.ts`    | the box without the fetch trigger (LGY-01)       |
| `search/details/details.component.ts`   | the owner: the read and the leave clear (LGY-01) |
| `search/details/sections/layouts.ts`    | `hasLineageBox`, the read's gate (LGY-01)        |
| `lineage/index.ts`                      | the barrel, same size (LGY-07)                   |
| `docs/architecture/conversion/index.md` | the roadmap row                                  |

Not in scope:

| Not delivered                                       | Lands with | Why                                                                                                                                           |
| --------------------------------------------------- | ---------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| A drawer that answers only about the page it opened | –          | The drawer is a root aux route and cannot see the page's store (DD-415). LGY-05 keeps a model in the shared store while a quickview can open. |
| A page-scoped drawn view                            | –          | The Browse tab sets the drawn view and closes the drawer (LDG-23); the read that would replace the page's answer is not running (DD-923).     |
| A drawer that starts a read when it has no model    | –          | It needs the page's guid, which its route does not carry (DD-925).                                                                            |
| Per-page colour picks                               | –          | UIC-31's session posture stands: picks live until the categories change or the page reloads (DD-420).                                         |
| Any wire or server change                           | –          | The read is the same call, the same client, the same answer.                                                                                  |

## Semantics

The **read** is the `GET /lineage-model/` call for one guid (LDG-01): its
loading flag, its parsed model, and its metadata. The **shared diagram state**
is what the canvas and the routed quickview both read: the selected concept,
the view the reader chose to draw, the colour view's categories, and the
picked colours. The **owner** is the one component that starts the read and
clears what the read replaced — the details screen, the same component that
starts the entity read (DET-08).

| Id     | Rule                                                                                                                                                                                                                                                                                                                                 |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| LGY-01 | The details page starts the lineage read for the guid it shows, beside the entity read (DET-08), and only when its layout carries the box (LDG-09). No child component starts it.                                                                                                                                                    |
| LGY-02 | `LineageReadState` (details-scoped) owns the read: the loading flag, the fetch, and the release (DD-921). The model and the metadata signals stay on `LineageModelState` (root), because a routed quickview can read only a root store (DD-415). The page store is their only writer outside tests (DD-922).                         |
| LGY-03 | A new read releases the page's answer before it asks: the model, the metadata, the loading flag, the selection, the drawn view, and the categories all clear, so a superseded answer never paints (FCH-01). Loading stands from an ask until that ask answers (FCH-03), and destroying the page store ends the pending ask (FCH-04). |
| LGY-04 | When the page that owns the read is destroyed, the same release empties the model, the metadata, the selection, the drawn view, and the categories (DD-924). The picked colours stay (UIC-31, DD-420).                                                                                                                               |
| LGY-05 | The quickview reads the model and the metadata from the root store's signals — the same ones the page wrote. It keeps no copy of its own, so it never answers from a previous entity (DD-415).                                                                                                                                       |
| LGY-06 | The three fetch states do not change (LDG-10, DD-392): pending, drawn, or at rest, and the 204, a failure, and an unparseable document all rest empty. The box and the LDG-32 stat read the page store, the quickview reads the root store, and every fact stays one signal.                                                         |
| LGY-07 | The feature barrel keeps exactly two public names: `LineageModel` and `LineageReadState`. `LineageModelState` leaves the public surface (DD-884, DD-926).                                                                                                                                                                            |

## Aurelius origin

Apache Atlas 2.4.0 has no Aurelius state services, and the legacy lineage box
polls its own fetch onto a page display service. Every LGY rule states
Aurelius behaviour. The rules the increment preserves keep their ids (LDG-01,
LDG-09, LDG-10, LDG-19..25, LDG-32, UIC-30, UIC-31, FCH-01..04), and this
spec only names who owns them.

## Deviations

None from Apache Atlas. This increment changes no wire behaviour and no answer
that leaves the server, so it adds no row to
[Deviations](../../../../docs/architecture/conversion/deviations.md).

## Acceptance

| Check                                                          | Command                                     | Level |
| -------------------------------------------------------------- | ------------------------------------------- | ----- |
| The three fetch states pass on the page-scoped store (LGY-06)  | `nx test aurelius-atlas-webapp -c ci`       | 0     |
| The box, drawer, viewer, and stat cases pass and are unchanged | `nx test aurelius-atlas-webapp -c ci`       | 0     |
| The app still type-checks                                      | `npx tsc -p tsconfig.app.json --noEmit`     | 0     |
| Lint clean (0 errors)                                          | `nx lint aurelius-atlas-webapp`             | 0     |
| The purity gate stays green                                    | `nx run aurelius-atlas-webapp:check-purity` | 0     |
| The box, the quickview, and the drawer round trip still pass   | `nx e2e aurelius-atlas-webapp`              | 2     |

The rule ids here are TypeScript, and `uv run aurelius-atlas-trace check`
reads pytest files only, so the LGY rules join the check's gap list the way
the APC and AEN families already do. Each `LGY-NN` id instead names its
Vitest `it()` title, the convention 8.17 states for this tree.
