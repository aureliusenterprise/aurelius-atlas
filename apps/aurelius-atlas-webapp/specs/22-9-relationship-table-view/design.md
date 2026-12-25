# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). The
[rules](../../../../docs/architecture/conversion/design-log.md#rules) of the design log apply: an
accepted entry is never edited except its status line, and a changed decision is a new entry that
supersedes the old one.

## DD-1077. The section owns the controls and the caller owns row content

- **Status:** Proposed
- **Increment:** 22.9
- **Date:** 2026-12-25

**Decision.** `DetailsCardSection` owns the title, count, filters, sorting, keyword input, and
loading controls. Its new view-mode input selects either the existing projected cards or a
caller-provided table. Table columns and rows are Angular templates supplied by the caller. The
shared component does not import Atlas card, relationship, people, or governance-rule models.

**Reason.** Both box types already produce filtered, sorted, and paged data. Moving those controls
into a second table would duplicate store behavior and allow the two presentations to disagree. A
generic template API keeps the shared library independent of application models.

**Alternatives.** Reusing `SortableTable` was rejected because it owns separate sorting and
pagination behavior. Building separate table chrome in each details box was rejected because it
duplicates the existing controls. Making the shared component understand `EntityCard` or
`GovQualityRow` was rejected because it couples the library to the webapp.

**Consequences.** The shared section exposes a generic template API while retaining its existing
controls and card projection. Webapp adapters own table columns and rows, and the section must not
acquire application-model imports. The choice remains subject to review before acceptance.

## DD-1078. Relationship and governance rows keep their own column shapes

- **Status:** Proposed
- **Increment:** 22.9
- **Date:** 2026-12-25

**Decision.** Relationship rows show Name, Type, Description, Classifications, People, Quality, and
Trail. Governance rows show Name, Rule type, Description, Dimension, and Compliance. The governance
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

## DD-1079. One browser-local preference applies immediately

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

## DD-1080. Table content reuses existing display helpers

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

## DD-1081. The existing sort control remains the only table sorter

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
