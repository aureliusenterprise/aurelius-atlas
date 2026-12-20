import { provideHttpClient } from "@angular/common/http";
import { HttpTestingController, provideHttpClientTesting } from "@angular/common/http/testing";
import { TestBed } from "@angular/core/testing";
import { Router } from "@angular/router";

import { CLASSIFICATION_SLICE_URL, METRICS_URL, TYPEDEF_HEADERS_URL, TYPEDEF_URL } from "../../testing/api";
import { provideFakeAppConfig } from "../../testing/config";
import { nameDisplay } from "../search/meta/type-display";
import { ClassificationsTab } from "./classifications-tab.component";

/**
 * The Classifications tab (7.71): the table, the New and Edit navigation to
 * the routed editor, and the confirmed delete with its in-use answer.
 */

const DEFINITIONS = [
    { guid: "g-b", name: "c_beta", options: { "displayName.en-US": "Beta", "displayName.nl-NL": "Bèta" } },
    { guid: "g-a", name: "c_alpha", options: { "displayName.en-US": "Alpha" }, entityTypes: ["m4i_generic_process"] },
];

function answerLoad(httpMock: HttpTestingController): void {
    httpMock.expectOne(CLASSIFICATION_SLICE_URL).flush({ classificationDefs: DEFINITIONS });
    httpMock.expectOne(METRICS_URL).flush({ data: { tag: { tagEntities: { c_beta: 3 } } } });
    httpMock.expectOne(TYPEDEF_HEADERS_URL).flush([
        { name: "c_alpha", category: "CLASSIFICATION" },
        { name: "c_beta", category: "CLASSIFICATION" },
        { name: "m4i_generic_process", category: "ENTITY" },
        { name: "m4i_dataset", category: "ENTITY" },
        { name: "DataSet", category: "ENTITY" },
    ]);
}

async function render() {
    TestBed.configureTestingModule({
        providers: [provideHttpClient(), provideHttpClientTesting(), provideFakeAppConfig()],
    });
    const fixture = TestBed.createComponent(ClassificationsTab);
    const httpMock = TestBed.inject(HttpTestingController);
    answerLoad(httpMock);
    fixture.detectChanges();
    await fixture.whenStable();
    const element = fixture.nativeElement as HTMLElement;

    const settle = async () => {
        await fixture.whenStable();
        fixture.detectChanges();
    };
    const row = (name: string) =>
        element.querySelector<HTMLTableCellElement>(`td[data-classification="${name}"]`)?.closest("tr") ?? null;
    const button = (scope: ParentNode | null, text: string) =>
        [...(scope?.querySelectorAll<HTMLButtonElement>("button") ?? [])].find((candidate) =>
            candidate.textContent?.includes(text),
        );

    return { fixture, element, httpMock, row, button, settle };
}

describe("ClassificationsTab (CLD-05)", () => {
    it("CLD-05: lists the classifications by shown name, with their names per language and their counts", async () => {
        const { element } = await render();
        const rows = [...element.querySelectorAll("tbody tr")].map((tr) =>
            [...tr.querySelectorAll("td")].slice(0, 5).map((td) => td.textContent?.trim()),
        );
        const headings = [...element.querySelectorAll("thead th")].map((th) => th.textContent?.trim());

        expect(headings.slice(0, 5)).toEqual(["Internal name", "English", "Nederlands", "Applies to", "Entities"]);
        expect(rows).toEqual([
            ["c_alpha", "Alpha", "", nameDisplay("m4i_generic_process"), "0"],
            ["c_beta", "Beta", "Bèta", "All", "3"],
        ]);
    });

    it("7.71: the internal name is a link that opens the editor; the table has no Edit or Delete buttons", async () => {
        const { row, button } = await render();

        expect(button(row("c_beta"), "Edit")).toBeUndefined();
        expect(button(row("c_beta"), "Delete")).toBeUndefined();
        expect(row("c_beta")?.querySelector("button.aurelius-classification-link")?.textContent?.trim()).toBe("c_beta");
    });
});

describe("ClassificationsTab actions (7.71)", () => {
    it("APN-04: New classification navigates the editor outlet to create mode", async () => {
        const { element, button, settle } = await render();
        const navigate = vi.spyOn(TestBed.inject(Router), "navigate").mockResolvedValue(true);

        button(element, "New classification")?.click();
        await settle();

        expect(navigate).toHaveBeenCalledWith([{ outlets: { editor: ["classification", "create"] } }]);
    });

    it("APN-04: clicking the internal name navigates the editor outlet to edit mode for the row", async () => {
        const { row, settle } = await render();
        const navigate = vi.spyOn(TestBed.inject(Router), "navigate").mockResolvedValue(true);

        row("c_beta")?.querySelector<HTMLButtonElement>("button.aurelius-classification-link")?.click();
        await settle();

        expect(navigate).toHaveBeenCalledWith([{ outlets: { editor: ["classification", "edit", "c_beta"] } }]);
    });
});

describe("ClassificationsTab search filter (7.71)", () => {
    it("7.71: filters by internal name and localized names, ignoring case", async () => {
        const { element, settle } = await render();
        const input = element.querySelector<HTMLInputElement>("aurelius-atlas-ui-search-field input");
        if (input === null) {
            throw new Error("no search field");
        }
        input.value = "BÈTA";
        input.dispatchEvent(new Event("input"));
        await settle();

        const names = [...element.querySelectorAll<HTMLTableCellElement>("td[data-classification]")].map((cell) =>
            cell.textContent?.trim(),
        );
        expect(names).toEqual(["c_beta"]);
    });

    it("7.71: filters by internal name", async () => {
        const { element, settle } = await render();
        const input = element.querySelector<HTMLInputElement>("aurelius-atlas-ui-search-field input");
        if (input === null) {
            throw new Error("no search field");
        }
        input.value = "c_alpha";
        input.dispatchEvent(new Event("input"));
        await settle();

        const names = [...element.querySelectorAll<HTMLTableCellElement>("td[data-classification]")].map((cell) =>
            cell.textContent?.trim(),
        );
        expect(names).toEqual(["c_alpha"]);
    });

    it("7.71: shows a no-matches line when the filter matches nothing", async () => {
        const { element, settle } = await render();
        const input = element.querySelector<HTMLInputElement>("aurelius-atlas-ui-search-field input");
        if (input === null) {
            throw new Error("no search field");
        }
        input.value = "zzz";
        input.dispatchEvent(new Event("input"));
        await settle();

        expect(element.textContent).toContain("No classifications match the filter.");
    });
});

describe("ClassificationsTab sortable table (7.71)", () => {
    it("7.71: the table headers sort by internal name, each locale, and entity count", async () => {
        const { element } = await render();
        const headers = [...element.querySelectorAll<HTMLTableCellElement>("thead th")];
        const sortable = headers.filter((header) => header.querySelector("button.table-sort-header"));

        expect(sortable.map((header) => header.textContent?.trim())).toEqual([
            "Internal name",
            "English",
            "Nederlands",
            "Entities",
        ]);
    });

    it("7.71: clicking the internal name header sorts the rows", async () => {
        const { element, settle } = await render();
        const header = [...element.querySelectorAll<HTMLTableCellElement>("thead th")].find((cell) =>
            cell.textContent?.includes("Internal name"),
        );
        header?.querySelector<HTMLButtonElement>("button.table-sort-header")?.click();
        await settle();

        const names = [...element.querySelectorAll<HTMLTableCellElement>("td[data-classification]")].map((cell) =>
            cell.textContent?.trim(),
        );
        expect(names).toEqual(["c_alpha", "c_beta"]);
    });
});

describe("ClassificationsTab entity types (CLD-18)", () => {
    it("CLD-18: the Applies to column shows All, or the types by their shown name", async () => {
        const { row } = await render();

        expect(row("c_beta")?.querySelector(".aurelius-classification-applies-to")?.textContent?.trim()).toBe("All");
        expect(row("c_alpha")?.querySelector(".aurelius-classification-applies-to")?.textContent?.trim()).toBe(
            nameDisplay("m4i_generic_process"),
        );
    });
});
