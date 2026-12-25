# Releasing

This page explains how to cut, publish, and document a release. The architecture rules are one versioned whole, promoted by a declared path. See [Release Management](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/platform/delivery/release-management/index.md>) and [ADRs 019/024/029](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/index.md>). The mechanics are below.

## The release flow

```
npm run prerelease    # version + changelog + local rc tag; publishes nothing
npm run release       # publish: version, changelog, tag, signed artifacts
```

The version step is `nx release`. It reads conventional commits and bumps the workspace as one. This includes the root `pyproject.toml` version, project versions, and the changelog. A non-conventional commit title poisons the changelog. Entries are only as good as the titles, and `feat:`/`fix:` drive the version bump.

> [!WARNING]
>
> **A non-conventional commit title poisons the changelog**
>
> A commit titled "fixes" contributes "fixes". Because the system releases as one versioned whole ([ADR 019](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/019-the-system-releases-as-one-versioned-whole/index.md>)), a miscategorised title releases a minor where a patch was meant. The one-version rule makes that number every part's number.

`npm run prerelease` runs `nx release --preid=rc --skip-publish`: it versions, writes the changelog, and cuts an `rc` tag locally, publishing nothing. The tag is for pulling a release candidate and testing it as an artifact. `npm run release` is the step that publishes and signs ([ADR 029](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/029-shipped-artifacts-are-signed-and-their-origin-is-provable/index.md>)).

> [!NOTE]
>
> **The first release names its version**
>
> Before the first `v*` tag exists, Nx cannot read the current version or the previous release ref from git. The version falls back to the disk (`fallbackCurrentVersionResolver: "disk"`). The changelog needs `--first-release`, which starts it at the first commit. The conventional-commits bump also moves past `0.1.0`. To make `v0.1.0` the first tag, name the version once: `npx nx release 0.1.0 --first-release --skip-publish`. An exact version ignores `--preid`, so to iterate release candidates after it, use `npm run prerelease` (it cuts `0.1.1-rc.0`, `0.1.1-rc.1`, and so on). After the first tag, `nx release` reads both from git as usual.

## What publishing runs

Per project, `docker-build` produces the wheel (workspace libraries bundled) and the image. The publish pipeline attaches a CycloneDX SBOM ([ADR 033](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/033-shipped-artifacts-carry-a-contents-inventory/index.md>)) and the signed artifacts are published so a deployment can promote the validated release along its declared path ([ADR 024](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/024-a-validated-release-is-promoted-by-a-declared-path/index.md>)).

## Publishing the documentation

The site publishes per tag via mike. `main` is aliased `latest`. See [Documentation](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/contributor-guide/documentation/index.md#publishing-the-documentation>) for details.
