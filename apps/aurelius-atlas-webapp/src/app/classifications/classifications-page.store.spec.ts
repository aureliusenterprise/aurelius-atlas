import { HttpErrorResponse, provideHttpClient } from "@angular/common/http";
import { HttpTestingController, provideHttpClientTesting } from "@angular/common/http/testing";
import { TestBed } from "@angular/core/testing";
import { AdminService, TypeDefsService } from "aurelius-atlas-data-access";
import { EMPTY, of } from "rxjs";

import { ClassificationNamesStore } from "../search/meta/classification-names.store";
import {
    CLASSIFICATION_SLICE_URL,
    METRICS_URL,
    TYPEDEF_HEADERS_URL,
    TYPEDEF_URL,
    TYPEDEFS_URL,
} from "../../testing/api";
import { provideFakeAppConfig } from "../../testing/config";
import { nameDisplay } from "../search/meta/type-display";
import { ClassificationsPageStore } from "./classifications-page.store";
import { entityTypeNames, failureMessage, OFFERED_ENTITY_TYPES, tagCounts } from "./classification-write";

/**
 * The Classifications page's state (CLD-05, CLD-08..CLD-10): the rows and
 * their counts, the bodies a create and a rename send, and the line a failed
 * write shows. The definitions are the root names store's, so a save here
 * refreshes the names every screen shows (CLD-02).
 */

const DEFINITIONS = [
    {
        guid: "g-b",
        name: "c_beta",
        description: "c_beta",
        typeVersion: "1.0",
        options: { "displayName.en-US": "Beta", "displayName.nl-NL": "Bèta", source: "model" },
        attributeDefs: [],
        superTypes: [],
        entityTypes: [],
    },
    { guid: "g-a", name: "c_alpha", options: { "displayName.en-US": "Alpha" } },
    { guid: "g-p", name: "PII" },
];

function setup() {
    TestBed.configureTestingModule({
        providers: [provideHttpClient(), provideHttpClientTesting(), provideFakeAppConfig(), ClassificationsPageStore],
    });

    return {
        store: TestBed.inject(ClassificationsPageStore),
        names: TestBed.inject(ClassificationNamesStore),
        httpMock: TestBed.inject(HttpTestingController),
    };
}

/** Answer the three reads of a load: the definitions, the metrics, and the headers. */
function answerLoad(httpMock: HttpTestingController, definitions: unknown[] = DEFINITIONS): void {
    httpMock.expectOne(CLASSIFICATION_SLICE_URL).flush({ classificationDefs: definitions });
    httpMock
        .expectOne(METRICS_URL)
        .flush({ data: { tag: { tagCount: 3, tagEntities: { c_beta: 4, PII: 1, broken: "x" } } } });
    httpMock.expectOne(TYPEDEF_HEADERS_URL).flush([{ name: "c_alpha" }, { name: "m4i_data_entity" }, {}]);
}

function loaded() {
    const context = setup();
    context.store.load();
    answerLoad(context.httpMock);

    return context;
}

describe("ClassificationsPageStore (CLD-05)", () => {
    it("CLD-05: one row per classification, sorted by its shown name, with its stored names and its count", () => {
        const { store } = loaded();

        expect(store.loaded()).toBe(true);
        expect(store.rows()).toEqual([
            { name: "c_alpha", shown: "Alpha", names: { "en-US": "Alpha" }, count: 0, entityTypes: [] },
            { name: "c_beta", shown: "Beta", names: { "en-US": "Beta", "nl-NL": "Bèta" }, count: 4, entityTypes: [] },
            { name: "PII", shown: "Has PII", names: {}, count: 1, entityTypes: [] },
        ]);
        expect([...store.typeNames()]).toEqual(["c_alpha", "m4i_data_entity"]);
    });

    it("CLD-07: the taken names are the other classifications' shown names, lower-cased", () => {
        const { store } = loaded();

        expect([...store.takenNames("en-US")].sort()).toEqual(["alpha", "beta", "has pii"]);
        expect([...store.takenNames("en-US", "c_beta")].sort()).toEqual(["alpha", "has pii"]);
        expect([...store.takenNames("nl-NL")].sort()).toEqual(["alpha", "bèta", "pii"]);
    });

    it("CLD-05: a failed metrics or headers read leaves the counts and names empty", () => {
        const { store, httpMock } = setup();
        store.load();
        httpMock.expectOne(CLASSIFICATION_SLICE_URL).flush({ classificationDefs: DEFINITIONS });
        httpMock.expectOne(METRICS_URL).flush("no", { status: 500, statusText: "Server Error" });
        httpMock.expectOne(TYPEDEF_HEADERS_URL).flush("no", { status: 500, statusText: "Server Error" });

        expect(store.rows().map((row) => row.count)).toEqual([0, 0, 0]);
        expect(store.typeNames().size).toBe(0);
    });
});

describe("ClassificationsPageStore writes (CLD-08..CLD-10)", () => {
    it("CLD-08: a create sends the name, the names as options, and nothing else; then reads again", async () => {
        const { store, httpMock } = loaded();

        const created = store.create("c_new", { "en-US": " New ", "nl-NL": "" });
        expect(store.busy()).toBe(true);
        const request = httpMock.expectOne(TYPEDEFS_URL);
        expect(request.request.method).toBe("POST");
        expect(request.request.body).toEqual({
            classificationDefs: [
                {
                    name: "c_new",
                    options: { "displayName.en-US": "New" },
                    attributeDefs: [],
                    superTypes: [],
                    entityTypes: [],
                },
            ],
        });
        request.flush({ classificationDefs: [] });

        expect(await created).toBe(true);
        expect(store.busy()).toBe(false);
        answerLoad(httpMock);
        httpMock.verify();
    });

    it("CLD-09, DD-1003: a rename sends the definition as read, with only its names changed", async () => {
        const { store, httpMock } = loaded();

        const renamed = store.rename("c_beta", { "en-US": "Gamma", "nl-NL": "" });
        const request = httpMock.expectOne(TYPEDEFS_URL);
        expect(request.request.method).toBe("PUT");
        expect(request.request.body).toEqual({
            classificationDefs: [
                {
                    ...DEFINITIONS[0],
                    options: { source: "model", "displayName.en-US": "Gamma" },
                },
            ],
        });
        request.flush({ classificationDefs: [] });

        expect(await renamed).toBe(true);
        answerLoad(httpMock);
    });

    it("CLD-09: a rename of a classification the last read did not have sends nothing", async () => {
        const { store, httpMock } = loaded();

        expect(await store.rename("c_gone", { "en-US": "Gone" })).toBe(false);
        httpMock.expectNone(TYPEDEFS_URL);
    });

    it("CLD-10: a delete goes by name; a 409 says the classification is still in use", async () => {
        const { store, httpMock } = loaded();

        const removed = store.remove("c_beta");
        const request = httpMock.expectOne(`${TYPEDEF_URL}c_beta`);
        expect(request.request.method).toBe("DELETE");
        request.flush(
            { errorCode: "ATLAS-409-00-002", errorMessage: "Given type c_beta has references" },
            { status: 409, statusText: "Conflict" },
        );

        expect(await removed).toBe(false);
        expect(store.error()).toContain("still in use");
        httpMock.expectNone(CLASSIFICATION_SLICE_URL);

        store.dismissError();
        expect(store.error()).toBeUndefined();
    });

    it("CLD-10: a delete that succeeds reads the page again", async () => {
        const { store, httpMock } = loaded();

        const removed = store.remove("c_alpha");
        httpMock.expectOne(`${TYPEDEF_URL}c_alpha`).flush(null, { status: 204, statusText: "No Content" });

        expect(await removed).toBe(true);
        answerLoad(httpMock, DEFINITIONS.slice(0, 1));
        expect(store.rows().map((row) => row.name)).toEqual(["c_beta"]);
    });

    it("CLD-10: a door that completes without emitting is a failure, not a success", async () => {
        TestBed.resetTestingModule();
        const getTypedefs = vi.fn(() => of({ classificationDefs: [] }));
        TestBed.configureTestingModule({
            providers: [
                provideFakeAppConfig(),
                ClassificationsPageStore,
                {
                    provide: TypeDefsService,
                    useValue: {
                        deleteTypedefByName: () => EMPTY,
                        getTypedefs,
                        getTypedefHeaders: () => of([]),
                    },
                },
                { provide: AdminService, useValue: { metrics: () => of({ data: {} }) } },
            ],
        });
        const store = TestBed.inject(ClassificationsPageStore);

        expect(await store.remove("c_beta")).toBe(false);
        expect(store.error()).toContain("could not be saved");
        expect(store.busy()).toBe(false);
        // A failed write reads nothing again.
        expect(getTypedefs).not.toHaveBeenCalled();
    });
});

describe("failureMessage (CLD-10)", () => {
    it("CLD-10: names a 409 as in use, shows a client error's own message, and a general line otherwise", () => {
        expect(failureMessage(new HttpErrorResponse({ status: 409 }))).toContain("still in use");
        expect(
            failureMessage(new HttpErrorResponse({ status: 400, error: { errorMessage: "Type name is invalid" } })),
        ).toBe("Type name is invalid");
        expect(failureMessage(new HttpErrorResponse({ status: 403 }))).toContain("could not be saved");
        expect(failureMessage(new HttpErrorResponse({ status: 500, error: { errorMessage: "x" } }))).toContain(
            "could not be saved",
        );
        expect(failureMessage(new Error("bug"))).toContain("could not be saved");
    });
});

describe("tagCounts (CLD-05)", () => {
    it("CLD-05: reads tag.tagEntities, numbers only, and nothing when absent", () => {
        expect(tagCounts({ tag: { tagEntities: { a: 2, b: "x" } } })).toEqual({ a: 2 });
        expect(tagCounts({ tag: {} })).toEqual({});
        expect(tagCounts(null)).toEqual({});
    });
});

describe("entityTypeNames (CLD-19)", () => {
    it("CLD-19: offers the nine data dictionary types the tenant has, each once, sorted by shown name", () => {
        const names = entityTypeNames([
            { name: "m4i_person", category: "ENTITY" },
            { name: "PII", category: "CLASSIFICATION" },
            { name: "m4i_dataset", category: "ENTITY" },
            { name: "m4i_dataset", category: "ENTITY" },
            { name: "DataSet", category: "ENTITY" },
            { name: "m4i_kafka_topic", category: "ENTITY" },
            { name: null, category: "ENTITY" },
            { name: "m4i_field", category: "ENTITY" },
        ]);
        const sorted = ["m4i_person", "m4i_dataset", "m4i_field"].sort(
            (a, b) => nameDisplay(a).localeCompare(nameDisplay(b)) || a.localeCompare(b),
        );

        expect(names).toEqual(sorted);
        expect([...OFFERED_ENTITY_TYPES]).toHaveLength(9);
    });
});

describe("failureMessage (CLD-20)", () => {
    it("CLD-20: the entity types' refusal has its own line, apart from a delete's 409", () => {
        const refused = new HttpErrorResponse({
            status: 409,
            error: { errorCode: "AURELIUS-409-00-002", errorMessage: "Classification x is attached to 2 entities" },
        });
        const inUse = new HttpErrorResponse({ status: 409, error: { errorCode: "ATLAS-409-00-002" } });

        expect(failureMessage(refused)).toContain("Entities of a type this list leaves out");
        expect(failureMessage(inUse)).toContain("still in use");
    });
});
