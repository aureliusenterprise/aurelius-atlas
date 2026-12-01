# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). Their
[rules](../../docs/architecture/conversion/design-log.md#rules) still apply: an accepted entry is never
edited except its status line, and a changed decision is a new entry that supersedes the old one.

## Entries

### DD-943. Gate the age key behind a reviewer, before removing it from the build path

- **Status:** Proposed
- **Increment:** 23.1
- **Date:** 2026-12-01

**Decision.** Put the three key-holding CI steps behind a GitHub environment with a required reviewer. A
pull request's build, integration, and SonarQube jobs run only after a named person approves that run. Keep
`.env.enc`, `decrypt`, and `SOPS_AGE_KEY` in `ci.yaml` as they are.

**Reason.** Finding FND-014 protects one property: code nobody reviewed must not reach the key that decrypts
every `.env.enc`. The pool is privileged and mounts the repository, so once a key is in a job's environment
the code running in that job can read it. The only same-repo pull-request path that carries unreviewed code
is one a maintainer pushed to a branch. A fork is already skipped (CHT-102). A required reviewer sits
exactly on that path: the run pauses until a human, who is the same person who reviews the code, releases
the key. The property holds without touching the secret storage ADR 008 decided.

**Alternatives.**

- **Commit the dev defaults, delete the build-path decryption.** This is the cheaper end state and the one
  the finding's step D2 names first: track each project's dev-default `.env` as plaintext, move
  `SONAR_TOKEN` to a repository secret, and drop `SOPS_AGE_KEY`. Nothing on the pool could reach the key.
  It lost on scope and on one open unknown, both real. It edits 33 projects' encrypted env and the plugins
  that wire `decrypt` (`tools/plugins/python.ts`, `sonarqube.ts`, `docker-compose.ts`, `sops-*.ts`).
  And a plaintext dev `.env` in a public repository must be proven to hold no credential the organisation
  uses anywhere but dev. The one concrete unknown is whether a deployment's `SONAR_TOKEN` or a dev
  Keycloak password is also a real credential (DD-943 follow-up). That proof is its own increment. The
  gate can land now. The removal can land after it.
- **Keep only the existing `if:` guard (do nothing more).** A fork PR is skipped and gets no secrets
  today. But a same-repo branch needs no review to run on the privileged pool with the key, and the `if:`
  is one condition in a 700-line workflow. The finding calls the `if:` a mitigation, not the fix, and this
  entry agrees.
- **A GitHub environment without a required reviewer (secrets only).** Secrets would still reach every
  pull request automatically, because an environment with no protection rule injects its secrets on any
  event. It would move the key from a step `env` to the job `env` and change nothing about reachability.

**Consequences.**

- The finding's evidence line ("No `SOPS_AGE_KEY` in any job that builds unreviewed code") is read
  functionally, not literally: the key stays in the file, the gate is what satisfies "unreviewed". The
  sign-off record says so (spec, callout).
- A pull request stops being fully automatic for the key-holding jobs. A human must click. DD-944 bounds
  where, and DD-945 names who.
- The removal path stays open and gets smaller. The gate is one PR, and the plaintext-dev-defaults work is a
  later increment that can be split per project.
- **Revisit** when a deployment's dev credentials are proven dev-only or moved: at that point delete the
  `decrypt` dependency and the key from `ci.yaml`, and supersede this entry.

### DD-944. Keep the key-free checks automatic, gate only the key-holding jobs

- **Status:** Proposed
- **Increment:** 23.1
- **Date:** 2026-12-01

**Decision.** Split `validate`. The key-free tree checks (checkout, install, pre-commit, strict docs build,
chart lint and render, e2e classification) stay in a `validate` job with no key and no gate. The unit-test
step leaves `validate` for a gated job, because a GitHub environment applies to a whole job, not one step.
`e2e` keeps its shape and gains the gate. `scan-sonar` gains the gate _and_ a `needs: unit-tests` edge, so
it waits for the coverage the SonarQube job uploads (the coverage handoff that lived inside `validate`
before the split).

**Reason.** CIP-03 requires the cheap checks to keep running on every pull request without a reviewer, so
the gate does not slow the ordinary loop. An `environment:` declaration is a job-level input: it cannot
cover only the `Run unit tests` step while leaving the earlier steps free (the actions/cache and
registry-login steps would wait too). The only way to hold a key in one step and keep the rest automatic is
two jobs.

**Alternatives.**

- **Gate the whole `validate` job.** Rejected on CIP-03: it would make lint, the docs build, and the chart
  checks wait for a reviewer on every pull-request push, so the first thing a contributor sees becomes a
  `Waiting` state.
- **One gated job for everything.** Same cost as above, worse: it also blocks the fan-out's
  `needs: validate`, so a reviewer delay stalls the whole pipeline including `chromatic`, which needs no
  key at all.

**Consequences.**

- `validate` becomes the key-free job the fan-out depends on. A new job (named for its product, the unit
  coverage the SonarQube job uploads) carries the gated unit tests and their coverage artifact. `e2e` and
  `chromatic` fan out on `validate` alone, but `scan-sonar` also needs `unit-tests` for that artifact: it
  must not start until the coverage is uploaded (run 46596911248 raced the upload with no such edge).
- The pool's warm-pod budget (DD-232, three runners) is unchanged in shape, but a gated job occupies a
  runner only after approval, so an unapproved run costs no runner time.

### DD-945. One shared environment, the maintainers team as its reviewers

- **Status:** Proposed
- **Increment:** 23.1
- **Date:** 2026-12-01

**Decision.** Define one environment, `ci-secrets`, with a required-reviewer protection rule whose
reviewers are the maintainers team. A GitHub environment approves a whole job, so rather than declare it on
each key-holding job (which would mean one approval per job), a single tiny gate job `approve-secrets`
declares the environment and does nothing else. The key-holding jobs (`unit-tests`, `e2e`, `scan-sonar`)
`needs: approve-secrets` and run on its success; on `main` the gate job skips, so they run straight through.
Leave `chromatic`, the key-free `validate`, and the weekly `scan.yaml` ungated.

**Reason.** ADR 028 R1 puts secret handling with the maintainers team. The same two signatures that carry a
change (ADR 044) are the people qualified to say "this run may hold the age key", because they have just
read its diff. One environment keeps the approval a single deliberate act and the audit one place. A
environment's required reviewer is evaluated per job, so three gated jobs would each pause for their own
approval (GitHub community discussion 174381); a single gate job collapses that to one click per run. The
gate is a no-op step, so the approved job costs no runner time. On `main` the gate's `if:` is false, the job
reports `skipped`, and the dependents' `needs.approve-secrets.result == 'skipped'` lets them run, so
merge-to-`main` stays unattended. The weekly `scan.yaml` runs on GitHub-hosted runners (`ubuntu-latest`), on
a schedule or a manual dispatch, and builds only `main`. A human already reviewed that code when it merged,
so a reviewer pause adds nothing. CIP-02 and CIP-06 keep those two facts separate.

**Alternatives.**

- **Declare the environment on each key-holding job.** Three approvals for one run, because environment
  review is per job. Rejected: more friction, three audit trails, and no extra protection, because the key
  is the same for all three.
- **Reviewers from a wider team.** The finding's risk is the key, and ADR 028 says the key's owner is the
  maintainers team. Widening who can release the key widens exactly the boundary FND-014 is about.
- **A wait timeout.** A gated run waits indefinitely by default. A short timeout that auto-runs would
  defeat the gate, and a short timeout that auto-cancels would fail pull requests while a reviewer sleeps.
  Leave the wait bounded by people, not a clock, and record the cadence in the runbook (DD-946).

**Consequences.**

- A pull request's key-holding jobs sit `Waiting` until a maintainer approves. The repository needs a
  written cadence for who approves and how quickly, or the gate becomes a wall people route around.
  DD-946's runbook carries it.
- Environment approval history is the audit trail for every release of the key to the pool. It joins the
  break-glass log ADR 028 R4 already keeps.

### DD-946. The gate ships with a rotation runbook, because the key was already exposed

- **Status:** Proposed
- **Increment:** 23.1
- **Date:** 2026-12-01

**Decision.** Land the gate and a written rotation runbook together. The runbook lives in
[Operations Ownership](../../docs/contributor-guide/operations-ownership.md) and lists, in order, what to
rotate and where each value lives. The code change does not rotate anything. Rotation is an operator act
that needs two people and cluster and organisation access.

**Reason.** The age key was in jobs that ran unreviewed code until now. The pool went live 2026-10-25, so
the exposure window is the period since then. Capping the blast radius without rotating the value that
leaked leaves the finding half closed. ADR 028 R2 makes urgent rotation a rehearsed path with a named owner,
and its acceptance note says the rotation paths live in that guide. This increment is what makes the path
real.

**Alternatives.**

- **Gate now, rotate later as an open task.** Rejected: "later" with no written order is how the rotation
  never happens, and the finding stays open.
- **Rotate before the gate lands.** Rejected: rotation alone does not change the boundary. The next
  unreviewed run would get the new key just the same. The gate must land first, then the old key is
  burned.

**Consequences.**

- Two maintainers rotate, per ADR 028: one rotates, a second makes sure no `.env.enc` still decrypts with
  an old recipient (a key that loses every recipient makes its data unrecoverable on purpose).
- The runbook names each item and its home (the `AGE_SECRET_KEY` secret, the four `.sops.yaml` recipients,
  `DOCKERHUB_USER` / `DOCKERHUB_PASSWORD`, the `atlas-arc-auth` classic PAT). It states the order,
  because `rotate-keys` re-encrypts every `.env.enc` once `.sops.yaml` merges, which is what retires the
  old key on `main`.
- **Follow-up:** the rotation record goes in the commit message per ADR 028, and a note in
  `infra/arc/README.md` states what the pool can no longer reach. Both are the finding's closing evidence
  rows.
