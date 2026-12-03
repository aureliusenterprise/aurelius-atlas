# 7.62 History restore is consistent and calm

- **Status:** in review
- **Pull request:** [#517](https://github.com/aureliusenterprise/aurelius-atlas/pull/517)
- **Records:** DD-956, DD-957, DD-958, DD-959 (here). Revises HST-11 (7.38, as
  revised by 7.59) and HST-15 (7.40, as amended by 18.8). Adds HST-19. Relies on
  HST-01..HST-18 (7.35..7.59), EWR-15 (the single-attribute door), EWR-08 (an
  unchanged write is skipped), EDT-09 (write gating), VDR-07 (the read cache is
  dropped before a re-read) and SHL-08 (every string is catalogued).

## Scope

A person who changes an attribute by mistake can put its old value back from the
entity editor's History tab (7.38). Today that control is hard to read and hard
to predict. It is the only filled button in a quiet table, and its label "Restore"
does not say which value it writes. Worse, which lines carry it follows no rule a
person can guess: a change to `name` carries one, and a change to `description`
carries none, even though both are plain text. The 7.40 section that prints a
description change deliberately holds no control, which removed the restore from
the one attribute 7.38 built the restore for. After a successful restore, nothing
on screen changes: the trail does not re-read while the tab stays open, and the
same button can be pressed again and again, each press sending a write that
changes nothing.

This increment makes one rule decide every case, and makes the control and its
result legible:

1. A line that shows a struck-through old value offers to put that value back
   (DD-956). Removed attributes and prose attributes join the offered set.
2. A line whose old value the entity already holds offers nothing (DD-957). This
   removes the repeat press and makes a restore read as "undo the last change to
   this attribute".
3. A successful restore refreshes the trail in place and names the attribute and
   the value in the outcome line (DD-958).
4. The control becomes a quiet ghost button that names the value it writes
   (DD-959).

Not delivered here:

| Deferred                                           | Lands with | Why                                                                                                                                     |
| -------------------------------------------------- | ---------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| Restoring a relationship end                       | –          | An end write needs the picker's rules, as 7.38 deferred it. The change list reads ends (HST-18) and never writes them.                  |
| Restoring a list-valued or object-valued attribute | –          | The single-attribute door refuses both shapes (EWR-15), so no client change can offer it.                                               |
| A per-row reason for a line that offers no restore | –          | The rule of DD-956 is guessable, so silence reads correctly. A person asked for no explanations.                                        |
| Restoring several attributes at once               | –          | One row, one write (DD-822).                                                                                                            |
| A server-side no-op refusal for a restore          | –          | The client sends no such request once DD-957 lands, and the store already skips an unchanged write (EWR-08). See DD-957's Alternatives. |
| A rollback of the whole entity to an earlier state | –          | That is a different feature: it needs the entity write and its conflict rules, not the single-attribute door.                           |

## Semantics

Each rule the behaviour must obey, in plain words, with an id that tests name in
the Vitest title.

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| HST-11 | (revised; supersedes the row of 7.38 as revised by 7.59) A line of an open change list offers a restore exactly when it shows a struck-through old value that the single-attribute door can write back and that the stored entity does not already hold. The offered lines are: a `changed` attribute row, a `removed` attribute row (the write that took the value away is rolled back by writing its old value), and a `description` row in the prose section of HST-15. `changed` covers a text, number or boolean value: a list or an object row offers nothing, because the door refuses it (EWR-15). An `added` attribute row offers nothing, because it shows no old value. A relationship row offers nothing (HST-18 reads ends and never writes them). A row offers nothing when the stored old value equals the value the stored entity holds for that attribute now: the gate reads `EditorStore.view()`, never the form, so the person's unsaved edits in the Entity tab do not change which buttons appear. Two values are equal when the change list's own comparison (`sameValue`) says so, unchanged and reused, not a new one. No normalization is needed: an offered line's old value is always a text, number or boolean (`isRestorableValue` admits nothing else), and an attribute the entity does not hold reads as absent, which is never equal to one. The comparison is strict on type on purpose: `42` and `"42"` are different values, so restoring one over the other is a real change and keeps its button. `sameValue` itself must not widen, because `diffAuditStates` decides with it whether a change row exists at all, and a widening there would quietly drop audit rows. The gate applies to every offered line, table rows and prose rows alike, and it is the only reason a struck-through value carries no button. The button appears only while the person holds the entity-write privilege (EDT-09); a person who cannot write reads the same change list with no control. It is disabled while a save, delete or restore is in flight, the Save and Delete posture, and a second press while one travels sends nothing. Its accessible name names the attribute it restores. A press writes the old value through the single-attribute door (`PUT /api/atlas/v2/entity/guid/{guid}` with the attribute name and the value as a bare JSON body, EWR-15, HST-17) and nothing else: no other attribute travels, no body carries the entity, and the person's unsaved edits stay untouched. On success the outcome line names the attribute and the value (HST-19), the entity re-reads through the read door with its cache entry dropped first (VDR-07), and the stored view merges into the form the VDE-07 conflict path uses: every control the person never touched answers the restored value, and every one they did touch keeps their value. The drawer never navigates away and never closes (DD-822). On a refusal one alert says the restore failed (HST-06's shape), the drawer, the change list and the unsaved edits stay, and nothing re-reads. The client sends no request for a control it does not show. |
| HST-15 | (revised; supersedes 7.40's claim that the section holds no control) The prose section stays a reading view and gains one control per block. Each block of HST-15 carries the restore button of HST-11 under its text, when that rule offers one. The button is the same control the attributes table uses, so a description rolls back the same way a `name` does: this is the case 7.38 built the restore for. A block whose fold is closed (HST-16) still carries the button, and the button sits outside the folded run, so opening a fold never moves it. A person who cannot write entities reads the section exactly as a person who can: no block carries a control (EDT-09). Everything else about the section is unchanged: one block per changed attribute, the browser's `del` and `ins` marks with the theme wash, the fold, no request, and the section prints under the two tables.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| HST-19 | A successful restore leaves the tab current. The trail refreshes in place: the store asks the newest page again and adds the events it does not already hold, so the restore's own audit row appears at the top of the list without the person leaving the tab. Rows already open stay open, the older pages already read stay listed, and a refresh that fails holds its failure the way a failed read does (HST-06) and leaves the rows on screen alone. The outcome line names what went back, in this shape: "Owner set back to \"thijs\"". It uses the same localized attribute name the change list prints (HST-14) and fills the same status line the save and delete paths fill (LR-005).                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |

## Aurelius origin

No reference screen has a restore control, so this slice has no parity reference
(ADR 046), as 7.38 and 7.40 had it:

- Apache Atlas 2.4.0 `audit-table.component.js` lists the action, the time and the
  user only. It has no write control.
- The Aurelius 17 app (`apps/atlas/src/app/search/components/editor/`), the history
  template, shows the translated action, the user and the time. It has no write
  control.

Three shipped facts carry over instead:

- `EntityWriter.update_attribute_by_guid` (`libs/python/aurelius-atlas-core`)
  accepts a primitive or a reference of any type, `description` included. Nothing
  on the server limited a prose restore; 7.40's design decision did (DD-956).
- `EntityWriter._unchanged` skips a write that changes nothing (EWR-08), so the
  repeat presses of today each cost a request, a version check and a success
  message, and add no audit row. That is why the tab looks unchanged after the
  second press (DD-957).
- `AuditStore.open` re-reads only from the tab click (`entity-editor.component.ts`
  `showTab`), which is why the trail keeps its rows while the person watches
  (DD-958).

## Deviations

Against Apache Atlas: none. The stock dashboard offers no restore at all, and it
is not the parity reference for an Aurelius product screen (ADR 046).

Against the legacy Aurelius app: none. The legacy history template shows no change
list and no write, so this increment adds what the legacy screens never had.

Against the accepted rules of earlier increments: two, each carried by a record
here. 7.40's claim that the prose section carries no write control is superseded by
DD-956, and 7.38's "the trail re-reads on the next History visit" is superseded by
DD-958. Neither supersedes an ADR.

## Acceptance

Vitest, from the repo root: `nx test aurelius-atlas-webapp -c ci`.

- `src/app/search/editor/history/audit-details.spec.ts` — the offered set: a
  changed text, number or boolean row yes; a removed row yes; a prose row yes,
  carrying its stored old value (HST-11, HST-15); an added row, a list or object
  row, and a relationship row no. The gate: a row whose old value equals the
  stored value answers none, for a table row and a prose row alike; an old value
  of `0`, `false` or `""` still answers a restore when the stored value differs;
  and a number against its string form still answers a restore, because the
  comparison is strict on type (HST-11).
- `src/app/search/editor/history/history-tab.component.spec.ts` — a removed line
  and a description block carry `button.aurelius-editor-restore`; a line whose
  value the entity holds carries none; the button is a ghost control whose label
  names the value and whose accessible name names the attribute; a press on a
  prose block emits that block's attribute and value; the button survives an open
  and a closed fold (HST-11, HST-15, DD-959).
- `src/app/search/editor/editor.store.spec.ts` — a success drops the cache, ticks
  the write bus, re-reads, fills the outcome line with the attribute name and the
  value, and refuses a second write while one travels (HST-19, DD-822).
- `src/app/search/editor/history/audit.store.spec.ts` (new; `AuditStore` had no
  spec of its own, its paging rode the component spec) — a refresh keeps listed
  rows, prepends the events it does not hold, keeps the open rows open, keeps the
  paging cursor of the oldest listed event, and a failed refresh holds its failure
  and keeps the rows (HST-19, DD-958).
- `src/app/search/editor/entity-editor.component.spec.ts` — a restore from the
  History tab does not navigate, does not close the drawer, and leaves the trail
  showing the restore's own row (HST-19).
- `src/app/i18n-completeness.spec.ts` — the new keys are in both dictionaries and
  both catalogues, and the retired `restored` key is gone from both (SHL-08).

E2E, from the repo root: `nx e2e aurelius-atlas-webapp`. The existing restore
scenario in `apps/aurelius-atlas-webapp/e2e/test__aurelius_atlas_webapp.py`
(HST-17) keeps its `button.aurelius-editor-restore` selector: the class stays on
the control in both homes (DD-959). One new scenario proves the user interaction
this increment adds (the e2e rule: interaction, not layout): after a restore the
trail lists the restore's own row and the pressed line loses its button.

Ledger: no Java map row moves (no Java class is ported) and no `DV-NNN` row is
needed, because the deviation is against earlier Aurelius increments and not
against Atlas.
