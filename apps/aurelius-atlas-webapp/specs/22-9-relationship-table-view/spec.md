# 22.9 Relationship details offer cards and a table view

- **Status:** in review
- **Pull request:** none
- **Records:** DET-70 to DET-73, SPL-18, UIC-47 new; DD-1082 to DD-1086 proposed; DV-222 proposed.
  Relies on DET-17 to DET-22, DET-42 to DET-47, DET-69, SPL-08 to SPL-10, DD-160, DD-161, DD-841,
  DD-949, and DD-955.

Part of the [7.0 umbrella](../7-0-webapp-foundation/spec.md), whose rules WBP-01 to WBP-07 this
slice inherits.

## Scope

Entity details pages offer two presentations for each card-based box: the existing cards and a
denser table. A person chooses the presentation once in Settings. The choice applies immediately and
persists in the browser.

The increment covers relationship-seeded sections and the Governance Quality Rules box. It does not
change the People, Properties, Data Quality score, Compliance Chart, or Lineage boxes.

| Delivered                | Holds                                                                     |
| ------------------------ | ------------------------------------------------------------------------- |
| Shared section component | A Cards/Table input and a generic table-column/row template API           |
| Relationship rows        | Name, Type, Description, Classifications, People, Quality, and Breadcrumb |
| Governance rows          | Name, Rule type, Description, Dimension, and Compliance                   |
| Settings entry           | Cards/Table choice, browser-local and immediately applied                 |
| Per-section toggle       | Icon buttons switch one details section independently                     |
| Tests and stories        | Unit coverage for both presentations and a Storybook table example        |

Not in scope:

| Not delivered                      | Lands with                 | Why                                                          |
| ---------------------------------- | -------------------------- | ------------------------------------------------------------ |
| Per-section presentation choice    | Not planned                | One application-wide preference is the requested behavior    |
| Server-backed preference           | A later settings increment | The existing preference seam is browser-local                |
| New entity requests for table rows | Not planned                | Both box types already hold the data their rows need         |
| Header-click sorting in table mode | Not planned                | The existing section sort control owns sorting in both modes |
| Other details boxes                | Not planned                | They do not use the card-section content grid                |

## Semantics

Each rule has an id. TypeScript tests name the rule in their `it()` titles.

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                                                 |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| DET-70 | `DetailsCardSection` accepts a view mode of `cards` or `table`. Cards is the default. Table mode renders caller-provided rows through semantic table markup. Card mode keeps its existing projected-card behavior.                                                                                                                                                                   |
| DET-71 | Table mode keeps the section title, count/reset link, filter popover, keyword field, sort select and direction button, loading indicator, and next-page control. Filtering, sorting, counts, facet selection, and page growth use the same store data and handlers in both modes.                                                                                                    |
| DET-72 | Relationship-seeded table rows show Name, Type, Description, Classifications, People, Quality, and Breadcrumb. Name opens the related entity. Existing people, classification-source, and trail navigation stays intact. Missing optional values render an empty cell or omit their existing optional block. Loading rows and failed/missing-card behavior keep their current rules. |
| DET-73 | Governance Quality Rules table rows show Name, Rule type, Description, Dimension, and Compliance. Rule type displays the `Gov. Quality` entity-type badge. Name opens the rule. Dimension keeps its existing titlecase rule. Compliance keeps the success icon for true, warning icon for false, and no icon for no verdict.                                                         |
| SPL-18 | Settings contains a labelled Relationship view control with Cards and Table buttons. Cards is the default. The selected button is visibly selected and exposes `aria-pressed`. Choosing a mode writes through `SettingsService` and applies immediately.                                                                                                                             |
| UIC-47 | The shared table has a real `table`, `thead`, `tbody`, `th scope="col"`, row headers where appropriate, and a caption or accessible name. Wide content scrolls inside a keyboard-focusable labelled region. Narrow layouts preserve the association between cells and column headers.                                                                                                |
| DET-74 | Each relationship and governance details section has a Cards/Table toggle in its controls. The toggle shows icon buttons with accessible names, exposes the selected mode with `aria-pressed`, and changes only that section. The global Settings choice is the default for sections without an explicit choice.                                                                     |

## Aurelius origin

No Apache Atlas class or REST endpoint is ported. This is an Aurelius-native presentation feature.
It extends the existing Aurelius details card section and settings panel. No Java parity scenario or
server change is required.

## Deviations

DV-222 records the Aurelius Cards/Table preference for relationship details and its Settings entry.
Apache Atlas 2.4.0 has no corresponding behavior in the ported details surface. The stored
preference is browser-local, consistent with the existing Aurelius settings.

## Acceptance

| Check                                                                                                        | Command                                                                                                                                            |
| ------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| Shared section renders both modes with the required table semantics and unchanged controls                   | `nx test aurelius-atlas-ui -c ci`                                                                                                                  |
| Relationship and governance adapters render their specified columns and navigation                           | `nx test aurelius-atlas-webapp -c ci`                                                                                                              |
| Preference defaults, persists, rejects corrupt values, and writes through the facade                         | `nx test aurelius-atlas-webapp -c ci`                                                                                                              |
| Settings renders and operates the labelled Cards/Table control                                               | `nx test aurelius-atlas-webapp -c ci`                                                                                                              |
| Details switches immediately without changing store requests or handlers                                     | `nx test aurelius-atlas-webapp -c ci`                                                                                                              |
| UI library and webapp pass lint and purity checks                                                            | `nx lint aurelius-atlas-ui`, `nx lint aurelius-atlas-webapp`, `nx run aurelius-atlas-ui:check-purity`, `nx run aurelius-atlas-webapp:check-purity` |
| English and Dutch catalogue entries are complete                                                             | Webapp localization completeness spec and catalogue generator                                                                                      |
| Storybook compiles the table example and its interaction test passes where the Storybook server is available | `nx build-storybook aurelius-atlas-ui -c ci`, `nx test-storybook aurelius-atlas-ui`                                                                |

Before commit, the implementer must recheck the proposed identifiers against the conversion ledgers
and update the roadmap, spec map, design records, and deviation ledger. Docker/SOPS-dependent checks
must be reported separately when they cannot run.
