# Aurelius Atlas

_Data governance made simple_: an open-source data governance solution that helps business users
find, understand, and trust their data — discover assets and their context in seconds, see who is
accountable, track lineage, and keep sensitive data compliant — with faster information access and
less IT dependency.

This repository is the engine of that solution: a Python re-implementation of
[Apache Atlas](https://atlas.apache.org) — the same REST API and the same
dashboard, with Elasticsearch 9 as the only backend instead of JanusGraph, HBase and Solr. The Java
code base is converted in small, reviewed increments, each proven against the reference Java Atlas.

| Layer    | Technology                                                         |
| -------- | ------------------------------------------------------------------ |
| Monorepo | Nx, uv (Python workspace)                                          |
| Frontend | The original Apache Atlas dashboard, served unchanged              |
| Backend  | Python (FastAPI)                                                   |
| Data     | Elasticsearch 9                                                    |
| Infra    | Docker Compose, Keycloak, Prometheus/Grafana/Tempo/Loki            |
| Quality  | Ruff, pyright, Prettier, SonarQube, pre-commit, traceability check |
| Security | SOPS-encrypted secrets, CycloneDX SBOM, cosign signing             |
| Docs     | Zensical with per-project API references                           |

The conversion plan, its increments and every design decision live in
[`docs/architecture/conversion/`](docs/architecture/conversion/index.md). This repository was adopted
from the Aurelius Project Template and keeps its history, so template updates can still be merged.

All toolchain versions are pinned in the development container and the dependency manifests — there is
nothing to install by hand beyond Docker and VS Code.

## Quickstart

1. Install [Docker](https://www.docker.com) and the VS Code
   [Remote Development Extension Pack](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.vscode-remote-extensionpack),
   then clone this repository and open it in VS Code.
2. Log in to Docker Hub (`docker login`) with an account that has access to Docker Hardened Images —
   every base and infrastructure image in this repository is pulled from `dhi.io`, which requires it.
3. Choose **Reopen in Container** when prompted. The first build installs the full toolchain and can take
   a while; it also generates your personal secrets key into `secrets/keys.txt`.
4. Register your secrets key (see [Secrets Management](docs/contributor-guide/secrets-management.md)) —
   until you do, test and serve commands fail at the decryption step.
5. Serve the Atlas server:

    ```bash
    npx nx serve aurelius-atlas-server
    ```

    Development infrastructure (Keycloak, Elasticsearch, observability) starts automatically;
    the API and the dashboards answer on `https://localhost:21000`.

6. Verify your setup:

    ```bash
    nx test aurelius-atlas-server -c ci
    ```

??? WARNING "First-run expectations"

    - Every `serve`/`test`/`e2e` target first decrypts the project's `.env.enc` secrets; without a
      registered key you get a SOPS/age decryption error, not a code failure.
    - Unit tests need only that decryption; `e2e` targets additionally build Docker images and start real
      services (Elasticsearch, Keycloak), so they need the container runtime.
    - All base and infrastructure images come from [Docker Hardened Images](https://dhi.io) (`dhi.io/*`),
      which requires a Docker Hub login: run `docker login` first, or image pulls fail with an
      unauthorized error.
    - Always pass `-c ci` to test targets — without it they run in watch mode and never exit.

## What is in the box

The repository carries the Atlas projects: the server (`apps/aurelius-atlas-server`), the webapp
(`apps/aurelius-atlas-webapp`), the vendored Atlas dashboards, the Elasticsearch store, the
`infra/` infrastructure stacks (Elasticsearch, Keycloak, observability), and the deployment charts.
The template's example stack left once these replaced it (ADR 050). The
[Development Environment](docs/contributor-guide/development-environment.md) guide walks through the
directory layout, and `npx nx graph` visualizes how the projects fit together.

## Following the template

Template updates are merged from the `template` remote. The
[Adopting the Template](docs/contributor-guide/adopting-the-template.md) guide records what was renamed
and removed when this repository was created.

## Documentation

The full documentation site (user guide, contributor guide, architecture decisions) is published from
[`mkdocs.yaml`](mkdocs.yaml); build and preview it locally with:

```bash
uv run zensical serve
```

For AI coding agents, the repository carries colocated instruction files (`AGENTS.md`) in every project
directory.

## License

Aurelius Atlas is licensed under the [Elastic License 2.0](LICENSE). The vendored Apache Atlas dashboards in
[`apps/aurelius-atlas-dashboard`](apps/aurelius-atlas-dashboard) keep their own
[Apache License 2.0](apps/aurelius-atlas-dashboard/LICENSE).
