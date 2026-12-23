import { Component } from "@angular/core";
import { TestBed } from "@angular/core/testing";
import { provideRouter, Router, type Routes } from "@angular/router";
import Keycloak from "keycloak-js";

import { provideFakeAppConfig } from "../../testing/config";
import { AdminPage } from "./admin-page.component";

@Component({ selector: "aurelius-atlas-webapp-admin-tab-placeholder", template: "" })
class TabPlaceholder {}

const ROUTES: Routes = [
    {
        path: "admin",
        component: AdminPage,
        children: [{ path: "classifications", component: TabPlaceholder }],
    },
    { path: "classification/create", outlet: "editor", component: TabPlaceholder },
];

/**
 * The admin panel page (7.71): URL-driven tabs filtered by the person's roles.
 */

function render(roles: readonly string[]) {
    TestBed.configureTestingModule({
        providers: [
            provideRouter(ROUTES),
            provideFakeAppConfig(),
            { provide: Keycloak, useValue: { hasResourceRole: (role: string) => roles.includes(role) } },
        ],
    });
    const fixture = TestBed.createComponent(AdminPage);
    fixture.detectChanges();

    return { fixture, element: fixture.nativeElement as HTMLElement };
}

describe("AdminPage (7.71)", () => {
    it("APN-01, APN-02: shows the Classifications tab for a holder of atlas-classifications", () => {
        const { element } = render(["atlas-classifications"]);
        const tabs = [...element.querySelectorAll<HTMLAnchorElement>("nav[role=tablist] a[role=tab]")];

        expect(tabs.map((tab) => tab.textContent?.trim())).toEqual(["Classifications"]);
        expect(tabs[0].getAttribute("href")).toBe("/admin/classifications");
    });

    it("APN-01: the hero carries the title and the tab strip in its foot", () => {
        const { element } = render(["atlas-classifications"]);
        const hero = element.querySelector("aurelius-atlas-ui-hero");

        expect(hero?.querySelector(".hero-body .title")?.textContent?.trim()).toBe("Admin");
        expect(hero?.querySelector(".hero-foot nav.tabs[role=tablist]")).not.toBeNull();
    });

    it("APN-02: shows no tab for a person who may use none", () => {
        const { element } = render(["atlas-write"]);

        expect(element.querySelectorAll("nav[role=tablist] a[role=tab]")).toHaveLength(0);
    });

    it("7.73: shows the Type aliases tab for a holder of atlas-aliases", () => {
        const { element } = render(["atlas-aliases"]);
        const tabs = [...element.querySelectorAll<HTMLAnchorElement>("nav[role=tablist] a[role=tab]")];

        expect(tabs.map((tab) => tab.textContent?.trim())).toEqual(["Type aliases"]);
        expect(tabs[0].getAttribute("href")).toBe("/admin/type-aliases");
    });

    it("RKW-01: shows the Search ranking tab for a holder of atlas-admin", () => {
        const only = render(["atlas-admin"]);
        const onlyTabs = [...only.element.querySelectorAll<HTMLAnchorElement>("nav[role=tablist] a[role=tab]")];

        expect(onlyTabs.map((tab) => tab.textContent?.trim())).toEqual(["Search ranking"]);
        expect(onlyTabs[0].getAttribute("href")).toBe("/admin/search-ranking");
    });

    it("RKW-01: lists Search ranking last beside the other tabs", () => {
        const { element } = render(["atlas-classifications", "atlas-aliases", "atlas-admin"]);
        const tabs = [...element.querySelectorAll<HTMLAnchorElement>("nav[role=tablist] a[role=tab]")];

        expect(tabs.map((tab) => tab.textContent?.trim())).toEqual([
            "Classifications",
            "Type aliases",
            "Search ranking",
        ]);
    });

    it("APN-01: the active tab follows the URL", async () => {
        const { fixture, element } = render(["atlas-classifications"]);
        await TestBed.inject(Router).navigateByUrl("/admin/classifications");
        fixture.detectChanges();

        const tab = element.querySelector<HTMLAnchorElement>("nav[role=tablist] a[role=tab]");
        expect(tab?.getAttribute("aria-selected")).toBe("true");
        expect(element.querySelector(".aurelius-admin-pane")?.getAttribute("id")).toBe("admin-classifications-pane");
    });

    it("APN-01: the active tab stays lit while the editor modal is open", async () => {
        const { fixture, element } = render(["atlas-classifications"]);
        await TestBed.inject(Router).navigateByUrl("/admin/classifications");
        await TestBed.inject(Router).navigate([{ outlets: { editor: ["classification", "create"] } }]);
        fixture.detectChanges();

        const tab = element.querySelector<HTMLAnchorElement>("nav[role=tablist] a[role=tab]");
        expect(tab?.getAttribute("aria-selected")).toBe("true");
        expect(tab?.closest("li")?.classList.contains("is-active")).toBe(true);
        expect(element.querySelector(".aurelius-admin-pane")?.getAttribute("id")).toBe("admin-classifications-pane");
    });
});
