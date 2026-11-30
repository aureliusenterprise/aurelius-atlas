# Implementation plan

The increment specified in [`spec.md`](./spec.md), in the order that keeps every commit reviewable. Each step
names the file it changes and how it is checked.

## Step 1. The restore Job in the chart

- `infra/keycloak/helm/values.yaml`: a `restore` block after `backup` (`enabled: false`, `dump: ""`, resources).
  Default off, unlike `backup`: a restore is a deliberate act, the server chart's `restore.enabled` posture.
- `infra/keycloak/helm/templates/_helpers.tpl`: `atlas-keycloak.restoreName`, its selector labels and its labels
  (component `database-restore`), beside the backup helpers and following the same shape.
- `infra/keycloak/helm/templates/job-db-restore.yaml`: the Job (CHT-146/147). Gated on bundled +
  `backup.enabled` + `restore.enabled`, `fail` when `replicas` is non-zero. Mounts the backups claim and the TLS
  Secret, waits for the port, replays the newest or named dump with `zcat | psql`.
- `infra/keycloak/helm/templates/networkpolicy.yaml`: the restore pod's peer beside the backup pod's, under the
  `backup.enabled` gate (CHT-148), because the Job renders only with it.

Check: `npx nx helm-lint aurelius-atlas-infra-keycloak`, `npx nx helm-template aurelius-atlas-infra-keycloak`.

## Step 2. The chart-contract tests

- `tests/test__charts_keycloak.py`: a 10.17 section with `_restore_pod`/`_restore_container` helpers and four
  tests: the on/off/external renders and the `replicas` refusal (CHT-146), the wait + file pick + trust and
  credential shape (CHT-147), the network-policy peer and its absence when off (CHT-148).

Check: `uv run pytest tests/test__charts_keycloak.py -k "restore or backup"`.

## Step 3. The rehearsal

- `apps/aurelius-atlas-server/e2e/identity_restore.py`: the ephemeral Keycloak and Postgres pair — plain http
  on a loopback port, its own network, its own temp directory for the dump. Reads
  `infra/keycloak/import/master.json` and the project's `.env` for the realm's placeholder values (DD-942).
  Destroys everything on exit.
- `apps/aurelius-atlas-server/e2e/test__identity_restore_e2e.py`: the two runs (DD-940).
    - Run one: create the console user and its password through the admin API, take the dump as the
      CronJob does, destroy the database volume, rebuild an empty database, replay the dump, start
      Keycloak on it, sign in, and let the server's verifier and one entity read confirm it.
    - Run two: the same loss with no replay; the console user is refused and the declared user signs in.

Check: `uv run pytest apps/aurelius-atlas-server/e2e/test__identity_restore_e2e.py` with Docker and the SOPS key
(verification level 2), and `npx nx lint aurelius-atlas-server`, `npx nx typecheck aurelius-atlas-server`.

## Step 4. The pages that carry the answer

- `docs/architecture/platform/resilience/backup-and-restore.md`: a Keycloak restore under "Restoring", the
  rehearsal paragraph, and the table row's wording brought to what runs now.
- `docs/architecture/platform/resilience/disaster-recovery.md`: the "what comes back" table gains the identity
  row's restore path, and the recovery-time line names the second rehearsal.
- `docs/architecture/platform/remediation-high-findings.md`: Step A, B and C are done; the FND-002 rows of the
  evidence table are ticked; the finding stays open until a maintainer signs it off.
- `infra/keycloak/README.md`: the backup and restore section.

Check: the three docs gates (prettier, `zensical build --strict`, markdownlint).

## Step 5. The ledger

- `docs/architecture/conversion/index.md`: the roadmap row for 10.17, status `in review`.
- `docs/architecture/conversion/spec-map.md`: the row that points at `infra/keycloak/specs/10-17-…`.
- No `java-map.md` row (not a port) and no `deviations.md` row (no wire behaviour changes).
- `docs/architecture/conversion/design-log.md` is not touched: 10.17's entries live in this increment's
  `design.md`.

Check: `uv run aurelius-atlas-trace check` scoped to the new rule ids; the docs gates again.

## Step 6. The finding's record

- Probo FND-002: fill `corrective_action` with the three completed steps and the evidence links, and leave
  `status` at `OPEN` for the maintainers team's sign-off.
