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

## DD-951. A single relationship end names itself on the change list

- **Status:** Proposed
- **Increment:** 7.59
- **Date:** 2026-12-02
- **Supersedes:** –

**Decision.** `diffAuditStates` (`history/audit-details.ts`) reports a
single-valued relationship attribute (a `dataDomain`, a `parentDataset`) as a
relationship add or remove when its stored value goes from nothing to one end, or
from one end to another, the same way a list-valued end is reported. The change
is not dropped because the metamodel made that end single-cardinal in the 18.x
series.

**Why.** The reviewer added a data domain to an entity after it was created and
the History tab said nothing, while a description edit appeared. The 18.x
increments turned several parent ends from lists into single values
(`libs/python/aurelius-atlas-core` m4i model), and `diffAuditStates` recognizes a
relationship by the value being an entity reference. A lone `AtlasObjectId` under
a single end still reads as a reference, so the attribute is routed to the
relationship section. The gap is that the two states being compared do not both
carry the end under a name the diff matches, so nothing is emitted. The fix makes
the single-end add reach the same `relationships` push a list add makes.

**Alternatives considered.** _Treat a single end as an attribute line instead._
It would print a raw `AtlasObjectId` JSON as an attribute value, which HST-12's
rule already forbids (a reference is a relationship, not a value). _Leave it, the
parent shows on the details screen._ True, but the reviewer's point is that the
trail is meant to name what a write changed, and a silent write is a broken trail
whatever else shows.

## DD-952. A folded prose run reveals on demand

- **Status:** Proposed
- **Increment:** 7.59
- **Date:** 2026-12-02
- **Supersedes:** –

**Decision.** `description-diff.ts` raises `KEEP_WORDS` and `history-tab.component`
renders a folded run behind a control that expands it to the whole text. The
"6 words left out" label stays as the collapsed state, and pressing it shows the
words. The `MAX_WORDS` ceiling is untouched.

**Why.** The reviewer wanted to read the description, or part of it, and got "6
words left out". The fold exists to keep a change-list row short when only one
word changed inside a long paragraph, which is a fair default, but the fold was
one-way: the hidden text was gone with no way back. Raising the threshold means a
short edit prints whole, and the reveal means a long one is only folded until the
person asks.

**Alternatives considered.** _Never fold._ A one-word change in a 200-word
description would print 200 words twice, which is why the fold was written. _A
tooltip on the count._ The full text needs wrapping and a tooltip is the wrong
surface for a paragraph. A disclosure control is the local, accessible fix and
keeps the row compact until opened.
