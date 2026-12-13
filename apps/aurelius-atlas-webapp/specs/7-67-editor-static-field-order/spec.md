# 7.67 The editor fields ride a static order, side by side

- **Status:** in review
- **Pull request:** #548
- **Records:** DD-1014 (the static reading order, amending EDT-03 and EDT-13
  in place), DD-1015 (the checkbox fields render in their own grid, amending
  EDT-40 in place), DD-1016 (a type whose relationships read in an order the
  shared list cannot carry names its own sequence, amending EDT-13 in place),
  DD-1017 (the quality rule's configuration rides its own section, amending
  EDT-39 in place). Relies on EDT-03 (the resolved field set), EDT-13 (the
  picker fields), EDT-25 (the quality form), EDT-33/EDT-34 (the label
  precedence), EDT-39/EDT-40 (the sections and the grid), DD-727 (the label
  sort this amends), DD-990 (the prose field last, kept), and 7.65 (the grid
  and the sections this order feeds).

## Scope

The entity editor's field order. Today both field builders sort by the label
the reader sees (`localeCompare`), with the raw name only breaking a tie —
DD-727's rule. The team's feedback on the data domain's create form: fields
that logically belong side by side must not be pulled apart by an alphabetical
sort of their translated words. The data domain reads **Entity type → Type
alias → Name** in the mockup; a label sort scatters the pair across the form.

Delivered here:

- one static reading order, `STATIC_FIELD_ORDER` in `form-fields.ts`, keyed by
  attribute name and shared by both builders (`buildFields` and
  `buildRelationshipFields`): the identity pair (`typeAlias` beside `name`),
  then the relationships the team has pinned — the data entity's (data domain,
  data attributes, parent entity, child entity, owner, steward, source), the
  data attribute's (data entity, fields, owner, steward, source), and the data
  domain's (domain lead, source, entity) — the owner/steward/source tail is
  shared by all three, then the remaining relationship ends and each type's
  own attributes, and the prose field last (DD-990's slot kept)
- the affordance for a field the list does not name: it still renders, after
  every named one, in the alphabetical order of the label the reader sees —
  DD-727's rule kept as the tail, so an installed type's own fields are never
  dropped from the form
- the checkbox fields (the boolean kinds) render in their own two-column
  grid, after every short field and before the prose key, so a checkbox
  never sits among the free-text fields and more checkboxes pair two to a row
  when a type grows them (DD-1015, amending EDT-40 in place)
- the quality rule's configuration (the kind, its dimension, its parameters,
  and the shared active/threshold pair) rides its own "Rule configuration"
  section, apart from the two shared fields — the name and the rule
  description — that "General information" carries through the generic field
  renderer, so they read and merge like every other type's. The drawer owns
  both sections and the one notification box above them (DD-1017, amending
  EDT-39 in place)

Explicitly not delivered here:

| Deferred                                   | Lands with | Why                                                                                                                   |
| ------------------------------------------ | ---------- | --------------------------------------------------------------------------------------------------------------------- |
| A per-type list for every type (full map)  | —          | The shared list answers every type but the ones that disagree (DD-1016); a full map is data the editor cannot review. |
| Re-ordering the type field itself (EDT-04) | —          | The type field is chrome above the form, not a field of it; its row shape is 7.65's.                                  |

## Semantics

The order rules live at their owners — EDT-03 (7-7a) for the plain fields and
EDT-13 (7-7c) for the pickers — and are amended in place here, the way 7.33
amended both. This spec adds no new rule ids.

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| EDT-03 | (amended in place, DD-1014) The plain attribute fields ride the static reading order `STATIC_FIELD_ORDER`: `typeAlias` then `name` (the identity pair), the people pairs (`businessOwner`, `steward`, `domainLead`, `processOwner`), each type's own attributes in the list's order, and the prose key last (DD-990's slot). The order is keyed by attribute name, never by the localized label, so a translation cannot move a field away from its logical neighbour. A field the list does not name still renders, after every named one and in the label's alphabetical order (DD-727's rule as the tail), with the raw name only breaking a tie.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| EDT-13 | (amended in place, DD-1014/DD-1016) The relationship pickers ride the same static list on the same comparator: a picker name the list carries sits at its listed slot, and a name it does not carry still renders, after every named one and in the label's alphabetical order (DD-727's rule as the tail). A type whose relationships read in an order the shared list cannot carry names its own sequence (`TYPE_RELATIONSHIP_ORDER`, DD-1016); the comparator reads the type's list first for the names it carries, and every other name keeps the shared list's rank. Six overrides ride it: the dataset (Collections → Fields → Parent → Child → Input → Output → Source), the data field (Dataset → Data Attributes → Parent → Child → Data Quality → Source), the collection (Systems → Datasets → Source), the system (Collections → Processes → Parent → Child → Source), the person (Domain Lead → Process Owner → Business Owner Entity → Business Owner Attribute → Steward Entity → Steward Attribute → Source), and the process (System → Process Owner → Inputs → Outputs → Source). The plain fields and the pickers answer one order. |
| EDT-40 | (amended in place, DD-1015) The boolean fields render in their own two-column grid, after every short field and before the prose key: a checkbox never sits among the free-text fields, and more checkboxes pair two to a row when a type grows them. The prose key keeps its last slot (DD-990). The group carries the grid's rules in the renderer's own sheet and collapses to one column below 40rem, as the section's grid does.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| EDT-39 | (amended in place, DD-1017) The quality rule form (`m4i_data_quality`, EDT-25) renders two sibling sections. "General information" carries the type field and the two shared attributes — the name and the rule description — built by `buildQualityGeneralFields` and drawn by the generic field renderer, so they read on the same grid and the same save merge as every other type's; the rule description rides the markdown editor and the grid's full row (EDT-20, EDT-40). "Rule configuration" carries the rule's own controls — the kind, its dimension, its parameters, and the shared active/threshold pair — which the `QualityFields` component renders stacked in its own sheet, and which the drawer mounts once. One notification box sits above every section (EDT-07, EDT-28). The heading is a catalogue bridge string in both locales.                                                                                                                                                                                                                                                                                             |

## Aurelius origin

The legacy dashboard prints one flat field list per type, hand-kept in its
per-type editor components — the order there is the author's, not a sort. This
port had replaced it with DD-727's label sort (7.33), because the shipped
metamodel's raw names read wrong ("Business Data Steward" under "Source").
DD-1014 replaces the sort with the author's habit: a static order the team sets
once, by the fields that sit side by side. Apache Atlas 2.4.0 edits inline and
has no field order of its own, so this is an Aurelius interface choice, not a
port (ADR 046, ADR 053).

## Deviations

None against Apache Atlas: the wire, the field set, and the save body do not
change — the same view POST and the same classifications PUT follow, and the
same fields render.

## Acceptance

Run with `npx nx test aurelius-atlas-webapp -c ci --include "**/search/editor/**/*.spec.ts"`.

- `form-fields.spec.ts`: the resolver answers the static list's fields in the
  list's order, with the unnamed ones by label after them (EDT-03 as amended,
  DD-1014); the people pair stays together without the label sort moving it;
  the unnamed tail still reads the label, not the raw name; the pickers ride
  the same list and keep an unnamed picker in the form (EDT-13 as amended);
  the dataset reads its own order where the shared list cannot carry it, and
  a type without an override stays on the shared list (EDT-13 as amended,
  DD-1016); `buildQualityGeneralFields` answers the two shared fields name
  first, keeps the name required, makes the rule description the prose field,
  and leaves a non-quality type's field set to `buildFields` alone (EDT-27,
  DD-1017).
- `entity-fields.component.spec.ts`: the grid lays the short fields in the
  resolved order — `name` at the list's slot, the unnamed kinds by label
  between them — the checkbox grid holds the boolean kind after every short
  field, and the prose key closes the section (EDT-03 as amended, EDT-40 as
  amended, DD-1015).
- `entity-editor.component.spec.ts`: the relationship pickers pair in the
  resolver's order (EDT-13 as amended, DD-992's grid unchanged); a quality
  rule opens with the two shared fields on the drawer's general section and
  the rule controls under "Rule configuration", the drawer owns the one
  notification box, and the engine's refusal line clears on a later edit
  (EDT-25, EDT-28, EDT-39 as amended, DD-1017).
- `quality-fields.spec.ts`: the rule controls render, seed from a stored
  rule, and answer `valid()` and `ruleAttributes()` for the rule half only —
  the shared fields ride the drawer's general section (EDT-26, EDT-27, EDT-29,
  DD-1017).
