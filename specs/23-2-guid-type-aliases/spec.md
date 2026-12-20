# 23.2 Store type aliases as vocabulary GUIDs

- **Status:** in progress
- **Pull request:** –
- **Records:** DD-1044, DD-1045, DD-1046; relies on 7.72, 7.73, 8.26, 13.1a and 13.3.

## Scope

The tenant already has a type alias vocabulary whose entries have GUIDs. This increment makes
that GUID the stored identity of an entity's `typeAlias` attribute. Scanners resolve or create
the aliases they need. The view doors resolve stored GUIDs to display text. The editor saves the
GUID of the selected vocabulary entry.

This increment also covers the existing Kafka and database scanners. It does not migrate old
entities that already contain text aliases, and it does not delete vocabulary entries.

## Semantics

| Id     | Rule                                                                                                                                                                                                                                                                 |
| ------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| TGA-01 | A scanner stores the GUID of a vocabulary entry in `attributes.typeAlias`, not the alias text.                                                                                                                                                                       |
| TGA-02 | A real scanner run finds an existing entry by base type and case-insensitive alias, or creates it through `POST /api/aurelius/v1/type-aliases`. A create conflict is resolved by reading the vocabulary again. A dry run writes nothing and calls no vocabulary API. |
| TGA-03 | The Kafka scanner uses `Kafka Cluster` for `m4i_collection` and `Kafka Topic` for `m4i_dataset`. The database scanner uses `Database Schema` for `m4i_collection` and `Database Table` for `m4i_dataset`.                                                            |
| TGA-04 | A view or card answers `typeAlias` as the vocabulary's current display text when the stored value is a known GUID. Legacy text values remain readable. An unknown GUID answers no display alias. The stored `attributes.typeAlias` remains the GUID.                 |
| TGA-05 | The editor displays vocabulary labels and saves the selected entry's GUID. A current value that is absent from the vocabulary remains an option so an edit does not discard it.                                                                                      |
| TGA-06 | An alias facet returns the display label in `value` and the stored GUID in `guid`. A filter accepts a GUID or legacy display text. Legacy text expands to its vocabulary GUID while retaining the legacy value so old entities still match.                          |

## Java origin

Apache Atlas has no curated type alias vocabulary. The vocabulary and its GUID identity are
Aurelius additions from increment 7.72.

## Deviations

DV-219 records that entity `typeAlias` attributes now refer to vocabulary entries instead of
being independent display strings. Existing text values remain readable while they are not GUIDs.

## Acceptance

- Scanner unit tests prove alias creation, GUID storage and dry-run behavior.
- Core and server view tests prove GUID-to-label resolution and alias facet/filter behavior.
- Webapp tests prove that the editor shows labels and saves GUIDs.
- Run the targeted scanner, core, server-client and webapp tests.
