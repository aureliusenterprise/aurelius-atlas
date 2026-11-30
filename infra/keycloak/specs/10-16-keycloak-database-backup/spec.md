# 10.16 Keycloak database backup

- **Status:** in review
- **Pull request:** (this PR)
- **Records:** no new ADR (stays inside
  [ADR 026](../../../../docs/architecture/adr/026-the-system-can-be-brought-back-from-a-named-snapshot.md)'s
  "what comes back" promise); DD-936 and DD-937 below. Closes the named gap that finding FND-002 records.

## Scope

The `atlas-keycloak` chart puts the Keycloak database on a schedule, so a new cluster restores the people,
not only the realm file. This is the shape the
[Atlas findings plan](../../../../docs/architecture/platform/remediation-high-findings.md#fnd-002-bring-keycloak-identities-back)
chose in Step A: `pg_dump` of the bundled Postgres, because a two-factor seed and a console-set password live
only in that database.

This increment delivers:

- a CronJob that runs `pg_dump` against the bundled Keycloak database on a schedule,
- a PersistentVolumeClaim for its output, apart from the data volume and kept on uninstall,
- the network path for the CronJob's pod to reach the database,
- the record of each run, and the alert that fires when the newest record goes stale, wired into the
  observability stack.

This increment does not deliver:

- the restore rehearsal on a rebuilt cluster (increment 10.17, with its own ephemeral Keycloak fixture),
- an external or object-store copy of the dumps (a deployment adds it, as
  [Disaster Recovery](../../../../docs/architecture/platform/resilience/disaster-recovery.md) already says for
  the catalogue snapshots),
- the backup of an external Keycloak database (`database.flavor=external`, which a deployment backs up with
  its own tools).

## Semantics

Each rule the behaviour must obey, in plain words, with an id that tests name in `@pytest.mark.covers(..., rules=["CHT-NN"])`.

| Id      | Rule                                                                                                                                                                                                                                                                                                                                                                                                   |
| ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| CHT-137 | A bundled Keycloak (`database.flavor=bundled`, `postgres.enabled=true`, `backup.enabled=true`) renders one CronJob named `<fullname>-db-backup`. An external database or `backup.enabled=false` renders no CronJob and no backup claim.                                                                                                                                                                |
| CHT-138 | The CronJob runs the same digest-pinned image as the bundled Postgres, so its `pg_dump` always matches the server's major version. It runs as the Postgres user (uid 70), read-only root, all capabilities dropped, `seccompProfile: RuntimeDefault`.                                                                                                                                                  |
| CHT-139 | The dump connects over TLS with `sslmode=verify-full` against the database's CA. The CA file is `ca.crt` from the workload TLS Secret, mounted at the chart's trust path. The host is the bundled database Service name, which is one of the database certificate's names.                                                                                                                             |
| CHT-140 | The database user and password arrive only as a `secretKeyRef` to `<release>-keycloak-database` (keys `user` and `password`), never as a value, a literal, or a rendered string.                                                                                                                                                                                                                       |
| CHT-141 | The CronJob writes each dump to a timestamped gzip file on a PersistentVolumeClaim named `<fullname>-db-backup`, which is a separate volume from the database's data volume and carries `helm.sh/resource-policy: keep`. The claim's storage class is `backup.storageClass` when set, otherwise `global.storageClass`.                                                                                 |
| CHT-142 | The CronJob deletes its own dumps older than `backup.retentionDays` (default 7, the catalogue snapshot's retention) on every run.                                                                                                                                                                                                                                                                      |
| CHT-143 | With network policies on, the bundled database's ingress admits the backup pod (`app.kubernetes.io/component: database-backup`) on the database port, beside the peers it already admits.                                                                                                                                                                                                              |
| CHT-144 | A run records itself. The CronJob puts the table `atlas_backup_run` up at its start, and inserts one row after a successful dump, over the same verify-full connection.                                                                                                                                                                                                                                |
| CHT-145 | With telemetry on and backups on, the Keycloak metrics puller exports `max(ts)` of that table as `aurelius_atlas_keycloak_backup_last_success_seconds` (epoch seconds, the snapshot gauge's shape), on the `keycloak-infra` job, and the observability stack's "Keycloak backup overdue" rule fires when it is more than two days old. Backups off renders no reader, so no series and no false alert. |

## Java origin

Not a port. Apache Atlas 2.4.0 ships no Keycloak backup. This increment implements the operational gap the
2026-11-28 internal gap analysis recorded as FND-002, in the Aurelius chart.

## Deviations

Not a deviation from Apache Atlas. It extends the "what is backed up" promise of
[ADR 026](../../../../docs/architecture/adr/026-the-system-can-be-brought-back-from-a-named-snapshot.md): the
Keycloak database moves from "no: a named gap" to "yes, a daily `pg_dump`" in
[Backup & Restore](../../../../docs/architecture/platform/resilience/backup-and-restore.md).

## Acceptance

The chart-contract suite `tests/test__charts_keycloak.py` renders the chart and asserts each rule above:

- CHT-137, CHT-138, CHT-139, CHT-140, CHT-141, CHT-142 in one CronJob test plus the off-render tests,
- CHT-143 in the network-policy peer test.

Run with `uv run pytest tests/test__charts_keycloak.py` (renders `helm template` directly) or
`npx nx helm-template aurelius-atlas-infra-keycloak` to refresh the rendered artifact. The live
restore-and-sign-in rehearsal lands with increment 10.17.

CHT-144 is in the CronJob test (the record step in the run's command), and CHT-145 in the puller test (the
reader on the `keycloak-infra` pipeline, gated with the CronJob). The rule itself is asserted in
`tests/test__snapshots.py`'s sibling, the Grafana rule test, and guarded by the observability suite's
byte-copy and runbook rules (OBS-03, INC-01).
