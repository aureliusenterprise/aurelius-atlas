# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). The
[rules](../../../../docs/architecture/conversion/design-log.md#rules) of the design log apply: an
accepted entry is never edited except its status line, and a changed decision is a new entry that
supersedes the old one.

## Entries

### DD-971. The door counts the alias beside the type, and the webapp does the naming

- **Status:** Proposed
- **Increment:** 7.63
- **Date:** 2026-12-05
- **Supersedes:** –

**Decision.** The view door (`view_search.py`) answers a fifth facet name, `typeAlias`, as one entry
per `typeName` and alias pair: `{value, count, typeName}`. The webapp store
(`search.store.ts`) turns those entries into rows and does all the naming.

**Reason.** The pair is the smallest fact that answers both questions the sidebar asks: which alias
exists, and which type it belongs to. Neither half is enough. A door that answered only the alias
could not name the type in the label, could not apply the icon-map boundary of SDX-10, and could not
build a filter that stays inside one type. A webapp that counted the pairs itself would need every
matched entity, not a page of ten. Naming stays in the webapp because the dictionary lives there and
the door's answer is locale-free (DD-136).

**Alternatives.** _Answer the alias alone._ It loses the type, so SDX-10 and the qualified label
become impossible. _Count the pairs in the browser._ The store holds ten cards, not the population.
_Resolve the label on the server._ The door has no dictionary and no locale, and would answer a
different string per request header, which the facet parity of the 14.x corpus does not model.

### DD-972. The alias path comes from the registry, not from a constant

- **Status:** Proposed
- **Increment:** 7.63
- **Date:** 2026-12-05
- **Supersedes:** –

**Decision.** The door resolves the alias index path by asking the registry which entity type defines
a `typeAlias` attribute, the way `door_fields` resolves `Asset`'s owner attribute today. Where the
registry defines none, the facet name is still accepted and answers empty.

**Reason.** The attribute is inherited from `m4i_referenceable`, so its search field is qualified by
the type that defines it. A hard-coded path breaks the moment a deployment moves the attribute to
another type, and breaks quietly: the facet answers empty and the sidebar simply shows no alias rows.
The owner facet already settled this shape (VSR-01, DD-599) and its answer-when-absent posture keeps
a registry without the attribute working rather than refusing.

**Alternatives.** _Hard-code the path._ It is shorter and wrong for a changed metamodel. _Ask the
index for the field._ That makes the door's answer depend on which entities were written first, and
gives a facet whose presence changes over time.

### DD-973. One row per alias and type, and the icon map still decides

- **Status:** Proposed
- **Increment:** 7.63
- **Date:** 2026-12-05
- **Supersedes:** –

**Decision.** Every pair gets its own row and its own tick, so two types that share one alias show two
rows. A row whose type the icon map does not name renders nowhere, extending SDX-10's boundary to the
alias rows.

**Reason.** Each row names its own type in the parenthetical, so two rows sharing an alias still read
differently and each tick means exactly one clause. Merging them would need a label joined from two
display names or a row that hides what it filters, and a person who ticks one alias and gets two
unrelated types cannot predict the answer. Keeping the boundary at icon-map membership means the
sidebar offers exactly the types a person can create (EDT-04, MMS-07) and nothing else, including no
row for an aliased base-model type.

**Alternatives.** _Merge by alias._ It was the first design and it was rejected: with the qualified
label the merge buys no space and costs one predictable tick. _Merge by label._ Rejected on the same
day for a harder reason, since a label is translated and the row set would change when a person
switches locale. _Show an alias row when any of its types is in the map._ Rejected because it lets a
base-model type back into the sidebar through its entities.

### DD-974. The card badge keeps its plain alias, and only the sidebar qualifies

- **Status:** Proposed
- **Increment:** 7.63
- **Date:** 2026-12-05
- **Supersedes:** –

**Decision.** The parenthetical is the dictionary display name of the type, `Kafka Topic (Dataset)`,
and only the facet row gains it. The results card badge keeps the alias alone (VSR-07, 7-21a), and the
details header and the editor's badge keep passing the display name they already pass (DD-379).

**Reason.** A facet row is a filter choice among siblings, so naming what one tick covers is the
point of the row. A card badge names one entity, which the row's own title and properties already
name, and the legacy card's shape is the look the 7.21 series pinned. The two badge surfaces a person
opens an entity in already show the base type in parentheses, so the qualified form the reviewer asked
for exists where a person decides what a type is.

**Alternatives.** _Qualify the card badge too._ Rejected by the reviewer for this increment. It would
amend 7-21a's documented card look and need Storybook visual pins, which is a second change in the
body of a facet increment. _Print the raw type in the parenthetical._ That matches the badges' current
suffix, but `Kafka Topic (m4i_dataset)` reads as a wire name to a person who never sees one, and the
dictionary already holds the friendly spelling.
