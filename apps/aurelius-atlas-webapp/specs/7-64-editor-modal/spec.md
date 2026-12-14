# 7.64 The entity editor moves from the drawer to a modal

- **Status:** in review
- **Pull request:** #541
- **Records:** DD-985 (the modal's `backdropDismiss` input, UIC-45), DD-986 (the
  modal's subhead and footer slots and its `size` input, UIC-46), DD-987 (the
  editor's shell becomes the ui-lib modal, amending DD-322's supporting reason).
  DD-995 (UIC-46, amended in place by 7.65: the `wide` card grows with the
  screen; amended again in place by 7.69, DD-1027: the growth is three quarters
  of the viewport). DD-996 (the editor leaves the shared `drawer` outlet for its own
  `editor` outlet, revisiting the alternative DD-987 refused). Relies on
  EDT-01..EDT-19 (7.7a..7.19), DD-322 (the routed panel in the
  `drawer` aux outlet, and the editor owning its read), UIC-40/DD-543 (the modal
  is a native `<dialog>`), UIC-43/DD-712 (the drawer's `size`), DD-180 (the
  drawer's subhead slot), UIC-25 (the drawer's foot slot), and HST-07 (the commit
  foot belongs to the Entity pane).

## Scope

The team asked for the editor to open in a modal window instead of the side
drawer, and for a click on the dim background to keep it open, so a stray click
cannot throw away unsaved work. This increment moves the one routed editor
panel into the ui-lib modal and gives that modal the three things the drawer
carried that the editor needs.

- the shell: the editor's aux-outlet route now renders
  `aurelius-atlas-ui-modal` in card anatomy (a title head, a scrolling body, a
  fixed foot) instead of `aurelius-atlas-ui-drawer`. The route's `outlets`
  navigation and the editor's own state are unchanged (DD-322 stays). The route
  left the shared `drawer` outlet for its own `editor` outlet, so the URL reads
  `(editor:edit/<guid>)` and `(editor:create)` (DD-996).
- the backdrop: dismissal is the head's X or Escape only. A click on the dim
  background keeps the card and its unsaved edits (UIC-45, DD-985).
- the width: the card is as wide as the drawer's wide panel was, so the form
  does not reflow on the move (UIC-46, DD-986).
- the two slots: the Entity/History tab pair rides the modal's new subhead
  slot, and the Save/Delete pair rides its new foot slot, both outside the
  scrolling body. The card paints the subhead strip's surface, so the scrim
  never shows through it (UIC-46, DD-986).

Not delivered here:

| Deferred                                      | Lands with | Why                                                                                                      |
| --------------------------------------------- | ---------- | -------------------------------------------------------------------------------------------------------- |
| The layout changes the team asked for next    | a later PR | The team asked for the move first. The shell swap changes no field, row, or spacing rule.                |
| Moving the settings, alerts, and model panels | –          | Those stay drawers. They are reading panels with no draft to lose, so the backdrop close is correct.     |
| A backdrop that warns before it discards      | –          | The team asked for the click to keep the editor. A confirm dialog is a different answer to the same ask. |
| Making Escape also keep the editor            | –          | Escape is a deliberate key, not a stray click. The drawer answered Escape the same way.                  |

## Semantics

Each rule the behaviour must obey, in plain words, with an id that the Vitest
title names.

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| ------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| UIC-45 | The modal card dismisses on a click of the dim background only while `backdropDismiss` is `true`, its default. A caller that sets it to `false` keeps the card open against a background click. The input governs the scrim click and nothing else: the head's X, the footer's cancel button, Escape, and the caller through `active` all still dismiss, because each is a deliberate act and a background click is not. The plain content anatomy ignores the input; it never dismissed on the background, and its callers always managed the close.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| UIC-46 | The modal card is `narrow` (Bulma's own 40rem) by default and `wide` (44rem, capped at the viewport) when the caller asks. `wide` is the width the drawer's wide panel carried (UIC-43), so a form that moves from the drawer to the modal keeps its width. The card projects content carrying `modal-subhead` into a full-width strip below the head and above the scrolling body, and content carrying `modal-footer` into the fixed foot bar beside its confirm and cancel buttons. The foot bar hides when it holds neither a label nor projected content. The card paints the same surface its head and body carry, so content projected into the subhead strip never shows the scrim through it. The plain content anatomy ignores `size`, the subhead, and the footer. **Amended (7.65, DD-995):** `wide` keeps 44rem as its floor and grows with the screen, held to a 60rem ceiling, so a reader on a large display gets a roomier form. **Amended again (7.69, DD-1027):** the growth is three quarters of the viewport, not half, so the card reaches its 60rem ceiling at a 1280px window instead of a 1920px one. Nothing below a 939px window changes, and `narrow` is untouched. |

## Aurelius origin

No reference screen is a modal editor, so this shell is an Aurelius interface
choice, not a port (ADR 046, ADR 053), as the drawer that it replaces was (the
editor moved into the drawer outlet at 7.7a, DD-322, and the drawer itself was a
new ui-lib component rather than a modal, DD-157):

- The Aurelius 17 app (`.scratch/aurelius`), `apps/atlas/src/app/search/`, hosts
  the editor on a full-screen route. `edit-entity/edit-entity.component.html`
  and `create-entity/create-entity.component.html` each print a `container` div
  with the title and `models4insight-editor`, and the editor's own
  `components/editor/editor.component.html` carries the Entity/History tab pair
  in a `navigation` slot and the hold-to-confirm Delete and Save in a `footer`
  slot. So the tab-pair-above and commit-pair-below anatomy this modal carries
  is the legacy's, and the change here is only the panel that holds it. The
  legacy route is a full page with no scrim to click.
- Apache Atlas 2.4.0 edits inline on the entity details page, so it is not the
  parity reference for this Aurelius product screen (ADR 046).

Three shipped facts carry the move over:

- The ui-lib modal is a native `<dialog>` opened with `showModal()` (UIC-40,
  DD-543). The browser moves it to the top layer, keeps focus inside it, and
  answers Escape with the `cancel` event, so Escape dismissal needs no new code.
- The editor already hid its foot when the History pane was active (HST-07),
  which relied on the drawer's empty-foot rule. The modal grows the same rule so
  the foot keeps hiding with nothing projected into it.
- A combobox or token picker that sits inside the dialog closes its own
  suggestion panel on Escape. It must stop that Escape from reaching the dialog,
  or the panel's Escape would dismiss the whole editor. Both pickers now call
  `preventDefault()` on the keydown while their panel is open.

## Deviations

Against Apache Atlas: none. The stock dashboard edits inline on the details page
and has no modal or drawer editor, so it is not the parity reference for this
Aurelius product screen (ADR 046).

Against the legacy Aurelius app: the shell. The legacy editor is a full-screen
route (`apps/atlas/src/app/search/edit-entity/` and `create-entity/`, each a
`container` with a title and `models4insight-editor`). This product moved it into
the routed `drawer` aux outlet at 7.7a (DD-322) so the screen underneath stays,
and this increment keeps that routed-panel shape while swapping the shell
component from the drawer to the modal. The deviation is Aurelius's own interface
lineage, not a divergence from Atlas (ADR 053).

Against the accepted rules of earlier increments: DD-322's supporting reason is
amended, not its decision. DD-322 chose a routed aux outlet over a full-screen
route, and that choice stands unchanged: the editor still rides a routed aux
outlet beside the screen below, the pencil and the `+` still navigate it,
dismissal still navigates it away, and the editor still owns its read and shares
no store with the screen below (EDT-02). DD-322 cited the drawer's ready-made
scrim, focus trap, and dismissal set as why the outlet was cheap; the modal
carries the same set (UIC-40, DD-543), so the reason now points at the modal
instead. DD-987 records that amendment. The rules the shell carries (EDT-01
dismissal, EDT-10/EDT-19 the foot pair, HST-01..HST-07 the tab pair and its foot)
keep their meaning. The editor left the shared `drawer` outlet for its own
`editor` outlet, so the URL names the modal the panel is now (DD-996). The three
reading panels that are drawers (settings, alerts, the lineage quickview) keep
the `drawer` outlet.

## Acceptance

Vitest, from the repo root: `nx test aurelius-atlas-ui -c ci` and
`nx test aurelius-atlas-webapp -c ci`.

- `libs/angular/aurelius-atlas-ui/src/lib/modal/modal.component.spec.ts` — a
  card with `backdropDismiss` false stays open on a background click and still
  answers the X and Escape (UIC-45); the card is narrow by default and gains
  `is-wide` with its three declared lengths on request, the 44rem floor,
  the three-quarter-viewport growth and the ceiling, and the plain anatomy ignores both
  inputs (UIC-46, DD-995, DD-1027); a host projects `modal-subhead` between head and
  body and `modal-footer` into the foot beside its buttons; the foot hides when
  it holds nothing (UIC-46).
- `apps/aurelius-atlas-webapp/src/app/search/editor/entity-editor.component.spec.ts`
  — the editor opens a `dialog.aurelius-modal` whose card carries `is-wide`
  (UIC-46), dismisses through the head X and Escape, and keeps its unsaved edits
  against a background click (UIC-45, EDT-01). The save and delete landings
  navigate the `editor` and `drawer` outlets closed (DD-996).
- `apps/aurelius-atlas-webapp/src/app/app.component.spec.ts` — the shell carries
  the `drawer` and `editor` aux outlets as a pair (DD-996).
- `apps/aurelius-atlas-webapp/src/app/search/editor/history/history-tab.component.spec.ts`
  — the tab pair projects into `nav[modal-subhead]` and the commit foot into
  `.modal-card-foot` (UIC-46, HST-01, HST-07).
- `apps/aurelius-atlas-webapp/src/app/search/editor/entity-fields.component.spec.ts`
  — the head prints the entity name in `.modal-card-title` (EDT-01).
- `apps/aurelius-atlas-webapp/src/app/search/editor/classification-combobox.component.spec.ts`
  and `libs/angular/aurelius-atlas-ui/src/lib/token-picker/token-picker.component.spec.ts`
  — an Escape that closes an open suggestion panel cancels the keydown, so the
  dialog the editor now rides does not take that Escape as its own dismissal.
- Playwright, level 2 (`nx e2e aurelius-atlas-webapp`): the editor overlay
  selector is `.aurelius-modal` in the editor and quality-rule journeys, and the
  settings and alerts journeys keep `.aurelius-drawer-panel` — the panels that
  stayed drawers.
- Storybook (`nx storybook aurelius-atlas-ui`, then `test-storybook`): the
  editor-card story in
  `libs/angular/aurelius-atlas-ui/src/lib/modal/modal.component.stories.ts`
  renders the subhead and foot anatomy in a real browser, where the tokens
  resolve, and pins the wide width and the three lengths behind it, the slot
  order, that a scrim click keeps
  the card, and that the card paints the same surface as its head — so the
  subhead strip is never transparent (UIC-45, UIC-46, DD-985, DD-986, DD-995).
