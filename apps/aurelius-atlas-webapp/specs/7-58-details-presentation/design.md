# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). The
[rules](../../../../docs/architecture/conversion/design-log.md#rules) of the
design log apply: an accepted entry is never edited except its status line, and
a changed decision is a new entry that supersedes the old one.

## DD-948. Properties opens collapsed, and the jump link opens it, not the code

- **Status:** Proposed
- **Increment:** 7.58
- **Date:** 2026-12-02
- **Supersedes:** –

**Decision.** `properties.component.ts` drops the hard `[expanded]="true"` and
lets the ui-lib `Accordion` keep its own default, which is collapsed. The one-way
binding to a `model()` forced the box open on every render, so a person who
collapsed it saw it reopen. The side navigation's `#properties-details` anchor
stays the scroll target, and a jump to it opens the box by scrolling rather than
by a stored flag.

**Why.** The reviewer's note is that the raw attribute table should not be the
first thing a person scrolls past, and that the legacy detail page kept it
collapsed. `Accordion.expanded` is a `model(false)`
(`libs/angular/aurelius-atlas-ui/src/lib/accordion/accordion.component.ts`), so
removing the override is the whole change. No new input is added: the screen has
no reason to know the box's state, and a `collapsed` input would be one more
signal the details component must compute for no reader.

**Alternatives considered.** _Add a `collapsed` input defaulting true._ It carries
the same result with a wider surface and invites a caller to set it false again.
_Remember the last state in localStorage._ Over-engineered for one box. The
reviewer asked for the legacy default, not a preference, and a stored state makes
the jump-link behaviour ambiguous.

## DD-949. Rule names wrap in the card instead of truncating

- **Status:** Proposed
- **Increment:** 7.58
- **Date:** 2026-12-02
- **Supersedes:** –

**Decision.** The Governance Quality Rules card lets its title wrap to as many
lines as the card needs. The card grid keeps equal-height cards, so a two-line
name on one card grows that row, which is honest, not a defect.

**Why.** The rules the demo imported now carry a readable `name` (the reviewer's
own thread confirms this after the data refresh), and the value of the box is
telling the person which check failed. A name cut to "System has a collecti…"
loses the one fact the box exists to carry. The truncation is a presentational
clamp, not a data limit, so removing it is a style change, not a wire change.

**Alternatives considered.** _Keep the ellipsis and add a `title` tooltip._ The
tooltip hides the fact behind a hover, and a keyboard or touch reader never sees
it. _Widen the card column._ The box shares the details grid with the other card
sections, so a wider column there moves layout the other sections depend on. Wrap
is the local fix.

## DD-955. The boxes of a row share the row's height

- **Status:** Proposed
- **Increment:** 7.58
- **Date:** 2026-12-02
- **Supersedes:** –

**Decision.** Each caller of a stretched Bulma row turns its own column into a
flex column and lets the box or card inside it grow, so the row's bottom is one
line. Three callers carry the rule: `first-row.component.scss` for the
Description and People boxes (`> .box { flex: 1 }`), `details.component.scss`
for the single card column the section grids project into, and
`gov-quality-cards.component.ts` for its own rule cards.
`catalogue-card.component.ts` hands the height the wrapper receives to the card
shell inside it, so the shared card fills whatever column grows it.

The card then spends that height so its people rows sit at its bottom: the
shell's content column and body grow, and a `margin-top: auto` on the people
box spends the free space above it. A person reads the people rows as the
card's footer, so on a short card they belong at the row's bottom, level with
the tall card's. That is the second half of the reviewer's note. The rules reach
the shared shell through the host-scoped `::ng-deep` of the DET-68 idiom, and
the results row has no free space to spend, so it keeps each card's natural
height and nothing moves there.

**Why.** Bulma already stretches every column of a row to the tallest one, but
a column is a plain block and grows no child, so a short box or card ends above
the tall neighbour's bottom — the ragged edge the reviewers' screenshots show.
The shared ui-lib card does try to fill its parent with `min-height: 100%`, but
a percentage height is inert against a parent whose height comes from the
stretch, so nothing lands. The legacy stretched the columns of its own detail
page, and the card-section chrome's ported note says the caller owns its
columns — so the fix belongs to these callers, not to the chrome's grid div,
whose projected content a component rule cannot name through (WBP-04). The
people rows ride the bottom by `margin-top: auto` rather than the description
growing, because the description must keep its natural height and read as text,
not stretch its own lines to fill.

**Alternatives considered.** _`height: 100%` on the box._ It needs a chain of
resolved heights through every wrapper between the row and the box, and the
chrome's scroll area breaks that chain. Flexing one level is the local fix.
_Port the legacy's column stretch into the card-section chrome._ The chrome
declares the grid and the callers project the columns, and an unscoped chrome
rule reaching into projected content is what WBP-04 exists to keep out. The
results list shares the card wrapper and sizes its rows by content, and there
the new rules keep each card's natural height, so no second screen moves.
