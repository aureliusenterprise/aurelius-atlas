# Backup & Restore

What is backed up, how often, how long it is kept, and how a snapshot comes back
([ADR 026](../../adr/026-the-system-can-be-brought-back-from-a-named-snapshot.md)). The rules are those of
increment 6.4e (SNP-01 to SNP-07).

## What is backed up

| Store                            | Backed up                         | When lost                                                       |
| -------------------------------- | --------------------------------- | --------------------------------------------------------------- |
| Elasticsearch: the catalogue     | snapshots, every hour, for 7 days | restored from the newest snapshot                               |
| Keycloak: realms and clients     | yes: the daily database dump      | restored from the dump, or re-imported from the realm file      |
| Keycloak: users and credentials  | yes: the daily database dump      | restored from the dump; without it, lost (FND-002)              |
| Prometheus, Loki, Tempo, Grafana | no: disposable                    | lost; the signals refill, the dashboards and rules re-provision |

The catalogue snapshot holds every index of the server, `aurelius-atlas-*`: the entities, relationships,
classifications, type definitions, glossaries, audits, stored metrics and the write journal. It does not hold
the cluster's global state (its users, templates and settings), which the chart sets.

The signals are kept days, not years ([Data Archiving](../../data-lifecycle-management/data-archiving.md)),
and nothing reads them for the catalogue's sake: losing them loses history, never data. Keycloak's users were
the gap (finding FND-002): a cluster whose users live in Keycloak, not in a federated directory, must back up
Keycloak's database. The chart does that with a daily `pg_dump`
([How Keycloak's database is backed up](#how-keycloaks-database-is-backed-up)); the probe that measured the
gap, and what survived it, are in
[What a Keycloak restore keeps](#what-a-keycloak-restore-keeps-and-what-it-loses).

## How the snapshots are taken

Elasticsearch takes them by its snapshot lifecycle policy `aurelius-atlas-snapshots`, which the server puts
when it starts. Its settings, in the server chart's `config`:

| Setting                                    | Default          | Meaning                                       |
| ------------------------------------------ | ---------------- | --------------------------------------------- |
| `AURELIUS_ATLAS_SERVER_SNAPSHOT_ENABLED`   | `true` (chart)   | put the policy and watch it; off in dev       |
| `AURELIUS_ATLAS_SERVER_SNAPSHOT_SCHEDULE`  | `0 0 * * * ?`    | when, as an Elasticsearch cron in UTC: hourly |
| `AURELIUS_ATLAS_SERVER_SNAPSHOT_RETENTION` | `7d`             | how long each snapshot is kept                |
| `AURELIUS_ATLAS_SERVER_SNAPSHOT_LOCATION`  | `aurelius-atlas` | the repository's directory below `path.repo`  |

The newest 24 snapshots are kept whatever their age, so a store whose snapshots have been failing for a week
keeps its last good day. Snapshots are incremental: each copies only the files that changed since the last.

The repository is the store's `path.repo`, `/usr/share/elasticsearch/snapshots`, on a volume of its own: in
the store chart, the claim `atlas-elasticsearch-snapshots` for a release named `atlas` (`snapshots.size`, 30
Gi by default). The claim stays when the release is uninstalled.

## How Keycloak's database is backed up

The Keycloak chart runs a CronJob, `atlas-keycloak-db-backup`, that dumps the bundled database once a day
(`backup.schedule`, 03:00 UTC) with the same image the database itself runs, so the dump client's major version
can never outrun the server's (rules CHT-137 to CHT-143, increment 10.16, DD-936). The dump connects over TLS
with `sslmode=verify-full` through the database Service, and its password arrives only from the same Secret
Keycloak connects with.

| Setting                | Default     | Meaning                                                      |
| ---------------------- | ----------- | ------------------------------------------------------------ |
| `backup.enabled`       | `true`      | the CronJob and its claim; off for dev                       |
| `backup.schedule`      | `0 3 * * *` | when, as a Kubernetes cron in UTC                            |
| `backup.retentionDays` | `7`         | older dump files are deleted on every run                    |
| `backup.size`          | `5Gi`       | the claim `atlas-keycloak-db-backup`                         |
| `backup.storageClass`  | ``          | the dump volume's class; empty follows `global.storageClass` |

Each run writes `/backups/keycloak-<timestamp>.sql.gz` on its own claim, apart from the database's data
volume, and the claim stays when the release is uninstalled, the snapshots claim's policy. A `pg_dump` was
chosen over a realm export because a two-factor seed and a console-set password live only in the database: an
export loses them, the dump keeps them (DD-936). Only the bundled database is covered; a deployment with
`database.flavor=external` backs its own database up with its own tools.

## How a failure is noticed

The server reads the policy's outcome every 15 minutes and logs a failed run as an error. The alert rule
"Snapshot overdue" fires when the last success is more than two hours old ([Alerting](../observability/alerting.md)).
The usual causes are a full snapshots claim, the store red, or the policy deleted by hand; the error names it.
A server restart puts a deleted policy back.

The Keycloak dump reports itself the same way, at its own scale (CHT-144/145, DD-938). Each successful run
writes one row into the dumped database, and the Keycloak metrics puller exports it as a gauge, the same shape
as the snapshot gauge. The rule "Keycloak backup overdue" fires when the newest dump is more than two days old,
two missed daily runs. The backup CronJob cannot report this itself: a job that runs once a day is silent the
rest of the day, and the general "Part silent" rule would fire every night.

The Backups dashboard shows both gauges on one screen, so a maintainer reads backup health before a rule
fires (increment 10.19, DD-966). The dashboard has one row per store. Each row shows the age of the last
success in seconds, an on-time verdict, and the age's history. Both ages turn red past the two bounds the
rules use: two hours for the snapshots and two days for the dumps. The card and its alert agree by
construction. When a card reads "no data", that store's backups are off, as in dev. It is never a backup that
just succeeded. See [Monitoring](../observability/monitoring.md#dashboards).

## Restoring

A restore brings the store back to the moment of a snapshot. Everything written after it is lost, so first take
a snapshot of the store as it is, if the store still answers:

```bash
python -m aurelius_atlas_server.snapshots take
```

### On a cluster

The server chart's restore Job runs the restore with the Deployment's store settings. No server may run while
it does, so it renders only at `replicaCount` 0. The commands below are for a release named `atlas` in the
namespace `atlas`, installed from the umbrella chart.

1. Stop the servers and wait until their pods are gone:

    ```bash
    helm upgrade atlas <chart> --reuse-values --set atlas-server.replicaCount=0
    kubectl -n atlas wait --for=delete pod -l app.kubernetes.io/name=atlas-server --timeout=5m
    ```

2. Run the restore, of the newest successful snapshot or of one named:

    ```bash
    helm upgrade atlas <chart> --reuse-values --set atlas-server.replicaCount=0 \
        --set atlas-server.restore.enabled=true \
        --set atlas-server.restore.snapshot=aurelius-atlas-2026.11.05-09.00-<suffix>
    kubectl -n atlas wait --for=condition=complete job/atlas-server-restore --timeout=30m
    kubectl -n atlas logs job/atlas-server-restore
    ```

    The log names the snapshot, the indices restored and the seconds it took. A failed Job is not retried; its
    log says why.

3. Start the servers again, which removes the Job:

    ```bash
    helm upgrade atlas <chart> --reuse-values --set atlas-server.replicaCount=1 \
        --set atlas-server.restore.enabled=false
    ```

The snapshots' names are listed by the same command, run in a server pod while the servers are still up:

```bash
kubectl -n atlas exec deploy/atlas-server -- python -m aurelius_atlas_server.snapshots list
```

### Into a new cluster

When the store's volumes are lost but the snapshots claim is not, install the release with the snapshots claim
bound to the old volume (its `PersistentVolume`, by `volumeName` or a pre-created claim of the same name), at
`atlas-server.replicaCount=0`. Then run steps 2 and 3. The restore registers the repository on the new store
itself. [Disaster Recovery](disaster-recovery.md) covers the loss of the cluster.

### The Keycloak database

A new Keycloak starts from the realm file, so the people come back from the dump, not from the file (DD-941).
The Keycloak chart's restore Job, `atlas-keycloak-db-restore`, replays the newest dump into an empty bundled
database. A running Keycloak writes its own schema into that database, so the Job renders only at `replicas` 0,
the server chart's rule. The commands below are for a release named `atlas` in the namespace `atlas`.

1. Stop Keycloak and wait until its pod is gone:

    ```bash
    helm upgrade atlas <chart> --reuse-values --set atlas-keycloak.replicas=0
    kubectl -n atlas wait --for=delete pod -l app.kubernetes.io/name=atlas-keycloak --timeout=5m
    ```

2. Run the restore, of the newest dump or of one named:

    ```bash
    helm upgrade atlas <chart> --reuse-values --set atlas-keycloak.replicas=0 \
        --set atlas-keycloak.restore.enabled=true \
        --set atlas-keycloak.restore.dump=keycloak-20261130T030000Z.sql.gz
    kubectl -n atlas wait --for=condition=complete job/atlas-keycloak-db-restore --timeout=30m
    kubectl -n atlas logs job/atlas-keycloak-db-restore
    ```

    The log names the dump it replayed. A failed Job is not retried. Its log says why.

3. Start Keycloak again, which removes the Job:

    ```bash
    helm upgrade atlas <chart> --reuse-values --set atlas-keycloak.replicas=1 \
        --set atlas-keycloak.restore.enabled=false
    ```

Keycloak's boot then imports the realm file and skips the realm, which is correct: the declarative parts are
already in the restored database. Only the bundled database is covered. A deployment with
`database.flavor=external` restores its own database with its own tools.

The rehearsal (rules RSR-01 to RSR-04, increment 10.17, DD-940) runs on every change to the server, by the
e2e test `test__identity_restore_e2e.py`. It makes a user through the admin API, dumps the database, destroys
it, replays the dump, and signs in as that user on the rebuilt cluster. The Atlas server's own token verifier
and one catalogue read accept the token, so the evidence covers the server's trust of the identity too. A
second run repeats the loss with no dump replayed: there the console-made user cannot sign in and the
realm-declared user still can, which makes the first run's sign-in mean the dump. A rendered restore Job
alone proves the chart is wired, not that a password came back.

### In dev

The dev server keeps snapshots off: the dev store's data is disposable. To rehearse by hand, start the server
with `AURELIUS_ATLAS_SERVER_SNAPSHOT_ENABLED=true`, take a snapshot, stop the server, and restore:

```bash
uv run --env-file apps/aurelius-atlas-server/.env python -m aurelius_atlas_server.snapshots restore --replace
```

Run it from the workspace root: the `.env` names its files relative to it.

## The rehearsal

The restore is rehearsed on every change to the server, by the e2e test
`test__aurelius_atlas_server_restore_e2e.py` (SNP-06). A server writes a type and two entities on one cluster,
a snapshot is taken, and the cluster is removed. On a second, empty cluster sharing the repository, the command
restores the snapshot, and a server started there answers the same entities, versions, audits and searches.

At the rehearsal's size, the restore takes about 6.5 seconds and the server answers 11 seconds after the
restore starts. A cluster's restore copies every file of the snapshot, so it takes about as long as reading the
store's data from the snapshots volume. Rehearse it on the cluster once, at its size, and record the time in
the operations log. That time is the recovery time of ADR 026's R7.

## Two clusters, one repository

Never register the same repository as writable on two running clusters: both would write its index files, and
the repository would break. A restore into a new cluster is safe because the old one is gone. To restore a copy
beside a running store, copy the repository's directory first.

## What a Keycloak restore keeps, and what it loses

!!! WARNING "A catalogue restore is not an identity restore"

    The snapshot restores the catalogue, not Keycloak. Bring the people back by restoring the newest
    `atlas-keycloak-db-backup` dump into the new Keycloak database, or the users the realm file does not name
    cannot sign in.

A recovery rebuilds Keycloak from the realm file on a new database. Keycloak writes what the file declares, then
skips a realm that already exists. A new cluster has an empty database, imports the file, and keeps only what
the file names. Anything a person made in the running console lives in Keycloak's database, which the restore
brings back only from a database dump (the table below was measured before the chart had one). The gap is
finding FND-002, and its plan of record is the [Atlas findings plan](../remediation-high-findings.md).

The table below is the answer of a probe run on 2026-11-30 against the development Keycloak and its bundled
Postgres. The probe made a realm user, set a password, and put the user in a realm group that no realm file
names. It then deleted the Postgres volume and started Keycloak again, which is what a restore into a new
cluster does.

| State the system holds       | Survives | Why                                   |
| ---------------------------- | -------- | ------------------------------------- |
| The realm                    | yes      | the realm file names it               |
| Clients and realm roles      | yes      | the realm file names them             |
| Client secrets               | yes      | resolved at import from configuration |
| Users and groups in the file | yes      | the realm file names them             |
| A user made in the console   | no       | lives in Keycloak's database          |
| A group made in the console  | no       | lives in Keycloak's database          |
| A password a person set      | no       | lives in Keycloak's database          |
| A two-factor seed            | no       | lives in Keycloak's database          |
| Active sessions              | no       | disposable, and correct to lose       |

The probe signed in as the console user before it deleted the volume, and the same sign-in failed after the
rebuild with `invalid_grant`.

!!! NOTE "The development realm and the cluster realm are not the same file"

    The development stack imports `master.json`, which names two people. The chart's production asset
    `helm/files/aurelius-atlas.json` names no people, and a deployment that federates them reads them from the
    directory after a restore, so the gap shrinks to the local accounts it still holds. The probe measured the
    development realm.
