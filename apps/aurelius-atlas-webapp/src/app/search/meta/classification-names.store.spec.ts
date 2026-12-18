import { provideHttpClient } from "@angular/common/http";
import { HttpTestingController, provideHttpClientTesting } from "@angular/common/http/testing";
import { LOCALE_ID } from "@angular/core";
import { TestBed } from "@angular/core/testing";

import { CLASSIFICATION_SLICE_URL } from "../../../testing/api";
import { provideFakeAppConfig } from "../../../testing/config";
import { ClassificationNamesStore, storedName } from "./classification-names.store";
import { catalogueName } from "./type-display";

/**
 * The shown name of a classification (CLD-01, CLD-02, DD-1008): the stored
 * name for the active locale, else the build-time catalogue's, else the stored
 * English name, else the raw name; read once per page load and again on
 * refresh, and forgotten on clear (CLD-12).
 */

const DEFINITIONS = {
    classificationDefs: [
        { name: "c_both", options: { "displayName.en-US": "Sensitive", "displayName.nl-NL": "Gevoelig" } },
        { name: "c_english", options: { "displayName.en-US": "Only English", other: "kept" } },
        { name: "PII", options: { "displayName.en-US": "Personal data" } },
        { name: "c_blank", options: { "displayName.en-US": "  " } },
        { name: "c_none" },
    ],
};

function setup(locale = "en-US") {
    TestBed.configureTestingModule({
        providers: [
            provideHttpClient(),
            provideHttpClientTesting(),
            provideFakeAppConfig(),
            { provide: LOCALE_ID, useValue: locale },
        ],
    });

    return { store: TestBed.inject(ClassificationNamesStore), httpMock: TestBed.inject(HttpTestingController) };
}

function loaded(locale = "en-US") {
    const context = setup(locale);
    context.store.ensureLoaded();
    context.httpMock.expectOne(CLASSIFICATION_SLICE_URL).flush(DEFINITIONS);

    return context;
}

describe("storedName (CLD-01)", () => {
    it("CLD-01: reads the displayName.<locale> option, trimmed, and nothing for a blank or missing one", () => {
        expect(storedName({ options: { "displayName.nl-NL": " Gevoelig " } }, "nl-NL")).toBe("Gevoelig");
        expect(storedName({ options: { "displayName.nl-NL": "  " } }, "nl-NL")).toBeUndefined();
        expect(storedName({ options: null }, "nl-NL")).toBeUndefined();
        expect(storedName(undefined, "nl-NL")).toBeUndefined();
    });
});

describe("ClassificationNamesStore (CLD-02, DD-1008)", () => {
    it("CLD-02: shows the stored name for the active locale first", () => {
        const { store } = loaded("nl-NL");

        expect(store.display("c_both")).toBe("Gevoelig");
    });

    it("CLD-02: a stored name wins over the catalogue's", () => {
        const { store } = loaded("en-US");

        expect(store.display("PII")).toBe("Personal data");
    });

    it("CLD-02: without a stored name for the locale, the catalogue's comes before the stored English name", () => {
        const { store } = loaded("nl-NL");

        // The Dutch build's catalogue is the English one under test: PII has no Dutch stored name.
        expect(store.display("PII")).toBe("Has PII");
    });

    it("CLD-02: without a stored or catalogue name, the stored English name, else the raw name", () => {
        const { store } = loaded("nl-NL");

        expect(store.display("c_english")).toBe("Only English");
        expect(store.display("c_blank")).toBe("c_blank");
        expect(store.display("c_none")).toBe("c_none");
        expect(store.display("never_read")).toBe("never_read");
    });

    it("CLD-02: shows a name in another locale without the catalogue, which speaks only the active one", () => {
        const { store } = loaded("en-US");

        expect(store.display("c_both", "nl-NL")).toBe("Gevoelig");
        expect(store.display("c_english", "nl-NL")).toBe("Only English");
        expect(store.display("PII", "nl-NL")).toBe("Personal data");
        expect(store.display("key_data", "nl-NL")).toBe("key_data");
    });

    it("CLD-02: before the read answers, shows the catalogue's name, else the raw one", () => {
        const { store, httpMock } = setup();
        store.ensureLoaded();

        expect(store.loaded()).toBe(false);
        expect(store.display("PII")).toBe("Has PII");
        expect(store.display("c_both")).toBe("c_both");
        httpMock.expectOne(CLASSIFICATION_SLICE_URL).flush(DEFINITIONS);
        expect(store.loaded()).toBe(true);
        expect(store.display("c_both")).toBe("Sensitive");
    });

    it("CLD-02: reads once per page load, and again on refresh", () => {
        const { store, httpMock } = loaded();

        store.ensureLoaded();
        httpMock.expectNone(CLASSIFICATION_SLICE_URL);
        store.refresh();
        httpMock
            .expectOne(CLASSIFICATION_SLICE_URL)
            .flush({ classificationDefs: [{ name: "c_both", options: { "displayName.en-US": "Renamed" } }] });

        expect(store.display("c_both")).toBe("Renamed");
        expect(store.definition("c_both")?.options).toEqual({ "displayName.en-US": "Renamed" });
        httpMock.verify();
    });

    it("CLD-02: a failed read keeps the last answer", () => {
        const { store, httpMock } = loaded();

        store.refresh();
        httpMock.expectOne(CLASSIFICATION_SLICE_URL).flush("boom", { status: 500, statusText: "Server Error" });

        expect(store.display("c_both")).toBe("Sensitive");
        expect(store.definitions()).toHaveLength(5);
    });

    it("CCH-04: a read started before clear does not repopulate the names", () => {
        const { store, httpMock } = setup();
        store.ensureLoaded();
        const request = httpMock.expectOne(CLASSIFICATION_SLICE_URL);

        store.clear();
        request.flush(DEFINITIONS);

        expect(store.definitions()).toEqual([]);
        expect(store.loaded()).toBe(false);
        expect(store.display("c_both")).toBe("c_both");
        httpMock.verify();
    });

    it("CLD-12: clear forgets the names, and the next ensureLoaded reads again", () => {
        const { store, httpMock } = loaded();

        store.clear();

        expect(store.definitions()).toEqual([]);
        expect(store.loaded()).toBe(false);
        expect(store.display("c_both")).toBe("c_both");
        store.ensureLoaded();
        httpMock.expectOne(CLASSIFICATION_SLICE_URL).flush(DEFINITIONS);
        httpMock.verify();
    });
});

describe("ClassificationNamesStore.searchNames (CLD-17)", () => {
    it("CLD-17: answers the raw name and the stored name of every language, each once", () => {
        const { store } = loaded("nl-NL");

        expect([...store.searchNames("c_both")].sort()).toEqual(["Gevoelig", "Sensitive", "c_both"]);
    });

    it("CLD-17: leaves out the other options and a blank name", () => {
        const { store } = loaded();

        expect(store.searchNames("c_english")).toEqual(["c_english", "Only English"]);
        expect(store.searchNames("c_blank")).toEqual(["c_blank"]);
    });

    it("CLD-17: adds the catalogue's name, and knows an unread name by itself alone", () => {
        const { store } = loaded();

        const catalogue = catalogueName("PII");
        expect(store.searchNames("PII")).toEqual([
            ...new Set(["PII", "Personal data", ...(catalogue === undefined ? [] : [catalogue])]),
        ]);
        expect(store.searchNames("c_unknown")).toEqual(["c_unknown"]);
    });
});
