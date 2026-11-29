import { describe, expect, it } from "vitest";

import * as barrel from "./index";

/**
 * The lineage feature's public surface (LGY-07, DD-884/DD-926): the barrel is
 * the boundary `search/` may lean on, and 22.4 swapped its store name without
 * widening it. A test on the export list is the cheapest pin: the purity gate
 * stops `search/` reaching into the feature, and this stops the feature
 * handing out more names than it meant to (the routed quickview, the diagram,
 * and the AR3 parsers stay internals).
 */
describe("Lineage barrel (LGY-07, DD-884)", () => {
    it("LGY-07: the barrel exports the box and the read store, and nothing else", () => {
        expect(Object.keys(barrel).sort()).toEqual(["LineageModel", "LineageReadState"]);
    });
});
