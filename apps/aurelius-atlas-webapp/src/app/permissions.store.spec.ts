import { provideHttpClient } from "@angular/common/http";
import { HttpTestingController, provideHttpClientTesting } from "@angular/common/http/testing";
import { TestBed } from "@angular/core/testing";

import { PERMISSIONS_URL } from "../testing/api";
import { APP_CONFIG } from "./tokens";
import { PermissionsStore } from "./permissions.store";

/**
 * Whether the person manages classifications (CLD-14, DD-1009): one read of the
 * server's answer, shared by every caller, "may not" until it is in and on any
 * failure, and forgotten on sign-out (CLD-12). Who may is the server's rule.
 */

function setup() {
    TestBed.configureTestingModule({
        providers: [
            provideHttpClient(),
            provideHttpClientTesting(),
            { provide: APP_CONFIG, useValue: { apiBaseUrl: "/api" } },
        ],
    });
    return { store: TestBed.inject(PermissionsStore), httpMock: TestBed.inject(HttpTestingController) };
}

describe("PermissionsStore (CLD-14)", () => {
    it("CLD-14: reads the answer once, however many callers wait on it", async () => {
        const { store, httpMock } = setup();

        const first = store.ensureLoaded();
        const second = store.ensureLoaded();
        expect(store.manageClassifications()).toBe(false);
        httpMock.expectOne(PERMISSIONS_URL).flush({ manageClassifications: true });
        await Promise.all([first, second]);

        expect(store.manageClassifications()).toBe(true);
        httpMock.verify();
    });

    it("CLD-14: a refused read counts as may not", async () => {
        const { store, httpMock } = setup();

        const loaded = store.ensureLoaded();
        httpMock.expectOne(PERMISSIONS_URL).flush({}, { status: 401, statusText: "Unauthorized" });
        await loaded;

        expect(store.manageClassifications()).toBe(false);
    });

    it("CLD-12: clear forgets the answer, and the next caller reads again", async () => {
        const { store, httpMock } = setup();
        const loaded = store.ensureLoaded();
        httpMock.expectOne(PERMISSIONS_URL).flush({ manageClassifications: true });
        await loaded;

        store.clear();

        expect(store.manageClassifications()).toBe(false);
        void store.ensureLoaded();
        httpMock.expectOne(PERMISSIONS_URL).flush({ manageClassifications: false });
        httpMock.verify();
    });
});
