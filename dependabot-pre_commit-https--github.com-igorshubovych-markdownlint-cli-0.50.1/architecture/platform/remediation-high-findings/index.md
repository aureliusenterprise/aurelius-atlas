# Remediation Plan: High-Priority Atlas Findings

> [!NOTE]
>
> **Plan for approval, not yet the as-built**
>
> This page turns two open compliance findings into a sequence of pull requests. Nothing here is implemented. No page below describes behaviour that ships today.

The 2026-11-28 internal gap analysis raised 56 open findings for the Aurelius organization. Eleven are high priority. Two name Aurelius Atlas: **FND-002** (recovery excludes Keycloak identities) and **FND-014** (build and secret access share a trust boundary). Both are due **2026-12-18**. This plan gives each one a root cause, ordered steps, the file each step changes, a named owner role, and the evidence that closes it.

The other nine high findings are organization-wide or belong to MCIP. They are not this plan's scope, and one of them (FND-044, incident policy) blocks the full closure of FND-002. Section "What this plan does not close" says where that lands.

| Finding | Title | Kind | Due | Effort |
| --- | --- | --- | --- | --- |
| FND-002 | Atlas recovery excludes Keycloak identities | Major nonconformity | 2026-12-18 | L |
| FND-014 | Atlas build and secret access share a trust boundary | Major nonconformity | 2026-12-18 | M |

## Scope

| In scope | Out of scope | Why |
| --- | --- | --- |
| The Helm charts' backup story, `helm/`, `infra/` | New Atlas routes | Neither finding changes an answer the server gives |
| The self-hosted CI pool, `.github/workflows/` | MCIP, Probo, the nine other high findings | Separate product, separate plan |
| The operations pages in `docs/` | ADR changes | A new decision needs its own record, named in each finding |

## What the findings say

**FND-002.** [Backup & Restore](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/platform/resilience/backup-and-restore/index.md>) names the gap itself: the catalogue is snapshotted hourly, and Keycloak's users and credentials are not. The chart bundles a Postgres for Keycloak (`atlas-keycloak.postgres`, `infra/keycloak/helm/values.yaml`, a 5 Gi claim). [Disaster Recovery](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/platform/resilience/disaster-recovery/index.md>) repeats the gap in its last row. A restore of the catalogue into a new cluster therefore answers with the right entities and the wrong people: realm and clients come back from the chart's realm files, but accounts, passwords, groups and two-factor settings come back empty.

**FND-014.** `.github/workflows/ci.yaml` runs on the self-hosted pool (`runs-on: atlas-ci-shapea`, `infra/arc`). Three of its jobs pass `SOPS_AGE_KEY: ${{ secrets.AGE_SECRET_KEY }}` in a step `env`, so a job that builds and tests unreviewed code holds the key that decrypts every `.env.enc` in the repository. The same jobs hold `DOCKERHUB_USER` and `DOCKERHUB_PASSWORD`, and the runner pods are privileged. The published containers come from `.github/workflows/publish.yaml`, which runs on `ubuntu-latest`, never sees the age key, and only fires on a `v*.*.*` tag. The signing key is therefore already separated from the build path. The age key is not.

## Sequence

```
flowchart LR
  A["A. FND-002 probe"] --> B["B. Keycloak backup"]
  B --> C["C. Rehearsal"]
  A --> E["E. Key rotation"]
  D["D. CI least privilege"] --> E
```

A and D start at once. A tells B which backup shape is true. D must finish before E, because E removes a secret from the pool that D makes unnecessary. B must finish before C: a rehearsal proves nothing about a procedure that does not exist.

## FND-002: Bring Keycloak identities back

**Owner:** the maintainers team ([Operations Ownership](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/contributor-guide/operations-ownership/index.md>)). **Decision record:** a new ADR. It changes what the system promises about recovery, so [ADR 026](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/026-the-system-can-be-brought-back-from-a-named-snapshot/index.md>) is superseded or extended by it, never edited.

### Step A: Probe what the deployment holds today

Do this first. The answer decides step B, and it is cheaper than the fix.

1. In a dev stack, create a realm user with a password and a group membership that no realm file declares.
2. Restore the catalogue into a second cluster by [Backup & Restore](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/platform/resilience/backup-and-restore/index.md#into-a-new-cluster>).
3. Try to sign in as that user. Record the answer, with the command and the time.
4. Record which of these survive the restore, and which do not: the `aurelius-atlas` realm, the `master` realm's settings, realm roles, client secrets, user passwords, TOTP seeds, sessions, events.

Write the table at the bottom of [Backup & Restore](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/platform/resilience/backup-and-restore/index.md>). It replaces the single line that says "no: a named gap".

(Done on 2026-11-30. The probe ran against the dev Keycloak and its bundled Postgres. The table answers the question, and the last three rows are what step B had to fix.)

### Step B: Back up Keycloak's state

**Chosen: the database dump.** Recorded as DD-936 in `infra/keycloak/specs/10-16-keycloak-database-backup/ design.md`. The chart work is increment 10.16 (rules CHT-137 to CHT-143). The two shapes considered:

| Shape | What it backs up | Cost |
| --- | --- | --- |
| Database snapshot | Everything, including password hashes and TOTP seeds | Needs a dump of the bundled Postgres on a schedule |
| Keycloak export job | Realm, users, roles, groups, not TOTP seeds by default | Lives in the chart, but loses two-factor state |

The work, either way. All five items are in increment 10.16:

1. Add a backup Job or CronJob to `infra/keycloak/helm/templates/` and its `values.yaml`. No backup tooling exists anywhere in the repository today, so this is new, not a wiring change.
2. Write its output to a claim of its own, alongside `atlas-elasticsearch-snapshots`, sized in `helm/values.yaml`. A backup inside the same volume as the data is not a backup.
3. Gate it with a value that defaults on in production and off in dev, the way `AURELIUS_ATLAS_SERVER_SNAPSHOT_ENABLED` already does. (`backup.enabled` is the gate. The dev stack is Compose and never installs the chart, so the chart default is the production posture, DD-937.)
4. Alert when the newest dump is older than its schedule, next to the "Snapshot overdue" rule in [Alerting](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/platform/observability/alerting/index.md>). (Done: the CronJob records each run and the Keycloak metrics puller ages that record into the gauge. "Keycloak backup overdue" fires at two missed daily runs, CHT-144/145, DD-938.)
5. Record the rotation and retention beside the catalogue's (hourly, 7 days) in the same table.

### Step C: Rehearse a restore that includes people

The catalogue restore is already rehearsed on every change, by `apps/aurelius-atlas-server/e2e/test__aurelius_atlas_server_restore_e2e.py` (SNP-06). It brings up a dev Keycloak only to verify tokens, and proves nothing about identity recovery.

1. Extend that e2e suite, or add a sibling, so a realm user is created, a Keycloak backup is taken, the cluster is removed, and the user signs in on the second cluster. (Done in increment 10.17: the sibling `test__identity_restore_e2e.py` runs both the restore and its negative control, rules RSR-01 to RSR-04.)
2. Record the measured time beside the catalogue's 6.5 seconds in [Disaster Recovery](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/platform/resilience/disaster-recovery/index.md>). (Done: the rebuild's cost is named there.)
3. Keep the suite off restarting the shared `infra/*` services (DD-223). Take the cluster down inside the suite's own namespaces, as SNP-06 already does. (Done: the rehearsal starts its own Keycloak and Postgres on their own Docker network, and destroys them at the end.)

> [!NOTE]
>
> **The finding stays open until a person signs it off**
>
> The three closing rows of [Evidence that closes each finding](<#evidence-that-closes-each-finding>) can all be produced now. [ADR 028](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/028-operational-secret-handling-has-a-named-owner/index.md>) gives the maintainers team the sign-off, so the finding stays open until that team reviews the rows.

> [!WARNING]
>
> **Do not claim the finding closed on the unit test alone**
>
> A test that restores a realm export proves the export works. It does not prove the passwords came back. The closing evidence is a sign-in on the rebuilt cluster.

## FND-014: Separate the build from the decryption key

**Owner:** the maintainers team, as the owner of CI and of the age keys. **Decision record:** a new ADR or a design entry in the increment that lands the change. [ADR 008](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/008-secrets-never-in-plaintext/index.md>) and [ADR 028](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/028-operational-secret-handling-has-a-named-owner/index.md>) stay as they are.

### Step D: Remove the age key from the build path

1. Check which CI step needs decrypted secrets, by reading each use of `SOPS_AGE_KEY` in `.github/workflows/ci.yaml` and the project that reads the decrypted `.env`.
2. Move what the build needs out of `.env.enc` into a dev values file, per [ADR 008](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/008-secrets-never-in-plaintext/index.md>) (only dev defaults are committed).
3. Drop `SOPS_AGE_KEY` from the `validate`, `e2e` and `scan-sonar` jobs in `ci.yaml`. Keep it in `.github/workflows/rotate-keys.yaml`, which runs only on `main` and is the only job that must hold it.
4. If any job truly needs a decrypted value, move that job to a GitHub Actions **environment** with a required reviewer, so a push from a fork cannot reach it, instead of passing the whole key.

> [!IMPORTANT]
>
> **The pool is privileged and takes fork code today**
>
> `ci.yaml` guards fork pull requests with an `if:` on the head repository (CHT-102). A runner pod is privileged and mounts the repository. A single mistake in that `if:` gives a pull request the age key. Removing the key from those jobs is the fix. The `if:` is only the mitigation.

### Step E: Rotate what was exposed

Rotate in this order. Each item names where it lives, so the rotation does not miss a copy.

1. The age key behind `AGE_SECRET_KEY` (GitHub repository secret). Its private half also lives outside git as the classic PAT's companion material described in `infra/arc/README.md`.
2. The four recipient keys in `.sops.yaml`, plus any developer key that no longer maps to a person on the team.
3. The `rotate-keys` workflow re-encrypts every `.env.enc` once `.sops.yaml` is merged, so the old key stops working on `main` the moment the rotation lands.
4. `DOCKERHUB_USER` / `DOCKERHUB_PASSWORD` (used by the same three jobs). The org has not published a vulnerability-reporting route yet, so treat the exposure window as the period since the self-hosted pool went live on 2026-10-25.
5. The classic PAT in `atlas-arc-auth` in the `arc-runners` namespace of the `atlas-dev` cluster. It carries the `repo` scope, and the runner pods hold it.

> [!NOTE]
>
> **Rotation needs two people**
>
> [ADR 028](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/028-operational-secret-handling-has-a-named-owner/index.md>) R1 puts rotation with the maintainers team. One person rotates, a second makes sure that no `.env.enc` still decrypts with an old recipient, because a key that lost every recipient makes its data unrecoverable on purpose.

### Step F: Shrink the blast radius

These do not close FND-014 on their own, and they make the next such finding smaller.

1. Replace the classic PAT with the already-created `atlas-arc` GitHub App once the organization moves to Enterprise Cloud. `infra/arc/README.md` records the App, the install, and the exact secret shape. The App runner endpoints return 403 for an organization on the Team plan.
2. Pin the pool's image. The scale set takes `CI_SHAPEA_IMAGE_TAG` as a helm `--set` (`infra/arc/install.sh`). The value `:main` means a runner can run a commit that is not in a release.
3. Keep the pool capped at three runners and the work volume a per-pod `emptyDir`, as `infra/arc/README.md` and DD-232 already say.

## Evidence that closes each finding

| Finding | Closing evidence | Where it lives | Who signs it off |
| --- | --- | --- | --- |
| FND-002 | The survival table from step A | `docs/architecture/platform/resilience/backup-and-restore.md` | maintainers team |
| FND-002 | A backup Job in the chart that survives a release uninstall | `infra/keycloak/helm/`, `helm/values.yaml` | review + CI |
| FND-002 | A sign-in on a rebuilt cluster, in a test that runs on every change | `apps/aurelius-atlas-server/e2e/` | review + CI |
| FND-014 | No `SOPS_AGE_KEY` in any job that builds unreviewed code | `.github/workflows/ci.yaml` | review |
| FND-014 | The rotation record for each secret in step E | The commit message, per [ADR 028](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/028-operational-secret-handling-has-a-named-owner/index.md>) | two maintainers |
| FND-014 | A note in `infra/arc/README.md` naming what the pool can no longer reach | `infra/arc/README.md` | review |

## What this plan does not close

- **FND-044** (no incident-response policy). A restore rehearsal is a drill without a policy behind it. That finding needs a policy record, and it sits with the organization, not this repository.
- **FND-001** (no automated backup of the compliance records). Same shape as FND-002, against a different database, and owned outside this repository.
- **MCIP's three high findings.** Different product, different repository, different owner.

## Probo

Each finding in Probo keeps its `corrective_action` field empty until a person approves this plan. On approval, copy each finding's step list into that field, and move its `status` from `OPEN` only when the matching row of the evidence table exists.
