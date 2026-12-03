# Plan: 7.62 History restore is consistent and calm

Spec: [spec.md](./spec.md) · Design: [design.md](./design.md) · Status: draft

## Overview

Make one rule offer restores for table values and prose values. Compare each old value with the stored
entity, refresh the trail after a successful write, and name the restored attribute and value.
Keep the drawer, open rows, older pages, and unsaved edits intact.

Seven steps form four groups: restore rules, trail and outcome, controls and localization, and
interaction proof and documentation. Each step includes its tests and leaves the existing suite green.
The comparison contract (Q1 below) is resolved, so no step is blocked.

## Assumptions

- Run all commands from the repository root. Prefix Nx commands with `npx` to use the workspace version.
- Keep state in the existing signal stores. Keep writes in `EditorStore` and orchestration in `EntityEditor`.
- Use Vitest and colocated `.spec.ts` files. Name new cases with `it("HST-11: ...")` and the relevant rule id.
- Keep `AtlasEntitiesService.partialUpdateAttribute(guid, value, name)` and its JSON serialization unchanged.
- The stored view contains `qualifiedName` at its top level.
  Use `entityFromView(view).attributes` to include it.
- Treat DD-956 through DD-959 as the supplied design, all currently `Proposed`. Do not mark them accepted.
- Preserve existing unrelated changes, including the conversion roadmap and the supplied increment files.
- This planning change creates only this file. The tasks below describe later implementation work.

## Open questions

### Q1: Which comparison contract governs HST-11? — Resolved by the spec

The plan raised this because the spec asked for two things that did not fit
together: reuse `sameValue` unchanged, and treat `42` as `"42"`. A read-only probe
confirmed the helper returns false for `42` against `"42"`, `null` against `""`,
and `[]` against `{}`.

The spec now answers it (HST-11, DD-957): `sameValue` is reused **unchanged** and
gets **no** normalization. It stays strict on type, so `42` and `"42"` are
different values and a restore between them is a real change that keeps its
button. No blank-shape rule is needed either, because `restoreOf` only ever offers
a line whose `storedFrom` passed `isRestorableValue`, so an offered old value is
always a text, number or boolean and never `null` or absent.

`sameValue` must not widen: `diffAuditStates` decides with it whether a change row
exists at all, and a widening there would silently drop audit rows. T2 therefore
implements the gate with the existing helper and adds no coercion.

## Decisions

- ADR 046 still holds. This feature changes no REST contract and ports no Java class.
- ADR 051 still holds. The increment remains one specified change with tests and recorded decisions.
- ADR 053 still governs the webapp pattern: standalone components, signals, built-in localization, and Vitest.
- ADR 056 still holds. Executed tests prove behavior. The trace command remains a local review aid.
- DD-549 still holds. Reuse the persistent native `output` for LR-005 without a second live region.
- DD-802 and DD-803 still hold. Success comes from the write path, never alert text or translated text.
- DD-822 still governs the single-attribute write, cache eviction, write tick, and merge of unsaved edits.
  DD-958 replaces only its next-History-visit refresh posture.
- DD-825 still governs prose placement, word marks, and request-free rendering.
  DD-956 replaces the earlier HST-15 exclusion of restore controls.
- DD-950 and DD-952 still hold. Keep quoted JSON string bodies and the existing fold behavior.
- DD-956 governs the offered rows. DD-957 governs the stored-value comparison with
  `sameValue` reused unchanged.
- DD-958 governs the refresh and named outcome. DD-959 governs the two homes and ghost control.
- DD-223 still holds. No test restarts a shared `infra/*` service.
- New records to write: none. These implementation details fit DD-956 through DD-959.
  Litmus answer: no, their Angular state, paging, and rendering mechanics do not survive a technology replacement.
- Architecture records awaiting confirmation: none. No accepted record body needs an edit or a superseding ADR.

## Tasks

### Group A: Restore rules

### T1: Carry raw old values through the differ

- Files: `src/app/search/editor/history/audit-details.ts` and its `audit-details.spec.ts`.
  All task paths without a repository prefix are relative to `apps/aurelius-atlas-webapp/`.
- Do: Add `storedFrom?: unknown` to `AuditProseChange`.
  Populate it from `before` in `diffAuditStates` for changed and removed prose attributes.
  Omit it for an added prose attribute. Never manufacture an old value from the displayed `from` string.
- Do: Populate the existing `AuditAttributeChange.storedFrom` on removed rows as well as changed rows.
  Update the field description, which currently claims that only changed rows carry it.
  Leave `isRestorableValue(value: unknown): value is string | number | boolean` unchanged.
- Do: Keep the signatures of `diffAuditStates` and `auditTrailChanges` unchanged.
  Keep relationship references in the relationships section and keep prose out of the attributes table.
- Tests in this step: Update exact objects in the changed/added/removed differ test and removed-name test.
  Update the two exact prose-object expectations for cleared and reworded descriptions.
  Add changed, removed, and added prose cases that distinguish raw values from display text.
  Prove `auditTrailChanges` carries the raw prose value from the stored bodies without another read.
- Existing breakpoints: Every exact removed-row or prose-object expectation must include the new metadata
  where applicable. Do not change the restore eligibility tests yet.
- Acceptance: HST-11 and HST-15 have raw old values available in both homes.
  HST-10, HST-12, HST-13, and HST-18 retain their current partitioning and display behavior.
- Verify: Run `npx nx test aurelius-atlas-webapp -c ci` and `npx nx lint aurelius-atlas-webapp`.
  The former is the Level 1 acceptance command and is offline-safe for this project's current target.
  Lint is Level 0. Use the same commands after each later TypeScript step.

### T2: Apply one stored-value rule at every caller

- Files: `src/app/search/editor/history/audit-details.ts`, `audit-details.spec.ts`,
  `history-tab.component.ts`, `history-tab.component.spec.ts`,
  and `src/app/search/editor/entity-editor.component.ts`.
- Changed public signature:

    ```typescript
    export function restoreOf(
        change: AuditAttributeChange | AuditProseChange,
        currentValues: Readonly<Record<string, unknown>>,
    ): AuditRestore | null;
    ```

- Do: Accept changed and removed attribute rows with a primitive `storedFrom`.
  Accept prose changes that carry a real old value and show removed text.
  Reject added rows, prose additions without old text, missing values, lists, objects, and relationship ends.
  Do not use truthiness to reject `0` or `false`.
- Do: Compare `storedFrom` with `currentValues[change.name]` inside `restoreOf`, using the shared comparison.
  The private `sameValue` is already in this module and remains callable without an export.
  Exporting it is unnecessary when the gate stays here. Keep its JSON fallback and its
  strictness on type: do not coerce a number against a string.
- Do: Replace HistoryTab's direct function alias with a wrapper over the stored `EditorStore.view()`.
  Use the existing `entityFromView` helper for the attribute map, including `qualifiedName`.
  Offer nothing while the view is null. Never read the form model or unsaved field values.
- Do: Widen `HistoryTab.restore` to `output<AuditAttributeChange | AuditProseChange>()`.
  Widen `restoreBusy`, `restoreLabel`, and `EntityEditor.restoreAttribute` to the same change union.
  Re-run `restoreOf` against the stored view in the handler before calling `state.restore`.
  Keep `restoreShown`, `restoreDisabled`, and `EditorStore.restore` as the existing privilege and write guards.
- Tests in this step: Supply the required current-values argument to every direct `restoreOf` test.
  Replace the assertion that a removed row never restores. Keep added/list/object/reference exclusions.
  Add table and prose equality cases, numeric and boolean old values, and the strict
  type cases from Q1's resolution (`42` against `"42"` keeps its button).
  Test `isRestorableValue` directly for its supported primitives and refused shapes.
- Tests in this step: Add HistoryTab cases for a stored match and null view.
  Edit the Entity form without changing the stored view and prove that the offered set stays unchanged.
  Include `qualifiedName`, whose stored value is not inside `view.attributes`.
  Keep the existing no-write-privilege cases and add save/delete/restore busy cases.
- Existing breakpoints: All one-argument `restoreOf` calls break at compilation and must change together.
  The current template still renders controls only for changed table rows until T5.
  Do not change the removed-row component expectation before its markup changes in T5.
- Acceptance: HST-11 and DD-957 use one rule and the stored entity, never the form.
  No hidden control sends a request. HST-17 retains the same single-attribute JSON write.
- Verify: Run the T1 test and lint commands. Include the strict-type case (`42` against `"42"`) in this run.

### Group B: Trail and outcome

### T3: Add a non-destructive refresh to AuditStore

- Files: `src/app/search/editor/history/audit.store.ts` and new `audit.store.spec.ts` beside it.
  The store currently has no dedicated spec. Keep existing component paging tests in place.
- New public signature: `AuditStore.refresh(): void`.
  Keep `open(guid: string): void` and `loadMore(): void` unchanged.
- Do: Fetch the newest page with `{ count: 100 }` and no `startKey`, `offset`, or `sortBy`.
  Never implement refresh by calling `open()`. Never clear `audits` or `auditsOpen` at refresh start.
- Do: Extend the private `read` flow to distinguish refresh from initial/older-page reads.
  Deduplicate by `eventKey`, prepend unseen events in server order, and keep existing rows in their order.
  Preserve `auditsOpen` and the `auditsAllLoaded` value established by the oldest loaded page.
  A short newest page is not evidence that the older-page cursor changed.
- Do: Keep `loadMore` deriving its inclusive cursor from `audits().at(-1)?.eventKey`.
  Preserve its missing-key stop and failed-first-page retry behavior.
  Preserve the clearing behavior of `open()` for actual History visits.
- Do: Reuse `auditsLoading`, subscription cleanup, and the existing failure shape.
  A failed refresh appends `AUDIT_RETRIEVE_LINE` to `failures` and leaves listed data intact.
  Keep `handled()` as the relay acknowledgement. Do not add a second alert path.
- Do: Serialize reads. If paging is in flight, coalesce a refresh request and run it after that read settles.
  Do not lose the successful restore's refresh behind the existing pending-read guard.
  Keep a deferred refresh scoped to the current trail and discard it on teardown.
- Tests in this step: Use `provideScreenTest`, `HttpTestingController`, and the existing
  `AUDIT_URL`, `auditPage`, and `auditPageRequest` fixtures from `editor-testing.ts`.
  Cover refresh before open, overlapping events, repeated refresh, and an empty newest response.
- Tests in this step: Load two pages, open multiple rows, refresh, then request another older page.
  Assert deduplication, newest-first prepending, retained older rows, unchanged open keys, and the oldest cursor.
  Exercise both true and false `auditsAllLoaded` states and a short refresh response.
  Cover refresh failure, loading reset, failure acknowledgement, queued refresh during paging, and teardown.
- Existing breakpoints: None in callers yet. Do not change `open()` or the established HST-03/HST-08 tests.
- Acceptance: HST-19 and DD-958 preserve loaded depth and open rows on success and failure.
  HST-06, HST-08, and AUD-08 retain their failure and paging contracts.
- Verify: Run the T1 test and lint commands. Include the new store spec in the same project run.

### T4: Publish the restore result and update the open trail

- Files: `src/app/search/editor/editor.store.ts`, `editor.store.spec.ts`,
  `entity-editor.component.ts`, `entity-editor.component.html`, `entity-editor.component.spec.ts`,
  `history/history-tab.component.spec.ts`, `src/app/i18n-completeness.spec.ts`,
  `tests/fixtures/en-US.json`, `tests/fixtures/nl-NL.json`, both `src/locale/messages*.xlf` catalogues,
  and `e2e/test__aurelius_atlas_webapp.py` for its existing outcome assertion.
- Public additions: `readonly restored = signal<AuditRestore | null>(null)` and `restoredHandled(): void`
  on `EditorStore`. The acknowledgement clears that event only.
  Keep `restore(guid: string, name: string, value: string | number | boolean): void` unchanged.
  Keep `readonly reloaded = signal<ConflictEvent | null>(null)` and `restoreHandled()` unchanged.
- Do: Emit the `{ name, value }` completion only after a successful PUT.
  Keep cache eviction before `EntityWritten.notify(guid, "saved")`, followed by the stored-view re-read.
  Publish completion from the write result, not from an alert or a successful re-read.
  This lets the trail refresh even when the subsequent view read fails.
- Do: Keep `restoring` set until the stored-view re-read settles.
  Otherwise a stale `view()` can expose the same button between PUT success and the re-read.
  Clear it on PUT refusal and on either re-read result. Keep the existing second-write guard.
- Do: Consume the completion in the shell's outcome handling and call `trail.refresh()` once per completion.
  Coordinate it with the existing write-sequence effect so the generic saved tick cannot overwrite the result.
  Keep `showTab()` and its `open()` call for real tab visits, not for successful restores.
- Do: Keep the `reloaded` effect responsible for `valuesAfterConflict` and `picksAfterConflict`.
  Remove its assignment of the generic restore line. Preserve edits and acknowledge each held event once.
- Changed string helper: Replace the constant `auditRestoredLine` with
  `auditRestoredLine(restore: AuditRestore): string` on `EntityEditor`.
  Use `fieldLabel(restore.name, this.labels)` and `String(restore.value)` as named placeholders.
- Localization: Replace `search.components.editor.history.restored` with
  `search.components.editor.history.restoredValue` in both dictionaries.
  English: `{{name}} set back to "{{value}}"`.
  Dutch: `{{name}} teruggezet naar "{{value}}"`.
  Reference it with `@@search.components.editor.history.restoredValue` and placeholders `name` and `value`.
- Do: Regenerate both catalogues with
  `node apps/aurelius-atlas-webapp/tools/generate-legacy-catalogue.mjs`.
  Never hand-edit XLIFF and never replace the bridge with template-only extraction.
- Do: Keep `<output class="is-sr-only aurelius-editor-outcome">` mounted above both panes.
  Update its ownership comment for the named restore outcome. Add no toast, dialog, or second status region.
- Tests in this step: Extend the store success tests with the exact completion payload and acknowledgement.
  Keep eviction/tick/re-read ordering and quoted JSON assertions. Test numeric and boolean payloads.
  Prove that a refusal publishes no completion, no tick, and no refresh request.
  Prove that a failed view re-read still publishes completion and retains the existing retrieval failure.
- Tests in this step: Add shell tests that read the existing output node and see `Owner set back to "thijs"`.
  Prove that the saved tick cannot replace that line and that a completion triggers one refresh.
  Assert no navigation, no drawer close, and unchanged unsaved edits.
  Keep the WFE-01/WFE-02 save/delete success and refusal tests unchanged in meaning.
- Tests in this step: Add explicit completeness assertions for the new key and its placeholders in both languages.
  Assert that `restored` is absent from both dictionaries and both catalogues.
  Update the existing HST-17 e2e outcome to `Name set back to "<seeded name>"`.
  Remove its outdated explanation that prose never restores, without changing its selector.
- Existing breakpoints: The store test currently expects `restoring()` to clear immediately after the PUT.
  Move that expectation after the view re-read. Update the old `Entity restored` component/e2e assertions.
  Every successful restore component test must flush the new `AUDIT_URL` request as well as the view request.
  Use responses consistent with the restored value. Do not leave pending HTTP requests in those tests.
- Acceptance: HST-11, HST-19, VDR-07, LR-005, WFE-01/WFE-02, and SHL-08 hold together.
  A failed refresh keeps the successful write outcome and relays the audit retrieval failure separately.
- Verify: Run the T1 test and lint commands, then `npx nx build aurelius-atlas-webapp` for both locales.
  The build also compiles TypeScript, templates, and translated placeholders.
  Run `npx nx e2e aurelius-atlas-webapp` at Level 2 for the changed existing scenario.

### Group C: Controls and localization

### T5: Render the ghost control in both homes

- Files: `src/app/search/editor/history/history-tab.component.ts`, `history-tab.component.html`,
  `history-tab.component.scss`, `history-tab.component.spec.ts`, `src/app/i18n-completeness.spec.ts`,
  both `tests/fixtures/{en-US,nl-NL}.json` dictionaries, and both `src/locale/messages*.xlf` catalogues.
- Do: Move the table restore condition outside the `row.kind === "changed"` branch.
  Keep the button in the Value cell, after the displayed value, so removed rows gain the same control.
  Added rows and relationship rows still gain none.
- Do: Add the control below each prose block's text, outside the `proseParts` loop and any folded run.
  Use the same eligibility, privilege, busy, disabled, accessible-name, and output behavior in both homes.
  A prose click emits its own raw change and writes the full `storedFrom`, not a removed word fragment.
- Do: Use `button is-small is-ghost` plus `aurelius-editor-restore` in both homes.
  Import `faUndo` from the existing FontAwesome package and expose it in HistoryTab.
  Render its icon as decorative and keep the label visible. Add no icon dependency or shared control component.
- Changed string helper: Replace the constant `auditRestoreLine` with
  `auditRestoreLine(change: AuditAttributeChange | AuditProseChange): string`.
  Use `String(change.storedFrom)` for the value label, never a truthiness fallback.
  Keep `restoreLabel(change: AuditAttributeChange | AuditProseChange): string` for the accessible name.
- Localization: Change `search.components.editor.history.restore` to `Restore "{{value}}"` and
  `Herstel "{{value}}"`. Change `restoreAria` to `Restore {{name}} to "{{value}}"` and
  `Herstel {{name}} naar "{{value}}"`. Keep the attribute's localized label in `name`.
  Keep the matching `@@` ids and named `$localize` placeholders in TypeScript.
  Regenerate both catalogues with the T4 generator command in this same step.
- Do: Add only the local `.aurelius-editor-restore` wrapping rule needed for long labels.
  Allow normal wrapping and constrain the control to its parent width.
  Reuse `.aurelius-editor-audit-value` wrapping and keep the prose marks and fold styling unchanged.
- Tests in this step: Assert ghost classes, undo icon, visible value label, and attribute-bearing aria-label.
  Test a removed value and a prose change through `button.aurelius-editor-restore`.
  Spy on HistoryTab's `restore.emit` for a prose press and assert its raw `storedFrom` payload.
  Assert the resulting single-attribute PUT carries the full old string as quoted JSON.
- Tests in this step: Test a prose button with its fold closed, open, and closed again.
  Assert it is outside the fold control and remains present without extra reads.
  Retain no-write-privilege coverage in both homes and busy/disabled behavior for the prose control.
  Prove an added prose block has no control and a stored matching description has none.
- Existing breakpoints: Replace the component test that groups removed rows with lists and ends as ineligible.
  Expect only the removed primitive to restore. Change the bare `Restore` and `Restore Name` assertions.
  Scope HST-16 text assertions to `.aurelius-editor-audit-prose-text`, not the whole block.
  The new label includes the full old text and otherwise makes folded words appear in block-level text queries.
  Extend completeness tests for the value placeholders in `restore` and `restoreAria` in both catalogues.
- Acceptance: HST-11, HST-15, HST-16, EDT-09, DD-959, and SHL-08 pass in both homes.
  Opening or folding prose sends no request. Only an explicit restore press writes.
- Verify: Run the T1 test and lint commands, then `npx nx build aurelius-atlas-webapp` for both locales.
  Test markup and interaction in Vitest. Do not add computed-style or bounding-box e2e assertions.

### Group D: Interaction proof and documentation

### T6: Prove the trail changes without leaving History

- Files: `src/app/search/editor/entity-editor.component.spec.ts`,
  `src/app/search/editor/history/history-tab.component.spec.ts`,
  `src/app/search/editor/editor-testing.ts` only for helpers reused by these specs,
  and `e2e/test__aurelius_atlas_webapp.py`.
- Do: Add the HST-19 integration test to the main editor spec, as the spec's Acceptance section requires.
  Reuse `setup`, `arrive`, `openHistoryTab`, and the existing audit HTTP fixtures.
  Keep store behavior tests in their owner files rather than duplicating their full matrices here.
- Tests in this step: Open an update's change list, retain its event key, and press its restore control.
  Flush the PUT, view re-read, and refreshed trail with the restore's actual stored-body shape.
  Assert that the newest restore row appears, the original row stays open, and its control disappears.
  Open the new row and prove that it offers the inverse value through the same gate.
  Assert the History tab stays selected, the drawer stays active, and the router receives no navigation.
- Tests in this step: Cover both orders of the view and audit responses.
  Cover a refresh failure after a successful restore and preserve the open rows and named success outcome.
  Keep the existing unsaved-edit merge regression and prove that a later ordinary save/delete outcome still works.
- E2E: Add one HST-19 scenario beside
  `test__the_editor_restores_a_changed_attribute_from_history`.
  Reuse `_seed_entities`, `_open_editor_from_details`, authenticated API writes, and `_delete_entity` in `finally`.
  Use run-unique names and the existing fixture-based browser sessions.
- E2E: Record the original row by its unique old/new values before pressing.
  After refresh, find that same row by content rather than its old `nth(0)` position.
  Prove that the trail now includes the restore's own row and the original row has no restore button.
  Keep the History tab open throughout. Preserve the existing HST-17 request-bytes regression.
- E2E: Keep `button.aurelius-editor-restore` as the selector.
  Do not restart shared services, add layout assertions, or use a tab switch to force the refresh.
- Acceptance: HST-19 proves the new user interaction against the real server.
  HST-11/HST-17 continue to prove one attribute, the same request body, no alert, and no drawer navigation.
- Verify: Run `npx nx test aurelius-atlas-webapp -c ci` and `npx nx lint aurelius-atlas-webapp`.
  Run `npx nx e2e aurelius-atlas-webapp` at Level 2 across its configured Chromium, Firefox, and WebKit browsers.

### T7: Record the delivered behavior and run acceptance

- Files: `apps/aurelius-atlas-webapp/README.md` and `docs/architecture/conversion/index.md`.
  Update only the feature description and the 7.62 roadmap entry after the implementation passes its gates.
- Do: Describe primitive and prose restores, the stored-value gate, and the retained-depth refresh.
  Link to this increment instead of copying its rule table into project documentation.
  Retain the supplied design records and their statuses. Do not append to the design-log archive.
- Ledger: Review `java-map.md` and `deviations.md`, but leave both unchanged.
  The increment ports no Java class and needs no new `DV-NNN` row, as its Acceptance section states.
  Do not add ledger churn solely to satisfy the general conversion checklist.
- Tests in this step: No new behavior tests. Make sure that every row in the Tests section below passes.
  Review the final change for the two selector homes and the retired generic translation key.
- Acceptance: The roadmap and README describe only delivered behavior.
  No source, test, spec, design, server, or infrastructure change falls outside the increment's scope.
- Verify: Run the commands in the verification section below and the repository's commit checks.
  Report setup failures separately from behavior failures. Do not claim full acceptance from an offline subset.

## Tests

- HST-11, DD-956: `audit-details.spec.ts`, T1/T2.
  Cover raw primitives, changed/removed/prose eligibility, and exclusions.
- HST-11, DD-957: `audit-details.spec.ts`, T2.
  Cover the shared comparison, table/prose matches, and the Q1 resolution.
- HST-11, EDT-09: `history-tab.component.spec.ts`, T2/T5.
  Cover the stored view, unsaved edits, privilege, and busy guards.
- HST-15/HST-16: `history-tab.component.spec.ts`, T5.
  Cover prose emission, request-free rendering, and both fold states.
- HST-17, EWR-15: `editor.store.spec.ts`, T4.
  Cover one attribute, quoted JSON text, and numeric/boolean values.
- HST-19, DD-958: New `history/audit.store.spec.ts`, T3.
  Cover merging, open rows, retained depth, the oldest cursor, and failures.
- HST-19, VDR-07: `editor.store.spec.ts`, T4.
  Cover eviction/tick/read order, result metadata, and refusal of a duplicate write.
- HST-19, LR-005, WFE-01/WFE-02: `entity-editor.component.spec.ts`, T4/T6.
  Cover the named output and preserved save/delete outcomes.
- HST-19: `entity-editor.component.spec.ts`, T6.
  Cover the restore row, disappearance of the original button, and absence of navigation.
- SHL-08: `i18n-completeness.spec.ts`, T4/T5.
  Cover both dictionaries and catalogues, named placeholders, and removal of the retired key.
- HST-17/HST-19: Existing e2e file, T4/T6.
  Cover the live restore and trail update without leaving History.

### Verification commands

Run the relevant checks after each step. Never run the test target without `-c ci`.
The project graph confirms that its test target depends on `check-purity`, not `decrypt`.
Use the repository's Level 1 label for acceptance reporting. This project's unit run is also offline-safe.

```bash
npx nx lint aurelius-atlas-webapp
npx nx test aurelius-atlas-webapp -c ci
npx nx build aurelius-atlas-webapp
uv run aurelius-atlas-trace check
npx nx e2e aurelius-atlas-webapp
```

`nx typecheck aurelius-atlas-webapp` is named in the requested workflow examples but is not a runnable target.
Read-only discovery with `npx nx show project aurelius-atlas-webapp --json` confirms its absence.
Do not invent it or add project configuration for this increment.
Use the existing test compilation and Angular build for TypeScript and template checks.
The trace command reports review gaps and does not replace executed tests (ADR 056).

The e2e command is Level 2 and needs Docker, registry access, and registered SOPS keys.
Its target builds the images and starts dependencies. The scenario itself never cycles shared infrastructure.
CI still requires commit checks, unit tests, and e2e. No verification level replaces that gate.

For Markdown changes, run the three documented gates in order.
Add this plan to the file arguments if its text changes during implementation.

```bash
npx prettier --check "docs/**/*.md" mkdocs.yaml
uv run zensical build --strict
uv run pre-commit run markdownlint --files apps/aurelius-atlas-webapp/README.md docs/architecture/conversion/index.md
```

### Highest risk

T4 is the riskiest step because write completion, entity re-read, audit refresh, and Angular effects run separately.
A generic saved tick must not overwrite the named result. A failed view read must not suppress the trail refresh.
A delayed view must not allow a second write through a stale gate. Test response order and failure paths explicitly.
T3 must also preserve the oldest cursor and `auditsAllLoaded`, rather than treating a refresh as a new first page.

## Docs impact

The README and roadmap gain the delivered behavior in T7.
The existing spec and DD-956 through DD-959 remain the source of the rules.
No new architecture record, Java map entry, deviation entry, or navigation page is required.
The comparison contract (Q1) is resolved in the spec, so no step waits on a human answer.

## Out of scope

- Python server changes, including `EntityWriter.update_attribute_by_guid` and its no-op behavior.
- Relationship restores, list/object restores, whole-entity rollback, and multi-attribute writes.
- Changes to the Atlas client or HST-17 JSON serialization.
- Per-row explanations, disabled-reason tooltips, polling, optimistic audit rows, or a second outcome surface.
- Replacement of the prose differ, its folds, the shared table, or the editor's conflict merge.
- New dependencies, shared control abstractions, typecheck targets, and infrastructure restarts.
- Edits to any accepted decision body or to the design-log archive.
