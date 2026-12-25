# Testing

This page explains how to run the gate locally and how to write tests that satisfy it. [Testing Strategy](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/platform/delivery/testing/index.md>) defines the layer map and what each layer proves. [ADR 014](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/014-the-gate-is-defined-once-and-runs-everywhere/index.md>) defines the gate's rules. This page contains the commands and conventions.

## Running the gate locally

The same checks CI runs, available before you push:

```
npx nx test <project> -c ci
npx nx e2e <project> -c ci
npx nx affected -t test e2e -c ci
```

Always use `-c ci` for test targets. The default is watch mode, which never exits.

> [!WARNING]
>
> **Without `-c ci`, tests run in watch mode and never exit**
>
> A bare `nx test <project>` starts Vitest in watch mode. It keeps the process running and blocks every later step that waits for it. The symptom is a "hung" build that is really an idle watcher. This is expected, not a broken setup. Add `-c ci` and the test runs to completion with coverage.

The trace tool is a local aid, not a gate: `uv run aurelius-atlas-trace check` runs collection only, no tests, and prints the functions and rule ids that no test names. CI proves behaviour by running the suites ([ADR 056](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/056-behaviour-is-proven-by-executed-tests-not-by-a-trace-gate/index.md>)); if you use the check and it finds a gap, fix it by writing the test, not by editing the check.

## Writing tests

- **Python**: test files `test__*.py` under `tests/`, functions `test__<function_name>_<scenario>`. Async tests use `pytest-asyncio`; fixtures live in `conftest.py`; `pytest-cov` collects coverage. Unit tests of store code use the fake client from `aurelius_atlas_store_es.testing.fake`; containers come from `aurelius_atlas_store_es.testing.container`.
- **TypeScript**: `.spec.ts` co-located with source (analog pattern), Vitest via `@nx/vitest`.
- **Test data**: created through fixtures, never shared mutable state. TLS material comes from `nx certgen` (`tls.json` per project, ephemeral mkcert CA — see [TLS Certificates](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/contributor-guide/tls-certificates/index.md>)); E2E containers get per-run CAs, and compose health checks gate startup.

### Naming what a test proves

`@pytest.mark.covers("<dotted.path>", rules=["ENT-07"])` names the function under test and the specification rules it checks. It is a review convention ([ADR 056](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/056-behaviour-is-proven-by-executed-tests-not-by-a-trace-gate/index.md>)): the marker points a reviewer from a rule id to the test that proves it.

- **Every new public function gets a test that names it** — the test is the proof of behaviour; the marker is how a reviewer finds it.
- Every rule id in an increment's spec gets a test that names it the same way.

## Flaky tests

1. Record the recurring failure pattern from CI (the job logs keep the evidence per change).
2. Find the root cause — timing, isolation, shared environment — before any retry is considered.
3. Fix the test or the product; do not skip. A test that cannot be made deterministic is removed with a note naming why, not annotated away.

> [!IMPORTANT]
>
> **Flaky tests are fixed, never skipped**
>
> A skipped test silently deletes the evidence the gate is made of: the run reads as green while the behaviour it stood for goes unproven. Retrying a flaky test hides its root cause — timing, isolation, shared environment — which is the bug worth fixing.

## Pointers

- What each layer proves: [Testing Strategy](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/platform/delivery/testing/index.md>)
- Realism rules: [ADR 010](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/010-the-unit-validated-is-the-unit-that-ships/index.md>), [ADR 012](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/012-validation-runs-against-real-services/index.md>)
- Parity scenarios: [ADR 052](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/052-behaviour-is-specified-by-scenarios-read-from-the-reference-source/index.md>), the [parity library](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/api-reference/libs/python/aurelius-atlas-parity/index.md>)
- Per-project commands: each project's `AGENTS.md`
