# 7.61 Editor field visibility and the page title (awaiting decisions)

- **Status:** planned
- **Pull request:** –
- **Records:** none yet. Rule ids EDT-38 and the DET title rule are reserved, not
  claimed. `design.md` follows once the decisions below are made.

## Scope

The editor and title feedback in the review thread is split: some of it is a
decision the team has not made, and one part is deferred on purpose. This stub
holds that work so the roadmap shows it, and writes no behaviour until the
decisions land.

**Deferred (mockup first).** The reviewer asked the edit/create form to use the
full screen rather than the current drawer (`entity-editor.component.html`
`size="wide"`, `drawer.component.scss` `max-width: min(44rem, 100vw)`). The team
agreed but Evi will draw a mockup first, so the width change waits for it and gets
its own increment when the shape is known.

**Awaiting a decision.** The reviewer asked which editor fields a person should
fill in. Two are named:

- the `typeAlias` field ("Type alias"), an attribute of `m4i_referenceable` in the
  shipped model. A model file cannot remove a stored attribute, so the lever is
  the editor's field-visibility set (`form-fields.ts` `DROPPED_ATTRIBUTES`), not
  the model. The decision is whether to hide it or keep it with help text.
- the entity type shown beside the name in edit mode (the `type-field.component.ts`
  badge, blue via `type-name.component.scss`). The reviewer calls it redundant
  because each picker holds only that type. The decision is whether to drop the
  badge in edit mode while keeping it on the details screen and cards.

The full field-by-field decision list is a meeting item, not a code change, so it
is tracked here rather than invented as rules.

**No change, a written note.** The reviewer asked the browser tab to always read
"Aurelius Atlas - Data Governance" instead of taking the entity's name. Each
screen naming itself is the accessibility rule TITLE-001 (WCAG 2.4.2, Page
Titled), which the app already meets: `AtlasTitleStrategy` names the route and the
details screen appends the entity name (`details.component.ts`). The plan is to
reply to the reviewer with that reason and leave the title as is, unless a person
chooses to supersede TITLE-001 with an ADR. No code is planned for this line.

## Semantics

No rule ids are claimed yet. When the field-visibility decision lands it adds
EDT-38 (a named set of editor fields a person fills in, and how each hidden field
stays writable through the door) and, if the title changes, a superseding ADR to
TITLE-001.

## Java origin

Apache Atlas 2.4.0 has no Aurelius editor drawer. The form, its fields, and the
picker are already ported and specced (EDT-01..37). Nothing here changes the Atlas
write, so `java-map.md` gains no row.

## Deviations

To be decided. Hiding `typeAlias` in the editor is a presentation choice, not a
wire change, so it likely needs no `deviations.md` row. Superseding TITLE-001 for
a fixed tab title would, and needs an ADR.

## Acceptance

None yet. The increment is not implementable until the width mockup and the field
decisions exist.
