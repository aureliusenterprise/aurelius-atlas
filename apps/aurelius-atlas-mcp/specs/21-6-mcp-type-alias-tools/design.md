# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). Their
[rules](../../../../docs/architecture/conversion/design-log.md#rules) still apply: an accepted entry is
never edited except its status line, and a changed decision is a new entry that supersedes the old one.

## Entries

### DD-1043. MCP alias writes use the dedicated `atlas-aliases` role

- **Status:** Proposed
- **Increment:** 21.6
- **Date:** 2026-12-20
- **Supersedes:** none

**Context.** The server gates every type alias route on `atlas-aliases` (7.72,
TAL-06). The MCP write gate currently checks only `atlas-write` (MCP-11).

**Decision.** Add `may_manage_type_aliases` and an `alias_role` setting defaulting
to `atlas-aliases`. The three alias write tools refuse before any upstream call
unless the caller carries that role. `list_type_aliases` remains a read tool and
forwards the caller's token to the server, which enforces `TYPE_ALIAS_READ`.

**Reason.** Reusing `atlas-write` would let a caller without `atlas-aliases` reach
the server and receive a 403, and would misstate the server's authorization model.
The dedicated role matches TAL-06 and the webapp's `canManageTypeAliases` gate.

**Alternatives.** Gate alias writes on `atlas-write`: refused, because the server
does not grant alias privileges to that role. Gate alias reads on `atlas-aliases`
in MCP: refused, because the server already enforces the read privilege and the
existing read tools do not pre-check roles.

**Consequences.** The MCP app advertises sixteen tools. The alias write tools
require `atlas-aliases`; the existing entity write tools still require
`atlas-write`.
