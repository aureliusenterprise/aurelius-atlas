# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). Their
[rules](../../../../docs/architecture/conversion/design-log.md#rules) still apply: an accepted entry is
never edited except its status line, and a changed decision is a new entry that supersedes the old one.

## Entries

### DD-1031. The admin panel is a primary page with URL-driven tabs

- **Status:** Proposed
- **Increment:** 7.71
- **Date:** 2026-12-19
- **Supersedes:** DD-1012 (the Classifications overview is a modal in the `admin` aux outlet)

**Context.** The Classifications overview opened as a modal in the `admin` aux outlet over whatever
screen was underneath (CLD-22, DD-1012). The team wants a full admin panel as its own page, with tabs
for the admin views. The first tab is Classifications; a later tab manages type aliases.

**Decision.** `/admin` is a primary route that renders the admin page. The page holds a tablist and a
child `router-outlet`; each tab is a child route (`/admin/classifications`, later
`/admin/type-aliases`). The active tab comes from the URL. The tab list is filtered by the person's
roles, and `/admin` redirects to the first tab the person may use.

**Reason.** A page gives the admin views room for tables and forms, and URL-driven tabs make a reload
or a shared link open the same tab. A child `router-outlet` keeps each tab a separate lazy component,
so a later tab adds a route and a tab definition without changing the shell.

**Alternatives.** Keep the modal overview and add tabs inside it: refused, a modal over the current
screen is not a page and cannot hold several admin views comfortably. Client-side tabs with no URL
state: refused, a reload loses the tab and a link cannot open one. A dropdown menu of pages: refused,
the tabs are the navigation and a second menu duplicates it.

### DD-1032. The classification editor opens in the `editor` aux outlet

- **Status:** Proposed
- **Increment:** 7.71
- **Date:** 2026-12-19
- **Supersedes:** none (amends CLD-22's child-modal shape)

**Context.** The classification create/edit dialog opened as a child modal of the overview page
(CLD-06, CLD-21). The team wants the dialog to stay its own modal but use the editor router slot.

**Decision.** The dialog is rendered by a routed `ClassificationEditor` component in the `editor` aux
outlet. `classification/create` opens create mode; `classification/edit/<name>` opens edit mode. The
component owns a component-scoped store for the type names, entity types, entity counts, error, and busy
state, and reuses the existing `ClassificationDialog`. Edit mode shows a hold-to-confirm Delete button in
the dialog's footer, disabled while entities carry the classification, with the reason shown as danger text
beside it. The footer holds Save and Delete only; the modal's X and Escape close it. A save or delete
closes the outlet on success. The routes are guarded by
`canManageClassificationsGuard`.

**Reason.** The `editor` outlet already carries the entity editor modal (EDT-01, DD-996), so the
classification dialog gets the same URL-driven open state, reload behaviour, and focus handling. The
dialog stays presentational and its rules stay in `classification-form.ts`.

**Alternatives.** Keep the dialog as a child modal of the tab: refused by the team. Make classification
editing a mode of the entity editor component: refused, the entity editor's form, validation, and save
paths are entity-specific and would grow a second unrelated mode. Extract a shared modal shell: refused
for this increment, the dialog already follows the editor's modal shape and the shared shell can come
later if a third editor appears.

### DD-1033. The header Admin button links to `/admin`

- **Status:** Proposed
- **Increment:** 7.71
- **Date:** 2026-12-19
- **Supersedes:** ADN-03 and ADN-04 (the Admin dropdown menu)

**Context.** 7.70 added an Admin button that opened a dropdown menu holding the Classifications entry
(ADN-01..ADN-05, DD-1030). The admin panel now has its own page with tabs.

**Decision.** The Admin link sits in the account menu, above Account security, and links to `/admin`. It
keeps the label `shell.header.admin` and the role gate `canUseAdmin()` (ADN-02), and has no icon, matching
the other account-menu items. The header's utility group holds no Admin button. The Classifications tab
and its controls require `atlas-classifications` alone; `atlas-types` no longer grants them.

**Reason.** The account menu is where the person's own entries live, and the admin panel is a page the
person opens from there. The page's hero tabs are the navigation, so the header needs no dropdown menu.

**Alternatives.** Keep the Admin button in the utility group: refused by the team, the account menu is
the place they asked for. Keep the dropdown and have it link to tabs: refused, two navigation surfaces
for the same views. Remove the entry and reach `/admin` only by URL: refused, the link is the
discoverable entry point and ADN-01/ADN-02 still hold.

### DD-1034. The `admin` aux outlet is removed

- **Status:** Proposed
- **Increment:** 7.71
- **Date:** 2026-12-19
- **Supersedes:** DD-1012's outlet choice

**Context.** The `admin` aux outlet existed only for the Classifications overview modal (DD-1012).

**Decision.** Remove the `admin` router outlet from the app root and the `admin` route from the route
table. The old `/classifications` path redirects to `/admin/classifications`.

**Reason.** The admin panel is a primary page, so it needs no aux outlet. Keeping an empty outlet would
leave a second place for admin modals and a URL segment nothing uses.

**Alternatives.** Keep the outlet for future admin modals: refused, a modal that belongs to an admin
tab can open in the `editor` outlet or as a child modal of its tab, and an unused outlet is a place
state can hide.

### DD-1040. The hero's boxed tabs follow the scheme

- **Status:** Proposed
- **Increment:** 7.71
- **Date:** 2026-12-19
- **Supersedes:** none

**Context.** Bulma's hero colour block paints the active boxed tab with the hero's invert (white) and
the hero colour as ink. That ignores the page scheme: in dark mode the active tab is a white plate on
the dark page, and in light mode the teal ink sits on white with poor contrast. The hover plate
already follows the scheme (`--bulma-background` with `--bulma-text-strong` ink).

**Decision.** The brand stylesheet overrides the hero tab active tokens on `.hero.is-primary .tabs`:
the active background is `var(--bulma-background)` and the active ink is
`var(--bulma-text-strong)`, the same scheme-aware pair the hover plate uses.

**Reason.** The active tab must read as a state on the page's own surface in both schemes, not as a
white hole punched in the dark page.

**Alternatives.** Keep Bulma's hero invert pair: refused, it ignores the scheme. Override the tokens
per page: refused, the hero is shared chrome and the brand owns the tokens.

**Consequences.** Every hero tab strip follows the scheme. The Hero story shows the active tab in
both schemes.
