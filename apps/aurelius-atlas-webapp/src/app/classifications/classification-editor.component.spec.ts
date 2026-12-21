import { provideHttpClient } from "@angular/common/http";
import { HttpTestingController, provideHttpClientTesting } from "@angular/common/http/testing";
import { TestBed } from "@angular/core/testing";
import { By } from "@angular/platform-browser";
import { ActivatedRoute, Router, provideRouter } from "@angular/router";
import { Holdable } from "aurelius-atlas-ui";
import { of } from "rxjs";

import {
    CLASSIFICATION_SLICE_URL,
    METRICS_URL,
    TYPEDEF_HEADERS_URL,
    TYPEDEF_URL,
    TYPEDEFS_URL,
} from "../../testing/api";
import { provideFakeAppConfig } from "../../testing/config";
import { ClassificationEditorStore } from "./classification-editor.store";
import { ClassificationEditor } from "./classification-editor.component";

/**
 * The routed classification editor (7.71): the create and edit dialog in the
 * `editor` aux outlet, its inputs from the route and the root names store,
 * and its save and close paths.
 */

const DEFINITIONS = [
    { guid: "g-b", name: "c_beta", options: { "displayName.en-US": "Beta", "displayName.nl-NL": "Bèta" } },
    { guid: "g-a", name: "c_alpha", options: { "displayName.en-US": "Alpha" }, entityTypes: ["m4i_generic_process"] },
];

function render(mode: "create" | "edit", name = "", answerNames = true) {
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
                    paramMap: of({ get: (key: string) => (key === "name" ? name : null) }),
                },
            },
        ],
    });
    const fixture = TestBed.createComponent(ClassificationEditor);
    const httpMock = TestBed.inject(HttpTestingController);
    const names = httpMock.expectOne(CLASSIFICATION_SLICE_URL);
    if (answerNames) {
        names.flush({ classificationDefs: DEFINITIONS });
    }
    httpMock.expectOne(METRICS_URL).flush({ data: { tag: { tagEntities: { c_beta: 3 } } } });
    httpMock.expectOne(TYPEDEF_HEADERS_URL).flush([
        { name: "c_alpha", category: "CLASSIFICATION" },
        { name: "c_beta", category: "CLASSIFICATION" },
        { name: "m4i_generic_process", category: "ENTITY" },
        { name: "m4i_dataset", category: "ENTITY" },
    ]);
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
    const type = (id: string, value: string) => {
        const input = element.querySelector<HTMLInputElement>(`#${id}`);
        if (input === null) {
            throw new Error(`no field ${id}`);
        }
        input.value = value;
        input.dispatchEvent(new Event("input"));
        fixture.detectChanges();
    };

    return { fixture, element, httpMock, names, button, type, settle };
}

describe("ClassificationEditor (7.71)", () => {
    it("APN-05: create mode opens the dialog with empty names and saves a create", async () => {
        const { element, httpMock, button, type, settle } = render("create");
        const navigate = vi.spyOn(TestBed.inject(Router), "navigate").mockResolvedValue(true);

        expect(element.querySelector<HTMLInputElement>("#classification-name-en-US")?.value).toBe("");
        type("classification-name-en-US", "Gamma");
        button(element.querySelector("[modal-footer]"), "Save")?.click();

        const request = httpMock.expectOne(TYPEDEFS_URL);
        expect(request.request.method).toBe("POST");
        expect(request.request.body.classificationDefs[0].name).toBe("gamma");
        request.flush({ classificationDefs: [] });
        await settle();

        expect(navigate).toHaveBeenCalledWith([{ outlets: { editor: null } }]);
    });

    it("APN-05: edit mode opens the dialog with the stored names and saves a rename", async () => {
        const { element, httpMock, button, type, settle } = render("edit", "c_beta");
        const navigate = vi.spyOn(TestBed.inject(Router), "navigate").mockResolvedValue(true);

        expect(element.querySelector<HTMLInputElement>("#classification-name-en-US")?.value).toBe("Beta");
        expect(element.querySelector<HTMLInputElement>("#classification-name-nl-NL")?.value).toBe("Bèta");
        type("classification-name-en-US", "Gamma");
        button(element.querySelector("[modal-footer]"), "Save")?.click();

        const request = httpMock.expectOne(TYPEDEFS_URL);
        expect(request.request.method).toBe("PUT");
        expect(request.request.body.classificationDefs[0]).toEqual({
            ...DEFINITIONS[0],
            options: { "displayName.en-US": "Gamma", "displayName.nl-NL": "Bèta" },
            entityTypes: [],
        });
        request.flush({ classificationDefs: [] });
        await settle();

        expect(navigate).toHaveBeenCalledWith([{ outlets: { editor: null } }]);
    });

    it("APN-05, CLD-09: a deep link waits for the names and opens with the stored names and entity types", async () => {
        const { element, names, settle } = render("edit", "c_alpha", false);

        expect(element.querySelector("aurelius-atlas-webapp-classification-dialog")).toBeNull();

        names.flush({ classificationDefs: DEFINITIONS });
        await settle();

        expect(element.querySelector<HTMLInputElement>("#classification-name-en-US")?.value).toBe("Alpha");
        expect(element.querySelector(".aurelius-editor-tag")?.textContent).toContain("Generic Process");
    });

    it("CLD-09: rename works on a deep link without first visiting the Classifications tab", async () => {
        const { element, httpMock, names, button, type, settle } = render("edit", "c_beta", false);
        const navigate = vi.spyOn(TestBed.inject(Router), "navigate").mockResolvedValue(true);

        names.flush({ classificationDefs: DEFINITIONS });
        await settle();
        type("classification-name-en-US", "Gamma");
        button(element.querySelector("[modal-footer]"), "Save")?.click();

        const request = httpMock.expectOne(TYPEDEFS_URL);
        expect(request.request.method).toBe("PUT");
        expect(request.request.body.classificationDefs[0]).toEqual({
            ...DEFINITIONS[0],
            options: { "displayName.en-US": "Gamma", "displayName.nl-NL": "Bèta" },
            entityTypes: [],
        });
        request.flush({ classificationDefs: [] });
        await settle();

        expect(navigate).toHaveBeenCalledWith([{ outlets: { editor: null } }]);
        httpMock.expectOne(CLASSIFICATION_SLICE_URL).flush({ classificationDefs: DEFINITIONS });
        httpMock.expectOne(METRICS_URL).flush({ data: { tag: { tagEntities: {} } } });
        httpMock.expectOne(TYPEDEF_HEADERS_URL).flush([]);
    });

    it("CLD-09: rename returns false when the names observable completes without loading", async () => {
        const { fixture, httpMock } = render("edit", "c_beta", false);
        const store = fixture.debugElement.injector.get(ClassificationEditorStore);
        const renamed = store.rename("c_beta", { "en-US": "Gamma", "nl-NL": "Bèta" }, []);
        fixture.destroy();
        TestBed.resetTestingModule();

        httpMock.expectNone(TYPEDEFS_URL);
        expect(await renamed).toBe(false);
    });

    it("CLD-09: rename waits for an unloaded names store before writing", async () => {
        const { fixture, httpMock, names, settle } = render("edit", "c_beta", false);
        const store = fixture.debugElement.injector.get(ClassificationEditorStore);
        const renamed = store.rename("c_beta", { "en-US": "Gamma", "nl-NL": "Bèta" }, []);

        httpMock.expectNone(TYPEDEFS_URL);
        names.flush({ classificationDefs: DEFINITIONS });
        await settle();

        const request = httpMock.expectOne(TYPEDEFS_URL);
        expect(request.request.method).toBe("PUT");
        expect(request.request.body.classificationDefs[0]).toEqual({
            ...DEFINITIONS[0],
            options: { "displayName.en-US": "Gamma", "displayName.nl-NL": "Bèta" },
            entityTypes: [],
        });
        request.flush({ classificationDefs: [] });
        await settle();

        expect(await renamed).toBe(true);
        httpMock.expectOne(CLASSIFICATION_SLICE_URL).flush({ classificationDefs: DEFINITIONS });
        httpMock.expectOne(METRICS_URL).flush({ data: { tag: { tagEntities: {} } } });
        httpMock.expectOne(TYPEDEF_HEADERS_URL).flush([]);
    });

    it("CLD-10: edit mode shows Delete, disabled while entities carry the classification, with the reason beside it", async () => {
        const { element } = render("edit", "c_beta");
        const del = element.querySelector<HTMLButtonElement>("button.aurelius-classification-delete");

        expect(del).not.toBeNull();
        expect(del?.disabled).toBe(true);
        expect(del?.title).toBe("Carried by 3 entities");
        expect(element.querySelector(".aurelius-classification-delete-reason")?.textContent?.trim()).toBe(
            "Carried by 3 entities",
        );
    });

    it("CLD-10: create mode shows no Delete button", () => {
        const { element } = render("create");

        expect(element.querySelector("button.aurelius-classification-delete")).toBeNull();
    });

    it("CLD-10: a completed Delete hold deletes the classification and closes the modal", async () => {
        const { fixture, element, httpMock, settle } = render("edit", "c_alpha");
        const navigate = vi.spyOn(TestBed.inject(Router), "navigate").mockResolvedValue(true);
        const del = element.querySelector<HTMLButtonElement>("button.aurelius-classification-delete");
        expect(del?.disabled).toBe(false);

        del?.click();
        const directive = fixture.debugElement.query(By.directive(Holdable)).injector.get(Holdable);
        directive.held.emit(true);
        await settle();

        const request = httpMock.expectOne(`${TYPEDEF_URL}c_alpha`);
        expect(request.request.method).toBe("DELETE");
        request.flush(null, { status: 204, statusText: "No Content" });
        await settle();
        httpMock.expectOne(CLASSIFICATION_SLICE_URL).flush({ classificationDefs: DEFINITIONS.slice(0, 1) });
        httpMock.expectOne(METRICS_URL).flush({ data: { tag: { tagEntities: {} } } });
        httpMock.expectOne(TYPEDEF_HEADERS_URL).flush([]);
        await settle();

        expect(navigate).toHaveBeenCalledWith([{ outlets: { editor: null } }]);
    });

    it("APN-05: the modal's X closes it and clears the editor outlet", async () => {
        const { element, settle } = render("create");
        const navigate = vi.spyOn(TestBed.inject(Router), "navigate").mockResolvedValue(true);

        element.querySelector<HTMLButtonElement>("dialog.aurelius-modal .modal-card-head .delete")?.click();
        await settle();

        expect(navigate).toHaveBeenCalledWith([{ outlets: { editor: null } }]);
    });
});
