import { provideHttpClient } from "@angular/common/http";
import { HttpTestingController, provideHttpClientTesting } from "@angular/common/http/testing";
import { TestBed } from "@angular/core/testing";

import { provideFakeAppConfig } from "../../../testing/config";
import { TypeAliasesStore } from "./type-aliases.store";

/**
 * The root type alias vocabulary store (7.73, TAL-08): the read, the refresh
 * after a write, and the clear on sign-out.
 */

const URL = "/api/aurelius/v1/type-aliases";

function setup() {
    TestBed.configureTestingModule({
        providers: [provideHttpClient(), provideHttpClientTesting(), provideFakeAppConfig()],
    });

    return { store: TestBed.inject(TypeAliasesStore), httpMock: TestBed.inject(HttpTestingController) };
}

describe("TypeAliasesStore (7.73)", () => {
    const entry = { guid: "g-1", typeName: "m4i_dataset", alias: "Kafka Topic" };

    it("TAL-08: reads the aliases once and answers them", () => {
        const { store, httpMock } = setup();

        store.ensureLoaded();
        store.ensureLoaded();
        httpMock.expectOne(URL).flush({ aliases: [entry] });

        expect(store.loaded()).toBe(true);
        expect(store.aliases()).toEqual([entry]);
    });

    it("TAL-08: a create refreshes the list", async () => {
        const { store, httpMock } = setup();
        store.ensureLoaded();
        httpMock.expectOne(URL).flush({ aliases: [] });

        const created = store.create("m4i_dataset", "Kafka Topic");
        const request = httpMock.expectOne(URL);
        expect(request.request.method).toBe("POST");
        request.flush({ aliases: [entry] });
        await created;
        httpMock.expectOne(URL).flush({ aliases: [entry] });

        expect(store.aliases()).toEqual([entry]);
    });

    it("TAL-10: a rename refreshes the list", async () => {
        const { store, httpMock } = setup();
        store.ensureLoaded();
        httpMock.expectOne(URL).flush({ aliases: [entry] });

        const renamed = store.rename("g-1", "Kafka Stream");
        const request = httpMock.expectOne(`${URL}/g-1`);
        expect(request.request.method).toBe("PUT");
        request.flush({ aliases: [{ ...entry, alias: "Kafka Stream" }] });
        await renamed;
        httpMock.expectOne(URL).flush({ aliases: [{ ...entry, alias: "Kafka Stream" }] });

        expect(store.aliases()).toEqual([{ ...entry, alias: "Kafka Stream" }]);
    });

    it("DD-1052: a failed write rethrows and does not refresh the list", async () => {
        const { store, httpMock } = setup();
        store.ensureLoaded();
        httpMock.expectOne(URL).flush({ aliases: [] });

        const created = store.create("m4i_dataset", "Kafka Topic");
        httpMock
            .expectOne(URL)
            .flush({ errorMessage: "Alias already exists" }, { status: 409, statusText: "Conflict" });

        await expect(created).rejects.toMatchObject({ status: 409 });
        httpMock.expectNone(URL);
        expect(store.aliases()).toEqual([]);
    });

    it("TAL-08: clear empties the store and drops an in-flight read", () => {
        const { store, httpMock } = setup();
        store.ensureLoaded();
        const request = httpMock.expectOne(URL);

        store.clear();
        request.flush({ aliases: [entry] });

        expect(store.aliases()).toEqual([]);
        expect(store.loaded()).toBe(false);
    });
});
