# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). The
[rules](../../../../docs/architecture/conversion/design-log.md#rules) of the
design log apply: an accepted entry is never edited except its status line, and
a changed decision is a new entry that supersedes the old one.

## DD-904. The cache keeps an answer, and drops a read that did not answer

- **Status:** Proposed
- **Increment:** 22.1
- **Date:** 2026-11-29
- **Supersedes:** –

**Decision.** `DetailsLayoutState.typedefOf` keeps its memo entry for the two
answers that are definite about the name, and deletes it for any other failure.
The definite pair is the Atlas error body carrying `ATLAS-400-00-024`
(`SYSTEM_TYPE`) or `ATLAS-404-00-001` (`TYPE_NAME_NOT_FOUND`): both say "this
name has no typedef to walk", which is the answer DET-15's comment was written
for. Every other failure — any other status, a body that is not an Atlas error
body, a transport failure — resolves to null for the walk in flight, and drops
the map entry so a later walk asks again.

**Why.** The current code resolves every error to null and keeps it, because the
built-ins answer `SYSTEM_TYPE` and the walk must not walk past them. That reason
covers two codes and the code applies it to every status. The store cannot tell
"a 500 from the gateway" from "`Referenceable` is a built-in", so a person who
opens one entity during a hiccup sees the default layout for that type until
they reload, with no alert and no retry. The server already splits the two
(`typedef_store.get_by_name` raises one code for a type without a definition and
another for an unknown name), and the client library already parses the body
they travel in (`atlasErrorFrom`, APC-04). The split therefore costs one check
of the parsed body against two named codes, and no wire change.

**Considered and rejected.** _Keep caching every failure and add a manual
refresh_ — the screen has no refresh control for the layout, and DET-15 states
the dispatch has none. _Cache nothing and read on every walk_ — DET-15 and APC-01
make the one-read-per-name rule explicit, and a diamond of super types reads one
name twice in a single walk. _Drop the entry on every error including the
built-ins_ — the walk reaches `Referenceable` and `AtlasEntity` through every
entity type's chain, so every entity of every ordinary type would re-read the
built-ins on every arrival.

## DD-905. The retry point is the next arrival, and the guard learns to forget

- **Status:** Proposed
- **Increment:** 22.1
- **Date:** 2026-11-29
- **Supersedes:** –

**Decision.** Nothing retries by itself. The dropped cache entry is the whole
repair: the next entity of that type, or the next walk that reaches the name,
reads it again. On top of that, `resolve()`'s re-resolve guard gains one forget.
When a walk ends on a layout it chose because a read dropped (the answer came
from a null typedef rather than a definite one), the store clears its
`resolvedFor` marker for the entity's own type name. DET-15's walk, its order,
and its in-flight default chrome are unchanged.

**Why.** The guard's rule is "the same type answers from the guard, the cache, or
the layout without a second read" (`layout.state.ts:47`). A dropped read leaves
the guard claiming the type is resolved, so the person who navigates away and
back to the same entity gets the default layout again from the guard, even
though the cache now holds nothing. Clearing the marker for the one name whose
walk ended on a dropped read is the smallest change that keeps DET-15's promise
("without a second read" is about reads, and there was no read to keep). The
entity currently in view keeps its default layout until the person moves to
another entity and back, which is the accepted cost: DET-02's default chrome is
a defined state, and DD-906 refuses a self-repair read for one screen.

**Considered and rejected.** _Clear the guard whenever a walk fails_ — a walk
that reaches a definite answer for its own name but drops one deep in the chain
is still resolved for the name it holds, and clearing on any drop re-reads a
resolved name. _Add a `retry()` the component calls_ — the component has no
signal telling it the layout store failed (TYP-04's no-alert rule), so a public
retry has no trigger without inventing one. _Let the guard keep the claim and
wait for a hard reload_ — that is today's behaviour one level deeper, and it
makes the fix invisible in the exact case that motivated it.

## DD-906. A dropped typedef read alerts nobody

- **Status:** Proposed
- **Increment:** 22.1
- **Date:** 2026-11-29
- **Supersedes:** –

**Decision.** The store records nothing about a dropped read: no failure, no
alert, no signal. The alerts relay (`alertOnFailure`, 7.45) is not wired to
`DetailsLayoutState` and gains no wiring here.

**Why.** The screen has a correct visible state for an unknown type, which is the
DET-01 default layout with DET-02's chrome, and DET-15 says dispatch never
flashes a half-layout. An alert that says "the layout could not be decided"
names a thing a person cannot act on, for a failure that heals on the next
arrival. The failure relay exists for failures the person must see because a
list or a save lost data (ALR-05's family); a layout choice that keeps a
defined fallback is the DET-02 posture, not a failure.

**Considered and rejected.** _Reuse the FailureHolder relay like the sections
store (DET-18)_ — the sections' chunk failures lose cards the person expected to
see, and a default layout loses nothing the person asked for. _Alert once per
name_ — an alert for a failure the user cannot act on trains them to dismiss the
drawer.
