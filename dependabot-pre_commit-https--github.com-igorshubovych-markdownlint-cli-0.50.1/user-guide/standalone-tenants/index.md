# Add a Tenant to the Standalone Server

This page adds a tenant, a customer or department with its own catalogue and its own people, to a running [Standalone Server](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/user-guide/standalone-server/index.md>) with tenancy on. One command does it: `docker/bin/tenant.sh` makes the tenant, its people and, if you name one, its sample catalogue. You edit no file. The tenant and its people live in the store and in Keycloak, which the stack keeps across restarts until `down -v` (15.7). The example tenant is `globex`. Replace it with yours throughout.

> [!NOTE]
>
> **Before you start**
>
> - The stack runs with tenancy, as the [Tenants](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/user-guide/standalone-server/index.md#tenants>) section starts it: `ATLAS_TENANCY_ENABLED=true`.
> - All commands run from the repository root, or from the root of a release bundle.

## Choose the alias

The alias names the tenant everywhere: its Keycloak organization, its indices and its standard users.

- Lowercase letters, digits and `-`, starting with a letter or digit, at most 63 characters.
- Not `operators`, which is the platform's own organization.

The command refuses an alias that breaks either rule, before it does anything.

## Add the tenant

```
bash docker/bin/tenant.sh add globex
```

This makes the tenant `globex`: its indices and models, its organization with the six role groups, and the operators as read members. It makes the user `globex_atlas`, with every role in globex and globex's administrator. The command ends with a summary:

```
Tenant globex: no sample
  globex_atlas (atlas): made, temporary password 7f?Kq2…
```

Each password is temporary and printed once: the person sets their own at the first sign-in. Pass it on and keep no copy.

Two options choose what the tenant starts with:

| Option | What it adds |
| --- | --- |
| `--users all` | `globex_steward`, who reads and writes, and `globex_scientist`, who reads |
| `--sample <name>` | that sample's catalogue, imported into the new tenant |

```
bash docker/bin/tenant.sh samples                               # the samples you can name
bash docker/bin/tenant.sh add globex --users all --sample small   # three users and the small sample
```

`samples` lists the export ZIPs in the stack's sample folder, `SAMPLE_DIR`, by name without `.zip`, such as `sample_data`, `small` and `only_gov_quality`. A name that it does not list is refused before anything is done.

Running `add` again is safe. A tenant that exists is left as it is and gets no sample. The command makes only the missing users. A user that exists keeps their password, so none is printed for them.

## Add more people

Add a person to a tenant with their role:

```
bash docker/bin/tenant.sh user globex add jane --role steward --email jane@globex.example
```

| Role | What the person may do in the tenant |
| --- | --- |
| `atlas` | everything, the six role groups |
| `steward` | read and write the catalogue |
| `scientist` | read the catalogue, the default |

A new person gets a temporary password in the summary, as above. The email is `<username>@example.com` unless you give one. A person who already exists in the realm, such as a member of another tenant, joins this tenant too and keeps their password. The role `atlas` grants the groups, not the tenant's administration. To make someone a tenant administrator, run `bash docker/bin/tenant.sh admin globex add jane`.

To take a person out of a tenant, with their groups and administration there:

```
bash docker/bin/tenant.sh user globex remove jane
```

The person stays in Keycloak, with any other tenant they belong to.

## Check the tenant

```
bash docker/bin/tenant.sh list
```

`globex` is listed `active`. Sign in to `https://localhost:9000/` as `globex_atlas` with the printed password: Keycloak asks for a new one, then the webapp opens globex's catalogue without asking for a tenant.

> [!NOTE]
>
> **A sign-in refused right after the start**
>
> A new Keycloak signs with new keys. The server reads them again within a minute of seeing a token that it cannot verify. A sign-in in that minute can fail. Try again.

## The tenant's dashboards

`add`, `user add` and `user remove` keep the tenant's Grafana organization in step: its data sources, which read the tenant's indices alone, and its dashboards *catalogue* and *activity*. Its Viewers are the tenant's people with the role `atlas` or `steward`, and the operators that the tenant trusts. A `scientist` does not see them. Those people find "Dashboards" in the webapp's account menu, under "Switch tenant". It opens the tenant's catalogue in Grafana in a new tab. Grafana is also at `https://localhost:9000/grafana/`. A person in more than one tenant switches between them with Grafana's organization menu. Operators also see the main organization, with the stack's own telemetry.

People added or removed in Keycloak's console, not with the command, reach Grafana with:

```
bash docker/bin/tenant.sh grafana sync
```

It also deletes the Grafana users who are no tenant's Viewer any more and are not operators. A role changed in Keycloak's console reaches Grafana the same way, and the webapp's menu at the person's next sign-in.

## Who manages classifications

The tenant's Classifications tab, on the admin panel page that the Admin link in the account menu opens. It creates, renames, and deletes classifications. It limits each classification to the entity types that it can tag. A type can be dropped from that list only while no entity of that type carries the classification. Members of the tenant's group `atlas-classifications` can change classifications and no other kind of type. Members of `atlas-types` can change every kind except classification definitions. A person added with the role `atlas` is in both groups. To let someone else manage classifications, such as a steward, add them to the tenant's `atlas-classifications` group in Keycloak's admin console, under the tenant's organization. They see the page at their next sign-in.

A tenant made before the group existed gets it with:

```
bash docker/bin/tenant.sh operators
```

which keeps every tenant's organization in step. Its existing administrators are not added to the new group: they keep the page through `atlas-classifications`.

## Who manages type aliases

The tenant's Type aliases tab, on the admin panel page that the Admin link in the account menu opens. It lists the aliases the tenant curates by base type, adds an alias for a base type, renames one, and removes one. The entity editor's Type alias field offers the aliases for the entity's base type as suggestions. An entity's current alias stays valid even when it is not in the vocabulary. Members of the tenant's group `atlas-aliases` can manage the vocabulary. A person added with the role `atlas` is in the group. To let someone else manage aliases, add them to the tenant's `atlas-aliases` group in Keycloak's admin console, under the tenant's organization. They see the tab at their next sign-in.

## Who tunes the search ranking

The tenant's Search ranking tab, on the admin panel page, sets how a search by Both orders its results. Each kind of record has a multiplier, and the tab names each kind by its types: "Data Entity, Dataset" rank highest by default and "Data Quality, Gov. Quality, Quality Score" lowest. Other fields weigh a word match against closeness in meaning. Each field shows its default. **Save** stores the whole set, and searches use it within 30 seconds. **Reset to defaults** removes the tenant's own set. Members of the tenant's group `atlas-admin` can tune the ranking. A person added with the role `atlas` is in the group. To let someone else tune it, add them to the tenant's `atlas-admin` group in Keycloak's admin console, under the tenant's organization.

## Remove a tenant

```
bash docker/bin/tenant.sh remove globex
```

`remove` deletes the tenant's indices, about a minute after the server stops serving it, then its organization, its Grafana organization, and its record. Its people stay in Keycloak as members of no tenant. Delete them in Keycloak's admin console at `https://localhost:9000/auth/admin/` if you want to remove them too, and run `bash docker/bin/tenant.sh grafana sync` to delete them from Grafana.

## The seeded tenants demo and acme

`bash docker/bin/provision-tenants.sh` seeds the tenants demo, with the sample `sample_data`, and acme, each with its three users. Unlike the tenants the command adds, their users have fixed passwords, `<TENANT>_USER_<ROLE>_PASSWORD` in `infra/keycloak/.env`, because a demo is signed in to again and again (DD-700). To make another tenant part of that seed, add it to the list in `apps/aurelius-atlas-server/docker/tenants.py`, its passwords to `infra/keycloak/.env.enc`, and those to the one shot `tenants` in `apps/aurelius-atlas-server/docker/compose.yaml`. For any other tenant, use the command.
