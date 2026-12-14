# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). The
[rules](../../../../docs/architecture/conversion/design-log.md#rules) apply: an
accepted entry is never edited except its status line, and a changed decision
is a new entry that supersedes the old one.

## Entries

### DD-1018. The governance rule form rides the same drawer-owned sections as the dataset rule

- **Status:** Proposed
- **Increment:** 7.68
- **Date:** 2026-12-10

**Decision.** The governance rule form (`m4i_gov_data_quality`) renders the
same two sections the dataset rule renders (DD-1017): "General information"
carries the type field and the two shared attributes (the name and the rule
description) through the generic field renderer, and a "Rule configuration"
section carries the rule's own controls. The drawer owns both sections, the
section headings, the grid, and the one notification box above them. The
governance rule half renders the pass/fail shape the engine's governance
vocabulary states (GQ-01): the kind, its dimension, its two parameters
(`attribute`, `anyOf`), the `active` checkbox, and the rule's two verdict
messages (`compliantMessage`, `nonCompliantMessage`). The threshold pair
(EDT-32) does not render, and the governance validate and save bodies carry no
`threshold`. This amends nothing: EDT-39 and EDT-40 already state the sections
and the grid for every type, and EDT-25..32 state the dataset rule's shape,
which this mirrors with the governance shape substituted.

**Reason.** The team's ask: a similar experience to the data quality rule
editor, but the governance rules are a simple pass/fail rather than threshold
based. The governance rule is a rule like the dataset rule — naming the rule
(what every type does) and configuring the check (what only a rule does) — so
the same split serves it. The difference is the check's shape: a governance
verdict is boolean over one record (GQ-01, DD-487), so there is no threshold to
set and no score to show. The rule's two verdict messages are the governance
rule's own sentences for its two verdicts (GQ-06); they are stored attributes
of the type, the legacy editor exposed them, and they are what a reader sees
when the rule judges a record, so they belong on the form.

**Alternatives.** One `QualityFields` component with a governance branch: the
governance shape differs enough (no threshold, two verdict messages instead of
one, two parameters instead of up to four) that a branch would carry two
value models, two seed paths, and two template bodies in one file, and every
later change to either shape would touch the other. A second component beside
it (DD-1019) keeps each shape's spec, seed, and body in one place. Adding the
threshold to the governance form "for consistency": refused, the engine's
governance rule has no threshold (GQ-01) and the validate endpoint would
reject one; a control that the engine cannot read is the DQS-08 mistake this
increment exists to prevent.

### DD-1019. The governance form is a second component beside `QualityFields`, not a branch of it

- **Status:** Proposed
- **Increment:** 7.68
- **Date:** 2026-12-10

**Decision.** The governance rule form is a new component, `GovQualityFields`,
beside `QualityFields` (`quality-fields.ts`). It does not extend or branch
`QualityFields`. The drawer mounts one or the other by the rendered type:
`QualityFields` for `m4i_data_quality`, `GovQualityFields` for
`m4i_gov_data_quality`, both as the body of the drawer's "Rule configuration"
section (DD-1017). The two components share the drawer's value model for the
two shared fields (the general section's `name` and `ruleDescription`) and the
drawer's single notification (EDT-28, DD-1017), but each owns its own rule
half: its own vocabulary load, its own seed, its own `valid()`, and its own
`ruleAttributes()`.

**Reason.** The two rule shapes differ in their value model, their seed, and
their template body: the dataset rule carries a threshold and up to four
parameters per kind, the governance rule carries no threshold, two parameters,
and two verdict messages. A single component would carry two value models and
two seed paths in one signal record, and the drawer's `qualityForm` viewChild
would read whichever half applied through a branch on the type. Keeping the
shapes in two components keeps each one's spec, seed, and body readable in one
place, and the drawer's `qualityMode` seam stays one boolean per type.

**Alternatives.** A `QualityFields` branch on the type: refused, the two shapes
share little beyond the kind picker and the dimension line, and a branch would
obscure both. A shared base component with the two shapes as subclasses:
refused, Angular components do not subclass cleanly across templates and
styles, and the drawer would still need a type switch to mount the right one.
Rendering the governance form as the generic attribute list (today's shape):
refused, it draws every attribute of both vocabularies at once and accepts a
shape the engine rejects (DQS-08), which is the problem this increment solves.

### DD-1021. The two rule forms share a pure helper module and one chips component

- **Status:** Proposed
- **Increment:** 7.68
- **Date:** 2026-12-14

**Decision.** `QualityFields` and `GovQualityFields` answer every shared rule
question through the pure functions in `rule-form.ts`, and both render a
value list through one `QualityChipsBox` component. Neither form extends the
other, and neither reads a shared base class. Each keeps its own value model,
its own seed, its own template, and its own parameter and kind tables.

**Reason.** Sonar reported the new governance form at 8.9 percent duplicated
new lines against a 3 percent gate. Every duplicated line was code the two
forms had written twice: the vocabulary reads, the parameter rows, the chips
edits, and the draft attributes. Extracting them removes the duplication
instead of hiding it, and it keeps DD-1019's refusal of a base component
intact. The functions are pure, so each takes the values and returns new ones.
A component stays a thin owner of one signal, and the saved logic has one
spec file (`rule-form.spec.ts`) rather than two partial copies.

**Alternatives.** A shared base component: refused again, for DD-1019's
reason. A `sonar.cpd.exclusions` entry for the two files: refused, the
precedent (DD-857, `layouts.ts`) is for declarative tables that repeat a
shape by design, and a rule form is logic that a reader must be able to trust
in one place. Leaving the copy and accepting the gate failure: refused, the
two forms drift on the first fix to either one.

**Consequences.** A change to shared rule behaviour lands in `rule-form.ts`
and is tested once. A change to one shape stays in that shape's file. The
module is named `rule-form.ts` because NMG-01 retires the `-state.ts` suffix
(`store-naming.spec.ts`), and it is not a store, so it does not join the
pinned `.store.ts` list. `QualityChipsBox` lives in `search/editor/` and is
imported only from `search/editor/`, which keeps the search layer boundaries
the purity gate checks. The chips markup, its `editor-<stored>` ids and its
classes moved with it, so both form specs drive the control unchanged.
