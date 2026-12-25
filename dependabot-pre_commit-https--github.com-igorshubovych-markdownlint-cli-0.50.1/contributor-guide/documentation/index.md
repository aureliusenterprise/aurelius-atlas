# Documentation

The documentation is Markdown under `docs/`. Zensical builds it, and markdownlint and Prettier check it. The site publishes on every merge to `main`. The [Writing Style](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/contributor-guide/writing-style/index.md>) guide defines good prose. This page describes the tooling around it.

## Tools

The documentation uses [Zensical](<https://zensical.org/>), a static site generator from the creators of Material for MkDocs. It converts Markdown files into a website and reads the existing `mkdocs.yaml` configuration.

Markdown is a lightweight markup language with plain-text formatting syntax. See the [Markdown Guide](<https://www.markdownguide.org>) for instructions on how to use Markdown.

The documentation uses the Material design, which is built into Zensical. See the [Zensical documentation](<https://zensical.org/docs/>) for guidance on its features.

## Running the Documentation

> [!NOTE]
>
> **Prerequisites**
>
> [Set up your development environment](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/contributor-guide/development-environment/index.md>) before you run the documentation.

To view the documentation locally, run this command:

```
nx docs
```

Open your browser and navigate to [`http://localhost:8000`](<http://localhost:8000>) to view the documentation. The changes you make to the documentation will be automatically reflected in the browser.

The webapp's development configuration points its header's Documentation link at this address, so `nx serve aurelius-atlas-webapp` and `nx docs` together let you follow a link from the app into the page you are editing. Run the docs command in another terminal: the webapp does not start it.

## Adding a New Page

To add a new page to the documentation, create a new Markdown file in the `docs` directory.

Update the `nav` section in the `mkdocs.yaml` file to include the new page. The `nav` section defines the structure of the documentation and the order in which the pages appear in the navigation bar.

Make sure that the folder structure in the `docs` directory matches the structure defined in the `nav` section.

## Architecture Pages

The reference-architecture trees under `docs/architecture/` (Vision & Strategy, Data Lifecycle Management, Data Governance, Platform) are written **increment by increment**: the [filling maps](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/index.md>) on the tree index pages name the increment that writes each page. A page is written in the pull request of the increment that claims it — the facts are fresh there, and the increment's Definition of Done covers it.

A page not yet written is not left empty. It carries the standard marker, so a reader can tell a planned page from a forgotten one:

```
# Data Storage

!!! INFO "Planned"

    To be written by increment 2.2 (material exists since 0.2 and 1.4), from the increment's
    semantics spec. See the [filling map](index.md) for the page scope and the
    [conversion roadmap](../../conversion/index.md) for increment status.
```

The rules: the `Planned` admonition names exactly one increment (or the page's material is already merged, written when convenient), the tree index carries the per-page map, and a page whose increment has merged is written in that same PR — not later. Removing the marker *is* writing the page.

What an architecture page may say is governed by the litmus test — *would this detail still matter if we replaced every technology in the stack?* Role-level properties stay; design detail goes to the component's [API Reference](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/api-reference/index.md>) page (each doubles as its design documentation), a Contributor Guide page, or the slice's README — with a pointer left behind. The rules are on the [Writing Style](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/contributor-guide/writing-style/index.md#structure-rules>) page.

## Architecture Decisions

Significant technical and organisational decisions are recorded as [Architecture Decision Records](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/index.md>) under `docs/architecture/adr/`. When a change you are making establishes, alters, or reverses a decision that constrains the project, propose an ADR as part of the pull request using the [ADR Template](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/template/index.md>). Keep records business-focused: the reasoning belongs in the ADR, the implementation in the code and project documentation.

## Linting

The project uses [markdownlint](<https://github.com/DavidAnson/markdownlint>) to check Markdown styling and formatting across the documentation. The linter runs automatically when you commit changes to the repository.

Configure the linter rules in the `.markdownlint.json` file. See the [markdownlint rules](<https://github.com/DavidAnson/markdownlint?tab=readme-ov-file#rules--aliases>) for the available rules.

> [!TIP]
>
> **Use a Markdown Linter Extension**
>
> You can install a Markdown linter extension in your editor to identify and fix issues as you write. The development container includes the [`markdownlint`](<https://marketplace.visualstudio.com/items?itemName=DavidAnson.vscode-markdownlint>) extension for Visual Studio Code.

## Formatting

[Prettier](<https://prettier.io/>) is an opinionated code formatter. The documentation uses it to keep a consistent style across the project. Prettier runs automatically when you save a Markdown file in the editor.

Configure the formatting rules in the `.prettierrc.json` file. See the [Prettier options](<https://prettier.io/docs/en/options.html>) for the available options.

## Publishing the Documentation

The documentation publishes automatically when changes merge into the `main` branch. A GitHub Action workflow is triggered to build the documentation and push it to the `public-docs` branch. The published documentation is hosted on GitHub Pages.

Documentation also publishes for pull requests for review. A link to the published documentation appears as a comment on the pull request. Reviewers can view the documentation changes before they merge the pull request. The documentation is removed when the pull request is merged.

### Versioning

This project uses [mike](<https://github.com/squidfunk/mike>) (the Zensical-compatible fork) to manage documentation versions. Tags in the repository define the versions. The documentation for each version publishes to a separate directory. The `main` branch is aliased to the `latest` directory, which is the default version displayed on the website.
