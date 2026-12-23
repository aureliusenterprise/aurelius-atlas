import { Signal, computed, inject, signal } from "@angular/core";
import { type CanActivateFn, Router } from "@angular/router";
import Keycloak from "keycloak-js";

import { DEFAULT_ATLAS_CLIENT_ID } from "./config";
import { type Tenancy, TENANCY, type TenantClaims, tenantGroups, tenantOf } from "./tenancy";
import { APP_CONFIG } from "./tokens";

/**
 * The Atlas client roles the webapp gates on: `atlas-write` for the entity
 * write affordances (EDT-09), `atlas-classifications` for the Classifications
 * page (CLD-03, CLD-14, DD-1009), and `atlas-aliases` for the Type aliases
 * page (7.73, TAL-06). Each pairs with the server's privilege map
 * (`authorization.py`), so the webapp shows a control to exactly the people
 * the server lets use it.
 */
export type AtlasRole = "atlas-write" | "atlas-types" | "atlas-classifications" | "atlas-aliases" | "atlas-admin";

/**
 * Whether the signed-in token holds an Atlas role (EDT-09, CLD-03).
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
 * Whether a token holds a role in its tenant (TNW-07, CLD-03): the tenant's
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

/**
 * Whether the signed-in token may create, rename, and delete classifications
 * (CLD-03, CLD-14, DD-1009): it holds `atlas-classifications`, which changes
 * classification definitions alone. `atlas-types` changes every other kind and
 * does not grant classification changes. Call inside an injection context.
 *
 * @returns a signal holding whether the token holds the role
 */
export function canManageClassifications(): Signal<boolean> {
    return holdsAtlasRole("atlas-classifications");
}

/**
 * The Classifications route's guard (CLD-03, CLD-14, DD-1009): a token with
 * neither role is sent to the search page. Unlike the editor's routes
 * (EDT-09) the page is guarded, because a page of actions the server would
 * refuse helps nobody. The server stays the real gate.
 *
 * @returns true, or the search page's URL
 */
export const canManageClassificationsGuard: CanActivateFn = () =>
    canManageClassifications()() || inject(Router).createUrlTree(["/search/browse"]);

/**
 * Whether the person may use at least one admin tab (7.71): Classifications,
 * Type aliases, or Search ranking (16.9b, RKW-01). The header's Admin button and the `/admin` route use this
 * gate, so the button never opens onto nothing.
 *
 * @returns a signal holding whether the person may use an admin tab
 */
export function canUseAdmin(): Signal<boolean> {
    const classifications = canManageClassifications();
    const aliases = canManageTypeAliases();
    const ranking = canTuneSearchRanking();

    return computed(() => classifications() || aliases() || ranking());
}

/**
 * Whether the signed-in token may manage the tenant's curated type alias
 * vocabulary (7.73, TAL-06): it holds `atlas-aliases`. Call inside an
 * injection context.
 *
 * @returns a signal holding whether the token holds the role
 */
export function canManageTypeAliases(): Signal<boolean> {
    return holdsAtlasRole("atlas-aliases");
}

/**
 * The Type aliases tab's guard (7.73, TAL-06): a token without `atlas-aliases`
 * is sent to the search page.
 *
 * @returns true, or the search page's URL
 */
export const canManageTypeAliasesGuard: CanActivateFn = () =>
    canManageTypeAliases()() || inject(Router).createUrlTree(["/search/browse"]);

/**
 * Whether the signed-in token may tune the tenant's search ranking (16.9b,
 * RKW-01, RNK-06): it holds `atlas-admin`, read in the tenant's groups as the
 * other admin gates read them. Call inside an injection context.
 *
 * @returns a signal holding whether the token holds the role
 */
export function canTuneSearchRanking(): Signal<boolean> {
    return holdsAtlasRole("atlas-admin");
}

/**
 * The Search ranking tab's guard (16.9b, RKW-01): a token without
 * `atlas-admin` is sent to the search page. The server stays the real gate.
 *
 * @returns true, or the search page's URL
 */
export const canTuneSearchRankingGuard: CanActivateFn = () =>
    canTuneSearchRanking()() || inject(Router).createUrlTree(["/search/browse"]);

/**
 * The `/admin` home guard (7.71, APN-03): sends the person to the first admin
 * tab they may use, or to the search page when they may use none.
 *
 * @returns the first permitted tab's URL, or the search page's URL
 */
export const adminHomeGuard: CanActivateFn = () => {
    const router = inject(Router);
    if (canManageClassifications()()) {
        return router.createUrlTree(["/admin", "classifications"]);
    }
    if (canManageTypeAliases()()) {
        return router.createUrlTree(["/admin", "type-aliases"]);
    }
    if (canTuneSearchRanking()()) {
        return router.createUrlTree(["/admin", "search-ranking"]);
    }

    return router.createUrlTree(["/search/browse"]);
};

/**
 * The `/admin` route's guard (7.71): a person who may use no admin tab is
 * sent to the search page.
 *
 * @returns true, or the search page's URL
 */
export const canUseAdminGuard: CanActivateFn = () =>
    canUseAdmin()() || inject(Router).createUrlTree(["/search/browse"]);
