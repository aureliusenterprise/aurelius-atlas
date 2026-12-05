# 7.63 The type facet offers the aliases a catalogue carries

- **Status:** in review
- **Pull request:** #528
- **Records:** DD-971 to DD-974 (here). New rule ids SDX-12, SDX-13 and SDX-14, and
  VSR-11 to VSR-13. Cites SDX-04/07 (the type facet's ticks and its seen set), SDX-10
  (the icon-map boundary, EDT-04/MMS-07), VSR-01 (a facet answered outside the index),
  VSR-04 (a tick filters the type and its sub types), MMS-09 (the card's `typeAlias`).

## Scope

A catalogue's entities carry their type's friendly name in the `typeAlias` attribute of
`m4i_referenceable` (MMS-09). The scanners write it: a Kafka topic is an `m4i_dataset`
whose alias is `Kafka Topic` (KSA-01), and a deployment adds more over time — `Postgres
Table`, and any other name it chooses. The results sidebar knows nothing of this. Its
type facet counts the raw `typeName`, so every dataset lands on one row labelled
_Dataset_ and a person cannot ask for the Kafka topics alone.

This increment gives the sidebar a row per alias, beside the type rows it has today:

```text
Dataset        (7)   ← every dataset, the two below included
Kafka Topic (Dataset)     (3)
Postgres Table (Dataset)  (2)
Data Domain    (4)
```

It delivers:

- The door counts a fifth facet, `typeAlias`, over the alias attribute and the type of
  the entities that carry it. It answers one entry per type and alias pair (VSR-11).
- The sidebar renders those entries as extra selectable rows, each labelled with its
  alias and the dictionary name of its type in parentheses (SDX-13).
- A tick of an alias row answers exactly the entities of that type carrying that alias;
  a tick of a type row still answers that type and its sub types, aliased entities
  included (SDX-14, VSR-04).
- A row per alias and type, never one merged row: two types that share an alias keep
  two ticks (SDX-13).

It does **not** deliver:

| Not delivered                                                   | Lands with                                             |
| --------------------------------------------------------------- | ------------------------------------------------------ |
| A change to the results card badge, which shows the alias alone | not planned (VSR-07 stands, DD-974)                    |
| A change to the details header or the editor's type badge       | nothing — both already print the display name (DD-974) |
| Alias rows for a type outside the icon map                      | not planned (SDX-10 extended, DD-973)                  |
| An alias chosen by type in the webapp's display map             | refused (DD-826)                                       |
| Aliases the door answers through the Apache Atlas wire or 11.4  | not planned — they belong to the view door alone       |

## Semantics

The alias attribute is an ordinary optional string, so it varies per entity and per
type. Each rule below states the door's answer or the sidebar's rendering; the door
answer is locale-free and the sidebar does all the naming (DD-136).

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| ------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| VSR-11 | The door accepts `typeAlias` as a facet name beside the four the sidebar asks (VSR-06). It counts, for every matched entity, the pair of its `typeName` and the value of the registry's `typeAlias` attribute, and answers one entry per pair as `{value, count, typeName}`: `value` is the alias, `typeName` the type whose entities hold it. An entity without the attribute, or with an empty one, is left out. The `typeName` facet's answer is unchanged (VSR-02). |
| VSR-12 | `typeAlias` is a door field whose path the registry resolves, the way `owner` resolves `Asset`'s owner attribute (VSR-01). Where no entity type defines the attribute, the name is still accepted and answers empty rather than refused. A filter of it names the alias as a whole value.                                                                                                                                                                               |
| VSR-13 | The door pages its pair count until a short page or five pages of pairs, then caps each pair row's entries at the asked size. The facet size a person asks for bounds the answer the same way `typeName`'s does (VSR-06).                                                                                                                                                                                                                                               |
| SDX-12 | The sidebar asks the five facets and renders the type rows it renders today, in answer order, followed by one row per alias entry. A type row and the alias rows of that type are separate rows whose counts overlap: the type row's count includes the entities the alias rows count, the way a folder's count includes its subfolders.                                                                                                                                |
| SDX-13 | An alias row's label is its alias as stored, followed by the dictionary display name of its type in parentheses: `Kafka Topic (Dataset)`, and `Kafka Topic (Dataset)` in Dutch, since an alias is author text and never translates (MMS-09). Two types sharing one alias keep two rows, each named by its own type, and each a separate tick. The alias row of a type the icon map does not name renders nowhere (SDX-10).                                              |
| SDX-14 | A tick of an alias row filters the entities of that type carrying that alias and nothing else. A tick of a type row filters as today: that type and its sub types, aliased entities included (VSR-04). The two kinds of tick combine with the other ticks in one search, and the seen-value rule keeps every row last shown with its last count (SDX-07).                                                                                                               |

## Java origin

This ports nothing. Apache Atlas 2.4.0 has no `typeAlias` attribute and no facet over
one; its `SearchAggregatorImpl` counts `__typeName`, `__state`, `Asset.owner` and
`ServiceType`, and the view door's facet machinery already ports that (SDX-01..09,
QSR-03/QSR-04). The alias itself is the Aurelius metamodel's (MMS-09, 18.1). The idea
is the legacy dashboard's, which shows an alias where the sidebar never offered one.

## Deviations

No new deviation. The door's answer for the four facets Apache Atlas counts stays whole,
so `deviations.md` gains no row and `java-map.md` no entry, the same posture DD-953 took
when it filtered the type facet in the webapp store instead of the door. The fifth facet
name joins the door's own surface beside `owner` and `serviceType`, which VSR-01 already
answers outside the index for the same reason: they count what the Atlas wire never held.

## Acceptance

- `libs/python/aurelius-atlas-core/tests/test__view_search.py` — the door answers
  `typeAlias` per pair, leaves an empty and a missing alias out, answers empty where the
  registry defines no alias attribute, and leaves the `typeName` answer whole (VSR-11,
  VSR-12, VSR-13).
- `libs/python/aurelius-atlas-store-es/tests/test__aurelius_atlas_store_es_fake.py` — the
  composite the pair facet rides on already pages its key combinations; the door's own
  paging sits on top of it, unmodified (VSR-13).
- `apps/aurelius-atlas-webapp/src/app/search/search.store.spec.ts` — an answer carrying
  alias entries renders the type rows then the alias rows with their qualified labels
  (SDX-12, SDX-13); two types sharing an alias keep two rows and two ticks; an alias of
  a type outside the icon map renders nowhere; an alias tick sends the pair filter and a
  type tick sends the pair of VSR-04 (SDX-14).
- `apps/aurelius-atlas-webapp/e2e/test__aurelius_atlas_webapp.py` —
  `test__facet_sidebar_filters_by_type` seeds two `m4i_dataset` entities with different
  aliases and one without, and pins the three rows, the qualified label in both locales,
  the overlap count, and the narrowed list on an alias tick.
- Run: `uv run pytest libs/python/aurelius-atlas-core/tests` and
  `nx test aurelius-atlas-webapp -c ci` (level 0 and 1), then
  `nx e2e aurelius-atlas-webapp` (level 2).
