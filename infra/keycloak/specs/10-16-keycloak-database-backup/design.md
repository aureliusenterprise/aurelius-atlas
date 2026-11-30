# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). Their
[rules](../../../../docs/architecture/conversion/design-log.md#rules) still
apply: an accepted entry is never edited except its status line, and a changed
decision is a new entry that supersedes the old one.

## Entries

### DD-936. Back up the Keycloak database with `pg_dump`, not a Keycloak export

- **Status:** Accepted (decided from the probe; see FND-002 Step A)
- **Increment:** 10.16
- **Date:** 2026-11-30

**Context.** Finding FND-002 asks that a recovery bring people back, not only the realm file. The Step A
probe (2026-11-30) deleted the Keycloak database's volume, restarted with the realm re-imported, and showed
that a console-made user, its password, a console-made group, and a two-factor seed are all gone; the realm,
clients, roles, declared users, and client secrets all survive (they come from the realm file and
configuration). Two shapes can carry the missing state: a `pg_dump` of the bundled Postgres, or Keycloak's
own `export` with `--users --credentials`.

**Decision.** `pg_dump`.

1.  **Full fidelity.** The probe's lost items are password hashes and TOTP seeds, which live in Postgres
    tables. `pg_dump` copies them without asking which columns matter. Keycloak's export covers users and
    password hashes, but its credential export is a migration path designed for imports between Keycloaks,
    and its handling of recovery codes and some credential types varies by version. A backup that must survive
    a version change should not lean on a migration feature.
2.  **The image already matches.** The backup CronJob runs the chart's own digest-pinned Postgres image, so
    its `pg_dump` is the same major version as the server by construction. An export job runs the Keycloak
    image, and the backup would then drift with Keycloak, not with the store it protects.
3.  **One restore path to rehearse.** A restore is `pg_restore` into an empty database, then the normal realm
    import runs on top and re-applies the declarative state. This is the same shape the Step A probe used
    (empty database, then import), so the rehearsal proves the real path instead of a parallel one.

**Consequences.**

- A restore of the dump brings back whatever the running console held, including users a deployment
  created outside the chart. That is the point, and it means the dump is sensitive: it holds password
  hashes, so it sits on a claim as protected as the database's own volume.
- The dump is a consistent snapshot of one database, taken at a moment. Writes between two runs are lost,
  the same bound the catalogue's hourly snapshots carry. A deployment that wants a tighter bound shortens
  the schedule; nothing here prevents it.

### DD-937. A feature-gated CronJob with a default-on schedule, the same posture as the store's snapshots

- **Status:** Proposed
- **Increment:** 10.16
- **Date:** 2026-11-30

**Context.** The catalogue's hourly snapshot defaults on in the chart (its policy is put at server start;
dev turns it off with `AURELIUS_ATLAS_SERVER_SNAPSHOT_ENABLED`). FND-002's closure wants the same "default
protected" posture for Keycloak. The counter-weight: this chart's bare render is the test fixture and the dev
install, and a daily CronJob pod that fails (no CA Secret, no storage class) is noise there.

**Decision.**

1.  **`backup.enabled` defaults `true`**, so an installed production release is covered without an operator
    remembering a value. The CronJob renders only for a bundled database; `database.flavor=external` renders
    none, because the chart cannot reach an external server.
2.  **The bare render must not produce a failing job.** With no values the chart renders the CronJob with the
    same CA Secret and the same database Service the Keycloak pod already uses, so the bare render is exactly
    as wired as the Keycloak pod itself; where the pod would not run, neither does the job. The contract tests
    render the full CA/issuer set the umbrella supplies, and the off case is rendered explicitly
    (`backup.enabled=false`).
3.  **`schedule` has a chart default** (`0 3 * * *`, daily), unlike the scanner CronJobs, which require a
    schedule because their cost is unbounded and per release. A `pg_dump` of a 5 Gi Keycloak database is a
    few hundred megabytes once a day, so a default schedule is safe; an operator who wants hourly sets
    `backup.schedule`. The retention default (7 days) matches the catalogue's, so the two backups a
    deployment keeps age the same way in a capacity review.

**Alternatives.**

- **Default off, production turns it on.** Rejected: the whole finding is that protection was forgotten, and
  an opt-in repeats the mistake for the next deployment.
- **A restore Job in the same chart, as the server chart has one.** Deferred to increment 10.17: a restore
  Job without a rehearsed test that proves passwords came back would repeat the "export works, passwords
  did not" mistake the plan warns about. The restore lands with its rehearsal.

### DD-938. Report backup freshness from the puller, not the CronJob

- **Status:** Accepted
- **Increment:** 10.16
- **Date:** 2026-11-30

**Context.** The plan's step B item 4 asks for an alert when the newest dump goes stale, next to "Snapshot
overdue". That rule works because the Atlas server, a process that runs all day, carries the gauge
`aurelius_atlas_snapshot_last_success_seconds` and the rule only ages it. A backup CronJob has no such process:
it exists for minutes a day. Prometheus scrapes only the observability components, and the stack has no
Pushgateway and no kube-state-metrics, so a finished Job's pod is not a target anyone reads.

**Decision.**

1.  **The CronJob writes one row; the slice's metrics puller reads it.** Each run puts `atlas_backup_run` up at
    its start and inserts a row after a successful dump, with the `psql` already in the pinned Postgres image
    and the same `PG*` trust settings as `pg_dump` itself (CHT-144). The chart's `keycloak-infra` metrics puller
    — a Deployment that is up all day, already dials this database over verify-full with the same Secret —
    exports `max(ts)` of that table as a gauge with the sqlquery receiver (CHT-145). The gauge carries the
    puller's `service.name`, so it arrives on the `keycloak-infra` job, the same attribution the Keycloak
    dashboard already pins.
2.  **The gauge has the snapshot gauge's shape.** Dotted metric name plus unit `s`, so the collector's
    Prometheus exporter renders `aurelius_atlas_keycloak_backup_last_success_seconds` holding the epoch seconds
    of the last run. The rule is then the snapshot rule read at daily scale: `time() - max(gauge)` over 172800
    (two missed daily runs), `for: 15m`, `noDataState: OK`.
3.  **Dev shows no data, not a stale value.** Dev is Compose and installs no chart, so no dump runs and no
    series exists; the rule reads that as OK, exactly as "Snapshot overdue" reads snapshots-off. The reader
    rides the CronJob's gate (`backup.enabled`), so an operator who turns backups off removes the reader too,
    and a leftover row can never age into a false alert.

**Consequences.**

- The alert measures "a run recorded itself after the dump landed", not "the file exists on the claim". The
  dump is written and pruned before the row is inserted, so a run that cannot record itself fails as a Job,
  and the silence behind it is the same signal either way.
- A fresh install has no table until the CronJob first starts, and no row until the first dump succeeds. The
  scrape logs an error for that gap (the receiver's one alpha component), and the rule is no-data through it.
  The alternative, creating the table from the puller, gave a read-only component a DDL grant.
- The alert cannot see the claim's free space, and no rule does: that gap is the same one [Alerting](../../../../docs/architecture/platform/observability/alerting.md)
  records for Prometheus, Loki and Tempo.

**Alternatives.**

- **The CronJob pushes a metric on its one run.** Rejected: the series then goes silent for 23 hours, and the
  general "Part silent" rule fires every night on a backup that succeeded. Any fix is an exemption list for one
  job, when the puller already exists.
- **Read the claim's newest file with the filestats receiver.** Rejected on the mount: the backups claim is
  `ReadWriteOnce`, so the puller could only read it when scheduled on the same node as the claim, which brings
  node affinity into a component that has none today.
- **Watch the CronJob's own metrics through kube-state-metrics.** Rejected: the stack runs no kube-state-metrics
  and no Pushgateway, and adding a cluster-wide component to watch one daily Job is a larger trust surface
  than the row in the database that already has the answer.

### DD-939. Put the dump volume on a storage class of its own

- **Status:** Accepted
- **Increment:** 10.16
- **Date:** 2026-11-30

**Context.** The live test on `atlas-dev` failed the first dump: the dump claim would not bind. The claim took
`global.storageClass`, the class the database volume uses, which on GKE is a balanced Persistent Disk. GKE
counts balanced disks against the project's `SSD_TOTAL_GB` quota, and that cluster sat at 498 of 500 GB. A
Persistent Disk is at least 10 GB, so a 5 Gi claim had nowhere to land. Cold backup data had inherited the hot
data tier's class, and a full SSD quota blocked a volume no one reads.

**Decision.**

1.  **`backup.storageClass` names the dump volume's class.** Empty falls back to `global.storageClass`, so a
    cluster that names neither keeps today's behaviour of no class and the platform default. A deployment that
    puts its database on SSD names a cold class for the dumps.

**Consequences.**

- The default changes nothing for a cluster that leaves both values empty. The GKE overlay
  (`helm/environments/gke.yaml`) sets `backup.storageClass` to `standard`, so every GKE deployment's dumps land
  on a standard disk, where the quota has room; a cluster that names nothing keeps the database's class.
- A recovery reads a dump once and in order, so a slower class costs nothing the operator notices. A dump
  volume no longer sits on the database's hot tier.

**Alternatives.**

- **Name a cold class in the chart.** Rejected: the chart cannot know each platform's cold class name, and a
  wrong one fails the same way an empty one does on a cluster that has no such class.
- **Raise the project's SSD quota.** Rejected: that quota is a finite resource the live data already fills, and
  cold backup data has no claim on the hot tier.
