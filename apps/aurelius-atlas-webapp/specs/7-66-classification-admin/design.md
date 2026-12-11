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

- **Status:** Proposed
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

### DD-1009. Each tenant chooses who manages its classifications

- **Status:** Proposed
- **Increment:** 7.66
- **Date:** 2026-12-11

**Decision.** The tenant's record holds `classificationManagers`,
`administrators` or `stewards`, set by the provisioning command's
`classifications` (CLD-15). A record without one, the operator organization,
and a server with tenancy off follow the server setting
`classification_managers`, `administrators` by default. The tenant directory
reads the choice with the tenants it already reads, so a request costs no
extra read. Where stewards manage, the authorizer adds three Aurelius-only
privileges to `atlas-write`, `CLASSIFICATION_DEF_CREATE`, `_UPDATE`, and
`_DELETE`; the typedef routes accept them for a classification definition in
place of `TYPE_CREATE`, `TYPE_UPDATE`, and `TYPE_DELETE`, and for no other kind
(CLD-14, DV-213). The webapp asks `GET /api/aurelius/v1/permissions` instead of
reading a role: a root `PermissionsStore` reads it once per page load, the
header and the route guard wait on it, and sign-out clears it. This supersedes
DD-1005's reading of `atlas-types` in the webapp; the server's `atlas-types`
mapping is unchanged.

**Reason.** The team asked for a choice between administrators and
administrators with stewards, per tenant. The choice is the tenant's, not the
person's, so the token cannot carry it and the webapp must ask the server,
which keeps the decision in one place (ADR 038). New privileges, rather than
granting stewards `atlas-types`, keep entity and relationship types with the
administrators. The deployment default covers tenancy off and the operator
organization, which have no tenant record.

**Alternatives.** A deployment-wide setting only: refused, the team chose per
tenant. Put the choice in Keycloak, as a group that grants `atlas-types`:
refused, `atlas-types` also changes every other kind of type. Add the answer to
`admin/session`: refused, that object is Atlas's (ADM-05) and its keys are
pinned to Atlas's.
