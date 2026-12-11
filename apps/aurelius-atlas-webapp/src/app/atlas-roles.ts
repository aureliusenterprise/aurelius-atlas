import { Signal, inject, signal } from "@angular/core";
import Keycloak from "keycloak-js";

import { DEFAULT_ATLAS_CLIENT_ID } from "./config";
import { type Tenancy, TENANCY, type TenantClaims, tenantGroups, tenantOf } from "./tenancy";
import { APP_CONFIG } from "./tokens";

/**
 * The Atlas client role the webapp gates on: `atlas-write` for the entity
 * write affordances (EDT-09). It pairs with the server's privilege map
 * (`authorization.py`), so the webapp shows a control to exactly the people
 * the server lets use it. Who manages classifications is a tenant's choice the
 * token does not carry, so that gate asks the server instead (CLD-14,
 * `PermissionsStore`).
 */
export type AtlasRole = "atlas-write";

/**
 * Whether the signed-in token holds an Atlas role (EDT-09).
 *
 * With tenancy off it is the role among the `resource_access.<atlasClientId>.roles`
 * of the browser's token, with `atlasClientId` from the runtime config
 * (DD-300, DD-324). With tenancy on the server reads the roles from the
 * tenant's own groups and holds an operator at read access outside the
 * operator organization (TEN-05, TEN-06), so this reads them so too, and
 * the client roles count for nothing (TNW-07, DD-636).
 *
 * The roles are read once, when the helper is first called: the route guard
 * has resolved the sign-in by then, and the token's roles do not change
 * within the session. Call inside an injection context.
 *
 * @param role the role to look for
 * @returns a signal holding whether the token holds it
 */
export function holdsAtlasRole(role: AtlasRole): Signal<boolean> {
    const keycloak = inject(Keycloak);
    const tenancy = inject(TENANCY);
    if (tenancy.enabled) {
        return signal(holdsInTenant(tenancy, keycloak.tokenParsed, role)).asReadonly();
    }
    const atlasClientId = inject(APP_CONFIG).atlasClientId ?? DEFAULT_ATLAS_CLIENT_ID;

    return signal(keycloak.hasResourceRole(role, atlasClientId)).asReadonly();
}

/**
 * Whether a token holds a role in its tenant (TNW-07): the tenant's
 * groups hold `/<role>`, and an operator holds it only in the operator
 * organization.
 *
 * @param tenancy the server's tenancy, on
 * @param token the parsed token
 * @param role the role to look for
 * @returns whether the token holds the role in its tenant
 */
export function holdsInTenant(tenancy: Tenancy, token: TenantClaims | undefined, role: AtlasRole): boolean {
    const tenant = tenantOf(token);
    if (tenant === undefined || !tenantGroups(token, tenant).includes(`/${role}`)) {
        return false;
    }
    const operator =
        tenancy.operatorRole !== undefined && (token?.realm_access?.roles ?? []).includes(tenancy.operatorRole);

    return !operator || tenant === tenancy.operatorOrganization;
}
