# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). The
[rules](../../../../docs/architecture/conversion/design-log.md#rules) of the
design log apply: an accepted entry is never edited except its status line, and
a changed decision is a new entry that supersedes the old one.

## DD-921. The lineage read is a details-scoped store, started by the page

- **Status:** Proposed
- **Increment:** 22.4
- **Date:** 2026-11-29
- **Supersedes:** DD-400 (the fetch trigger's placement; the three states it named stand)

**Decision.** `lineage/lineage-read-state.ts` exports `LineageReadState`,
provided in the details screen's `providers` array beside `DetailsState`. It
owns the LDG-01 fetch through one `ReadIntoSignals` seam (FCH-01..04) and
exposes the seam's `loading`. The details screen's constructor starts it from
its own `guid` effect, next to `state.load(guid)` (DET-08), and only when the
resolved layout carries the Lineage Model box (LDG-09). The box keeps its
guid input and drops its `effect` entirely.

**Why.** DD-400 put the trigger in the box so that only a page that draws the
box ever calls. That made the page read signals for a fetch it never started,
which is finding 3's first harm (the LDG-32 stat renders pending for a box the
layout does not carry). One component starting both reads makes the pair one
story: the screen that owns the address owns the calls. The layout check
keeps DD-400's guarantee — a page without the box sends nothing — and a
private `readGuid` field keeps it to one ask per guid, because the layout
resolves after the guid and the effect must re-run when it lands. The seam
brings the supersede guard, the loading flag, and the teardown for free, so
the hand-rolled `latestGuid` compare leaves with the fetch (DD-908's retired
idiom).

**Considered and rejected.** _Keep the trigger in the box and let the page
ask the box_ — the page would reach a child's member for its own data, and the
stat still depends on whether a child mounted. _Read the model unconditionally
when a guid arrives_ — a type whose layout has no lineage box would send a
call the legacy never sent, and the 204 costs a request on every page of every
type. _Give the read to `DetailsState`_ — that store owns the entity view
(DET-08), and its spec says one record; the lineage answer is a second record
with its own three states.

## DD-922. The model and metadata signals stay root-scoped; the page store writes them

- **Status:** Proposed
- **Increment:** 22.4
- **Date:** 2026-11-29
- **Supersedes:** –

**Decision.** The `model` and `metadata` signals stay on `LineageModelState`
(root). The loading flag moves to `LineageReadState`. The page store's read
handlers write the two root signals, and are the only writers outside tests.

**Why.** The quickview is a route in the root `drawer` aux outlet, and a route
there cannot see a page-level provider — the fact DD-415 recorded when it
widened this store to root. The drawer derives its entity index, its tab
conditions, and its Selection table from the model, so a page-only model
leaves the drawer blind. Splitting the store therefore cannot mean moving the
model. It means moving the _read_: one store holds the answer, a second store
owns the call that fills it, and only the page creates that second store. The
loading flag moves because no drawer reads it, and the pending state belongs
to whoever starts the call (the seam's own rule, FCH-03).

**Considered and rejected.** _Move the model to the page store and give the
drawer its own read_ — the drawer has no guid in its route (DD-925), so it
could not ask, and a copy would drift from the box. _Pass the guid in the
drawer route and read twice_ — two calls for one diagram, and the two answers
can differ while both panels are open. _Keep the whole store root-scoped and
add a `release(guid)`_ — the plan's smaller option for D3, and the reason the
plan did not pick it: nothing names the owner, so any component can start a
fetch and the page's loading flag stays borrowed.

## DD-923. `LineageModelState` keeps the shared diagram surface and gains `release()`

- **Status:** Proposed
- **Increment:** 22.4
- **Date:** 2026-11-29
- **Supersedes:** –

**Decision.** `LineageModelState` keeps `model`, `metadata`, `selected`,
`drawnViewId`, `categories`, `categoryColors`, `setCategoryColor()`, and
`activeView()`. It drops `loading`, `load()`, the injected
`LineageModelService`, and the `latestGuid` field. It gains `release()`, which
clears the model, the metadata, the selection, the drawn view, and the
categories, and leaves `categoryColors` alone.

**Why.** Selection and colour are the state the drawer genuinely shares: the
viewer writes a selection and the drawer reads it, and the Browse tab writes a
drawn view the viewer draws (LDG-23). `activeView()` needs the model and the
drawn view in one place, and both live here, so the computed stays. The
`release()` method names the clearing that `load()` did as a side effect, so
the drawer's constructor comment about effect ordering has nothing to race:
selection and categories clear when the page that owned them leaves, and a
reload that mounts the panel and the page together needs no ordering (the
plan's third harm).

**Considered and rejected.** _Page-scope the drawn view too_ — the Browse tab
sets it and closes the drawer, and no read runs at that moment to replace the
page's answer, so the canvas would draw a view it cannot resolve. _Keep a
`clearSelection()` instead of `release()`_ — the drawn view and the categories
are ids into the replaced document just like the selection, and leaving them
recreates the stale-panel harm the increment closes.

## DD-924. Destroying the page store releases the shared surface

- **Status:** Proposed
- **Increment:** 22.4
- **Date:** 2026-11-29
- **Supersedes:** –

**Decision.** `LineageReadState` registers `inject(DestroyRef).onDestroy()`
to call `release()` on both stores: the seam's own (FCH-04) and the shared
surface's (LGY-04). It also calls the shared `release()` at the top of every
`load()`, replacing the old document before the new ask starts.

**Why.** The page store is the object whose life is the page's life, so its
teardown is when a model stops being current. That closes finding 3's second
harm — the model and the selection outlive the page, and a quickview opened
against a previous entity can answer from it. The seam's teardown already ends
the pending ask, so the two calls together make the leaving rule complete:
nothing in flight, nothing on screen, and no answer left in the singleton. A
new read takes the same path, so one fact ("a release drops the old document")
serves both moments.

**Considered and rejected.** _Clear in the details component's destructor hook
instead_ — the component lives longer than the page in the router's reuse
case, and the store is what the drawer would otherwise read stale. _Subscribe
to router navigation events_ — the clear belongs to whoever owns the answer,
and a navigation listener makes the rule invisible from the file that holds
the state. _Clear nothing on a new read and rely on destroy_ — guid-to-guid
navigation reuses this page, so the drawer would serve the previous entity
while the new one loads.

## DD-925. The box and the quickview read; neither starts a read

- **Status:** Proposed
- **Increment:** 22.4
- **Date:** 2026-11-29
- **Supersedes:** –

**Decision.** `LineageModel` injects `LineageReadState` and reads its loading
flag for LDG-10's pending state, plus the model signal for the drawn state. It
keeps the LDG-32 stat's pair of reads on the same two signals.
`LineageModelBrowser` reads the model and metadata from `LineageModelState` as
before. Neither injects `LineageModelService`, and neither calls `load()`.

**Why.** Three readers of one fetch are the point of DD-400's original
decision, and they survive the split. The box's pending state and the page's
stat now read the same object the page set, so the pair cannot disagree about
whether a call is in flight (LGY-06). The quickview keeps its root reads, so
the DD-415 route shape and its tab conditions do not change at all (LGY-05).
The plan's risk row asks for the three states on the new store: a page store
unit test can pin pending, drawn, and at rest directly, without a box or a
drawer in sight.

**Considered and rejected.** _Let the box pass its fetch state up to the page_
— the page then needs the box mounted to render its own stat, which is the
harm this increment removes. _Give the quickview its own loading line_ — it
never starts a read, so it has no pending state of its own.

## DD-926. The barrel swaps its store name; the feature's internals reach the file

- **Status:** Proposed
- **Increment:** 22.4
- **Date:** 2026-11-29
- **Supersedes:** –

**Decision.** `lineage/index.ts` exports `LineageModel` and
`LineageReadState`. `LineageModelState` leaves the barrel, and `search/`
imports nothing from `lineage/` beyond those two names. The diagram's own
files (`lineage-viewer.component.ts`, `model-browser.component.ts`, and the
tabs) import `LineageModelState` from `./lineage-state` directly.

**Why.** The barrel states what `search/` may use (DD-884), and after the
split `search/` needs the box and the read owner only. The root store is a
diagram fact: the details screen no longer reads the model, the metadata, or
the selection from it, only the loading flag and the model through the read
owner and the box. The drawer still imports it, and it already loads the
component lazily from its own file, so the barrel never carried that route's
chunk. Same count of public names, no widened surface (LGY-07).

**Considered and rejected.** _Export both stores_ — the surface grows to three
names, and a `search/` file could read the model off the singleton and skip
the owner. _Keep only `LineageModelState`_ — the page could not inject the
read owner without a deep import, which is what the barrel exists to stop.
