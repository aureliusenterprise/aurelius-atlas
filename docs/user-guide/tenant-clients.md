# Add a Client to a Tenant

This page sets up a client for one tenant: a script, a loader or a service that calls Aurelius Atlas's REST API
with a client ID and a secret, without a person signing in. It acts in that tenant alone, with the role groups
you give it there. Use it for an upload job, a scheduled scanner, or any tool that runs unattended.

The example tenant is `acme` and its client `acme-loader`. The install answers at `azure.aurelius-atlas.com`
and its sign-in at `auth.azure.aurelius-atlas.com`, in the realm `aurelius-atlas`. Replace each with yours
throughout.

!!! NOTE "Before you start"

    - The tenant exists (see [Add a Tenant on Kubernetes](./kubernetes-tenants.md)).
    - You can sign in as Keycloak's administrator, the user of the Secret `<release>-keycloak-admin` in the
      `master` realm. Clients belong to the whole realm, so a tenant administrator cannot add one.
    - Python 3.10 or later for the scripts in [`examples/`](#the-scripts); they need nothing else.

## How the client signs in

The client signs in as itself, with the OAuth client credentials grant. Keycloak acts for it through its
service-account user, `service-account-acme-loader`, and the server gives the client that user's rights.

```mermaid
sequenceDiagram
    participant C as Client
    participant K as Keycloak
    participant S as Aurelius Atlas
    C->>K: client ID and secret
    K->>K: service-account-acme-loader, member of acme
    K->>C: token: organization acme, groups atlas-read, atlas-write
    C->>S: API call with the token
    S->>S: tenant acme, rights of its groups
    S->>C: answer from acme's catalogue
```

The server reads only the token's `organization` claim: it names the tenant, and holds the client's groups
there. So the client needs the claim in its tokens, and its service account needs membership in the tenant
(DD-581).

!!! IMPORTANT "Roles of the server's client count for nothing"

    While tenancy is on, a role such as `atlas-write` on the client `aurelius-atlas-server` gives no right.
    The server takes the rights from the tenant's groups alone. Give the service account its groups in the
    tenant, as in [Make the service account a member of the tenant](#make-the-service-account-a-member-of-the-tenant).

## Create the client

In the admin console at `https://auth.azure.aurelius-atlas.com/admin/`, signed in to the `master` realm, with
the realm `aurelius-atlas` chosen:

1. Open **Clients → Create client**, keep **OpenID Connect**, and set **Client ID** to `acme-loader`. Name it
   after the tenant, so the realm's clients show whose they are.
2. Under **Capability config**, turn on **Client authentication** and **Service account roles**. Turn off
   **Standard flow** and **Direct access grants**: the client signs in with its secret alone.
3. Save, then copy the secret from the client's **Credentials** tab.

## Put the tenant in the client's tokens

Two settings on the client, so its tokens carry the `organization` claim with the tenant's groups:

1. Under **Clients → acme-loader → Client scopes**, choose **Add client scope**, pick `organization`, and add
   it as **Default**. A default scope is in every token; the client need not ask for it.
2. On the same tab, open `acme-loader-dedicated`, choose **Add mapper → By configuration → Organization Group
   Membership**, name it `organization groups`, and save. Without it the claim names the tenant but no group.

!!! WARNING "Optional is not enough"

    With `organization` as an optional scope, the client must ask for it in every token request, and a token
    without it is refused with `the token names no organization`. Make it a default scope.

## Make the service account a member of the tenant

The service account `service-account-acme-loader` must be a member of the organization `acme`, in the role
groups the client needs:

| Role group              | What the client may do                        |
| ----------------------- | --------------------------------------------- |
| `atlas-read`            | read the catalogue                            |
| `atlas-write`           | create and change entities                    |
| `atlas-types`           | create and change the type definitions        |
| `atlas-classifications` | create, rename and delete the classifications |
| `atlas-admin`           | administer the tenant                         |

The admin console does not offer service-account users when you add members to an organization, so add it with
[`add_client_to_tenant.py`](examples/add_client_to_tenant.py). It asks for Keycloak's administrator and
password:

```bash
python3 docs/user-guide/examples/add_client_to_tenant.py --client acme-loader --tenant acme \
  --groups atlas-read atlas-write
```

```text
service account service-account-acme-loader, tenant acme
  member of acme
  in group atlas-read
  in group atlas-write
```

Running it again changes nothing that is in place. Give the client the fewest groups it needs: a loader that
only writes entities needs `atlas-read` and `atlas-write`.

!!! IMPORTANT "One tenant per client"

    A service account in two organizations gets both in its token, and the server refuses a token that names
    more than one tenant. Make one client per tenant; the script warns when the account is a member elsewhere.

### Or with the Admin REST API

The same steps as calls under `https://auth.azure.aurelius-atlas.com/admin/realms/aurelius-atlas`, with a
`master` realm token of Keycloak's administrator:

| Call                                                     | What it does                                   |
| -------------------------------------------------------- | ---------------------------------------------- |
| `GET /clients?clientId=acme-loader`                      | the client's `id`                              |
| `GET /clients/<id>/service-account-user`                 | the service account's user `id`                |
| `GET /organizations?search=acme&exact=true`              | the organization's `id`                        |
| `POST /organizations/<org>/members`, body `"<user id>"`  | the service account joins `acme`               |
| `GET /organizations/<org>/groups`                        | the `id` of each role group                    |
| `PUT /organizations/<org>/groups/<group>/members/<user>` | the service account joins the group, per group |

## Hand over the secret

Give the client ID and the secret to whoever runs the client through a channel that keeps secrets, not email or
chat. The client reads the secret from its environment or from a secret store, never from a file in a
repository.

## Check the client

The two scripts read the client ID from `AURELIUS_ATLAS_CLIENT_ID` and the secret from
`AURELIUS_ATLAS_CLIENT_SECRET`, or ask for them:

```bash
export AURELIUS_ATLAS_CLIENT_ID=acme-loader
export AURELIUS_ATLAS_CLIENT_SECRET='<secret>'
T=$(python3 docs/user-guide/examples/atlas_client_login.py token --tenant acme)
python3 docs/user-guide/examples/atlas_check_token.py "$T" --tenant acme --server
```

The check passes, with exit code 0, when the token names `acme`, holds its groups, and the server takes it:

```text
           tenant(s): acme
       tenant groups: acme/atlas-read, acme/atlas-write
              server: 200, user service-account-acme-loader, ...
```

??? QUESTION "Why does the check say Keycloak's verdict is unknown?"

    Keycloak's introspection answers `active: false` for a client credentials token, since such a token has
    no session to look up. The check then leaves the verdict to the server, which checks the token's signature
    and expiry: run it with `--server`.

On Windows, set the variables in PowerShell with `$env:AURELIUS_ATLAS_CLIENT_SECRET = '<secret>'`, or in
Command Prompt with `set AURELIUS_ATLAS_CLIENT_SECRET=<secret>`, and run `python` instead of `python3`. Left
unset, the scripts ask for the secret without showing it.

## Use the token

Send the token as a bearer token on each call:

```bash
curl -H "Authorization: Bearer $T" https://azure.aurelius-atlas.com/api/atlas/v2/types/typedefs/headers
python3 docs/user-guide/examples/atlas_client_login.py get /api/atlas/v2/types/typedefs/headers --tenant acme
```

A token lives as long as the realm's access tokens, 15 minutes on the Azure install, and comes without a
refresh token. When it expires the server answers 401: sign in again with the client ID and secret for a new
one.

## When it fails

| Message                                                    | Cause                                                 | Fix                                                                                            |
| ---------------------------------------------------------- | ----------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| `invalid_client` or `unauthorized_client` from Keycloak    | a wrong client ID or secret, or no service account    | copy the secret again; turn on **Service account roles**                                       |
| `the token names the tenant(s) none`                       | `organization` is no default scope, or no membership  | [Put the tenant in the client's tokens](#put-the-tenant-in-the-clients-tokens); run the script |
| `acts in no tenant: the token names no organization` (403) | the same, seen by the server                          | as above                                                                                       |
| `the token holds no group in its tenant`                   | no Organization Group Membership mapper, or no group  | add the mapper; run the script with `--groups`                                                 |
| 403 on a write                                             | the service account lacks `atlas-write` in the tenant | run the script with `--groups atlas-read atlas-write`                                          |

## Rotate the secret or remove the client

Rotate the secret under **Clients → acme-loader → Credentials → Regenerate**: the old one stops working at
once, so hand over the new one first to whoever runs the client. Rotate it whenever it may have been seen.

To remove the client, delete it under **Clients**. Keycloak deletes its service account with it, and so its
membership in `acme`.

## The scripts

| Script                                                        | What it does                                               |
| ------------------------------------------------------------- | ---------------------------------------------------------- |
| [`add_client_to_tenant.py`](examples/add_client_to_tenant.py) | makes the service account a member of the tenant           |
| [`atlas_client_login.py`](examples/atlas_client_login.py)     | signs the client in, prints the token or calls a path      |
| [`atlas_check_token.py`](examples/atlas_check_token.py)       | shows a token's tenant, groups and expiry, asks the server |
