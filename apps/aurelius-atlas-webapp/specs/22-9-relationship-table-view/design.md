# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). The
[rules](../../../../docs/architecture/conversion/design-log.md#rules) of the design log apply: an
accepted entry is never edited except its status line, and a changed decision is a new entry that
supersedes the old one.

## DD-1082. The section owns the controls and the caller owns declarative column and cell templates

- **Status:** Proposed
- **Increment:** 22.9
- **Date:** 2026-12-25

**Decision.** `DetailsCardSection` owns the title, count, filters, sorting, keyword input, and
loading controls. Its new view-mode input selects either the existing projected cards or a
caller-provided table. The direct caller declares the `<ng-template>` references and supplies
ordered `columns`, `rows`, and the required table-mode `loadingTemplate` inputs.

- Each `DetailsCardSectionColumn<T>` has a stable `key`, caller-localized `label`, `headerTemplate`
  and `cellTemplate` `TemplateRef`s, and an optional `rowHeader` flag. The `label` supplies the
  narrow-screen text label.
- Each `DetailsCardSectionRow<T>` is normally `{ row: T; loading?: false }` or
  `{ row: T; loading: true }` for an unresolved relationship row. The direct caller may additionally
  supply `{ row: null; loading: true }` only for the governance section-level placeholder when
  `view.loading` is true and no rule rows are visible.
- The section renders headers through `NgTemplateOutlet` in `th scope="col"` and normal cells in
  `td`, or in `th scope="row"` when `rowHeader` is true. Normal cells receive exactly
  `{ $implicit: row, index }` with a non-null row; the header template receives no row context.
- For a loading row, the section renders one row with one `td` whose `colspan` is `columns.length`,
  renders `loadingTemplate` with `{ $implicit: row, index }` (or `{ $implicit: null, index }` for
  the governance placeholder), and does not evaluate ordinary cell templates.
- The section derives per-instance header ids and corresponding cell `headers`/`data-label`
  attributes declaratively; a loading full-width cell carries all header ids and no per-column
  `data-label`. Each section instance binds its own loading template and localized loading label.
  The shared component does not import Atlas card, relationship, people, or governance-rule models.

**Reason.** Both box types already produce filtered, sorted, and paged data. Moving those controls
into a second table would duplicate store behavior and allow the two presentations to disagree. A
declarative template API keeps the shared library independent of application models.

**Alternatives.** Reusing `SortableTable` was rejected because it owns separate sorting and
pagination behavior. Building separate table chrome in each details box was rejected because it
duplicates the existing controls. Making the shared component understand `EntityCard` or
`GovQualityRow` was rejected because it couples the library to the webapp.

**Consequences.** The shared section exposes a declarative template API while retaining its existing
controls and card projection. Webapp callers own the column descriptors, rows, and templates, and
the section must not acquire application-model imports. The choice remains subject to review before
acceptance.

## DD-1083. Relationship and governance rows keep their own column shapes

- **Status:** Proposed
- **Increment:** 22.9
- **Date:** 2026-12-25

**Decision.** Relationship rows show Name, Type, Description, Classifications, People, Quality, and
Breadcrumb. Governance rows show Name, Rule type, Description, Dimension, and Compliance. The governance
Rule type cell displays the `Gov. Quality` entity-type badge, not the stored `COLUMN` or `TABLE`
rule-type value.

**Reason.** Relationship cards already contain the requested entity information. Governance rows
contain different information. The table does not add empty placeholders for fields they do not
have. The entity-type badge matches the existing governance card.

**Alternatives.** Giving both box types the same seven columns was rejected because governance rows
lack classifications, people, quality scores, and trails. Resolving full governance entity cards was
rejected because it adds requests without changing the requested information. Showing the stored
`COLUMN`/`TABLE` value as Rule type was rejected in favor of the confirmed `Gov. Quality` badge.

**Consequences.** Each box keeps its own columns and display semantics, with no placeholder fields
or additional entity requests. Reviewers must check the relationship seven-column and governance
five-column shapes against DET-72 and DET-73 before acceptance.

## DD-1084. One browser-local preference applies immediately

- **Status:** Proposed
- **Increment:** 22.9
- **Date:** 2026-12-25

**Decision.** A `RelationshipViewModeService` owns a signal with values `cards` and `table`. It uses
`persisted()` with key `aurelius-atlas.settings.relationshipViewMode`, defaulting to `cards`.
`SettingsService` exposes a read-only signal and setter. The Settings panel writes through that
facade, and `Details` reads the same signal so an open page changes immediately.

**Reason.** The existing settings architecture requires one owner per category and one storage
writer. A signal shared by Settings and Details makes the new choice immediate without navigation or
reload. Validation falls back to Cards for missing or corrupt stored values.

**Alternatives.** Storing the choice in each details store was rejected because Settings and an open
details page must share it. Waiting for reload was rejected because the requested behavior applies
immediately. Server-backed storage was rejected because this increment follows the existing
browser-local preference contract.

**Consequences.** Settings and Details share one preference through the existing facade and
persistence seam. Missing or invalid stored values fall back to Cards, and the mode changes without
a reload or new store request. Acceptance still requires review of the owner, facade, and
persistence behavior.

## DD-1085. Table content reuses existing display helpers

- **Status:** Proposed
- **Increment:** 22.9
- **Date:** 2026-12-25

**Decision.** Webapp adapters reuse the existing type display, type icon, people rows,
classification names, propagated chips, quality mapping, and breadcrumb helpers. Name, person,
classification-source, and trail activations emit GUIDs to the existing `Details.onCardClick` or
`onSourceClick` handlers. No new HTTP request is added.

**Reason.** The table must preserve current display and navigation semantics rather than create a
second interpretation of card data. Existing components and helpers already implement those
semantics.

**Alternatives.** Copying card markup into table cells was rejected because it duplicates formatting
and navigation rules. Adding new door requests was rejected because both current stores already hold
the required data. Routing inside the presentational row components was rejected because the screen
owns navigation.

**Consequences.** Table rows retain existing formatting and navigation while remaining
presentational. The adapters emit GUIDs through existing handlers and issue no HTTP requests; tests
must prove both behaviors before acceptance.

## DD-1086. The existing sort control remains the only table sorter

- **Status:** Proposed
- **Increment:** 22.9
- **Date:** 2026-12-25

**Decision.** Table headers are not independently clickable sorters. The section's existing sort
select and direction button continue to sort rows in both presentations. Infinite loading remains
outside the table and uses the same next-page event.

**Reason.** One sort state prevents the select and clickable headers from disagreeing. Reusing the
store's current pipeline preserves Relevance, Name, score, and rule-specific sorts without new
logic.

**Alternatives.** Adding clickable table headers was rejected because it introduces a second sorting
contract. Replacing infinite loading with pagination was rejected because it changes existing
behavior and exceeds the requested presentation change.

**Consequences.** The section keeps one sorting contract in both presentations, and infinite loading
keeps its existing event. Table headers remain non-sorting; acceptance requires tests showing that
the existing controls still drive both modes.

## DD-1087. Each section's toggle is a local override of the global default

- **Status:** Proposed
- **Increment:** 22.9
- **Date:** 2026-12-27

**Decision.** `DetailsCardSection` exposes a two-way `viewMode` model input and renders Cards and
Table icon buttons in its controls. `Details` keeps a page-scoped map of per-anchor overrides. A
section without an override follows `SettingsService.relationshipViewMode`; clicking a section's
toggle stores an override, and selecting the global mode clears it.

**Reason.** A person can compare one box's cards and table without changing every box on the page.
The Settings choice stays the default, and the section's existing chrome carries the toggle.

**Alternatives.** Storing each override in localStorage was rejected because the global preference
already owns persistence and a page-scoped choice should reset with the page. Adding a separate
Settings control per section was rejected because the toggle belongs beside the box it changes.

**Consequences.** Section overrides survive until the page leaves or the person clears them by
choosing the global mode again. The global setting remains the single stored preference.
