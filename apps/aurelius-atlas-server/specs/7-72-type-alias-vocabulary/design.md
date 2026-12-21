# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). Their
[rules](../../../../docs/architecture/conversion/design-log.md#rules) still apply: an accepted entry is
never edited except its status line, and a changed decision is a new entry that supersedes the old one.

## Entries

### DD-1035. The type alias vocabulary is a per-tenant index

- **Status:** Proposed
- **Increment:** 7.72
- **Date:** 2026-12-19
- **Supersedes:** none

**Context.** The team wants an admin panel tab that manages the available type aliases. Today a type
alias is an entity attribute (`typeAlias`, MMS-09) and the search facet counts the aliases entities
carry (VSR-11). There is no curated list of aliases an admin can manage.

**Decision.** Each tenant's store set gains a `type-aliases` index, beside its other indices (ADR 063).
One document per alias entry, keyed by its base type and lower-cased alias, with a UUID for the public
identity. The routes under `/api/aurelius/v1/type-aliases` list, create, rename, and delete entries in
the tenant's own index.

**Reason.** The vocabulary belongs to the tenant, like its type definitions and classifications, so it
lives in the tenant's store set and is removed with it. A separate index keeps the vocabulary out of
the typedef document and lets the routes read and write it without touching the type registry.

**Alternatives.** Store the vocabulary in the typedef document's options: refused, it would mix an
admin list with the type definitions and make every alias write a typedef write. Store it in the
tenants index: refused, that index holds tenant records, not catalogue data. A deployment-wide list:
refused, the team asked for a per-tenant vocabulary.

### DD-1036. The role `atlas-aliases` gates the vocabulary

- **Status:** Proposed
- **Increment:** 7.72
- **Date:** 2026-12-19
- **Supersedes:** none

**Context.** The server grants privileges through roles (AUZ-02, DD-300). The team chose a new role
for type aliases rather than reusing `atlas-types` or `atlas-admin`.

**Decision.** Add the role `atlas-aliases` with four Aurelius-only privileges: `TYPE_ALIAS_READ`,
`TYPE_ALIAS_CREATE`, `TYPE_ALIAS_UPDATE`, and `TYPE_ALIAS_DELETE`. With tenancy off it is a client role
of the Atlas client; with tenancy on it is the tenant group `/atlas-aliases`. Tenant administrators get
the group; stewards and scientists do not. Every route checks its privilege.

**Reason.** A dedicated role lets the team choose who manages aliases without handing out
`atlas-types`, which changes every kind of type, or `atlas-admin`, which grants export, import, purge,
and audits. The role follows the same pattern as `atlas-classifications` (DD-1009).

**Alternatives.** Reuse `atlas-types`: refused, it grants every type change. Reuse `atlas-admin`:
refused, it grants export, import, purge, and audits. Reuse `atlas-classifications`: refused, the team
chose a separate role.

### DD-1037. Aliases are compared case-insensitively

- **Status:** Proposed
- **Increment:** 7.72
- **Date:** 2026-12-19
- **Supersedes:** none

**Context.** An alias is author text shown on a badge (MMS-09). Two aliases that differ only in case
would read as the same name to a person.

**Decision.** The document id is the base type and the alias trimmed and lower-cased. A create of an
alias whose lower-cased form already exists in that base type answers 409 `AURELIUS-409-00-003`. The
stored text keeps the case the admin typed. Rename and delete address the entry by its UUID.

**Reason.** The lower-cased id makes the uniqueness check a single document create, with no search
and no race. The stored text keeps the admin's spelling for display.

**Alternatives.** Compare case-sensitively: refused, `Kafka Topic` and `kafka topic` would both exist
and read as duplicates. Store only the lower-cased text: refused, the badge would lose the admin's
capitalisation.

### DD-1047. Vocabulary GUIDs are compared case-insensitively in canonical lower-case form

- **Status:** Proposed
- **Increment:** 7.72
- **Date:** 2026-12-21
- **Supersedes:** none

**Context.** A vocabulary entry's public identity is a UUID, and `validate_guid` accepts upper-case
UUID text (DV-161/DV-162). Path GUIDs, stored `attributes.typeAlias` values, and facet or filter
values can therefore arrive in any case, while the vocabulary itself stores lower-case GUIDs.

**Decision.** Vocabulary GUIDs are compared case-insensitively in canonical lower-case form:
`str(UUID(value))` for UUID text, the input unchanged when it is not UUID text. The alias store's
GUID lookup, the view derivation and search comparisons, and the webapp's GUID comparisons all use
that form.

**Reason.** A GUID names one vocabulary entry whatever case it arrives in, so an upper-case path
GUID, stored attribute, facet bucket or filter still resolves the same entry.

**Alternatives.** Compare case-sensitively: refused, the same entry would be missed or counted
twice. Rewriting every stored value on write: refused, existing stored values keep their case and
no migration is in scope.

### DD-1048. Rename rolls back the new key and GUID lookup reports duplicate GUIDs

- **Status:** Proposed
- **Increment:** 7.72
- **Date:** 2026-12-21
- **Supersedes:** none

**Context.** A rename writes a new document key before removing the old one. If the old-key delete
fails, the new key can be left behind with the same GUID. A GUID lookup can also return an arbitrary
hit when more than one entry carries that GUID.

**Decision.** A rename writes the new key, removes the old key, and rolls back the new key if the old
cannot be removed. A GUID lookup orders hits deterministically and reports duplicate GUIDs.

**Reason.** A failed rename must not leave two entries with one public identity or an orphan new key.
A deterministic lookup makes the stored entry unambiguous, and duplicate GUIDs are an internal
consistency failure rather than an arbitrary choice between entries.

**Alternatives.** Leave the new key when the old-key delete fails: refused, it leaves duplicate GUIDs
and an orphan. Choose the first GUID hit: refused, the choice depends on index order and hides a
corrupt vocabulary. Retry the old-key delete indefinitely: refused, a persistent failure would block
the rename without resolving the inconsistency.
