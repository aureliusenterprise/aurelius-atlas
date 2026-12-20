# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). The
[rules](../../docs/architecture/conversion/design-log.md#rules) apply: an accepted entry is never
edited except its status line, and a changed decision is a new entry that supersedes the old one.

## Entries

### DD-1044. Scanners store vocabulary GUIDs

- **Status:** Proposed
- **Increment:** 23.2
- **Date:** 2026-12-20

**Decision.** A real scan resolves each required alias through `AtlasClient.type_aliases` and
writes the returned entry's GUID. The client lists first and creates only when the alias is missing.
A duplicate response is resolved by listing again. A dry run writes no entities and calls no vocabulary API.

**Reason.** The vocabulary owns alias identity. Scanners must not create a second, independent text
value for the same alias.

**Alternatives.** Store text and resolve it at read time: this would make every write depend on the
current vocabulary spelling and would not use the entry's stable identity. A separate scanner-only
alias table: refused because the tenant vocabulary already owns the entries.

### DD-1045. The view layer resolves GUIDs for display

- **Status:** Proposed
- **Increment:** 23.2
- **Date:** 2026-12-20

**Decision.** View derivation accepts an optional GUID-to-label mapping. The server supplies the
tenant vocabulary when it answers reads, saves and searches. Legacy text values remain unchanged,
and unknown GUIDs produce no display alias. Alias facets return both
the display label and the GUID. Legacy text filters include the vocabulary GUID and the legacy value
so old entities still match.

**Reason.** The stored attribute must remain stable when an administrator renames an alias. Display
code must not need to duplicate that mapping in every screen.

**Alternatives.** Store display text in the entity: refused because a rename would then leave old
text behind. Require every client to fetch the vocabulary: refused because the view door already has
the tenant store and can answer consistently.

### DD-1046. The editor saves the selected GUID

- **Status:** Proposed
- **Increment:** 23.2
- **Date:** 2026-12-20

**Decision.** The editor's alias dropdown uses vocabulary labels as visible text and vocabulary GUIDs
as its values. The form saves the selected GUID. A current value missing from the vocabulary remains
an option so an unrelated edit does not erase it.

**Reason.** The person sees the alias name, while the saved entity keeps the vocabulary identity.

**Alternatives.** Save the label and resolve it on the server: refused because two names can change
independently and the saved value would no longer identify one entry. A free-text alias field:
refused because it bypasses the curated vocabulary.
