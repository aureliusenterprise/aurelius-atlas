# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). The
[rules](../../../../docs/architecture/conversion/design-log.md#rules) apply: an
accepted entry is never edited except its status line, and a changed decision
is a new entry that supersedes the old one.

## Entries

### DD-985. The modal grows a `backdropDismiss` input and the editor sets it false

- **Status:** Proposed
- **Increment:** 7.64
- **Date:** 2026-12-07

**Decision.** The ui-lib modal card gains a `backdropDismiss` input that
defaults to `true`, which is today's behaviour. A caller that sets it to
`false` keeps the card open against a click on the dim background, and only the
head's X, or the caller through `active`, closes it. The X and Escape are not
affected. The entity editor passes `false`. The plain content anatomy ignores
the input, because its callers always managed the close themselves.

**Reason.** The team asked for the editor to move into a modal, and asked that a
click on the background not close it, so a person cannot lose unsaved work by
accident. The modal already had the anatomy the editor needed, so the smallest
change that answers the ask is one input on the component that already owns the
scrim. A rule about the scrim belongs in the modal, not in each caller: a second
form with a draft asks for the same protection, and it should switch the input
instead of copying a workaround. The X and Escape keep working because they are
deliberate acts. A person who aims at the corner X, or presses Escape, means to
leave. The background click is the case that happens by accident, and it is the
only one the input governs. The default stays `true` so every existing card
call, the confirmation dialogs that read a click on the background as "no",
keeps answering it.

**Alternatives.** A wrapper component around the modal that swallows the
background click: refused, it hides a real control of the modal behind a second
component, and the next caller still needs the input. A CSS rule that turns the
scrim's `pointer-events` off from the editor's own stylesheet: refused, it works
by accident, since the click then lands on the dialog and the modal's own
handler never sees it, so the reader cannot tell a kept card from a broken
scrim. A `blocking` union input (`blocking | dismissing`) copied from the
drawer's older naming: refused, the drawer's word never reached its template as
a rule, and a boolean names the switch for what it is. Moving the editor to the
plain content anatomy, whose scrim never dismissed: refused, the plain anatomy
carries no head, title, or foot, so the editor would rebuild that chrome itself
and lose Bulma's card anatomy and the Aurelius look it carries. Keeping the
drawer and only disabling its backdrop: refused, the team asked for a modal
window, and the drawer is a side panel that rides one edge.

### DD-986. The modal grows the drawer's subhead and foot slots and a `wide` size

- **Status:** Proposed
- **Increment:** 7.64
- **Date:** 2026-12-07

**Decision.** The ui-lib modal card gains two projection slots and one size
input. Content carrying `modal-subhead` sits below the head and above the
scrolling body. Content carrying `modal-footer` joins the fixed foot bar beside
its confirm and cancel buttons, and the foot bar hides when it holds neither a
label nor projected content. The `size` input takes `narrow`, the default, which
keeps Bulma's own 40rem, or `wide`, which is the 44rem card the editor moves
with. The entity editor projects its Entity/History tab pair into the subhead
and its Save/Delete pair into the foot, and asks `wide`. The plain content
anatomy ignores all three.

**Reason.** The editor carried all three things on the drawer, and the move must
not take any of them away. The tab pair sits outside the scrolling body so a
long form cannot push it away (the drawer's DD-180 rule), and the foot carries
the commit pair so Save never scrolls off (the drawer's UIC-25 rule). The
empty-foot rule is not decoration: HST-07 gives the commit pair to the Entity
pane alone, so while the History pane shows, nothing projects into the foot, and
a bar that still painted its border would read as a broken footer. Bulma has no
`:empty` rule for the foot, so the component owns it. The `wide` size exists so
the form does not change width during the move. The drawer's wide panel is
44rem (UIC-43, DD-712) and the editor has used it since 7.31, so a modal that
came in at Bulma's 40rem would reflow every row of the form in the same change
that moved it, which is exactly the kind of visual noise the team asked to see
later, not now. The numbers are the same as the drawer's on purpose, and each
component keeps its own copy: the two are separate shells, and a shared constant
between them would tie their fates together for one number.

The card also paints its own surface. Bulma gives the head, body and foot a
background each but leaves the `.modal-card` box itself bare, because it
expects the card to hold only those three; the subhead strip is a bare child
between head and body, so without a surface of the card's own the scrim shows
through it. The card fills itself with the same token the head and body use
(`--bulma-scheme-main`), which is what the drawer panel did for the whole sheet
(DD-162). Bulma's own `.modal-card` is `overflow: hidden`, so the box was
already the clip — painting it moves no pixel and rounds no corner.

**Alternatives.** Reusing the drawer's classes inside the modal's template:
refused, the drawer's scss carries the slide-in and the right-edge anchoring,
and borrowing its class names would pull that behaviour in by the stylesheet.
A `width` input that takes any length: refused, the shell needs two widths that
match a documented anatomy, not an open-ended size the design system cannot
review. Leaving the tabs inside the scrolling body: refused, the pair is the
control that switches panes, and a reader who scrolled a long form would lose
it. Moving Save/Delete into the modal's own confirm and cancel buttons instead
of a slot: refused, the editor's Delete is a three-second hold (EDT-19) with its
own donut, and Busy rides both buttons (EDT-18), so the pair is the editor's
markup. A fourth slot for the outcome line: refused, that line is a screen-reader
live region with no visual box, so it needs no chrome.

### DD-987. The editor's shell becomes the modal, amending DD-322's reason

- **Status:** Proposed
- **Increment:** 7.64
- **Date:** 2026-12-07

**Decision.** The routed editor panel in the `drawer` aux outlet renders the
ui-lib modal in card anatomy instead of the ui-lib drawer. Everything about the
routing stays: the details pencil still navigates `edit-entity/<guid>`, the
search hero's `+` still navigates `create-entity`, dismissal still navigates the
outlet away, and the editor still owns its entity read and shares no store with
the screen underneath (DD-322's decision, unchanged). The shell swap amends one
supporting reason of DD-322: it cited the drawer's ready-made scrim, focus trap,
and dismissal set as the cheap part of putting the editor in the outlet. The
modal carries the same set (UIC-40, DD-543), so the reason now names the modal.

**Reason.** The team asked on 2026-12-07 for the editor to open in a modal window
rather than a drawer, and for the backdrop click to be disabled so a person
cannot lose unsaved work. The editor's own rules survive the swap untouched: the
head carries the title and the X (EDT-10), the foot carries Save and the
hold-to-confirm Delete (EDT-19), the tab pair rides the subhead (HST-01), and the
commit pair belongs to the Entity pane (HST-07). Only the panel's shape changes,
from a side sheet anchored to one edge to a centred card. Keeping the outlet is
what makes the change small: the open state still rides the URL, so a reload
brings the editor back and the details screen behind the panel keeps its address
(DD-322's lesson). The swap also puts the editor's chrome on the same component
the product's info dialogs already use (the browse screens' info modals), and
leaves the three reading panels that have no draft to lose (settings, alerts, the
model browser) on the drawer.

**Alternatives.** A full-screen route for the editor, which is what the Aurelius
17 app had: refused, DD-322 already settled that, and the person loses the screen
they came from. Disabling the drawer's backdrop and keeping the drawer: refused,
the team asked for a modal window, and the two questions (which shell, does the
scrim close it) are separate, so answering only the second leaves the ask open.
A new shell component written for the editor: refused, the modal already is a
native `<dialog>` with the top-layer, focus, and dismissal behaviour, and it
needed three additions (DD-985, DD-986) rather than a new component. Renaming the
`drawer` aux outlet: refused, the outlet is a routing name that the settings and
alerts panels share, and renaming it would touch three routes and every test that
names the outlet for no user-visible gain.

### DD-996. The editor rides its own `editor` outlet, so its URL names the modal

- **Status:** Proposed
- **Increment:** 7.64
- **Date:** 2026-12-09

**Decision.** The two editor routes leave the shared `drawer` aux outlet and ride
their own `editor` outlet. The details pencil navigates `(editor:edit/<guid>)`
and the search hero's `+` navigates `(editor:create)`, and the type pick
navigates `(editor:create/<type>)`. The settings panel, the alerts drawer, and
the lineage quickview keep the `drawer` outlet. This entry revisits the
alternative that DD-987 refused. DD-987's body stays as written.

**Reason.** The outlet name is what the address bar reads, so it is user-visible.
After 7.64 the editor is a centred modal, and a URL that reads
`(drawer:create/m4i_data_entity)` describes a side panel the editor no longer is
(a reader reported this on 2026-12-09). DD-987 refused the rename as a change to
a routing name with no user-visible gain. That reasoning missed the address bar:
the name shows in the URL, and it is the cheapest place
a reader sees what kind of panel is open. The editor is the only member of its
outlet, so its routes and the three reading panels no longer interfere.

**Alternatives.** Keep the `drawer` name: refused, it is the complaint this entry
answers. Rename the shared outlet to a neutral name and move all four panels
onto it: refused, the three reading panels are real drawers, and a neutral name
makes the URL less clear, not more. Move the editor into the primary outlet as a
full-screen route: refused, DD-322 and DD-987 already settled it.

**Consequences.** The one-panel rule (an editor and a drawer never open at once)
was free while both families shared one outlet. It is now explicit. Each editor
opener adds `drawer: null` to its navigation, and each store landing adds
`editor: null` and `drawer: null`. The two overlays also block each other by
their own nature: the modal opens with `showModal()`, which moves it to the
top layer (UIC-40, DD-543), and the drawer's scrim covers the viewport
(`position: fixed`, `inset: 0`), so while either is open the opener of the other
cannot be clicked. The nulls cover the deep-link case, where a person pastes two
open segments into one URL. `app.component.html` carries both outlets, and
`app.component.spec.ts` pins the pair.
