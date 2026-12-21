import { provideHttpClient } from "@angular/common/http";
import { HttpTestingController, provideHttpClientTesting } from "@angular/common/http/testing";
import { TestBed } from "@angular/core/testing";
import { By } from "@angular/platform-browser";
import { ActivatedRoute, Router, provideRouter } from "@angular/router";
import { Holdable } from "aurelius-atlas-ui";
import { of } from "rxjs";

import { provideFakeAppConfig } from "../../testing/config";
import { TypeAliasEditor } from "./type-alias-editor.component";

/**
 * The routed type alias editor (7.73, TAL-10): the create and edit dialog in
 * the `editor` aux outlet, its inputs from the route and the root store, and
 * its save, delete, and close paths.
 */

const URL = "/api/aurelius/v1/type-aliases";
const HEADERS_URL = "/api/atlas/v2/types/typedefs/headers?type=ENTITY";
const GUID_1 = "00000000-0000-4000-8000-00000000000a";
const GUID_2 = "00000000-0000-4000-8000-00000000000b";
const GUID_MISSING = "00000000-0000-4000-8000-00000000000c";
const ENTRIES = [
    { guid: GUID_1, typeName: "m4i_dataset", alias: "Kafka Topic" },
    { guid: GUID_2, typeName: "m4i_dataset", alias: "Postgres Table" },
];

function render(
    mode: "create" | "edit",
    guid = "",
    headers: readonly { name?: string | null }[] = [{ name: "m4i_dataset" }, { name: "m4i_process" }],
) {
    TestBed.configureTestingModule({
        providers: [
            provideHttpClient(),
            provideHttpClientTesting(),
            provideFakeAppConfig(),
            provideRouter([]),
            {
                provide: ActivatedRoute,
                useValue: {
                    snapshot: { data: { editorMode: mode } },
                    paramMap: of({ get: (key: string) => (key === "guid" ? guid : null) }),
                },
            },
        ],
    });
    const fixture = TestBed.createComponent(TypeAliasEditor);
    const httpMock = TestBed.inject(HttpTestingController);
    httpMock.expectOne(URL).flush({ aliases: ENTRIES });
    httpMock.expectOne(HEADERS_URL).flush(headers);
    fixture.detectChanges();
    const element = fixture.nativeElement as HTMLElement;

    const settle = async () => {
        await fixture.whenStable();
        fixture.detectChanges();
    };
    const button = (scope: ParentNode | null, text: string) =>
        [...(scope?.querySelectorAll<HTMLButtonElement>("button") ?? [])].find((candidate) =>
            candidate.textContent?.includes(text),
        );
    const type = (value: string) => {
        const input = element.querySelector<HTMLInputElement>("#type-alias-name");
        if (input === null) {
            throw new Error("no alias field");
        }
        input.value = value;
        input.dispatchEvent(new Event("input"));
        fixture.detectChanges();
    };
    const selectType = (value: string) => {
        const select = element.querySelector<HTMLSelectElement>("aurelius-atlas-ui-select select");
        if (select === null) {
            throw new Error("no base type field");
        }
        const option = [...select.options].find((candidate) => candidate.textContent?.trim() === value);
        if (option === undefined) {
            throw new Error(`no base type option ${value}`);
        }
        select.value = option.value;
        select.dispatchEvent(new Event("change"));
        fixture.detectChanges();
    };

    return { fixture, element, httpMock, button, type, selectType, settle };
}

describe("TypeAliasEditor (7.73)", () => {
    it("TAL-10: create mode offers the main editor's types in display order", async () => {
        const { element, settle } = render("create", "", [
            { name: "m4i_dataset" },
            { name: "m4i_process" },
            { name: "DataSet" },
            { name: "m4i_collection" },
            { name: "m4i_data_entity" },
        ]);
        await settle();

        const select = element.querySelector<HTMLSelectElement>("aurelius-atlas-ui-select select");
        const options = [...(select?.options ?? [])]
            .filter((option) => option.value !== "")
            .map((option) => option.textContent?.trim());

        expect(options).toEqual(["Collection", "Data Entity", "Dataset"]);
    });

    it("TAL-10: create mode opens the dialog empty and saves a create", async () => {
        const { element, httpMock, button, type, selectType, settle } = render("create");
        const navigate = vi.spyOn(TestBed.inject(Router), "navigate").mockResolvedValue(true);

        expect(element.querySelector<HTMLInputElement>("#type-alias-name")?.value).toBe("");
        selectType("Dataset");
        type("Kafka Stream");
        button(element.querySelector("[modal-footer]"), "Save")?.click();

        const request = httpMock.expectOne(URL);
        expect(request.request.method).toBe("POST");
        expect(request.request.body).toEqual({ typeName: "m4i_dataset", alias: "Kafka Stream" });
        request.flush({ aliases: [{ guid: "g-3", typeName: "m4i_dataset", alias: "Kafka Stream" }] });
        await settle();
        httpMock.expectOne(URL).flush({ aliases: ENTRIES });
        await settle();

        expect(navigate).toHaveBeenCalledWith([{ outlets: { editor: null } }]);
    });

    it("TAL-10: edit mode opens with the alias and saves a rename", async () => {
        const { element, httpMock, button, type, settle } = render("edit", GUID_1);
        const navigate = vi.spyOn(TestBed.inject(Router), "navigate").mockResolvedValue(true);

        expect(element.querySelector<HTMLInputElement>("#type-alias-name")?.value).toBe("Kafka Topic");
        type("Kafka Stream");
        button(element.querySelector("[modal-footer]"), "Save")?.click();

        const request = httpMock.expectOne(`${URL}/${GUID_1}`);
        expect(request.request.method).toBe("PUT");
        expect(request.request.body).toEqual({ alias: "Kafka Stream" });
        request.flush({ aliases: [{ ...ENTRIES[0], alias: "Kafka Stream" }] });
        await settle();
        httpMock.expectOne(URL).flush({ aliases: [{ ...ENTRIES[0], alias: "Kafka Stream" }, ENTRIES[1]] });
        await settle();

        expect(navigate).toHaveBeenCalledWith([{ outlets: { editor: null } }]);
    });

    it("DD-1053: edit mode with a missing GUID shows a not-found state and no write controls", async () => {
        const { element, httpMock, settle } = render("edit", GUID_MISSING);
        await settle();

        expect(element.querySelector("aurelius-atlas-webapp-type-alias-dialog")).toBeNull();
        expect(element.querySelector(".aurelius-type-alias-not-found")?.textContent).toContain(
            "The current alias is not in the vocabulary.",
        );
        expect(element.querySelector("#type-alias-name")).toBeNull();
        expect(element.querySelector("button.aurelius-type-alias-delete")).toBeNull();
        httpMock.expectNone(`${URL}/${GUID_MISSING}`);
    });

    it("DD-1052: a 409 create refusal shows the server's message", async () => {
        const { element, httpMock, button, type, selectType, settle } = render("create");
        const navigate = vi.spyOn(TestBed.inject(Router), "navigate").mockResolvedValue(true);

        selectType("Dataset");
        type("Kafka Stream");
        button(element.querySelector("[modal-footer]"), "Save")?.click();

        httpMock
            .expectOne(URL)
            .flush({ errorMessage: "Alias already exists in this base type" }, { status: 409, statusText: "Conflict" });
        await settle();

        expect(element.querySelector(".aurelius-type-alias-error")?.textContent).toContain(
            "Alias already exists in this base type",
        );
        expect(element.textContent).not.toContain("The alias could not be saved. Please try again.");
        expect(navigate).not.toHaveBeenCalled();
        httpMock.expectNone(URL);
    });

    it("DD-1052: a 400 rename refusal shows the server's message", async () => {
        const { element, httpMock, button, type, settle } = render("edit", GUID_1);
        const navigate = vi.spyOn(TestBed.inject(Router), "navigate").mockResolvedValue(true);

        type("Kafka Stream");
        button(element.querySelector("[modal-footer]"), "Save")?.click();

        httpMock
            .expectOne(`${URL}/${GUID_1}`)
            .flush(
                { errorMessage: "Alias must be at most 200 characters" },
                { status: 400, statusText: "Bad Request" },
            );
        await settle();

        expect(element.querySelector(".aurelius-type-alias-error")?.textContent).toContain(
            "Alias must be at most 200 characters",
        );
        expect(navigate).not.toHaveBeenCalled();
        httpMock.expectNone(URL);
    });

    it("DD-1052: a 409 delete refusal shows the server's message", async () => {
        const { fixture, element, httpMock, settle } = render("edit", GUID_1);
        const navigate = vi.spyOn(TestBed.inject(Router), "navigate").mockResolvedValue(true);
        const del = element.querySelector<HTMLButtonElement>("button.aurelius-type-alias-delete");

        del?.click();
        const directive = fixture.debugElement.query(By.directive(Holdable)).injector.get(Holdable);
        directive.held.emit(true);
        await settle();

        httpMock
            .expectOne(`${URL}/${GUID_1}`)
            .flush({ errorMessage: "Alias is still in use" }, { status: 409, statusText: "Conflict" });
        await settle();
        await settle();

        expect(element.querySelector(".aurelius-type-alias-error")?.textContent).toContain("Alias is still in use");
        expect(navigate).not.toHaveBeenCalled();
        httpMock.expectNone(URL);
    });

    it("TAL-10: an uppercase route GUID opens the entry and renames it (DD-1047)", async () => {
        const { element, httpMock, button, type, settle } = render("edit", GUID_1.toUpperCase());
        const navigate = vi.spyOn(TestBed.inject(Router), "navigate").mockResolvedValue(true);

        expect(element.querySelector<HTMLInputElement>("#type-alias-name")?.value).toBe("Kafka Topic");
        type("Kafka Stream");
        button(element.querySelector("[modal-footer]"), "Save")?.click();

        const request = httpMock.expectOne(`${URL}/${GUID_1.toUpperCase()}`);
        expect(request.request.method).toBe("PUT");
        expect(request.request.body).toEqual({ alias: "Kafka Stream" });
        request.flush({ aliases: [{ ...ENTRIES[0], alias: "Kafka Stream" }] });
        await settle();
        httpMock.expectOne(URL).flush({ aliases: [{ ...ENTRIES[0], alias: "Kafka Stream" }, ENTRIES[1]] });
        await settle();

        expect(navigate).toHaveBeenCalledWith([{ outlets: { editor: null } }]);
    });

    it("TAL-10: a completed Delete hold deletes the alias and closes the modal", async () => {
        const { fixture, element, httpMock, settle } = render("edit", GUID_1);
        const navigate = vi.spyOn(TestBed.inject(Router), "navigate").mockResolvedValue(true);
        const del = element.querySelector<HTMLButtonElement>("button.aurelius-type-alias-delete");
        expect(del).not.toBeNull();

        del?.click();
        const directive = fixture.debugElement.query(By.directive(Holdable)).injector.get(Holdable);
        directive.held.emit(true);
        await settle();

        const request = httpMock.expectOne(`${URL}/${GUID_1}`);
        expect(request.request.method).toBe("DELETE");
        request.flush(null, { status: 204, statusText: "No Content" });
        await settle();
        httpMock.expectOne(URL).flush({ aliases: [ENTRIES[1]] });
        await settle();

        expect(navigate).toHaveBeenCalledWith([{ outlets: { editor: null } }]);
    });

    it("TAL-10: the modal's X closes it and clears the editor outlet", async () => {
        const { element, settle } = render("create");
        const navigate = vi.spyOn(TestBed.inject(Router), "navigate").mockResolvedValue(true);

        element.querySelector<HTMLButtonElement>("dialog.aurelius-modal .modal-card-head .delete")?.click();
        await settle();

        expect(navigate).toHaveBeenCalledWith([{ outlets: { editor: null } }]);
    });
});
