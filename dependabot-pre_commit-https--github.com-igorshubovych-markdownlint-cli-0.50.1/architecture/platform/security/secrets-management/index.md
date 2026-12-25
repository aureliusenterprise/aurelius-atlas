# Secrets Management

This page gives the architecture view of secrets in Aurelius Atlas. The practitioner's walkthrough for generating your key, registering it, and re-encrypting is in the [Contributor Guide's Secrets Management](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/contributor-guide/secrets-management/index.md>).

## Production

The running system receives secrets the way it receives every setting: through the environment the deployment supplies at start-up ([configuration management](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/platform/delivery/configuration-management/index.md>)). The store password is a secret type and never appears in logs. Where those values live, such as an orchestrator secret store or a KMS, is the deployment arrangement's choice. The system asks for values, not for a vault ([ADR 018](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/018-settings-arrive-at-startup-through-one-channel/index.md>)).

- **Ownership**: operational secret handling, including rotation, loss, and break-glass, has a named owner and a rehearsed path ([ADR 028](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/028-operational-secret-handling-has-a-named-owner/index.md>)).
- **Pipeline boundaries**: CI token and secret handling follows the pipeline's declared scoping. Artifacts carry inventories so a leaked dependency is a lookup ([ADR 033](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/033-shipped-artifacts-carry-a-contents-inventory/index.md>)).
- **TLS material**: a deployment serves its own certificates. The repository's material is development-only ([TLS Certificates](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/contributor-guide/tls-certificates/index.md>)).

## Development and CI

Three rules keep developer secrets honest. The commands for each are in the [contributor guide's](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/contributor-guide/secrets-management/index.md>).

- **Ciphertext travels with the code** ([ADR 008](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/008-secrets-never-in-plaintext/index.md>)): each project's real settings are committed encrypted to a recipient list. Plaintext files carry dev defaults only. Ciphertext is the source of truth. An edit that is not re-encrypted is undone by the next CI run.
- **Keys are per person, not shared**: each developer holds their own key, and the recipient set is declared in version control. Adding a person is a key-list change. Removing one is rotation.

> [!NOTE]
>
> **Why keys per person, not one team key?**
>
> A shared key has to be replaced whenever anyone leaves. Every encrypted file must then be re-encrypted, and the team must know who still has the old copy. With per-person recipients, offboarding is removing one name from the recipient list and rotating. The departure *is* the rotation, with no secret to hunt down.

- **Decryption is a task dependency**: every run that reads configuration first decrypts, so a run either has its configuration before it starts or fails naming the key it needed. This is the loud failure ADR 018 requires.

> [!WARNING]
>
> **A fresh clone fails tests until your key is registered**
>
> Almost every `serve`, `test`, and `e2e` target first runs a decrypt step. Decryption only succeeds once your public key is on the recipient list. Until then, commands fail with a decryption error. This is expected, not a broken setup. The contributor guide walks through [registering your key](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/contributor-guide/secrets-management/index.md>).
