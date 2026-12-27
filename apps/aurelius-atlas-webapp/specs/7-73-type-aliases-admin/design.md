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

### DD-1052. The server decides alias uniqueness and the webapp surfaces its refusal

- **Status:** Proposed
- **Increment:** 7.73
- **Date:** 2026-12-21
- **Supersedes:** none

**Context.** The webapp checks alias length and duplicates before a write. JavaScript string length
counts UTF-16 code units, while the server's Python `len` counts Unicode code points. The webapp's
`toLowerCase` duplicate check is advisory; the server remains authoritative for `casefold()` uniqueness.

**Decision.** The server decides alias uniqueness and validation. The webapp's duplicate check remains
advisory, its length check counts Unicode code points (`[...trimmed].length`), and alias create, rename,
and delete failures with 400 or 409 show the server's `errorMessage`; other failures use the existing
generic line.

**Reason.** Code-point length matches the server for astral characters, and showing the server's refusal
keeps its explanation visible instead of replacing it with a generic save or delete failure. Keeping
normalization advisory avoids making the webapp's case mapping a second authority.

**Alternatives.** Make the webapp's duplicate check authoritative: refused, it would diverge from the
server's `casefold()` uniqueness. Switch the server to `lower()`: refused, the server remains authoritative
and no server change is in scope. Show only a generic failure: refused, it hides the server's explanation.

### DD-1053. The routed alias editor shows a not-found state when the route GUID is absent

- **Status:** Proposed
- **Increment:** 7.73
- **Date:** 2026-12-21
- **Supersedes:** none

**Context.** A deep link to the routed alias editor can name a GUID that is no longer in the vocabulary,
for example after the entry was deleted in another tab. The editor must not open an empty edit dialog or
offer a rename or delete for an entry it cannot resolve.

**Decision.** In edit mode, once the vocabulary has loaded and the route GUID has no matching entry, show a
not-found state instead of the dialog. Do not offer rename or delete for that missing entry. Create mode is
unchanged.

**Reason.** A missing route entry is a not-found condition, not an empty alias draft. Keeping the dialog and
its write controls out of that state prevents an invalid rename or delete and makes the reason visible.

**Alternatives.** Open the empty dialog and let the server refuse the write: refused, it hides the missing
entry behind a generic validation failure. Close the outlet without a message: refused, it gives no
explanation for the failed deep link.

### DD-1088. Optional alias fields can select no alias

- **Status:** Proposed
- **Increment:** 7.73
- **Date:** 2026-12-27
- **Supersedes:** none

**Context.** The Type alias dropdown in the entity editor hides its empty placeholder. After an alias
is selected, the person cannot select no alias again.

**Decision.** The shared select gains a `clearable` input. It shows the existing placeholder as a
visible empty option only when enabled. The entity editor enables it for optional Type alias fields
and labels it “No type alias”. Choosing it writes an empty value, and the existing save merge removes
the stored alias. Required fields and other selects keep the hidden placeholder and its original
message. An empty vocabulary remains disabled.

**Reason.** The empty choice belongs to the optional alias field, so other selects keep their existing
behavior. The select keeps one placeholder, and the existing save path already removes an empty
attribute.

**Alternatives.** Add a synthetic alias row: refused, it duplicates the shared placeholder and can
confuse legacy values with the same label. Unhide the placeholder for every select: refused, it makes
required and unrelated selects clearable.
