# Operations Ownership

Two records name an owner and a written path where the system had none: the handling of operational
secrets ([ADR 028](../architecture/adr/028-operational-secret-handling-has-a-named-owner.md)) and the
response to a failure of the running system
([ADR 041](../architecture/adr/041-a-failure-of-the-running-system-has-an-owner-and-a-rehearsed-path.md)).
Both name the same role because this is one team.

## The owner

**The maintainers team** is the role whose two signatures carry every change
([ADR 044](../architecture/adr/044-every-change-carries-two-human-signatures.md)). It answers for:

- rotation, loss, and break-glass for real secrets and age keys (ADR 028 R1).
- the response to a failure of the running system, from noticing to closing (ADR 041 R1).

The owner is a role, not a person. When a person leaves, the duties move with the pull request that
removes their key from `.sops.yaml`. This page is the written path both records require (ADR 028
R2–R4, ADR 041 R2). The first rehearsals are scheduled at the bottom.

## Secret handling

Storage is decided by [ADR 008](../architecture/adr/008-secrets-never-in-plaintext.md): `.env.enc`
per project, encrypted with SOPS to the recipient set in `.sops.yaml`. Per-person age keys are at
`secrets/keys.txt` and are never committed.

- **Adding a person: the rehearsed case, and the easy direction.** The person generates a key on
  first devcontainer start.
- A reviewed change adds it to `.sops.yaml`.
- The key tooling (`update-keys`, the `rotate-keys` workflow) re-encrypts every `.env.enc` for the
  new set.
- **Urgent rotation: suspected leak, forced expiry.** Any one maintainer acts without waiting:
  rotate the value at its origin, update the project's `.env`, run `nx encrypt <project>`, ship
  under the normal gate with expedited review, and note the old value's exposure window in the
  commit message.
- **Key loss: the declared answer (ADR 028 R3).** Data encrypted to a lost key alone is
  unrecoverable. There is no personal-key escrow, by design. The person regenerates a key and
  membership repairs through re-encryption signed by every remaining recipient. The consequence is
  owned by the team, written here, not discovered in an incident.
- **Break-glass: temporary access (ADR 028 R4).** Any maintainer may decrypt and share one value,
  for a stated reason, to a named recipient. The grant is logged in the project's issue log with
  the value name, reason, and expiry. The team reviews grants at the dependency-review cadence.

## Rotating the build-path secret set (FND-014)

The self-hosted build pool held the age key that decrypts every `.env.enc` until increment 23.1 gated
it ([ADR 073](../architecture/adr/073-unreviewed-code-never-reaches-a-secret.md), DD-946). The pool went
live 2026-10-25, so treat that date to the gate as the exposure window. Rotate everything below in this
order. Rotation is an operator act: it needs two maintainers, GitHub organisation access, and the
`atlas-dev` cluster. The code change never rotates anything.

!!! IMPORTANT "Two people, in this order (ADR 028 R1/R6)"

    One maintainer rotates each value. A second makes sure that no `.env.enc` still decrypts with an old
    recipient, because a key that lost every recipient makes its data unrecoverable on purpose. Land the
    reviewer gate (23.1) first, then burn the old key. Do not rotate before the gate lands. An unreviewed
    run would receive the new key the same way.

| #   | Value                                   | Home                                                           | How to rotate                                                                                                                                                                                                                                                                                                                                |
| --- | --------------------------------------- | -------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | The age key behind `AGE_SECRET_KEY`     | GitHub repository secret, plus its public half in `.sops.yaml` | Make a new key pair (`age-keygen`). Add the new public key to `.sops.yaml` and remove the old one. Merge to `main`. The `rotate-keys` workflow re-encrypts every `.env.enc` with the old private key to the new recipient set. After that run is green, set `AGE_SECRET_KEY` to the new private key. The old private key then opens nothing. |
| 2   | The four recipient keys in `.sops.yaml` | `.sops.yaml`                                                   | In the same merge as step 1, drop any public key that no longer maps to a person on the team. A reviewer must attribute every remaining key to a person before the merge.                                                                                                                                                                    |
| 3   | `DOCKERHUB_USER` / `DOCKERHUB_PASSWORD` | GitHub secrets (org or repository)                             | Reset the access token at the origin (Docker Hub). Update the secret. These rode the same three build jobs, so the window is the same.                                                                                                                                                                                                       |
| 4   | The classic PAT in `atlas-arc-auth`     | `arc-runners` namespace, `atlas-dev` cluster                   | Make a new classic PAT with the `repo` scope. Update the secret and redeploy the scale set: `kubectl -n arc-runners create secret generic atlas-arc-auth --from-literal=github_token="$NEW_PAT" --dry-run=client -o yaml \| kubectl apply -f -` then `./install.sh scale-set-shapea`. Delete the old PAT in GitHub.                          |

Record the rotation the way ADR 028 asks: name each value, the operator, and the old value's exposure
window in the commit message or the linked pull request. Add one line to `infra/arc/README.md` naming
what the pool can no longer reach, which is the finding's closing evidence.

## Incident response

This is the path from first signal to all-clear (ADR 041 R2). The owner is the maintainers team.

1. **Noticing:** a symptom appears, or an alert fires
   ([ADR 040](../architecture/adr/040-the-system-raises-its-hand-when-it-is-broken.md)). The alert links
   its steps on [Incident Management](../architecture/platform/resilience/incident-management.md). The first
   person to notice is the recorder, not the decider.
2. **Triage:** any maintainer is the decider. Confirm impact and choose investigate, mitigate, or
   accept. Mitigation on dev systems needs no permission. A mitigation that touches real data needs
   a second maintainer.
3. **Act:** the decider acts or delegates. The evidence is inside the system (ADR 016): the
   observability stack (Grafana, Prometheus, Loki, Tempo), the server's logs, and the store's health
   endpoint, reachable without provisioning anything external (ADR 041 R4).
4. **Escalate:** possible data loss pulls in the dataset's owner (below). Suspected secret exposure
   switches to the rotation path above.
5. **All-clear and record:** the decider declares the end and writes the one-page record: symptoms,
   actions, cause, and follow-ups (ADR 041 R5), in
   [Incidents](../architecture/platform/resilience/incidents/index.md). Follow-ups that should become
   triggers become alert rules (ADR 041 R6).

## Dataset Ownership

[ADR 042](../architecture/adr/042-every-dataset-has-an-owner-who-answers-for-it.md) R1/R5/R6: the
owner is the workspace project that writes the dataset, named beside it. A new dataset arrives with
its owner named in the change that creates it. This is one line, not a ceremony.

| Dataset                                                                            | Owner                                                           |
| ---------------------------------------------------------------------------------- | --------------------------------------------------------------- |
| Elasticsearch: `aurelius-atlas-typedefs` (entity indices from 2.2, audit from 3.5) | `aurelius-atlas-server`                                         |
| Keycloak realm and its Postgres database                                           | `infra/keycloak`                                                |
| Operational signals (metrics, logs, traces)                                        | `infra/observability`, custodian of a shared store (ADR 042 R2) |

The catalogue's store has one writer, the server, so shape arbitration has no live subject in the
spine. It applies from the first dataset with a second reader-writer.

## Rehearsals (scheduled)

- **First rehearsal of the secret paths** (rotation, loss, break-glass) on dev secrets in a dev
  environment, before the first deployment that keeps real data (ADR 028 R2).
- **Game-day of the incident path** on the dev stack, yearly and after a change to an alert or its
  steps (ADR 041 R3). The first walked "Server silent" on 2026-11-05
  ([record](../architecture/platform/resilience/incidents/2026-11-05-rehearsal-server-silent.md)). Each
  rehearsal leaves a record and fixes what it found.
