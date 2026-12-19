# Data Lifecycle Management

This page describes the lifecycle of a data asset in the catalogue: discovery and registration, staying
current, sharing with the right people, and safe retirement. In system terms, it describes how catalogue
data enters Aurelius Atlas, where it lives, how it is processed and shared, and how it is retired. The
rules themselves live in the increment [semantics specs](../conversion/increments/index.md). These pages
assemble the rules into the lifecycle view.

| Page                                  | Scope                                                                | Written by              |
| ------------------------------------- | -------------------------------------------------------------------- | ----------------------- |
| [Data Collection](data-collection.md) | Ingestion: entity/typedef create and update, bulk, headers           | 2.4 (entity write REST) |
| [Data Storage](data-storage.md)       | One search store as system of record: layout, identities, versioning | written (0.2/1.4/2.2)   |
| [Data Processing](data-processing.md) | Classification propagation, audits, cascades                         | 3.2–3.5                 |
| [Data Sharing](data-sharing.md)       | Export ZIP, import, migration of an existing Atlas                   | 6.3                     |
| [Data Archiving](data-archiving.md)   | The lifetime of every kind of data; delete and purge; snapshots      | written (6.4d)          |

??? QUESTION "Most of these pages are Planned — where are the rules today?"

    In the increment specs, which are written with the code and are the authority
    ([semantics specs](../conversion/increments/index.md)). A lifecycle page assembles rules that
    already exist into the lifecycle view once the increment that fills it lands; until then the
    `Planned` marker names the increment to read instead.
