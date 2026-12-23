import { HttpErrorResponse } from "@angular/common/http";

import {
    boundsOf,
    differs,
    factorsOf,
    fieldKeys,
    fieldProblem,
    failureMessages,
    formOf,
    numberOf,
    tierName,
    tierTypes,
    valueOf,
} from "./search-ranking-form";

/**
 * The Search ranking form's pure helpers (16.9b): the bounds and checks of
 * RNK-02 (RKW-05), the tier names (RKW-03), and the failure lines (RKW-02,
 * RKW-06).
 */

const DEFAULTS = {
    tierMultipliers: { "1": 1, "2": 0.7, "3": 0.4, "4": 0.1 },
    textWeight: 1,
    exactNameBonus: 1,
    semanticWeight: 0.6,
    semanticCandidates: 50,
    semanticMinimum: 0.5,
} as const;

describe("search ranking form (16.9b)", () => {
    it("RKW-03: names a tier after its types' display names, in the server's order", () => {
        expect(tierName(["m4i_data_entity", "m4i_dataset"])).toBe("Data Entity, Dataset");
        expect(tierName(["m4i_data_quality", "m4i_gov_data_quality", "m4i_dq_score"])).toBe(
            "Data Quality, Gov. Quality, Quality Score",
        );
    });

    it("RKW-03: names the first three of a larger tier and counts the rest", () => {
        const types = ["m4i_collection", "m4i_data_domain", "m4i_generic_process", "m4i_person", "m4i_system"];

        expect(tierName(types)).toBe("Collection, Data Domain, Generic Process + 2 more");
        expect(tierTypes(types)).toBe("Collection, Data Domain, Generic Process, Person, System");
    });

    it("RKW-03: an empty tier reads No types, and an unknown type keeps its name", () => {
        expect(tierName([])).toBe("No types");
        expect(tierName(["acme_thing"])).toBe("acme_thing");
    });

    it("RKW-05: checks each field against RNK-02's bounds", () => {
        expect(fieldProblem("tier.1", "10")).toBeUndefined();
        expect(fieldProblem("tier.1", "10.5")).toBe("Enter a number from 0 to 10.");
        expect(fieldProblem("textWeight", "-1")).toBe("Enter a number from 0 to 10.");
        expect(fieldProblem("textWeight", "")).toBe("Enter a number from 0 to 10.");
        expect(fieldProblem("semanticMinimum", "1")).toBeUndefined();
        expect(fieldProblem("semanticMinimum", "1.1")).toBe("Enter a number from 0 to 1.");
        expect(fieldProblem("semanticCandidates", "200")).toBeUndefined();
        expect(fieldProblem("semanticCandidates", "2.5")).toBe("Enter a whole number from 0 to 200.");
        expect(fieldProblem("semanticCandidates", "201")).toBe("Enter a whole number from 0 to 200.");
        expect(boundsOf("semanticCandidates")).toEqual({ max: 200, step: 1, whole: true });
    });

    it("RKW-06: a form shows a set of factors and gives them back", () => {
        const form = formOf(DEFAULTS);

        expect(form["tier.2"]).toBe("0.7");
        expect(factorsOf(form)).toEqual(DEFAULTS);
        expect(fieldKeys()).toHaveLength(9);
        expect(valueOf(DEFAULTS, "tier.4")).toBe(0.1);
        expect(valueOf(DEFAULTS, "semanticCandidates")).toBe(50);
    });

    it("RKW-05: a text differs from a number only when it holds another", () => {
        expect(differs("1.0", 1)).toBe(false);
        expect(differs("2", 1)).toBe(true);
        expect(differs("x", 1)).toBe(true);
        expect(numberOf(" 0.5 ")).toBe(0.5);
        expect(numberOf("abc")).toBeUndefined();
    });

    it("RKW-06: shows each of the server's messages for a refusal", () => {
        const refused = new HttpErrorResponse({
            status: 400,
            error: { errorMessage: "a; b", messages: ["Missing factor: textWeight", "Unknown factor: x"] },
        });
        const broken = new HttpErrorResponse({ status: 500, error: { errorMessage: "Boom" } });

        expect(failureMessages(refused, "general")).toEqual(["Missing factor: textWeight", "Unknown factor: x"]);
        expect(failureMessages(broken, "general")).toEqual(["Boom"]);
        expect(failureMessages(new Error("offline"), "general")).toEqual(["general"]);
    });
});
