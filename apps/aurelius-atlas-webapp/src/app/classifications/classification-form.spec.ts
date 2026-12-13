import {
    deriveInternalName,
    internalNameProblem,
    languageName,
    nameProblems,
    optionsWithNames,
} from "./classification-form";

/**
 * The dialog's rules as pure functions (CLD-01, CLD-06..CLD-09, DD-1004):
 * the derived internal name, the name checks, the internal-name checks, and
 * the options a save sends.
 */

const LOCALES = ["en-US", "nl-NL"];
const NONE = () => new Set<string>();

describe("deriveInternalName (CLD-08, DD-1004)", () => {
    it.each([
        ["High risk", "high_risk"],
        ["  Personal  data!  ", "personal_data"],
        ["Café crème", "cafe_creme"],
        ["Ünïcödé", "unicode"],
        ["data--quality__check", "data_quality_check"],
        ["2024 audit", "c_2024_audit"],
        ["_hidden_", "hidden"],
        ["!!!", ""],
        ["", ""],
    ])("CLD-08: %j derives %j", (english, derived) => {
        expect(deriveInternalName(english)).toBe(derived);
    });
});

describe("nameProblems (CLD-07)", () => {
    it("CLD-07: the English name is required, after trimming; the others are optional", () => {
        expect(nameProblems({ "en-US": "  ", "nl-NL": "" }, LOCALES, NONE)).toEqual({ "en-US": "required" });
        expect(nameProblems({ "en-US": "Sensitive" }, LOCALES, NONE)).toEqual({});
    });

    it("CLD-07: a filled name may not repeat another classification's in its locale, ignoring case", () => {
        const taken = (locale: string) => new Set(locale === "nl-NL" ? ["gevoelig"] : ["sensitive"]);

        expect(nameProblems({ "en-US": " SENSITIVE ", "nl-NL": "Gevoelig" }, LOCALES, taken)).toEqual({
            "en-US": "taken",
            "nl-NL": "taken",
        });
        expect(nameProblems({ "en-US": "Other", "nl-NL": "" }, LOCALES, taken)).toEqual({});
    });
});

describe("internalNameProblem (CLD-08)", () => {
    const types = new Set(["PII", "m4i_data_entity"]);

    it("CLD-08: requires a name that starts with a letter and holds letters, digits, and underscores only", () => {
        expect(internalNameProblem("", types)).toBe("required");
        expect(internalNameProblem("1st", types)).toBe("pattern");
        expect(internalNameProblem("has space", types)).toBe("pattern");
        expect(internalNameProblem("has.dot", types)).toBe("pattern");
        expect(internalNameProblem("c_fine_2", types)).toBeUndefined();
    });

    it("CLD-08: refuses the name of any existing type, of any category", () => {
        expect(internalNameProblem("PII", types)).toBe("taken");
        expect(internalNameProblem("m4i_data_entity", types)).toBe("taken");
    });
});

describe("optionsWithNames (CLD-01, CLD-09)", () => {
    it("CLD-09: keeps the other options, replaces the names, and drops an emptied one", () => {
        const previous = { "displayName.en-US": "Old", "displayName.nl-NL": "Oud", source: "model" };

        expect(optionsWithNames(previous, { "en-US": " New ", "nl-NL": "" }, LOCALES, "displayName.")).toEqual({
            source: "model",
            "displayName.en-US": "New",
        });
    });

    it("CLD-01: on create, holds one key per filled locale", () => {
        expect(optionsWithNames(undefined, { "en-US": "New", "nl-NL": "Nieuw" }, LOCALES, "displayName.")).toEqual({
            "displayName.en-US": "New",
            "displayName.nl-NL": "Nieuw",
        });
    });
});

describe("languageName (CLD-06)", () => {
    it("CLD-06: names each language in itself", () => {
        expect(languageName("en-US")).toBe("English");
        expect(languageName("nl-NL")).toBe("Nederlands");
    });

    it("CLD-06: falls back to the code for a locale the browser cannot name", () => {
        expect(languageName("not a locale")).toBe("not a locale");
    });
});
