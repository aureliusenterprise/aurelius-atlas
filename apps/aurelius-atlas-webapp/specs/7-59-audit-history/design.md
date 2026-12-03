# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). The
[rules](../../../../docs/architecture/conversion/design-log.md#rules) of the
design log apply: an accepted entry is never edited except its status line, and
a changed decision is a new entry that supersedes the old one.

## DD-950. The Restore sends a JSON value instead of raw text

- **Status:** Proposed
- **Increment:** 7.59
- **Date:** 2026-12-02
- **Supersedes:** –

**Decision.** `AtlasEntitiesService.partialUpdateAttribute` (`atlas-entities.service.ts`)
sends the value as JSON in all cases. For a string it passes a pre-serialized
body with `Content-Type: application/json`, so the door's `json_body` reader gets
`"the old text"` (a quoted JSON string) rather than `the old text` (raw text). The
number and boolean paths keep working because Angular already serializes them as
JSON.

**Why.** The reviewer's screenshot shows an error alert on every Restore press.
The read path is fine and the door (`routes/entity.py` EWR-15) accepts a bare
JSON value, so the fault is the request bytes. Angular's `HttpClient` treats a
string body as text and sets `text/plain`. `json_body` (`bodies.py`) then runs
`codec.loads` on the raw bytes and a bare sentence is not JSON, so the answer is
`BAD_REQUEST`. Restoring a number or a boolean passes, which is why the bug reads
as "Restore never works" only on the text fields a person edits most (name,
description). The unit spec rode `HttpTestingController`, which matches the URL
and the parsed body without rejecting the missing `Content-Type`, so the bug
shipped green.

**Alternatives considered.** _Accept `text/plain` on the door as a raw string._
That widens Atlas's documented door for a client bug and risks a parity split
with Java, which reads the entity attribute as JSON. _Change the door to read the
body by sniffing._ Adds a rule to the write path for a client serialization
detail. Serializing client-side is local, matches what the browser already does
for numbers, and keeps the door's contract.

## DD-951. The audit body keeps the relationship ends

- **Status:** Proposed
- **Increment:** 7.59
- **Date:** 2026-12-02
- **Supersedes:** –

**Decision.** `EntityChangeNotifier._entities` (`entity_change_notifier.py`) reads a
changed entity with its relationship attributes, and the stored audit details (AUD-03,
amended in place) carry them. A write that adds or removes a relationship end names that
end on the History change list, through the diff and the `relationshipAttributes` reader
that 7.37 and 7.39 already shipped. This covers the single-valued ends (a `dataDomain`, a
`parentDataset`, a `parentEntity`) and the multi-valued ones alike, on every kind of
entity. The webapp's `diffAuditStates` needs no change: given a body that holds an end, it
already names it.

**Why.** The reviewer added a data domain to an entity after it was created and the
History tab said nothing. The first diagnosis of this entry — that the webapp's diff drops
a single end because the 18.x series made it single-cardinal — was wrong. A stored body
seeded with one lone end produces the add line today; a probe proved it. The cause sits
server-side: `_entities` re-reads every changed entity with `ignore_relationships=True`,
and `audit_detail` stores that read, so no stored body ever carried a relationship end,
single or multi. The change list's relationship branch (HST-10) has had no input at all
until now; its passing tests seeded their own bodies. Java behaves the same by default:
`AtlasEntityChangeNotifier.toAtlasEntities` reads the entity through
`FullTextMapperV2.getAndCacheEntity`, whose `EntityGraphRetriever` is built with
`ignoreRelationshipAttr = !atlas.search.fulltext.followReferences` (default `false`), so
Java's audit body names no relationship attributes either. The difference is the reader:
Java's own audit UI lists events and never diffs two bodies, while Aurelius's change list
(HST-10) reads both sides out of the stored body. A body without ends makes the trail
silent about every end a write changed (DV-209). Keeping them costs one batched
relationship read per audited write, the same read any entity door already pays.

**Alternatives considered.** _Diff the request against the stored state instead of the
two stored bodies._ The write path would have to keep what it replaced, which AUD-02's
event list does not hold, and a partial update reaches attributes the request never named.
_Drop the relationship rows from the change list._ HST-10 promises them and the reviewer's
report asks for them. _Follow Java and keep the ends out of the body._ That leaves the
promised change list permanently silent, which this increment exists to fix.

## DD-952. A folded prose run reveals on demand

- **Status:** Proposed
- **Increment:** 7.59
- **Date:** 2026-12-02
- **Supersedes:** –

**Decision.** The fold threshold is unchanged and the fold becomes two-way.
`description-diff.ts` keeps `KEEP_WORDS` at three, so a run of eight kept words
still folds and a run of five still prints whole; `MAX_WORDS` stays too. What
changes is that a folded part now carries the words it hides, and
`history-tab.component` renders the marker as a control that shows one ellipsis
and, on press, swaps the ellipsis for those words and back. The count the marker
used to print is not dropped: it becomes the accessible name of the closed
control (`foldLabel`), so a screen reader still says how many words are hidden
while the printed sentence stays clean. The open control carries no label, since
its own revealed words name it. The fold state lives in a component signal keyed
on the row, attribute and part, so opening one fold leaves the rest closed. The
existing `search.components.editor.history.wordsLeftOut` catalogue entry carries
the count's words, now as the control's name; no new key enters the catalogues.

**Why.** The reviewer wanted to read the description, or part of it, and got "6
words left out". The fold exists to keep a change-list row short when only one
word changed inside a long paragraph, which is a fair default, but the fold was
one-way: the hidden text was gone with no way back. Reading the spec's own
acceptance (an eight-word run revealed whole, a five-word run printed whole)
showed the existing threshold already produces exactly those two cases, so the
fix is not to move the line but to make the fold openable. Raising `KEEP_WORDS`
would have hidden the very fold the acceptance asks to reveal. The reviewer then
asked for a plain ellipsis in place of the counted sentence, which is the
shorthand people already read as "text continues here". The count keeps a home
because it is a fact a person can use, and an accessible name is the one place
where it helps without breaking the sentence for everyone else.

**Alternatives considered.** _Never fold._ A one-word change in a 200-word
description would print 200 words twice, which is why the fold was written. _A
tooltip on the count._ The full text needs wrapping and a tooltip is the wrong
surface for a paragraph. _A higher threshold._ Rejected: the threshold already
meets the acceptance, and raising it would remove the fold the reveal is for. A
disclosure control is the local, accessible fix and keeps the row compact until
opened.
