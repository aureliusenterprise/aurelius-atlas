# 10.22 Keycloak reaches the identity providers it brokers

- **Status:** in review
- **Pull request:** [#551](https://github.com/aureliusenterprise/aurelius-atlas/pull/551)
- **Records:** no new ADR. DD-1028 in [design.md](./design.md).

## Scope

A tenant's organization can sign its people in through the company's own identity provider: Keycloak
brokers the sign-in, and the person never gets a Keycloak password. The first such link, `spl-dev` to the
AureliusEnterprise Entra ID, showed that a brokered sign-in cannot finish on a cluster. Its last step is
Keycloak's own call to the provider, the code-for-token exchange, and the namespace's egress deny (10.19)
drops it.

This increment delivers:

- an opt-in egress rule in the `atlas-keycloak` chart: 443/TCP from the Keycloak pods to public addresses,
- the setting `KEYCLOAK_IDP_EGRESS` in `helm/bin/deploy-aks.sh` and its `aks.env`,
- the user guide [Sign In to a Tenant with Entra ID](../../../../docs/user-guide/tenant-sign-in-entra-id.md).

This increment does not deliver:

- an allow-list of a provider's addresses. A provider is a DNS name whose addresses change, as Grafana's
  plugin catalog is (DD-969),
- the provider or its link in the realm asset: each install links its own tenants' providers, by hand or
  through the Admin REST API, as the guide shows,
- a way for a tenant administrator to add a provider: it needs a realm-wide right (DD-602).

## Semantics

| Id      | Rule                                                                                                                                                                                                                                                                                                                                                                           |
| ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| CHT-172 | With `networkPolicy.egress.identityProviders.enabled` true, the chart renders the policy `<fullname>-identity-provider-egress`: it selects the Keycloak pods by the chart's selector labels and admits 443/TCP to `0.0.0.0/0` except `networkPolicy.egress.identityProviders.except`, by default the RFC 1918 ranges and `169.254.0.0/16`. Off by default, it renders nothing. |
| CHT-173 | The chart's `networkPolicy.enabled` gates the rule with the chart's ingress policies, and its name and selector follow the release's names.                                                                                                                                                                                                                                    |
| CHT-174 | Through the umbrella, the switch is `atlas-keycloak.networkPolicy.egress.identityProviders.enabled`. Turned on, the install's external egress is Grafana's catalog rule (CHT-159) and this rule, and no other policy changes.                                                                                                                                                  |

## Java origin

Not a port. Apache Atlas 2.4.0 ships no Keycloak and no network policies.

## Deviations

None against Apache Atlas. Against DD-968's "nothing dials out by default": none either, since the rule is
off by default; an install turns it on when one of its organizations signs in elsewhere.

## Acceptance

- `tests/test__charts_keycloak.py` asserts CHT-172 and CHT-173, `tests/test__charts_umbrella.py` CHT-174.
  Run with `uv run pytest tests/test__charts_keycloak.py tests/test__charts_umbrella.py -k identity_provider`.
- By hand, on the AKS install: with `KEYCLOAK_IDP_EGRESS=true` and `deploy-aks.sh apply`, the policy exists,
  Keycloak's pod reaches `login.microsoftonline.com:443` and not `169.254.169.254`, the hand-applied stopgap
  `atlas-keycloak-idp-egress-stopgap` is deleted, and a person of AureliusEnterprise signs in to `spl-dev`.
