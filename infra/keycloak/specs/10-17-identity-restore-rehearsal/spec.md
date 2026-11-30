# 10.17 Identity restore rehearsal

- **Status:** in review
- **Pull request:** #510
- **Records:** no new ADR (stays inside
  [ADR 026](../../../../docs/architecture/adr/026-the-system-can-be-brought-back-from-a-named-snapshot.md)'s
  "what comes back" promise, and it is the rehearsal that record's R2 asks for). DD-940 to DD-942 below.
  This is Step C of finding FND-002, the closing evidence the
  [Atlas findings plan](../../../../docs/architecture/platform/remediation-high-findings.md#step-c-rehearse-a-restore-that-includes-people)
  names.

## Scope

Increment 10.16 put the Keycloak database on a daily `pg_dump`. A backup nobody has restored is a hope, and
finding FND-002 closes only on the sign-in of a person the realm file never named. This increment delivers the
restore and its rehearsal.

This increment delivers:

- a restore Job in the `atlas-keycloak` chart that replays the newest dump into an empty bundled database,
- the rehearsal: an e2e test that creates a Keycloak user, loses the database, restores it, and signs in as
  that user on the rebuilt cluster, through the Atlas server,
- the negative control in the same rehearsal, which proves the dump is what brings the people back.

This increment does not deliver:

- a copy of the dumps outside the cluster (a deployment adds it, as
  [Disaster Recovery](../../../../docs/architecture/platform/resilience/disaster-recovery.md) already says for
  the catalogue snapshots),
- the backup or restore of an external Keycloak database (`database.flavor=external`, which a deployment backs
  up with its own tools),
- a backup of the Atlas catalogue's own store, which increment 6.4 already rehearses (SNP-06).

## Semantics

Each rule the behaviour must obey, in plain words, with an id that tests name in
`@pytest.mark.covers(..., rules=["CHT-NN"])`.

| Id      | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| ------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CHT-146 | A release with a bundled database, `backup.enabled=true` and `restore.enabled=true` renders one Job named `<fullname>-db-restore`. `restore.enabled=false` renders no Job, and an external database renders none. `restore.enabled=true` with a non-zero `replicas` fails the render, because a Keycloak pod that boots before the restore fills the empty database with its own schema and the replay then fails.                                  |
| CHT-147 | The Job runs the same digest-pinned image as the bundled Postgres, and replays the newest `keycloak-*.sql.gz` on the backups claim (or the one `restore.dump` names) into the empty database over `sslmode=verify-full`, with the credentials read only from the database Secret. It waits for the database first. It starts no Keycloak and touches no realm file: the declarative state comes back on the next boot, on top of the restored data. |
| CHT-148 | With network policies on, the bundled database's ingress admits the restore pod (`app.kubernetes.io/component: database-restore`) on the database port, beside the peers it already admits. `restore.enabled=false` adds no peer.                                                                                                                                                                                                                   |

The rehearsal proves behaviour rather than a render, so its rules carry their own ids (RSR) and its evidence
is a sign-in, not a document. It runs in `apps/aurelius-atlas-server/e2e/test__identity_restore_e2e.py` beside
the catalogue's own rehearsal, on a Keycloak and a Postgres of its own (DD-940, DD-942).

| Id     | Rule                                                                                                                                                                                                                     |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| RSR-01 | A user the realm file declares signs in on the first cluster, and that sign-in reaches the Atlas server's verifier.                                                                                                      |
| RSR-02 | A user made through the admin API on the running cluster, with a password the realm file never held, signs in on that cluster.                                                                                           |
| RSR-03 | After the database is destroyed and the newest dump replayed onto an empty one, that console-made user signs in on the rebuilt cluster, the server's verifier accepts the token, and one catalogue entity reads with it. |
| RSR-04 | With the same loss and no dump replayed, the console-made user cannot sign in while the declared user still can — the control that makes RSR-03 mean the dump, not the realm file.                                       |

## Java origin

Not a port. Apache Atlas 2.4.0 ships no Keycloak and no restore. This increment implements the rehearsal that
[ADR 026](../../../../docs/architecture/adr/026-the-system-can-be-brought-back-from-a-named-snapshot.md) R2
requires and that finding FND-002 names as its closing evidence.

## Deviations

Not a deviation from Apache Atlas. It satisfies the rehearsal half of
[ADR 026](../../../../docs/architecture/adr/026-the-system-can-be-brought-back-from-a-named-snapshot.md)
(R2 "a restore produces a working system", demonstrated) for the identity provider, the store's snapshots
already demonstrated it for the catalogue in increment 6.4.

## Acceptance

The chart-contract suite `tests/test__charts_keycloak.py` renders the chart and asserts each rule above:

- CHT-146 in one Job test, with the off render, the external render, and the `replicas` refusal,
- CHT-147 in the same Job test (the wait, the file pick, the replay, the trust and credential shape),
- CHT-148 in the network-policy peer test.

Run with `uv run pytest tests/test__charts_keycloak.py` or
`npx nx test aurelius-atlas --target test -c ci`.

The rehearsal runs on every change to the server: `npx nx e2e aurelius-atlas-server -c ci`. It starts a
Keycloak and a Postgres of its own and never touches the shared `infra/*` services (DD-223). The two tests
name RSR-01 to RSR-04 on their `@pytest.mark.covers` markers: the first cluster's two sign-ins (RSR-01/02)
and the rebuild's (RSR-03) run in the positive test, and the negative control (RSR-04) in the other.

!!! WARNING "A passing chart-contract test does not close FND-002"

    A rendered restore Job proves the chart is wired. It does not prove a password came back. The closing
    evidence is the sign-in in item 3, which the plan names and the rehearsal runs on every change.
