# 7.65 The editor form gains its sections and its two-column grid

- **Status:** in progress
- **Pull request:** –
- **Records:** DD-988 (the three named sections, and the classification box
  outside the relationships section), DD-989 (the two-column grid and its
  wide-field rule), DD-990 (the prose field sorts last, amending EDT-03 in
  place), DD-991 (the type picker spans the row when nothing sits beside
  it), DD-992 (the relationship pickers ride the same grid), DD-993 (the
  grid's rows and the headings sit at Bulma's field rhythm), DD-994 (a
  verdict line keeps its words beside its icon), DD-995 (the wide card grows
  with the screen, amending UIC-46 in place). Relies on
  EDT-03 (the resolved field order), EDT-05 (the
  classification box), EDT-13 (the relationship pickers), UIC-46/DD-986 (the
  modal's `wide` card), and 7.64 (the shell this layout lands in).

## Scope

The team's mockup for the modal editor (7.64) shows the form under named
headings, short fields sitting two to a row, and the classifications apart
from the relationships. This increment draws that shape. It changes no field
and no save body: the same controls sit in new boxes. Four details answer the
team's notes on the drawings. The tall prose field sorts last (amending
EDT-03 in place, DD-990), the type picker spans the row whenever nothing
shares it (DD-991), the pickers ride the same grid (DD-992), and the card the
form sits in grows on a large screen (amending UIC-46 in place, DD-995).

- three named sections in reading order: "General information" (the type
  field and the plain attribute fields), "Classification" (the tag box),
  "Relationships" (the pickers). The conflict line and the required-fields
  notification stay above the sections (EDT-07's "not below the fold" rule is
  unchanged).
- the classification box sits in its own section, not with the relationships:
  a classification is a label on the entity itself, and a relationship is an
  edge to another entity. The details screen already keeps them apart the same
  way (the chips ride the header, VDR-05, and the edges ride the sections
  list). The mockup grouped the box with the relationships; the team chose
  this deviation, recorded as DD-988.
- a two-column grid inside the general section: a field takes one column,
  except a field the grid gives a full row. The wide set is fixed and small
  (EDT-40): the markdown field, the multi list, and a boolean. Every other
  field (text, number, date, enum) takes half a row, so the grid pairs them
  in the resolved order (EDT-03's order is the reading order, and the grid
  never reorders a pair). The resolver answers the tall prose field last, so
  the reader fills the short fields before meeting the description box
  (DD-990). The type field (EDT-04) takes half a row beside the Name field —
  the mockup's top row — except when it sits alone, when it takes the whole
  row instead (the bare create route, a type switch, quality mode, or a type
  with no plain fields; DD-991). The tag box stays alone in its own section.
- the relationship pickers ride the same two-column grid (DD-992): each takes
  one column and pairs with its neighbour in the resolver's order, and a lone
  picker on an odd row stays a half column, as the mockup draws it.
- the grid's rows sit at Bulma's own field rhythm, 0.75rem, and a section
  heading outside a grid carries the same beat under it (DD-993). The
  columns keep the wider 1.25rem gutter, which no control reads across. The
  quality form (EDT-25) mirrors the rhythm, as its own sheet has always
  mirrored the editor's.
- a governance banner line keeps its message beside its icon: the seat stops
  Bulma's icon-and-text row from wrapping, so a long verdict message folds
  its own words instead of dropping whole below the icon and leaving the
  row's width empty (EDT-24 as amended, DD-994).
- below 40rem the grid collapses to one column, so a narrow window, a zoomed
  reader, or a phone keeps today's stack. The card itself never narrows past
  its own cap (UIC-46), so the collapse answers zoom, not the card's width.
- the card grows with the screen (DD-995): it keeps 44rem as its floor and
  takes three quarters of the viewport above that, up to a 60rem ceiling, so a
  reader on a large display gets a roomier form instead of the same 704px box
  stranded in the dimming. Nothing below a 939px window changes, and the narrow
  card is untouched (UIC-46 as amended by 7.65/DD-995 and again by 7.69/DD-1027).

Not delivered here:

| Deferred                                                   | Lands with        | Why                                                                                                                                                                                                        |
| ---------------------------------------------------------- | ----------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| The Cancel button and the "saved only on create" foot note | 7.61 / a later PR | The mockup shows both. Cancel discards the draft, which UIC-45's rule exists to protect; both need the field-visibility decision 7.61 holds.                                                               |
| Which fields show at all (typeAlias, the edit-mode badge)  | 7.61              | Awaiting the field-visibility decision (7.61's stub). The grid lays out whatever set survives it.                                                                                                          |
| The full-screen card                                       | 7.61              | The growth that lands here (DD-995) answers the roomier-form ask. A card that fills the screen is still 7.61's, where the scrim's job of holding the reader's place in the page behind is decided with it. |

## Semantics

Each rule the behaviour must obey, in plain words, with an id that the Vitest
title names.

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| EDT-39 | The editor form groups its fields under three named headings, in this order: "General information", "Classification", "Relationships". The type field (EDT-04) and the plain attribute fields (EDT-03) ride the first; the classification box (EDT-05) rides the second alone; the relationship pickers (EDT-13) ride the third. The quality form (EDT-25) rides the first section. The headings are chrome strings from the catalogue bridge (EDT-11's rule), not metamodel words. The "Relationships" section renders only when at least one picker renders. Inside the editor, the "Classification" heading names the combobox and the box drops its own `Classifications` label (no doubled word); standalone, the box keeps its label.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| EDT-40 | Inside a gridded section, fields sit in a two-column grid in the order the resolver answers them (EDT-03): a text, number, date, or enum field takes one column, and two such fields sit side by side. A field of a wide kind takes the full row: markdown, multi, boolean. The resolver answers the prose field after every short field, so it renders last in the general section (EDT-03 as amended here, DD-990). **Amended (7.67, DD-1015):** the boolean fields no longer ride the section's grid with the short fields — they render together in their own two-column grid, after every short field and before the prose key, so a checkbox never sits among the free-text fields and more checkboxes pair two to a row when they arrive. The type field's picker and badge take one column, so the picker and the Name field share the first row — except when the picker sits alone in the section (no type on the create route yet, a type switch in flight, quality mode, or a type whose attributes all stay out of the editor), when it takes the full row instead (DD-991). The relationship pickers ride the same grid, one column each, paired in the resolver's order (EDT-13, DD-992); a lone picker on an odd row keeps its half column. The classification box stays alone in its own single-column section. The grid spaces its rows at 0.75rem, Bulma's field rhythm, and its columns at 1.25rem (DD-993), and a section heading outside a grid carries a 0.75rem margin under it, the same beat (DD-993). The grid never reorders two fields, and never splits a field's own parts (label, control, error line, banner lines) across columns. Under 40rem the grid gives every field the full row. |

## Aurelius origin

The mockup comes from the team's designer, and the section anatomy matches the
legacy Aurelius editor's habit of heading its groups (the 17 app's editor
prints its labels over plain `columns` pairs). Apache Atlas 2.4.0 edits
inline on the details page and has neither the sections nor the grid, so this
is an Aurelius interface choice, not a port (ADR 046, ADR 053) — as the
drawer (7.7a) and the modal (7.64) that carried this form before it were.

## Deviations

None against Apache Atlas: the wire, the field set, and the save body do not
change (the same view POST and the same classifications PUT follow). Against
the mockup there are two deviations: the classification box rides its own
section instead of the relationships section (DD-988), and the prose field
sorts after the short fields instead of beside the Name field as drawn
(DD-990). Both are the team's own notes on the drawing.

## Acceptance

- `entity-editor.component.spec.ts`: the section names, their order, and the
  members of each (EDT-39); the relationship pickers stay after the plain
  fields inside their own section; the relationships section rides the grid
  with one picker per column (EDT-40, DD-992); the bare create picker carries
  the full-row class and drops it once the type brings its fields (EDT-40,
  DD-991); the grid's gaps and a heading's margin carry the rhythm values
  (EDT-40, DD-993).
- `governance-lines.component.spec.ts`: a banner line's icon-and-text seat
  forbids the wrap, so the icon and the message stay one row (EDT-24 as
  amended, DD-994).
- `entity-fields.component.spec.ts`: the wide and half widths per kind
  (EDT-40), and two short fields sitting side by side in the resolved order,
  the prose field last (EDT-03 as amended, DD-990).
- `form-fields.spec.ts`: the resolver answers `name` first, the short fields
  by label, and the prose field last (EDT-03, DD-990); `isProseField` names
  the markdown field and no other.
- Run: `npx nx test aurelius-atlas-webapp -c ci` (or target the editor specs).
  The e2e suite is unchanged — its locators name the field classes, which the
  grid does not move.
