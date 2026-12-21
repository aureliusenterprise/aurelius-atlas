# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). Their
[rules](../../../../../docs/architecture/conversion/design-log.md#rules) still apply: an accepted entry is
never edited except its status line, and a changed decision is a new entry that supersedes the old one.

## Entries

### DD-1042. The Python client mirrors the type alias vocabulary

- **Status:** Proposed
- **Increment:** 8.26
- **Date:** 2026-12-20
- **Supersedes:** none

**Context.** The server added the tenant's curated type alias vocabulary (7.72) and
the Angular data-access library added `TypeAliasesService` (7.73). The Python
`AtlasClient` had no resource for the four routes.

**Decision.** Add `AtlasClient.type_aliases` with `list`, `create`, `rename` and
`delete`, and add the client-owned `TypeAlias`, `TypeAliasAnswer`,
`TypeAliasRequest` and `TypeAliasRenameRequest` models in
`aurelius_atlas_server_client/aurelius.py`.

**Reason.** The client library is the Python twin of the Angular data-access
library (DD-203). The alias shapes are Aurelius-native, so they follow DD-562's
precedent: the client states its own wire models rather than importing the server
app.

**Alternatives.** Parse the answers as plain dictionaries: refused, because every
client answer arrives as a model. Move the models into `aurelius-atlas-model`:
refused, because the model library is the Apache Atlas wire contract and the alias
vocabulary is Aurelius's own.

**Consequences.** The client exports the four models and the `TypeAliasesApi`
resource. The server's routes remain the source of truth for paths and validation.
