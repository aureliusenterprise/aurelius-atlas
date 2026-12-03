# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). The
[rules](../../../../docs/architecture/conversion/design-log.md#rules) apply: an
accepted entry is never edited except its status line, and a changed decision
is a new entry that supersedes the old one.

## Entries

### DD-956. A struck-through old value decides who may restore

- **Status:** Proposed
- **Increment:** 7.62
- **Date:** 2026-12-03

**Decision.** One rule decides every restore in the change list. A line offers a
restore exactly when it shows a struck-through old value that the
single-attribute door can write back. Three line kinds fall out of it: a
`changed` attribute row, a `removed` attribute row, and a `description` row in
the prose section of HST-15. An `added` row, a list or object row, and a
relationship row offer nothing. The prose section keeps its reading view and
gains one control per block, so 7.40's claim that the section carries no write
control is superseded. No line carries a reason for a missing control.

**Reason.** Before this entry the offered set followed the table a row renders
in, and no person can guess it. A `name` change carries a button and a
`description` change carries none, although both are plain text and the server
writes both the same way (`EntityWriter.update_attribute_by_guid`, EWR-15).
7.40 moved the prose row out of the attributes table and gave that section no
control, which took the restore away from the one attribute 7.38 built it for.
7.40's own spec says the button "already sits on this row in the attributes
table", and that stopped being true when the row moved (HST-15). A rule about
what the reader can see fixes both. The reader needs no explanation for an
`added` row, because a line with no old value has nothing to put back. The
silence costs nothing, and the person asked for no per-row reasons. A `removed`
row belongs in the set for a reason 7.38 got backwards: its row asks for the
value the write took away, which is a write of an old value, not a deletion.
The door takes it, so the exclusion had no cause (EWR-15). The list and object
rows stay out because the server refuses them, which is a real limit and not a
choice.

**Alternatives.** A column of disabled controls with a reason on each, such as
"No earlier value" or "Multi-valued attributes cannot be restored here":
refused, the person asked for no explanations, and a column of grey controls
reads as a broken screen rather than as an answer. A caption above the table
that states the rule once: refused, it explains the rule and still leaves the
reader to work out which row it applies to. Keeping the prose section
control-free and offering "Copy old text" instead: refused, it makes the person
paste the text into a field and lose the conflict merge that a restore already
gives them (VDE-07), and it leaves the split rule in place. Reverting 7.40 and
returning the prose rows to the attributes table: refused, that cell answers
every other attribute with one short value, and DD-825 left for good reasons.
A server change that records which attributes are restorable: refused, the
shape of a value is the whole test, and the client already holds it.

### DD-957. A value the entity already holds offers no restore

- **Status:** Proposed
- **Increment:** 7.62
- **Date:** 2026-12-03

**Decision.** A line whose struck-through old value equals the value the stored
entity holds for that attribute now offers no control. The gate reads
`EditorStore.view()`, which is the stored entity, and never the form. It reuses
the change list's existing comparison, `sameValue`, unchanged. No normalization
is added: an offered line's old value is always a text, number or boolean, so
there is no blank shape to reconcile, and the comparison stays strict on type, so
`42` and `"42"` are different values. It applies to table rows and prose rows
alike. The exception is the only case where DD-956's rule and the offered set
disagree.

**Reason.** Before this entry a person could press the same restore again and
again. Each press sent a real request, and the server skipped the write because
nothing changed (`EntityWriter._unchanged`, EWR-08), so no audit row appeared
while the client still reported success (HST-17's outcome line). The tab looked
dead and the person had no way to tell a no-op from a slow write. Hiding the
control removes the fault at its source: a value the entity holds needs no
putting back. It also makes the control mean one thing, "undo the last change to
this attribute", which the person can read off the screen. After a restore the
pressed line loses its button and the restore's own new row gains one, so the
offer follows the value instead of the row's age. The gate reads the stored view
and not the form so that an unsaved edit in the Entity tab cannot make a button
appear or vanish while the person reads the History tab (EDT-03's unsaved
edits).

**Alternatives.** A client guard in the store that refuses a no-op write, with
the button left in place: refused, the person then clicks a control that does
nothing and gets no reason, which is the same confusion moved one step down. A
disabled button with a "already applied" tooltip: refused, it adds the per-row
explanation DD-956 turned down, and a dead control in a quiet table reads as a
bug. A server change that answers a no-op restore honestly instead of skipping
it: refused, it widens the increment into the Python core and the parity
scenarios for a fault the client can simply not cause. Disabling the button
after a press in the same visit: refused, it remembers the press instead of the
value, so a second person's write or a page reload brings a dead button back.
A version check that hides rows older than the entity's last write: refused,
the audit clock and the entity clock are separate facts, and an attribute the
person never touched can age out of its own history.

### DD-958. A restore refreshes the trail in place and names its outcome

- **Status:** Proposed
- **Increment:** 7.62
- **Date:** 2026-12-03

**Decision.** A successful restore updates the open History tab.
`AuditStore` gains a refresh that asks the newest page and adds only the events
it does not already hold. The restore's own audit row appears at the top with no
tab switch, the open change lists stay open, and the older pages already read
stay listed. A failed refresh holds its failure the way a failed read does
(HST-06) and leaves the listed rows alone. The outcome line names the attribute
and the value, in the shape "Owner set back to \"thijs\"". The generic "Entity
restored" line of 7.38 is retired.

**Reason.** HST-11 promised that the trail re-reads "on the next History visit",
and the tab only ever re-read in the tab click (`entity-editor.component.ts`
`showTab`). A person who restored a value saw nothing change on the screen they
were looking at. The one signal, the status line, sat in a screen-reader-only
element and named no attribute, so a sighted person had no proof the press did
anything. The refresh answers "did that work" where the person is standing, and
the named outcome answers it in words the person can check against the row. The
refresh must not call the existing `open`, because that clears the list to the
first page and throws away every older page the person scrolled through, and it
must not depend on a scroll event that the infinite-scroll container only fires
at a sentinel.

**Alternatives.** Keep the HST-11 posture and tell the person to leave the tab
and return: refused, it makes the reader do the work of a re-read they cannot
predict, and the symptom of this entry is exactly that they did not. Call
`open()` and take the simple path: refused, a person who paged deep into a long
trail loses that depth on every restore, which punishes the action it follows.
Append the restore's row optimistically from the client, with no read: refused,
the audit body the server stores is a fact the server owns (AUD-03), and an
invented row can disagree with it. Refresh on a timer: refused, it asks for
events that only this write produced and pays for polls the person never asked
for. A toast or dialog that announces the restore: refused, the editor already
owns one persistent status line for every write (LR-005), and a second voice for
one action gives the reader two places to look.

### DD-959. The restore control is a ghost button that names its value

- **Status:** Proposed
- **Increment:** 7.62
- **Date:** 2026-12-03

**Decision.** The control is a `button is-small is-ghost` with an undo icon and a
label that names the value it writes, such as `Restore "thijs"`. It keeps the
`aurelius-editor-restore` class in both homes, its accessible name keeps naming
the attribute, and it sits in the Value cell of the attributes table and under
each prose block. A value longer than 40 characters prints cut to that length
with an ellipsis, and the accessible name carries the whole value: a prose
block's old text can be a paragraph, and a button may not print back the words
the fold of HST-16 hides (the same split HST-16's fold marker already makes,
where the count names the control instead of the sentence).

**Reason.** The filled button of 7.38 is the only solid control in a dense
low-contrast table, so the eye lands on it before the values it acts on. The
pane already owns a quieter shape, the ghost button of the change-list toggle and
of the multi-value delete, and a restore is no louder an action than either. The
label was the real problem: one word, "Restore", asks the reader to work out the
direction of travel from the marks above it. Naming the value answers "which way
does this go" on the control itself, and the icon makes the control findable in a
scanned row. The value is a stored fact and never a guess, so quoting it cannot
invent anything, and a long value is capped by the cell's own wrapping rule
(HST-12). The class stays so the existing e2e restore scenario (HST-17) keeps its
selector across both homes.

**Alternatives.** An icon-only button with a tooltip: refused, the complaint this
entry answers is that the control is unclear, and an icon alone depends on the
tooltip and on the reader knowing the glyph. The browser's native link styling:
refused, a link in that cell reads as "open this value" and the pane reserves
links for entity crumbs (HST-12). Turning the struck-through value itself into the
control: refused, the `del` mark means "this is the past" and a reader must never
have to guess that content is pressable, and it leaves the prose section with no
place for the affordance. A second button labelled "Undo" in the outcome line:
refused, it offers the write from a status line far from the row that caused it,
and DD-957 already removes the case where a second press is wanted.
