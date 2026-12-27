# 7.73 The Type aliases tab and the editor picker

- **Status:** in progress
- **Pull request:** –
- **Records:** DD-1038 (the Type aliases tab reads the root store), DD-1039 (the editor's Type alias
  field offers the vocabulary and keeps the current alias), DD-1041 (the editor's Type alias field is
  a dropdown), DD-1052 (the server decides alias uniqueness and the webapp surfaces its refusal),
  DD-1053 (the routed alias editor shows a not-found state when the route GUID is absent), DD-1088
  (the optional alias field offers no alias), TAL-11 (the routed alias editor). Relies on 7.72 (the
  server vocabulary and the role `atlas-aliases`),
  APN-01 and APN-02 (the admin page and its role-filtered tabs), and EDT-03 (the editor's field
  kinds).

## Scope

The admin panel gains a Type aliases tab that lists the tenant's curated alias vocabulary, adds an
alias for a base type, renames one, and removes one. The entity editor's Type alias field is a
dropdown over the aliases for the entity's base type.

What changes:

- **the tab:** `/admin/type-aliases` lists the entries by base type and alias, offers a New type alias
  action, and opens the routed editor for an entry (TAL-02..TAL-05, TAL-07, TAL-11).
- **the role gate:** the tab shows for a holder of `atlas-aliases`; the route is guarded the same way
  (TAL-06, TAL-07).
- **the store:** a root `TypeAliasesStore` holds the tenant's entries, refreshes after a write, and
  clears on sign-out (TAL-08).
- **the editor field:** the Type alias field is a dropdown over the aliases for the entity's base
  type and keeps the entity's current alias even when it is not in the vocabulary (TAL-09).

This increment does not change:

- the server routes or the role (7.72),
- the entity `typeAlias` attribute or the search facet (MMS-09, VSR-11 stand).

## Semantics

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| TAL-07 | The admin page shows the Type aliases tab for a holder of `atlas-aliases` (with tenancy off, a client role; with tenancy on, the tenant group `/atlas-aliases`). The `/admin/type-aliases` route is guarded the same way and sends anyone else to `/search/browse`. The tab lists the tenant's entries by base type and alias inside a Bulma box with a `title is-3` heading, offers a New type alias action, and opens the routed editor for an entry. The base type shows its dictionary display name (`nameDisplay`, DD-379), and the filter matches both the raw and the display name. |
| TAL-08 | A root-scoped `TypeAliasesStore` holds the tenant's alias entries. It reads them once per page load, refreshes after every create, rename, or delete, and clears on sign-out (CCH-04, DD-918). The admin tab and the entity editor read the same store.                                                                                                                                                                                                                                                                                                                                    |
| TAL-09 | The entity editor's Type alias field is a dropdown over the tenant's curated aliases for the entity's base type. The entity's current alias stays valid even when it is not in the vocabulary, so the dropdown includes it as an option and an alias written by a scanner survives an edit. An optional field also offers “No type alias”. Selecting it clears the stored alias on save. When no alias is available, the dropdown is disabled and shows the localized empty message. The field reads the vocabulary only when the form has a Type alias field.                             |
| TAL-11 | The routed type alias editor opens create mode with a base-type selector and an alias field, and edit mode with the entry's base type fixed in a disabled field and its alias editable. The selector offers the same types as the main editor's type picker, in display-name order. Save creates or renames by GUID; Delete removes by GUID. The dialog refuses a missing base type, a blank or over-long alias, and a duplicate alias in the same base type, ignoring case.                                                                                                               |

## Java origin

Not a port. Apache Atlas has no curated type alias vocabulary; the `typeAlias` attribute is the
Aurelius metamodel's (MMS-09).

## Deviations

None new. DV-218 (7.72) covers the server surface.

## Acceptance

- `apps/aurelius-atlas-webapp/src/app/admin/type-aliases-tab.component.spec.ts` asserts TAL-07.
- `apps/aurelius-atlas-webapp/src/app/admin/admin-page.component.spec.ts` asserts the tab's role gate.
- `apps/aurelius-atlas-webapp/src/app/routes.spec.ts` asserts the route and its guard.
- `apps/aurelius-atlas-webapp/src/app/search/meta/type-aliases.store.spec.ts` asserts TAL-08.
- `apps/aurelius-atlas-webapp/src/app/shell/sign-out.spec.ts` asserts the store clears on sign-out.
- `apps/aurelius-atlas-webapp/src/app/search/editor/entity-fields.component.spec.ts` asserts TAL-09.
- `libs/angular/aurelius-atlas-data-access/src/lib/aurelius/type-aliases.service.spec.ts` asserts the
  service calls.
- Playwright, level 2 (`nx e2e aurelius-atlas-webapp`): an admin adds an alias, the editor offers it,
  an entity saves with it, and the admin removes it. A reader without `atlas-aliases` sees no Type
  aliases tab and is sent away from `/admin/type-aliases`.
