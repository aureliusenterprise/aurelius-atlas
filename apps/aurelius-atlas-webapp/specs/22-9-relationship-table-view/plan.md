# Plan: Relationship details offer cards and a table view

Spec: [spec.md](./spec.md) · Design: [design.md](./design.md) · Status: draft

## Overview

Increment 22.9 adds Cards/Table presentations to the relationship-seeded details sections and the
Governance Quality Rules box. The shared UI section keeps its existing controls and store-driven
filtering, sorting, counts, and paging; webapp adapters supply the table rows and preserve current
navigation. A browser-local preference, exposed through `SettingsService`, applies the choice
immediately to an open details page.

The implementation contract is an ordered, declarative `columns` input. Each column contains a
stable `key`, a caller-localized `label`, a `headerTemplate`, a `cellTemplate`, and an optional
`rowHeader` flag. `DetailsCardSection` owns the semantic `th`/`td` wrappers, assigns header ids, and
renders every header and cell through `NgTemplateOutlet`. The template that directly owns each
`DetailsCardSection` declares the `<ng-template>` references and passes `columns`, `rows`, and the
required table-mode `loadingTemplate` as inputs. A normal row descriptor is
`{ row: T; loading?: false }`; an unresolved relationship row is `{ row: T; loading: true }`, and
the direct caller may additionally supply `{ row: null, loading: true }` for the governance
section-level placeholder only when `view.loading` is true and no rule rows are visible. Normal
cells always receive `{ $implicit: row, index }` with a non-null row; only the governance
placeholder uses a null row in the loading template context. Each section instance binds its own
loading template and localized loading label: relationship loading uses the existing paired
`search.details.loading` key with each seed's display text, and the governance placeholder uses the
existing paired `components.infiniteScrollContainer.loadingMore` key. This retains the handoff's
explicit `TemplateRef`/`NgTemplateOutlet` direction while replacing its whole-row `rowTemplate`
sketch, so cell/header associations are declarative rather than produced by DOM mutation. It does
not use `contentChildren(TableColumn)` or `contentChildren(TableRow)` to discover caller templates
across a component boundary, and it does not use `afterRenderEffect`, element queries, or
`::ng-deep` to rewrite caller-rendered cells. The WIP commit `8363787d49` still contains the
superseded approaches and is not the implementation authority for this plan.

The handoff reports that a removed, uncommitted probe passed all 19 focused `DetailsCardSection`
tests with the explicit-input API. This plan does not claim a new test run. The repository spec,
design, roadmap rows, spec-map row, and current deviation row already exist in commit `8363787d49`;
this planning revision changes only this `plan.md`.

The user confirmed that the DD-1077 design content is retained and that the 22.9 records move to the
next available IDs, and then explicitly confirmed all renumbered records DD-1082..DD-1086 and DV-222
as **Proposed (not Accepted)**. The read-only audit confirms that 24.4 owns DD-1077 on both the
current checkout and `origin/main`, while the WIP commit already occupies DD-1077..DD-1081 and
DV-221. The confirmed allocation is therefore:

| Existing WIP identifier | Proposed 22.9 identifier | Content                                                              |
| ----------------------- | ------------------------ | -------------------------------------------------------------------- |
| DD-1077                 | DD-1082                  | Section controls and direct-caller declarative column/cell templates |
| DD-1078                 | DD-1083                  | Relationship and governance column shapes                            |
| DD-1079                 | DD-1084                  | One browser-local preference applies immediately                     |
| DD-1080                 | DD-1085                  | Existing display helpers and navigation handlers                     |
| DD-1081                 | DD-1086                  | Existing sort control remains the only sorter                        |
| DV-221                  | DV-222                   | Aurelius Cards/Table preference and Settings entry                   |

The rule IDs DET-70..DET-73, SPL-18, and UIC-47 remain unchanged: the current checkout and
`origin/main` have not claimed them, and the WIP's claims are the 22.9 rules being retained. The
proposed DD-1082..DD-1086 and DV-222 were not claimed on any local or remote ref in the audit.
**DD-1077 is currently claimed by both 24.4 and the WIP 22.9 draft.** After the user-confirmed
renumbering, DD-1077 remains exclusively the 24.4 record on the implementation base; this plan does
not duplicate it or schedule any edit to the 24.4 record. DD-1082..DD-1086 and DV-222 remain
Proposed, not Accepted; the user's confirmation is recorded in this plan only.

## Assumptions

- The supplied [spec.md](./spec.md) remains unchanged. Its rules and the existing
  [design.md](./design.md) are the requirements baseline; no server endpoint, new row request,
  header sorting, per-section preference, or change to the other details boxes is added.
- The increment home is `apps/aurelius-atlas-webapp/specs/22-9-relationship-table-view/`. DET and
  SPL belong to the webapp, while the spec map also names `libs/angular/aurelius-atlas-ui` for
  UIC-47. No second UI-library spec is required by the existing split-home entries.
- The proposed `RelationshipViewModeService` is retained as a preference owner. This follows DD-160
  and the NMG-03 exception for preference owners; it is not renamed to `*.store.ts`, and the exact
  seventeen-store set remains unchanged.
- TypeScript tests name DET-70..73, SPL-18, and UIC-47 in their `it()` titles. No Java parity
  scenario or `java-map.md` row is required because the spec identifies an Aurelius-native
  presentation change.
- Existing English/Dutch catalogue keys are reused where they fit. Only necessary new keys are
  added, with reviewed translations in both locales. Generated XLIFF files are regenerated rather
  than hand-edited; no untranslated placeholder entries are allowed.
- The report templates' responsive stacked-table pattern is the visual reference for narrow screens.
  Semantic table structure and cell/header associations are the tested contract; pixel measurements
  are not. The report templates hide `thead` with `display: none` at the narrow breakpoint, so the
  shared component must preserve the header semantics required by UIC-47 rather than copying that
  rule verbatim.
- Every loading placeholder in table mode spans all columns of its table: seven columns for
  relationship rows and five for governance rows. No card fields or placeholder data are fabricated.
  A relationship row whose `kind` is `"loading"` becomes a loading row descriptor and uses
  `loadingTemplate`; its other cell templates are not evaluated. Governance keeps its real
  `GovQualityRow[]` unchanged; while `view.loading` is true and no rule rows are visible, the direct
  owner adds one view-model-only `{ row: null, loading: true }` descriptor and binds the governance
  loading template with a null row in its context. The section never invents or chooses a second
  placeholder. The direct owner binds the appropriate loading template for each section instance and
  supplies its localized label; the section never selects between labels. Failed and missing
  relationship cards remain absent from `view.cards`, as the current store rule requires.
- The direct caller template owns the header, cell, and loading content, and passes the descriptors
  and templates through inputs. Failed and missing relationship cards remain a store concern; an
  empty `rows` input renders an empty `tbody`, with no new empty-state API. If a small public
  column/row type is useful for ordering or labels, it is a plain type in the section component and
  is exported from `src/index.ts`; no application model enters the UI library.
- Existing `TableColumn`/`TableRow` remain available to `SortableTable`. This increment neither
  rewrites nor reuses their directive-based discovery for `DetailsCardSection`. No new template
  directive is required by the validated explicit-input API.
- No architecture decision record is proposed for the explicit `TemplateRef`/`NgTemplateOutlet` API
  or its declarative column metadata. The litmus test answers **no**: replacing Angular or the
  component technology changes that API's mechanics, not the business/presentation choices. The API
  remains increment design detail, to be documented in DD-1082. DV-222 is a deviation ledger entry,
  not an ADR.
- This revision is planning-only. It does not implement the tasks below, edit `spec.md` or
  `design.md`, update any ledger, run builds or tests, commit, or push.

## Open questions

1. **Implementation base and final citation sweep:** the audit used the current 24.4 checkout,
   `origin/main`, the WIP commit, all other local/remote refs, and all 13 open PR branches. The
   confirmed mapping in the Overview must be rechecked immediately before implementation because the
   WIP branched before 24.4 merged. During that sweep, update every 22.9 reference to
   DD-1082..DD-1086 and DV-222, including roadmap/spec/deviation citations; leave the 24.4 DD-1077
   references untouched. This is a pre-implementation check, not a blocker for this plan revision.
2. **Verification evidence:** the handoff's 19-test probe result is historical and its probe is not
   present in this worktree. The implementation must rerun the focused UI suite and report the
   actual result; no test or build was run for this planning revision. This does not block the plan.
   The earlier DD-428, template-association, and localization questions are resolved below. **No
   open question blocks this plan.** The remaining implementation-time check is the
   identifier/citation sweep in Q1; verification evidence in Q2 is a normal implementation check,
   not a planning blocker.

## Decisions

- Existing records that govern this feature:
    - **ADR 046 (Accepted)** — still holds: every observable difference from Apache Atlas must be
      recorded as a deviation. The confirmed DV-222 allocation preserves the WIP deviation's
      content. No accepted record body is edited.
    - **ADR 051 (Accepted)** — still holds: the increment requires a spec, implementation in one PR,
      tests naming rule ids, and design/deviation records in the same PR. The user-confirmed
      renumbering preserves the 22.9 design content without editing an accepted record. No parity
      scenario is needed because no Atlas class or endpoint is ported.
    - **ADR 053 (Proposed)** — still governs the webapp pattern: standalone components, signals,
      built-in localization, dumb shared UI components, and stories. The explicit template-input API
      follows that pattern; it does not add a service with side effects to the UI library.
    - **ADR 056 (Accepted)** — still holds: executed tests prove behavior. The trace command remains
      a local review aid, and TypeScript rule ids in test titles remain a review convention rather
      than a CI gate.
    - **DD-160 (Accepted)** — still holds: `SettingsService` remains a facade over one owner per
      category. The new preference owner and facade signal/setter follow this record; no supersede
      is proposed.
    - **DD-161 (Accepted)** — still holds: the preference is browser-scoped localStorage, not
      server-backed. The proposed `persisted()` owner follows it.
    - **DD-167 (Accepted)** — still holds for settings headings as `.label` controls/headings. The
      new Relationship view group follows the existing labelled-control pattern; no supersede is
      proposed.
    - **DD-169 (Accepted)** — still holds: every settings control's `.label` heading is its
      accessible name. The Relationship view group uses the existing native `fieldset` + `.label` +
      `aria-labelledby` pattern. DD-428 is **unknown and possibly lost**: the 7.23 `spec.md` and
      links in other records cite it, but no DD-428 `design.md` exists in either checkout inspected.
      The plan does not invent or rely on an unavailable DD-428 clause; T5 follows only the verified
      DD-169 requirement and the repository's existing native-fieldset pattern. No DD-428 record or
      status is created, changed, or superseded.
    - **DD-128 (Proposed)** and **DD-136 (Proposed)** — still hold: catalogue fixtures and the
      generator own both locales, shared chrome strings use catalogue ids, and caller-owned column
      headings are supplied as content. With explicit `TemplateRef` inputs, the caller declares its
      own `<ng-template>` references and passes them as inputs.
    - **DD-841 (Proposed)** — still holds: relationship and governance boxes use the shared
      `DetailsCardSection` chrome while their own stores provide rows. The increment extends that
      section rather than creating separate table chrome.
    - **DD-927/DD-928 (Proposed)** and **THM-01..03** — still hold: app preference storage goes
      through `settings/user-preference.ts`; the UI-library theme exception is unrelated and
      unchanged.
    - **NMG-01..03 / DD-930..934 / ORD-01..04 (Proposed)** — still hold: preference owners remain
      `.service.ts`, the exact store set is unchanged, and new webapp classes follow the
      member-order rules.
    - **DD-949 (Proposed)** and **DD-955 (Proposed)** — still hold for cards: full governance rule
      names wrap rather than truncate, and existing card height behavior remains intact. Table mode
      must not accidentally remove those card behaviors.
    - **DD-377 (Proposed)** and the WBP-04 projection rule — still hold for card mode: caller-owned
      projected columns and the shared card's truncation behavior remain unchanged. The new table
      API must not reach into or rewrite projected card markup.
    - **DD-1077 (Proposed, 24.4)** — still holds and is claimed by validate-entity's Pydantic
      canonical resource URL decision on the current checkout and `origin/main`. It is also
      currently claimed by the WIP 22.9 draft, which the confirmed renumbering removes from 22.9. It
      is not a 22.9 record after that change and is not superseded.
    - **DD-1077..DD-1081 (Proposed in the WIP design)** — occupied by the 22.9 drafts in commit
      `8363787d49`; they are not accepted records. Their content is retained under the confirmed
      DD-1082..DD-1086 allocation, including the explicit `TemplateRef`/`NgTemplateOutlet` direction
      and the concrete declarative `columns`/`rows` API. The old IDs are not reused.
    - **DV-221 (Proposed in the WIP increment metadata and ledger)** — occupied by the 22.9 draft in
      commit `8363787d49`; its content moves to DV-222 under the user-confirmed allocation.
- New records to write (all user-confirmed as Proposed, not Accepted):
    - **design.md entry, DD-1082 (renumbered from DD-1077)** — the section owns controls and
      semantic cells; the direct caller owns ordered column descriptors and header/cell/loading
      templates. Litmus test: **no**, this is component/API design detail. The record retains the
      handoff content and states the concrete `columns`/`rows`/ `loadingTemplate` inputs, their
      contexts, and `NgTemplateOutlet` rendering. **User-confirmed Proposed, not Accepted; Status:
      Proposed (not Accepted).**
    - **design.md entry, DD-1083 (renumbered from DD-1078)** — relationship and governance rows keep
      their own column shapes and display semantics. Litmus test: **no**, this is presentation
      design detail. **User-confirmed Proposed, not Accepted; Status: Proposed (not Accepted).**
    - **design.md entry, DD-1084 (renumbered from DD-1079)** — one browser-local preference applies
      immediately through the settings facade. Litmus test: **no**, this is application design
      detail; it extends DD-160/DD-161. **User- confirmed Proposed, not Accepted; Status: Proposed
      (not Accepted).**
    - **design.md entry, DD-1085 (renumbered from DD-1080)** — table adapters reuse existing display
      helpers and emit GUIDs to existing handlers. Litmus test: **no**, this is implementation
      design detail. **User-confirmed Proposed, not Accepted; Status: Proposed (not Accepted).**
    - **design.md entry, DD-1086 (renumbered from DD-1081)** — the existing section sort control
      remains the only sorter. Litmus test: **no**, this is interaction design detail.
      **User-confirmed Proposed, not Accepted; Status: Proposed (not Accepted).**
    - **Deviation ledger entry, DV-222 (renumbered from DV-221)** — record the Aurelius Cards/Table
      preference and Settings entry as an Aurelius-native difference from Apache Atlas 2.4.0. This
      is a ledger entry required by ADR 046, not an ADR. Retain its proposed status in increment
      metadata and use the existing deviation-ledger format, which has no status column.
      **User-confirmed Proposed, not Accepted; keep Status: Proposed in increment metadata.**
    - **No ADR or accepted-DD supersede is proposed.** DD-1077 belongs to 24.4 and remains
      unchanged; the 22.9 drafts are renumbered with their content preserved, not superseded. The
      missing DD-428 record is not reconstructed and is not superseded. No accepted record body is
      edited, and no architecture record awaits a new confirmation.

## Tasks

The tasks below are the future implementation sequence, not work performed by this plan revision. Q1
must be answered before T1. The DD-428, declarative association, and localization answers are
incorporated directly in T2/T3/T5/T6/T7.

### T1 — Apply the confirmed identifier allocation and update all affected references

- Files:
    - `apps/aurelius-atlas-webapp/specs/22-9-relationship-table-view/spec.md`
    - `apps/aurelius-atlas-webapp/specs/22-9-relationship-table-view/design.md`
    - `docs/architecture/conversion/index.md`
    - `docs/architecture/conversion/spec-map.md`
    - `docs/architecture/conversion/deviations.md`
    - Any 22.9 source/spec documentation citation of the old DD/DV identifiers found by the final
      sweep.
    - Review, but do not edit, the 24.4 `design.md`/`spec.md` DD-1077 claim and
      `docs/architecture/conversion/design-log.md`.
    - Do **not** edit `docs/architecture/conversion/java-map.md`: this increment ports no Java
      class.
- Do: Recheck DET-70..DET-73, SPL-18, UIC-47, DD-1082..DD-1086, and DV-222 against the actual
  implementation base and open parallel branches immediately before writing. Apply the confirmed
  mapping exactly: DD-1077→DD-1082, DD-1078→DD-1083, DD-1079→DD-1084, DD-1080→DD-1085,
  DD-1081→DD-1086, and DV-221→DV-222. Preserve the handoff's DD-1077 content as revised here,
  including its explicit `TemplateRef` API and the concrete declarative column/cell descriptors
  specified in T2, and all other approved decision bodies. Keep DET-70..73, SPL-18, and UIC-47
  unchanged. Update the existing 22.9 roadmap row's DD/DV range, the spec's Records and Deviations
  sections, the design entry headings, and the deviation row's DD citation; do not duplicate
  roadmap, spec-map, or deviation rows. The spec-map row needs no identifier change. Preserve the
  fixed design-entry skeleton (`Status`, `Increment`, `Date`, `Decision`, `Reason`, `Alternatives`,
  `Consequences`). Write every DD entry with `Status: Proposed`; only a person decides acceptance.
  Keep DV-222 Proposed in increment metadata and use the existing deviation-ledger format without a
  status column. Do not edit the 24.4 DD-1077 record, invent a DD-428 record, or edit the read-only
  design-log archive.
- Acceptance: the increment has one unambiguous record set; every rule and DD/DV identifier is
  unique on the implementation base; the confirmed mapping is applied to every affected
  roadmap/spec/design/deviation reference; DD-1082..DD-1086 remain Proposed and DV-222 remains
  Proposed in metadata, exactly as the user confirmed; no accepted record body, DD-428 record, or
  read-only design log is changed.
- Verify: read-only `git --no-pager grep`, `git diff --check`, and `git status --short`. No build or
  test is required for this planning artifact.

### T2 — Extend the shared details section with declarative table columns and cells

- Files:
    - `libs/angular/aurelius-atlas-ui/src/lib/details-card-section/details-card-section.component.ts`
    - `libs/angular/aurelius-atlas-ui/src/lib/details-card-section/details-card-section.component.html`
    - `libs/angular/aurelius-atlas-ui/src/lib/details-card-section/details-card-section.component.scss`
    - `libs/angular/aurelius-atlas-ui/src/lib/details-card-section/details-card-section.component.spec.ts`
    - `libs/angular/aurelius-atlas-ui/src/index.ts` to export the new public column and
      row-descriptor types; no new directive file is needed.
- Do: Add a `cards | table` view-mode input defaulting to `cards` (DET-70). In table mode, accept an
  ordered `columns` input of public `DetailsCardSectionColumn<T>` descriptors and a `rows` input of
  `DetailsCardSectionRow<T>` descriptors. Each column has exactly the minimal metadata needed by the
  table:
    - `key`: a stable caller key for ordering/tracking, not a sort key;
    - `label`: the caller-localized plain-text column label used for the narrow-screen label;
    - `headerTemplate`: a `TemplateRef` for the caller's header content;
    - `cellTemplate`: a `TemplateRef` for that column's caller-owned cell content;
    - `rowHeader?: boolean`: true only for the column that should be the row header (the Name column
      in both adapters). Each normal row descriptor is `{ row: T; loading?: false }`; an unresolved
      relationship row is `{ row: T; loading: true }`. The direct caller may additionally supply
      `{ row: null; loading: true }` for the governance section-level placeholder only when
      `view.loading` is true and the visible rule rows are empty. Normal cells always receive a
      non-null row; null is used only in the loading template context for that caller-supplied
      placeholder. No application model enters the UI library. Keep the existing title, count/reset
      link, filter popover, keyword field, sort select/direction button, loading indicator, and
      infinite-scroll next-page control outside the presentation switch (DET-71).
- Do: Render each header through `NgTemplateOutlet` in a section-owned `th scope="col"`; render each
  normal cell through its column's `cellTemplate` in a section-owned `td`, or in a section-owned
  `th scope="row"` when `rowHeader` is true. The cell context is exactly
  `{ $implicit: row, index: rowIndex }`, where `row` is the non-null store row/card, so a template
  can render the row and any column-specific helper without the section knowing `EntityCard`,
  `GovQualityRow`, or any other application model. The header template receives no row context; its
  visible content may be rich, while `label` is always supplied separately by the caller. Import
  `NgTemplateOutlet` and use Angular `TemplateRef` types.
- Do: Add one required table-mode `loadingTemplate` input. For every row descriptor with
  `loading: true`, render one `tbody` row containing one section-owned `td` with `colspan` equal to
  `columns.length`; do not evaluate ordinary cell templates for that row. Render `loadingTemplate`
  with `{ $implicit: row, index: rowIndex }` for a loading relationship row, and with
  `{ $implicit: null, index: rowIndex }` for the direct caller's governance placeholder. Each table
  instance binds its own loading template and localized loading label. The section never invents
  fallback text or card/rule data and does not select between labels. The existing section `loading`
  input continues to drive the existing spinner and next-page behavior; the direct caller supplies
  the governance null-row descriptor only when `view.loading` is true and the visible rule rows are
  empty, so the section never creates a duplicate placeholder. An empty `rows` input with no loading
  descriptor and `loading: false` renders an empty `tbody`; it does not add a new empty-state API.
  Failed and missing relationship cards remain absent from the store's `view.cards`; the section
  does not invent them (DET-71/DET-72).
- Do: Keep the table's caption/accessible name and labelled, keyboard-focusable overflow region
  (UIC-47). In the section template, give each header a stable per-instance id and put that id in
  each corresponding body cell's `headers` attribute. Put the column's supplied `label` in each
  corresponding cell's `data-label` attribute. These attributes are computed declaratively from
  `columns`, the row index, and the per-instance table id; the component never reads `textContent`
  or mutates caller-rendered cells. A loading full-width cell carries all header ids in `headers`
  and no per-column `data-label`.
- Do: Replace the WIP narrow-screen rules with styles on the section-owned table wrappers only. At
  the existing container-query breakpoint, visually hide `thead` rather than setting
  `display: none`, make body rows/cells stack, and use the section-owned cells' `data-label` for the
  report-template-style `::before` label. Do not use `::ng-deep` for this table,
  `afterRenderEffect`, `ElementRef` queries, or any DOM rewriting. Caller templates remain inside
  the section-owned `th`/`td` wrappers, so the association and label styling do not depend on caller
  style encapsulation. Do not copy report-only colors or pixel rules.
- Do **not** use `contentChildren(TableColumn)`/`contentChildren(TableRow)`, caller-direct
  `TableColumn`/`TableRow` declarations, or cross-boundary discovery. The direct owner of each
  `DetailsCardSection` declares all `<ng-template>` references and passes the descriptors as inputs.
  Do not import Atlas card, relationship, people, or governance models into the UI library
  (DD-1082). Do not reuse `SortableTable`, because it owns separate sorting/paging
  (DD-1082/DD-1086); its existing `TableColumn`/`TableRow` API is outside this increment's change.
- Acceptance: DET-70 and UIC-47 are named by colocated Vitest titles. Default rendering remains
  cards. A host template directly owning `DetailsCardSection` declares header/cell/loading
  `<ng-template>` references and passes ordered `columns`, `rows`, and the required table-mode
  loading template as inputs. Each section instance supplies its own caller-bound loading template
  and localized loading label. Table mode renders ordered headers and cells through
  `NgTemplateOutlet`, with all existing controls; next-page still emits through the same output.
  Tests prove the caption/accessible name, labelled focusable overflow region, `th scope="col"`,
  marked row headers, every normal cell's `headers` id and `data-label`, full-column loading rows
  (including the governance `row: null` case), an empty `tbody` for no rows, and unchanged caller
  cell content. Narrow-layout tests assert those attributes and semantic associations, not bounding
  boxes or pixels. The focused suite is rerun and its actual result reported; the handoff's 19-test
  probe is not claimed as a new run. Existing card stories/tests remain valid. No `contentChildren`
  discovery, caller-direct `TableColumn`/`TableRow` declaration, `afterRenderEffect`, `::ng-deep`,
  or DOM mutation is used by this component.
- Verify: `npx nx test aurelius-atlas-ui -c ci` (Level 1 under the root verification table; the
  target runs `check-purity` first), then `npx nx lint aurelius-atlas-ui` and
  `npx nx run aurelius-atlas-ui:check-purity` (Level 0).

### T3 — Add relationship and governance table adapters

- Files:
    - Create focused components and colocated specs under
      `apps/aurelius-atlas-webapp/src/app/search/details/sections/`, using the existing
      `gov-quality-cards.component.ts` and `related-sections.store.ts` shapes as patterns.
    - Reuse or extract only where necessary from
      `apps/aurelius-atlas-webapp/src/app/search/shared/catalogue-card.component.ts`,
      `search/shared/people.ts`, `search/shared/trail.ts`, `search/shared/quality-mapping.ts`,
      `search/meta/type-display.ts`, and `search/meta/type-icons.ts`.
- Do: Relationship rows show Name, Type, Description, Classifications, People, Quality, and Breadcrumb
  (DET-72/DD-1083). Name, person, classification-source, and trail activations emit GUIDs to the
  existing details handlers; do not inject the router or issue HTTP requests (DD-1085). Preserve
  existing display helpers, optional-block behavior, loading/failed/missing-card rules, and full
  values. Each adapter exposes row data and cell-rendering helpers to the template that directly
  owns the `DetailsCardSection` instance. In T6, that direct caller declares the ordered column
  descriptors and the header/cell/loading `<ng-template>` references in `details.component.html`, or
  in the direct host if the section is moved there, and binds them to `columns`, `rows`, and the
  required table-mode `loadingTemplate`. The section renders them with `NgTemplateOutlet`. Do not
  declare these templates inside a child adapter for discovery across a component boundary, and do
  not use `TableColumn`/`TableRow` directives for discovery.
- Do: Supply the seven relationship descriptors in spec order with these exact key/label pairs and
  templates: `name` (`search.components.editor.history.name`, Name/Naam), `type`
  (`search.components.filter.type`, Type/Type), `description`
  (`search.components.editor.attribute.description`, Description/Beschrijving), `classifications`
  (`search.components.editor.attribute.classifications`, Classifications/Classificaties), `people`
  (`derivedperson`, People/Personen), `quality` (`search.details.tableView.quality`,
  Quality/Kwaliteit), and `breadcrumb` (`search.details.tableView.breadcrumb`, Breadcrumb/Breadcrumb). Mark only
  `name` as `rowHeader`. Supply the five governance descriptors in spec order: `name`
  (`search.components.editor.history.name`, Name/Naam), `ruleType`
  (`search.components.editor.govQuality.ruleType`, Rule type/Regeltype), `description`
  (`search.details.govQuality.description`, Description/Beschrijving), `dimension`
  (`dataqualityruledimension`, Dimension/Dimensie), and `compliance`
  (`search.details.tableView.compliance`, Compliance/Conformiteit). Mark only `name` as `rowHeader`.
  Each descriptor supplies its own header and cell `<ng-template>` references.
- Do: Relationship `kind: "loading"` rows become row descriptors with `loading: true`; failed and
  missing cards remain omitted by the existing store. In table mode, every loading
  placeholder—relationship or governance—is one row whose single full-width cell has `colspan` equal
  to that table's full column count (seven for relationship rows, five for governance rows); do not
  fabricate card fields or render a partial loading card.
- Do: Governance rows show Name, Rule type, Description, Dimension, and Compliance (DET-73): use the
  existing `Gov. Quality` badge via `nameDisplay("m4i_gov_data_quality")` and `typeIcon`, preserve
  titlecase dimension behavior, and render success for `true`, warning for `false`, and no icon for
  `null` (DD-1083). Keep each box's columns distinct; do not add placeholders or new requests. Every
  cell and header association comes from the T2 declarative descriptors; no DOM rewriting is needed
  in an adapter. Governance keeps its real `GovQualityRow[]` unchanged; while `view.loading` is true
  and `view.rows` is empty, the direct caller adds one view-model-only
  `{ row: null, loading: true }` descriptor and binds the governance loading template with a null
  row in its context.
- Acceptance: Each new adapter has tests naming DET-72 and DET-73. Relationship and governance
  columns match the spec exactly and carry the specified labels/keys and row-header marker. The
  template directly owning each `DetailsCardSection` declares the header/cell templates and passes
  ordered `columns`, `rows`, and `loadingTemplate` inputs. No child adapter declares templates for
  cross-boundary `contentChildren` discovery. Navigation emits the expected GUIDs; missing optional
  values produce empty cells or omit existing optional blocks; all three compliance states and the
  governance badge are covered; relationship loading rows use the full-width loading template and
  governance loading rows span all five columns; no adapter performs HTTP or routing or rewrites
  rendered cells. Tests prove loading placeholders, including the governance null-row descriptor,
  never reach a normal cell template.
- Verify: `npx nx test aurelius-atlas-webapp -c ci`, then
  `npx nx run aurelius-atlas-webapp:check-purity`.

### T4 — Add the browser-local preference owner and settings facade

- Files:
    - `apps/aurelius-atlas-webapp/src/app/settings/user-preference.ts`
    - Create `apps/aurelius-atlas-webapp/src/app/settings/relationship-view-mode.service.ts` and
      `.spec.ts` (retain the DD-1084 owner name, subject to convention review).
    - `apps/aurelius-atlas-webapp/src/app/settings/settings.service.ts` and `.spec.ts`.
- Do: Add key `aurelius-atlas.settings.relationshipViewMode`, values `cards` and `table`, default
  `cards`, and fallback to `cards` for missing, malformed, or invalid stored values
  (SPL-18/DD-1084). Use `persisted()` so this is the sole storage writer for the key
  (THM-01/DD-160/DD-161). Expose a read-only signal and setter through `SettingsService`; do not add
  another localStorage writer. Keep the owner as a preference owner under NMG-03, not as an
  eighteenth feature store; do not change the exact store set or sign-out list because this
  preference contains no person's answer.
- Acceptance: Tests name SPL-18 and cover default, valid stored value, corrupt value, persistence,
  facade delegation, and read-only exposure. No other source file accesses localStorage for this
  preference.
- Verify: `npx nx test aurelius-atlas-webapp -c ci`.

### T5 — Add the Settings Cards/Table control and catalogues

- Files:
    - `apps/aurelius-atlas-webapp/src/app/settings/settings-panel.component.ts`
    - `apps/aurelius-atlas-webapp/src/app/settings/settings-panel.component.html`
    - `apps/aurelius-atlas-webapp/src/app/settings/settings-panel.component.scss` if needed
    - `apps/aurelius-atlas-webapp/src/app/settings/settings-panel.component.spec.ts`
    - `apps/aurelius-atlas-webapp/tests/fixtures/shell-en-US.json`
    - `apps/aurelius-atlas-webapp/tests/fixtures/shell-nl-NL.json`
    - `apps/aurelius-atlas-webapp/tests/fixtures/en-US.json` and `nl-NL.json` for the new
      table-column labels
    - Regenerate `apps/aurelius-atlas-webapp/src/locale/messages.xlf` and `messages.nl-NL.xlf` with
      the repository generator.
- Do: Follow the existing Search by button-group pattern in `settings-panel.component.html`: a
  labelled Relationship view section with Cards and Table buttons, visible selected state,
  `aria-pressed`, and writes through `SettingsService` (SPL-18). Give the group a `.label` heading
  and wrap the buttons in a native `fieldset` whose `aria-labelledby` points at that heading,
  following DD-167/DD-169 and the repository's verified Search by/Language pattern. Do not cite or
  reconstruct DD-428; its record is unavailable and is not needed for this implementation.
- Catalogue decision (resolved): add these settings keys to `shell-en-US.json` and
  `shell-nl-NL.json` under `shell.settings.relationshipView`, with these reviewed values:

    | Key                                     | en-US             | nl-NL           |
    | --------------------------------------- | ----------------- | --------------- |
    | `shell.settings.relationshipView.label` | Relationship view | Relatieweergave |
    | `shell.settings.relationshipView.cards` | Cards             | Kaarten         |
    | `shell.settings.relationshipView.table` | Table             | Tabel           |

    Add these three details keys to `en-US.json` and `nl-NL.json` under `search.details.tableView`:

    | Key                                   | en-US      | nl-NL        |
    | ------------------------------------- | ---------- | ------------ |
    | `search.details.tableView.breadcrumb` | Breadcrumb | Breadcrumb   |
    | `search.details.tableView.compliance` | Compliance | Conformiteit |
    | `search.details.tableView.quality`    | Quality    | Kwaliteit    |

    Reuse the verified paired column keys specified in T3: Name uses
    `search.components.editor.history.name` in both tables, Type uses
    `search.components.filter.type`, Description uses the table-specific Description keys in T3,
    Classifications uses `search.components.editor.attribute.classifications`, People uses
    `derivedperson`, Rule type uses `search.components.editor.govQuality.ruleType`, and Dimension
    uses `dataqualityruledimension`. Do not introduce an English-only `Quality` placeholder. The
    Rule type header uses `ruleType`, not the `Name*` form of
    `search.components.editor.govQuality.name` or `search.components.editor.attribute.name`.

- Do: For every table's `tableCaption` and `tableLabel`, use the existing section title
  (`view.title`) as the accessible name; do not add a second untranslated caption. The column
  descriptors supply the localized `label` strings specified in T3. T6 leaves the existing sort
  labels and controls unchanged. Each table instance binds its own loading template and localized
  label using the existing paired `search.details.loading` key (Loading {{name}}/Bezig met laden van
  {{name}}) for relationship rows and `components.infiniteScrollContainer.loadingMore` key (Loading
  more results/Meer resultaten laden) for the governance placeholder. The shared section does not
  invent fallback text or choose between labels. If a separate caption is later required, it must be
  a new paired key reviewed in both locales, not an inline English literal. Run
  `node apps/aurelius-atlas-webapp/tools/generate-legacy-catalogue.mjs` after fixture changes and
  inspect the generated diff. Do not hand-edit either XLIFF file.
- Acceptance: Tests name SPL-18 and prove the labelled native-fieldset control, default Cards
  selection, visible and `aria-pressed` button state, and facade writes. The three new Settings keys
  and three new details keys have the exact English and Dutch entries listed above. Every reused
  column key has its existing paired entry in T3, and the two reused loading keys are
  `search.details.loading` and `components.infiniteScrollContainer.loadingMore`. No English-only or
  copied-English placeholder exists. The webapp localization completeness spec passes for both
  locales, and the generated XLIFF diff contains only the fixture-backed additions.
- Verify: `npx nx test aurelius-atlas-webapp -c ci` and `npx nx lint aurelius-atlas-webapp`.

### T6 — Wire immediate mode switching into details

- Files:
    - `apps/aurelius-atlas-webapp/src/app/search/details/details.component.ts`
    - `apps/aurelius-atlas-webapp/src/app/search/details/details.component.html`
    - Related specs for details, relationship sections, and governance cards.
- Do: Read the same preference signal through `SettingsService` (or the owner directly where the
  existing architecture permits) and pass the mode only to `DetailsCardSection` instances for
  `kind === "related"` and `kind === "gov-quality"` (DET-70/DET-71/SPL-18). Select card content or
  table content from the same `view.cards` or `view.rows` data. In table mode, the template that
  directly owns each `DetailsCardSection` declares the relationship and governance header/cell
  `<ng-template>` references in `details.component.html`, or in the direct host if the section is
  moved there. Build ordered `columns` descriptors with the T3 keys/labels and `rowHeader` on Name,
  map the current rows to `DetailsCardSectionRow<T>` descriptors (including `loading` for unresolved
  relationship rows), and bind `columns`, `rows`, and the loading template. For relationship
  sections, map `kind: "loading"` cards to loading row descriptors. For governance, when the
  existing `view.loading` flag is true and the visible rule rows are empty, the direct caller adds
  one view-model-only `{ row: null, loading: true }` descriptor and binds the governance loading
  template with a null row in its context. Leave `sortLabel` and `directionLabel` unchanged. Supply
  the relationship instance's loading template with the existing paired `search.details.loading` key
  and each seed's display text, and the governance instance's loading template with the existing
  paired `components.infiniteScrollContainer.loadingMore` key. Each section instance binds its own
  loading template and localized label. The shared section renders cell templates with
  `NgTemplateOutlet` and computes header/cell associations declaratively; it does not choose between
  loading labels. Use the adapter components only for row data and cell-rendering helpers they
  expose to that direct caller. Do not declare templates in a child adapter for discovery across a
  component boundary, and do not use the WIP commit's caller-direct `TableColumn`/`TableRow`
  content-query approach. Keep existing store handlers, filtering, sorting, counts, facet selection,
  and page growth unchanged; switching modes must not issue requests (DET-71/DD-1086). Do not alter
  People, Properties, Data Quality score, Compliance Chart, or Lineage rendering, and do not apply
  the preference to other boxes. No DOM rewriting or `::ng-deep` mutation is used for table cells.
- Acceptance: Details integration tests name DET-70/71/72/73 and SPL-18 as applicable. The details
  template directly owns each target `DetailsCardSection`, declares the header/cell templates, and
  passes ordered `columns`, `rows`, and the loading template through the explicit inputs. The tests
  prove immediate switching for both target box kinds, no new HTTP requests or handler changes,
  unchanged out-of-scope boxes, and the expected cell/header associations. No child adapter declares
  templates for cross-boundary discovery and no rendered cell is mutated after render.
- Verify: `npx nx test aurelius-atlas-webapp -c ci` and
  `npx nx run aurelius-atlas-webapp:check-purity`.

### T7 — Add Storybook coverage and run final verification

- Files:
    - `libs/angular/aurelius-atlas-ui/src/lib/details-card-section/details-card-section.component.stories.ts`
    - Any colocated story host/template files needed for the generic table example.
    - UI library README/API documentation only if the new public component API needs it.
- Do: Preserve existing card stories and add a table-mode story with interaction coverage for the
  shared controls and required table semantics (UIC-47). The story template that directly owns the
  `DetailsCardSection` declares its own header/cell/loading `<ng-template>` references and binds
  them through ordered `columns`, `rows`, and `loadingTemplate` inputs. Do not declare the templates
  in a child story component for discovery across a component boundary, and do not use the WIP
  `TableColumn`/`TableRow` discovery approach. Document the declarative column/cell `TemplateRef`
  API in the UI library README if needed; do not add central project lists or edit architecture
  records to mark them Accepted. The story uses the same `headers`/`data-label` metadata as the
  component tests, with no render-time DOM mutation.
- Acceptance: Storybook compiles the table example. The story template directly owns the
  `DetailsCardSection`, declares the header and cell templates, and passes them through `columns`,
  `rows`, and `loadingTemplate`. Interaction tests pass where the Storybook server is available. All
  spec acceptance rows are covered by the named unit suites, lint, purity, and localization checks.
- Verify, cheapest first:
    - `npx nx test aurelius-atlas-ui -c ci`
    - `npx nx test aurelius-atlas-webapp -c ci`
    - `npx nx lint aurelius-atlas-ui`
    - `npx nx lint aurelius-atlas-webapp`
    - `npx nx run aurelius-atlas-ui:check-purity`
    - `npx nx run aurelius-atlas-webapp:check-purity`
    - `npx nx build-storybook aurelius-atlas-ui -c ci`
    - `npx nx test-storybook aurelius-atlas-ui` only with the Storybook server on port 4400
      available.
    - For touched documentation: `npx prettier --check "docs/**/*.md" mkdocs.yaml`,
      `uv run zensical build --strict`, and
      `uv run pre-commit run markdownlint --files <changed files>`.
    - Optionally run `uv run aurelius-atlas-trace check` as a local trace aid; TypeScript rule ids
      may remain reported gaps, as with NMG/SYM/ORD.
    - Report Docker/SOPS-dependent checks separately and do not claim them if they were not run.

## Tests

- UI library: default cards, table mode, semantic table markup and accessible name, unchanged
  controls in both modes, filtering/sorting/counts/facets/page growth, next-page emission,
  keyboard-focusable overflow region, and narrow-layout association (DET-70, DET-71, UIC-47). The
  test template directly owning the `DetailsCardSection` declares local header/cell/loading
  `<ng-template>` references and passes ordered `columns`, `rows`, and `loadingTemplate` inputs;
  `NgTemplateOutlet` renders them. Tests prove declarative `headers`/`data-label` metadata,
  full-column loading rows, and no render-time mutation. The narrow-layout test follows the
  report-template stacked visual pattern while retaining semantic header associations; assert
  behavior and associations, not pixels.
- Webapp relationship adapter: all seven columns, optional values, type display/icon,
  classifications and propagated sources, people, quality, trail, GUID outputs, and
  loading/failed/missing behavior (DET-72). The template directly owning the `DetailsCardSection`
  declares the header/cell templates and passes ordered `columns`, `rows`, and `loadingTemplate`;
  loading placeholders span all seven columns; no placeholder data is invented.
- Webapp governance adapter: all five columns, `Gov. Quality` badge, full rule name, titlecase
  dimension, and true/false/null compliance icons (DET-73). The direct `DetailsCardSection` owner
  declares and passes ordered `columns`, `rows`, and `loadingTemplate`; its section-level loading
  placeholder spans all five columns and uses the existing paired loading label.
- Preference/facade: default, valid persisted value, corrupt/invalid fallback, write-through, and
  read-only facade exposure (SPL-18).
- Settings panel: labelled Cards/Table native `fieldset`, visible selection, `aria-pressed`, and
  immediate facade writes (SPL-18), using DD-167/DD-169 and the existing Search by pattern. No
  DD-428 clause is relied on.
- Details integration: immediate mode switching for related and governance boxes. The details
  template directly owns each target `DetailsCardSection`, declares the header/cell templates, and
  passes ordered `columns`, `rows`, and the loading template. Handlers and store requests remain
  unchanged, and out-of-scope boxes remain unchanged (DET-70..73, SPL-18).
- Localization: reuse the exact existing paired keys listed in T3/T5; the six new keys (three
  Settings keys and three details keys) have the exact English and Dutch fixture entries listed
  there and generated catalogue entries. Reuse the existing paired `search.details.loading` and
  `components.infiniteScrollContainer.loadingMore` keys for their respective loading templates. No
  untranslated placeholder entries (SPL-18 and table labels).
- Record confirmation: DD-1082 through DD-1086 and DV-222 remain **Proposed**, not Accepted, under
  the user-confirmed allocation and explicit confirmation. The old WIP identifiers are not reused,
  and no repository design record or deviation ledger body is modified by this planning revision.
  DD-428 remains unknown/possibly lost and is not invented.
- Storybook: table example compiles and its interaction test runs when the server is available
  (UIC-47), including the narrow stacked behavior and full-column loading placeholder. The story
  template directly owns the `DetailsCardSection`, declares the header/cell/loading templates, and
  passes ordered `columns`, `rows`, and `loadingTemplate`.

## Docs impact

- The 22.9 roadmap row and split-home spec-map row already exist in WIP commit `8363787d49`. T1
  updates the roadmap's DD/DV citations to DD-1082..DD-1086 and DV-222; the spec-map row needs no
  identifier change. Do not duplicate rows.
- Add or revise the final DD entries only in the increment's `design.md` under the user-confirmed
  allocation; never append to or edit the read-only `design-log.md` archive. DD-1082..DD-1086 remain
  Proposed, not Accepted.
- Move the existing WIP DV-221 row to DV-222 in `docs/architecture/conversion/deviations.md` and
  update its DD citations; leave `java-map.md` unchanged because there is no Java port.
- Update the localization fixtures only with reusable existing keys or necessary new keys that have
  both English and Dutch translations; regenerate the XLIFF catalogues with
  `node apps/aurelius-atlas-webapp/tools/generate-legacy-catalogue.mjs`.
- Update the UI library README only for the new public table API and the webapp documentation only
  if the new preference needs explanation. Follow `docs/contributor-guide/writing-style.md` and run
  the three documentation gates for touched Markdown pages.
- Do not mark any DD or ADR Accepted in the implementation plan or code tasks; only a person makes
  that decision.

## Out of scope

- Per-section presentation choices and server-backed preferences.
- New entity/table-row HTTP requests.
- Header-click sorting or replacing infinite loading with pagination.
- Changes to People, Properties, Data Quality score, Compliance Chart, Lineage, or any other details
  box.
- Apache Atlas parity scenarios, server changes, Java classes, and `java-map.md` rows.
- Editing accepted decision bodies, editing `design-log.md`, or marking proposed records Accepted
  without a person.
- Implementing source changes, editing `spec.md`/`design.md`, updating ledgers, running
  builds/tests, committing, or pushing as part of this planning revision.
