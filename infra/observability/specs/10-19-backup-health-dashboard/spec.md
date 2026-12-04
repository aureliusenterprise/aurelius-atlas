# 10.19 Backup health dashboard

- **Status:** in review
- **Pull request:** (this PR)
- **Records:** no new ADR (the dashboard renders what
  [ADR 026](../../../../docs/architecture/adr/026-the-system-can-be-brought-back-from-a-named-snapshot.md)
  already promises); DD-966 and DD-967 below.

## Scope

The two data stores the solution keeps already have backups and two alert rules: the catalogue's hourly
snapshots (increment 6.4e) and the bundled Keycloak database's daily `pg_dump` (increment 10.16). Each reports
the epoch seconds of its last success as a gauge, and a rule ages that gauge. No dashboard shows the two
gauges side by side, so a maintainer reads backup health only when an alert already fired.

This increment delivers:

- one Grafana dashboard, "Backups", that shows both stores' backup health at a glance: the age of each
  store's last success, a within-bound card, and the age's history,
- its byte-copy into the chart, next to the other five dashboards,
- the suite's pins: the byte-copy test now counts six dashboards, and a new test names each rule below.

This increment does not deliver:

- new backup jobs. The audit that opened this increment confirmed the store inventory in
  [Backup & Restore](../../../../docs/architecture/platform/resilience/backup-and-restore.md): Elasticsearch
  and the bundled Keycloak database are the only persistent stores, both are covered, and the observability
  stack stays disposable by design. The Keycloak StatefulSet's own volume holds nothing (its build output and
  `/tmp` are emptyDir, its realm is a ConfigMap), so there is nothing to back up there;
- backup of the chart-generated Secrets. The `randAlphaNum` credentials (the database password, the client
  secrets) survive upgrades because the Secret templates read the live Secret first, and a new cluster
  regenerates fresh ones, so a lost Secret is an availability problem, not data loss. It stays open as a
  named gap in [Disaster Recovery](../../../../docs/architecture/platform/resilience/disaster-recovery.md);
- per-claim disk gauges for the snapshot and dump volumes. The store's filesystem receiver reports only the
  data node's own disk, and no metric exists for the two backup claims, so a panel over them would be empty.
  [DD-938](../../../keycloak/specs/10-16-keycloak-database-backup/design.md#dd-938-report-backup-freshness-from-the-puller-not-the-cronjob)
  records the same gap for the alert rules;
- any change to the two alert rules. They already fire; this dashboard is where an alert is read.

## Semantics

Each rule the behaviour must obey, in plain words, with an id that tests name in
`@pytest.mark.covers(..., rules=["CHT-NN"])`.

| Id      | Rule                                                                                                                                                                                                                                       |
| ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| CHT-153 | The observability stack ships a sixth dashboard, `aurelius-atlas-backups.json`, in the "Aurelius" folder, with the uid `aurelius-atlas-backups-obsv`. The chart's byte-copy test counts six dashboards and byte-compares each against dev. |
| CHT-154 | The dashboard has one row per store. The "Catalogue snapshots" row shows the age card, the within-bound card, and the age history for `aurelius_atlas_snapshot_last_success_seconds{exported_job="aurelius-atlas-server"}`.                |
| CHT-155 | The "Keycloak database" row shows the same three panels for `aurelius_atlas_keycloak_backup_last_success_seconds{exported_job="keycloak-infra"}`.                                                                                          |
| CHT-156 | Each age card plots `time() - max(<gauge>)` in seconds and turns red past its store's bound: 7200 for the hourly snapshots and 172800 for the daily dumps. The bounds are the same two numbers the alert rules use.                        |
| CHT-157 | Each within-bound card plots `max(<gauge>) > bool (time() - <bound>)` and maps 1 to "on time" and 0 to "overdue", so a maintainer reads the verdict without comparing a number to a bound.                                                 |
| CHT-158 | When backups are off (dev) the gauges carry no series, so every card on the dashboard shows "no data" rather than a stale zero or a false alarm. This is the same no-data posture the two alert rules take (DD-938).                       |

## Java origin

Not a port. Apache Atlas 2.4.0 ships no Grafana dashboard for backups. This increment adds an operations
view that the two Aurelius backup mechanisms (increments 6.4e and 10.16) earned but never had.

## Deviations

Not a deviation from Apache Atlas. It makes the "how a failure is noticed" promise of
[Backup & Restore](../../../../docs/architecture/platform/resilience/backup-and-restore.md) readable before an
alert fires; the alert rules themselves are unchanged.

## Acceptance

The chart-contract suite `tests/test__charts_observability.py` proves the rules:

- CHT-153 in `test__grafana_assets_are_byte_copies` (the count now six) and in the new
  `test__backups_dashboard_shows_both_stores`,
- CHT-154, CHT-155, CHT-156, CHT-157 in `test__backups_dashboard_shows_both_stores` (the two rows, the two
  gauges, the two bounds, and the two within-bound mappings),
- CHT-158 is the no-data posture the same test asserts on the age card's no-mapping.

Run with `uv run pytest tests/test__charts_observability.py` (renders `helm template` directly), or
`npx nx test aurelius-atlas-infra-observability -c ci`. The live proof for atlas-dev is the two gauge queries
returning rows, recorded in DD-967.
