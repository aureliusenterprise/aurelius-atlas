# Sign In to a Tenant with Entra ID

This page lets the people of a tenant sign in to Aurelius Atlas with their company's Microsoft Entra ID
account, instead of a password kept in Aurelius's Keycloak. Keycloak brokers the sign-in: it sends a person
whose email address belongs to the company on to Entra ID, and takes them back into the tenant once Entra ID
has signed them in.

The example tenant is `acme`, its administrator `acme_atlas`, and the company's Entra ID tenant
AureliusEnterprise. The install answers at `azure.aurelius-atlas.com` and its sign-in at
`auth.azure.aurelius-atlas.com`, in the realm `aurelius-atlas`. Replace each with yours throughout.

!!! NOTE "Before you start"

    - The tenant exists and has an administrator (see [Add a Tenant on Kubernetes](./kubernetes-tenants.md)).
    - You can register an application in the company's Entra ID tenant: the role Application Developer, or
      Application Administrator if the tenant asks for admin consent.
    - You know the email domains of the company's people, for example `aureliusenterprise.com`.
    - You can sign in as Keycloak's administrator, the user of the Secret `<release>-keycloak-admin` in the
      `master` realm.
    - Keycloak can open connections to `login.microsoftonline.com` on port 443 (see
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
    K->>E: the domain belongs to acme: sign in there
    E->>K: Jane, signed in
    K->>K: links Jane to her Keycloak user, member of acme
    K->>W: token for acme
```

At Jane's first sign-in Keycloak makes her a user in the realm and a member of `acme`, and at every sign-in
puts her in the tenant's role groups that match the app roles Entra ID gives her.

## Who does which step

| Step                                    | Who                                      | Where                    |
| --------------------------------------- | ---------------------------------------- | ------------------------ |
| 1. Register the application             | An Entra ID administrator of the company | Entra admin center       |
| 2. Add the identity provider            | Keycloak's administrator                 | Keycloak's admin console |
| 3. Link it to the tenant's organization | Keycloak's administrator                 | Keycloak's admin console |
| 4. Let Keycloak reach Entra ID          | The cluster's operator                   | The release's values     |
| 5. Map the app roles to the role groups | Keycloak's administrator                 | Keycloak's admin console |
| 6. Assign the roles to people           | An Entra ID administrator of the company | Entra admin center       |

The identity provider is an object of the whole realm, so adding one needs the realm right
`manage-identity-providers`. No tenant administrator holds it because it lets them change every tenant's
sign-in. Keycloak's administrator adds the provider and links it too.

## Register the application in Entra ID

In the [Entra admin center](https://entra.microsoft.com), signed in to AureliusEnterprise:

1. Open **Identity → Applications → App registrations → New registration**.
2. Name it after the install and tenant, for example `Aurelius Atlas azure acme`.
3. Under **Supported account types**, choose **Accounts in this organizational directory only**.
4. Under **Redirect URI**, choose **Web** and enter Keycloak's broker endpoint for the provider alias of the
   next step, `acme-entra`:

    ```text
    https://auth.azure.aurelius-atlas.com/realms/aurelius-atlas/broker/acme-entra/endpoint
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
APP=$(az ad app create --display-name "Aurelius Atlas azure acme" \
  --sign-in-audience AzureADMyOrg \
  --web-redirect-uris "https://auth.azure.aurelius-atlas.com/realms/aurelius-atlas/broker/acme-entra/endpoint" \
  --optional-claims '{"idToken":[{"name":"email","essential":false}],"accessToken":[],"saml2Token":[]}' \
  --query appId -o tsv)
SP=$(az ad sp create --id "$APP" --query id -o tsv)   # the application's identity in the directory
az rest --method patch --url "https://graph.microsoft.com/v1.0/servicePrincipals/$SP" \
  --headers Content-Type=application/json --body '{"tags":["WindowsAzureActiveDirectoryIntegratedApp"]}'
umask 077
{
  echo "ENTRA_TENANT_ID=$(az account show --query tenantId -o tsv)"
  echo "ENTRA_CLIENT_ID=$APP"
  echo "ENTRA_CLIENT_SECRET=$(az ad app credential reset --id "$APP" --display-name keycloak --years 1 \
    --query password -o tsv)"
} > acme-entra.env
```

The tag lists the application under **Enterprise applications**, where the portal's default filter hides an
application without it. The portal's own registration sets it. The CLI adds no API permission, not even
`User.Read`. A sign-in with the scopes `openid profile email` needs none unless the directory forbids its people
to consent to applications themselves. In that case, an administrator grants consent once, under the app's
**API permissions**.

!!! NOTE "The secret expires"

    Sign-in through Entra ID stops when the secret expires. Note the date, and replace the secret in Entra ID
    and in the provider's settings in Keycloak before it.

## Add the identity provider to the realm

Keycloak's administrator, in the admin console at `https://auth.azure.aurelius-atlas.com/admin/`, signed in to
the `master` realm, with the realm `aurelius-atlas` chosen:

1. Open **Identity providers** and choose **OpenID Connect v1.0**. The built-in **Microsoft** provider signs in
   any Microsoft account, of any company. The OpenID Connect provider keeps the sign-in to AureliusEnterprise
   alone.
2. Set **Alias** to `acme-entra` and **Display name** to `AureliusEnterprise`.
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

1. Open **Organizations → acme → Settings**, and add the company's domain, `aureliusenterprise.com`, under
   **Domains**. A domain belongs to one organization of the realm at most.
2. Open the organization's **Identity providers** tab and choose **Link identity provider**.
3. Choose `acme-entra`, and set **Domain** to `aureliusenterprise.com`.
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
| `POST /organizations/<org-id>/identity-providers` | the alias as a JSON string: `"acme-entra"`                           |
| `PUT /identity-provider/instances/acme-entra`     | the provider, its config with the two keys below                     |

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

Check it from Keycloak's pod. A hanging connection indicates that the deny rule is active:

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

## Let Entra ID give the roles

A person's rights in the catalogue come from the tenant's six role groups, as for every other member. With a
brokered sign-in, the company decides them in Entra ID: the application carries one app role per role group,
the company assigns them to its people, and Keycloak puts each person in the matching groups at every sign-in.

| App role and role group | What the member may do                                               |
| ----------------------- | -------------------------------------------------------------------- |
| `atlas-read`            | read the catalogue                                                   |
| `atlas-write`           | create and change entities                                           |
| `atlas-types`           | create and change type definitions except classification definitions |
| `atlas-classifications` | create, rename and delete the classifications                        |
| `atlas-aliases`         | manage the curated type-alias vocabulary                             |
| `atlas-admin`           | administer the tenant                                                |

The steward role of `tenant.sh` is `atlas-read` and `atlas-write`. The scientist role is `atlas-read`.

### Add the app roles to the application

In the Entra admin center, open the app registration's **App roles** and create one role per row above:
**Allowed member types** **Users/Groups**, **Value** the role group's name, such as `atlas-read`. Or with the
Azure CLI, from a JSON file that lists the six roles:

```bash
az ad app update --id "$APP" --app-roles @app-roles.json
```

Each entry of `app-roles.json` has `allowedMemberTypes` `["User"]`, a `displayName`, a `description`,
`isEnabled` `true`, the `value` and a fixed `id` (a UUID). Entra ID puts the values of a person's assigned
roles in the ID token's `roles` claim.

### Map each role to its group in Keycloak

Keycloak's administrator adds one mapper per role to the provider, under **Identity providers →
acme-entra → Mappers → Add mapper**:

| Field              | Value                                 |
| ------------------ | ------------------------------------- |
| Name               | `entra-role-atlas-read`               |
| Sync mode override | **Force**                             |
| Mapper type        | **Advanced Claim to Group**           |
| Claims             | key `roles`, value `atlas-read`       |
| Group              | the organization's group `atlas-read` |

**Force** applies the mapping at every sign-in, not only the first: a role taken away in Entra ID takes the
person out of the group at their next sign-in. Through the Admin REST API, the mapper's config names the
group by its path, `/atlas-read`, and needs `groupType` set to `ORGANIZATION`. Without it Keycloak looks for
a realm group of that path, finds none, and logs `Unable to find group by path` at each sign-in.

### Assign the roles to people

An administrator of AureliusEnterprise assigns each person the app roles they need. Entra ID Free assigns app
roles to people. Assigning one to a group needs Entra ID P1 or P2. Entra's own custom directory roles under
**Roles and administrators** also need P1 or P2. These roles are a different thing.

In the Entra admin center, open **Enterprise applications → Aurelius Atlas azure acme → Users and groups →
Add user/group**, choose a person and a role, and assign. If the portal asks for P1 or P2, assign through
Microsoft Graph instead, which does the same:

```bash
SP=$(az ad sp show --id "$APP" --query id -o tsv)               # the application's identity
USER=$(az ad user show --id jane@aureliusenterprise.com --query id -o tsv)
ROLE=$(az ad app show --id "$APP" --query "appRoles[?value=='atlas-read'].id" -o tsv)
az rest --method post --url "https://graph.microsoft.com/v1.0/servicePrincipals/$SP/appRoleAssignedTo" \
  --headers Content-Type=application/json \
  --body "{\"principalId\":\"$USER\",\"resourceId\":\"$SP\",\"appRoleId\":\"$ROLE\"}"
```

To take a role away, list the person's assignments with `az rest --method get --url
"https://graph.microsoft.com/v1.0/users/$USER/appRoleAssignments"` and delete the one for the role with
`az rest --method delete --url "https://graph.microsoft.com/v1.0/servicePrincipals/$SP/appRoleAssignedTo/<id>"`.

The change reaches Aurelius Atlas at the person's next sign-in. A person with no role signs in, joins the
organization, and sees no catalogue.

### Give a person more than one role

An assignment carries one role, so the six roles above give a person several rights only through several
assignments. There are two ways to handle it.

**Assign the person once per role.** Run **Add user/group** again for the same person with the next role, or
the Graph call once per role. Keycloak adds a group for every role in the token, so nothing changes on its
side. This suits a handful of people. With more, each Entra ID administrator has to know which rights make up
a steward.

**Bundle the rights into roles people hold one at a time.** The application carries roles that match how
people work, and Keycloak maps each to all the groups it stands for: one mapper per group, each matching the
same claim value. Each person then has exactly one assignment. For example:

| App role             | Value                | Role groups                                                         |
| -------------------- | -------------------- | ------------------------------------------------------------------- |
| Reader               | `atlas-reader`       | `atlas-read`                                                        |
| Steward              | `atlas-steward`      | `atlas-read`, `atlas-write`                                         |
| Data modeller        | `atlas-modeller`     | `atlas-read`, `atlas-write`, `atlas-types`, `atlas-classifications` |
| Tenant administrator | `atlas-tenant-admin` | all six                                                             |

Reader and Steward match the scientist and steward roles of `tenant.sh`. Here, Tenant administrator means the
`atlas-admin` group, with all rights in the tenant's catalogue. It is different from the tenant administrator
of Keycloak's console that `tenant.sh admin` names. Choose the bundles that your people need. A bundle with
`atlas-classifications` but not `atlas-types` is one more row, with its own mappers.

The mappers for the bundles are the ones in
[Map each role to its group in Keycloak](#map-each-role-to-its-group-in-keycloak), named after the bundle and
the group, such as `entra-role-atlas-steward-write`, with the bundle's value as the claim value. The table
above takes 11 mappers.

To move from the six roles to bundles, add the bundles, move each person's assignments to a bundle, then
disable the six roles and remove them: Entra ID removes a role only once it is disabled and no longer
assigned. Delete the six mappers in Keycloak after.

### Give everyone read access

To let every person the company admits read the catalogue without an app role, Keycloak's administrator adds a
mapper that puts each of them in `atlas-read`, under **Identity providers → acme-entra → Mappers → Add
mapper**:

| Field              | Value                                 |
| ------------------ | ------------------------------------- |
| Name               | `entra-default-atlas-read`            |
| Sync mode override | **Force**                             |
| Mapper type        | **Hardcoded Group**                   |
| Group              | the organization's group `atlas-read` |

Through the Admin REST API the mapper is `oidc-hardcoded-group-idp-mapper`, with `group` `/atlas-read` and
`groupType` `ORGANIZATION`, as for the role mappers. The app roles still add the other groups. The mapper for
the app role `atlas-read` can stay. Keycloak lets the first mapper that assigns a group in a sign-in win, so the
person keeps `atlas-read` whichever runs first.

The default role controls who can sign in. By default, every person of the company's Entra ID tenant can sign
in through the application. With this mapper, every one of them reads the catalogue. To admit only the people
that the company chooses, an administrator of AureliusEnterprise sets
**Enterprise applications → Aurelius Atlas azure acme → Properties → Assignment required?** to **Yes**, which
Entra ID Free allows. Entra ID then refuses the sign-in of a person with no assignment, and assigning a person
to the application, with any role or with **Default Access**, gives them read access. With the Azure CLI:

```bash
az rest --method patch --url "https://graph.microsoft.com/v1.0/servicePrincipals/$SP" \
  --headers Content-Type=application/json --body '{"appRoleAssignmentRequired":true}'
```

## Check the sign-in

1. In a private browser window, open `https://azure.aurelius-atlas.com/`.
2. Enter a company address, for example `jane@aureliusenterprise.com`. Keycloak sends you to Microsoft's
   sign-in page.
3. Sign in with the company account. Keycloak takes you back, and the webapp opens `acme`.
4. In the admin console, **Organizations → acme → Members** lists Jane, and her user's **Identity provider
   links** tab names `acme-entra`.
5. Under **Organizations → acme → Groups**, each group the person's app roles stand for lists them as a
   member. Take a role away in Entra ID, sign in again, and the person has left that group.

## Undo the link

To stop the sign-in through Entra ID, Keycloak's administrator unlinks the provider under **Organizations →
acme → Identity providers** and deletes `acme-entra` under **Identity providers**. The people it made
stay in the realm and in the organization, without a password: delete them or give them one. In Entra ID,
delete the app registration.

## Other company sign-ins

The same brokering works for any company sign-in that speaks OpenID Connect or SAML, such as Okta, Google
Workspace or AD FS. Only Entra ID is tested in this project; for another provider, the steps keep their shape:

1. Register Aurelius at the provider, with Keycloak's broker endpoint for the new alias as the redirect URI:
   `https://auth.azure.aurelius-atlas.com/realms/aurelius-atlas/broker/<alias>/endpoint`.
2. Add the provider to the realm under **Identity providers**, as in
   [Add the identity provider to the realm](#add-the-identity-provider-to-the-realm), choosing **OpenID Connect
   v1.0** or **SAML v2.0**.
3. Link it to the tenant's organization with the company's domain, as in
   [Link the provider to the tenant's organization](#link-the-provider-to-the-tenants-organization).
4. Map the provider's role or group claim to the tenant's groups with the provider's mappers. The claim's name
   differs per provider; Entra ID's is `roles`.

!!! WARNING "Social sign-ins are not company sign-ins"

    Keycloak's built-in Google, GitHub and Facebook providers sign in any account of that service, not only
    your company's people. Do not link them to a tenant's organization. Use the provider's company product instead, such as Google Workspace through OpenID Connect.
