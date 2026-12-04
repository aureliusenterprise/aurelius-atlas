# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). Their
[rules](../../../../docs/architecture/conversion/design-log.md#rules) still
apply: an accepted entry is never edited except its status line, and a changed
decision is a new entry that supersedes the old one.

## Entries

### DD-966. One combined "Backups" dashboard, not panels on the two component dashboards

- **Status:** Proposed
- **Increment:** 10.19
- **Date:** 2026-12-03

**Context.** The two stores already have dashboards: the store's snapshot gauge could join the
`aurelius-atlas-elasticsearch.json` dashboard and the dump gauge could join `aurelius-atlas-keycloak.json`. The
question is where a maintainer who is asked "are the backups healthy" should look. The two backup mechanisms
have different owners (the store and the identity server) but one reader (the maintainer on call) and one
question (is every store protected, right now).

**Decision.** A separate dashboard, "Backups", with one row per store.

1.  **One screen answers one question.** A reviewer reads both stores against their bounds in one view.
    Split across two component dashboards, the answer needs two page loads and the reader holds the second
    store in memory while reading the first.
2.  **The component dashboards stay about the component.** The Elasticsearch dashboard answers "is the store
    healthy" (shards, breakers, memory) and the Keycloak dashboard answers "is the identity server healthy"
    (JVM, database). Backup freshness is a different question with a different cadence (hourly and daily, not
    per-request), so it earns its own surface rather than a row appended to a request-shaped page.
3.  **It mirrors the alert surface.** The two overdue rules already live together in the one alerting rules
    file (`aurelius-atlas-snapshot-overdue` and `aurelius-atlas-keycloak-backup-overdue`). The dashboard sits
    beside them as the read-before-you-page-on-call view, the way [Monitoring](../../../../docs/architecture/platform/observability/monitoring.md)
    pairs each alert with the dashboard that shows its evidence.

**Alternatives.**

- **Append backup rows to the two component dashboards.** Rejected: it splits the answer across two pages, and
  grows two dashboards whose subject is the running component, not its backup schedule.
- **A single stat per store on the Observability Stack dashboard.** Rejected: that dashboard is the stack
  watching itself (collector, Prometheus, Loki, Tempo); backup health is the stack watching the data stores, a
  different subject, and the row would mix the two.

### DD-967. Show the derived age and a within-bound verdict, not the raw epoch gauge

- **Status:** Proposed
- **Increment:** 10.19
- **Date:** 2026-12-03

**Context.** Both gauges hold the epoch seconds of the last success
(`aurelius_atlas_snapshot_last_success_seconds`, `aurelius_atlas_keycloak_backup_last_success_seconds`). That
is the shape DD-938 chose, so the rules could age them with `time() - max(gauge)`. See
[DD-938](../../../keycloak/specs/10-16-keycloak-database-backup/design.md#dd-938-report-backup-freshness-from-the-puller-not-the-cronjob).
A panel over the raw gauge is unreadable: it plots a number near 1.8e9 that never moves visibly, so a human
cannot tell a fresh backup from a stale one off a graph. The alert already reduces the gauge to a verdict; the
dashboard must give a human the same reading without a calculator.

**Decision.**

1.  **The age card plots `time() - max(<gauge>)` in seconds.** It rises between backups and drops to near zero
    when one lands. The threshold turns it red past the store's bound, the same two numbers the rules use
    (7200 for the hourly snapshots, 172800 for the daily dumps), so the card and the alert agree by
    construction.
2.  **A within-bound card states the verdict.** `max(<gauge>) > bool (time() - <bound>)` yields 1 or 0, and the
    panel maps them to "on time" and "overdue" through value mappings. A reader who does not want to compare an
    age to a bound reads the verdict instead.
3.  **The history chart shows the saw-tooth.** A flat rising line that never drops is the signature of a
    schedule that stopped succeeding, which a single instantaneous age card cannot show. A `now-24h` default
    window spans several hourly snapshots and at least one daily dump, so both saw-tooths are visible on load.
4.  **No-data is the correct empty state.** Both queries return no series when backups are off (dev), so the
    cards render "no data". That is the honest answer, not zero: a zero would read as a backup that just
    succeeded. This matches the two rules' `noDataState: OK` posture (DD-938). The four panel expressions were
    run against atlas-dev's live Prometheus: the snapshot age returned about 900 seconds and the backup age
    about 26,000 seconds, each series carrying the `exported_job` the panel filters on, and both `> bool`
    freshness probes returned 1. The two `gt` thresholds in the alert rules, 7200 and 172800, are the same two
    numbers the age cards turn red on, so the card and its alert cannot drift apart unnoticed.

**Consequences.**

- The dashboard adds no metric and no exporter. It reads the two series the increments before it already
  publish, so there is nothing new to scrape and no new credential; the two alert rules keep their authority
  and this is read-only over their inputs.
- The bounds are duplicated in this dashboard and in the two rules. They are the loss bound of ADR 026, which
  changes rarely; if one changes, the rule and this dashboard change together, and the two test files name the
  numbers so a drift fails a test rather than passing quietly.
