# 21.8 The MCP write gates read the tenant's groups

- **Status:** in progress
- **Pull request:** pending
- **Records:** DD-1064, DD-1065 (relies on MCP-11, MCP-14, MCP-28, MCP-39, TEN-02..TEN-06, TNW-01, DD-564,
  DD-581, DD-636, ADR 063)

## Scope

With tenancy on, the server reads a caller's rights from the tenant's groups in the token's `organization`
claim, and client roles count for nothing (TEN-05). The MCP front door's write and type alias gates still read
client and realm roles only (MCP-11, MCP-28), so on a tenant install they refuse a person whose groups allow
the change. A person signed in through the Claude app could read but not write. This increment makes the
gates read rights the way the server does.

| Carrier                                          | What lands                                                   |
| ------------------------------------------------ | ------------------------------------------------------------ |
| `apps/aurelius-atlas-mcp/aurelius_atlas_mcp/`    | The tenancy reader, the tenant rule, the gates that use them |
| `apps/aurelius-atlas-mcp/tests/`                 | Tests that name MCP-53 to MCP-57                             |
| `apps/aurelius-atlas-mcp/README.md`, `AGENTS.md` | The gates' rule                                              |

| Not delivered                                         | It lands in                                             |
| ----------------------------------------------------- | ------------------------------------------------------- |
| A chart or Compose setting for tenancy in the MCP app | Not needed: the app asks the server (DD-1064)           |
| A gate on the read tools                              | Not planned: the server scopes every read to the tenant |

## Semantics

| Id     | Rule                                                                                                                                                                                                                                                                                                                |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| MCP-53 | Before a write or type alias tool decides, the app reads whether tenancy is on from the server's `GET /api/aurelius/v1/tenancy` (TNW-01), without a token, and keeps the answer for 60 seconds. The read is the only upstream call a refused tool makes.                                                            |
| MCP-54 | With tenancy off, the gates read roles as before: `realm_access.roles` and `resource_access.<role client>.roles` (MCP-11, MCP-28).                                                                                                                                                                                  |
| MCP-55 | With tenancy on, the caller's roles are the tenant's top-level groups among the six tenant roles: the token's `organization` claim must name exactly one organization, and its group `/<role>` grants `<role>` (TEN-02, TEN-05). Client and realm roles grant nothing.                                              |
| MCP-56 | With tenancy on, an operator (the realm role the server names as `operatorRole`) holds only `atlas-read` outside the server's `operatorOrganization`, so a write or alias tool refuses (TEN-06).                                                                                                                    |
| MCP-57 | With tenancy on, a token that names no organization or several is refused with a tool error that says so, before the catalogue sees the call; when the server's tenancy answer cannot be read, the tool error names the server as for any upstream failure (MCP-14), and the gate never falls back to client roles. |

## Java origin

Not a port. The MCP front door is Aurelius-only (ADR 072); the tenant rule is the server's own (15.1, TEN-02 to
TEN-06), which the webapp reads the same way (15.6, TNW).

## Deviations

None from Apache Atlas, which has no MCP front door and no tenants.

## Acceptance

`uv run pytest apps/aurelius-atlas-mcp/tests`: the tenancy reader, the tenant rule and the gates name MCP-53 to
MCP-57 through `@pytest.mark.covers`. On the AKS install, recorded in the PR: a person in spl-dev with the groups
`atlas-write` and `atlas-aliases` saves an entity and creates a type alias through the Claude app.
