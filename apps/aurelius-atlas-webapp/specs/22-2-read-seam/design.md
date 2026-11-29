# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). The
[rules](../../../../docs/architecture/conversion/design-log.md#rules) of the
design log apply: an accepted entry is never edited except its status line, and
a changed decision is a new entry that supersedes the old one.

## DD-907. The seam owns the request lifecycle and maps nothing

- **Status:** Proposed
- **Increment:** 22.2
- **Date:** 2026-11-29
- **Supersedes:** –

**Decision.** `ReadIntoSignals` (`search/shared/read-into-signals.ts`) owns
four things: the loading flag, the guard that drops a late answer, the teardown
of the pending subscription, and the dispatch of an answer or an error to the
store's own handler functions. The seam receives the `Observable` when the
store asks, and receives nothing else. The store keeps the value signal and the
mapping from answer to state. The seam holds no copy of the value, so a store
whose record is one object (the details read, the governance box) still writes
that object in one atomic set.

**Why.** The duplicated part of the eight stores is the lifecycle, not the
mapping. `rule-verdicts.state.ts` and `gov-quality.state.ts` both hold one
record signal, and an answer writes two fields of it in one update. A seam that
held the value would have to own the record shape or hand out a compare-and-set
loop, and both are wider than the lifecycle. Keeping the value in the store
means each migrated store keeps its derived computeds untouched, which is what
lets the migration commit touch only the ask path.

**Considered and rejected.** _A seam that owns the value_ — it would need a
writable signal per store plus an apply function per store, which is the same
two pieces with more ceremony, and it cannot write a two-field record atomically
without a third. _`rxResource()` from RxAngular_ — the plan's own non-goals
refuse a state library, the dependency does not exist in this workspace, and the
seam is 60 lines that the FCH cases pin directly. _A base class the stores
extend_ — the stores already differ in what they provide and inject, and a class
hierarchy cannot be created lazily per section the way two seams in one store
are (DD-912).

## DD-908. The guard is a counter of asks, and the guid compare retires

- **Status:** Proposed
- **Increment:** 22.2
- **Date:** 2026-11-29
- **Supersedes:** –

**Decision.** The seam numbers every ask and answers only the newest number
(FCH-01, FCH-02). The `latestGuid` string compare disappears with the details
read's migration. A re-ask of the same guid reads again and paints, because it
is a newer ask.

**Why.** The plan chose this form for one reason, and the code confirms it: a
guid compare cannot express "the same guid, re-asked." The details store needs
exactly that — `reload(guid)` evicts the cache and re-reads the same guid the
screen is already showing (VDR-07, DD-327), and under a guid compare the second
answer is indistinguishable from a stale one. The counter says plainly that the
second ask won. It also matches the three stores that already count, so the
increment deletes one guard shape instead of adding a third.

**Considered and rejected.** _Keep both forms_ — the finding is that two
incompatible forms exist, and `gov-quality.state.ts:129` already carries both
plus an entity-guid equality that a counter subsumes. _Cancel the superseded
ask_ — the wire behaviour today is that a superseded request runs to completion
and its answer is dropped. Aborting it changes what the server counts (DD-909).

## DD-909. A superseded ask drops its answer and keeps its request

- **Status:** Proposed
- **Increment:** 22.2
- **Date:** 2026-11-29
- **Supersedes:** –

**Decision.** When a new ask supersedes an old one, the seam leaves the old
subscription alone and drops its answer at the guard. The same holds when a
store stops a read because its state has nothing left to read. Only the
destroy teardown unsubscribes (DD-910).

**Why.** Unsubscribing an `HttpClient` request does abort the read, and the
webapp's own specs depend on a superseded read staying alive so they can flush
it: "a superseded entity drops the stale answers" (DET-42) flushes both stale
requests and expects them to paint nothing. A superseding ask that unsubscribed
would turn that flush into a cancelled request, and the plan's rule that this
increment changes no answer that leaves the server would break. The guard's
promise in every existing spec (DET-08, DET-51, DET-42) is about what paints,
never about what the server served, so dropping the answer at the guard is both
correct and the smaller wire change.

**Considered and rejected.** _`AbortController` per ask_ — Angular 22's
`HttpClient` has no signal-carrying option to hang it on, so it would need a
newer HTTP seam than this increment owns, and DET-08's "no second client"
evidence would have to be rewritten for no user-visible gain.

## DD-910. Teardown lives in the seam, and cancel is silent

- **Status:** Proposed
- **Increment:** 22.2
- **Date:** 2026-11-29
- **Supersedes:** –

**Decision.** Every seam registers `DestroyRef.onDestroy` at construction and
ends the read still in flight there (FCH-04). The seam exposes the same drop as
a public `stop()`, because a store also needs it when it reaches a state with
nothing to read (the details store's null entity, the box's cleared state) —
that one raises the guard without unsubscribing, per DD-909. Both clear the
loading flag and call neither store handler, so they record nothing and alert
nothing. A superseded read is not ended on destroy: its answer already drops at
the guard, and DD-909's reason for leaving it alone is unchanged when the screen
goes.

**Why.** Today one store of eight does this (`audit-state.ts:80`), and the rest
let a request outlive its screen and rely on the guard to swallow the answer.
That posture is nearly safe but not safe: `ViewEntityService` keeps the last 50
views, and a screen that dies mid-read leaves the details store's loading flag
stuck true until the next ask — a state no store can clear, because nothing is
in flight any more. The teardown removes that case. Cancel is silent because a
screen that no longer exists has nobody to alert, and a failure the person never
saw is not a failure the drawer should show (the ALR-05 family).

**Considered and rejected.** _Let the loading flag stand after destroy_ — the
flag belongs to the ask (FCH-03), and an ask that can no longer answer must not
leave a flag that claims otherwise. _Alert on a cancel_ — see above; the screen
is gone. _Leave the read running after destroy_ — it is today's behaviour in
seven of eight stores, and it is harmless only because the guard swallows the
answer; the request still runs, and the store's teardown cost is the price of
that.

## DD-911. The seam stays out of the failure relay

- **Status:** Proposed
- **Increment:** 22.2
- **Date:** 2026-11-29
- **Supersedes:** –

**Decision.** The seam holds no `failures` signal and calls no alerting path.
It hands the raw error to the store's failure handler (FCH-05), and each store
keeps the posture it had before the seam: the details read holds a failure for
the screen's relay (except 404), the verdicts read stays quiet, and both
governance reads stay quiet.

**Why.** 7.45's relay is the model this increment copies rather than changes. It
is correct because the store decides _what_ a failure means and the screen
decides _when_ to show it. A seam that recorded failures would need to know the
message and severity, which are the store's facts, and would fire alerts for a
store that deliberately swallows.

**Considered and rejected.** _A `failureMessage` option on the seam_ — it would
save each store three lines and force the quiet stores to pass a null, which is
the seam knowing about alerts again.

## DD-912. Two seams in one store, no shared guard

- **Status:** Proposed
- **Increment:** 22.2
- **Date:** 2026-11-29
- **Supersedes:** –

**Decision.** `DetailsGovQualityState` holds two independent seams, one for the
rules read and one for the verdict read (FCH-07). Each counts its own asks and
owns its own loading flag. The box's `loading` signal is the rules seam's, as it
is today: a verdict answer never moves it, and a rules answer never moves the
verdicts map.

**Why.** The store's existing code already splits the two reads exactly this
way (`readRules` owns `loading`, `readVerdicts` never touches it, DET-44). The
shared generation counter is only a convenience that lets one arrival drop both,
and two seams drop both too, because one arrival asks on both. The third guard
in the file, the entity-guid equality inside the record updates, disappears
because a late answer now never reaches the record update at all.

**Considered and rejected.** _One seam over a `forkJoin` of both calls_ — that
would clear `loading` when both answers land instead of when the rules answer
lands, which changes DET-44's spinner and DET-42's test that flushes the two
answers in order. _A seam that returns the value_ — DD-907 covers why the record
stays in the store.

## DD-913. No debounce in the seam, so the editor's two debounces stay

- **Status:** Proposed
- **Increment:** 22.2
- **Date:** 2026-11-29
- **Supersedes:** –

**Decision.** The seam has no debounce, no throttle, and no minimum loading time
(FCH-08). The two hand-rolled debounces in the editor
(`entity-editor.component.ts:612` and `entity-relationship-input.component.ts:202`)
stay exactly where they are, in front of the seam's ask.

**Why.** The plan deletes them only if the seam carries a debounce, and the seam
does not. A debounce is a decision about _when_ to ask, and it belongs to the
form that owns the input; the seam is about what happens after the store asks.
Moving the 200 ms into the seam would give every other read a delay it never had
and would still leave the editor's components owning the timer, because the ask
that debounces is one signal among several the editor combines.

**Considered and rejected.** _A `debounceTime` option on the seam_ — two callers
do not make a seam concern, and EDT-23 pins the delay's value and its trigger,
not its location.

## DD-914. Five stores stay off the seam, each for a named reason

- **Status:** Proposed
- **Increment:** 22.2
- **Date:** 2026-11-29
- **Supersedes:** –

**Decision.** This increment migrates three stores. Five keep their hand-rolled
lifecycle: `audit-state.ts`, `related-sections.state.ts`, `layout.state.ts`,
`editor-state.ts`, and `search-state.ts`. Each one's reason is recorded in the
spec's "Not delivered" table, and the plan's risk row (a seam that drifts into a
mini framework) is the shared cause.

**Why.** Each of the five needs a fifth thing the seam deliberately lacks: the
audit store appends a page and refuses a re-ask while one is pending (HST-03,
HST-08), which is the opposite of the FCH-01 supersede rule; the sections store
runs 25-item chunks concurrently and alerts per failed chunk (DET-18), which one
generation number would cancel; the layout store reads through Promises, not
`Observable`s (TYP-01); the editor holds ten distinct requests with no single
"current ask"; and the search store accumulates pages behind its own
end-of-list guard (SRH-04). A seam that covered all five would need pending
visibility, append mode, per-request generations, and a Promise path. That is a
framework, and the plan says no.

**Considered and rejected.** _Migrate the five anyway, seam growth included_ —
the PR would sit near the 1,500-line ceiling with five different lifecycle
questions in one review. _Migrate nothing but the seam_ — the finding is the
duplication, and a seam with three users is a seam that has been proven; a seam
with one test file has not.
