# 7.59 The History tab keeps its promises: Restore works, edges show, prose unfolds

- **Status:** planned
- **Pull request:** –
- **Records:** DD-950, DD-951, DD-952 (here). New rule ids HST-17 and HST-18.
  Cites HST-11 (the single-attribute Restore) and HST-15 (the prose diff), plus
  EWR-15 (the single-attribute door the Restore rides).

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
2. Adding a data domain after the fact does not appear in the trail. A single
   relationship end that a write adds reads as an attribute change with no line
   claimed, so the change list stays silent about it while a description edit
   shows.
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
| HST-18 | A write that adds or removes a single relationship end (a data domain, a parent) names that end on the row's change list, the way a multi-valued end does. The change is not lost because it landed on a single-valued attribute rather than a list.                                                                                                                        |
| HST-11 | (revised) A Restore press on a changed line whose stored old value the door cannot take (a list or an object) still offers no button, unchanged.                                                                                                                                                                                                                            |
| HST-16 | (revised) A folded prose run prints its hidden word count and a control that reveals the whole run, so the text is hidden, never gone. The fold threshold is raised so a short edit prints whole.                                                                                                                                                                           |

## Java origin

Apache Atlas 2.4.0 has no Aurelius History tab. The trail, the change list, and
the Restore ride the Aurelius audit read (AUD-01..AUD-06) and the Atlas single-
attribute door (`EntityREST.partialUpdateEntityAttrByGuid`, ported as EWR-15 and
already specced). HST-11 and DET-38's fold are Aurelius chrome. The door's answer
is unchanged here; only the client's request bytes change, so `java-map.md` gains
no row.

## Deviations

None from Apache Atlas. HST-17 fixes the client's request shape to match the door
Atlas already defines.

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
- the prose-diff spec — a kept run of eight words is revealed whole by the fold's
  control, and a five-word run prints with no fold (DET-38 revised).
- Run: `nx test aurelius-atlas-webapp -c ci` and `nx e2e aurelius-atlas-webapp`
  for the level-2 restore scenario.
