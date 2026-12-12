# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). The
[rules](../../../../docs/architecture/conversion/design-log.md#rules) apply: an
accepted entry is never edited except its status line, and a changed decision
is a new entry that supersedes the old one.

## Entries

### DD-1002. The per-language names ride the classification definition's `options`

- **Status:** Proposed
- **Increment:** 7.66
- **Date:** 2026-12-10

**Decision.** A classification's name in a language is stored as
`options["displayName.<locale>"]` on its own definition (CLD-01).

**Reason.** `options` is Atlas's free string map on every type definition, so
the names need no new route, index, or model field, and they travel with the
definition through export, import, and the per-tenant typedef index (ADR 063).
The server already authorizes, stores, caches, and refreshes definitions across
pods; a second store would repeat all of that and could drift from it.

**Alternatives.** The definition's `description`: refused, it is one string and
already means something. A new `displayNames` field on the model: refused, it is
not Atlas's wire shape, so stock Atlas clients and exports would drop it. A
separate Aurelius index of names keyed by type name: refused, it needs its own
route, authorization, tenancy, and cleanup on delete, and it can point at a
classification that no longer exists. XLIFF units written at run time: refused,
the catalogue is compiled into each build (DD-128).

### DD-1003. A rename changes the shown names, never the internal name

- **Status:** Proposed
- **Increment:** 7.66
- **Date:** 2026-12-10

**Decision.** "Rename" updates only the `displayName.<locale>` options (CLD-09).
The internal name, which entities, search, DSL, and propagation use, never
changes.

**Reason.** Atlas cannot rename a type: `updateTypeVertex` says so, and every
entity stores its classifications by name. A true rename would be a new type
plus a rewrite of every tagged entity, its audits, and its propagated copies.
What people see is the shown name, and that is what the team asked to change.

**Alternatives.** Create a new classification, move every entity's tag to it,
and delete the old one: refused, it is a bulk write with propagation and audit
consequences, and it breaks every saved search and DSL query that names the old
type.

### DD-1004. The internal name is derived from the English name

- **Status:** Proposed
- **Increment:** 7.66
- **Date:** 2026-12-10

**Decision.** On create, the dialog derives the internal name from the English
field (diacritics dropped, runs outside `[A-Za-z0-9]` to `_`, trimmed,
lower-cased, `c_` before a leading digit) and shows it; the admin may edit it
before saving (CLD-08).

**Reason.** The team chose to derive it. An admin thinks in shown names, and
most never need to see the internal one; showing it still lets them choose a
stable name before it is fixed for good (DD-1003). Lower-case snake case matches
most of the m4i dictionary's classifications (`high_risk`, `key_data`). The
pattern is the part of Atlas's trait-name pattern without space and dot, so the
name never needs quoting in DSL.

**Alternatives.** A separate required field: refused by the team, it asks every
admin for a technical name. A generated id (`c_<uuid>`): refused, the internal
name shows in exports, DSL, and the REST API, where a readable name helps.

### DD-1005. The gate is `atlas-types`, read like `atlas-write`

- **Status:** Superseded by DD-1009
- **Increment:** 7.66
- **Date:** 2026-12-10

**Decision.** The page, its route, and its menu entry require `atlas-types`,
read with the same rules `canWriteEntities` uses for `atlas-write` (CLD-03).
One helper reads either role, so the two gates cannot drift.

**Reason.** The team chose `atlas-types`. It is the role the server already maps
to `TYPE_CREATE`, `TYPE_UPDATE`, and `TYPE_DELETE` (`authorization.py`), and the
tenant's Atlas Administrator holds it, so the webapp shows the page to exactly
the people the server lets write. Unlike the editor's pencil (EDT-09), the route
is guarded too: a page of disabled actions helps nobody.

**Alternatives.** `atlas-admin`: refused, it maps to export, import, purge, and
audits, so the server would refuse the writes it shows, or the server's mapping
would have to change. Leaving the route unguarded like the editor: refused, see
above.

### DD-1006. The model loader keeps the stored names when it replaces a definition

- **Status:** Accepted
- **Increment:** 7.66
- **Date:** 2026-12-10

**Decision.** When the loader replaces a stored definition with a newer version
from a model file, it carries over the stored `displayName.*` options the file
does not set (CLD-13, DV-212).

**Reason.** An admin may rename the m4i dictionary's classifications (the team
chose yes). Java's loader replaces the whole definition on a newer version, so
the dictionary's next release would undo every tenant's rename at the next
start, without a trace. A file that does set the key still wins, so a model
author keeps control of their own types.

**Alternatives.** Store the names outside the definition so the loader never
touches them: refused in DD-1002. Never let the loader update a renamed
definition: refused, it would block the dictionary's real changes.

### DD-1007. The menu entry sits under "Switch tenant"

- **Status:** Proposed
- **Increment:** 7.66
- **Date:** 2026-12-10

**Decision.** With tenancy on, "Classifications" sits directly below "Switch
tenant" and above "Dashboards"; with tenancy off, it is the menu's first item,
then a divider (CLD-04).

**Reason.** The team asked for it under the tenant switch. Classifications
belong to the tenant (CLD-11), so they sit with the tenant's other entries.
Without tenancy there is no tenant block, and the first place keeps it in the
same position in the menu.

**Alternatives.** A header icon next to settings and alerts: refused, those are
per-person panels, and this is an admin page few people see. Inside the settings
drawer: refused, the settings are per person and per browser.

### DD-1008. The shown name is resolved at run time

- **Status:** Proposed
- **Increment:** 7.66
- **Date:** 2026-12-10

**Decision.** A root store, `ClassificationNamesStore` (`search/meta/`), holds
the tenant's classification definitions in a signal, read once per page load and
after every save, and resolves a classification's shown name: the stored name
for the active locale, then the catalogue, then the stored English name, then
the raw name (CLD-02). Only the English name is required (CLD-07), so the
fallback is what a language left empty shows; the catalogue comes before the
stored English name because it is already translated, so a dictionary
classification renamed only in English keeps its Dutch catalogue name in the
Dutch build. The screens that show a classification (the details chips, the
card chips, the editor's tag box) read the store; `nameDisplay` stays the
catalogue lookup for type names, which admins do not rename.

**Reason.** A classification an admin creates exists only at run time, so the
build-time table (DD-379) cannot name it. One service keeps one answer for every
screen and lets a rename show everywhere without a reload. The catalogue stays
as the fallback, so the dictionary's names and every type name keep working
unchanged.

**Alternatives.** Read the definition on each screen that shows a name: refused,
it repeats the read and the fallback rule on every screen. Reload the page after
a save: refused, it throws away the page state the admin is in.

### DD-1009. The role `atlas-classifications` manages classifications

- **Status:** Accepted
- **Increment:** 7.66
- **Date:** 2026-12-11

**Decision.** A fifth role, `atlas-classifications`, lets its holder create,
rename, and delete classifications and no other kind of type (CLD-14). It is a
client role of the Atlas client with tenancy off and a group of each tenant's
organization with tenancy on, like the other four. The server maps it to three
Aurelius-only privileges, `CLASSIFICATION_DEF_CREATE`, `_UPDATE`, and `_DELETE`,
plus `TYPE_READ`; the typedef routes accept them for a classification definition
in place of the type privileges (DV-213). `atlas-types` keeps every type change.
The webapp shows the overview to a holder of either role, read from the token the
way `atlas-write` is. The provisioning command makes the group in every tenant
and gives it to the tenant's administrators (CLD-15). This supersedes DD-1005's
`atlas-types`-only gate.

**Reason.** The team wants to choose who manages classifications person by
person, without handing out `atlas-types`, which also changes entity and
relationship types. A role is how every other permission is granted here: the
identity provider holds who has it, the server's map says what it grants (ADR
038), and the token carries it, so the webapp needs no extra read.

**Alternatives.** A per-tenant choice, "administrators" or "administrators and
stewards", kept on the tenant's record with a deployment default and a
permissions endpoint for the webapp: built first and replaced, it decides for
whole roles at once, needs its own command, setting, and endpoint, and the
token could not carry it. Granting stewards `atlas-types`: refused, it changes
every kind of type. Using `atlas-admin`: refused, it maps to export, import,
purge, and audits.

### DD-1010. A classification's entity types change freely unless a tag is left out

- **Status:** Accepted
- **Increment:** 7.66
- **Date:** 2026-12-11

**Decision.** The typedef store refuses to update a classification definition
whose new `entityTypes` leaves out the type of an entity the classification is
attached to (CLD-20), with 409 `AURELIUS-409-00-002` and the number of such
entities. It reads the attached instances of the classification from the
classification index, each with its entity's guid, and counts those entities
in the entity index whose type the new list, resolved to types and subtypes,
does not cover; any entity state counts, as for a delete (CLS-12). The check
runs only when the list changes and is narrower than every type; a propagated
instance is not counted (DV-214). Through the REST update a listed type may be
dropped, which Atlas refuses (`ENTITYTYPE_REMOVAL_NOT_SUPPORTED`); the same
check guards it. The model loader and the typedef patches keep Atlas's refusal,
as they run no check on the tags.

**Reason.** The team chose to refuse, as delete is refused while a
classification is in use: a narrowed list must never leave a tag on a type the
classification no longer allows, which Atlas tolerates but the editor's tag box
could then neither offer nor keep consistently. The refusal sits in the store,
not only in the dialog, so the REST API cannot narrow around it. The
classification and entity indices are written in the same request (ENS-11);
the search documents are derived later and are not used.

Atlas's refusal to drop a listed type, even one no entity carries, would leave
the dialog with fixed chips and a reset to every type as the only way back; the
team chose to let an admin drop a type no tag needs.

**Alternatives.** Allowing a first list under existing tags, as Atlas does:
refused by the team. Keeping Atlas's refusal to drop a listed type: refused by
the team, the check on the tags makes it unnecessary. Saving with a
warning and a count: refused, it leaves the same inconsistency behind. A check
in the dialog alone: refused, any other client could still narrow. Removing the
tag from the entities left out: deferred, a bulk write with its own audit.

### DD-1011. The classification dialog takes the entity editor's modal shape

- **Status:** Proposed
- **Increment:** 7.66
- **Date:** 2026-12-11

**Decision.** The create and edit dialog opens the ui-lib modal at its wide
size and lays its fields out as the entity editor does (CLD-21): a "General
information" section, reusing the editor's heading string, with the name per
language on a two-column grid and the internal name across the row, then an
"Applies to" section whose heading labels the entity type box, as the editor's
"Classification" heading labels its tag box (DD-988). The dialog's own
stylesheet repeats the editor's section rhythm and grid (DD-989).

**Reason.** The team asked that editing a classification look like entering a
new entity. The same modal, sections, and grid make the two read as one
product and give the type box the width the editor's tag box has.

**Alternatives.** Sharing the editor's stylesheet: refused, its rules are
scoped to the editor's own component and carry its field renderer's cases. A
narrow modal with a heading above the type box only: refused, the request was
the editor's shape.

### DD-1012. The Classifications overview is a modal in an `admin` aux outlet

- **Status:** Proposed
- **Increment:** 7.66
- **Date:** 2026-12-11

**Decision.** The overview leaves the primary outlet for a named `admin` aux
outlet at the app's root, beside `drawer` and `editor`, and renders as the
ui-lib modal, at its extra-wide size since DD-1013 (CLD-22, CLD-23). The menu entry navigates to
`(admin:classifications)`; closing navigates the outlet to nothing and keeps
the screen underneath and its query. The old `/classifications` path
redirects to `/search/browse(admin:classifications)`. The backdrop does not
dismiss it, as the create, edit, and delete dialogs open over it.

**Reason.** The team asked for the overview as a modal, like entering a new
entity. An aux outlet is how the editor became one (DD-996): the open state
rides the URL, a reload reopens it, and the screen underneath stays put. Its
own outlet keeps the overview and an entity editor from replacing each other;
in the `editor` outlet, opening one would close the other.

**Alternatives.** The `editor` outlet: refused, as above. The `drawer` outlet:
refused, it holds reading panels as side drawers. A modal on the old full
page: refused, it would still leave the screen the person came from.

### DD-1013. The ui-lib modal gains an extra-wide card for the overview

- **Status:** Proposed
- **Increment:** 7.66
- **Date:** 2026-12-12

**Decision.** The ui-lib modal's `size` input takes a third value,
`extra-wide` (CLD-23): the wide card's 44rem floor and mobile margins, a
minimum of `min(80vw, 80rem)`, and a maximum of `min(80rem, 100vw - 2.5rem)`.
Only the Classifications overview uses it.

**Reason.** At the wide card's half viewport the overview's six columns
squeezed the "Applies to" lists into several lines per row. A table wants
the room a form does not, so the editor and the classification dialog keep
the `wide` card, and the overview asks for its own.

**Alternatives.** Widening `wide`: refused, it would stretch the editor's form
across the screen. A width set from the page's own stylesheet: refused, the
card belongs to the modal component and the page cannot reach into it without
breaking its encapsulation.
