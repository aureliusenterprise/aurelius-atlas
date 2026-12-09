# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). The
[rules](../../../../docs/architecture/conversion/design-log.md#rules) apply: an
accepted entry is never edited except its status line, and a changed decision
is a new entry that supersedes the old one.

## Entries

### DD-988. The form prints three section headings; the box rides its own

- **Status:** Proposed
- **Increment:** 7.65
- **Date:** 2026-12-09

**Decision.** The editor form prints three named headings in reading order:
"General information", "Classification", and "Relationships". The type field
and the plain attribute fields ride the first, the classification box rides
the second alone, and the relationship pickers ride the third. The team's
mockup grouped the classification box with the relationships; the team chose
this split instead, and the mockup's other shapes (the headings, the grid)
land as drawn. Each section renders only when it has content, and a heading
is a catalogue bridge string, as every chrome word in this app is (EDT-11).

**Reason.** A classification is a label on the entity itself, and a
relationship is an edge to another entity. The two answer different questions
("how is this data marked" versus "what does this data touch"), so a person
fills them in two different mental acts. Grouping them under one heading asks
the reader to hold both at once. The details screen already keeps them apart
the same way — the classification chips ride the header beside the title
(VDR-05), and the edges ride the sections list — so the editor matching the
split keeps one mental model across the two screens. The code already treats
them apart: the box is its own component (WFE-03, DD-804), its chosen set
rides the store, and the save replaces the set through its own PUT (DD-326),
while the picks merge into the view body. The mockup's grouping was visual
only. The split also matches the mockup's own drawing more closely than it
appears to: the mockup leaves the Classifications row outside the two-column
grid the Source and Systems pair sit in.

**Alternatives.** Classifications inside "General information", as the team
first proposed: refused in review, because it buries an interaction with its
own picker, help line, and save path at the bottom of a section whose other
fields are plain inputs. Keeping the mockup's "Relationships and
classifications" heading: refused for the reason above; a compound heading
names two jobs. A fourth heading above the type field ("Entity type"):
refused, the type field is a field of the general block on both screens that
show it, and a heading over one field is noise.

### DD-989. The sections lay their fields on a two-column grid, and a named set of kinds takes the full row

- **Status:** Proposed
- **Increment:** 7.65
- **Date:** 2026-12-09

**Decision.** Each section lays its fields on a two-column CSS grid. A text,
number, date, or enum field takes one column; two such fields sit side by
side in the order the resolver already answers them (EDT-03's order, un-
changed). A field of a wide kind takes the whole row: the markdown field, the
multi list, a boolean, every relationship picker, and the classification box.
The wide set is a fixed rule in the field builder, not a per-type list. Under
40rem the grid gives every field the full row.

**Reason.** Short fields (a name, a date, an enum) fill a fraction of a
44rem row (UIC-46), so a single column wastes the width the modal carries and
pushes the commit pair below the fold on a long type. Pairing them halves the
form's height while the reading order stays the resolved one, because a grid
fills cells in document order and the markup does not reorder. The wide set
is what cannot be read at half width: prose needs the width to read, a
multi list needs it for its rows, a checkbox label plus its banner lines
wraps badly, and a picker's chips and its suggestion panel (Bulma's `is-up`
menu, full width of its box, DD-335) need the row the box spans. Naming the
wide kinds in the builder — one pure function next to the kind mapping that
already decides text versus markdown versus multi — keeps the renderer a
loop, the way EDT-03's resolver keeps the field set out of the template.

**Alternatives.** Bulma's `columns` markup: refused, a column wrapper around
every Bulma `field` fights the `field`/`label`/`control` spacing Bulma
carries, and the pair-break rhythm (1.25rem) would need per-side rules. A
CSS-columns layout: refused, it balances by height and reorders the reading
order into columns, which breaks EDT-03's order rule. A per-field override
from the metamodel (a `formWidth` on the attribute def): refused, it enters
the wire model for a presentation fact and needs a parity answer the Atlas
typesystem does not have (the field builder already drops what the model does
not name). Auto-detecting width from the control's measured height: refused,
it cannot be tested offline and reflows on translation length.

### DD-990. The prose field sorts last, so the short fields fill first

- **Status:** Proposed
- **Increment:** 7.65
- **Date:** 2026-12-09

**Decision.** The field resolver answers the tall prose field — the markdown
field, `isProseField`'s set — after every short field: `name` first, then the
short fields by label, then the prose field last. This amends EDT-03 in place
(the description key once rode second, straight after `name`) and refines
DD-989's grid order, which reads the resolver's order directly.

**Reason.** The team's note on the populated mockup: the description's
markdown editor is the tallest control in the form — its two-row textarea and
its Write/Preview tab strip — and once it sits beside the Name field, every
short field that follows starts below its bottom edge, so the reader's eye
leaps over a tall box to reach a one-line input. Reading order should go
small-to-tall within a section: fill the quick fields, then take the prose
box last, where its height costs nothing because nothing follows it. The
resolver owns the order (EDT-03), and the grid fills cells in document order
(DD-989), so a single rank change in `buildFields` moves the field — the
renderer and the template stay loops with no special case, and the same order
serves the single-column collapse below 40rem, where a description stranded
mid-stack is even worse.

**Alternatives.** Leaving the description second, as EDT-03 had it: refused —
it is the mockup's own defect the team pointed at, and "description is the
entity's summary, so it reads early" loses to the fact that the reader is
filling a form, not reading a document. A CSS `order` override on the wide
field: refused, it hides a reading-order fact from the resolver — screen
readers and the trace tool read the DOM order, and EDT-03 says the resolved
order is the reading order. Pinning the description last by name instead of
by kind: refused, any markdown field (a future prose attribute, EDT-20's
general rule) wants the same treatment, and the kind test is the honest one.

### DD-991. The type picker spans the whole row whenever nothing sits beside it

- **Status:** Proposed
- **Increment:** 7.65
- **Date:** 2026-12-09

**Decision.** In create mode, the type field's host takes the grid's full row
whenever the general section holds no plain attribute field beside it: the
bare route with no type yet (EDT-04), a type switch in flight (the fields
un-mount while the picker survives, DD-330), quality mode (the rule form takes
the full row of its own, EDT-25), or a type whose attributes all stay out of
the editor (EDT-37). Otherwise the picker keeps its half column and shares
the first row with the Name field, as DD-989 draws it. The edit-mode badge
never grows: once the read answers, the type exists to badge and plain fields
ride beside it.

**Reason.** The team's note on the bare create modal: a lone half-width
select floating under the heading reads as a layout mistake — nothing balances
its empty right half, and the picker is the one control the reader must act
on before the form appears at all. A control asks for its space by its
context, so the picker grows exactly when it is alone and shrinks back when
the grid gains a neighbour; the four alone-cases share one predicate on the
component (`typeFieldFullRow`), which the template binds as a class and the
editor's sheet turns into `grid-column: 1 / -1`. The alternative reading —
always half, the mockup's top row — is what the fields-arrived state shows,
and it stays; only the stranded state changes.

**Alternatives.** Always spanning the picker: refused, the mockup's populated
create form draws the picker beside Name, and a full-width type select makes
the top row taller than the pairs under it for no gain. Growing it only on the
bare route: refused at first draft, because a type switch and a no-fields type
strand the picker just as badly mid-flow, and one predicate covering all four
cases is simpler than a special case each. Re-structuring the section so the
picker lives outside the grid: refused, it duplicates the section chrome and
loses the single-column collapse.

### DD-992. The relationship pickers ride the same two-column grid

- **Status:** Proposed
- **Increment:** 7.65
- **Date:** 2026-12-09

**Decision.** The Relationships section lays its pickers on the same
two-column grid as the general section: each picker takes one column and pairs
with its neighbour in the resolver's order (EDT-13), and a lone picker on an
odd row keeps its half column. The grid's gaps carry the rhythm, so the
pickers carry no margins of their own. This supersedes DD-989's clause that
every relationship picker takes the full row of its own single-column section;
the classification box keeps that clause, staying alone in its own
single-column section.

**Reason.** The team's note on the populated mockup, marked with a bracket
beside the stacked pickers: on a 44rem card (UIC-46), the Data Entity /
Domain Lead / Source stack wastes the same width DD-989 pairs the plain fields
to reclaim, and the section reads as the least-considered part of the form.
The concern raised against this — a picker's suggestion panel opens upward
over the row above (Bulma's `is-up` menu, DD-335) — answers itself: the panel
is `left: 0; right: 0` of its own box, so at column width it opens at column
width, covering the field beside and above exactly as a plain field's dropdown
does, and the modal card clips nothing mid-panel (`overflow: hidden` sits
outside the scroll container). The pickers already share the plain fields'
anatomy (the classification box's shape, DD-338/DD-341), so one grid and one
rhythm rule serve both sections; the lone-picker half column is what the
mockup draws.

**Alternatives.** One picker per row: what DD-989 said, refused by the team's
note — a single-column strip of wide pickers is the layout the grid exists to
replace. A grid only when two or more pickers render: refused, an odd count
leaves the lone picker half-width anyway (the mockup draws it so), and a
count-dependent layout is two layouts to test. Pairing the pickers side by
side but keeping a full-width row for the first: refused, it special-cases
position for no rule behind it — the resolver's order already says which
picker leads.

### DD-993. The grid rows and the section headings sit at Bulma's field rhythm

- **Status:** Proposed
- **Increment:** 7.65
- **Date:** 2026-12-09

**Decision.** The two-column grid spaces its rows at 0.75rem, which is
Bulma's own `.field` bottom margin, and keeps the 1.25rem gutter between its
columns. A section heading that sits outside a grid carries a 0.75rem margin
under it, the same beat. The quality form (EDT-25) mirrors both values in its
own sheet, as it has always mirrored the editor's rhythm.

**Reason.** The team's note on the populated form: the rows sat too far
apart. The 1.25rem beat came from the drawer, where one field followed
another down a single column and the wider gap was the only thing grouping
the form. In a grid the same number repeats down every row, so the vertical
air doubles what the reader sees while the controls themselves keep Bulma's
tighter spacing. Matching the rows to Bulma's own field rhythm makes the form
read as one Bulma form rather than a grid of isolated boxes, and it keeps the
single-column collapse (under 40rem) honest, because there the grid's row gap
is the only rhythm left. The columns keep the wider gutter: a pair needs a
visible separation, and no control reads across the gap, so the value costs
nothing there. The heading takes the same 0.75rem so a heading boundary and a
field boundary weigh the same, and only the between-section margin (2rem)
stands out as a division.

**Alternatives.** Keeping 1.25rem everywhere: refused, it is the shape the
team rejected. One rhythm variable for both gaps: refused, the row rhythm is
a control spacing fact and the column gutter is a separation fact, and a
future change to one must not move the other. Setting the rows at 0.5rem or
tighter: refused, the fields carry their own labels and error lines, and a
beat that tight fuses one field's error line to the next field's label.

### DD-994. A governance banner line keeps its words beside its icon

- **Status:** Proposed
- **Increment:** 7.65
- **Date:** 2026-12-09

**Decision.** The governance banner line (EDT-24) sets `flex-wrap: nowrap` on
its Bulma `.icon-text` seat. The icon and the message stay on one line, and a
long verdict message wraps its own words inside the text span. This amends
EDT-24 in place.

**Reason.** The team's note on the populated form: a long message left a wide
gap after the icon. Bulma's `.icon-text` is a wrapping flex row, and a
wrapping line packs its items at their content size, so the message span does
not shrink to fit beside the icon. It moves to a line of its own, and the
icon sits alone above it with the row's width beside it empty. Forbidding the
wrap keeps both items on one flex line, where the text span takes the
remaining width and its words fold. The icon is safe: Bulma gives it
`flex-shrink: 0`, so the text is always the item that gives way. The lines
belong to the component that paints them, so the rule lives there and travels
with the seat it fixes, in the editor's fields and the relationship pickers
alike (EDT-24, DD-874).

**Alternatives.** Setting `min-width: 0` on the message span: refused, it
fixes the shrink for a non-wrapping row only. Replacing `.icon-text` with a
plain flex row of this component's own: refused, the seat is Bulma's anatomy
for an icon with text, it carries the spacing token and the vertical align,
and a second spelling of it drifts. Padding the icon's right side to hide the
gap: refused, it treats the symptom and leaves the message on its own line.

### DD-995. The wide card grows with the screen, between a floor and a ceiling

- **Status:** Proposed
- **Increment:** 7.65
- **Date:** 2026-12-09

**Decision.** The modal's `wide` card (UIC-46) stops being one number. It
keeps the 44rem the drawer panel carried as its floor, grows to half the
viewport as the screen widens, and stops growing at 60rem. Three lengths
carry the three facts: `width`, `min-width` and `max-width`. The minimum names
the ceiling inside itself. The narrow card is untouched, and so is every
screen narrower than 1408px, where the floor still holds. This amends UIC-46
in place.

**Reason.** The team's note on the populated form: on a large screen the
editor needs more width, and the team asked for half the viewport. A fixed 44rem
comes from the drawer, which hung off the right edge of a page and had to stay
out of the reader's way. A modal owns the whole screen instead, so the same
704px box on a wide display is a narrow form stranded in the dimming, and the
two columns this increment just drew (EDT-40) spend their lives beside one
another with room left over at both edges. Half the viewport answers the ask
directly. Two bounds keep it honest. The floor is there because the grid's
wide kinds already need the width they have at 44rem, and a rule that shrank
the card on a laptop undoes DD-986's promise that the form does not reflow.
Below 1408px nothing on screen changes at all. The ceiling is there
because half of a 4K screen is a 1920px card, whose two columns stretch a
label and an input across a distance no one reads comfortably, and a form
gets no easier to fill once its lines run that long. 60rem is where the
growth stops, which is also the widest the two columns still read as one
form. The minimum carries the ceiling within itself because CSS ranks
`min-width` above `max-width`: CSS ignores the maximum past 1920px, and the
card grows without limit.

**Alternatives.** A `clamp(44rem, 50vw, 60rem)` on the width: refused. The box
is the same, but jsdom returns an empty string for a width it cannot
evaluate, so all three facts sit in one unassertable value and a unit spec
sees none of them go missing. The three spellings are the same box, and each
one is pinned on its own. A full-screen card: refused, 7.61 holds that ask,
and a form that fills the screen turns the scrim's job of holding the reader's
place in the page behind into nothing. A
`width` input that takes any length: refused for DD-986's reason, the shell
needs widths a design system can review, not an open-ended number. Tying the
ceiling to the grid's collapse point (40rem): refused, the two answer
different questions, one about how wide a control is usable and one about how
much screen a card takes.
