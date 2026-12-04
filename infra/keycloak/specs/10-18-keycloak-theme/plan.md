# Implementation plan

The increment specified in [`spec.md`](./spec.md), in the order that keeps every commit reviewable. Each
step names the file it changes and how it is checked.

## Step 1. The theme in the chart

- `infra/keycloak/helm/files/themes/aurelius/`: a byte copy of `infra/keycloak/themes/aurelius` (DD-962).
- `infra/keycloak/helm/templates/configmap-theme.yaml`: the ConfigMap `<fullname>-theme` (CHT-149), text
  under `data`, images under `binaryData`, keys are the paths with `/` as `.`; the account `logoUrl` line
  rewritten to the app host (CHT-151, DD-963).
- `infra/keycloak/helm/templates/_helpers.tpl`: `atlas-keycloak.themeFiles`, the key-to-path list the
  ConfigMap and the mount share.
- `infra/keycloak/helm/templates/statefulset.yaml`: the read-only `theme` mount at
  `/opt/keycloak/themes/aurelius` with its items, and a checksum of the theme on the pod template.
- `infra/keycloak/helm/files/aurelius-atlas.json`: `accountTheme`, `loginTheme`,
  `internationalizationEnabled`, `supportedLocales`, `defaultLocale` (CHT-150).

Check: `npx nx run-many -t helm-lint helm-template`.

## Step 2. The chart-contract tests

- `tests/test__charts_keycloak.py`: a 10.18 section — the copy and the ConfigMap bytes and the mount
  (CHT-149), the realm settings against the standalone realm's and the untouched `master` asset (CHT-150),
  the rewritten logo line with the domain and the `hosts.app.host` override (CHT-151).

Check: `uv run pytest tests/test__charts_keycloak.py`, with helm 4.3.1 on the `PATH`.

## Step 3. The AKS script

- `helm/bin/deploy-aks.sh`: the `realm-theme` step after `release` (DD-964): read the five settings with
  `kcadm.sh` in the Keycloak pod, update them only when they differ.

Check: shellcheck, `helm/bin/deploy-aks.sh check` against the AKS install.

## Step 4. The pages

- `docs/user-guide/deployment-aks.md`: the `realm-theme` row in the step table.
- `docs/architecture/deployment/runbook.md`: the `kcadm.sh` command for an install made before 10.18.
- `infra/keycloak/AGENTS.md` and `README.md`: the theme copy and its drift guard beside the realm asset's.

Check: the three docs gates (prettier, `zensical build --strict`, markdownlint).

## Step 4b. The account logo in the person's language

- `infra/keycloak/themes/aurelius/account/index.ftl`: Keycloak's template with the logo line changed
  (CHT-152, DD-965); its reference in `infra/keycloak/themes/upstream/`; the chart's copy updated.
- `tests/test__charts_keycloak.py`: the one-line difference, the reference's Keycloak minor, the render.

## Step 5. The ledger

- `docs/architecture/conversion/index.md`: the roadmap row for 10.18.
- `docs/architecture/conversion/spec-map.md`: the row for `infra/keycloak/specs/10-18-keycloak-theme`.
- No `java-map.md` row (not a port) and no `deviations.md` row (no Atlas wire behaviour changes).
