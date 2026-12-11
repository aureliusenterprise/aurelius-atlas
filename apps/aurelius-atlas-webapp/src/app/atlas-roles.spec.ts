import { TestBed } from "@angular/core/testing";
import { provideRouter } from "@angular/router";
import Keycloak from "keycloak-js";

import { holdsAtlasRole, holdsInTenant } from "./atlas-roles";
import { type Tenancy, TENANCY } from "./tenancy";
import { provideFakeAppConfig } from "../testing/config";

/**
 * The role gate (EDT-09): one reading of the Atlas client roles with tenancy
 * off, and of the tenant's groups with the operator cap with tenancy on.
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

describe("holdsAtlasRole (EDT-09)", () => {
    it("EDT-09: with tenancy off, asks the configured client for the role", () => {
        const hasResourceRole = vi.fn((role: string) => role === "atlas-write");
        configure({ hasResourceRole });

        expect(TestBed.runInInjectionContext(() => holdsAtlasRole("atlas-write"))()).toBe(true);
        expect(hasResourceRole).toHaveBeenCalledWith("atlas-write", "atlas-server");
    });

    it("EDT-09: with tenancy on, reads the tenant's groups, never the client roles", () => {
        configure({ tokenParsed: token("acme", ["/atlas-read"]), hasResourceRole: () => true }, TENANCY_ON);

        expect(TestBed.runInInjectionContext(() => holdsAtlasRole("atlas-write"))()).toBe(false);
    });
});

describe("holdsInTenant (TNW-07)", () => {
    it("TNW-07: holds a role by the tenant's group of its name", () => {
        expect(holdsInTenant(TENANCY_ON, token("acme", ["/atlas-write"]), "atlas-write")).toBe(true);
        expect(holdsInTenant(TENANCY_ON, token("acme", ["/atlas-read"]), "atlas-write")).toBe(false);
    });

    it("TNW-07: an operator holds a role only in the operator organization", () => {
        expect(holdsInTenant(TENANCY_ON, token("acme", ["/atlas-write"], ["atlas-operator"]), "atlas-write")).toBe(
            false,
        );
        expect(holdsInTenant(TENANCY_ON, token("operators", ["/atlas-write"], ["atlas-operator"]), "atlas-write")).toBe(
            true,
        );
    });

    it("TNW-07: a token that names no tenant holds nothing", () => {
        expect(holdsInTenant(TENANCY_ON, {}, "atlas-write")).toBe(false);
        expect(holdsInTenant(TENANCY_ON, undefined, "atlas-write")).toBe(false);
    });
});
