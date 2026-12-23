import { TestBed } from "@angular/core/testing";
import { provideRouter, Router, UrlTree } from "@angular/router";
import Keycloak from "keycloak-js";

import {
    adminHomeGuard,
    canManageClassifications,
    canManageClassificationsGuard,
    canManageTypeAliases,
    canManageTypeAliasesGuard,
    canTuneSearchRanking,
    canTuneSearchRankingGuard,
    canUseAdmin,
    holdsAtlasRole,
    holdsInTenant,
} from "./atlas-roles";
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
        const hasResourceRole = vi.fn((role: string) => role === "atlas-classifications");
        configure({ hasResourceRole });

        expect(TestBed.runInInjectionContext(() => canManageClassifications())()).toBe(true);
        expect(TestBed.runInInjectionContext(() => holdsAtlasRole("atlas-write"))()).toBe(false);
        expect(hasResourceRole).toHaveBeenCalledWith("atlas-classifications", "atlas-server");
    });

    it("CLD-14: atlas-types alone does not let a person manage classifications", () => {
        configure({ hasResourceRole: (role: string) => role === "atlas-types" });

        expect(TestBed.runInInjectionContext(() => canManageClassifications())()).toBe(false);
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

    it("CLD-03: lets a holder of atlas-classifications through", () => {
        configure({ hasResourceRole: (role: string) => role === "atlas-classifications" });

        expect(run()).toBe(true);
    });

    it("CLD-14: sends a holder of atlas-types alone to the search page", () => {
        configure({ hasResourceRole: (role: string) => role === "atlas-types" });

        const answer = run();

        expect(answer).toBeInstanceOf(UrlTree);
        expect(TestBed.inject(Router).serializeUrl(answer as UrlTree)).toBe("/search/browse");
    });

    it("CLD-03: sends anyone else to the search page", () => {
        configure({ hasResourceRole: () => false });

        const answer = run();

        expect(answer).toBeInstanceOf(UrlTree);
        expect(TestBed.inject(Router).serializeUrl(answer as UrlTree)).toBe("/search/browse");
    });
});

describe("the type alias role (7.73, TAL-06)", () => {
    it("TAL-06: atlas-aliases alone lets a person manage type aliases and use the admin panel", () => {
        configure({ hasResourceRole: (role: string) => role === "atlas-aliases" });

        expect(TestBed.runInInjectionContext(() => canManageTypeAliases())()).toBe(true);
        expect(TestBed.runInInjectionContext(() => canUseAdmin())()).toBe(true);
    });

    it("TAL-06: with tenancy on, the tenant's /atlas-aliases group does too", () => {
        configure({ tokenParsed: token("acme", ["/atlas-read", "/atlas-aliases"]) }, TENANCY_ON);

        expect(TestBed.runInInjectionContext(() => canManageTypeAliases())()).toBe(true);
    });

    it("TAL-06: the Type aliases guard sends anyone else to the search page", () => {
        configure({ hasResourceRole: () => false });

        const answer = TestBed.runInInjectionContext(() =>
            canManageTypeAliasesGuard(
                {} as Parameters<typeof canManageTypeAliasesGuard>[0],
                {} as Parameters<typeof canManageTypeAliasesGuard>[1],
            ),
        );

        expect(answer).toBeInstanceOf(UrlTree);
        expect(TestBed.inject(Router).serializeUrl(answer as UrlTree)).toBe("/search/browse");
    });
});

describe("the search ranking gate (16.9b, RKW-01)", () => {
    it("RKW-01: atlas-admin alone lets a person tune the ranking and use the admin panel", () => {
        configure({ hasResourceRole: (role: string) => role === "atlas-admin" });

        expect(TestBed.runInInjectionContext(() => canTuneSearchRanking())()).toBe(true);
        expect(TestBed.runInInjectionContext(() => canUseAdmin())()).toBe(true);
    });

    it("RKW-01: with tenancy on, the tenant's /atlas-admin group does too", () => {
        configure({ tokenParsed: token("acme", ["/atlas-read", "/atlas-admin"]) }, TENANCY_ON);

        expect(TestBed.runInInjectionContext(() => canTuneSearchRanking())()).toBe(true);
    });

    it("RKW-01: an operator outside the operator organization does not hold it", () => {
        configure({ tokenParsed: token("acme", ["/atlas-admin"], ["atlas-operator"]) }, TENANCY_ON);

        expect(TestBed.runInInjectionContext(() => canTuneSearchRanking())()).toBe(false);
    });

    it("RKW-01: atlas-aliases alone does not let a person tune the ranking", () => {
        configure({ hasResourceRole: (role: string) => role === "atlas-aliases" });

        expect(TestBed.runInInjectionContext(() => canTuneSearchRanking())()).toBe(false);
    });

    it("RKW-01: the Search ranking guard sends anyone else to the search page", () => {
        configure({ hasResourceRole: () => false });

        const answer = TestBed.runInInjectionContext(() =>
            canTuneSearchRankingGuard(
                {} as Parameters<typeof canTuneSearchRankingGuard>[0],
                {} as Parameters<typeof canTuneSearchRankingGuard>[1],
            ),
        );

        expect(answer).toBeInstanceOf(UrlTree);
        expect(TestBed.inject(Router).serializeUrl(answer as UrlTree)).toBe("/search/browse");
    });
});

describe("adminHomeGuard (7.71, APN-03)", () => {
    const run = () =>
        TestBed.runInInjectionContext(() =>
            adminHomeGuard({} as Parameters<typeof adminHomeGuard>[0], {} as Parameters<typeof adminHomeGuard>[1]),
        );

    it("APN-03: sends a classification manager to the Classifications tab", () => {
        configure({ hasResourceRole: (role: string) => role === "atlas-classifications" });

        const answer = run();

        expect(TestBed.inject(Router).serializeUrl(answer as UrlTree)).toBe("/admin/classifications");
    });

    it("APN-03: sends an alias manager to the Type aliases tab", () => {
        configure({ hasResourceRole: (role: string) => role === "atlas-aliases" });

        const answer = run();

        expect(TestBed.inject(Router).serializeUrl(answer as UrlTree)).toBe("/admin/type-aliases");
    });

    it("RKW-01: sends a person who only tunes the ranking to the Search ranking tab", () => {
        configure({ hasResourceRole: (role: string) => role === "atlas-admin" });

        const answer = run();

        expect(TestBed.inject(Router).serializeUrl(answer as UrlTree)).toBe("/admin/search-ranking");
    });

    it("APN-03: sends anyone else to the search page", () => {
        configure({ hasResourceRole: () => false });

        const answer = run();

        expect(TestBed.inject(Router).serializeUrl(answer as UrlTree)).toBe("/search/browse");
    });
});
