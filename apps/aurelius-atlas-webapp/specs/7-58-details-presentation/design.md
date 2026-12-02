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
