# Workspace Context

This is **Aurelius Atlas** — a Python re-implementation of Apache Atlas that keeps the
Atlas REST API and the original Atlas dashboard, and stores everything in Elasticsearch 9.
It was adopted from the Aurelius Project Template; the template's rules below still apply.

The conversion from Java proceeds in **increments**. Before writing Atlas code, read
[Conversion Workflow](#conversion-workflow) and the ledger in `docs/architecture/conversion/`.

This file covers **workspace-wide** rules only. Every project has its own
colocated `AGENTS.md` (wiring, conventions, removal) and `README.md` (what it
is). Before editing a project, read its `AGENTS.md` and `README.md` first —
there is no central index.

## Quick Start

1. **Install dependencies**: `npm ci` (root) + `uv sync`
2. **Docker Hub login**: `docker login` — all base/infra images come from `dhi.io` (Docker Hardened Images)
   and pulls fail as `unauthorized` without it.
3. **Run an app**: `npx nx serve <project>` — required dev infrastructure (Keycloak,
   Elasticsearch, observability) starts automatically via target `dependsOn`; there is no root
   compose file.
4. **Run pre-commit**: `pre-commit run --all-files` (fix any issues)
5. **Verify**: `nx run-many --target=test -c ci` (or target a specific project)

> [!WARNING]
> Fresh clones fail tests until a SOPS age key exists (`secrets/keys.txt`, generated on first
> devcontainer start) AND the key is registered in `.sops.yaml`. Nearly every `test`/`serve`/`e2e`
> target `dependsOn` `decrypt`, which fails with a SOPS/age error otherwise — that is a setup gap,
> not a code bug.
>
> [!NOTE]
> This is a **template** — apps/libs are starting points, not production-ready as-is.
> Modules are designed to be removable; see the [Module Map](#module-map).

## Target Discovery

Most Nx targets are **inferred** by the custom plugins in `tools/plugins/*.ts` from file globs
(`pyproject.toml`, `Dockerfile`, `.env`, `.env.enc`, `mkdocs.yaml`, …). A `project.json` usually
declares only one or two targets; `build`, `test`, `lint`, `typecheck`, `e2e`, `docker-*`,
`decrypt`/`encrypt`/`keygen`/`update-keys`, `sonar`, and `docs` are mostly invisible in it.

**Never infer the runnable target set from `project.json` alone.** Query the graph:

```bash
npx nx show project <project-name> --json
```

## Verification Levels (WIP reporting only)

The acceptance gate is uniform: CI runs commit checks, unit tests, and e2e on
every PR and all must pass — no level here substitutes for the gate. Use these
levels to report what you have verified **so far** (while iterating, or when
asking a question): pick the cheapest level that covers your change and state
which you ran.

| Level | Requirement                 | Commands                                                                                  |
| ----- | --------------------------- | ----------------------------------------------------------------------------------------- |
| 0     | Offline (no key, no Docker) | `nx lint <project>`, `nx typecheck <project>` (Python), `uv run pytest <app>/tests`       |
| 1     | SOPS key registered         | `nx test <project> -c ci` (unit tests; `dependsOn` decrypt)                               |
| 2     | Docker runtime              | `nx e2e <project>` (builds image, starts real services), `nx serve <project>` (dev infra) |

CI runs `nx affected -t test e2e -c ci`, which covers levels 1 and 2 for every
change.

## Tech Stack

Versions live in `package.json`, `pyproject.toml`, and
`.devcontainer/devcontainer.json` — don't copy them into docs.

- **Monorepo tool**: Nx + uv (Python workspace)
- **Languages**: Python, TypeScript (Angular)
- **Frontend**: Angular, SCSS, Storybook, Vitest
- **Backend**: FastAPI (the Atlas server and the auxiliary APIs), Elasticsearch as the store
- **Infra**: Docker, Postgres, Keycloak, observability stack (Prometheus/Grafana/Tempo)
- **Quality**: ESLint, Ruff, Prettier, SonarQube, pre-commit hooks
- **Docs**: Zensical (Material design) with mkdocstrings
- **Security**: CycloneDX SBOM, SOPS encryption (per-user age key at `secrets/keys.txt`, never committed)

## Module Map

This is a **removal map**, not a project catalogue: what each project is and
how it is wired lives in its own `AGENTS.md`. It exists because slice
boundaries are a workspace-wide rule — which projects may leave together, and
what to unwire when they do.

The **spine** (keep this): `aurelius-atlas-server`, `aurelius-atlas-webapp`,
`libs/python/aurelius-atlas-store-es`,
`libs/python/aurelius-atlas-trace`, `libs/python/aurelius-atlas-parity`, `libs/angular/*`,
`infra/elasticsearch`, `infra/keycloak`, `infra/observability`, `helm/`
(ADR 057), `docker/` (ADR 065), plus the workflow (CI, pre-commit, SBOM, docs, release).

**Optional slices**: `infra/redis` carries the optional entity-change event bus. Its compose service
uses the `events` profile, and its Helm chart is disabled by default. Removing it also requires
removing the server's Redis settings and event route, the webapp realtime service and proxy rules,
and the standalone and umbrella wiring.

The template's Kafka streaming and AWS Lambda slices and its Java tooling were removed when the
template was adopted (ADR 050).
The template's example stack (`aurelius-atlas-fastapi-example`, `aurelius-atlas-frontend-example`,
`libs/python/aurelius-atlas-example`, `libs/python/aurelius-atlas-sdk`, `dev/postgres`,
`schemas/avro/`) left once the Atlas server, webapp, and Elasticsearch store replaced
it (ADR 050); `infra/keycloak` took over `pg_hba.conf`.

When removing a slice, update all of: root `pyproject.toml` (uv members, dev groups, uv.sources),
`implicitDependencies`/`dependsOn` in `project.json` files, `.env` keys,
and the `mkdocs.yaml` nav.

## Key Conventions

- **Nx projects**: Each app/lib has a `project.json`. Use `nx <target> <project>` for builds, tests, lint.
- **Python**: Uses `pyproject.toml` per package. venv at root `.venv/`. Ruff for lint/format, pytest for tests.
- **TypeScript**: ESLint + Prettier. Angular libraries use ng-packagr for publishing.
- **Pre-commit**: Runs Prettier, ESLint, Ruff on all files. Always commit through pre-commit.
- **Schemas**: Atlas REST JSON models in `libs/python/aurelius-atlas-model`.
- **Release**: Nx release with changelog generation (conventional commits).
- **SonarQube**: Analysis configured per app via `sonar-project.properties`.
- **Secrets**: Real secrets live in per-project `.env.enc` (SOPS). Plaintext `.env` files hold
  dev defaults only. The age key is generated per developer on first devcontainer start.
- **Env var prefixes**: Nx injects each project's `.env` into **every** task's environment for
  that project, so app-owned settings must carry a per-project prefix — `AURELIUS_ATLAS_SERVER_`,
  `AURELIUS_ATLAS_WEBAPP_` — to prevent cross-project shadowing (pydantic `env_prefix`).
  Names consumed by **third-party** code stay bare: `OTEL_*`, `POSTGRES_*`/`PG*` (image entrypoints),
  `KC_*`/`KEYCLOAK_*`, `NODE_EXTRA_CA_CERTS`, Node `PORT`, `SONAR_TOKEN`, and
  `TLS_TRUSTSTORE_PASSWORD` (shared compose interpolation). When renaming a key in
  `.env`, re-run `nx encrypt <project>` — CI regenerates plaintext `.env` from `.env.enc`.

## Common Commands

```bash
# Build
nx run <project>:build

# Test
nx run <project>:test
pytest                   # Python
npx nx test <project>    # TypeScript

# Lint
nx run <project>:lint
pre-commit run --all-files

# Dev server (starts its own infra dependencies)
npx nx serve <project>
uv run zensical serve

# Docker (per-project compose, e.g.)
docker compose -f infra/keycloak/docker-compose.yaml up -d
```

## Project Instructions

Every project directory contains a colocated `AGENTS.md` with its wiring,
commands, and removal notes, plus a `README.md` describing what it does.
Read the pair closest to the files you are editing; directory-level
`AGENTS.md` files (e.g. `libs/python/AGENTS.md`, `libs/angular/AGENTS.md`)
hold recipes for adding new projects there. Each project documents itself —
do not add central lists of projects or libraries to this file.

## Code Quality & Testing

### Code Quality

- **Always run linters and type checkers** after making changes — do not assume they pass.
    - TypeScript/JavaScript: `nx run <project>:lint` (ESLint)
    - Python: `ruff check` / `ruff format`
    - Markdown: markdownlint
    - SonarQube: code quality and security analysis
- **Never commit code that fails lint or tests** — pre-commit hooks will block it anyway.
- When modifying code, consider the impact on:
    - Type safety (TypeScript strict mode, Python type hints)
    - Linting rules (ESLint, Ruff)
    - Existing test coverage (add tests for new logic)
- For Python, prefer `pyright` for type checking.
- For TypeScript, prefer `tsc --noEmit` for type checking.

### Unit Tests

- **TypeScript/Angular**: Vitest (configured via `@nx/vite` /
  `@nx/vitest`). Test files use `.spec.ts` extension and live
  alongside source files (analog pattern). Run with
  `nx run <project>:test`.
- **Python**: pytest with `pytest-asyncio` for async tests. Test
  files use `test__*.py` convention. Run with `pytest` or
  `nx run <project>:test`.

### End-to-End Tests

- **Frontend**: Playwright (configured via `@nx/playwright`).
  Tests live in `e2e/` directory. Run with `nx run <project>:e2e`.
- **Backend**: pytest-based E2E tests using `testcontainers` for
  spinning up Elasticsearch, Keycloak, etc. Run with
  `nx run <project>:e2e`.
- **E2E suites must not restart the shared `infra/*` services** (DD-223). Taking a
  shared store down/up (or cycling its containers) mid-suite races every other
  suite riding it in CI's parallel `nx affected -t test e2e` — lost-connection
  failures are on record. A rule that can only be exercised by a restart (e.g.
  ESD-04's volume persistence) goes untested by choice, with a note in the spec.
  Writes to shared dev stores are fine when namespaced and self-cleaned.
- **E2E tests prove Aurelius behaviour, not framework defaults.** Probes that can
  only fail for framework reasons (a FastAPI `/docs` 200 check, an ES
  "the image starts" smoke) belong in unit tests or the compose healthcheck.
- **E2E tests guard user interactions, not layout.** Computed-style and
  bounding-box parity pins (fonts, colours, band heights, insets) belong in
  Storybook visual tests or component unit tests. Once legacy parity is
  established, the pixels are stable; the interactions are what regress.

### Test Conventions

- **Always use the `ci` configuration** when running Nx test tasks to avoid watch mode and generate coverage reports.
  Watch mode keeps the process running indefinitely and blocks the terminal.
    - Correct: `nx run <project>:test -c ci`
    - Correct: `npx nx test <project> -c ci`
    - **Never** run `nx run <project>:test` without the `ci` configuration — it will hang in watch mode.
- For Python tests, use `pytest` directly.
- Add tests for new logic — do not leave untested code paths.
- For Python async tests, use `pytest-asyncio` with `@pytest.mark.asyncio`.
- For backend E2E, prefer `testcontainers` over mocking infrastructure.
- For frontend E2E, use Playwright's page object model and fixtures.
- Test files should be co-located with source files (analog pattern) where possible.

## Conversion Workflow

Aurelius Atlas is built one **increment** at a time; the roadmap of increments is in
`docs/architecture/conversion/index.md`. These rules apply to every change that ports
Atlas behaviour (ADR 051):

1. **Spec first.** An increment starts with a semantics spec in
   `<project>/specs/<increment>/spec.md` — the specs of an increment live at the root of the
   project they belong to (for example `apps/aurelius-atlas-server/specs/2-6-<slug>/spec.md`).
   Copy `docs/architecture/conversion/increments/template.md` as the starting shape. It names
   the endpoints in scope, states each rule with an id (`ENT-07`), the Java classes being ported,
   and any deliberate deviation from Java Atlas.
2. **One increment per pull request**, roughly 1,500 changed lines of production code at most.
   Split before coding when a slice is larger.
3. **Every public function has a test that names it**, and every rule id has a test that names it,
   via `@pytest.mark.covers("<dotted.path>", rules=["ENT-07"])` (ADR 056 — a review convention,
   not a CI gate; `uv run aurelius-atlas-trace check` reports the gaps locally).
4. **Parity before acceptance.** REST behaviour is checked by scenarios whose expected responses are
   read from the Apache Atlas 2.4.0 source and its own tests, each citing where (ADR 052). No running
   Java Atlas is used. Scenarios are reviewed as code.
5. **Decisions are recorded where they are made.** Business-level decisions become ADRs in
   `docs/architecture/adr/`; technical ones become `DD-NNN` entries in the increment's
   `design.md`, next to its spec. `docs/architecture/conversion/design-log.md` is the archive
   of the entries written so far — read it, never append to it. Update `java-map.md` and
   `deviations.md` in the same PR. Never edit an accepted decision; supersede it.

### Feature workflow settings

These settings point the feature-delivery agents (Planner, Coder, Spec Reviewer, Code
Reviewer, Docs Writer) at this repository's locations and commands.

- **Spec**: `<project>/specs/<increment>/spec.md`, in the project the increment belongs to.
- **Plan**: `plan.md` next to the spec. **Design decisions**: `design.md` next to the spec —
  that increment's `DD-NNN` entries, same entry template as the archive, numbers kept
  consecutively across the repository.
- **Architecture decisions**: `docs/architecture/adr/` (its `template.md` is the skeleton).
  A new record enters as `Proposed`; only a person marks it `Accepted`; never edit an
  accepted body — supersede it.
- **Ledger**: `docs/architecture/conversion/java-map.md` and `deviations.md`, updated in the
  same PR. `docs/architecture/conversion/design-log.md` is read-only history.
- **Verification**: the levels in [Verification Levels (WIP reporting only)](#verification-levels-wip-reporting-only)
  above; use the cheapest that covers the task. Python tests: `uv run pytest <path>` (offline)
  or `nx run <project>:test -c ci`. Lint: `nx lint <project>`; Python types:
  `nx typecheck <project>`. Traceability gaps: `uv run aurelius-atlas-trace check`.
- **Docs**: the pages listed in `mkdocs.yaml` nav; validate with the three gates in
  `docs/contributor-guide/writing-style.md`.

> [!NOTE]
> The increment specs written so far move into their projects' `specs/` trees series by
> series (the map is `docs/architecture/conversion/spec-map.md`). Until a series moves,
> its specs stay in `docs/architecture/conversion/increments/` and their `DD-NNN`
> entries in `design-log.md`; new increments always use the per-project layout.

<!-- nx configuration start-->
<!-- markdownlint-disable -->

## General Guidelines for working with Nx

- For navigating/exploring the workspace, invoke the `nx-workspace` skill first - it has patterns for querying projects, targets, and dependencies
- When running tasks (for example build, lint, test, e2e, etc.), always prefer running the task through `nx` (i.e. `nx run`, `nx run-many`, `nx affected`) instead of using the underlying tooling directly
- Prefix nx commands with the workspace's package manager (e.g., `pnpm nx build`, `npm exec nx test`) - avoids using globally installed CLI
- You have access to the Nx MCP server and its tools, use them to help the user
- For Nx plugin best practices, check `node_modules/@nx/<plugin>/PLUGIN.md`. Not all plugins have this file - proceed without it if unavailable.
- NEVER guess CLI flags - always check nx_docs or `--help` first when unsure

## Scaffolding & Generators

- For scaffolding tasks (creating apps, libs, project structure, setup), ALWAYS invoke the `nx-generate` skill FIRST before exploring or calling MCP tools

## When to use nx_docs

- USE for: advanced config options, unfamiliar flags, migration guides, plugin configuration, edge cases
- DON'T USE for: basic generator syntax (`nx g @nx/react:app`), standard commands, things you already know
- The `nx-generate` skill handles generator discovery internally - don't call nx_docs just to look up generator syntax

<!-- markdownlint-enable -->
<!-- nx configuration end-->
