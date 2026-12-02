# 7.58 The details screen opens tidy: Properties collapsed and rule names whole

- **Status:** planned
- **Pull request:** –
- **Records:** DD-948, DD-949 (here). New rule ids DET-67 and DET-68. Cites DET-11
  (the Properties accordion) and DET-44 (the Governance Quality Rules box).

## Scope

Two people reviewed the deployed webapp and asked for two changes to the entity
details screen (`search/details/`). Both are chrome, not data.

1. The Properties table opens collapsed, as the legacy Aurelius detail page did.
   Today `properties.component.ts` forces it open with a one-way
   `[expanded]="true"`, so the table of raw attributes is the first thing under
   the fold. The person who opened the screen to read the description now scrolls
   past the table.
2. The Governance Quality Rules box shows each rule's full name. Today the card
   title truncates with an ellipsis, so "System has a collection or a subsystem"
   reads as "System has a collecti…". The demo environment shows the whole name.

It does **not** deliver: any change to what Properties lists or how a rule is
judged, the editor drawer's width or field order (7.61), or the History tab's
word fold (7.59).

## Semantics

| Id     | Rule                                                                                                                                                                                                                                                                                |
| ------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| DET-67 | The Properties accordion is collapsed when the screen opens a stored entity. The chevron toggle stays, so a person opens it on purpose. The side navigation's `#properties-details` jump still scrolls to it and opens it (the jump is a read of the anchor, not a state override). |
| DET-68 | The Governance Quality Rules box names each rule with its full `name`, wrapped over as many lines as the card needs. No card title is cut with an ellipsis. With no `name`, the `qualifiedName` suffix stands, unchanged.                                                           |

## Java origin

Apache Atlas 2.4.0 has neither accordion. Both boxes are Aurelius chrome that
earlier increments already ported and specced (DET-11, DET-44). This increment
adjusts their presentation, so `java-map.md` gains no row.

## Deviations

None from Apache Atlas. DET-67 returns the screen to the legacy Aurelius default
(collapsed), not a new posture.

## Acceptance

- `apps/aurelius-atlas-webapp/src/app/search/details/properties.component.spec.ts`
  — the accordion renders with `aria-expanded="false"` on open (DET-67), and its
  toggle still flips it.
- `apps/aurelius-atlas-webapp/src/app/search/details/details.component.spec.ts`
  — a seeded entity's Properties box is closed on arrival (DET-67).
- the Governance Quality Rules box spec — a long rule `name` reaches the DOM whole
  with no ellipsis node (DET-68).
- Each rule id is named by its test through
  `@pytest.mark.covers("...", rules=["DET-67"])` on the parity scenario, or the
  Vitest equivalent for the unit specs.
- Run: `nx test aurelius-atlas-webapp -c ci` (offline level 0, no key needed).
