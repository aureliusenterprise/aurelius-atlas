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

- **Status:** Superseded by DD-1049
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

### DD-1049. UUID-shaped legacy aliases remain readable

- **Status:** Proposed
- **Increment:** 23.2
- **Date:** 2026-12-21
- **Supersedes:** DD-1045

**Context.** DD-1045 treats every UUID-shaped stored alias as a GUID and hides one absent from the
vocabulary. Existing entities can instead carry legacy display text with that shape, and no migration
is in scope.

**Decision.** A UUID-shaped stored alias absent from the vocabulary is legacy display text and remains
readable; only a value that resolves to a vocabulary entry in the entity's type hierarchy is treated as
a GUID. A vocabulary GUID present but outside that hierarchy answers no display alias and produces no
facet row rather than legacy text. Legacy facet rows use their exact stored text as identity, so values
differing only by case remain separate rows. Views, cards, facets, filters, and the webapp keep legacy
stored text readable, while a known vocabulary GUID still resolves to its current label. A filter value
that is a known inapplicable GUID keeps its canonical and stored forms and still expands applicable
alias-label candidates. When no vocabulary is supplied, UUID-shaped values answer no display alias and
are omitted from facets.

**Reason.** Legacy aliases must not disappear merely because their text happens to have UUID shape.
Resolving by vocabulary membership preserves both old entities and stable GUID identity.

**Alternatives.** Hide every unknown UUID-shaped value: refused, it makes legacy aliases unreadable.
Treat UUID shape alone as proof of a GUID: refused, it hides legacy text. Migrate existing values:
refused, no migration is in scope.

### DD-1050. The view layer caches the tenant vocabulary by generation

- **Status:** Proposed
- **Increment:** 23.2
- **Date:** 2026-12-21
- **Supersedes:** none

**Context.** View reads, writes, and searches need the tenant vocabulary to resolve stored GUIDs. Reading the
whole vocabulary for every such request repeats the same paginated search. A cache must also notice a write
made through another `TypeAliasStore` instance using the same tenant index.

**Decision.** Each `TypeAliasStore` keeps its own vocabulary snapshot. A reserved generation document in that
tenant's existing `type-aliases` index carries an opaque value; vocabulary searches exclude it, and its
sequence number and primary term form the generation. Every create, rename, and delete advances the generation
before and after the write, and `cached()` reloads the snapshot when the generation changes. The view routes
use `cached()` only when `TYPE_ALIAS_READ` is granted; otherwise they pass no vocabulary (`None`) and keep
their existing authorization checks, so UUID-shaped stored aliases are not shown as raw legacy text.

**Reason.** The generation belongs to the tenant index, so independent stores and processes sharing that index
invalidate one another without sharing vocabulary entries. A per-store snapshot avoids a global cross-tenant
cache, and the generation check around a paginated load prevents caching a mixed snapshot.

**Alternatives.** A process-local cache without a shared generation: refused, another instance's write would
leave it stale. A TTL: refused, it can serve stale vocabulary after a write. A deployment-wide vocabulary
cache: refused, it would mix tenants. A separate generation index: refused, it would add index lifecycle and
provisioning scope to this increment.

### DD-1051. Alias filter expansion follows the enclosing type

- **Status:** Proposed
- **Increment:** 23.2
- **Date:** 2026-12-21
- **Supersedes:** none

**Context.** Alias filters can nest under `all`, `any`, and `none`, and a filter object can carry its own
`typeName`. Expanding a legacy alias without that enclosing type would add vocabulary GUIDs for other types
and make the filter match entities it should not.

**Decision.** Alias filter expansion is scoped by the enclosing `typeName` through `all`, `any`, and `none`.
A string `typeName`, or a one-element list containing one string, scopes the filter object and its nested
clauses; a child with its own `typeName` overrides the inherited type. When a conjunction has no own or
inherited `typeName` and exactly one sibling branch under its `all` names a type, that type scopes the
conjunction and its other branches. Legacy values remain retained beside the applicable vocabulary GUIDs.

**Reason.** The type restriction is part of the same filter conjunction, so alias expansion must not broaden
it to another type's vocabulary entry.

**Alternatives.** Expand every same-text alias regardless of type: refused, it makes the filter over-broad.
Ignore `typeName` inside `any` and `none`: refused, it loses the enclosing type's scope.

### DD-1054. The entity editor alias dropdown shows one option per label

- **Status:** Proposed
- **Increment:** 23.2
- **Date:** 2026-12-21
- **Supersedes:** none

**Context.** An entity can still carry legacy alias text. When that text equals a vocabulary alias label,
the dropdown would otherwise contain both the vocabulary row and a second row with the same label, making
the two saved values indistinguishable to the person.

**Decision.** Build the dropdown with one row per label, preferring the vocabulary row. When the current
legacy value matches a vocabulary label, do not add a duplicate legacy row. Keep the current value in the
form model until the person explicitly picks a row, so an unrelated edit preserves it; explicitly picking
the vocabulary row saves that entry's GUID. A current value with no matching vocabulary label remains an
option.

**Reason.** One visible label avoids an ambiguous choice while preserving the stored legacy value during an
unrelated edit. Explicit selection still uses the vocabulary GUID, as DD-1046 requires.

**Alternatives.** Keep both rows with the same label: refused, the person cannot tell which value will be
saved. Drop the current value when its label matches: refused, an unrelated edit could discard it. Give the
legacy row a separate label: refused, the confirmed decision is one option per label.

### DD-1055. A real scan requires a vocabulary door

- **Status:** Proposed
- **Increment:** 23.2
- **Date:** 2026-12-21
- **Supersedes:** none

**Context.** The scanner's catalogue door and its vocabulary door are separate contracts. A real scan must
resolve or create its aliases through the vocabulary, while a dry run writes nothing and must not call the
vocabulary API. Falling back to the catalogue door makes the required door implicit and lets a caller omit
the vocabulary contract.

**Decision.** A real scan requires an explicit `aliases` vocabulary door and raises a clear `ValueError` when
it is absent. A dry run requires no vocabulary door and makes no vocabulary calls. The CLI supplies
`client.type_aliases` for real scans; tests and other callers must supply the vocabulary door explicitly.

**Reason.** Alias identity belongs to the curated vocabulary, not to the entity bulk-write door. Making the
door explicit keeps real scans on that contract and keeps dry runs vocabulary-free.

**Alternatives.** Fall back to the catalogue door when it happens to implement `find_or_create`: refused,
because it hides a missing vocabulary contract and couples two different APIs. Require a vocabulary door for
dry runs too: refused, because a dry run writes nothing and needs no vocabulary access.

### DD-1056. A scan resolves only the aliases its tree carries

- **Status:** Proposed
- **Increment:** 23.2
- **Date:** 2026-12-21
- **Supersedes:** none

**Context.** A scanner currently resolves both vocabulary aliases before building its tree. When the
walk admits no topics, schemas, or tables, that can create vocabulary entries for entities the tree
will not contain.

**Decision.** A scan resolves only the aliases its tree will carry. Kafka always builds a Collection,
so it resolves the collection alias for every real scan, and resolves the dataset alias only when
topics are non-empty. The database scanner resolves the collection alias only when schemas are
non-empty and the dataset alias only when tables are non-empty. A scan with no collections or
datasets creates no vocabulary entries. Dry runs remain vocabulary-free, and a real scan still
requires the explicit vocabulary door.

**Reason.** Vocabulary entries represent aliases used by the tree; resolving unused aliases would
create entries without a corresponding entity and make no-op scans have side effects.

**Alternatives.** Resolve both aliases for every real scan: refused, it creates unused vocabulary
entries. Skip the vocabulary door requirement when the tree is empty: refused, DD-1055 keeps the
real-scan contract explicit. Resolve aliases after building the tree: refused, the GUIDs are needed
while the tree is built.
