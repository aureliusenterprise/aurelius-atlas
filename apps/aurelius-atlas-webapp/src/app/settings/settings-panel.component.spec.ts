/**
 * The settings panel (SPL-03, SPL-06..SPL-14): the routed drawer the
 * header gear opens, carrying the settings sections and About. The rules under
 * test are the panel's own — the sections render, the Appearance select
 * drives the theme through the facade, the language section computes locale
 * hrefs, the selects write their owners, About shows the build (SPL-12's
 * app==server version, DD-165), dismissal navigates the outlet away
 * (SPL-14, DD-166). The owners' storage behaviour is specced at the owner
 * (their specs above); the panel only drives the facade.
 */
import { TestBed } from "@angular/core/testing";
import { Router } from "@angular/router";
import { AdminService, AtlasSession } from "aurelius-atlas-data-access";
import { of, Subject, throwError } from "rxjs";

import { signal } from "@angular/core";
import { VersionService } from "../shell/version.service";
import { SettingsPanel } from "./settings-panel.component";
import { SettingsService } from "./settings.service";

import { fakeAppConfig } from "../../testing/config";
import { provideScreenTest } from "../../testing/providers";

/** The deployed config (SHL-10): About prints its app name (SPL-12). */
const config = fakeAppConfig();

/** The version About prints: the server's answer, stubbed so the line is known. */
const versionStub = { provide: VersionService, useValue: { version: signal("7.34.0#abc1234") } };

const session = {
    userName: null,
    groups: [],
    timezones: ["UTC", "Europe/Amsterdam", "Asia/Tokyo"],
    _csrfToken: "",
} as AtlasSession;

function setup() {
    localStorage.clear();
    document.documentElement.removeAttribute("data-theme");
    // The served document declares its locale (SPL-06); jsdom's default is empty.
    document.documentElement.lang = "en-US";
    TestBed.configureTestingModule({
        imports: [SettingsPanel],
        providers: [
            ...provideScreenTest(),
            { provide: AdminService, useValue: { getSession: () => of(session) } },
            versionStub,
        ],
    });
}

/** The rendered, open panel: the routed component opens at construction (SPL-14). */
async function renderOpen() {
    const fixture = TestBed.createComponent(SettingsPanel);
    fixture.detectChanges();
    // NgModel writes its model value into the control on a resolved
    // promise (the ExpressionChangedAfterItHasBeenChecked guard), so the
    // checkbox/selects need one microtask flush before they are readable.
    await fixture.whenStable();

    return { fixture, compiled: fixture.nativeElement as HTMLElement };
}

/** Pick an option (by its text) in a panel select and fire the change. */
function pickOption(compiled: HTMLElement, selectIndex: number, optionText: string): void {
    const select = compiled.querySelectorAll<HTMLSelectElement>(".select select")[selectIndex];
    const option = [...select.options].find((o) => o.textContent?.trim() === optionText);
    if (!option) throw new Error(`no option "${optionText}" in select ${selectIndex}`);

    select.value = option.value;
    select.dispatchEvent(new Event("change"));
}

describe("SettingsPanel (SPL-03, SPL-06..SPL-14)", () => {
    beforeEach(setup);

    afterEach(() => {
        localStorage.clear();
        document.documentElement.removeAttribute("data-theme");
    });

    it("renders open: the routed panel exists only while open (SPL-14, DD-166)", async () => {
        const { fixture, compiled } = await renderOpen();

        expect(compiled.querySelector(".aurelius-drawer")).toBeTruthy();
        expect(fixture.componentInstance.active()).toBe(true);
    });

    it("renders the drawer with its settings sections and About (SPL-02, SPL-13, SBX-01)", async () => {
        const { compiled } = await renderOpen();
        const text = compiled.textContent ?? "";

        expect(compiled.querySelector(".aurelius-drawer")).toBeTruthy();
        expect(compiled.querySelector(".aurelius-drawer-title")?.textContent).toBe("Settings");
        for (const label of [
            "Appearance",
            "Language",
            "Search by",
            "Relationship view",
            "Time zone",
            "Default table page size",
            "Usage telemetry",
            "About",
        ]) {
            expect(text).toContain(label);
        }
        // Every heading is a Bulma `.label` — the form-controls guide's
        // field label, one shape for all seven (SPL-13, DD-167). Appearance
        // carries it through the Select's own label.
        const headings = [...compiled.querySelectorAll(".label")].map((el) =>
            (el.textContent ?? "").replace(/\s+/g, " ").trim(),
        );

        expect(headings).toEqual([
            "Appearance",
            "Language",
            "Search by",
            "Relationship view",
            "Time zone",
            "Default table page size",
            "Usage telemetry",
            "About",
        ]);
        expect(compiled.querySelector(".menu-label")).toBeNull();
    });

    it("every control's label is associated with it (SPL-13, DD-169)", async () => {
        // The Bulma form guide's labelled control: the heading is the
        // control's accessible name, not a sibling paragraph. The selects
        // and the checkbox are `label[for]`/`id` pairs; the language links
        // are a group labelled by its heading; Appearance rides the
        // Select's own label[for]. About is a section title, not a field.
        const { compiled } = await renderOpen();
        const forText = (id: string) =>
            compiled.querySelector<HTMLLabelElement>(`label[for="${id}"]`)?.textContent?.replace(/\s+/g, " ").trim();

        expect(forText("settings-timezone")).toBe("Time zone");
        expect(compiled.querySelector("#settings-timezone")?.tagName).toBe("SELECT");
        expect(forText("settings-page-size")).toBe("Default table page size");
        expect(compiled.querySelector("#settings-page-size")?.tagName).toBe("SELECT");
        expect(forText("settings-telemetry")).toBe("Usage telemetry");
        expect(compiled.querySelector<HTMLInputElement>("#settings-telemetry")?.type).toBe("checkbox");

        const group = compiled.querySelector("fieldset[aria-labelledby]");

        expect(group).toBeTruthy();
        const headingId = group?.getAttribute("aria-labelledby");

        expect(headingId).toBeTruthy();
        expect(compiled.querySelector(`#${headingId}`)?.textContent?.trim()).toBe("Language");

        // Appearance: the ui-lib Select's own label points at its select.
        const appearance = compiled.querySelector<HTMLLabelElement>("label.label[for]");
        const appearanceFor = appearance?.getAttribute("for");

        expect(appearance?.textContent?.trim()).toBe("Appearance");
        expect(compiled.querySelector(`select#${appearanceFor}`)).toBeTruthy();
    });

    it("dismissal flips the drawer and navigates the outlet away (SPL-14, DD-166)", async () => {
        const { fixture, compiled } = await renderOpen();
        const router = TestBed.inject(Router);
        const navigate = vi.spyOn(router, "navigate").mockResolvedValue(true);

        compiled.querySelector<HTMLButtonElement>(".aurelius-drawer-head .delete")?.click();
        fixture.detectChanges();

        expect(fixture.componentInstance.active()).toBe(false);
        // The dismissal clears the `drawer` outlet segment (DD-166).
        expect(navigate).toHaveBeenCalledWith([{ outlets: { drawer: null } }], { queryParamsHandling: "preserve" });
    });

    it("the Appearance select drives the theme through the owner (SPL-03, SPL-10, DD-164)", async () => {
        const { fixture, compiled } = await renderOpen();
        const select = compiled.querySelectorAll<HTMLSelectElement>(".select select")[0];

        // The ui-lib Select, no search button (searchVisible off); the
        // rows are the modes, Auto first and selected by default (SPL-03).
        // The placeholder's &nbsp; normalizes like the ui-lib spec's.
        expect(compiled.querySelector("aurelius-atlas-ui-select button.button")).toBeNull();
        expect([...select.options].map((o) => (o.textContent?.trim() ?? "").replace(/\u00a0/g, " "))).toEqual([
            "-- Please select a value --",
            "Auto",
            "Light",
            "Dark",
        ]);
        expect(select.options[select.selectedIndex].textContent?.trim()).toBe("Auto");

        pickOption(compiled, 0, "Dark");
        fixture.detectChanges();
        await fixture.whenStable();

        expect(TestBed.inject(SettingsService).theme()).toBe("dark");
        expect(document.documentElement.getAttribute("data-theme")).toBe("dark");

        pickOption(compiled, 0, "Auto"); // Auto — the attribute goes, not empties (SPL-03)
        fixture.detectChanges();
        await fixture.whenStable();

        expect(TestBed.inject(SettingsService).theme()).toBeNull();
        expect(document.documentElement.hasAttribute("data-theme")).toBe(false);
    });

    it("the language section carries SHC-04's locale links (SPL-06)", async () => {
        const { compiled } = await renderOpen();
        const links = [...compiled.querySelectorAll<HTMLAnchorElement>("[hreflang]")];

        expect(links.map((l) => l.getAttribute("hreflang"))).toEqual(["en-US", "nl-NL"]);
        expect(links.map((l) => l.getAttribute("href"))).toEqual(["/en-US/", "/nl-NL/"]);
        // The active locale is marked from the document's lang (SPL-06),
        // and the mark is what the panel styles into a highlight
        // (DD-170): `is-selected` + `aria-current` on the active link.
        expect(links[0].getAttribute("aria-current")).toBe("true");
        expect(links[1].getAttribute("aria-current")).toBeNull();
        expect(links[0].classList.contains("is-selected")).toBe(true);
        expect(links[1].classList.contains("is-selected")).toBe(false);
    });

    it("the time zone select offers Browser default and the server's zones (SPL-07)", async () => {
        const { fixture, compiled } = await renderOpen();
        // Index 1: the Appearance select (DD-164) comes first.
        const select = compiled.querySelectorAll<HTMLSelectElement>(".select select")[1];

        expect([...select.options].map((o) => o.textContent?.trim())).toEqual([
            "Browser default",
            "UTC",
            "Europe/Amsterdam",
            "Asia/Tokyo",
        ]);

        pickOption(compiled, 1, "Europe/Amsterdam");
        fixture.detectChanges();

        expect(TestBed.inject(SettingsService).timezone()).toBe("Europe/Amsterdam");
    });

    it("the time zone select shows Browser default while nothing is stored (SPL-07, DD-167)", async () => {
        // An unset zone binds null — the "Browser default" option — not
        // the browser's resolved zone, which is not always one of the
        // server's ids and left the select blank (DD-167).
        const { fixture, compiled } = await renderOpen();
        const select = compiled.querySelectorAll<HTMLSelectElement>(".select select")[1];

        expect(select.options[select.selectedIndex].textContent?.trim()).toBe("Browser default");

        pickOption(compiled, 1, "UTC");
        fixture.detectChanges();
        await fixture.whenStable();

        // The picker now shows the stored zone (the "Browser default"
        // option is no longer selected).
        const picked = compiled.querySelectorAll<HTMLSelectElement>(".select select")[1];
        expect(picked.options[picked.selectedIndex].textContent?.trim()).toBe("UTC");
    });

    it("the page-size select writes the owner (SPL-08)", async () => {
        const { fixture, compiled } = await renderOpen();
        const select = compiled.querySelectorAll<HTMLSelectElement>(".select select")[2];

        expect([...select.options].map((o) => o.textContent?.trim())).toEqual(["5", "10", "20", "50"]);

        pickOption(compiled, 2, "20");
        fixture.detectChanges();

        expect(TestBed.inject(SettingsService).pageSize()).toBe(20);
    });

    it("the telemetry toggle writes the owner; the hint states the reload (SPL-11)", async () => {
        const { fixture, compiled } = await renderOpen();
        const box = compiled.querySelector<HTMLInputElement>('input[type="checkbox"]');

        expect(box?.checked).toBe(true);
        expect(compiled.textContent).toContain("takes effect after a reload");

        box?.click();
        fixture.detectChanges();

        expect(TestBed.inject(SettingsService).telemetry()).toBe(false);
    });

    it("the help lines are wired to their controls (FORM-HELP-001)", async () => {
        const { compiled } = await renderOpen();

        // Telemetry: the checkbox names its hint line, which carries the id.
        const telemetry = compiled.querySelector<HTMLInputElement>("#settings-telemetry")!;
        const telemetryHelp = telemetry.getAttribute("aria-describedby");

        expect(telemetryHelp).toBeTruthy();
        expect(compiled.querySelector(`#${telemetryHelp}`)).toBe(compiled.querySelector("#settings-telemetry-help"));
        expect(compiled.querySelector(`#${telemetryHelp}`)?.textContent).toContain("takes effect after a reload");

        // Language: the fieldset carries the hint beside its heading.
        const group = compiled.querySelector(".settings-language-group")!;

        expect(group.getAttribute("aria-describedby")).toBe("settings-language-help");
        expect(compiled.querySelector("#settings-language-help")?.textContent).toContain("reload");
    });

    it("Search by offers Words, Meaning and Both, Words pressed; a click stores the mode (SBX-01)", async () => {
        const { fixture, compiled } = await renderOpen();
        const buttons = () => [...compiled.querySelectorAll<HTMLButtonElement>(".settings-search-mode button")];

        expect(compiled.textContent).toContain("Search by");
        expect(buttons().map((b) => b.textContent?.trim())).toEqual(["Words", "Meaning", "Both"]);
        expect(buttons().map((b) => b.getAttribute("aria-pressed"))).toEqual(["true", "false", "false"]);

        buttons()[1].click();
        fixture.detectChanges();

        expect(TestBed.inject(SettingsService).searchMode()).toBe("semantic");
        expect(buttons().map((b) => b.getAttribute("aria-pressed"))).toEqual(["false", "true", "false"]);
    });

    it("Relationship view offers Cards and Table and writes immediately (SPL-18)", async () => {
        const { fixture, compiled } = await renderOpen();
        const buttons = () => [...compiled.querySelectorAll<HTMLButtonElement>(".settings-relationship-view button")];
        const group = compiled.querySelector(".settings-relationship-view")!;

        expect(group.getAttribute("aria-labelledby")).toBe("settings-relationship-view-heading");
        expect(compiled.querySelector("#settings-relationship-view-heading")?.textContent?.trim()).toBe(
            "Relationship view",
        );
        expect(buttons().map((button) => button.textContent?.trim())).toEqual(["Cards", "Table"]);
        expect(buttons().map((button) => button.getAttribute("aria-pressed"))).toEqual(["true", "false"]);

        buttons()[1].click();
        fixture.detectChanges();

        expect(TestBed.inject(SettingsService).relationshipViewMode()).toBe("table");
        expect(buttons().map((button) => button.getAttribute("aria-pressed"))).toEqual(["false", "true"]);
        expect(buttons()[1].classList.contains("is-selected")).toBe(true);
    });

    it("About shows the build's one version (SPL-12, DD-725)", async () => {
        const { compiled } = await renderOpen();
        const about = [...compiled.querySelectorAll<HTMLElement>(".settings-section")].at(-1);
        const text = about?.textContent?.replace(/\s+/g, " ").trim();

        expect(text).toContain(config.appName);
        // The one number comes from the server's answer (VER-01), read once by
        // VersionService — the section holds no fetch of its own.
        expect(text).toContain("7.34.0#abc1234");
        // One release, one number: app and server share it (DD-165, kept) — the
        // server is not listed as its own line.
        expect(text).not.toContain("Server");
    });

    it("the panel survives a session that never answers (SPL-07)", async () => {
        TestBed.resetTestingModule();
        localStorage.clear();
        TestBed.configureTestingModule({
            imports: [SettingsPanel],
            providers: [
                ...provideScreenTest(),
                { provide: AdminService, useValue: { getSession: () => throwError(() => new Error("no session")) } },
                versionStub,
            ],
        });

        const fixture = TestBed.createComponent(SettingsPanel);
        expect(() => fixture.detectChanges()).not.toThrow();

        // The zone list stays empty; the select keeps its Browser default.
        const compiled = fixture.nativeElement as HTMLElement;
        const select = compiled.querySelectorAll<HTMLSelectElement>(".select select")[1];
        expect([...select.options].map((o) => o.textContent?.trim())).toEqual(["Browser default"]);
    });

    it("a session answer that lands after the panel is destroyed writes nothing (SPL-07, SPL-14)", async () => {
        TestBed.resetTestingModule();
        localStorage.clear();
        const session$ = new Subject<AtlasSession>();
        TestBed.configureTestingModule({
            imports: [SettingsPanel],
            providers: [
                ...provideScreenTest(),
                { provide: AdminService, useValue: { getSession: () => session$ } },
                versionStub,
            ],
        });

        const fixture = TestBed.createComponent(SettingsPanel);
        fixture.detectChanges();
        await fixture.whenStable();
        const panel = fixture.componentInstance as unknown as { timezones: () => readonly string[] };

        // The panel is destroyed with the route (SPL-14), and its read ends
        // with it: the late answer has nowhere to land.
        fixture.destroy();
        expect(session$.observed).toBe(false);

        session$.next(session);
        expect(panel.timezones()).toEqual([]);
    });
});
