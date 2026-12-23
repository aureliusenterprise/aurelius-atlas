import { Injector, runInInjectionContext } from "@angular/core";
import { ActivatedRouteSnapshot, RouterStateSnapshot, Routes, UrlSegment } from "@angular/router";
import Keycloak from "keycloak-js";

import { createEntityMatcher, lineageDrawerMatcher, routes } from "./routes";
import { NO_TENANCY, type Tenancy, TENANCY } from "./tenancy";
import { SEARCH_ROUTES } from "./search/search.routes";
import { SettingsPanel } from "./settings/settings-panel.component";

type GuardFn = (route: ActivatedRouteSnapshot, state: RouterStateSnapshot) => Promise<boolean>;

function runGuard(
    guard: GuardFn,
    state: RouterStateSnapshot,
    authenticated: boolean,
    login: ReturnType<typeof vi.fn>,
    tenancy: Tenancy = NO_TENANCY,
) {
    const injector = Injector.create({
        providers: [
            { provide: Keycloak, useValue: { authenticated, login } },
            { provide: TENANCY, useValue: tenancy },
        ],
    });

    return runInInjectionContext(injector, () => guard({} as ActivatedRouteSnapshot, state));
}

describe("routes", () => {
    it("guards every route from the app root (APC-05, DD-141)", () => {
        expect(routes).toHaveLength(1);
        expect(routes[0]).toMatchObject({ path: "" });
        expect(routes[0].canActivate).toHaveLength(1);
    });

    it("redirects the root to the Aurelius default destination /search/browse (SHL-04)", () => {
        expect(routes[0].children?.[0]).toMatchObject({ path: "", redirectTo: "search/browse", pathMatch: "full" });
    });

    it("lazy-loads the search subtree", async () => {
        const search = routes[0].children?.[1];
        expect(search?.path).toBe("search");

        const loadChildren = search?.loadChildren as unknown as () => Promise<Routes>;
        await expect(loadChildren()).resolves.toBe(SEARCH_ROUTES);
    });

    it("routes the settings panel into the drawer aux outlet (SPL-14, DD-166)", async () => {
        const settings = routes[0].children?.find((route) => route.outlet === "drawer");
        expect(settings?.path).toBe("settings");

        const loadComponent = settings?.loadComponent as unknown as () => Promise<unknown>;
        await expect(loadComponent()).resolves.toBe(SettingsPanel);
    });

    it("APN-01, APN-03, RKW-01: routes the admin panel as a primary page with URL-driven tabs, and the old path to it", async () => {
        const children = routes[0].children ?? [];
        const admin = children.find((route) => route.path === "admin" && route.outlet === undefined);
        const old = children.find((route) => route.path === "classifications" && route.outlet === undefined);

        expect(admin?.canActivate?.length).toBe(1);
        expect(admin?.children?.map((child) => child.path)).toEqual([
            "",
            "classifications",
            "type-aliases",
            "search-ranking",
        ]);
        expect(admin?.children?.[0]?.canActivate?.length).toBe(1);
        expect(old?.redirectTo).toBe("/admin/classifications");

        // RKW-01, RKW-08: the Search ranking tab has its gate and its leave guard.
        const ranking = admin?.children?.find((child) => child.path === "search-ranking");
        expect(ranking?.canActivate?.length).toBe(1);
        expect(ranking?.canDeactivate?.length).toBe(1);
        const loadRanking = ranking?.loadComponent as unknown as () => Promise<unknown>;
        const { SearchRankingTab } = await import("./admin/search-ranking-tab.component");
        await expect(loadRanking()).resolves.toBe(SearchRankingTab);

        const loadComponent = admin?.loadComponent as unknown as () => Promise<unknown>;
        const { AdminPage } = await import("./admin/admin-page.component");
        await expect(loadComponent()).resolves.toBe(AdminPage);
    });

    it("APN-05: routes the classification editor into the editor aux outlet", () => {
        const editorRoutes = routes[0].children?.filter((route) => route.outlet === "editor") ?? [];
        const create = editorRoutes.find((route) => route.path === "classification/create");
        const edit = editorRoutes.find((route) => route.path === "classification/edit/:name");

        expect(create?.data).toEqual({ editorMode: "create" });
        expect(edit?.data).toEqual({ editorMode: "edit" });
        expect(create?.canActivate?.length).toBe(1);
        expect(edit?.canActivate?.length).toBe(1);
    });

    it("TAL-10: routes the type alias editor into the editor aux outlet", () => {
        const editorRoutes = routes[0].children?.filter((route) => route.outlet === "editor") ?? [];
        const create = editorRoutes.find((route) => route.path === "type-alias/create");
        const edit = editorRoutes.find((route) => route.path === "type-alias/edit/:guid");

        expect(create?.data).toEqual({ editorMode: "create" });
        expect(edit?.data).toEqual({ editorMode: "edit" });
        expect(create?.canActivate?.length).toBe(1);
        expect(edit?.canActivate?.length).toBe(1);
    });

    it("routes the alerts panel into the drawer aux outlet (ALR-01)", async () => {
        // The one named outlet carries both drawers (ALR-01): the bell
        // navigates to `(drawer:alerts)`, and the outlet swaps the panels.
        const alerts = routes[0].children?.find((route) => route.path === "alerts");
        expect(alerts?.outlet).toBe("drawer");

        const loadComponent = alerts?.loadComponent as unknown as () => Promise<unknown>;
        const { AlertsPanel } = await import("./alerts/alerts-panel.component");
        await expect(loadComponent()).resolves.toBe(AlertsPanel);
    });

    it("matches the bare create segment and takes no type (EDT-04, DD-355)", () => {
        const match = createEntityMatcher([new UrlSegment("create", {})]);

        expect(match?.consumed.map((segment) => segment.path)).toEqual(["create"]);
        expect(match?.posParams).toBeUndefined();
    });

    it("matches the create segment with a type and carries it as :type (EDT-04, DD-330, DD-355)", () => {
        const match = createEntityMatcher([new UrlSegment("create", {}), new UrlSegment("DataSet", {})]);

        expect(match?.consumed.map((segment) => segment.path)).toEqual(["create", "DataSet"]);
        expect(match?.posParams?.["type"]?.path).toBe("DataSet");
    });

    it("leaves any other first segment to the rest of the table (DD-355)", () => {
        expect(createEntityMatcher([new UrlSegment("settings", {})])).toBeNull();
        expect(createEntityMatcher([new UrlSegment("created", {})])).toBeNull();
        expect(createEntityMatcher([])).toBeNull();
    });

    it("serves both create URLs from one config, so the editor is not rebuilt on the first pick (DD-355)", () => {
        // The router reuses a component only when both navigations land on
        // the same config, so two entries (`create`, `create/:type`) made the
        // first type pick destroy and re-create the editor — and the drawer
        // replayed its slide-in. One matcher config keeps it alive; only the
        // `:type` parameter changes.
        const editorRoutes = routes[0].children?.filter((route) => route.outlet === "editor") ?? [];
        const createRoutes = editorRoutes.filter((route) => route.matcher === createEntityMatcher);

        expect(createRoutes).toHaveLength(1);
        expect(createRoutes[0]?.data).toEqual({ editorMode: "create" });
        expect(createRoutes[0]?.path).toBeUndefined();
        // The matcher config must not be the edit one, whose mode differs.
        expect(editorRoutes.find((route) => route.path === "edit/:guid")?.data).toEqual({ editorMode: "edit" });
    });

    it("matches the bare lineage segment (DD-415)", () => {
        const match = lineageDrawerMatcher([new UrlSegment("lineage", {})]);

        expect(match?.consumed.map((segment) => segment.path)).toEqual(["lineage"]);
        expect(match?.posParams).toBeUndefined();
    });

    it("matches a lineage tab and carries it as :tab (DD-415)", () => {
        const match = lineageDrawerMatcher([new UrlSegment("lineage", {}), new UrlSegment("view", {})]);

        expect(match?.consumed.map((segment) => segment.path)).toEqual(["lineage", "view"]);
        expect(match?.posParams?.["tab"]?.path).toBe("view");
    });

    it("matches a lineage selection and carries the concept as :concept (DD-415)", () => {
        const match = lineageDrawerMatcher([
            new UrlSegment("lineage", {}),
            new UrlSegment("selection", {}),
            new UrlSegment("00000000-0000-4000-8000-000000000002", {}),
        ]);

        expect(match?.consumed.map((segment) => segment.path)).toEqual([
            "lineage",
            "selection",
            "00000000-0000-4000-8000-000000000002",
        ]);
        expect(match?.posParams?.["tab"]?.path).toBe("selection");
        expect(match?.posParams?.["concept"]?.path).toBe("00000000-0000-4000-8000-000000000002");
    });

    it("leaves an unknown lineage second segment as the bare route (DD-415)", () => {
        // Not a tab name: consume only `lineage` so the panel opens on its
        // default tab rather than matching nothing. Another first segment —
        // or none — goes to the rest of the table.
        expect(
            lineageDrawerMatcher([new UrlSegment("lineage", {}), new UrlSegment("bogus", {})])?.consumed.map(
                (segment) => segment.path,
            ),
        ).toEqual(["lineage"]);
        expect(lineageDrawerMatcher([new UrlSegment("settings", {})])).toBeNull();
        expect(lineageDrawerMatcher([])).toBeNull();
    });

    it("serves every lineage URL from one drawer config (DD-415, DD-355 posture)", async () => {
        // One matcher config for all three shapes keeps the panel alive
        // across tab and concept changes — no rebuilt drawer, no replayed
        // slide-in (the create editor's lesson, DD-355).
        const drawerRoutes = routes[0].children?.filter((route) => route.outlet === "drawer") ?? [];
        const lineageRoutes = drawerRoutes.filter((route) => route.matcher === lineageDrawerMatcher);

        expect(lineageRoutes).toHaveLength(1);
        expect(lineageRoutes[0]?.path).toBeUndefined();

        const loadComponent = lineageRoutes[0]?.loadComponent as unknown as () => Promise<unknown>;
        const { LineageModelBrowser } = await import("./lineage/model-browser.component");
        await expect(loadComponent()).resolves.toBe(LineageModelBrowser);
    });

    it("routes the details skeleton at search/details/:guid (DET-01)", async () => {
        // The Aurelius `details` module's `:id` child (DET-01): the deep
        // link is the screen's whole state until the 2.3 wiring increment
        // feeds it (DD-186). Since 7.4a it is a child of the search layout
        // (DD-218), so the hero stays mounted across search screens.
        const layout = SEARCH_ROUTES[0];
        const details = layout.children?.find((route) => route.path === "details/:guid");
        expect(details).toBeDefined();

        const loadComponent = details?.loadComponent as unknown as () => Promise<unknown>;
        const { Details } = await import("./search/details/details.component");
        await expect(loadComponent()).resolves.toBe(Details);
    });

    it("routes the results screen at search/results under the layout (SRH-02, DD-218)", async () => {
        // The layout wraps the screens so its hero — the design's search
        // bar (DD-145 superseded) — and its SearchStore (SRH-02)
        // span browse, results, and details.
        const layout = SEARCH_ROUTES[0];
        expect(layout.path).toBe("");
        expect(layout.loadComponent).toBeDefined();
        const results = layout.children?.find((route) => route.path === "results");
        expect(results).toBeDefined();

        const loadComponent = results?.loadComponent as unknown as () => Promise<unknown>;
        const { Results } = await import("./search/results/results.component");
        await expect(loadComponent()).resolves.toBe(Results);
    });

    it("redirects unknown paths to the default destination, as the Aurelius '**' fallback (SHL-05, DD-132)", () => {
        expect(routes[0].children?.at(-1)).toMatchObject({
            path: "**",
            redirectTo: "search/browse",
            pathMatch: "full",
        });
    });

    it.each(["/", "/en-US/", "/nl-NL/"])(
        "sends an unauthenticated visit to sign-in, returning to %s's route (APC-05)",
        async (baseHref) => {
            const baseUri = vi
                .spyOn(document, "baseURI", "get")
                .mockReturnValue(`${globalThis.location.origin}${baseHref}`);
            const guard = routes[0].canActivate?.[0] as GuardFn;

            const login = vi.fn().mockResolvedValue(undefined);
            const state = { url: "/search/browse" } as RouterStateSnapshot;

            const result = await runGuard(guard, state, false, login);

            expect(result).toBe(false);
            expect(login).toHaveBeenCalledWith({
                redirectUri: `${globalThis.location.origin}${baseHref}search/browse`,
            });
            baseUri.mockRestore();
        },
    );

    it("lets an authenticated visit through without a login round-trip (APC-05)", async () => {
        const guard = routes[0].canActivate?.[0] as GuardFn;

        const login = vi.fn().mockResolvedValue(undefined);
        const state = { url: "/search/browse" } as RouterStateSnapshot;

        const result = await runGuard(guard, state, true, login);

        expect(result).toBe(true);
        expect(login).not.toHaveBeenCalled();
    });

    it("strips the auth-response fragment from the re-login redirect_uri (APC-05)", async () => {
        // Keycloak answers with the code in the URL fragment; when init cannot
        // consume it (a tracking-preventing browser blocks keycloak-js's
        // 3rd-party-cookies check), the guard re-fires — and the exact-registered
        // redirect_uri must not carry the fragment, which Keycloak answers 400.
        const guard = routes[0].canActivate?.[0] as GuardFn;

        const login = vi.fn().mockResolvedValue(undefined);
        const state = { url: "/search/browse#state=abc&session_state=xyz&code=123" } as RouterStateSnapshot;

        const result = await runGuard(guard, state, false, login);

        expect(result).toBe(false);
        expect(login).toHaveBeenCalledWith({
            redirectUri: `${globalThis.location.origin}/search/browse`,
        });
    });

    it("asks the sign-in for the organization scope with tenancy on (TNW-04, DD-582)", async () => {
        const guard = routes[0].canActivate?.[0] as GuardFn;
        const login = vi.fn().mockResolvedValue(undefined);
        const tenancy: Tenancy = { enabled: true, operatorOrganization: "operators", operatorRole: "atlas-operator" };

        await runGuard(guard, { url: "/search/browse" } as RouterStateSnapshot, false, login, tenancy);

        expect(login).toHaveBeenCalledWith({
            redirectUri: `${globalThis.location.origin}/search/browse`,
            scope: "openid organization",
        });
    });

    it("keeps query parameters on the re-login redirect_uri (APC-05)", async () => {
        const guard = routes[0].canActivate?.[0] as GuardFn;

        const login = vi.fn().mockResolvedValue(undefined);
        const state = { url: "/search/browse?q=gene%20expression" } as RouterStateSnapshot;

        await runGuard(guard, state, false, login);

        expect(login).toHaveBeenCalledWith({
            redirectUri: `${globalThis.location.origin}/search/browse?q=gene%20expression`,
        });
    });

    it("registers one root authentication guard (DD-141)", () => {
        expect(routes[0].canActivate).toHaveLength(1);
        expect(typeof routes[0].canActivate?.[0]).toBe("function");
    });
});

describe("SEARCH_ROUTES", () => {
    it("wraps the screens in the layout, whose empty path redirects to browse (SRH-01, DD-218)", () => {
        const layout = SEARCH_ROUTES[0];
        expect(layout.path).toBe("");
        expect(layout.children?.[0]).toMatchObject({ path: "", redirectTo: "browse", pathMatch: "full" });
    });

    it("lazy-loads the search layout (SRH-01, DD-218)", async () => {
        const layout = SEARCH_ROUTES[0];

        const loadComponent = layout.loadComponent as unknown as () => Promise<unknown>;
        const { SearchLayout } = await import("./search/search-layout.component");
        await expect(loadComponent()).resolves.toBe(SearchLayout);
    });

    it("lazy-loads the browse placeholder", async () => {
        const browse = SEARCH_ROUTES[0].children?.find((route) => route.path === "browse");
        expect(browse).toBeDefined();

        const loadComponent = browse?.loadComponent as unknown as () => Promise<unknown>;
        await expect(loadComponent()).resolves.toBeTruthy();
    });
});
