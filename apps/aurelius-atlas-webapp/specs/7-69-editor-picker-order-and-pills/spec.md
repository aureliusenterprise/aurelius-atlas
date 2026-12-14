# 7.69 The editor pickers match the mockups' order and plain pills

- **Status:** in review
- **Pull request:** #550
- **Records:** DD-1022 (the pinned relationship order follows the mockups,
  amending EDT-13 in place), DD-1023 (the source picker is hidden until source
  attribution is reworked, amending EDT-13 in place), DD-1024 (a relationship
  chip is a plain pill with no type lead, amending EDT-14 in place), DD-1025 (a
  relationship picker's input leads with a search icon marking it typed-into,
  amending EDT-14 in place), DD-1026 (a picker's label matches its cardinality,
  amending EDT-33 and EDT-34 in place), DD-1027 (the wide modal card grows to
  three quarters of the viewport, amending UIC-46 in place). Relies on
  EDT-13 (the picker fields), EDT-14 (the picker box and its chips), EDT-33
  (the label catalogue), EDT-34 (the pickers share it), EDT-36
  (the hidden relationship ends), DD-341 (the chip's word lead this withdraws),
  DD-379 (the display name the lead carried), DD-724 (the label carries no
  type bracket, kept), DD-828 (the `meanings` drop the source drop reuses),
  DD-1014/DD-1016 (the static order and the per-type overrides this amends),
  UIC-16 (the classification chip the picker's pill is drawn from), and
  UIC-46/DD-995 (the wide modal card whose growth this amends).

## Scope

The entity editor's relationship pickers, brought in line with the mockups the
team received. What differs from the current build:

- **The order of the pickers.** The mockups read each form's relationships
  "where it sits, then what it holds": the parent and children come before the
  held attributes. The current static list and the per-type overrides read the
  held attributes first. This increment moves them, and adds the data domain's
  own override so its lead reads after its entities.
- **The chips.** The relationship pickers' chips lead with the target type's
  name (DD-341). The team prefers the pills without it: one picker holds one
  target type's candidates, so the lead repeats the same word on every chip.
  The chip becomes a plain pill — the name and its delete, nothing before them.
- **The search icon.** The mockups draw a magnifier at the left of every
  picker, the cue that it is typed into. The picker's input gains it.
- **The card's width.** The editor's modal card grows to half the viewport
  (DD-995), which on a typical display leaves the form at about 60% of the
  screen. The team asked for three quarters. The wide card's growth changes,
  up to the existing 60rem ceiling, which widens the classification dialog
  too — it deliberately copies the editor's modal shape (CLD-21), so the two
  forms stay identical.

The pinned orders this increment sets, per the mockups:

| Form           | Relationship order                                                                                                  |
| -------------- | ------------------------------------------------------------------------------------------------------------------- |
| Data Entity    | Data Domain → Parent Entity → Child Entities → Data Attributes → Owners → Stewards                                  |
| Dataset        | Collection → Parent Dataset → Child Datasets → Data Fields → Producing → Consuming                                  |
| Data Field     | Dataset → Parent Field → Child Fields → Data Attributes → Data Quality Rule                                         |
| Data Domain    | Data Entities → Domain Leads                                                                                        |
| Data Attribute | Data Entity → Data Fields → Data Owners → Business Data Stewards                                                    |
| Collection     | System → Datasets → Technical Data Stewards                                                                         |
| System         | Parent System → Subsystems → Collections → Generic Processes                                                        |
| Person         | Domain Lead → Business Owner Entity → Business Owner Attribute → Steward Entity → Steward Attribute → Process Owner |

Explicitly not delivered here:

| Deferred                                                  | Lands with        | Why                                                                                                        |
| --------------------------------------------------------- | ----------------- | ---------------------------------------------------------------------------------------------------------- |
| The `Technical Data Stewards` and `System Owners` pickers | a later increment | No relationship attribute in the shipped m4i model backs them; the team plans to add the attributes first. |
| The Person form's collapsible role headings               | a later increment | The team asked for the flat order to match only; the grouped layout is a separate change.                  |
| The `Source` picker                                       | the source rework | Hidden by the team's choice (DD-1023) until source attribution is reworked.                                |

## Semantics

The order rules live at their owner — EDT-13 (7-7c) for the pickers — and are
amended in place here, the way 7.67 amended it. The chip rule lives at EDT-14
(7-7c) and is amended in place here. The label rules live at EDT-33/EDT-34
(7-33) and are amended in place here. The width rule lives at UIC-46 (7-64) and
is amended in place here. This spec adds no new rule ids.

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| ------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| EDT-13 | (amended in place, DD-1022/DD-1023) The relationship pickers ride the static list and the per-type overrides (DD-1014/DD-1016); this increment moves the held attributes behind the parent and children so each form reads "where it sits, then what it holds", and adds the data domain's own override (Data Entities → Domain Leads → Source). The `source` end joins the hidden relationship ends (EDT-36, DD-828): no picker is built for it on any form, so the save body carries no `source` key and a stored source edge survives an unrelated edit untouched (AVW-05). The name stays in the static list and the override lists so restoring the picker is one line back.                                                                                                                                                                               |
| EDT-14 | (amended in place, DD-1024) A relationship chip is a plain pill: the chosen entity's `displayText` else `qualifiedName` else guid, and its delete, with no lead tag. The chip's lead word (DD-341, whose word lead this withdraws) is gone — one picker holds one target type's candidates, so a lead would repeat the same word on every chip. The pill keeps the lead's colour (`is-info`) on its label tag so it still reads as a coloured tag. The classification and term chips keep their lead (UIC-16); only the picker's chip drops it. The input leads with a muted search icon (DD-1025) — the mockups' cue that the box is typed into. The icon and the input are one flex unit, so the magnifier belongs to the input and rides its line; it is decoration beside the real control, so it is hidden from the a11y tree and takes no pointer events. |
| EDT-33 | (amended in place, DD-1026) The catalogue's label for a picker states the picker's plurality: a name the metamodel holds at one cardinality everywhere reads in that number (the always-multi people/child/field pickers read plural — "Data Owners", "Business Data Stewards", "Child Entities", "Subsystems", "Data Fields", "Sources"). A name the metamodel carries at both cardinalities keeps its singular form in this map; its plural form rides a sibling `attributePlural` map (EDT-34, DD-1026).                                                                                                                                                                                                                                                                                                                                                     |
| EDT-34 | (amended in place, DD-1026) A picker reads its label by its own cardinality: a `SINGLE` end reads the catalogue (EDT-33), a `SET`/`LIST` end reads the plural map first and falls back to the catalogue. The three names the metamodel carries at both cardinalities (`dataEntity`, `collections`, `datasets`) are the only ones the plural map carries, so the same name reads "Data Entity" on the data attribute's single picker and "Data Entities" on the data domain's multi picker.                                                                                                                                                                                                                                                                                                                                                                      |
| UIC-46 | (amended in place, DD-1027) The `wide` modal card keeps its 44rem floor and its 60rem ceiling, and its growth is three quarters of the viewport instead of half. Between a 939px and a 1280px window the card is three quarters as wide as the screen, and it reaches the 60rem ceiling at a 1280px window rather than a 1920px one, so from there up it stays 960px and the share of the screen falls. Nothing below a 939px window changes (the floor still holds), `narrow` is untouched, and the `extra-wide` card keeps its own four-fifths growth. The classification dialog shares the `wide` size and widens with the editor, which is intended — it copies the editor's modal shape (CLD-21).                                                                                                                                                          |

## Aurelius origin

The legacy dashboard's editor prints one flat field list per type in its own
hand-kept order, and its relationship chips are the stock select2 tags with no
type lead. Neither the order nor the pill is a port of Apache Atlas 2.4.0,
which edits inline and has no such chrome, so both are Aurelius interface
choices (ADR 046, ADR 053).

## Deviations

None against Apache Atlas: the wire, the field set, and the save body do not
change — the same view POST and the same classifications PUT follow. Hiding the
`source` picker changes only what the form offers; a stored source edge is
neither read nor written by the editor (AVW-05), exactly as the `meanings` drop
already behaves (DD-828).

## Acceptance

Run with `npx nx test aurelius-atlas-webapp -c ci --include "**/search/editor/**/*.spec.ts"`
and `npx nx test aurelius-atlas-ui -c ci`.

- `form-fields.spec.ts`: the dataset reads Collections → Parent → Child →
  Fields → Input → Output (its override, DD-1022); a type without an override
  stays on the shared list; the hidden `source` end builds no picker and a
  stored source edge passes the merge untouched (EDT-13 as amended, DD-1023).
- `entity-relationship-input.component.spec.ts`: the chip is a plain pill with
  no type lead — the pick's `typeName` never reaches the chip (EDT-14 as
  amended, DD-1024).
- `entity-editor.component.spec.ts`: a seeded picker renders one tag besides
  its delete, labelled with the entity name (EDT-14 as amended, DD-1024).
- `token-picker.component.spec.ts` and `classification-chip.component.spec.ts`
  (ui lib): the picker's chip renders one coloured label tag and no lead; the
  chip's `showLead` input drops the lead tag and moves the colour to the label
  tag (DD-1024); the input leads with a hidden-from-a11y search icon in the
  same flex unit (DD-1025).
- `attribute-labels.spec.ts`: the always-multi picker labels read plural, the
  three dual-cardinality names read singular in the base map, and the plural
  map carries exactly those three with fallback text the catalogue agrees with
  (EDT-33/EDT-34 as amended, DD-1026).
- `form-fields.spec.ts`: a `SET` picker reads the plural map and a `SINGLE`
  picker of the same name reads the base map; a multi name the plural map
  omits keeps its base label (EDT-34 as amended, DD-1026).
- `libs/angular/aurelius-atlas-ui/src/lib/modal/modal.component.spec.ts`: the
  `wide` card declares its three lengths — the 44rem floor, the
  three-quarter-viewport growth and the 60rem ceiling — and the `extra-wide`
  card keeps its own (UIC-46 as amended, DD-1027).
