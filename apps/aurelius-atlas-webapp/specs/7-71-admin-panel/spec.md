# 7.71 The admin panel page

- **Status:** in progress
- **Pull request:** –
- **Records:** DD-1031 (the admin panel is a primary page with URL-driven tabs), DD-1032 (the
  classification editor opens in the `editor` aux outlet), DD-1033 (the header Admin button links to
  `/admin`), DD-1034 (the `admin` aux outlet is removed). Relies on CLD-03 and CLD-14 (who may manage
  classifications), CLD-05..CLD-10 (the Classifications table and its actions), CLD-21 (the dialog's
  shape), ADN-01 and ADN-02 (the Admin button and its role gate), and EDT-01 (the `editor` aux outlet).

## Scope

The admin panel becomes its own page at `/admin`, with URL-driven tabs for the admin views. The first
tab is Classifications, which replaces the modal overview. The classification create/edit dialog stays
its own modal, but it opens in the `editor` aux outlet instead of as a child modal of the overview.

What changes:

- **the page:** `/admin` is a primary route with the ui-lib hero, its title and foot tablist, and a child
  `router-outlet` (APN-01). The tab list is filtered by the person's roles (APN-02). `/admin` redirects to
  the first tab the person may use (APN-03).
- **the Classifications tab:** the table, counts, Edit, Delete, and delete confirmation move from the
  modal overview into the tab (APN-04). New classification and Edit navigate the `editor` outlet.
- **the classification editor:** a routed component in the `editor` outlet renders the existing
  `ClassificationDialog` for create and edit modes (APN-05).
- **the account menu:** holds the Admin link to `/admin`; the header's utility group holds no Admin
  button (APN-06).
- **the old paths:** `/classifications` redirects to `/admin/classifications`; the `admin` aux outlet
  is removed.

This increment does not change:

- who may manage classifications (CLD-03, CLD-14),
- the classification dialog's fields, checks, or save bodies (CLD-06..CLD-09, CLD-18..CLD-20),
- the server.

## Semantics

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| ------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| APN-01 | `/admin` is a primary route that renders the admin page: the ui-lib hero with the title "Admin" and a tablist (`role="tablist"`) in its foot, one tab per admin view the person may use, and a tabpanel holding a child `router-outlet`. The active tab comes from the URL, so a reload or a shared link opens the same tab.                                                                                                                                                                                                                                                                                   |
| APN-02 | The tab list shows only the tabs the person may use. In this increment that is Classifications, for a holder of `atlas-classifications` or `atlas-types` (CLD-03, CLD-14). A person who may use no tab is sent to `/search/browse` by the `/admin` guard.                                                                                                                                                                                                                                                                                                                                                      |
| APN-03 | `/admin` redirects to the first tab the person may use: Classifications when the person may manage classifications, else Type aliases when the person may manage aliases, else `/search/browse`. The old `/classifications` path redirects to `/admin/classifications`.                                                                                                                                                                                                                                                                                                                                        |
| APN-04 | The Classifications tab renders the table and counts as page content inside a Bulma box, not inside a modal. The table is the ui-lib sortable table; its headers sort by internal name, each locale's name, and entity count. A search field filters the table as the person types, by internal name and localized names, ignoring case. The internal name is a link that navigates the `editor` outlet to `classification/edit/<name>`; New classification navigates it to `classification/create`. Delete lives in the editor, as it does for entities, and refuses while entities carry the classification. |
| APN-05 | The classification editor is a routed component in the `editor` aux outlet. `classification/create` opens the dialog in create mode; `classification/edit/<name>` opens it in edit mode with the stored names and entity types. A save closes the outlet on success and stays open with the error on failure. Cancel, the X, and Escape close the outlet. The editor routes are guarded by `canManageClassificationsGuard`.                                                                                                                                                                                    |
| APN-06 | The account menu holds the Admin link to `/admin`, shown only when the person may use at least one admin tab (ADN-02). The header's utility group holds no Admin button. The account menu still holds no Classifications entry.                                                                                                                                                                                                                                                                                                                                                                                |

## Java origin

Not a port. Apache Atlas has no admin panel page; the Classifications overview and its dialog are
Aurelius product screens (ADR 046, ADR 053).

## Deviations

None against Apache Atlas.

## Acceptance

- `apps/aurelius-atlas-webapp/src/app/admin/admin-page.component.spec.ts` asserts APN-01 and APN-02.
- `apps/aurelius-atlas-webapp/src/app/routes.spec.ts` asserts APN-01, APN-03, and APN-05.
- `apps/aurelius-atlas-webapp/src/app/atlas-roles.spec.ts` asserts APN-03's first-tab redirect.
- `apps/aurelius-atlas-webapp/src/app/classifications/classifications-tab.component.spec.ts` asserts
  APN-04.
- `apps/aurelius-atlas-webapp/src/app/classifications/classification-editor.component.spec.ts` asserts
  APN-05.
- `apps/aurelius-atlas-webapp/src/app/shell/header.component.spec.ts` asserts APN-06 and ADN-01/02/05.
- `apps/aurelius-atlas-webapp/src/app/app.component.spec.ts` asserts the `admin` aux outlet is gone.
- Playwright, level 2 (`nx e2e aurelius-atlas-webapp`): the classification admin scenario reaches the
  Classifications tab through the Admin link, creates, renames, limits, and deletes a classification,
  and a reader sees no Admin link and is sent away from `/admin/classifications`.
