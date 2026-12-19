# Add a Tenant on Kubernetes

This page adds a tenant, a customer or department with its own catalogue and its own people, to Aurelius
Atlas on a Kubernetes cluster. One script does it: `helm/bin/tenant.sh` makes the tenant, its people and, if
you name one, its sample catalogue. It is the cluster's counterpart of the standalone server's
`docker/bin/tenant.sh`, with the same commands, and it keeps every password out of the cluster's logs. The
example tenant is `globex`. Replace it with yours throughout.

!!! NOTE "Before you start"

    - The release serves tenancy: `atlas-server.tenancy.enabled: true` (see
      [Turn on tenancy](./deployment.md#turn-on-tenancy-optional)).
    - Your machine has `kubectl`, bound to the cluster, and `openssl`. The script needs nothing else.
    - Commands run from the repository root. `-n` names the release's namespace, `-r` the release (default
      `atlas`) and `--context` the kubectl context. The examples use `-n atlas`.

## How the script works

The script runs the server's own command once, as a Job made from the release's operators CronJob, waits for
it, prints its output and deletes the Job.

```mermaid
graph LR
    S[tenant.sh] -->|passwords on stdin| SEC[Secret]
    S -->|Job from the operators CronJob| J[Job]
    SEC -->|mounted read-only| J
    J -->|tenant, people, sample| KC[Keycloak and the store]
    S -->|after the Job: the passwords| T[Your terminal]
```

The Job inherits the server's image, its settings and the provisioning client's secret from the CronJob, so
the script states none of the chart's wiring. Without tenancy, the CronJob does not exist. The script says so
and makes nothing.

## Choose the alias

The alias names the tenant everywhere: its Keycloak organization, its indices and its standard users.

- Lowercase letters, digits and `-`, starting with a letter or digit, at most 63 characters.
- Not `operators`, which is the platform's own organization.

The command refuses an alias that breaks either rule, before it does anything.

## Add the tenant

```bash
helm/bin/tenant.sh -n atlas add globex
```

This makes the tenant `globex`: its indices and models, its organization with the five role groups, and the
operators as read members. It makes the user `globex_atlas`, with every role in globex and globex's
administrator. The Job's summary and the password follow:

```text
Tenant globex: no sample
  globex_atlas (atlas): made

Temporary passwords, shown once: pass each on and keep no copy.
  globex_atlas  7f+Kq2…
```

Each password is temporary: the person sets their own at the first sign-in. Pass it on and keep no copy.

Two options choose what the tenant starts with:

| Option            | What it adds                                                              |
| ----------------- | ------------------------------------------------------------------------- |
| `--users all`     | `globex_steward`, who reads and writes, and `globex_scientist`, who reads |
| `--sample <name>` | that sample's catalogue, imported into the new tenant                     |

```bash
helm/bin/tenant.sh -n atlas samples                                # the samples you can name
helm/bin/tenant.sh -n atlas add globex --users all --sample small  # three users and the small sample
```

The samples are in the server's image: `sample_data`, `small` and `only_gov_quality`. Importing one takes a
few minutes, during which the script waits.

Running `add` again is safe. A tenant that exists is left as it is and gets no sample. The command makes only
the missing users. A user that exists keeps their password, so none is printed for them.

!!! WARNING "A tenant listed in `tenancy.tenants` gets no sample"

    The chart provisions each tenant of `tenancy.tenants`, empty, after every install and upgrade, and the
    command imports a sample only into a new tenant. Use the script alone to add a tenant with a sample.

## Add more people

Add a person to a tenant with their role:

```bash
helm/bin/tenant.sh -n atlas user globex add jane --role steward --email jane@globex.example
```

| Role        | What the person may do in the tenant |
| ----------- | ------------------------------------ |
| `atlas`     | everything, the five role groups     |
| `steward`   | read and write the catalogue         |
| `scientist` | read the catalogue, the default      |

A new person's temporary password is printed after the summary, as above. A person the realm has already, such
as a member of another tenant, joins this tenant too and keeps their password. To make someone a tenant
administrator, run `helm/bin/tenant.sh -n atlas admin globex add jane`.

To take a person out of a tenant, with their groups and administration there:

```bash
helm/bin/tenant.sh -n atlas user globex remove jane
```

## Check and remove a tenant

```bash
helm/bin/tenant.sh -n atlas list            # globex is listed active
helm/bin/tenant.sh -n atlas remove globex   # its indices, organization and record
```

Sign in to `https://<domain>/` as `globex_atlas` with the printed password: Keycloak asks for a new one, then
the webapp opens globex's catalogue. `remove` leaves the tenant's people in Keycloak as members of no tenant.
Delete them in Keycloak's admin console if you also want to delete the people.

## Where the passwords go

For `add` and `user add`, the script generates a password for each user that the command makes, on your
machine. The passwords reach the Job in a Secret that is mounted read-only. The command sets them as temporary.
The command prints no password, so none enters the Job's log, the cluster's logs, or Loki. After the Job, the
script prints the passwords of the users that the summary says it made, on your terminal alone. A password for
a user that the command found rather than made is discarded without being printed.

The script deletes the Job and the Secret when it ends: on success, on failure, and when you press Ctrl-C.

## The rights the script needs

The person running the script needs these rights in the release's namespace:

| Resource       | Verbs                       |
| -------------- | --------------------------- |
| `cronjobs`     | `get`, `list`               |
| `jobs`         | `get`, `create`, `delete`   |
| `secrets`      | `create`, `delete`, `patch` |
| `pods`, `logs` | `get`, `list`               |

## What differs from the standalone server

| On the standalone server                        | On a cluster                                                                    |
| ----------------------------------------------- | ------------------------------------------------------------------------------- |
| The summary prints each temporary password      | The script prints them after the Job, outside the cluster's logs                |
| The command keeps each tenant's Grafana in step | The chart gives the command no Grafana credentials, so Grafana is left as it is |
| `grafana sync` brings Grafana in step           | Not available                                                                   |
| The seeded tenants `demo` and `acme`            | None seeded: add each tenant with the script                                    |

## An install from before 15.8a

A sign-in to a tenant needs the realm fixes of increment 15.8a: the client scopes, the account clients and
the `roles` mappers. Keycloak imports the realm file only into an empty database, at its first boot, so an
install made before release `0.1.0-rc.13` keeps a realm without them, even after an upgrade. If it has no
people yet, reinstall it so Keycloak imports the current realm. Otherwise, add the missing client scopes in
Keycloak's admin console, as the chart's realm file `infra/keycloak/helm/files/aurelius-atlas.json` defines
them.
