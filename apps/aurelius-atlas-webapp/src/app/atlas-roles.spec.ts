import { TestBed } from "@angular/core/testing";
import { provideRouter, Router, UrlTree } from "@angular/router";
import Keycloak from "keycloak-js";

import { canManageClassifications, canManageClassificationsGuard, holdsAtlasRole, holdsInTenant } from "./atlas-roles";
import { type Tenancy, TENANCY } from "./tenancy";
import { provideFakeAppConfig } from "../testing/config";

/**
 * The role gates (EDT-09, CLD-03, DD-1005): one reading of the Atlas client
 * roles with tenancy off, and of the tenant's groups with the operator cap
 * with tenancy on, for `atlas-write` and `atlas-types` alike, and the
 * Classifications route's guard.
 */

const TENANCY_ON: Tenancy = { enabled: true, operatorOrganization: "operators", operatorRole: "atlas-operator" };

const token = (tenant: string, groups: string[], roles: string[] = []) => ({
    organization: { [tenant]: { groups } },
    realm_access: { roles },
});

function configure(keycloak: object, tenancy: Tenancy = { enabled: false }): void {
    TestBed.configureTestingModule({
        providers: [
            provideRouter([]),
            provideFakeAppConfig({ atlasClientId: "atlas-server" }),
            { provide: Keycloak, useValue: keycloak },
            { provide: TENANCY, useValue: tenancy },
        ],
    });
}

describe("holdsAtlasRole (CLD-03)", () => {
    it("CLD-03: with tenancy off, asks the configured client for the role", () => {
        const hasResourceRole = vi.fn((role: string) => role === "atlas-types");
        configure({ hasResourceRole });

        expect(TestBed.runInInjectionContext(() => canManageClassifications())()).toBe(true);
        expect(TestBed.runInInjectionContext(() => holdsAtlasRole("atlas-write"))()).toBe(false);
        expect(hasResourceRole).toHaveBeenCalledWith("atlas-types", "atlas-server");
    });

    it("CLD-14: atlas-classifications alone lets a person manage classifications", () => {
        configure({ hasResourceRole: (role: string) => role === "atlas-classifications" });

        expect(TestBed.runInInjectionContext(() => canManageClassifications())()).toBe(true);
    });

    it("CLD-14: with tenancy on, the tenant's /atlas-classifications group does too", () => {
        configure({ tokenParsed: token("acme", ["/atlas-read", "/atlas-classifications"]) }, TENANCY_ON);

        expect(TestBed.runInInjectionContext(() => canManageClassifications())()).toBe(true);
    });

    it("CLD-03: with tenancy on, reads the tenant's groups, never the client roles", () => {
        configure({ tokenParsed: token("acme", ["/atlas-read"]), hasResourceRole: () => true }, TENANCY_ON);

        expect(TestBed.runInInjectionContext(() => canManageClassifications())()).toBe(false);
    });
});

describe("holdsInTenant (CLD-03, TNW-07)", () => {
    it("CLD-03: holds a role by the tenant's group of its name", () => {
        expect(holdsInTenant(TENANCY_ON, token("acme", ["/atlas-types"]), "atlas-types")).toBe(true);
        expect(holdsInTenant(TENANCY_ON, token("acme", ["/atlas-write"]), "atlas-types")).toBe(false);
        expect(holdsInTenant(TENANCY_ON, token("acme", ["/atlas-write"]), "atlas-write")).toBe(true);
    });

    it("CLD-03: an operator holds a role only in the operator organization", () => {
        expect(holdsInTenant(TENANCY_ON, token("acme", ["/atlas-types"], ["atlas-operator"]), "atlas-types")).toBe(
            false,
        );
        expect(holdsInTenant(TENANCY_ON, token("operators", ["/atlas-types"], ["atlas-operator"]), "atlas-types")).toBe(
            true,
        );
    });

    it("CLD-03: a token that names no tenant holds nothing", () => {
        expect(holdsInTenant(TENANCY_ON, {}, "atlas-types")).toBe(false);
        expect(holdsInTenant(TENANCY_ON, undefined, "atlas-types")).toBe(false);
    });
});

describe("canManageClassificationsGuard (CLD-03, CLD-14, DD-1009)", () => {
    const run = () =>
        TestBed.runInInjectionContext(() =>
            canManageClassificationsGuard(
                {} as Parameters<typeof canManageClassificationsGuard>[0],
                {} as Parameters<typeof canManageClassificationsGuard>[1],
            ),
        );

    it("CLD-03: lets a holder of either role through", () => {
        configure({ hasResourceRole: () => true });

        expect(run()).toBe(true);
    });

    it("CLD-03: sends anyone else to the search page", () => {
        configure({ hasResourceRole: () => false });

        const answer = run();

        expect(answer).toBeInstanceOf(UrlTree);
        expect(TestBed.inject(Router).serializeUrl(answer as UrlTree)).toBe("/search/browse");
    });
});
