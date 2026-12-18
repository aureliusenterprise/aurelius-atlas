import { Component } from "@angular/core";
import { TestBed } from "@angular/core/testing";
import { provideRouter, Router, type Routes } from "@angular/router";
import { FontAwesomeModule } from "@fortawesome/angular-fontawesome";
import Keycloak from "keycloak-js";
import { EntityViewCache } from "aurelius-atlas-data-access";

import { AlertsStore } from "../alerts/alerts.store";
import { type AppConfig } from "../config";
import { resetSignInLockForTests } from "../keycloak-login";
import { APP_CONFIG } from "../tokens";
import { ShellHeader } from "./header.component";
import { TENANCY } from "../tenancy";
import { DashboardsService } from "./dashboards.service";
import { Session } from "./session.service";

import { fakeAppConfig } from "../../testing/config";
import { normalize } from "../../testing/dom";
import { view } from "../../testing/view-fixtures";

/** The deployed config (SHL-10) on the realm the account link is pinned to. */
const config = fakeAppConfig({
    keycloak: { clientId: "aurelius", realm: "atlas", url: "https://keycloak.example/" },
});

// The docs site's root plus the deployment's version folder (SHC-03, DD-886):
// a config without `docsRef` opens the trunk, one with it opens that tag.
const DOCS_ROOT = "https://aureliusenterprise.github.io/aurelius-atlas/";
const DOC_HREF = `${DOCS_ROOT}main/`;

// The drawer route's placeholder (SPL-14's shape): the router rejects a
// componentless named-outlet route, and the header's template has no
// drawer outlet, so this component is never rendered.
@Component({ selector: "aurelius-atlas-webapp-lib-drawer-panel", template: "" })
class DrawerPanelPlaceholder {}

function setup(
    identity = "aurelius-writer",
    routes: Routes = [],
    configOverrides: Partial<AppConfig> = {},
    roles: readonly string[] = [],
) {
    const logout = vi.fn();

    // jsdom ships no matchMedia (the reduced-motion probe, ALR-02a).
    window.matchMedia = vi.fn().mockReturnValue({ matches: false });

    TestBed.configureTestingModule({
        imports: [FontAwesomeModule, ShellHeader],
        providers: [
            provideRouter(routes),
            { provide: APP_CONFIG, useValue: fakeAppConfig({ ...config, ...configOverrides }) },
            { provide: Keycloak, useValue: { logout, hasResourceRole: (role: string) => roles.includes(role) } },
            { provide: Session, useValue: { identity: () => identity } },
        ],
    });

    return { logout };
}

/** The rendered header, with change detection run. */
function render() {
    const fixture = TestBed.createComponent(ShellHeader);
    fixture.detectChanges();

    return fixture.nativeElement as HTMLElement;
}

// The tenant switch signs in through `signInOnce`, whose lock is module state
// for the page load (DD-1028). The runner shares one module registry across
// every spec file on a worker, so a sign-in left in flight by an earlier test
// would strand a later click on a lock it never took. Each test starts from an
// unlocked page.
beforeEach(() => {
    resetSignInLockForTests();
});

/** The Admin menu's button, or null when the header shows none (ADN-01, ADN-02). */
function adminButton(compiled: HTMLElement): HTMLButtonElement | null {
    return compiled.querySelector<HTMLButtonElement>(".aurelius-admin-menu > button.aurelius-admin-trigger");
}

describe("ShellHeader", () => {
    beforeEach(() => {
        setup();
    });

    it("creates", () => {
        expect(TestBed.createComponent(ShellHeader).componentInstance).toBeTruthy();
    });

    it("brands the navbar with the Aurelius logo (SHM-02)", () => {
        // The brand is the legacy navbar logo (DD-148): the Aurelius Atlas
        // mark, linking home, sized by the ui-lib's .logo rule. The app
        // name remains the accessible alt (SHC-02, superseded here).
        const brand = render().querySelector<HTMLAnchorElement>(".navbar-brand a.navbar-item");
        const img = brand?.querySelector("img");

        // RouterLink is live in the ui-lib Header: the directive owns the
        // anchor and serialises the home target into its href.
        expect(brand?.getAttribute("href")).toBe("/");
        expect(img?.getAttribute("src")).toBe("assets/aurelius-atlas-logo.png");
        expect(img?.getAttribute("alt")).toBe(config.appName);
        expect(img?.getAttribute("class")).toBe("logo");
    });

    it("carries the Documentation link with the Aurelius docs target (SHC-03)", () => {
        const link = render().querySelector<HTMLAnchorElement>('a[target="_blank"]');

        expect(link?.getAttribute("rel")).toBe("noopener noreferrer");
        // No `docsRef` in the config: the trunk's docs folder (DD-886).
        expect(link?.getAttribute("href")).toBe(DOC_HREF);
        // The i18n bridge key renders its English leaf (SHC-07).
        expect(normalize(link?.textContent)).toBe("Documentation");
    });

    it("opens the versioned docs when the config names a docsRef folder (SHC-03, DD-886)", () => {
        setup("aurelius-writer", [], { docsRef: "v0.1.0-rc.11" });
        const link = render().querySelector<HTMLAnchorElement>('a[target="_blank"]');

        expect(link?.getAttribute("href")).toBe(`${DOCS_ROOT}v0.1.0-rc.11/`);
    });

    it("opens a docs site on another host when the config names a URL (SHC-03, DD-886)", () => {
        // The dev and e2e configs name the local docs server, which the
        // published site's root cannot reach.
        setup("aurelius-writer", [], { docsRef: "http://localhost:8000/" });
        const link = render().querySelector<HTMLAnchorElement>('a[target="_blank"]');

        expect(link?.getAttribute("href")).toBe("http://localhost:8000/");
    });

    it("sits the gear and the bell in the always-visible utility group", () => {
        // The brand lib right-aligns `.aurelius-navbar-utility` inside the
        // brand bar, so the two drawer controls stay put at every width
        // instead of collapsing into the burger menu. The class and its
        // home are the contract with that lib, so they are pinned here.
        const compiled = render();
        const utility = compiled.querySelector(".navbar-brand > .aurelius-navbar-utility");

        expect(utility).toBeTruthy();
        for (const label of ["Settings", "Alerts"]) {
            expect(utility?.querySelector(`a.navbar-item[aria-label="${label}"]`)).toBeTruthy();
        }
        // Out of the collapsible menu, and ahead of the Documentation link.
        expect(compiled.querySelector("nav.navbar-menu .aurelius-navbar-utility")).toBeNull();
        expect(compiled.querySelector('[navbar-end] a.navbar-item[aria-label="Settings"]')).toBeNull();
    });

    it("opens the settings panel from the gear (SPL-01, SPL-14, DD-166)", () => {
        // The gear replaces the language dropdown and opens the panel by
        // navigating the `drawer` aux outlet — the panel is a routed
        // component, no longer the header's child (SPL-14).
        const compiled = render();
        const gear = compiled.querySelector<HTMLAnchorElement>('a.navbar-item[aria-label="Settings"]');

        expect(gear).toBeTruthy();
        // RouterLink serialises the aux-outlet target into the href.
        expect(gear?.getAttribute("href")).toBe("/(drawer:settings)");
        expect(compiled.querySelector("aurelius-atlas-webapp-settings-panel")).toBeNull();
        // On the plain URL the gear is not lit.
        expect(gear?.classList.contains("is-active")).toBe(false);
    });

    it("the gear and the bell keep the URL's query, the search behind the drawer (SBX-04)", async () => {
        const fixture = TestBed.createComponent(ShellHeader);
        await TestBed.inject(Router).navigateByUrl("/?query=employee");
        fixture.detectChanges();
        const compiled = fixture.nativeElement as HTMLElement;
        const href = (label: string) =>
            compiled.querySelector(`a.navbar-item[aria-label="${label}"]`)?.getAttribute("href");

        expect(href("Settings")).toBe("/(drawer:settings)?query=employee");
        expect(href("Alerts")).toBe("/(drawer:alerts)?query=employee");
    });

    it("lights the gear while the drawer route is open (SPL-01, DD-167)", async () => {
        // RouterLinkActive keys `is-active` off the drawer segment: with
        // the settings outlet in the URL, the gear carries Bulma's
        // active-navbar-item styling. The drawer route is the app's real
        // shape; the header's template has no drawer outlet, so the
        // component is never rendered. Navigating after the fixture
        // exists is what the directive listens for (NavigationEnd).
        setup("aurelius-writer", [{ path: "settings", outlet: "drawer", component: DrawerPanelPlaceholder }]);
        const fixture = TestBed.createComponent(ShellHeader);
        fixture.detectChanges();
        await TestBed.inject(Router).navigate([{ outlets: { drawer: ["settings"] } }]);
        fixture.detectChanges();
        const compiled = fixture.nativeElement as HTMLElement;
        const gear = compiled.querySelector<HTMLAnchorElement>('a.navbar-item[aria-label="Settings"]');

        expect(gear?.getAttribute("routerlinkactive")).toBe("is-active");
        expect(gear?.classList.contains("is-active")).toBe(true);
    });

    it("no longer carries the language dropdown (SPL-01, SPL-06)", () => {
        // The language control moved into the panel; the navbar's right side
        // is Documentation and the account dropdown, with the gear and the
        // bell in the utility group to their left.
        const compiled = render();

        expect(compiled.querySelector("[hreflang]")).toBeNull();
        expect(normalize(compiled.textContent)).not.toContain("Your language is");
    });

    it("opens the alerts drawer from the bell (ALR-01)", () => {
        // The bell is the gear's pattern for the second drawer (ALR-01):
        // a routerLink into the one `drawer` outlet, lit while open.
        const compiled = render();
        const bell = compiled.querySelector<HTMLAnchorElement>('a.navbar-item[aria-label="Alerts"]');

        expect(bell).toBeTruthy();
        expect(bell?.getAttribute("href")).toBe("/(drawer:alerts)");
        expect(bell?.classList.contains("is-active")).toBe(false);
    });

    it("lights the bell while the alerts route is open (ALR-01)", async () => {
        setup("aurelius-writer", [{ path: "alerts", outlet: "drawer", component: DrawerPanelPlaceholder }]);
        const fixture = TestBed.createComponent(ShellHeader);
        fixture.detectChanges();
        await TestBed.inject(Router).navigate([{ outlets: { drawer: ["alerts"] } }]);
        fixture.detectChanges();
        const compiled = fixture.nativeElement as HTMLElement;
        const bell = compiled.querySelector<HTMLAnchorElement>('a.navbar-item[aria-label="Alerts"]');

        expect(bell?.classList.contains("is-active")).toBe(true);
    });

    it("carries the unread severity badge (ALR-02, ALR-12)", () => {
        setup();
        const fixture = TestBed.createComponent(ShellHeader);
        fixture.detectChanges();
        const compiled = fixture.nativeElement as HTMLElement;
        const alerts = TestBed.inject(AlertsStore);

        // Presence, not a count: no dot on an empty store.
        expect(compiled.querySelector(".aurelius-badge-dot")).toBeNull();

        alerts.add({ severity: "warning", message: "slow", source: "app" });
        fixture.detectChanges();

        expect(compiled.querySelector(".aurelius-badge-dot")?.classList.contains("is-warning")).toBe(true);

        // The dot answers what has not been seen (ALR-12): opening the
        // drawer reads the feed, the dot goes with it.
        alerts.markAllRead();
        fixture.detectChanges();
        expect(compiled.querySelector(".aurelius-badge-dot")).toBeNull();

        // The colour rides the highest UNREAD severity, not the store's
        // top: a read error no longer out-colours a new warning.
        alerts.add({ severity: "error", message: "boom", source: "app" });
        alerts.markAllRead();
        alerts.add({ severity: "warning", message: "slow again", source: "app" });
        fixture.detectChanges();

        expect(compiled.querySelector(".aurelius-badge-dot")?.classList.contains("is-warning")).toBe(true);
    });

    it("rings the bell on a new alert group, once per burst (ALR-02a)", () => {
        setup();
        const fixture = TestBed.createComponent(ShellHeader);
        fixture.detectChanges();
        const alerts = TestBed.inject(AlertsStore);
        const icon = (fixture.nativeElement as HTMLElement).querySelector(".aurelius-bell-icon") as HTMLElement;
        const animate = vi.fn();
        icon.animate = animate;

        alerts.add({ severity: "error", message: "boom", source: "app" });
        TestBed.flushEffects();
        expect(animate).toHaveBeenCalledTimes(1);

        // A merge into the burst (ALR-03) is not a new group: no second ring.
        alerts.add({ severity: "error", message: "boom", source: "app" });
        TestBed.flushEffects();
        expect(animate).toHaveBeenCalledTimes(1);
    });

    it("skips the ring under reduced motion (ALR-02a)", () => {
        setup();
        vi.spyOn(window, "matchMedia").mockReturnValue({ matches: true } as MediaQueryList);
        const fixture = TestBed.createComponent(ShellHeader);
        fixture.detectChanges();
        const icon = (fixture.nativeElement as HTMLElement).querySelector(".aurelius-bell-icon") as HTMLElement;
        const animate = vi.fn();
        icon.animate = animate;

        TestBed.inject(AlertsStore).add({ severity: "error", message: "boom", source: "app" });
        TestBed.flushEffects();

        expect(animate).not.toHaveBeenCalled();
    });

    it("greets the signed-in identity in the account dropdown (SHC-05)", () => {
        // The account dropdown is the last navbar-link: language comes first.
        const links = [...render().querySelectorAll<HTMLElement>("a.navbar-link")];
        const link = links.at(-1);
        const welcome = normalize(link?.textContent);

        // "Logged in as" is the shell.header.welcome bridge leaf (SHC-07).
        expect(welcome).toBe("Logged in as aurelius-writer");

        // The legacy renders the name bold (SHC-05): the port keeps its
        // shape — one inline run, the identity in a <strong>. The run must
        // stay one child of the anchor: `.navbar-link` is `display: flex`
        // with `gap: 0.75rem` above the burger breakpoint, which widens the
        // word space between two separate children (measured 12px against a
        // 4px space).
        const name = link?.querySelector("strong");

        expect(name?.textContent).toBe("aurelius-writer");
        expect(name?.parentElement?.parentElement).toBe(link ?? undefined);
    });

    it("links Account-security to the Keycloak account console (SHC-05)", () => {
        const security = [...render().querySelectorAll<HTMLAnchorElement>("a.navbar-item")].find((item) =>
            item.getAttribute("href")?.includes("/account"),
        );

        expect(security?.getAttribute("href")).toBe("https://keycloak.example/realms/atlas/account");
        // The shell.header.security bridge leaf (SHC-07).
        expect(normalize(security?.textContent)).toBe("Account security");
    });

    it("keeps the path of a Keycloak URL in the Account-security link (SHC-05)", () => {
        setup();
        // The standalone stack's Keycloak sits below /auth, without a trailing slash.
        TestBed.overrideProvider(APP_CONFIG, {
            useValue: { ...config, keycloak: { ...config.keycloak, url: "https://localhost:9000/auth" } },
        });
        const security = [...render().querySelectorAll<HTMLAnchorElement>("a.navbar-item")].find((item) =>
            item.getAttribute("href")?.includes("/account"),
        );

        expect(security?.getAttribute("href")).toBe("https://localhost:9000/auth/realms/atlas/account");
    });

    it("ends the Keycloak session on Logout (SHC-05)", () => {
        const { logout } = setup();
        const compiled = render();
        // Logout is a native <button> (SHC-05, DD-428): keyboard works
        // without handlers, so none are asserted here.
        const button = [...compiled.querySelectorAll<HTMLButtonElement>("button.navbar-item")].find((item) =>
            item.textContent?.includes("Logout"),
        );

        expect(button?.getAttribute("type")).toBe("button");

        button?.click();

        expect(logout).toHaveBeenCalledOnce();
    });

    it("empties the in-memory stores before Logout leaves the page (CCH-04)", () => {
        // The real sign-out list (DD-918): the header's click must reach it, or
        // the next signed-in person reads the previous one's cached view. The
        // beforeEach already configured the module, so inject directly.
        const views = TestBed.inject(EntityViewCache);
        views.remember(view({ guid: "e-1" }));

        const compiled = render();
        const button = [...compiled.querySelectorAll<HTMLButtonElement>("button.navbar-item")].find((item) =>
            item.textContent?.includes("Logout"),
        );
        button?.click();

        expect(views.get("e-1")).toBeUndefined();
    });

    it("ends the session fire-and-forget even when logout rejects (SHC-05)", async () => {
        // logout() is `void keycloak.logout()`: the navigation starts
        // immediately, so the component attaches no catch and awaits
        // nothing — a rejection is not the click's problem. In a browser the
        // rejection lands on the global error path (window's
        // unhandledrejection → the app's AureliusTraceErrorHandler, which
        // records it). The click's contract: called once, throws never. The
        // mock consumes its own rejection (catch attached at construction)
        // so the runner does not report the component's deliberate
        // fire-and-forget as an unhandled rejection.
        setup();
        const keycloak = TestBed.inject(Keycloak) as unknown as { logout: ReturnType<typeof vi.fn> };
        keycloak.logout.mockImplementation(() => {
            const rejection = Promise.reject(new Error("Keycloak service unreachable"));
            rejection.catch(() => undefined);
            return rejection;
        });

        const compiled = render();
        const button = [...compiled.querySelectorAll<HTMLButtonElement>("button.navbar-item")].find((item) =>
            item.textContent?.includes("Logout"),
        );

        expect(() => button?.click()).not.toThrow();
        expect(keycloak.logout).toHaveBeenCalledOnce();
        await new Promise((resolve) => setTimeout(resolve, 10));
    });
});

describe("ShellHeader with tenancy on (TNW-06, DD-635)", () => {
    function setupTenancy(tenant: string | undefined, dashboards?: string, groups: readonly string[] = []) {
        const login = vi.fn().mockResolvedValue(undefined);
        window.matchMedia = vi.fn().mockReturnValue({ matches: false });
        TestBed.configureTestingModule({
            imports: [FontAwesomeModule, ShellHeader],
            providers: [
                provideRouter([]),
                { provide: APP_CONFIG, useValue: config },
                {
                    provide: Keycloak,
                    useValue: {
                        logout: vi.fn(),
                        login,
                        tokenParsed: tenant === undefined ? {} : { organization: { [tenant]: { groups } } },
                        hasResourceRole: () => true,
                    },
                },
                { provide: Session, useValue: { identity: () => "ann", tenant: () => tenant } },
                { provide: DashboardsService, useValue: { url: () => dashboards } },
                {
                    provide: TENANCY,
                    useValue: { enabled: true, operatorOrganization: "operators", operatorRole: "atlas-operator" },
                },
            ],
        });
        return { login };
    }

    function switchTenantButton(compiled: HTMLElement): HTMLButtonElement | undefined {
        return [...compiled.querySelectorAll<HTMLButtonElement>("button.navbar-item")].find((item) =>
            item.textContent?.includes("Switch tenant"),
        );
    }

    it("shows the tenant, and switching signs in again for the organization scope, back to the page", () => {
        const { login } = setupTenancy("acme");
        const compiled = render();

        expect(normalize(compiled.querySelector(".navbar-dropdown")?.textContent)).toContain("Tenant: acme");

        switchTenantButton(compiled)?.click();

        expect(login).toHaveBeenCalledWith({ redirectUri: globalThis.location.href, scope: "openid organization" });
    });

    it("starts one sign-in for two clicks while the first is in flight (DD-1028)", async () => {
        // The lock is module state for the page load (DD-1028): a second click
        // while the first navigation is in flight joins it rather than starting
        // a second document request.
        const { login } = setupTenancy("acme");
        let settle!: () => void;
        login.mockImplementation(
            () =>
                new Promise<void>((resolve) => {
                    settle = resolve;
                }),
        );
        const button = switchTenantButton(render());

        button?.click();
        button?.click();

        expect(login).toHaveBeenCalledTimes(1);
        expect(login).toHaveBeenCalledWith({ redirectUri: globalThis.location.href, scope: "openid organization" });

        // Let the pending sign-in settle so the module-level lock is released
        // for the next test (the keycloak-login spec resets the module instead).
        settle();
        await Promise.resolve();
    });

    it("shows no tenant when the token names none, and still offers the switch", () => {
        setupTenancy(undefined);
        const text = normalize(render().querySelector(".navbar-dropdown")?.textContent);

        expect(text).not.toContain("Tenant:");
        expect(text).toContain("Switch tenant");
    });

    describe("the Admin menu with tenancy on (ADN-02, CLD-03)", () => {
        const URL = "https://atlas.example/grafana/d/tenant-catalogue?orgId=7";

        it("ADN-02: with the tenant's /atlas-classifications group, shows the Admin button", () => {
            setupTenancy("acme", URL, ["/atlas-read", "/atlas-classifications"]);

            expect(adminButton(render())).not.toBeNull();
        });

        it("ADN-02: with neither the /atlas-classifications nor the /atlas-types group, shows no Admin button, whatever the client roles say", () => {
            setupTenancy("acme", URL, ["/atlas-read", "/atlas-write", "/atlas-admin"]);

            expect(adminButton(render())).toBeNull();
        });

        it("ADN-03: the account menu no longer offers Classifications; Dashboards follows Switch tenant", () => {
            setupTenancy("acme", URL, ["/atlas-read", "/atlas-types"]);
            const compiled = render();
            const account = compiled.querySelector(".navbar-dropdown");

            expect(account?.textContent).not.toContain("Classifications");
            const dashboards = [...(account?.querySelectorAll("a.navbar-item") ?? [])].find((item) =>
                item.textContent?.includes("Dashboards"),
            );
            expect(dashboards?.previousElementSibling?.textContent).toContain("Switch tenant");
        });
    });

    describe("the dashboards item (TDL-08, TDL-09, TDL-10)", () => {
        const URL = "https://atlas.example/grafana/d/tenant-catalogue?orgId=7";

        function dashboardsLink(compiled: HTMLElement): HTMLAnchorElement | undefined {
            return [...compiled.querySelectorAll<HTMLAnchorElement>(".navbar-dropdown a.navbar-item")].find((item) =>
                item.textContent?.includes("Dashboards"),
            );
        }

        it("TDL-08: with a link, shows Dashboards right under Switch tenant, opening it in a new tab", () => {
            setupTenancy("acme", URL);
            const compiled = render();
            const link = dashboardsLink(compiled);

            expect(link?.getAttribute("href")).toBe(URL);
            expect(link?.getAttribute("target")).toBe("_blank");
            expect(link?.getAttribute("rel")).toBe("noopener noreferrer");
            expect(link?.previousElementSibling?.textContent).toContain("Switch tenant");
        });

        it("TDL-09: without a link, shows no Dashboards item", () => {
            setupTenancy("acme", undefined);

            expect(dashboardsLink(render())).toBeUndefined();
        });

        it("TDL-10: the item's label is the dictionary's shell.header.dashboards", () => {
            setupTenancy("acme", URL);

            expect(normalize(dashboardsLink(render())?.textContent)).toBe("Dashboards");
        });
    });
});

describe("the Admin menu (ADN-01..ADN-05, DD-1030)", () => {
    const ROUTES: Routes = [{ path: "classifications", outlet: "admin", component: DrawerPanelPlaceholder }];

    function open(compiled: HTMLElement, fixture: { detectChanges(): void }): HTMLButtonElement {
        const button = adminButton(compiled) as HTMLButtonElement;
        button.click();
        fixture.detectChanges();

        return button;
    }

    function renderFixture() {
        const fixture = TestBed.createComponent(ShellHeader);
        fixture.detectChanges();

        return { fixture, compiled: fixture.nativeElement as HTMLElement };
    }

    it("ADN-01: the Admin button sits in the utility group, directly left of the settings gear", () => {
        setup("ann", [], {}, ["atlas-types"]);
        const compiled = render();
        const menu = compiled.querySelector(".aurelius-navbar-utility > .aurelius-admin-menu");
        const gear = compiled.querySelector('.aurelius-navbar-utility > a[aria-label="Settings"]');

        expect(menu).not.toBeNull();
        expect(menu?.nextElementSibling).toBe(gear);
        expect(normalize(adminButton(compiled)?.textContent)).toBe("Admin");
    });

    it("ADN-02: with atlas-classifications or atlas-types, the button shows; with neither, it is not in the page", () => {
        setup("ann", [], {}, ["atlas-classifications"]);
        expect(adminButton(render())).not.toBeNull();

        TestBed.resetTestingModule();
        setup("ann", [], {}, ["atlas-write"]);
        const compiled = render();
        expect(adminButton(compiled)).toBeNull();
        expect(compiled.querySelector(".aurelius-admin-menu")).toBeNull();
    });

    it("ADN-03: the open menu holds Classifications, a link into the admin outlet; the account menu does not", () => {
        setup("ann", [], {}, ["atlas-types"]);
        const { fixture, compiled } = renderFixture();
        open(compiled, fixture);
        const link = compiled.querySelector<HTMLAnchorElement>("#aurelius-admin-panel a.dropdown-item");

        expect(normalize(link?.textContent)).toBe("Classifications");
        expect(link?.getAttribute("href")).toBe("/(admin:classifications)");
        expect(compiled.querySelector(".navbar-dropdown")?.textContent).not.toContain("Classifications");
        expect(compiled.querySelector(".navbar-dropdown")?.firstElementChild?.textContent).toContain(
            "Account security",
        );
    });

    it("ADN-04: the button opens and closes the panel and marks aria-expanded", () => {
        setup("ann", [], {}, ["atlas-types"]);
        const { fixture, compiled } = renderFixture();
        const menu = compiled.querySelector(".aurelius-admin-menu");
        const button = adminButton(compiled) as HTMLButtonElement;

        expect(menu?.classList.contains("is-active")).toBe(false);
        expect(button.getAttribute("aria-expanded")).toBe("false");
        expect(button.getAttribute("aria-controls")).toBe("aurelius-admin-panel");

        open(compiled, fixture);
        expect(menu?.classList.contains("is-active")).toBe(true);
        expect(button.getAttribute("aria-expanded")).toBe("true");

        button.click();
        fixture.detectChanges();
        expect(menu?.classList.contains("is-active")).toBe(false);
    });

    it("ADN-04: a click outside closes the panel; a click inside does not", () => {
        setup("ann", [], {}, ["atlas-types"]);
        const { fixture, compiled } = renderFixture();
        document.body.appendChild(compiled);
        open(compiled, fixture);
        const menu = compiled.querySelector(".aurelius-admin-menu");

        compiled.querySelector<HTMLElement>(".dropdown-content")?.click();
        fixture.detectChanges();
        expect(menu?.classList.contains("is-active")).toBe(true);

        document.body.click();
        fixture.detectChanges();
        expect(menu?.classList.contains("is-active")).toBe(false);
        compiled.remove();
    });

    it("ADN-04: Escape closes the panel and returns focus to the button", () => {
        setup("ann", [], {}, ["atlas-types"]);
        const { fixture, compiled } = renderFixture();
        document.body.appendChild(compiled);
        const button = open(compiled, fixture);

        document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }));
        fixture.detectChanges();

        expect(compiled.querySelector(".aurelius-admin-menu")?.classList.contains("is-active")).toBe(false);
        expect(document.activeElement).toBe(button);
        compiled.remove();
    });

    it("ADN-04: following Classifications closes the panel over the page it opens", async () => {
        setup("ann", ROUTES, {}, ["atlas-classifications"]);
        const { fixture, compiled } = renderFixture();
        open(compiled, fixture);

        compiled.querySelector<HTMLAnchorElement>("#aurelius-admin-panel a.dropdown-item")?.click();
        await fixture.whenStable();
        fixture.detectChanges();

        expect(compiled.querySelector(".aurelius-admin-menu")?.classList.contains("is-active")).toBe(false);
        expect(TestBed.inject(Router).url).toBe("/(admin:classifications)");
    });

    it("ADN-05: the button's label is the dictionary's shell.header.admin", () => {
        setup("ann", [], {}, ["atlas-types"]);

        expect(adminButton(render())?.querySelector("[aria-hidden='true']")).not.toBeNull();
        expect(normalize(adminButton(render())?.textContent)).toBe("Admin");
    });
});

describe("ShellHeader with tenancy off (TNW-03)", () => {
    it("offers no tenant and no switch", () => {
        setup();

        expect(normalize(render().querySelector(".navbar-dropdown")?.textContent)).not.toContain("tenant");
    });
});
