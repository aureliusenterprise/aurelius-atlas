# 7.68 The governance rule editor

- **Status:** in review
- **Pull request:** #549
- **Records:** DD-1018 (the gov rule form rides the same drawer-owned
  sections as the dataset rule, and its rule half renders the pass/fail
  shape), DD-1019 (the gov form is a second component beside
  `QualityFields`, not a branch of it), and DD-1021 (the two forms share a
  pure helper module and one chips component, not a base class). Relies on
  EDT-25..32 (7.27, the dataset quality mode this mirrors), EDT-39/EDT-40
  (7.65/7.67, the sections and the grid), DD-1017 (7.67, the drawer owns the
  sections and the one notification), GQ-01..08 (12.6, the governance vocabulary and its parser),
  QRE-01..05 (12.5, the endpoint pair this mirrors), DV-146 (the closed
  vocabulary), and 12.10 (the gov kinds and validate endpoints this rides).

## Scope

The governance rule form (`m4i_gov_data_quality`). 7.27 gave the dataset rule
(`m4i_data_quality`) a quality mode and deferred the governance rule, then the
validate-entity backend was still the mock (DV-67). That reason is stale: 12.7
made validate-entity real, and the governance vocabulary already exists in the
engine (12.6, `GOV_KINDS`). What the governance rule lacks is an editor: today
its type renders the flat generic attribute list, and the two vocabularies the
type carries (the legacy free-text pair and the closed `dq` vocabulary) draw
every attribute of both at once.

The team's ask: a similar experience to the data quality rule editor, but the
governance rules are a simple pass/fail rather than threshold based.

Delivered here:

- the drawer's **governance quality mode** (EDT-41..45): when the editor's
  type is `m4i_gov_data_quality`, the form is the vocabulary, not the attribute
  list. A kind picker fed by 12.10's gov kinds resource drives the rule's two
  parameters, the dimension shows as the kind's own, the rule's two verdict
  messages are editable, and the save validates through 12.10's validate
  endpoint before the entity POST (DD-1018, DD-1019).
- the **create and edit doors**, unchanged from 7.27's (EDT-30's shape): the
  generic create `+` with `Gov. Quality` selectable in its type picker is the
  create door, and a rule's details page opens the same drawer to edit through
  the pencil.
- the **rule form's human vocabulary** (EDT-43, mirroring EDT-31): the kind
  picker labels each kind with its localized human name, picking one reveals
  the kind's one-line description above the dimension, and the dimension shows
  its localized name. The engine's names stay the stored values.
- the **no-threshold rule half** (EDT-42): the governance rule carries no
  threshold and no score — a verdict over one record is boolean (GQ-01). The
  rule section carries the kind, its dimension, its two parameters, the
  `active` checkbox, and the rule's two verdict messages; the threshold pair
  (EDT-32) does not render.
- the `QualityRuleService` client in `aurelius-atlas-data-access` grows the two
  12.10 routes beside the two 12.5 routes it already calls.

Explicitly not delivered here, with the increment that will:

| Not delivered                                        | Lands with        | Why                                                                                                                             |
| ---------------------------------------------------- | ----------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| Editing a legacy governance rule into the vocabulary | —                 | A stored expression rule (no `dqcheckkind`) opens in the generic form (EDT-45); re-authoring it is a human act, the EDT-29 seam |
| A dry run of a rule over a record's attributes       | a later increment | Needs a server-side evaluation surface for one record                                                                           |
| Scores on the form                                   | —                 | The governance rule has no score (GQ-01, DD-487); nothing to show                                                               |

## Semantics

The governance vocabulary and its parser are 12.6's contract (GQ-01..08), cited
here, never restated as a TS table. The endpoint pair is 12.10's (this increment
mirrors 12.5's QRE-01..05). TS tests name the ids in the test name (the 7.21a
convention).

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| ------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| EDT-41 | The drawer renders the governance rule form in place of the generic attribute form when its type is `m4i_gov_data_quality` and the rule is a vocabulary one (EDT-45's seam): create mode always, edit mode when the entity names a `dqcheckkind`. The form is a kind Select over 12.10's gov `kinds` (each labelled by its EDT-43 human name, the rows ordered by that label), the kind's dimension shown as read-only text, and one control per required and optional parameter of the chosen kind, in the order the resource lists them. Before the create mode's first pick the form shows the kind Select over the shared fields only. Kinds load once per drawer (the service caches); while they load the form shows the drawer's loading line. |
| EDT-42 | The governance rule carries no threshold and no score (GQ-01): the rule section renders the kind, its dimension, its two parameters, the `active` checkbox, and the rule's two verdict messages (`compliantMessage`, `nonCompliantMessage`, seeded from the entity, default empty). The threshold pair (EDT-32) does not render, and the rule's validate and save bodies carry no `threshold`. The governance-mode save body is the minimal body: `name`, `ruleDescription`, `active`, `dqcheckkind`, the kind's `dq` parameters, and the two verdict messages when non-empty.                                                                                                                                                                        |
| EDT-43 | The kind picker labels each kind with its localized human name (the catalogue's, the raw engine name never shown), and picking one shows the kind's localized one-line description as read-only text between the kind and the dimension; the dimension shows its localized name too. The stored value and the validate body keep the engine's names, and a kind the catalogue does not name falls back to its raw name with no description line. The human names and descriptions are webapp copy in both catalogues, not vocabulary served by the server (mirroring EDT-31, DD-493).                                                                                                                                                                 |
| EDT-44 | The governance-mode Save calls 12.10's validate with the draft's stored-rule shape first (mirroring EDT-28, DD-476). `{valid: true}` continues with the EDT-06 save unchanged (the POST, the classifications diff, the landing on details). `{valid: false}` renders the `reason` as the drawer's error line (EDT-07's notification place) and does not POST; a later edit clears the line. A validate call that fails on transport or a non-2xx answers the same line with the generic "could not check" text — a rule never saves unchecked.                                                                                                                                                                                                        |
| EDT-45 | The governance form seeds from the entity like EDT-29 does: an existing rule opens with its kind, its parameters under the controls EDT-41 names, its `active` and its two verdict messages. A legacy rule (no `dqcheckkind`, the stored expression shape) opens in the generic form: the governance form offers only kinds, and the expression map is the engine's (GQ-07, DD-533). Its Save rides EDT-23's governance banner and EWR as before, unchecked — a legacy rule stays readable by the scanner through the expression read, and its re-authoring into the vocabulary is a human choice into the kind form, not a forced rewrite.                                                                                                           |

## Aurelius origin

The legacy dashboard dispatched `m4i_gov_data_quality` to a hand-written
governance editor (`apps/atlas/src/app/search/components/editor/gov-quality/`):
a `name`, a required `expression`, a typed dimension and free `ruleType`
inputs. That editor stored free text, and DV-146 closed the vocabulary. This
port's 7.27 replaced the dataset rule's editor with the served vocabulary and
deferred the governance rule; this increment gives the governance rule the same
treatment, with the pass/fail shape the engine's governance vocabulary states
(GQ-01, DD-487). Apache Atlas 2.4.0 has no rule editor of any kind, so this is
an Aurelius interface choice, not a port (ADR 046, ADR 053).

## Deviations

Against Apache Atlas: none, Atlas has no rule editor. Against the Aurelius
product: the legacy governance editor is a hand-written form whose fields store
free text (`ruleType`, a typed dimension, an `expression`) (DV-148). This port renders
the governance rule form from the engine's vocabulary served by the server
(12.10): a kind picker, the chosen kind's parameters only, the dimension
read-only from the kind, the rule's two verdict messages editable, and no
expression field and no threshold (DV-146, GQ-01). The legacy's dictionary keys
for the shared fields (`search.components.editor.govQuality.*`) carry over
where a field survives.

## Acceptance

Run with `npx nx test aurelius-atlas-webapp -c ci --include "**/search/editor/**/*.spec.ts"`.

- `gov-quality-fields.spec.ts`: the form renders the kind picker over the
  served gov vocabulary, the kind's dimension, its two parameters, the `active`
  checkbox, and the two verdict messages; a kind switch clears the parameters;
  the seed reads a stored rule's kind, parameters, `active`, and messages;
  `valid()` answers for the kind and its required parameter; `ruleAttributes()`
  carries the minimal body with no threshold (EDT-41..45).
- `entity-editor.component.spec.ts`: the governance quality mode renders the
  two shared fields on the general section and the rule controls under "Rule
  configuration"; the Save validates before the POST; a refusal keeps the line
  and posts nothing; a transport failure answers the generic line (EDT-41,
  EDT-44).
- `form-fields.spec.ts`: `buildQualityGeneralFields` answers the two shared
  fields for the governance type as it does for the dataset type (EDT-41,
  DD-1017 unchanged).
- `quality-rule.service.spec.ts`: the service answers the two 12.10 routes
  beside the two 12.5 routes, caching the gov kinds answer after its first
  success (EDT-41).
