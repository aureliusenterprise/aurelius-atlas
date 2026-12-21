# 7.66 Admins create, rename, and delete classifications

- **Status:** done
- **Pull request:** [#544](https://github.com/aureliusenterprise/aurelius-atlas/pull/544)
- **Records:** DD-1002 (the per-language names ride the classification
  definition's `options`), DD-1003 (a rename changes the shown names, never the
  internal name), DD-1004 (the internal name is derived from the English name),
  DD-1005 (the gate is `atlas-types`, superseded by DD-1009), DD-1006 (the
  model loader keeps the stored names when it replaces a definition, DV-212),
  DD-1007 (the menu entry sits under "Switch tenant"), DD-1008 (the shown name
  is resolved at run time, not only at build time), DD-1009 (the role
  `atlas-classifications` manages classifications, DV-213), DD-1010 (the entity
  types change freely unless a tag is left out, DV-214), DD-1011 (the dialog
  takes the entity editor's modal shape), DD-1012 (the overview is a modal in
  an `admin` outlet), DD-1013 (the overview's extra-wide card). Relies on ADR 063 (each
  tenant has its own store, so its own type definitions), TYR-10 (the Angular
  twin's typedef create, update, and delete), EDT-09/TNW-07/DD-636 (how the
  webapp reads a role with tenancy on and off), TDL-08/DD-769 (the Dashboards
  entry under "Switch tenant"), CCH-03/DD-920 (sign-out forgets per-person
  state), DD-128 and DD-379 (the build-time display-name catalogue), UIC-40 and
  UIC-45 (the ui-lib modal), and MDL-02..04 (the model loader's versioned
  update).

## Scope

The team asked that an administrator can create a classification, rename it,
and delete it from the webapp, with one dialog that takes the classification's
name in every language the instance serves. Today a classification can only be
added by loading a model file or calling the REST API, and its shown name comes
from a table compiled into each language's build, so a classification the
catalogue never saw shows its raw internal name.

This increment delivers:

- **the names:** a classification's name in each language is stored on its own
  definition, in the definition's `options`, under `displayName.<locale>`
  (CLD-01, DD-1002). The server needs no new route and no new index.
- **the shown name:** every place that shows a classification (the details
  chips, the result cards, the editor's tag box) shows the stored
  name for the active language, else the build-time catalogue's, else the raw
  name (CLD-02, DD-1008).
- **the overview:** a Classifications overview, reached from the account menu
  under "Switch tenant" (CLD-03, CLD-04, DD-1007), that opens as an extra-wide
  modal over the current screen (CLD-22, CLD-23, DD-1012, DD-1013). It lists
  the tenant's classifications with their names in each language, the types
  each applies to, and the number of entities that carry each one (CLD-05).
- **the dialog:** one dialog for create and edit, with a name field per
  language (CLD-06..CLD-09), on the ui-lib modal in the entity editor's shape
  (CLD-21, DD-1011).
- **delete:** a confirmed delete, refused while any entity carries the
  classification (CLD-10).
- **tenancy:** all of it per tenant (CLD-11, CLD-12), and admin-given names
  survive a newer model version (CLD-13, DD-1006).
- **who manages:** the role `atlas-classifications`, a tenant group like the
  other roles, lets its holders manage classifications and no other kind of
  type; administrators get it, and `atlas-types` changes every kind except
  classification definitions (CLD-14, CLD-15, DD-1009).
- **the types it applies to:** the dialog chooses the entity types the
  classification may tag, none meaning every type, as Atlas reads an empty list
  (CLD-18, CLD-19). A save may add or drop types; the server refuses one that
  leaves out the type of an entity the classification is attached to (CLD-20,
  DD-1010, DV-214).

Not delivered here:

| Deferred                                                           | Lands with | Why                                                                                                                                             |
| ------------------------------------------------------------------ | ---------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| Changing a classification's internal name                          | –          | Atlas has no type rename: the name is the type's identity, stored on every entity that carries it (DD-1003).                                    |
| Deleting a classification together with its uses                   | –          | The team chose refuse: removing a tag from every entity first is a bulk write with its own audit and propagation story.                         |
| Editing a classification's description, attributes, or super types | –          | The ask is the names and the types it applies to. The dialog creates a classification with none of these.                                       |
| Searching by a shown name                                          | –          | Search matches the internal name today. Indexing the per-language names is a store change of its own.                                           |
| Narrowing a classification together with its uses                  | –          | The team chose refuse (CLD-20), as for delete: removing the tag from the entities left out first is a bulk write of its own.                    |
| Two admins editing the same classification at once                 | –          | Typedef updates carry no version check in Atlas either; the later save wins. The page re-reads after every save, so each admin sees the result. |
| A language list read at run time                                   | –          | The languages are the image's builds (`LOCALES`, DD-128). A new language is a new build, so a constant is the truth.                            |

## Semantics

Each rule the behaviour must obey, with an id that the Vitest, pytest, or
Playwright test names.

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| ------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CLD-01 | A classification's name in a language is the value of the `displayName.<locale>` key of its definition's `options`, where `<locale>` is one of the webapp's `LOCALES` (`en-US`, `nl-NL`). The webapp writes and reads no other key for it. A definition without the key for a language has no stored name in that language. The server stores, returns, exports, and imports the keys as it does any option, and the REST API is unchanged.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| CLD-02 | Wherever the webapp shows a classification name, it shows, in this order: the stored name for the active locale (CLD-01); else the build-time catalogue's name (`NAME_DISPLAY`, DD-379), which is already in the active locale; else the stored English (`en-US`) name; else the raw internal name. So a language an admin left empty falls back to the catalogue's translation where one exists, and to the English name otherwise. The value stored on entities and sent to the server is always the internal name (EDT-16 holds). The stored names are read once per page load from the tenant's classification definitions, and again after every save or delete on the Classifications page, so a rename shows everywhere without a reload. The editor's tag box finds a classification by its shown name as well as by its internal name.                                                                                                                         |
| CLD-03 | The Classifications overview and its menu entry show only for a token that holds `atlas-classifications` (CLD-14). **Amended in place by 7.71 (APN-02, DD-1031):** `atlas-types` no longer grants the Classifications page; the role `atlas-classifications` alone does. With tenancy off those are client roles of the Atlas client, read the way `canWriteEntities` reads `atlas-write`. With tenancy on they are the token's tenant groups `/atlas-classifications` and `/atlas-types`, and an operator holds them only in the operator organization (TNW-07's rule). The overview's route is guarded the same way and sends anyone else to the search page. The server stays the real gate: every write still passes its check (CLD-14).                                                                                                                                                                                                                            |
| CLD-04 | The account menu shows the entry "Classifications" directly below "Switch tenant", above the Dashboards link, when tenancy is on. With tenancy off, where there is no tenant block, it shows as the menu's first item, followed by a divider. The entry is a router link that opens the overview over the current screen (CLD-22). Amended in place by 7.70 (ADN-03, DD-1030): the entry moved to the Admin menu left of the settings gear, and the account menu no longer holds it.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| CLD-05 | The overview lists every classification definition of the tenant, sorted by the shown name (CLD-02) of the active locale. Each row shows the internal name, the stored name in each language (an empty cell where none is stored), the entity types it applies to ("All" when it lists none, CLD-18), and the number of entities that carry it, from `admin/metrics`' `tag.tagEntities` (0 when absent). Each row has an Edit and a Delete action; the overview has one New classification action.                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| CLD-06 | New classification and Edit open the same dialog on the ui-lib modal (UIC-40). It holds one text field per locale in `LOCALES`, in that order, each labelled with the language's own name (`English`, `Nederlands`). A background click does not close it (`backdropDismiss` false, UIC-45); the X and Escape do.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| CLD-07 | The English (`en-US`) field is required, after trimming; the other fields are optional, and an empty one stores no key for its language, so that language falls back (CLD-02). A field left empty shows the English name as its placeholder. Two classifications may not share a name in the same language, compared case-insensitively against the other classifications' shown names (CLD-02) in that language; an empty field is not compared. A field that breaks a rule shows its message under it, and Save stays disabled until all fields pass. **Amended in place by 7.71 (APN-04, DD-1031):** a fresh dialog shows no errors; a field shows its message only after the person touches it.                                                                                                                                                                                                                                                                     |
| CLD-08 | When creating, the dialog shows the internal name it will create, derived from the English field: letters with diacritics lose them, every run of characters outside `[A-Za-z0-9]` becomes one `_`, leading and trailing `_` go, the result is lower-cased, and a result that does not start with a letter gets the prefix `c_` (DD-1004). The admin may edit the derived name before saving; once edited, it no longer follows the English field. The name must match `[a-zA-Z][a-zA-Z0-9_]*` (inside Atlas's trait-name pattern) and must not be the name of any existing type definition, of any category. Save creates the definition through `POST /types/typedefs` with the name, the names in `options` (CLD-01), and no attributes, super types, or entity types.                                                                                                                                                                                               |
| CLD-09 | When renaming, the dialog opens with each field holding the stored name for that locale, and the English field, when nothing is stored for it, holding the shown English name (CLD-02), so a classification without stored names starts from its catalogue or raw name. Emptying an optional field removes its key. The internal name shows read-only. Save sends the stored definition back through `PUT /types/typedefs` with only the `displayName.<locale>` keys and `entityTypes` (CLD-18) changed; every other field and option is the one just read (DD-1003). A classification from the m4i dictionary (`PII`, the risk levels, …) is renamed the same way, and its stored names then win over the catalogue's (CLD-02).                                                                                                                                                                                                                                        |
| CLD-10 | Delete asks for confirmation naming the classification's shown name, then calls `DELETE /types/typedef/name/<name>`. **Amended in place by 7.71 (APN-04, DD-1032):** Delete lives in the classification editor's footer as a hold-to-confirm button, disabled while entities carry the classification. While the overview counts entities that carry it (CLD-05), Delete is disabled and its title says how many. When the server still answers 409 `TYPE_HAS_REFERENCES` (the count was stale, or another classification names it as its super type), the overview shows that the classification is still in use and lists it unchanged. Any other failure shows the server's error message.                                                                                                                                                                                                                                                                           |
| CLD-11 | Everything the page reads and writes is the signed-in tenant's own: its type definitions live in its own store set (ADR 063), so a classification created, renamed, or deleted in one tenant does not appear in, change, or leave any other tenant. The build-time catalogue (CLD-02) is the same for every tenant; stored names override it for their tenant only.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| CLD-12 | Sign-out forgets the stored names, as it forgets the dashboards link (CCH-03, DD-920), so the next person signed in on the same page never sees the previous tenant's names. A tenant switch is a new sign-in and loads the new tenant's names.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| CLD-13 | When the model loader replaces a stored definition with a newer version from a model file (MDL-02..04), it keeps the stored definition's `displayName.*` options that the file's definition does not set. A key the file sets wins. Every other option is replaced as before. This holds in every tenant's store set, since the loader runs once per tenant (DD-1006, DV-212).                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| CLD-14 | The role `atlas-classifications` lets its holder create, update, and delete classification definitions, and no other kind: a holder's change to an entity, relationship, enum, struct, or business-metadata definition is refused as before. It grants three Aurelius-only privileges, `CLASSIFICATION_DEF_CREATE`, `_UPDATE`, and `_DELETE`, which the typedef routes require for a classification definition in place of `TYPE_CREATE`, `TYPE_UPDATE`, and `TYPE_DELETE`; it also grants `TYPE_READ`, as `atlas-types` does. **Amended in place by 7.71 (APN-02, DD-1031):** `atlas-types` changes every other kind but no longer grants classification definition changes; `atlas-classifications` alone does. With tenancy off the role is a client role of the Atlas client, which the webapp's tokens carry by scope mapping; with tenancy on it is the tenant group `/atlas-classifications`. Who may manage a tenant's classifications is who is in that group. |
| CLD-15 | Every tenant organization has the group `/atlas-classifications`, beside the four role groups, and the realm files seed it for the operator organization. The provisioning command makes the group for a new tenant and adds it to a tenant made before 7.66 the next time it keeps the tenant in step (`operators` does every tenant). A person made with the role `atlas` gets it; `steward` and `scientist` do not, and an administrator adds anyone else to the group in Keycloak. The dev realm's `aurelius-writer` holds the client role.                                                                                                                                                                                                                                                                                                                                                                                                                         |
| CLD-16 | The editor's tag box offers a classification whose definition lists no `entityTypes` for every entity type, as Atlas's `AtlasClassificationType.canApplyToEntityType` reads an empty list; one that lists types applies to those and their subtypes, as before. A classification the dialog creates lists none (CLD-06), so the tag box offers it on every create and edit screen.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| CLD-17 | Typing in the tag box finds a classification by its raw name, its shown name, its stored name in any language, and the catalogue's name, case-insensitively, so a person finds it whichever language they type in. A name that starts with the typed text leads, as before (DD-336).                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| CLD-18 | The dialog has an "Applies to" field: the entity types the classification may tag. Left empty it reads "All entity types" and the classification applies to every type; with types chosen it applies to those and their subtypes (CLD-16). Create sends the chosen names as `entityTypes`; a save of an existing classification sends the definition as read with its names and `entityTypes` changed and all else kept (DD-1003). The page's list shows each classification's types by their shown names, "All" when none. A classification with super types is held to their list by the server (`CLASSIFICATIONDEF_ENTITYTYPES_NOT_PARENTS_SUBSET`, 400), whose message the dialog shows.                                                                                                                                                                                                                                                                            |
| CLD-19 | The field offers the data dictionary's entity types that people tag, and no other: data domain, data entity, data attribute, collection, system, person, dataset, field, and generic process (`m4i_data_domain`, `m4i_data_entity`, `m4i_data_attribute`, `m4i_collection`, `m4i_system`, `m4i_person`, `m4i_dataset`, `m4i_field`, `m4i_generic_process`), each the tenant has loaded, once, by its shown name (DD-128) and sorted by it. Typing narrows them, matching the shown and the raw name case-insensitively. A chosen type is a chip with a remove button and is not offered again. A stored type outside the nine, set through the REST API, still shows as a chip on Edit and can be removed. The server accepts any entity type.                                                                                                                                                                                                                          |
| CLD-20 | A save may add entity types, drop listed ones, or clear the list. The server refuses an update of a classification definition whose new `entityTypes`, resolved to types and subtypes, leaves out the type of an entity the classification is attached to, in any state (as CLS-12 counts a use): 409 `AURELIUS-409-00-002` "Classification {0} is attached to {1} entities of types its entity types leave out". A list that keeps every tagged entity covered saves, whether it grew or shrank. A propagated instance is not counted: Atlas's propagation already skips a type the classification does not apply to. The dialog shows the message and stays open with the person's choices. The model loader and the typedef patches keep Atlas's rule that a listed type is never dropped.                                                                                                                                                                           |
| CLD-21 | The dialog takes the entity editor's modal shape (EDT-39, EDT-40): the wide modal; a "General information" section with the name fields on a two-column grid and the internal name across the row; an "Applies to" section, its heading naming the field; Save and Delete at the foot's right. The fields, checks, and saves are unchanged.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| CLD-22 | The Classifications overview is a modal (CLD-23) titled "Classifications" in its own `admin` aux outlet, opened over whatever screen is underneath, as the entity editor opens over it (EDT-01); its URL reads `(admin:classifications)`. The menu entry opens it; its X and Escape close it and leave the screen underneath, a backdrop click does not. New classification sits at its foot; the create, edit, and delete dialogs open on top of it. The old path `/classifications` opens it over the search page; the route's guard (CLD-03) is unchanged. **Amended in place by 7.71 (APN-01, APN-04, DD-1031):** the overview is the Classifications tab of the admin panel page at `/admin/classifications`, not a modal; the create and edit dialog opens in the `editor` aux outlet (APN-05, DD-1032), and the old `/classifications` path redirects to `/admin/classifications`.                                                                               |
| CLD-23 | The overview's modal is `extra-wide`, a third card size of the ui-lib modal beside `narrow` and `wide` (UIC-46): the 44rem floor, four fifths of the viewport, an 80rem ceiling, and the wide card's mobile margins, so its table has room for the types each classification applies to. The entity editor and the classification dialog stay `wide`.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |

## Java origin

The server side is already ported; this increment adds one loader rule and
relies on the rest.

- `TypesREST.createAtlasTypeDefs`, `updateAtlasTypeDefs`, and
  `deleteAtlasTypeByName` (ported at 1.x, the Angular twin at TYR-10) carry the
  create, rename, and delete.
- `AtlasTypeDefGraphStoreV2.updateTypeVertex` states that a type cannot be
  renamed: "rename of a type is [not] supported yet - as the typename is used
  to in the name of the edges from this vertex". Hence DD-1003.
- `AtlasClassificationDefStoreV2.deleteByName` refuses a classification that
  is in use or is a super type with `TYPE_HAS_REFERENCES` (409, ported in
  `typedef_store.py`'s `_pre_delete`). CLD-10 shows that answer.
- `AtlasTypeUtil.TRAIT_NAME_REGEX` (`[a-zA-Z][a-zA-Z0-9_ .]*`) bounds a
  classification name; CLD-08's pattern is the subset without space and dot,
  so a derived name never needs quoting in DSL.
- `AtlasClassificationType.resolveReferencesPhase3` resolves `entityTypes` to
  the types and all their subtypes, intersected with the super types' lists,
  and refuses a list outside them (`CLASSIFICATIONDEF_ENTITYTYPES_NOT_PARENTS_SUBSET`,
  ported in the typesystem's `classification_type.py`); `canApplyToEntityType`
  reads an empty list as every type (CLD-16, CLD-18).
- `AtlasTypeDefGraphStoreV2.createEntityTypeEdges`, which
  `AtlasClassificationDefStoreV2.update` calls, lets a list grow or be cleared
  and refuses to drop a listed type (`ENTITYTYPE_REMOVAL_NOT_SUPPORTED`, 400,
  ported in `typedef_store.py`). It never looks at the instances, so a list set
  on a classification that applied to every type narrows under existing tags.
  CLD-20 departs from both (DV-214).
- `AtlasBaseTypeDef.options` is the free `Map<String, String>` the names ride
  (CLD-01).
- `AtlasTypeDefStoreInitializer.loadBootstrapTypeDefs` replaces a stored
  definition wholesale when the file's `typeVersion` is newer; CLD-13 departs
  from that for the `displayName.*` keys (DV-212).

The overview and the dialog have no counterpart in the Atlas dashboard or the legacy
Aurelius app; they are an Aurelius product screen (ADR 046, ADR 053).

## Deviations

- **DV-212 (Model loading):** `AtlasTypeDefStoreInitializer` replaces a stored
  definition, options included, when a model file carries a newer
  `typeVersion`. Aurelius keeps the stored `displayName.*` options the file
  does not set (CLD-13), so a dictionary upgrade does not undo an admin's
  rename. Without it, the m4i dictionary's next version of `PII` would silently
  restore the catalogue's name in every tenant.

- **DV-213 (Authorization):** Atlas grants type changes per action, for every
  kind of definition alike. Aurelius adds three privileges that cover
  classification definitions only, granted by its own role
  `atlas-classifications` (CLD-14). For a token without that role every check
  answers as Atlas's.

- **DV-214 (Classification definitions):** Atlas never drops a listed entity
  type from a classification (`ENTITYTYPE_REMOVAL_NOT_SUPPORTED`, 400), yet
  sets a first list without looking at the instances, so that list can leave
  tags on entities it no longer allows. Through the REST update Aurelius lets a
  listed type be dropped, and refuses any update, a first list included, that
  leaves a tagged entity's type out, with 409 `AURELIUS-409-00-002` (CLD-20).
  An update that keeps every tagged entity covered and drops no listed type
  answers as Atlas's; the model loader and the patches keep Atlas's rule.

Against Apache Atlas otherwise: none. The REST surface and its answers are
unchanged; the names are ordinary options.

## Acceptance

Vitest, from the repo root: `nx test aurelius-atlas-webapp -c ci` and
`nx test aurelius-atlas-data-access -c ci`. Python: `uv run pytest
libs/python/aurelius-atlas-core/tests apps/aurelius-atlas-server/tests`.

- `libs/python/aurelius-atlas-core/tests/test__model_loader*.py` — a newer
  file version keeps a stored `displayName.nl-NL` the file does not set, and
  takes one it does (CLD-13).
- `apps/aurelius-atlas-server/tests/test__aurelius_atlas_server_tenant_stores.py`
  — a classification with `displayName.*` options created through one tenant's
  store set round-trips its options, and the other tenant's store set does not
  list it (CLD-01, CLD-11); the loader keeps the names in both (CLD-13).
- A parity scenario under `apps/aurelius-atlas-server/scenarios/` — create,
  read, and update a classification with options; delete one in use answers
  409 `TYPE_HAS_REFERENCES` (CLD-01, CLD-10), citing the Java classes above.
- `apps/aurelius-atlas-server/tests/test__aurelius_atlas_server_classification_role.py`
  — the role's privileges; a holder creates, renames, and deletes a
  classification but no other kind, a steward without it is refused, and the
  tenant group grants it with tenancy on (CLD-14). The realm-tenants,
  tenant-people, and `tests/test__realm_organizations.py` tests pin the fifth
  group, the administrator's membership, and the seeded realms (CLD-15).
- `apps/aurelius-atlas-webapp/src/app/search/meta/` — the name resolver's three
  steps and its refresh after a save (CLD-02), and the clear on sign-out
  (CLD-12).
- `apps/aurelius-atlas-webapp/src/app/atlas-roles.spec.ts` — either role lets
  a person through, as a client role or a tenant group, and the route's guard
  (CLD-03, CLD-14).
- `apps/aurelius-atlas-webapp/src/app/classifications/` — the overview's rows,
  sort, and counts (CLD-05); the dialog's fields, checks, derived name, and the
  bodies it sends (CLD-06..CLD-09); delete's disabled state, confirmation, and
  409 message (CLD-10).
- `apps/aurelius-atlas-webapp/src/app/shell/header.component.spec.ts` — the
  entry's place with tenancy on and off, and its absence without either role
  (CLD-04, CLD-14).
- `apps/aurelius-atlas-webapp/src/app/search/editor/` — the tag box offers a
  classification without entity types (CLD-16) and finds one by the name of
  another language (CLD-17); the names store answers every stored name once
  (CLD-17).
- `libs/python/aurelius-atlas-core/tests/` — an update that narrows the list
  under a tagged entity is refused with the count, a soft-deleted entity counts,
  a propagated instance does not, and a widening or a still-covering update
  saves (CLD-20). A parity scenario cites `AtlasClassificationDefStoreV2.update`
  for the update that keeps every tag covered.
- `apps/aurelius-atlas-webapp/src/app/classifications/` — the "Applies to"
  field's offers, filter, chips, and the `entityTypes` each save sends
  (CLD-18, CLD-19); the 409 message in the open dialog (CLD-20).
- `apps/aurelius-atlas-webapp/src/app/classifications/`, `routes.spec.ts`,
  `app.component.spec.ts`, and the ui-lib's `modal.component.spec.ts` — the
  dialog's sections (CLD-21), the overview in the `admin` outlet, its close,
  and the old path's redirect (CLD-22), and the extra-wide card (CLD-23).
- `i18n-completeness.spec.ts` — every new string has its `nl-NL` unit.
- Playwright, level 2 (`nx e2e aurelius-atlas-webapp`): an admin creates a
  classification with an English and a Dutch name, tags an entity with it and
  sees the English name on its chip, sees the Dutch name in the `nl-NL` build,
  renames it and sees the new name on the chip, cannot delete it while the
  entity carries it, limits it to the tagged entity's type and sees it saved,
  is refused when limiting it to another type, removes the tag, and deletes it. A reader, whom the server
  does not let manage classifications, sees no menu entry and is sent away from
  `/classifications`
  (CLD-03, CLD-04, CLD-06..CLD-10). The test names its classification uniquely
  and deletes it, so the shared store is left clean.
