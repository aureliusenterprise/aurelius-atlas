# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). Their
[rules](../../../../docs/architecture/conversion/design-log.md#rules) still apply: an accepted entry is
never edited except its status line, and a changed decision is a new entry that supersedes the old one.

## Entries

### DD-1038. The Type aliases tab reads the root store

- **Status:** Proposed
- **Increment:** 7.73
- **Date:** 2026-12-19
- **Supersedes:** none

**Context.** The admin panel's Type aliases tab manages the tenant's curated alias vocabulary (7.72).
The entity editor's Type alias field offers the same vocabulary.

**Decision.** A root-scoped `TypeAliasesStore` holds the tenant's alias entries. The admin tab and the
entity editor read it. It reads once per page load, refreshes after every create, rename, or delete,
and clears on sign-out (CCH-04, DD-918).

**Reason.** One store keeps one answer for both screens, so an alias added in the admin tab shows in
the editor without a reload. The store holds tenant data, so it joins the sign-out list.

**Alternatives.** Read the vocabulary in each screen: refused, it repeats the read and the refresh
rule. Keep the vocabulary in the admin tab's component store: refused, the editor cannot see it.

### DD-1039. The editor's Type alias field offers the vocabulary and keeps the current alias

- **Status:** Superseded by DD-1041
- **Increment:** 7.73
- **Date:** 2026-12-19
- **Supersedes:** none

**Context.** The entity editor renders the `typeAlias` attribute as a plain text input (EDT-03). The
team wants the field to offer the curated vocabulary.

**Decision.** The `typeAlias` attribute gets its own field kind, `typeAlias`. The field renders a text
input with the aliases for the entity's base type as suggestions. The entity's current alias stays
valid even when it is not in the vocabulary. The editor reads the vocabulary only when the form has a
Type alias field.

**Reason.** A scanner writes aliases the vocabulary may not list (KSA-01, DV-192). Keeping the current
alias valid lets an edit save without forcing the admin to add the alias first. Reading the vocabulary
only when the field exists keeps a type without a Type alias field from asking for it.

**Alternatives.** A select over the vocabulary only: refused, it would drop an alias the vocabulary
does not list. A plain text input with no suggestions: refused, the team asked for the vocabulary to
be offered.

### DD-1041. The editor's Type alias field is a dropdown

- **Status:** Proposed
- **Increment:** 7.73
- **Date:** 2026-12-20
- **Supersedes:** DD-1039

**Context.** DD-1039 rendered the Type alias field as a text input with a datalist. The team wants a
dropdown over the valid aliases for the entity's base type.

**Decision.** The `typeAlias` field renders the ui-lib Select over the tenant's curated aliases for
the entity's base type. The entity's current alias stays valid even when it is not in the vocabulary,
so the dropdown includes it as an option. When no alias is available, the dropdown is disabled and
shows the localized empty message. The editor reads the vocabulary only when the form has a Type
alias field.

**Reason.** A dropdown makes the valid aliases visible and prevents typing an alias outside the
vocabulary. Including the current alias keeps a scanner-written alias editable without forcing the
admin to add it first.

**Alternatives.** Keep the text input with a datalist: refused, the team asked for a dropdown. A
dropdown over the vocabulary only: refused, it would drop an alias the vocabulary does not list.
