import { provideHttpClient } from "@angular/common/http";
import { HttpTestingController, provideHttpClientTesting } from "@angular/common/http/testing";
import { TestBed } from "@angular/core/testing";
import { Router } from "@angular/router";

import { provideFakeAppConfig } from "../../testing/config";
import { TypeAliasesTab } from "./type-aliases-tab.component";

/**
 * The Type aliases tab (7.73, TAL-02..TAL-05, TAL-10): the sortable table,
 * the live search filter, and the navigation to the routed editor.
 */

const URL = "/api/aurelius/v1/type-aliases";
const KAFKA = { guid: "g-1", typeName: "m4i_dataset", alias: "Kafka Topic" };
const POSTGRES = { guid: "g-2", typeName: "m4i_dataset", alias: "Postgres Table" };

async function render(aliases: readonly { guid: string; typeName: string; alias: string }[] = [KAFKA]) {
    TestBed.configureTestingModule({
        providers: [provideHttpClient(), provideHttpClientTesting(), provideFakeAppConfig()],
    });
    const fixture = TestBed.createComponent(TypeAliasesTab);
    const httpMock = TestBed.inject(HttpTestingController);
    httpMock.expectOne(URL).flush({ aliases });
    fixture.detectChanges();
    await fixture.whenStable();
    const element = fixture.nativeElement as HTMLElement;

    const settle = async () => {
        await fixture.whenStable();
        fixture.detectChanges();
    };
    const button = (scope: ParentNode | null, text: string) =>
        [...(scope?.querySelectorAll<HTMLButtonElement>("button") ?? [])].find((candidate) =>
            candidate.textContent?.includes(text),
        );
    const search = (value: string) => {
        const input = element.querySelector<HTMLInputElement>("aurelius-atlas-ui-search-field input");
        if (input === null) {
            throw new Error("no search field");
        }
        input.value = value;
        input.dispatchEvent(new Event("input"));
    };

    return { fixture, element, httpMock, button, search, settle };
}

describe("TypeAliasesTab (7.73)", () => {
    it("TAL-02: lists the tenant's aliases in a sortable table", async () => {
        const { element } = await render([KAFKA, POSTGRES]);
        const rows = [...element.querySelectorAll("tbody tr")].map((tr) => tr.textContent?.trim());
        const header = element.querySelector<HTMLTableCellElement>("thead th");

        expect(rows).toEqual(["Dataset Kafka Topic", "Dataset Postgres Table"]);
        expect(header?.querySelector("button.table-sort-header")).not.toBeNull();
    });

    it("TAL-10: clicking the alias header sorts the rows", async () => {
        const { element, settle } = await render([POSTGRES, KAFKA]);
        const aliasHeader = [...element.querySelectorAll<HTMLButtonElement>("thead button.table-sort-header")].find(
            (button) => button.textContent?.includes("Alias"),
        );
        aliasHeader?.click();
        await settle();

        const rows = [...element.querySelectorAll("tbody tr")].map((tr) => tr.textContent?.trim());
        expect(rows).toEqual(["Dataset Kafka Topic", "Dataset Postgres Table"]);
    });

    it("7.73: filters the table as the person types, ignoring case", async () => {
        const { element, search, settle } = await render([KAFKA, POSTGRES]);
        search("KAFKA");
        await settle();

        const rows = [...element.querySelectorAll("tbody tr")].map((tr) => tr.textContent?.trim());
        expect(rows).toEqual(["Dataset Kafka Topic"]);
    });

    it("7.73: shows the base type by its dictionary display name", async () => {
        const { element } = await render([KAFKA]);

        expect(element.querySelector("td[data-type-alias-type]")?.textContent?.trim()).toBe("Dataset");
    });

    it("7.73: shows a no-matches line when the filter matches nothing", async () => {
        const { element, search, settle } = await render([KAFKA]);
        search("zzz");
        await settle();

        expect(element.textContent).toContain("No type aliases match the filter.");
    });

    it("TAL-10: New type alias navigates the editor outlet to create mode", async () => {
        const { element, button, settle } = await render([]);
        const navigate = vi.spyOn(TestBed.inject(Router), "navigate").mockResolvedValue(true);

        button(element, "New type alias")?.click();
        await settle();

        expect(navigate).toHaveBeenCalledWith([{ outlets: { editor: ["type-alias", "create"] } }]);
    });

    it("TAL-10: clicking an alias navigates the editor outlet to edit mode", async () => {
        const { element, settle } = await render([KAFKA]);
        const navigate = vi.spyOn(TestBed.inject(Router), "navigate").mockResolvedValue(true);

        element.querySelector<HTMLButtonElement>("button.aurelius-type-alias-link")?.click();
        await settle();

        expect(navigate).toHaveBeenCalledWith([{ outlets: { editor: ["type-alias", "edit", "g-1"] } }]);
    });
});
