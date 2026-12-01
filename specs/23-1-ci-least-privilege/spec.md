# 23.1 The build pool holds no key for unreviewed code

- **Status:** planned
- **Pull request:** —
- **Records:** ADR 073, DD-943 to DD-947. Closes finding
  [FND-014](../../docs/architecture/platform/remediation-high-findings.md#fnd-014-separate-the-build-from-the-decryption-key)
  step D.

## Scope

The CI pipeline runs on the self-hosted pool (`atlas-ci-shapea`, `infra/arc`). Three of its jobs pass
`SOPS_AGE_KEY` in a step `env` (`.github/workflows/ci.yaml`: the unit-test, e2e, and SonarQube steps).
That key decrypts every `.env.enc` in the repository. The jobs build and test code from a pull request
before a human reviewed it, on a privileged runner that has the whole repository mounted. That is the trust
boundary finding FND-014 names.

The published images do not have this problem. They come from `.github/workflows/publish.yaml`, which runs
on `ubuntu-latest`, never sees the age key, and fires only on a `v*.*.*` tag. The signing key is already
separate. This increment separates the age key the same way.

This increment delivers:

| Deliverable                                             | Where it lands                      |
| ------------------------------------------------------- | ----------------------------------- |
| A GitHub environment that gates the key on a human sign | Repo settings + `ci.yaml`           |
| The key-free tree checks kept automatic                 | `.github/workflows/ci.yaml`         |
| The key-holding steps moved behind the gate             | `.github/workflows/ci.yaml`         |
| An offline gate that proves the boundary                | `tests/test__ci_secret_boundary.py` |
| A note on what the pool can no longer reach             | `infra/arc/README.md`               |

This increment does not deliver:

| Not delivered                                       | It lands in                                                                                           |
| --------------------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| Removing the age key from the build path altogether | The durable fix that commits dev defaults (DD-943, "Not chosen").                                     |
| Rotating the exposed secrets (finding step E)       | The operator runbook in [Operations Ownership](../../docs/contributor-guide/operations-ownership.md). |
| The GitHub App for the pool's auth (finding step F) | Enterprise Cloud, when the organisation moves.                                                        |

## Semantics

The rules keep the `CIP` prefix. Each one is a property the pipeline must hold after this increment, and
each has a test in `tests/test__ci_secret_boundary.py` that names it.

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                      |
| ------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CIP-01 | A job that builds or tests pull-request code reaches `SOPS_AGE_KEY` only after a named reviewer approves that run. The approval is the GitHub environment's required reviewer, not the `if:` guard alone.                                                                                                                                                 |
| CIP-02 | Every key-holding job (unit tests, e2e, SonarQube) waits on one gate job — directly, or behind a job that already waits on it — and that job alone declares `environment: ci-secrets` with a required reviewer. On `main` the gate skips and the jobs run unattended. The weekly `scan.yaml` keeps the key without a gate, because it builds only `main`. |
| CIP-03 | The key-free tree checks stay automatic. The tree checks (pre-commit, the strict docs build, chart lint and render, the e2e classification) run on every pull request with no approval and no key.                                                                                                                                                        |
| CIP-04 | One approval releases one run: the key-free checks never wait for a reviewer, and a reviewer approves the gated jobs once, through the single gate job. Where a job mixes key-free checks and a key-holding step, the key-holding step moves to a gated job (DD-944).                                                                                     |
| CIP-05 | A fork pull request stays skipped exactly as today (CHT-102). A fork never reaches the environment, the pool, or a secret. This increment changes nothing there.                                                                                                                                                                                          |
| CIP-06 | `rotate-keys.yaml` keeps `SOPS_AGE_KEY` and stays main-only. It is the one job that must hold the key, and a pull request never runs it. This increment changes nothing there.                                                                                                                                                                            |
| CIP-07 | An offline test reads `.github/workflows/ci.yaml` and fails if any key-holding job does not wait on the gate. It is the gate the finding asks for: "no `SOPS_AGE_KEY` in any job that builds unreviewed code".                                                                                                                                            |
| CIP-08 | A job that reads any repository secret (`secrets.*`: the age key, the registry password, the Sonar token, the Chromatic token) waits on the same gate as the key jobs. The run's ephemeral `github.token` is not a secret and is exempt (DD-947).                                                                                                         |

## Why a gate and not removal

The cheap and complete fix is to stop decrypting on the build path: commit the dev-default `.env` values in
plaintext, move `SONAR_TOKEN` to a secret, and delete the `decrypt` dependency for `test`, `e2e`, and
`sonar`. That removes the key, so nothing on the pool can reach it. It is recorded as the alternative not
chosen, and why, in DD-943.

The chosen control keeps `.env.enc` and `decrypt`. It puts the three key-holding steps behind a required
reviewer, so unreviewed code cannot reach the key. The property the finding protects holds: a pull request's
code builds only once a human approved the run. The honest limit is stated here and in CIP-03: this is an
approval gate, not key removal. A maintainer who approves a run releases the key to the pool for that run.

!!! IMPORTANT "The finding's evidence line needs the functional reading"

    The closing evidence in the remediation plan reads "No `SOPS_AGE_KEY` in any job that builds unreviewed
    code". The word _builds_ carries the decision. This gate reads that line functionally: the key is still
    written in `ci.yaml`, but no job runs it against code a human has not approved. A reader who reads the line
    literally expects the key to disappear from the file, and this increment does not do that. The maintainer
    who signs off FND-014 must say which reading they accepted, and DD-943 records the choice.

```mermaid
flowchart LR
  P["Pull request pushes"] --> T["Key-free checks<br/>(automatic, no key)"]
  P --> G{"Key-holding job:<br/>environment gate"}
  G -->|"no reviewer yet"| W["Job waits<br/>no step runs, no key"]
  G -->|"reviewer approves"| R["Pool runs with the key"]
  F["Fork pull request"] --> X["Skipped (CHT-102)<br/>no pool, no secret"]
```

The diagram shows the whole result: the cheap checks stay automatic, the key reaches the pool only past a
human approval, and a fork is still locked out.

## Java origin

This ports nothing. The change is in CI and repository settings, not in Atlas behaviour. It adds no row to
[Java map](../../docs/architecture/conversion/java-map.md).

## Deviations

None from Apache Atlas. This increment does not change an answer the server gives. It adds no row to
[Deviations](../../docs/architecture/conversion/deviations.md).

## Acceptance

| Check                                                          | Command                                                      | Level |
| -------------------------------------------------------------- | ------------------------------------------------------------ | ----- |
| Every CIP rule has a test that names it                        | `uv run aurelius-atlas-trace check` scoped to this increment | 0     |
| No key-holding step in an ungated job                          | `uv run pytest tests/test__ci_secret_boundary.py -q`         | 0     |
| The key-free checks still run on a pull request                | a pull-request `validate` run reaches the gate in its log    | 1     |
| A pull request pauses for approval before the key-holding jobs | a new pull request shows `Waiting` on the gated jobs         | 1     |
| A reviewer approval releases the job and it passes             | approve one run, watch `e2e` and `scan-sonar` finish         | 2     |
| The weekly `scan.yaml` runs unattended                         | `gh workflow run scan.yaml` on a branch, watch it pass       | 1     |
| Lint and the docs gates hold                                   | `nx lint`, `uv run zensical build --strict`                  | 0     |

## Design decisions

The reasoning lives in [design.md](./design.md) as DD-943 to DD-947. DD-943 weighs the gate against removing
the key. DD-944 decides which jobs wait for a reviewer. DD-945 fixes the environment shape (who approves,
how long the wait is bounded). DD-946 records what the operator still must do (the rotation, step E).
DD-947 widens the gate from the age key to every repository secret, so Chromatic's token waits too.
