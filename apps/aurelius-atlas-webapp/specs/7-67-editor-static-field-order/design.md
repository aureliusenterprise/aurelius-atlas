# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). The
[rules](../../../../docs/architecture/conversion/design-log.md#rules) apply: an
accepted entry is never edited except its status line, and a changed decision
is a new entry that supersedes the old one.

## Entries

### DD-1014. The editor fields ride a static order, and an unnamed field keeps an alphabetical tail

- **Status:** Proposed
- **Increment:** 7.67
- **Date:** 2026-12-10

**Decision.** The editor's field order stops being a sort of the labels and
becomes one static list, `STATIC_FIELD_ORDER` in `form-fields.ts`, keyed by
attribute name. Both builders ride it through one comparator: a field the list
names sits at its listed slot — the identity pair (`typeAlias` beside `name`),
then the relationships the team has pinned: the data entity's (data domain,
data attributes, parent entity, child entity, business data owner, business
data steward, source), the data attribute's (data entity, fields, owner,
steward, source), and the data domain's (domain lead, source, entity) — the
owner/steward/source tail is shared by all three, then the remaining
relationship ends and each type's own attributes, and the prose key last
(DD-990's slot kept). A field the list does not name is not dropped: it still
renders, after every named one, in the alphabetical order of the label the
reader sees (DD-727's rule kept as the tail), with the raw name only breaking
a tie. This amends EDT-03 and EDT-13 in place. The grid (EDT-40) and the
single-column collapse read the resolver's order unchanged, so no layout code
moves.

**Reason.** The team's feedback on the data domain's create form: fields that
logically belong side by side must not be pulled apart by an alphabetical sort
of their translated words. The mockup reads Entity type → Type alias → Name;
a label sort scatters the pair, and a translation moves a field to wherever
its word sorts in that locale — the order would differ per locale, which no
reader expects of a form. The list answers the ask directly: the order is set
once, by the fields that sit side by side, and the same order serves every
locale. DD-727's label sort existed because the shipped metamodel's raw names
read wrong ("Business Data Steward" under "Source"); the static list keeps
that fix by naming the people pairs in the order a reader expects, and the
tail keeps DD-727's rule for everything the list does not name — an installed
type's own attributes stay readable instead of vanishing. The tail reads the
label, not the raw name, so the rule the team approved in 7.33 survives where
it still applies.

**Alternatives.** Keeping the label sort and adding a per-field `order` hint
to the metamodel: refused, it enters the wire model for a presentation fact
(DD-989 refused the same for `formWidth`), and every locale would still need
the hint translated. A CSS `order` override on the pairs: refused, it hides
the reading order from the resolver — screen readers and the trace tool read
the DOM order, and EDT-03 says the resolved order is the reading order. One
list per type: refused for now, the shared list answers every shipped type
and a per-type table is data the editor cannot review; the roadmap defers it.
Dropping unnamed fields instead of giving them the tail: refused, an installed
type's attributes would silently disappear from the form, which the affordance
rule exists to prevent.

### DD-1015. The checkbox fields render in their own grid, after the free-text fields

- **Status:** Proposed
- **Increment:** 7.67
- **Date:** 2026-12-10

**Decision.** The boolean fields stop riding the general section's grid with
the short fields. The field renderer answers them in their own two-column
grid — `.aurelius-editor-checkbox-grid` — after every short field and before
the prose key, so a checkbox never sits among the free-text fields, and more
checkboxes pair two to a row when a type grows them. The prose key keeps its
last slot (DD-990). This amends EDT-40 in place. The group carries the
section's grid rules in the renderer's own sheet (the section's scoped rules
do not reach inside the child component), and collapses to one column below
40rem as the section's grid does.

**Reason.** The team's feedback on the data field's create form: the
checkbox ("Optional Field") sat between the free-text fields and the
description, which reads as a stray control in a row of inputs. A checkbox is
a different act from filling a text field — it is a yes/no on the entity, not
a value to type — so it belongs after the values, grouped with its peers.
The separate grid also answers the future: a type that grows more boolean
fields pairs them two to a row instead of stranding each beside an unrelated
input. The resolver's order is untouched (DD-1014 already places the boolean
kinds after the short fields), so only the renderer's loop splits.

**Alternatives.** Keeping the checkboxes in the section grid and moving them
after the prose key: refused, the prose field must stay last (DD-990), and a
checkbox under the description box reads as an afterthought. A CSS `order`
override on the boolean fields: refused, it hides the reading order from the
DOM — the same reason DD-1014 refused it for the pairs. One checkbox per row
(full width): refused, the team asked for two columns, and a lone checkbox in
a half column still reads as a pair's first row.

### DD-1016. A type whose relationships read in an order the shared list cannot carry names its own sequence

- **Status:** Proposed
- **Increment:** 7.67
- **Date:** 2026-12-10

**Decision.** The static list stays global, and a type that needs an order
the list cannot carry names its own sequence in `TYPE_RELATIONSHIP_ORDER` in
`form-fields.ts`, keyed by the type's name. The comparator reads the type's
override list first for the names it carries; every other name keeps the
shared list's rank, and a name no list carries keeps the alphabetical tail
(DD-1014). Six overrides ride it so far: the dataset (Collections → Fields →
Parent Dataset → Child Dataset → Input to Processes → Output from Processes
→ Source, because the shared list carries Fields ahead of Collections for the
data attribute's sake), the data field (Dataset → Data Attributes → Parent
Field → Child Field → Data Quality → Source, because the shared list carries
`attributes` and `datasets` far apart), the collection (Systems → Datasets →
Source, because the shared list carries `datasets` ahead of `systems`), the
system (Collections → Processes → Parent System → Child System → Source,
because the shared list carries `processes` far from `collections`), the
person (Domain Lead → Process Owner → Business Owner Entity → Business Owner
Attribute → Steward Entity → Steward Attribute → Source, because the shared
list carries the owner/steward names far apart), and the process (System →
Process Owner → Inputs → Outputs → Source, because `inputs` and `outputs`
are not in the shared list at all). This amends EDT-13 in place.

**Reason.** The team pinned the dataset's relationships (Collections first)
and the data attribute's (Data Entity → Fields) in the same session, and the
two cannot both ride one global list: `fields` sits at one rank, so moving
`collections` ahead of it would drag the data attribute's Fields below its
Data Entity. The data field's six (Dataset first, then its attributes), the
collection's three (Systems first, then Datasets), the system's five
(Collections first, then Processes), the person's seven (Domain Lead first,
then the owner/steward pairs), and the process's five (System first, then
Inputs and Outputs) read the same way — the shared list spreads `datasets`,
`attributes`, `systems`, `processes`, the owner/steward names, and never
carries `inputs`/`outputs` at all. The override answers the conflicts without
a second list for every type: the shared list stays the default, and only the
types that disagree pay for their own sequence.

**Alternatives.** Two global lists (one per conflicting type): refused, it
duplicates the shared list's slots and every future conflict adds a list.
Moving `collections` ahead of `fields` globally: refused, it breaks the data
attribute's pinned order (Data Entity → Fields), which the team pinned in the
same session. A per-type list for every type: refused for now, the shared
list answers every type except the ones that disagree, and a full map is data
the editor cannot review — the roadmap defers it until more types ask.

### DD-1017. The quality rule's configuration rides its own section

- **Status:** Proposed
- **Increment:** 7.67
- **Date:** 2026-12-10

**Decision.** The quality rule form (`m4i_data_quality`, EDT-25) splits into
two sibling sections, and the drawer owns both. "General information" keeps
the type field and the two shared attributes — the name and the rule
description — which the resolver `buildQualityGeneralFields` builds and the
generic field renderer draws, so a quality rule's shared fields read on the
same grid and the same save merge as every other type's. A new "Rule
configuration" section carries the rule's own controls — the kind, its
dimension, its parameters, and the shared active/threshold pair — and the
`QualityFields` component renders only those controls, stacked in its own
sheet's rhythm. The drawer mounts the component once, as the body of the rule
section. One notification box sits above every section (EDT-07, EDT-28): the
drawer raises it on an incomplete save, on an engine refusal, and on a failed
validate call, and any edit in either half clears it. The rule-description
field rides the markdown editor and the grid's full row (EDT-20, EDT-40), the
way `description` does for every other type. The section heading is a
catalogue bridge string (`search.components.editor.sections.rule`, both
locales). This amends EDT-39 in place.

**Reason.** The team's feedback: the data quality editor does not follow the
updated design — the rule's configuration sat inside "General information"
beside the shared fields, which read as one undifferentiated block, and an
earlier pass pushed the shared fields into the child component, which then
mirrored the drawer's section rhythm, the grid, and the notification box,
because a parent's scoped styles cannot reach a child's template. A rule is
two acts: naming the rule (what every type does) and configuring the check
(what only a rule does). Giving the check its own heading, the way the
classification box and the pickers ride theirs (EDT-39), and keeping the two
shared fields on the drawer's generic renderer removes the mirroring at its
root: the child owns only its bespoke controls, and the drawer owns every
section's heading, grid, and single notification.

**Alternatives.** The child component rendering both sections itself: the
first pass, refused because Angular's view encapsulation keeps the parent's
scoped styles out of the child's template, so the child had to mirror the
section rhythm, the grid, and the notification, and any drawer change leaked
into the child and back. Mounting the component twice (once per section):
refused, the specs and the shared values signal assume one mount, and two
instances would seed and validate twice. Moving the shared fields into the
rule section: refused, the name and description belong with every type's
general fields (EDT-39's reading order), and keeping them on the generic
renderer is what lets them read and merge like every other type's.
