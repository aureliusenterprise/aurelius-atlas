# 21.8 Design decisions

## DD-1064 — The app asks the server whether tenancy is on

- **Status:** proposed
- **Date:** 2026-12-23
- **Relates to:** MCP-53, MCP-57, TNW-01, DD-636

The gates must know whether tenancy is on, and which organization and realm role mark an operator. Only the
server's chart carries that switch (`atlas-server.tenancy`).

The app reads the server's `GET /api/aurelius/v1/tenancy`, the answer the webapp reads before it signs in
(DD-636), and keeps it for a minute. The reasons:

- One switch. A second `tenancy.enabled` in the MCP chart could disagree with the server's, and a gate that
  disagrees with the server refuses what the server allows, or the reverse.
- The answer needs no token and holds nothing a token doesn't carry (TNW-01), so reading it adds no
  credential to the app (DV-208 stands).
- A minute bounds the extra calls to one per minute per replica, and tenancy changes only with a redeploy.

**Alternatives.** A tenancy setting in the MCP chart, joined from the umbrella's server value: two places to
keep in step, and the standalone stack and Compose would need it too. Reading tenancy from the token alone (an
`organization` claim present): a tenancy-off install whose webapp asks for the organization scope would gate on
groups the server ignores.

**Consequences.** If the server cannot answer, write and alias tools refuse with an error naming it. A write
would fail at the server in that state anyway.

## DD-1065 — The gate mirrors the server's tenant rule; the server stays the judge

- **Status:** proposed
- **Date:** 2026-12-23
- **Relates to:** MCP-55, MCP-56, MCP-11, TEN-05, TEN-06

The app could forward every write and let the server refuse it. It gates first because MCP-11 promises a
refusal before any catalogue call, with a message that names the missing right, which a model can act on
better than an HTTP 403.

The gate reads the tenant's groups by the server's rule (TEN-02, TEN-05, TEN-06), as the webapp's
`tenancy.ts` does: one organization, its top-level groups among the six roles, an operator capped at read
outside the operator organization. Provisioning (TEN-04) is not checked here: the app cannot see the
provisioned list, and the server refuses an unprovisioned tenant on the forwarded call.

**Consequences.** The rule now lives in three places: the server, the webapp, and the app. The tests pin the
shapes the server's tests pin, so a change to the rule fails here too; the server's answer still decides
every call the gate lets through.
