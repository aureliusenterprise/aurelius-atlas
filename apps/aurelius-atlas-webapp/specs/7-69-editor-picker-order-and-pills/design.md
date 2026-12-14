# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). The
[rules](../../../../docs/architecture/conversion/design-log.md#rules) apply: an
accepted entry is never edited except its status line, and a changed decision
is a new entry that supersedes the old one.

## Entries

### DD-1022. The pinned relationship order reads where an entity sits before what it holds

- **Status:** Proposed
- **Increment:** 7.69
- **Date:** 2026-12-14

**Decision.** The static list and the per-type overrides (DD-1014/DD-1016) move
each form's held attributes behind its parent and children, so a form reads
"where it sits, then what it holds", the order the mockups draw. The data
entity's shared-list block becomes Data Domain → Parent Entity → Child Entities
→ Data Attributes (was Domain → Attributes → Parent → Child). The dataset's
override becomes Collections → Parent Dataset → Child Datasets → Data Fields →
Input → Output → Source (was Collections → Fields → Parent → Child → …); the
data field's becomes Dataset → Parent Field → Child Fields → Data Attributes →
Data Quality → Source (was Dataset → Attributes → Parent → Child → …); the
system's becomes Parent System → Child System → Collections → Processes →
Source (was Collections → Processes → Parent → Child → Source); the person's
moves Process Owner to the end of the owner/steward run (Domain Lead → Business
Owner Entity → Business Owner Attribute → Steward Entity → Steward Attribute →
Process Owner → Source). The data domain gains its own override — Data Entities
→ Domain Leads → Source — because the shared list carries `domainLead` behind
the people pair and the source, and the mockup reads the domain's entities
before its leads. The collection and the data attribute already match their
mockups and are untouched. This amends EDT-13 in place.

**Reason.** The team's mockups are consistent across the eight forms: the
structural ends (a parent, its children) come first, then what the entity holds
(its attributes, fields, datasets), then the people, then the source. The
current order was set in 7.67 from an earlier reading and put the held
attributes ahead of the parent/child pair on four forms. The mockups are the
newer word from the team, so the order follows them. The data domain needs an
override for the same reason the dataset does: one global list cannot carry
"entities before leads" for the domain without moving `domainLead` for the
person, whose lead correctly rides first — so the domain names its own three,
the way DD-1016 already allows.

**Alternatives.** Reordering the shared list instead of adding the domain
override: refused, moving `domainLead` ahead of `dataEntity` globally would
drag the person's Domain Lead out of its pinned position, the exact conflict
DD-1016 exists to avoid. Leaving the order as 7.67 set it: refused, the mockups
are the team's current intent and the whole point of this increment is to match
them. A per-type list for every type: still refused for the same reason
DD-1016 refused it — the shared list answers every type but the ones that
disagree, and a full map is data the editor cannot review.

### DD-1023. The source picker is hidden until source attribution is reworked

- **Status:** Proposed
- **Increment:** 7.69
- **Date:** 2026-12-14

**Decision.** The `source` relationship end joins the hidden relationship ends
(`HIDDEN_RELATIONSHIPS` in `form-fields.ts`, EDT-36/DD-828), so no editor form
offers a Source picker. The drop is the `meanings` mechanism exactly: no picker
is built, the save body carries no `source` key, and a stored source edge
survives an unrelated edit untouched (AVW-05). The name stays in
`STATIC_FIELD_ORDER` and in every override list that carries it, so restoring
the picker is one line back. This amends EDT-13 in place.

**Reason.** The team decided to hide Source while source attribution is
reworked; until that design lands the picker is not wanted on any form. The
mockups draw it on only three of the eight forms, which is inconsistent with
every type inheriting `source` — the clearest reading is that the picker should
not be offered at all right now. Reusing the `meanings` drop is the smallest
change that removes the control without touching the wire: the same set, the
same "no field, no key, stored value untouched" behaviour, already reviewed and
tested. Keeping the name in the order lists (rather than deleting it too) means
the rework re-enables the picker by removing one entry, not by reconstructing
its slots.

**Alternatives.** Hiding it per form to match the three mockups that show it:
refused, the mockups are illustrative and the inconsistency (why does the
dataset show Source but the data entity not?) is not a rule the team stated;
the stated intent is "hide Source for now". Removing `source` from the order
lists as well: refused, it makes the rework pay to rebuild the slots for no
gain — a hidden name in a list costs nothing. Dropping the attribute from the
metamodel: refused, it is a real stored end other screens and the door read;
the editor simply stops offering it.

### DD-1024. A relationship chip is a plain pill with no type lead

- **Status:** Proposed
- **Increment:** 7.69
- **Date:** 2026-12-14

**Decision.** The relationship picker's chip drops its lead word (DD-341's
word lead, whose display name came from DD-379): a chip is the chosen entity's
name and its delete, nothing before them. The ui-lib `ClassificationChip`
gains a `showLead` input (default on); with it off the assembly is the label
tag and its delete, and the label tag takes the lead's colour (`is-info`) so
the pill still reads as a coloured tag. The `TokenPicker` passes
`showLead: false` and its `TokenChip` loses the `leadLabel` field. The
classification and term chips keep their lead (UIC-16) — only the picker's chip
drops it. This amends EDT-14 in place.

**Reason.** The team prefers the pills without the type name. It is redundant
in a picker: every chip in one picker is of that field's single target type, so
the lead prints the same word on every chip — "Data Entity", "Data Entity" —
which says nothing the field's own label does not already say. The mockups draw
the chips as plain coloured pills with a name and a cross, which is what this
produces. Making it an input on the shared chip (rather than a second chip
component) keeps one chip atom, the way DD-189 made the term chip's lead a
colour/word input rather than a twin; the picker's host opts out of the lead,
and the classification and term chips are unchanged.

**Alternatives.** A separate pill component: refused, DD-189's rule is that
colour and lead are inputs, not twins, and a second component would fork the
delete's touch-target styling (DD-336/DD-337) for one boolean. Keeping the
lead but hiding it with CSS: refused, the lead tag would still be in the
accessibility tree and the DOM, and the chip's accessible name would still
carry the type word. Leaving `leadLabel` on `TokenChip` unused: refused, a
field no caller sets is dead surface; the type still reaches the panel rows
(where it earns its place, since a row can be any type), only not the chips.

### DD-1025. A relationship picker box leads with a search icon

- **Status:** Proposed
- **Increment:** 7.69
- **Date:** 2026-12-14

**Decision.** The `TokenPicker` box draws a muted magnifier at the input's
left — the mockups' cue that the box is typed into. It is a Bulma
`span.icon.is-small` carrying `faSearch`, the same glyph the `Select` and
`SearchField` components use. The icon and the input are one flex unit
(`.aurelius-token-field`), so the magnifier belongs to the input rather than to
the box: the unit carries the flex properties the input alone used to hold
(`flex: 1 1 8rem`, `min-width: 8rem`), the icon is `flex: 0 0 auto` inside it,
and the input fills the rest. The icon is decoration beside the real control
(the combobox input), so it carries `aria-hidden="true"` and
`pointer-events: none`. On narrow viewports (≤768px) the unit claims a whole
line (`flex-basis: 100%`) and the icon comes along inside it, instead of being
pushed onto its own row above the box. This amends EDT-14 in place.

**Reason.** The mockups mark every searchable picker with a leading magnifier,
and the team asked for it: a bare bordered box with a placeholder does not read
as "type to search" the way a magnifier does. The icon is the ui library's
own, so it belongs on the dumb box (UIC-44) rather than on the webapp's data
wiring — the box already owns its whole anatomy (chips, input, panel), and the
affordance is part of that anatomy, not of the search. `TokenPicker` is used
only by the relationship pickers, so the icon lands exactly where the mockups
draw it and nowhere else.

**Alternatives.** A caller-settable `icon` input like the `Select`'s: refused,
every picker is searchable and none wants a different glyph, so an input would
be a knob with one setting (YAGNI); the box hardcodes the one affordance it
always shows. Bulma's `has-icons-left` on the input: refused, that pattern
absolutely positions the icon over a bordered control, but here the box (not
the input) owns the border, so an absolutely-positioned icon would sit over the
chips; a flex child before them is the honest layout. Making it clickable to
open the panel: refused, the box already suggests on focus (DD-343), so a click
target would duplicate the input's own focus behaviour for no gain.

### DD-1026. A picker's label matches its cardinality

- **Status:** Proposed
- **Increment:** 7.69
- **Date:** 2026-12-14

**Decision.** A relationship picker's label states how many entries it holds.
The catalogue (EDT-33) holds one label per attribute name; for a name the
metamodel carries at a single cardinality everywhere, that label now reads in
that number — the always-multi people, child and held pickers read plural
("Data Owners", "Business Data Stewards", "Domain Leads", "Child Entities",
"Child Datasets", "Child Fields", "Subsystems", "Data Fields", "Process
Owners", "Sources"). Three names the metamodel carries at _both_ cardinalities
(`dataEntity`, `collections`, `datasets`) cannot answer one string for both
forms, so the catalogue keeps their singular form and a sibling `attributePlural`
map (`search.components.editor.attributePlural.<name>`) carries their plural.
`buildRelationshipFields` reads the plural map for a `SET`/`LIST` picker and
the catalogue for a `SINGLE` one (EDT-34 as amended). This amends EDT-33 and
EDT-34 in place.

**Reason.** The team's feedback was that pluralization read inconsistently,
worst on the pickers that hold many entries: a picker that takes a list was
labelled "Child Entity" while its neighbour was labelled "Systems". The
mockups name every multi picker plural, so the label now matches what the
control accepts. The cardinality is not guessed: the server synthesizes each
relationship attribute's `cardinality` from its end definition (the typesystem
registry, THY-08), so the picker already knows whether it is single or multi
(`RelationshipField.single`, EDT-13) and the label reads the same fact. The
three dual names are the only ones needing two strings — every other name is
one cardinality across the shipped metamodel, so a second label for it would
be a knob with one setting.

**Alternatives.** One plural string per name in the flat catalogue: refused,
it breaks the three dual names — the data attribute's single `dataEntity`
picker would read "Data Entities" and the data domain's multi one would read
whatever single string the map holds. Deriving the plural from the singular by
suffixing an `s`: refused, English pluralization is irregular ("Data Entity"
→ "Data Entities", not "Entitys") and the strings are translated, so the plural
must be its own dictionary entry in both locales. A per-type label override
keyed by entity type: refused, it duplicates the whole catalogue per type to
cover three names; the cardinality the picker already carries is the smaller,
truer key.

### DD-1027. The wide modal card grows to three quarters of the viewport

- **Status:** Proposed
- **Increment:** 7.69
- **Date:** 2026-12-14

**Decision.** The `wide` modal card (UIC-46) keeps its two bounds and changes
its growth: the 44rem floor and the 60rem ceiling stand, and the middle length
becomes `min(75vw, 60rem)` where DD-995 set it to `min(50vw, 60rem)`. The card
therefore reaches its ceiling at a 1280px window instead of a 1920px one, and
between 939px and 1280px it tracks three quarters of the screen. The floor
still holds below 939px, so nothing narrower reflows. `narrow` and
`extra-wide` are untouched. This amends UIC-46 in place.

The two thresholds are where the change is felt and where it stops being felt.
A window between 939px and 1920px gets a wider card than before (at 1600px,
960px where DD-995 gave 800px). A window of 1920px or more gets the same 960px
card it had, because the ceiling bound it then and bounds it now; the share of
the screen it occupies falls from three quarters at 1280px to a quarter at
2560px. That is the ceiling doing its job, and it is the limit the ask comes
with: three quarters of the screen is what the growth gives while the card is
below the readability bound, not a ratio held at every width.

**Reason.** The team's note on the editor on their own displays: at half the
viewport the form reads as about 60% of the screen, and they asked for three
quarters. The growth is the only length that answers that ask — the floor is
the width the editor moved with out of the drawer (UIC-43/DD-712) and the
ceiling is DD-995's readability bound, so changing either would answer a
different question. The ceiling stays for the reason DD-995 gave: three quarters
of a 4K screen is a 1920px card whose two columns (EDT-40) stretch a label and
an input past anything comfortable to fill, and 60rem is where the two columns
still read as one form. The `min()` keeps the ceiling inside the minimum
because CSS ranks `min-width` above `max-width`; without it the card would grow
past the ceiling above 1280px. The classification dialog shares the `wide` size
and widens with the editor. That is intended, not collateral: CLD-21 gave it
the editor's modal shape deliberately, so the two forms should stay the same
width, and its two-column locale grid gains from the room rather than losing
from it.

**Alternatives.** A fourth size used only by the editor: refused. The dialog
copies the editor's shape on purpose (CLD-21), so a second width would let two
forms that are meant to match drift apart, and a size token that exists for one
caller is a design-system width no one has reviewed. Raising the ceiling with
the growth: refused, the ceiling is a reading bound, not a share of the screen,
and lifting it to keep the ratio at 75% on a 4K display is exactly the 1920px
card DD-995 refused. A `clamp(44rem, 75vw, 60rem)`: refused for DD-995's
reason — jsdom returns an empty string for a width it cannot evaluate, so the
three facts would sit in one unassertable value.
