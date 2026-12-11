# Add a Tenant to the Standalone Server

This page adds a tenant, a customer or department with its own catalogue and its own people, to a running
[Standalone Server](./standalone-server.md) with tenancy on. One command does it: `docker/bin/tenant.sh` makes
the tenant, its people and, if you name one, its sample catalogue. You edit no file. The tenant and its people
live in the store and in Keycloak, which the stack keeps across restarts until `down -v` (15.7). The example
tenant is `globex`; replace it with yours throughout.

!!! NOTE "Before you start"

    - The stack runs with tenancy, as the [Tenants](./standalone-server.md#tenants) section starts it:
      `ATLAS_TENANCY_ENABLED=true`.
    - All commands run from the repository root, or from the root of a release bundle.

## Choose the alias

The alias names the tenant everywhere: its Keycloak organization, its indices and its standard users.

- Lowercase letters, digits and `-`, starting with a letter or digit, at most 63 characters.
- Not `operators`, which is the platform's own organization.

The command refuses an alias that breaks either rule, before it does anything.

## Add the tenant

```bash
bash docker/bin/tenant.sh add globex
```

This makes the tenant `globex`: its indices and models, its organization with the four role groups, and the
operators as read members. It makes the user `globex_atlas`, with every role in globex and globex's administrator.
The command ends with a summary:

```text
Tenant globex: no sample
  globex_atlas (atlas): made, temporary password 7f?Kq2…
```

Each password is temporary and printed once: the person sets their own at the first sign-in. Pass it on and
keep no copy.

Two options choose what the tenant starts with:

| Option            | What it adds                                                              |
| ----------------- | ------------------------------------------------------------------------- |
| `--users all`     | `globex_steward`, who reads and writes, and `globex_scientist`, who reads |
| `--sample <name>` | that sample's catalogue, imported into the new tenant                     |

```bash
bash docker/bin/tenant.sh samples                               # the samples you can name
bash docker/bin/tenant.sh add globex --users all --sample small   # three users and the small sample
```

`samples` lists the export ZIPs in the stack's sample folder, `SAMPLE_DIR`, by name without `.zip`, such as
`sample_data`, `small` and `only_gov_quality`. A name it doesn't list is refused before anything is done.

Running `add` again is safe. A tenant that exists is left as it is and gets no sample; the command makes only
the users it is missing, and a user that exists keeps their password, so none is printed for them.

## Add more people

Add a person to a tenant with their role:

```bash
bash docker/bin/tenant.sh user globex add jane --role steward --email jane@globex.example
```

| Role        | What the person may do in the tenant |
| ----------- | ------------------------------------ |
| `atlas`     | everything, the four role groups     |
| `steward`   | read and write the catalogue         |
| `scientist` | read the catalogue, the default      |

A new person gets a temporary password in the summary, as above; the email is `<username>@example.com` unless
you give one. A person the realm has already, such as a member of another tenant, joins this tenant too and keeps
their password. The role `atlas` grants the groups, not the tenant's administration: to make someone a tenant
administrator, run `bash docker/bin/tenant.sh admin globex add jane`.

To take a person out of a tenant, with their groups and administration there:

```bash
bash docker/bin/tenant.sh user globex remove jane
```

The person stays in Keycloak, with any other tenant they belong to.

## Check the tenant

```bash
bash docker/bin/tenant.sh list
```

`globex` is listed `active`. Sign in to `https://localhost:9000/` as `globex_atlas` with the printed password:
Keycloak asks for a new one, then the webapp opens globex's catalogue without asking for a tenant.

!!! NOTE "A sign-in refused right after the start"

    A new Keycloak signs with new keys. The server reads them again within a minute of seeing a token it can't
    verify, so a sign-in in that minute can fail; try again.

## The tenant's dashboards

`add`, `user add` and `user remove` keep the tenant's Grafana organization in step: its data sources, which
read the tenant's indices alone, and its dashboards _catalogue_ and _activity_. Its Viewers are the tenant's
people with the role `atlas` or `steward`, and the operators the tenant trusts; a `scientist` doesn't see
them. Those people find "Dashboards" in the webapp's account menu, under "Switch tenant": it opens the
tenant's catalogue in Grafana in a new tab. Grafana is also at `https://localhost:9000/grafana/`. A person in
more than one tenant switches between them with Grafana's organization menu; operators also see the main
organization, with the stack's own telemetry.

People added or removed in Keycloak's console, not with the command, reach Grafana with:

```bash
bash docker/bin/tenant.sh grafana sync
```

It also deletes the Grafana users who are no tenant's Viewer any more and aren't operators. A role changed in
Keycloak's console reaches Grafana the same way, and the webapp's menu at the person's next sign-in.

## Who manages classifications

An administrator of the tenant, who holds `atlas-types`, creates, renames and deletes its classifications on
the Classifications page of the account menu. To let the tenant's stewards do so too:

```bash
bash docker/bin/tenant.sh classifications globex stewards
```

| Choice           | Who manages the tenant's classifications                                                  |
| ---------------- | ----------------------------------------------------------------------------------------- |
| `administrators` | the tenant's administrators only                                                          |
| `stewards`       | its stewards too: everyone who holds `atlas-write`                                        |
| `default`        | the server's `AURELIUS_ATLAS_SERVER_CLASSIFICATION_MANAGERS`, `administrators` unless set |

The servers act on the choice within `AURELIUS_ATLAS_SERVER_TENANCY_REFRESH_SECONDS`, 30 seconds by default;
a steward who is signed in sees the menu entry after reloading the webapp. Stewards change classifications
only: entity and relationship types stay with the administrators. `list` shows each tenant's choice in its
last column.

## Remove a tenant

```bash
bash docker/bin/tenant.sh remove globex
```

`remove` deletes the tenant's indices, about a minute after the server stops serving it, then its
organization, its Grafana organization and its record. Its people stay in Keycloak, members of no tenant;
delete them in Keycloak's admin console at `https://localhost:9000/auth/admin/` if they should go too, and run
`bash docker/bin/tenant.sh grafana sync` to delete them from Grafana.

## The seeded tenants demo and acme

`bash docker/bin/provision-tenants.sh` seeds the tenants demo, with the sample `sample_data`, and acme, each
with its three users. Unlike the tenants the command adds, their users have fixed passwords,
`<TENANT>_USER_<ROLE>_PASSWORD` in `infra/keycloak/.env`, because a demo is signed in to again and again
(DD-700). To make another tenant part of that seed, add it to the list in
`apps/aurelius-atlas-server/docker/tenants.py`, its passwords to `infra/keycloak/.env.enc`, and those to the
one shot `tenants` in `apps/aurelius-atlas-server/docker/compose.yaml`. For any other tenant, use the command.
