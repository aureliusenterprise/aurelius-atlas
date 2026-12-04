# 10.18 The cluster's Keycloak wears the Aurelius theme

- **Status:** in review
- **Pull request:** [#519](https://github.com/aureliusenterprise/aurelius-atlas/pull/519)
- **Records:** no new ADR. DD-962 to DD-965 below.

## Scope

The standalone stack signs in on the Aurelius look since increment 9.5e (SKT-01..05): its Keycloak mounts
the theme `infra/keycloak/themes/aurelius`, and its realm names that theme for the login pages and the
account console. The `atlas-keycloak` chart ships neither, so a cluster signs in on Keycloak's own look, in
English only. This increment brings the chart to the standalone stack's look.

This increment delivers:

- the theme in the chart, as a ConfigMap mounted where Keycloak looks for themes,
- the theme and the languages named in the production realm asset, as the standalone realm names them,
- a `realm-theme` step in `helm/bin/deploy-aks.sh`, which gives an install whose realm was imported before
  this increment the same settings on its running Keycloak.

This increment does not deliver:

- a theme for the dev slice (`infra/keycloak/docker-compose.yaml`) or its `master` realm: the chart's
  `files/master.json` stays a byte copy of the dev import (DD-256),
- a seeded `operator` user. The standalone realm seeds one for the demo (DD-700); the production realm
  starts without people on purpose (10.7),
- an email theme, which neither realm names.

## Semantics

Each rule the behaviour must obey, in plain words, with an id that tests name in `@pytest.mark.covers(...,
rules=["CHT-NN"])`.

| Id      | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CHT-149 | The chart renders one ConfigMap `<fullname>-theme` that carries every file of the theme `aurelius`, text files under `data` and images under `binaryData`. Each file's bytes equal the chart's copy in `files/themes/aurelius`, and that copy equals `infra/keycloak/themes/aurelius` byte for byte, except the one line CHT-151 rewrites. The Keycloak container mounts it read-only at `/opt/keycloak/themes/aurelius`, each file at its path in the theme. |
| CHT-150 | The production realm asset names `aurelius` its login theme and its account theme, turns internationalization on with the locales `en` and `nl`, and makes `en` the default, the same five settings the standalone realm holds. The `master` asset is unchanged.                                                                                                                                                                                              |
| CHT-151 | The account console's logo leads to the webapp's host (`logoUrl=https://<app host>/`) instead of `/`. On a cluster the account console is served from the Keycloak host, where `/` is Keycloak's own root and not the webapp. The login part has no logo link and is not rewritten.                                                                                                                                                                           |
| CHT-152 | The account console's logo leads to the webapp in the person's language: `/nl-NL/` below the logo link when the console speaks Dutch, `/en-US/` otherwise. The console's language is the one in the person's Keycloak profile, which the webapp saves (SHC-10). The theme's `account/index.ftl` is Keycloak's own template with its logo line alone changed to append that folder (DD-965).                                                                   |

## Java origin

Not a port. Apache Atlas 2.4.0 ships no Keycloak and no theme. The look is the Aurelius one 9.5e took from
the legacy `docker_keycloak` image's `m4i` theme (SKT-01..05).

## Deviations

None against Apache Atlas. Against the standalone stack, one: the account console's logo links to the
webapp's absolute address (CHT-151, DD-963), where the standalone theme uses `/` because the stack serves
Keycloak and the webapp from one origin.

## Acceptance

The chart-contract suite `tests/test__charts_keycloak.py` renders the chart and asserts each rule:

- CHT-149: the ConfigMap holds each theme file with the copy's bytes, the copy equals the source, and the
  mount and its items lay the files out at their theme paths,
- CHT-150: the realm asset's five settings equal the standalone realm's, and the `master` asset stays
  without a theme,
- CHT-151: the rendered account `theme.properties` links to the app host, follows the global domain and the
  `hosts.app.host` override, and differs from the source only in that line,
- CHT-152: the theme's `account/index.ftl` differs from Keycloak's own template, kept beside the theme as
  `infra/keycloak/themes/upstream/keycloak.v3-account-index-26.7.4.ftl`, in the logo line alone, that line
  appends the language's folder, and the reference is the Keycloak minor the chart and the stack pin.

Run with `uv run pytest tests/test__charts_keycloak.py -k theme` or `npx nx test aurelius-atlas -c ci`.

By hand, on the AKS install (`azure.aurelius-atlas.com`): after the chart upgrade and the `realm-theme`
step, the sign-in page shows the light band, the logo over the white box and the teal button; the language
picker offers English and Nederlands; the account console shows the logo on the light band, and the logo
leads to `https://azure.aurelius-atlas.com/en-US/`, or `/nl-NL/` after the webapp's language is set to
Nederlands.
