# 21.6 MCP type alias tools

- **Status:** in progress
- **Pull request:** —
- **Records:** MCP-39; cites 21.1 (MCP-01..MCP-16), 7.72 (TAL-02..TAL-06, TAL-10), and DV-218.

The server's curated type alias vocabulary (7.72) is not reachable through the MCP
front door. This increment adds the four alias tools and gates alias writes on the
dedicated `atlas-aliases` role.

## Scope

In scope:

- `list_type_aliases`, `create_type_alias`, `rename_type_alias` and
  `delete_type_alias` in `aurelius_atlas_mcp/tools.py`.
- The `atlas-aliases` role gate for alias writes in `aurelius_atlas_mcp/auth.py`.
- The `alias_role` setting in `McpSettings` and its wiring in `create_app`.

Out of scope:

- Server behaviour (TAL-01..TAL-06, TAL-10 stay in the server's spec, cited not
  restated).
- The webapp Type aliases tab and editor picker (7.73).

## Semantics

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| ------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| MCP-39 | The MCP surface advertises `list_type_aliases`, `create_type_alias`, `rename_type_alias` and `delete_type_alias`. `list_type_aliases()` answers the tenant's aliases as compact `{guid, type_name, alias}` entries. `create_type_alias(type_name, alias)` and `rename_type_alias(guid, alias)` answer the added or renamed alias; `delete_type_alias(guid)` answers `{guid, deleted: true}`. Alias writes refuse before any upstream call unless the caller carries `atlas-aliases` in `realm_access.roles` or `resource_access.<role_client>.roles`; an empty `alias_role` disables the gate. Every call forwards the caller's own bearer token (MCP-03). |

## Java origin

Not a port. Apache Atlas has no curated type alias vocabulary or MCP server
(DV-218, DV-208).

## Deviations

None new. DV-218 covers the server surface and DV-208 covers the MCP posture.

## Acceptance

- `apps/aurelius-atlas-mcp/tests/test__app.py` asserts the sixteen advertised tools.
- `apps/aurelius-atlas-mcp/tests/test__tools_read.py` asserts `list_type_aliases`.
- `apps/aurelius-atlas-mcp/tests/test__tools_write.py` asserts the three alias writes
  and the `atlas-aliases` refusal.
- Run: `uv run pytest apps/aurelius-atlas-mcp/tests`.
