import { EntityView } from "../atlas/atlas-view";
import { EntityViewCache } from "./entity-view-cache";

/**
 * The cache's own cases (CCH-01 to CCH-03): the owner of the map, its cap, its
 * order, and the clear. The door's cases stay in `view-entity.service.spec.ts`,
 * which now proves the same memory through the service.
 */

const view = (guid: string): EntityView => ({
    guid,
    typeName: "m4i_data_entity",
    displayText: `Entity ${guid}`,
    status: "ACTIVE",
    stale: false,
});

describe("EntityViewCache (CCH-01, DD-915)", () => {
    let cache: EntityViewCache;

    beforeEach(() => {
        cache = new EntityViewCache();
    });

    it("CCH-01: remembers a view and answers it by guid", () => {
        cache.remember(view("e-1"));

        expect(cache.get("e-1")).toEqual(view("e-1"));
        expect(cache.get("e-2")).toBeUndefined();
    });

    it("CCH-02: keeps its last fifty views, the oldest making room (VDR-07, DD-605)", () => {
        for (let index = 0; index < 51; index += 1) {
            cache.remember(view(`g-${index}`));
        }

        expect(cache.get("g-50")).toEqual(view("g-50")); // the freshest stays
        expect(cache.get("g-0")).toBeUndefined(); // the first fell out of the fifty
        expect(cache.get("g-1")).toEqual(view("g-1"));
    });

    it("CCH-02: a re-read moves its view to the front, so it is no longer the oldest (VDR-07)", () => {
        for (let index = 0; index < 50; index += 1) {
            cache.remember(view(`g-${index}`));
        }

        cache.remember(view("g-0")); // the oldest, read again
        cache.remember(view("g-50")); // one past the cap

        expect(cache.get("g-0")).toEqual(view("g-0"));
        expect(cache.get("g-1")).toBeUndefined(); // the next oldest paid
    });

    it("CCH-02: a re-read keeps one entry, not two", () => {
        cache.remember(view("e-1"));
        cache.remember({ ...view("e-1"), displayText: "Renamed" });

        expect(cache.get("e-1")?.displayText).toBe("Renamed");

        cache.evict("e-1");
        expect(cache.get("e-1")).toBeUndefined();
    });

    it("CCH-02: evicting a guid the cache does not hold changes nothing (VDR-07)", () => {
        cache.remember(view("e-1"));

        cache.evict("nope");

        expect(cache.get("e-1")).toEqual(view("e-1"));
    });

    it("CCH-03: clear empties the cache, so nothing is answered from memory", () => {
        cache.remember(view("e-1"));
        cache.remember(view("e-2"));

        cache.clear();

        expect(cache.get("e-1")).toBeUndefined();
        expect(cache.get("e-2")).toBeUndefined();
    });

    it("CCH-03: a view read after the clear is remembered again", () => {
        cache.remember(view("e-1"));
        cache.clear();
        cache.remember(view("e-1"));

        expect(cache.get("e-1")).toEqual(view("e-1"));
    });
});
