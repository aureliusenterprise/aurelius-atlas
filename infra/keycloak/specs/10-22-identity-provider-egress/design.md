# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). Their
[rules](../../../../docs/architecture/conversion/design-log.md#rules) still apply: an accepted entry is
never edited except its status line, and a changed decision is a new entry that supersedes the old one.

## Entries

### DD-1028. Keycloak dials out to brokered identity providers on an opt-in, public-only 443 rule

- **Status:** Proposed
- **Increment:** 10.22
- **Date:** 2026-12-15
- **Supersedes:** none

**Context.** DD-968 found nothing in the release that dials out, and asked any later caller to name itself
and its destination in a DD. The caller is Keycloak. When an organization signs in through an external
identity provider, Keycloak exchanges the code the browser brings back for tokens at the provider's token
endpoint, and fetches the provider's key set to check the ID token. For Entra ID both live at
`login.microsoftonline.com`. On the AKS install, under the egress deny of 10.19, the connection hung until a
hand-applied policy opened 443 for the Keycloak pod.

**Decision.** The `atlas-keycloak` chart carries an egress rule for its own pods: 443/TCP to `0.0.0.0/0`
minus the private and link-local ranges, the shape of Grafana's catalog rule (DD-969). It is off by default
and an install turns it on with `networkPolicy.egress.identityProviders.enabled`, through
`KEYCLOAK_IDP_EGRESS` on AKS.

1. **The Keycloak chart owns it**, as the observability chart owns Grafana's: the rule selects one chart's
   pods, and that chart's `networkPolicy.enabled` already gates its other policies.
2. **Public minus private, not an allow-list.** A provider is a DNS name. Microsoft publishes Entra ID's
   addresses as a service tag that changes over time, and each further provider would add its own list.
   The except keeps the rule from opening a second east-west path or the cloud metadata server.
3. **Off by default.** A realm that brokers no provider calls nothing outside, so a stock install keeps
   exactly one external path, Grafana's, as DD-968 and DD-969 state.

**Alternatives.**

- `networkPolicy.egress.allowExternal` with Entra ID's addresses: it opens them to every pod of the
  namespace, and the addresses go stale.
- An egress gateway or proxy that allows the provider by name: precise, but a new workload for one call.
- On by default: every install would carry a public path that most never use.

**Consequences.** An install with a brokered provider gives the Keycloak pod a public 443 path to any
address, not only to its providers. Keycloak's own outbound calls are bounded by the realm's configuration,
which only Keycloak's administrator changes. The hand-applied stopgap on AKS is deleted once the release
carries the rule.
