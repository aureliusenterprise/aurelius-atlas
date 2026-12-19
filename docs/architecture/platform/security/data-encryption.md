# Data Encryption

This page answers where data is encrypted, from the data-protection record
([ADR 039](../../adr/039-data-is-protected-where-it-travels-and-where-it-rests.md)).
Whether a path is protected is answered from configuration, not by probing a
running system (that record's R5). This page names the rule for each path. The
component's design documentation names each setting.

## In transit (production)

Every path data travels on inside the system is TLS with certificate
verification, by role:

| Path                                       | Rule                                                                                                                                                                                                               |
| ------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Browser → catalogue service                | TLS with the deployment's own certificate; the E2E suite proves the served image over TLS                                                                                                                          |
| Service → search store                     | TLS only — plain endpoints are rejected by settings validation, before connecting                                                                                                                                  |
| Service → relational store (examples only) | TLS with full verification; the catalogue spine has no relational store (ADR 047)                                                                                                                                  |
| Service → signal collector                 | TLS; exporters trust the deployment's CA; the service leg (gRPC/HTTP) demands the shared ingest token (bearer), the browser leg demands the user's own Keycloak token, passed through the proxy untouched (DD-193) |
| Service → identity provider (token verify) | TLS issuer with CA trust in CI/E2E; the local browser path is the named relaxation below                                                                                                                           |

The components' design documentation lists the setting names, verification flags, and trust material
for each row ([server](../../../api-reference/apps/aurelius-atlas-server.md),
[store](../../../api-reference/libs/python/aurelius-atlas-store-es.md)).

## Proven in development and CI

The development and CI checks prove that these controls work. The store library rejects plain endpoints.
The dev store serves TLS only and is health-checked over it. The server's e2e runs the built image over
HTTPS against that store. The template examples' relational-store containers start with
TLS-only client authentication and connect with full verification. The per-command proofs are in
the slice READMEs under `infra/` and each project's `e2e/`.

## At rest

Encryption at rest is owned by the stores and is not configured in this repository. Deployments choose
store-level encryption (disk or volume encryption). Development data is disposable and carries no
at-rest guarantee.

## Named relaxation (development arrangement only)

Plaintext exists only in the development arrangement. Each occurrence is deliberate:

- A browser-facing development convenience listener on the identity provider.
- Plaintext developer-only surfaces on a developer machine.
- The E2E browser navigating with certificate verification skipped.

Each occurrence is recorded with its reason, its out-of-band verification, and the commands around it in
[TLS Certificates](../../../contributor-guide/tls-certificates.md#named-development-relaxations).

!!! IMPORTANT "A deployment replicates the posture, not the conveniences"

    Every production path is verified TLS. Each plaintext listener is development material. The repository
    comments name its reason and cite ADR 039. These listeners never travel to a deployment.
