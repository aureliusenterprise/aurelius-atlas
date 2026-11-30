# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). Their
[rules](../../../../docs/architecture/conversion/design-log.md#rules) still
apply: an accepted entry is never edited except its status line, and a changed
decision is a new entry that supersedes the old one.

## Entries

### DD-940. Rehearse the identity restore as a sign-in on a rebuilt cluster, not as a chart test

- **Status:** Proposed
- **Increment:** 10.17
- **Date:** 2026-11-30

**Context.** Increment 10.16 shipped the daily `pg_dump`, and finding FND-002 still stands open. The findings
plan names the closing evidence: a person the realm file never declared signs in on a cluster brought back from
the dump. A chart-contract test proves the restore Job renders and dials the database over TLS with the right
Secret. It cannot show that a password came back, because the thing at risk is the bytes in `user_credential`
and `fed_user_attribute`, which only a sign-in exercise.

**Decision.** The rehearsal runs in the server's e2e suite, beside the catalogue's own rehearsal (SNP-06), and
its assertion is a sign-in.

1.  **Sign-in, not row count.** A token exchange for a console-made user is the assertion. The suite also runs
    the server's own verifier over that token and reads one catalogue entity with it, so the evidence covers the
    server's trust of the identity too, not only Keycloak's.
2.  **A negative control in the same suite.** A second run rebuilds the cluster from the realm file alone, with
    no dump replayed. There the console user cannot sign in and the declared user still can. Without it, a
    passing positive run could mean the realm file brought the user back, and the dump proved nothing. The probe
    of 2026-11-30 showed Keycloak logs `Realm 'master' already exists. Import skipped` on a restored database,
    which is why the control is not a formality.
3.  **Its own Keycloak and Postgres, never the shared dev ones.** The suite starts an ephemeral pair on their
    own network with their own CA and destroys them at the end. The rehearsal deletes a database volume, which
    is the one thing DD-223 forbids near a shared service, and the suite runs in parallel with every other e2e
    suite in CI.

**Consequences.**

- The rehearsal costs about a minute of CI time, dominated by two Keycloak boots. Both images are already pulled
  by the infra suites, and a cold boot measured 10 seconds in the probe.
- The shared dev Keycloak keeps the realm the suite reads for every other suite. The rehearsal reads the same
  realm file the chart byte-copies, so it rehearses the asset production installs rather than a fixture invented
  for the test.
- A CI runner that cannot start containers skips the suite the same way the other Docker suites skip. The chart
  contract tests still run there, so a render regression is never unguarded.

### DD-941. A restore Job that replays a dump into an empty database, gated on `replicas` 0

- **Status:** Proposed
- **Increment:** 10.17
- **Date:** 2026-11-30

**Context.** 10.16 deferred the restore until it could land with a rehearsal, so that a restore Job could not
exist on paper while nobody knew whether passwords came back. The shape has one trap. Keycloak runs its own
schema migration at boot. A pod that starts against an empty database writes a fresh, empty schema, and the
replay of a dump from the old database then fails on the rows that already exist.

**Decision.**

1.  **`restore.enabled` renders a Job and refuses a running Keycloak.** The gate is `replicas=0`, the
    server chart's own rule for its snapshot restore (SNP-07), and it is a `fail` rather than a warning: a
    release with both on answers with a failed Job and no explanation. The Job never starts Keycloak.
2.  **The Job replays the newest dump.** It mounts the backups claim, picks `keycloak-*.sql.gz` newest
    first, or the file `restore.dump` names, and pipes `zcat` into `psql`. It waits for the database port
    first, because a Job pod starts before the StatefulSet's pod is scheduled on a new node. The same
    image, Secret and `sslmode=verify-full` trust as the backup CronJob, so no new credential exists.
3.  **The realm file is not the Job's business.** After the replay, the operator starts Keycloak as the chart
    normally does. Its import finds the realm already present and skips it, which is the behaviour the probe
    measured. The declarative parts therefore stay the chart's job, and the Job stays a copy of the database.

**Consequences.**

- The restore is a two-command procedure for an operator: `helm upgrade` with `replicas=0` and
  `restore.enabled=true`, wait for the Job, then `helm upgrade` back. [Backup & Restore](../../../../docs/architecture/platform/resilience/backup-and-restore.md)
  writes it out beside the catalogue's.
- A dump older than the schedule is replayed as it is. Writes since it are lost, the same bound CHT-142's
  retention and DD-936 already state for the catalogue.
- A cluster whose database volume survives does not need this Job at all: its data is already there. The Job is
  for the loss of the volume, which is the case that loses the people.

### DD-942. Reuse the ephemeral Postgres harness rather than the shared dev stack

- **Status:** Proposed
- **Increment:** 10.17
- **Date:** 2026-11-30

**Context.** The rehearsal needs a Keycloak whose database it may destroy, and a server that trusts it. The
repository has the pieces in two places: the store's test container (`aurelius_atlas_store_es.testing.container`)
builds its own CA with `trustme` and hands it to clients, and the e2e suites talk to the dev Keycloak through
`https://keycloak.localhost:8443`, whose certificate that hostname already covers.

**Decision.**

1.  **A small Keycloak test container, on plain http.** The rehearsal's subject is the people in the
    database, not the transport to them, so the ephemeral issuer serves plain http on the loopback port Docker
    publishes rather than minting a CA. It mounts the real realm asset and the placeholder values it needs.
    The names still matter: an issuer's `iss` claim is the listener that minted the token, so the issuer
    the suite mints from and the issuer the server verifies are one loopback URL. There is no certificate to
    trust, because the rehearsal never leaves the machine (DD-202).
2.  **The server's verifier is the assertion's last step.** The suite builds `KeycloakAuth` pointed at the
    loopback issuer and calls its `verify` on the recovered token, then reads one catalogue entity with it. This
    proves the whole chain, issuer to authorizer, with the same code the server runs.
3.  **The dump file travels on a host directory, not a volume.** The rehearsal's point is a copy that lives
    apart from the data, so a bind mount of a temp directory matches what the chart's separate claim means, and
    it survives the database container it was written from.

**Consequences.**

- The rehearsal adds no TLS trust of its own and pulls in no `trustme`. The transport stays covered where it
  actually ships: the chart's CHT-139 contract tests still pin the `verify-full` TLS path for the real Keycloak.
- The placeholder values the realm asset needs come from the project's decrypted `.env`, which the e2e target
  already injects. No suite gains a secret, and the suite fails loudly without the SOPS key the way every other
  suite does.
- A second realm file is not written for the test. Reading `import/master.json` means a change that breaks the
  real realm's import breaks the rehearsal too, which is the coupling wanted.
