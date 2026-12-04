# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). Their
[rules](../../../../docs/architecture/conversion/design-log.md#rules) still apply: an accepted entry is
never edited except its status line, and a changed decision is a new entry that supersedes the old one.

## Entries

### DD-962. The theme rides a ConfigMap built from a byte copy in the chart, not a custom image

- **Status:** Proposed
- **Increment:** 10.18
- **Date:** 2026-12-03

**Context.** The standalone stack mounts `infra/keycloak/themes/aurelius` from the repository (SKT-01). A
cluster has no repository to mount, so the theme must arrive another way. Three ways were weighed: bake the
theme into a Keycloak image of our own, fetch it at start in an init container, or ship it in the chart.

**Decision.** The chart carries a copy of the theme in `files/themes/aurelius` and renders it into one
ConfigMap, mounted read-only at `/opt/keycloak/themes/aurelius`.

1.  **No image of our own.** The chart runs the digest-pinned `dhi.io/keycloak` image unchanged (CHT-93). An
    image with the theme baked in would be one more image to build, sign, scan and bump with every Keycloak
    release, for 28 KB of CSS and pictures.
2.  **A copy, because Helm reads only its own folder.** `.Files` cannot reach `infra/keycloak/themes`. The
    copy is guarded the way DD-256 guards the realm asset: a chart test fails when the copy and its source
    differ, so the standalone theme stays the one authored source.
3.  **A ConfigMap, because Keycloak loads themes at run time.** The theme needs no `kc.sh build`, so
    mounting it over the built home works. The theme is far below a ConfigMap's 1 MiB limit. Text goes under
    `data` and the two images under `binaryData`. Keys cannot hold `/`, so each key is the file's path with
    `/` replaced by `.`, and the mount's `items` put every key back at its path.

**Consequences.**

- Editing the theme means editing `infra/keycloak/themes/aurelius` and re-running the copy; the chart test
  names the drift until that is done.
- A theme change reaches a running Keycloak when its pod restarts: the chart adds a checksum of the theme to
  the pod template, so `helm upgrade` rolls the pod when the theme changes.
- The theme mounts in every render, also with the `master` realm, which names no theme. Keycloak then simply
  offers one more theme to choose from in its console.

### DD-963. The account console's logo leads to the webapp's absolute address on a cluster

- **Status:** Proposed
- **Increment:** 10.18
- **Date:** 2026-12-03

**Context.** The account part's `theme.properties` sets `logoUrl=/` (SKT-04). The standalone stack serves
the webapp at `https://localhost:9000/` and Keycloak below it at `/auth`, so `/` is the webapp. A cluster
serves Keycloak from its own host, `auth.<domain>`, where `/` is Keycloak's root and leads away from the
product.

**Decision.** The chart rewrites that one line when it renders the ConfigMap: `logoUrl=/` becomes
`logoUrl=https://<app host>/`, the host the realm's redirect URIs already use (`atlas-keycloak.atlasHost`).
It is the same kind of literal substitution the realm asset's `__APP_HOST__` tokens get (CHT-77), applied to
the rendered copy and not to the source, so the copy stays a byte copy and the standalone theme keeps `/`.

**Consequences.**

- The CHT-149 copy test compares the copy with the source byte for byte; CHT-151's test compares the
  rendered file with the copy and allows that one line only.
- A deployment that moves the webapp with `global.hosts.app.host` moves the logo's link with it.

### DD-964. An install imported before 10.18 gets the realm settings from the AKS script, not from the chart

- **Status:** Proposed
- **Increment:** 10.18
- **Date:** 2026-12-03

**Context.** Keycloak imports the realm file only into an empty database, at first boot. An install made
before this increment keeps its realm as imported: a `helm upgrade` brings the theme files, but the realm
still names no theme and offers no languages. The first such install is the AKS one at
`azure.aurelius-atlas.com`.

**Decision.** `helm/bin/deploy-aks.sh` gains a `realm-theme` step after `release`. It reads the live realm
through `kcadm.sh` in the Keycloak pod, signed in with the bootstrap admin from the chart's admin Secret,
and sets the five CHT-150 settings only when one differs. The chart itself adds no job that rewrites a
running realm.

1.  **Not a chart hook.** A post-upgrade job that writes realm settings would undo, on every upgrade, a
    choice an operator made in the console afterwards, such as another default language. The realm file
    stays the first-boot declaration it is everywhere else in the chart.
2.  **Check first, like every other step.** The step changes the realm only when the live settings differ,
    so running the script again changes nothing, and a fresh install, whose realm already carries the
    settings, is reported `ok` without a write.

**Consequences.**

- Installs that are not made with the AKS script need the same five settings once, by hand. The runbook
  gives the `kcadm.sh` command.
- The step reads the admin's name and password from the Secret and hands them to `kcadm.sh` in the pod on
  stdin: never as a command-line argument, never in the script's output. The kcadm session and its
  truststore live in a temporary folder in the pod that is removed afterwards.

### DD-965. The account logo follows the profile's language through the theme's own index.ftl

- **Status:** Proposed
- **Increment:** 10.18
- **Date:** 2026-12-04

**Context.** The account console's logo leads to `/` (DD-963 puts the app host in front of it). The webapp
answers `/` with a redirect it chooses from the browser's `Accept-Language` alone, because the webapp stores
no language preference (DD-160). A person who chose Nederlands in the webapp, which saves it as their
Keycloak language (SHC-10), opens the account console in Dutch, and its logo takes them back to the
English webapp. Keycloak knows the language: its account template renders `${locale}` from the person's
profile. But the template hands the logo link to the page as `${properties.logoUrl}`, a fixed value, and a
theme's properties cannot vary by language.

**Decision.** The theme carries its own `account/index.ftl`: Keycloak 26.7.4's template, unchanged but for
the logo line, which appends the webapp's folder of the console's language, `nl-NL/` for Dutch and `en-US/`
otherwise. Keycloak's own template stays beside the theme as a reference, and a chart test allows exactly
that one line to differ and pins the reference to the Keycloak minor the chart and the stack run.

**Alternatives.**

- The webapp follows the token's `locale` at start and moves to the other locale's build: one more page
  load on every entry, and a deliberate switch in the webapp would be undone by the token's old value until
  the next token.
- A language cookie that nginx reads at `/`: a stored preference DD-160 rules out, and a second source of
  the language beside Keycloak's profile.
- The account console's `referrer_uri`: it gives a "back" link, not the logo, and the logo still guesses.

**Consequences.**

- The language comes from Keycloak's profile, the one place it is saved, and the logo needs no redirect.
- The standalone theme changes too: its logo, `/` before, leads to `/en-US/` or `/nl-NL/` (SKT-04's link).
- A Keycloak minor upgrade means refreshing the reference from the image's
  `org.keycloak.keycloak-account-ui` jar and carrying the one line over; the version test names it.
