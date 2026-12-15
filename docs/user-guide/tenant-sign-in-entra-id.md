# Sign In to a Tenant with Entra ID

This page lets the people of a tenant sign in to Aurelius Atlas with their company's Microsoft Entra ID
account, instead of a password kept in Aurelius's Keycloak. Keycloak brokers the sign-in: it sends a person
whose email address belongs to the company on to Entra ID, and takes them back into the tenant once Entra ID
has signed them in.

The example tenant is `spl-dev`, its administrator `spl-dev_atlas`, and the company's Entra ID tenant
AureliusEnterprise. The install answers at `azure.aurelius-atlas.com` and its sign-in at
`auth.azure.aurelius-atlas.com`, in the realm `aurelius-atlas`. Replace each with yours throughout.

!!! WARNING "Draft"

    This page is written while the steps are first carried out on the AKS install. One point is still
    open: the first sign-in through Entra ID, and which role group, if any, it gives the person.

!!! NOTE "Before you start"

    - The tenant exists and has an administrator (see [Add a Tenant on Kubernetes](./kubernetes-tenants.md)).
    - You can register an application in the company's Entra ID tenant: the role Application Developer, or
      Application Administrator if the tenant asks for admin consent.
    - You know the email domains of the company's people, for example `aureliusenterprise.com`.
    - You can sign in as Keycloak's administrator, the user of the Secret `<release>-keycloak-admin` in the
      `master` realm.
    - Keycloak may open connections to `login.microsoftonline.com` on port 443 (see
      [Let Keycloak reach Entra ID](#let-keycloak-reach-entra-id)).

## How the sign-in works

A person opens the webapp and Keycloak asks for their email address first. When its domain is one the tenant's
organization claims, Keycloak sends the person on to Entra ID instead of asking for a password.

```mermaid
sequenceDiagram
    participant P as Person
    participant W as Webapp
    participant K as Keycloak
    participant E as Entra ID
    P->>W: opens azure.aurelius-atlas.com
    W->>K: sign-in, organization scope
    K->>P: asks for the email address
    P->>K: jane@aureliusenterprise.com
    K->>E: the domain belongs to spl-dev: sign in there
    E->>K: Jane, signed in
    K->>K: links Jane to her Keycloak user, member of spl-dev
    K->>W: token for spl-dev
```

At Jane's first sign-in Keycloak makes her a user in the realm and a member of `spl-dev`. Her rights in the
catalogue still come from the tenant's role groups, as for every other member, so the tenant administrator
gives her a role afterwards.

## Who does which step

| Step                                    | Who                                      | Where                    |
| --------------------------------------- | ---------------------------------------- | ------------------------ |
| 1. Register the application             | An Entra ID administrator of the company | Entra admin center       |
| 2. Add the identity provider            | Keycloak's administrator                 | Keycloak's admin console |
| 3. Link it to the tenant's organization | Keycloak's administrator                 | Keycloak's admin console |
| 4. Let Keycloak reach Entra ID          | The cluster's operator                   | The release's values     |
| 5. Give the new members their role      | The tenant administrator                 | Keycloak's admin console |

The identity provider is an object of the whole realm, so adding one needs the realm right
`manage-identity-providers`. No tenant administrator holds it, since it would let them change every tenant's
sign-in, so Keycloak's administrator adds the provider and links it too.

## Register the application in Entra ID

In the [Entra admin center](https://entra.microsoft.com), signed in to AureliusEnterprise:

1. Open **Identity → Applications → App registrations → New registration**.
2. Name it after the install and tenant, for example `Aurelius Atlas azure spl-dev`.
3. Under **Supported account types**, choose **Accounts in this organizational directory only**.
4. Under **Redirect URI**, choose **Web** and enter Keycloak's broker endpoint for the provider alias of the
   next step, `spl-dev-entra`:

    ```text
    https://auth.azure.aurelius-atlas.com/realms/aurelius-atlas/broker/spl-dev-entra/endpoint
    ```

5. Register, then note the **Application (client) ID** and the **Directory (tenant) ID** from the overview.
6. Open **Certificates & secrets → New client secret**, choose an expiry and copy the secret's **Value** at
   once: Entra ID shows it only now.
7. Open **Token configuration → Add optional claim → ID**, and add `email`, so the token carries the address
   Keycloak matches the organization by.

The application needs no API permission beyond the default `User.Read`. Hand the client ID, tenant ID and
secret to the platform administrator through a channel that keeps secrets, not email or chat.

### Or register it with the Azure CLI

The same registration from a shell signed in to AureliusEnterprise with `az login`. It writes the three values
to a file only you can read, so the secret never shows on the terminal:

```bash
APP=$(az ad app create --display-name "Aurelius Atlas azure spl-dev" \
  --sign-in-audience AzureADMyOrg \
  --web-redirect-uris "https://auth.azure.aurelius-atlas.com/realms/aurelius-atlas/broker/spl-dev-entra/endpoint" \
  --optional-claims '{"idToken":[{"name":"email","essential":false}],"accessToken":[],"saml2Token":[]}' \
  --query appId -o tsv)
az ad sp create --id "$APP"                  # the application's identity in the directory
umask 077
{
  echo "ENTRA_TENANT_ID=$(az account show --query tenantId -o tsv)"
  echo "ENTRA_CLIENT_ID=$APP"
  echo "ENTRA_CLIENT_SECRET=$(az ad app credential reset --id "$APP" --display-name keycloak --years 1 \
    --query password -o tsv)"
} > spl-dev-entra.env
```

The CLI adds no API permission, not even `User.Read`. A sign-in with the scopes `openid profile email` needs
none, unless the directory forbids its people to consent to applications themselves: then an administrator
grants consent once, under the app's **API permissions**.

!!! NOTE "The secret expires"

    Sign-in through Entra ID stops when the secret expires. Note the date, and replace the secret in Entra ID
    and in the provider's settings in Keycloak before it.

## Add the identity provider to the realm

Keycloak's administrator, in the admin console at `https://auth.azure.aurelius-atlas.com/admin/`, signed in to
the `master` realm, with the realm `aurelius-atlas` chosen:

1. Open **Identity providers** and choose **OpenID Connect v1.0**. The built-in **Microsoft** provider signs in
   any Microsoft account, of any company; the OpenID Connect provider keeps the sign-in to AureliusEnterprise
   alone.
2. Set **Alias** to `spl-dev-entra` and **Display name** to `AureliusEnterprise`.
3. Set **Discovery endpoint** to the tenant's metadata, with the directory (tenant) ID of step 1:

    ```text
    https://login.microsoftonline.com/<tenant-id>/v2.0/.well-known/openid-configuration
    ```

4. Set **Client authentication** to **Client secret sent as post**, and enter the client ID and the secret.
5. Add the provider, then on its settings page:
    - **Scopes**: `openid profile email`;
    - **Trust email**: on, since Entra ID has verified the company's addresses;
    - **Hide on login page**: on, so the provider is offered only to the people whose domain matches;
    - **Sync mode**: **Import**.
6. Save.

## Link the provider to the tenant's organization

Keycloak's administrator, in the same console:

1. Open **Organizations → spl-dev → Settings**, and add the company's domain, `aureliusenterprise.com`, under
   **Domains**. A domain belongs to one organization of the realm at most.
2. Open the organization's **Identity providers** tab and choose **Link identity provider**.
3. Choose `spl-dev-entra`, and set **Domain** to `aureliusenterprise.com`.
4. Turn on **Redirect when email domain matches**, so a person typing a company address goes straight to
   Entra ID.
5. Save.

### Or add and link it with the Admin REST API

The same two steps as calls to Keycloak's Admin REST API, with a `master` realm token of Keycloak's
administrator, under `https://auth.azure.aurelius-atlas.com/admin/realms/aurelius-atlas`:

| Call                                              | Body                                                                 |
| ------------------------------------------------- | -------------------------------------------------------------------- |
| `POST /identity-provider/instances`               | the provider: `providerId` `oidc`, the settings of the section above |
| `PUT /organizations/<org-id>`                     | the organization, its `domains` with `aureliusenterprise.com`        |
| `POST /organizations/<org-id>/identity-providers` | the alias as a JSON string: `"spl-dev-entra"`                        |
| `PUT /identity-provider/instances/spl-dev-entra`  | the provider, its config with the two keys below                     |

The link's domain and redirect are two keys of the provider's config: `kc.org.domain` is the domain, and
`kc.org.broker.redirect.mode.email-matches` is `true`. Without a discovery endpoint the provider names Entra
ID's endpoints itself, under `https://login.microsoftonline.com/<tenant-id>`: `issuer` `/v2.0`,
`authorizationUrl` `/oauth2/v2.0/authorize`, `tokenUrl` `/oauth2/v2.0/token`, `logoutUrl`
`/oauth2/v2.0/logout` and `jwksUrl` `/discovery/v2.0/keys`. Set `disableUserInfo` to `true`: the ID token
carries the person's name and address.

## Let Keycloak reach Entra ID

After Entra ID signs the person in, Keycloak exchanges the code it gets for the person's tokens at
`login.microsoftonline.com`. The release denies every pod's egress outside the cluster by default (increment
10.19), so this call times out and the sign-in fails on its way back, until the cluster lets Keycloak
through on port 443.

Check it from Keycloak's pod; a connection that hangs is the deny:

```bash
kubectl -n atlas exec atlas-keycloak-0 -c keycloak -- \
  sh -c 'timeout 5 sh -c "exec 3<>/dev/tcp/login.microsoftonline.com/443" && echo reachable'
```

The `atlas-keycloak` chart has a rule for this, off by default because a realm without a brokered provider
calls nothing outside: 443/TCP from the Keycloak pods alone, to public addresses, with private ranges and the
cloud metadata server still denied (DD-1028). Turn it on in the release's values:

```yaml
atlas-keycloak:
    networkPolicy:
        egress:
            identityProviders:
                enabled: true
```

On AKS, set `KEYCLOAK_IDP_EGRESS=true` in `helm/environments/aks.env` and run
`helm/bin/deploy-aks.sh apply`. Then run the check above again: it prints `reachable`.

## Give the new members their role

A person who signs in through Entra ID for the first time becomes a member of `spl-dev` with no role group, so
the webapp opens with no rights in the catalogue. The tenant administrator adds them to one of the tenant's role
groups, as for any member:

| Role group                                            | What the member may do                                          |
| ----------------------------------------------------- | --------------------------------------------------------------- |
| `atlas-read`                                          | read the catalogue                                              |
| `atlas-write`                                         | read and write the catalogue                                    |
| `atlas-types`, `atlas-classifications`, `atlas-admin` | change the types, the classifications, or administer the tenant |

The steward role of `tenant.sh` is `atlas-read` and `atlas-write`; the scientist role is `atlas-read`.

## Check the sign-in

1. In a private browser window, open `https://azure.aurelius-atlas.com/`.
2. Enter a company address, for example `jane@aureliusenterprise.com`. Keycloak sends you to Microsoft's
   sign-in page.
3. Sign in with the company account. Keycloak takes you back, and the webapp opens `spl-dev`.
4. In the admin console, **Organizations → spl-dev → Members** lists Jane, and her user's **Identity provider
   links** tab names `spl-dev-entra`.

## Undo the link

To stop the sign-in through Entra ID, Keycloak's administrator unlinks the provider under **Organizations →
spl-dev → Identity providers** and deletes `spl-dev-entra` under **Identity providers**. The people it made
stay in the realm and in the organization, without a password: delete them or give them one. In Entra ID,
delete the app registration.
