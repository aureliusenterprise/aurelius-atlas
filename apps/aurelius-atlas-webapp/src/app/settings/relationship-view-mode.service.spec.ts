/**
 * The relationship view mode's owner (SPL-18, DD-1084): a browser-local
 * preference the settings panel writes and an open details page reads. Cards
 * is the default; a missing, malformed, or invalid stored value falls back to
 * Cards, and every set persists through the settings storage seam.
 */
import { TestBed } from "@angular/core/testing";

import { RELATIONSHIP_VIEW_MODES, RelationshipViewModeService } from "./relationship-view-mode.service";
import { RELATIONSHIP_VIEW_MODE_KEY } from "./user-preference";

describe("RelationshipViewModeService (SPL-18)", () => {
    beforeEach(() => localStorage.clear());
    afterEach(() => localStorage.clear());

    const service = () => TestBed.inject(RelationshipViewModeService);

    it("defaults to Cards and offers Cards and Table (SPL-18)", () => {
        expect(RELATIONSHIP_VIEW_MODES).toEqual(["cards", "table"]);
        expect(service().mode()).toBe("cards");
    });

    it("reads a valid stored mode at construction (SPL-18)", () => {
        localStorage.setItem(RELATIONSHIP_VIEW_MODE_KEY, JSON.stringify("table"));

        expect(service().mode()).toBe("table");
    });

    it("falls back to Cards for a malformed stored value (SPL-18)", () => {
        localStorage.setItem(RELATIONSHIP_VIEW_MODE_KEY, "{not json");

        expect(service().mode()).toBe("cards");
    });

    it("falls back to Cards for each invalid stored value (SPL-18)", () => {
        for (const stored of ["list", 3, null, true, {}, ["table"]]) {
            localStorage.setItem(RELATIONSHIP_VIEW_MODE_KEY, JSON.stringify(stored));
            TestBed.resetTestingModule();

            expect(service().mode()).toBe("cards");
        }
    });

    it("persists the chosen mode under the browser-scoped key (SPL-18)", () => {
        const svc = service();

        svc.set("table");

        expect(svc.mode()).toBe("table");
        expect(localStorage.getItem(RELATIONSHIP_VIEW_MODE_KEY)).toBe(JSON.stringify("table"));
    });
});
