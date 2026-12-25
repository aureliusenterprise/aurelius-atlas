# Testing Strategy

This page states how Aurelius Atlas is tested: the layers the gate stands on, and what each proves. The gate itself is defined once and runs everywhere ([ADR 014](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/014-the-gate-is-defined-once-and-runs-everywhere/index.md>)). It runs the same checks locally and in CI. The commands, file conventions, and failure triage are in the contributor guide: [Testing](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/contributor-guide/testing/index.md>). The merge bar for conversion work is the Definition of Done in the [conversion roadmap](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/conversion/index.md>).

## The layers

| Layer | What it proves |
| --- | --- |
| Unit | Functions and modules in isolation, milliseconds-fast, offline; the store is a stand-in client |
| Parity scenarios | REST behaviour equals Apache Atlas 2.4.0 — expectations read from its source and its own tests, each citing where (ADR 052) |
| Naming convention | Every public function and every specified rule id is named by a test marker, as a review pointer — not a gate ([ADR 056](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/056-behaviour-is-proven-by-executed-tests-not-by-a-trace-gate/index.md>)) |
| E2E (backend) | The **built image** against real services over TLS ([ADR 010](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/010-the-unit-validated-is-the-unit-that-ships/index.md>), [ADR 012](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/012-validation-runs-against-real-services/index.md>)) |
| E2E (frontend) | Critical user flows through the real browser stack |
| Visual | Visual regressions of the shared UI library — template slice, leaves with it (DD-019) |

Python units are milliseconds and offline-safe. E2E runs the shipped artifact against real services, never mocks of the things being shipped. Parity is the layer the conversion adds: a scenario states the request and the response Atlas gives. A visible difference is a recorded [deviation](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/conversion/deviations/index.md>), not a silent test change. Inside every layer, tests are written in the Arrange-Act-Assert shape. Set the world up, run the thing, and check the result. Tests have behavior-oriented names and reusable fixtures in place of copy-pasted setup ([AAA](<https://semaphore.io/blog/aaa-pattern-test-automation>)).

The e2e layer is tiered by criticality ([ADR 062](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/062-the-pull-request-gate-proves-the-critical-and-high-scenarios/index.md>)). Every scenario carries one of four levels. A pull request and the push to main run the same command: the critical and high levels on Chromium only. The weekly scan runs the whole suite on every browser, so a merge brings no test the pull request missed, and an engine-only break waits at most a week. A guard test refuses a scenario that carries no level. The levels, the risk matrix behind them, and the scores per component are in the [CI test tiers plan](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/platform/ci-test-tiers-plan/index.md>).

The current stack, named once as evidence: [pytest](<https://docs.pytest.org/en/stable/>) with [`pytest-cov`](<https://github.com/pytest-dev/pytest-cov>) and [`pytest-mock`](<https://github.com/pytest-dev/pytest-mock>) for the Python layers, [Testcontainers](<https://www.testcontainers.org/>) to bring the real services up under E2E, [Playwright](<https://playwright.dev/>) for the browser flows, [Vitest](<https://vitest.dev/>) for the Angular side, [Storybook](<https://storybook.js.org/>) with [Chromatic](<https://www.chromatic.com/>) for the visual layer, all orchestrated by [Nx](<https://nx.dev/>).

> [!NOTE]
>
> **A stand-in store client in units, a real store in e2e. Why both?**
>
> They prove different things at different costs. The stand-in keeps unit tests millisecond-fast and offline so a developer runs them constantly. The store integration itself, the part most likely to break against a real server, is proven where the unit of validation is the unit that ships: the built image against real services over TLS ([ADR 010](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/010-the-unit-validated-is-the-unit-that-ships/index.md>), [ADR 012](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/012-validation-runs-against-real-services/index.md>)).

## The CI gate

The gate is what protects production. No change reaches `main`, and nothing is released, without it. The stages, in the order they run:

1. **Quality**: formatting, linting, markdown, and secret scanning.
2. **Test + E2E**: the affected projects, secrets decrypted first, images built, and real services started. The executed results are the evidence. A change merges when its tests pass ([ADR 056](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/056-behaviour-is-proven-by-executed-tests-not-by-a-trace-gate/index.md>)).
3. **Artifact + inventory + scan**: the image, its contents inventory ([ADR 033](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/033-shipped-artifacts-carry-a-contents-inventory/index.md>)), and a vulnerability scan.
4. **Analysis**: code quality and security of the affected projects.

Merge requires all affected stages green. The test results and coverage are what reviewers read. The pipeline definition is in the repository's CI configuration.

Coverage is measured in every `-c ci` test run and uploaded to the analysis stage: SonarQube receives each project's `coverage.xml` / `lcov.info`, and its **quality gate is the coverage gate**. There is deliberately no second coverage flag in the pipeline. The last full review of what the suites prove covers coverage baselines and non-happy-flow representativeness per project. It is the [Test Suite Review](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/platform/delivery/testing-review/index.md>) ([DD-214](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/conversion/design-log/index.md#dd-214-the-test-suite-review-of-2026-10-24-scopes-the-hardening-increments>)).

## Indicators

The gate aims at delivery outcomes, not coverage for its own sake. The indicators follow the [DORA metrics](<https://www.devops-research.com/research.html>), with starting-point targets to be operationalized with business stakeholders:

| Indicator | Direction | Starting target | Intent |
| --- | --- | --- | --- |
| Change failure rate | Down | \< 15% | Less release risk, more confidence in delivery. |
| Mean time to restore | Down | \< 1 hour | Less customer impact when a failure occurs. |
| Lead time for changes | Down | \< 7 days | Predictable delivery from development to live. |

Each is measured from the system's own records: the failure rate from deployment logs and incident tracking, the restore time from detection to restoration in the incident record, the lead time from commit to deployment in the pipeline's metadata. Leading signals watch for trouble before users do: gate pass rates, the flaky-test rate and how quickly flakes are fixed, recurring regressions, execution time per layer, coverage of critical paths, and the share of changes that carry test updates.

> [!IMPORTANT]
>
> **Flaky tests are fixed, never skipped**
>
> A skipped test silently deletes the evidence the gate is made of: the report reads as green while the behaviour it stood for goes unproven. Retrying a flaky test hides its root cause: timing, isolation, or a shared environment. That is the bug worth fixing.

## Pointers

- Commands, conventions, flaky triage: [Testing guide](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/contributor-guide/testing/index.md>)
- Coverage baselines and the hardening plan: [Test Suite Review](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/platform/delivery/testing-review/index.md>)
- Gates and evidence: [ADR 014](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/014-the-gate-is-defined-once-and-runs-everywhere/index.md>), [ADR 015](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/015-a-change-answers-for-what-it-caused/index.md>), [ADR 056](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/056-behaviour-is-proven-by-executed-tests-not-by-a-trace-gate/index.md>)
- Realism: [ADR 010](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/010-the-unit-validated-is-the-unit-that-ships/index.md>), [ADR 012](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/012-validation-runs-against-real-services/index.md>)
- Parity method: [ADR 052](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/052-behaviour-is-specified-by-scenarios-read-from-the-reference-source/index.md>), the [parity library](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/api-reference/libs/python/aurelius-atlas-parity/index.md>)
- Per-project commands: each project's `AGENTS.md`
