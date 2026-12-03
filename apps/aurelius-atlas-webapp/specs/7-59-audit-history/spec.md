# 7.59 The History tab keeps its promises: Restore works, edges show, prose unfolds

- **Status:** in progress
- **Pull request:** [#515](https://github.com/aureliusenterprise/aurelius-atlas/pull/515)
- **Records:** DD-950, DD-951, DD-952 (here). New rule ids HST-17 and HST-18.
  Cites HST-11 (the single-attribute Restore) and HST-15 (the prose diff), plus
  EWR-15 (the single-attribute door the Restore rides). Amends AUD-03 in place
  (3.5a's spec) and adds DV-209 to the deviations ledger.

## Scope

Three reports came back from the entity editor's History tab, the trail of
changes an entity carries (7.35..7.40). Each names a promise the tab makes and
breaks.

1. The Restore button on a changed line errors every time. The tab writes one
   attribute back through `PUT /api/atlas/v2/entity/guid/{guid}?name=…` with the
   stored old value as the body (`editor.store.ts` `restore`, EWR-15). For a text
   value the write is refused. The cause is on the client: Angular's `HttpClient`
   sends a string body as raw text with `Content-Type: text/plain`, and the
   server reads the body bytes as JSON (`bodies.py` `json_body`). An unquoted
   `the old text` is not JSON, so the door answers `BAD_REQUEST`. A number or a
   boolean restores fine because those serialize to valid JSON.
2. Adding a data domain after the fact does not appear in the trail. The server
   stores the audit body as a read that drops relationship attributes (Java's
   default, `AtlasEntityChangeNotifier`), so no stored body ever named an end, and
   the change list's relationship rows had no input at all (DD-951, DV-209).
3. A changed description reads "6 words left out" instead of the text. The prose
   diff folds any kept run longer than seven words down to five words per end
   (`description-diff.ts` `KEEP_WORDS`), so a person comparing two descriptions
   sees a count, not the words. This is HST-16's fold.

It does **not** deliver: the editor drawer's width or field order (7.61), the
classification-definition manager (its own increment once scoped), or any change
to how a verdict is judged.

## Semantics

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                                        |
| ------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| HST-17 | A Restore press writes the stored old value back for a text, number, or boolean attribute and succeeds. The client sends the value as a JSON value (a quoted string stays a quoted string), so the door reads it as JSON (EWR-15). On success the outcome line reads "Entity restored" and the drawer keeps its other edits; on refusal it alerts once and changes nothing. |
| HST-18 | A write that adds or removes a relationship end names that end on the row's change list, a single-valued end (a data domain, a parent) the same way a multi-valued one does. The end reaches the row because the stored audit body names it (AUD-03 as amended here, DV-209): the write path no longer reads the ends away before storing the state.                        |
| HST-11 | (revised) A Restore press on a changed line whose stored old value the door cannot take (a list or an object) still offers no button, unchanged.                                                                                                                                                                                                                            |
| HST-16 | (revised) A folded prose run prints as one ellipsis and names its hidden word count to a screen reader; pressing the control reveals the run whole and pressing it again folds it back, so the text is hidden, never gone. The fold threshold is unchanged — a kept run of eight words folds and a run of five prints whole, unchanged.                                     |

## Java origin

Apache Atlas 2.4.0 has no Aurelius History tab. The trail, the change list, and
the Restore ride the Aurelius audit read (AUD-01..AUD-06) and the Atlas single-
attribute door (`EntityREST.partialUpdateEntityAttrByGuid`, ported as EWR-15 and
already specced). HST-11 and HST-16's fold are Aurelius chrome. The door's answer
is unchanged here; only the client's request bytes change. HST-18 changes what the
audit listener stores, inside the classes `java-map.md` already maps (3.5a's
notifier and listener), so that record gains no row; the difference from Java's
body is DV-209.

## Deviations

DV-209: the stored audit body keeps the relationship ends, where Java's default read
drops them. Java's audit UI never diffs two bodies; Aurelius's change list does, and it
needs the ends to name them. HST-17 fixes the client's request shape to match the door
Atlas already defines, which is no deviation.

## Acceptance

- `apps/aurelius-atlas-webapp/src/app/search/editor/editor.store.spec.ts` — a
  restore of a string value sends a body the server reads as JSON (HST-17). The
  unit harness must assert the serialized body, not only the URL, because
  `HttpTestingController` does not reject the old unquoted-string bug on its own.
- a webapp e2e scenario (`tests/`): open an entity's History, change a
  description, press Restore on the changed line, and make sure that no error
  alert appears and the re-read shows the old text (HST-17, level 2).
- the History change-list spec — a seeded write that adds one `dataDomain` end
  names that end on the row (HST-18).
- `libs/python/aurelius-atlas-core/tests/test__entity_audit.py` — a write that adds
  a single end stores it in the audit body (HST-18, AUD-03 as amended), and the
  create/update pins say the body names relationship attributes (DV-209).
- the prose-diff spec — a folded run carries the words it hides, and a five-word
  run prints with no fold (HST-16 revised); the History tab's fold control reveals
  the run whole and folds it back (HST-16 revised).
- Run: `nx test aurelius-atlas-webapp -c ci` and `nx e2e aurelius-atlas-webapp`
  for the level-2 restore scenario.
