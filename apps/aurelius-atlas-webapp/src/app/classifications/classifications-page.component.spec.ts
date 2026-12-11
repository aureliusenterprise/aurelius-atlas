import { provideHttpClient } from "@angular/common/http";
import { HttpTestingController, provideHttpClientTesting } from "@angular/common/http/testing";
import { TestBed } from "@angular/core/testing";
import { Router } from "@angular/router";

import {
    CLASSIFICATION_SLICE_URL,
    METRICS_URL,
    TYPEDEF_HEADERS_URL,
    TYPEDEF_URL,
    TYPEDEFS_URL,
} from "../../testing/api";
import { provideFakeAppConfig } from "../../testing/config";
import { nameDisplay } from "../search/meta/type-display";
import { ClassificationsPage } from "./classifications-page.component";

/**
 * The Classifications page (CLD-05..CLD-10): the table, the create and rename
 * dialog it opens, and the confirmed delete with its in-use answer.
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
        { name: "DataSet", category: "ENTITY" }, // not one of the offered types (CLD-19)
    ]);
}

async function render() {
    TestBed.configureTestingModule({
        providers: [provideHttpClient(), provideHttpClientTesting(), provideFakeAppConfig()],
    });
    const fixture = TestBed.createComponent(ClassificationsPage);
    const httpMock = TestBed.inject(HttpTestingController);
    answerLoad(httpMock);
    fixture.detectChanges();
    await fixture.whenStable();
    const element = fixture.nativeElement as HTMLElement;

    const settle = async () => {
        await fixture.whenStable();
        fixture.detectChanges();
    };
    const row = (name: string) => element.querySelector<HTMLTableRowElement>(`tr[data-classification="${name}"]`);
    const button = (scope: ParentNode | null, text: string) =>
        [...(scope?.querySelectorAll<HTMLButtonElement>("button") ?? [])].find((candidate) =>
            candidate.textContent?.includes(text),
        );
    const type = (id: string, value: string) => {
        const input = element.querySelector<HTMLInputElement>(`#${id}`);
        if (input === null) {
            throw new Error(`no field ${id}`);
        }
        input.value = value;
        input.dispatchEvent(new Event("input"));
        fixture.detectChanges();
    };

    return { fixture, element, httpMock, row, button, type, settle };
}

describe("ClassificationsPage (CLD-05)", () => {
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

    it("CLD-10: Delete is disabled while entities carry the classification, and says how many", async () => {
        const { row, button } = await render();

        const inUse = button(row("c_beta"), "Delete");
        expect(inUse?.disabled).toBe(true);
        expect(inUse?.title).toBe("Carried by 3 entities");
        expect(button(row("c_alpha"), "Delete")?.disabled).toBe(false);
    });
});

describe("ClassificationsPage actions (CLD-06..CLD-10)", () => {
    it("CLD-08: New classification opens the dialog, and a save creates it and closes the dialog", async () => {
        const { element, httpMock, button, type, settle } = await render();

        button(element, "New classification")?.click();
        await settle();
        type("classification-name-en-US", "Gamma");
        button(element.querySelector("aurelius-atlas-webapp-classification-dialog [modal-footer]"), "Save")?.click();

        const request = httpMock.expectOne(TYPEDEFS_URL);
        expect(request.request.method).toBe("POST");
        expect(request.request.body.classificationDefs[0].name).toBe("gamma");
        request.flush({ classificationDefs: [] });
        await settle();
        answerLoad(httpMock);
        await settle();

        expect(element.querySelector("#classification-name-en-US")).toBeNull();
        httpMock.verify();
    });

    it("CLD-09: Edit opens the dialog with the row's names and saves them as a rename", async () => {
        const { element, httpMock, row, button, type, settle } = await render();

        button(row("c_beta"), "Edit")?.click();
        await settle();
        expect(element.querySelector<HTMLInputElement>("#classification-name-nl-NL")?.value).toBe("Bèta");
        type("classification-name-en-US", "Gamma");
        button(element.querySelector("aurelius-atlas-webapp-classification-dialog [modal-footer]"), "Save")?.click();

        const request = httpMock.expectOne(TYPEDEFS_URL);
        expect(request.request.method).toBe("PUT");
        expect(request.request.body.classificationDefs[0]).toEqual({
            ...DEFINITIONS[0],
            options: { "displayName.en-US": "Gamma", "displayName.nl-NL": "Bèta" },
            entityTypes: [],
        });
    });

    it("CLD-07, CLD-09: a rename may keep its own name, but not take another's", async () => {
        const { element, row, button, type, settle } = await render();

        button(row("c_beta"), "Edit")?.click();
        await settle();
        const save = () =>
            button(element.querySelector("aurelius-atlas-webapp-classification-dialog [modal-footer]"), "Save");
        expect(save()?.disabled).toBe(false);

        type("classification-name-en-US", "alpha");
        expect(save()?.disabled).toBe(true);
    });

    it("CLD-10: Delete asks first, then deletes by name; a 409 says it is still in use", async () => {
        const { element, httpMock, row, button, settle } = await render();

        button(row("c_alpha"), "Delete")?.click();
        await settle();
        expect(element.textContent).toContain("Delete this classification?");
        button([...element.querySelectorAll(".modal-card-foot")].at(-1) ?? null, "Delete")?.click();

        const request = httpMock.expectOne(`${TYPEDEF_URL}c_alpha`);
        expect(request.request.method).toBe("DELETE");
        request.flush({ errorCode: "ATLAS-409-00-002" }, { status: 409, statusText: "Conflict" });
        await settle();

        expect(element.querySelector(".notification.is-danger")?.textContent).toContain("still in use");
        expect(row("c_alpha")).not.toBeNull();
    });
});

describe("ClassificationsPage entity types (CLD-18..CLD-20)", () => {
    const typesBox = (element: HTMLElement) =>
        element.querySelector<HTMLInputElement>(".aurelius-classification-entity-types input[role=combobox]");

    function chooseType(element: HTMLElement, typed: string): void {
        const box = typesBox(element);
        if (box === null) {
            throw new Error("no Applies to field");
        }
        box.dispatchEvent(new FocusEvent("focusin", { bubbles: true }));
        box.value = typed;
        box.dispatchEvent(new Event("input"));
        box.dispatchEvent(new KeyboardEvent("keyup", { key: "Enter" }));
    }

    it("CLD-18: the Applies to column shows All, or the types by their shown name", async () => {
        const { row } = await render();

        expect(row("c_beta")?.querySelector(".aurelius-classification-applies-to")?.textContent?.trim()).toBe("All");
        expect(row("c_alpha")?.querySelector(".aurelius-classification-applies-to")?.textContent?.trim()).toBe(
            nameDisplay("m4i_generic_process"),
        );
    });

    it("CLD-19: the field offers only the data dictionary's types", async () => {
        const { element, button, settle } = await render();

        button(element, "New classification")?.click();
        await settle();
        typesBox(element)?.dispatchEvent(new FocusEvent("focusin", { bubbles: true }));
        await settle();

        const options = [...element.querySelectorAll(".aurelius-classification-entity-types [role=option]")];
        expect(options.map((option) => option.textContent?.trim()).sort()).toEqual(
            [nameDisplay("m4i_dataset"), nameDisplay("m4i_generic_process")].sort(),
        );
    });

    it("CLD-18, CLD-19: create offers the entity types and sends the chosen ones", async () => {
        const { element, httpMock, button, type, settle } = await render();

        button(element, "New classification")?.click();
        await settle();
        type("classification-name-en-US", "Gamma");
        expect(element.textContent).toContain("All entity types.");
        chooseType(element, "generic");
        await settle();

        const chips = [...element.querySelectorAll(".aurelius-classification-entity-types .aurelius-editor-tag")];
        expect(chips.map((chip) => chip.textContent?.trim())).toEqual([nameDisplay("m4i_generic_process")]);
        expect(element.textContent).toContain("Only these types and their subtypes.");
        button(element.querySelector("aurelius-atlas-webapp-classification-dialog [modal-footer]"), "Save")?.click();

        const request = httpMock.expectOne(TYPEDEFS_URL);
        expect(request.request.method).toBe("POST");
        expect(request.request.body.classificationDefs[0].entityTypes).toEqual(["m4i_generic_process"]);
    });

    it("CLD-18: Edit opens with the stored types, and a removed one leaves the list sent", async () => {
        const { element, httpMock, row, button, settle } = await render();

        button(row("c_alpha"), "Edit")?.click();
        await settle();
        const remove = element.querySelector<HTMLButtonElement>(
            ".aurelius-classification-entity-types button[aria-label='Remove']",
        );
        expect(remove).not.toBeNull();
        remove?.click();
        await settle();
        button(element.querySelector("aurelius-atlas-webapp-classification-dialog [modal-footer]"), "Save")?.click();

        const request = httpMock.expectOne(TYPEDEFS_URL);
        expect(request.request.method).toBe("PUT");
        expect(request.request.body.classificationDefs[0].entityTypes).toEqual([]);
    });

    it("CLD-20: a list that leaves a tagged type out is refused in the open dialog", async () => {
        const { element, httpMock, button, settle } = await render();

        button(element.querySelector('tr[data-classification="c_beta"]'), "Edit")?.click();
        await settle();
        chooseType(element, "datas");
        await settle();
        button(element.querySelector("aurelius-atlas-webapp-classification-dialog [modal-footer]"), "Save")?.click();
        httpMock
            .expectOne(TYPEDEFS_URL)
            .flush(
                { errorCode: "AURELIUS-409-00-002", errorMessage: "Classification c_beta is attached to 3 entities" },
                { status: 409, statusText: "Conflict" },
            );
        await settle();

        expect(element.querySelector("#classification-name-en-US")).not.toBeNull(); // still open
        expect(element.querySelector(".aurelius-classification-error")?.textContent).toContain(
            "Entities of a type this list leaves out carry this classification.",
        );
        expect(element.querySelector(".aurelius-classifications .notification")).toBeNull(); // not twice
    });
});

describe("ClassificationsPage as a modal (CLD-22)", () => {
    it("CLD-22, CLD-23: the overview is an extra-wide modal titled Classifications; its X empties the admin outlet", async () => {
        const { element, settle } = await render();
        const navigate = vi.spyOn(TestBed.inject(Router), "navigate").mockResolvedValue(true);

        expect(element.querySelector("dialog.aurelius-modal .modal-card-title")?.textContent?.trim()).toBe(
            "Classifications",
        );
        expect(element.querySelector("dialog.aurelius-modal .modal-card")?.classList).toContain("is-extra-wide");
        element.querySelector<HTMLButtonElement>("dialog.aurelius-modal .modal-card-head .delete")?.click();
        await settle();

        expect(navigate).toHaveBeenCalledWith([{ outlets: { admin: null } }], { queryParamsHandling: "preserve" });
        expect(element.querySelector("dialog.aurelius-modal")).toBeNull();
    });
});
