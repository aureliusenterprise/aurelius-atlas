/**
 * The shared rule-form state (DD-1021): the logic both rule forms answer the
 * same way, tested on its own so a form's spec stays about its own template and
 * value model. The two component specs (`quality-fields.spec.ts`,
 * `gov-quality-fields.spec.ts`) ride these functions through the real drawer
 * host; this file pins the rules the extraction moved here — the chip commit
 * rule, the numeric parameter parse, the seed's coercions, the required-parameter
 * check, and the draft's `id` / `qualifiedName` handling.
 */
import { Subject } from "rxjs";

import type { AtlasEntity, QualityKind, QualityKinds } from "aurelius-atlas-data-access";

import {
    loadRuleKinds,
    ruleActiveChanged,
    ruleBaseAttributes,
    ruleChipAdded,
    ruleChipRemoved,
    ruleChipsOf,
    ruleDimensionText,
    ruleKindDescription,
    ruleKindPicked,
    ruleKindRows,
    ruleRowFor,
    ruleParamAttributes,
    ruleParamChanged,
    ruleParamField,
    ruleParamFields,
    ruleParamFilled,
    ruleParamNames,
    ruleParamText,
    ruleSelectedKind,
    ruleSeedParams,
    ruleValid,
    storedCheckKind,
    type RuleParamField,
    type RuleParamTableEntry,
    type RuleValuesBase,
} from "./rule-form";

/** The control kinds one form knows. Both specs use the same union so the
 * generic `K` narrowing (a table that only names its own controls) is covered. */
type ParamKind = "text" | "chips" | "number";

/** A parameter table: two named controls and nothing else, so an unknown
 * parameter must fall back to the text row (DD-491). */
const TABLE: Readonly<Record<string, RuleParamTableEntry<ParamKind>>> = {
    attribute: { kind: "text", label: "Attribute", stored: "dqattribute" },
    anyOf: { kind: "chips", label: "Any of", stored: "dqanyof" },
    threshold: { kind: "number", label: "Threshold", stored: "dqthreshold" },
};

/** A vocabulary with two kinds: one with a required and an optional parameter,
 * one with neither. */
function vocabulary(...kinds: QualityKind[]): QualityKinds {
    return { kinds, castableTypes: [], thresholdMin: 0, thresholdMax: 100 };
}

const NOT_EMPTY: QualityKind = {
    name: "ATTRIBUTE_NOT_EMPTY",
    dimension: "COMPLETENESS",
    required: ["attribute"],
    optional: ["anyOf"],
    reason: "the attribute holds no value to show",
};

const PRESENT: QualityKind = {
    name: "ATTRIBUTE_PRESENT",
    dimension: "VALIDITY",
    required: [],
    optional: [],
    reason: "the record does not carry the attribute",
};

const KINDS = vocabulary(NOT_EMPTY, PRESENT);

/** A values object with the base fields, plus one extra field to prove the
 * updates keep what the form owns (the dataset rule's `threshold`). */
function values(overrides: Partial<RuleValuesBase> & { threshold?: number } = {}): RuleValuesBase & {
    threshold: number;
} {
    return { kind: "", active: true, params: {}, threshold: 0.5, ...overrides };
}

describe("Rule form state (DD-1021)", () => {
    describe("the stored kind (EDT-29, EDT-45)", () => {
        it("reads a usable name and rejects everything else", () => {
            expect(storedCheckKind({ attributes: { dqcheckkind: "ATTRIBUTE_NOT_EMPTY" } })).toBe("ATTRIBUTE_NOT_EMPTY");
            // An empty or non-string value is "no kind": a stored legacy
            // expression rule carries neither, and the form must show the
            // empty pick rather than a blank row.
            expect(storedCheckKind({ attributes: { dqcheckkind: "" } })).toBe("");
            expect(storedCheckKind({ attributes: { dqcheckkind: 12 } })).toBe("");
            expect(storedCheckKind({ attributes: {} })).toBe("");
            expect(storedCheckKind(null)).toBe("");
        });
    });

    describe("the kind rows (EDT-25, EDT-41)", () => {
        it("labels each row and orders it by the label, not the resource order", () => {
            // The two labels reverse the resource order, so the answer proves
            // the sort read the human name and not the engine's name.
            const rows = ruleKindRows(
                vocabulary({ ...NOT_EMPTY, name: "ZEBRA_CHECK" }, { ...PRESENT, name: "ALPHA_CHECK" }),
                { ZEBRA_CHECK: "Aardvark", ALPHA_CHECK: "Zebra" },
            );
            expect(rows.map((row) => [row.name, row.label])).toEqual([
                ["ZEBRA_CHECK", "Aardvark"],
                ["ALPHA_CHECK", "Zebra"],
            ]);
            // A kind no catalogue names shows its raw name (EDT-43's fallback).
            expect(ruleKindRows(vocabulary(PRESENT), {})).toEqual([
                { name: "ATTRIBUTE_PRESENT", label: "ATTRIBUTE_PRESENT" },
            ]);
            expect(ruleKindRows(null, {})).toEqual([]);
        });

        it("reads the description and the selected row from the form's own tables (EDT-31, EDT-43)", () => {
            expect(ruleKindDescription({ ATTRIBUTE_PRESENT: "The record carries it." }, "ATTRIBUTE_PRESENT")).toBe(
                "The record carries it.",
            );
            // A kind the form's catalogue does not name shows no line.
            expect(ruleKindDescription({}, "ATTRIBUTE_PRESENT")).toBe("");
            expect(ruleKindDescription({ ATTRIBUTE_PRESENT: "x" }, "")).toBe("");

            const rows = ruleKindRows(KINDS, {});
            expect(ruleRowFor(rows, "ATTRIBUTE_NOT_EMPTY")).toEqual({
                name: "ATTRIBUTE_NOT_EMPTY",
                label: "ATTRIBUTE_NOT_EMPTY",
            });
            expect(ruleRowFor(rows, "NOPE")).toBeNull();
            expect(ruleRowFor([], "")).toBeNull();
        });

        it("finds the chosen kind and names its dimension in human words", () => {
            expect(ruleSelectedKind(KINDS, "NOPE")).toBeNull();
            expect(ruleSelectedKind(KINDS, "ATTRIBUTE_NOT_EMPTY")?.dimension).toBe("COMPLETENESS");
            expect(ruleDimensionText(ruleSelectedKind(KINDS, "ATTRIBUTE_NOT_EMPTY"))).toBe("Completeness");
            // A dimension the table does not name shows the engine's own word.
            expect(ruleDimensionText({ ...NOT_EMPTY, dimension: "FUTURENESS" })).toBe("FUTURENESS");
            expect(ruleDimensionText(null)).toBe("");
        });
    });

    describe("the parameter rows (EDT-26, EDT-41)", () => {
        it("lists required then optional, and falls back to a text row", () => {
            expect(ruleParamFields(KINDS, "ATTRIBUTE_NOT_EMPTY", TABLE)).toEqual([
                { name: "attribute", stored: "dqattribute", label: "Attribute", kind: "text", required: true },
                { name: "anyOf", stored: "dqanyof", label: "Any of", kind: "chips", required: false },
            ]);
            expect(ruleParamFields(KINDS, "NOPE", TABLE)).toEqual([]);
            expect(ruleParamFields(null, "ATTRIBUTE_NOT_EMPTY", TABLE)).toEqual([]);

            // DD-491: a parameter the table never saw still renders, as text,
            // under the `dq` + name convention.
            expect(ruleParamField(TABLE, "window", true)).toEqual({
                name: "window",
                stored: "dqwindow",
                label: "window",
                kind: "text",
                required: true,
            });
        });

        it("names the chosen kind's parameters in order", () => {
            expect(ruleParamNames(KINDS, "ATTRIBUTE_NOT_EMPTY")).toEqual(["attribute", "anyOf"]);
            expect(ruleParamNames(KINDS, "NOPE")).toEqual([]);
        });
    });

    describe("validity (EDT-07)", () => {
        const fields = ruleParamFields(KINDS, "ATTRIBUTE_NOT_EMPTY", TABLE);

        it("needs a kind and every required parameter", () => {
            expect(ruleValid("", fields, { attribute: "name" })).toBe(false);
            expect(ruleValid("ATTRIBUTE_NOT_EMPTY", fields, {})).toBe(false);
            // Whitespace is not a value.
            expect(ruleValid("ATTRIBUTE_NOT_EMPTY", fields, { attribute: "   " })).toBe(false);
            expect(ruleValid("ATTRIBUTE_NOT_EMPTY", fields, { attribute: "name" })).toBe(true);
            // An optional parameter never blocks the save.
            expect(ruleValid("ATTRIBUTE_NOT_EMPTY", fields, { attribute: "name", anyOf: [] })).toBe(true);
            // A kind with no parameters saves on the kind alone.
            expect(ruleValid("ATTRIBUTE_PRESENT", ruleParamFields(KINDS, "ATTRIBUTE_PRESENT", TABLE), {})).toBe(true);
        });

        it("counts a non-empty chip list as a filled parameter", () => {
            expect(ruleParamFilled({ anyOf: [] }, "anyOf")).toBe(false);
            expect(ruleParamFilled({ anyOf: ["a"] }, "anyOf")).toBe(true);
            expect(ruleParamFilled({}, "anyOf")).toBe(false);
            expect(ruleParamFilled({ anyOf: 5 as unknown as string[] }, "anyOf")).toBe(false);
        });
    });

    describe("the draft attributes (EDT-27, EDT-42)", () => {
        it("omits empty controls and parses numeric ones", () => {
            const fields = ruleParamFields(KINDS, "ATTRIBUTE_NOT_EMPTY", TABLE);
            const params = { attribute: "  name  ", anyOf: ["a", "b"] };

            expect(ruleParamAttributes(fields, params, [])).toEqual({
                dqattribute: "name",
                dqanyof: ["a", "b"],
            });

            // An empty or blank control never reaches the body, and an empty
            // chip list is an absent value, not `[]`.
            expect(ruleParamAttributes(fields, { attribute: "   ", anyOf: [] }, [])).toEqual({});

            // A numeric control sends a number; unparsed text is dropped, since
            // the engine reads numbers and a string would fail the read.
            const numericFields: RuleParamField<ParamKind>[] = [
                ...fields,
                { name: "threshold", stored: "dqthreshold", label: "Threshold", kind: "number", required: false },
            ];
            expect(ruleParamAttributes(numericFields, { attribute: "n", threshold: "12.5" }, ["number"])).toEqual({
                dqattribute: "n",
                dqthreshold: 12.5,
            });
            expect(ruleParamAttributes(numericFields, { attribute: "n", threshold: "abc" }, ["number"])).toEqual({
                dqattribute: "n",
            });
            // The same text stays text for a form that names no numeric kind
            // (the governance rule has no numeric controls).
            expect(ruleParamAttributes(numericFields, { attribute: "n", threshold: "12.5" }, [])).toEqual({
                dqattribute: "n",
                dqthreshold: "12.5",
            });
        });

        it("seeds only the chosen kind's own parameters, coercing to text", () => {
            const attributes = {
                dqattribute: "name",
                dqanyof: ["a", 2],
                dqthreshold: 7,
                dqunrelated: "foreign",
            };
            // Foreign `dq` attributes are ignored, and a number arrives as text
            // so the control shows what the store holds.
            expect(ruleSeedParams(KINDS, "ATTRIBUTE_NOT_EMPTY", TABLE, attributes)).toEqual({
                attribute: "name",
                anyOf: ["a", "2"],
            });
            const withThreshold = vocabulary({ ...NOT_EMPTY, optional: ["anyOf", "threshold"] });
            expect(ruleSeedParams(withThreshold, "ATTRIBUTE_NOT_EMPTY", TABLE, attributes)).toEqual({
                attribute: "name",
                anyOf: ["a", "2"],
                threshold: "7",
            });
            // A missing, null or boolean value leaves the parameter out.
            expect(ruleSeedParams(KINDS, "ATTRIBUTE_NOT_EMPTY", TABLE, { dqattribute: null })).toEqual({});
            expect(ruleSeedParams(KINDS, "NOPE", TABLE, attributes)).toEqual({});
        });

        it("seeds the id, active and qualifiedName the drawer saves with", () => {
            const entity: AtlasEntity = { attributes: { id: 42, qualifiedName: "ds/orders" } };
            // Create seeds -1 for the id but still carries the qualifiedName
            // the drawer seeded onto the draft entity (EVL-02).
            expect(ruleBaseAttributes("create", entity, false)).toEqual({
                id: -1,
                active: false,
                qualifiedName: "ds/orders",
            });
            expect(ruleBaseAttributes("edit", entity, true)).toEqual({
                id: 42,
                active: true,
                qualifiedName: "ds/orders",
            });
            // No id to echo back means -1, and an absent or blank qualifiedName
            // is omitted rather than sent empty.
            expect(ruleBaseAttributes("edit", null, true)).toEqual({ id: -1, active: true });
            expect(ruleBaseAttributes("edit", { attributes: { qualifiedName: "" } }, true)).toEqual({
                id: -1,
                active: true,
            });
        });
    });

    describe("the chips and text parameters (EDT-26, EDT-41)", () => {
        it("commits a trimmed, new chip and reports nothing otherwise", () => {
            const params = { anyOf: ["a"] };
            expect(ruleChipAdded(params, "anyOf", "  b  ")).toEqual({ anyOf: ["a", "b"] });
            // Null means "nothing was added", so the caller keeps the typed
            // text: blank input leaves it for the user to fix.
            expect(ruleChipAdded(params, "anyOf", "   ")).toBeNull();
            // A duplicate is dropped and the caller clears the box.
            expect(ruleChipAdded(params, "anyOf", "a")).toBeNull();
            // A text parameter's value is not a chip list.
            expect(ruleChipAdded({ attribute: "x" }, "attribute", "x")).toEqual({ attribute: ["x"] });
            expect(ruleChipsOf({ attribute: "x" }, "attribute")).toEqual([]);
            expect(ruleChipsOf({}, "anyOf")).toEqual([]);
        });

        it("removes one chip by index and reads a text parameter", () => {
            expect(ruleChipRemoved({ anyOf: ["a", "b", "c"] }, "anyOf", 1)).toEqual({ anyOf: ["a", "c"] });
            expect(ruleChipRemoved({}, "anyOf", 0)).toEqual({ anyOf: [] });
            expect(ruleParamText({ attribute: "name" }, "attribute")).toBe("name");
            expect(ruleParamText({ anyOf: ["a"] }, "anyOf")).toBe("");
            expect(ruleParamText({}, "attribute")).toBe("");
        });
    });

    describe("the value updates (EDT-26, EDT-27)", () => {
        it("keeps the form's own fields when it updates", () => {
            const current = values({ kind: "ATTRIBUTE_NOT_EMPTY", params: { attribute: "name" } });

            const picked = ruleKindPicked(current, "ATTRIBUTE_PRESENT");
            expect(picked).toEqual({ kind: "ATTRIBUTE_PRESENT", active: true, params: {}, threshold: 0.5 });

            expect(ruleActiveChanged(current, false)).toEqual({
                kind: "ATTRIBUTE_NOT_EMPTY",
                active: false,
                params: { attribute: "name" },
                threshold: 0.5,
            });

            expect(ruleParamChanged(current, "attribute", "other")).toEqual({
                kind: "ATTRIBUTE_NOT_EMPTY",
                active: true,
                params: { attribute: "other" },
                threshold: 0.5,
            });

            // The source signal is never mutated.
            expect(current.params).toEqual({ attribute: "name" });
        });
    });

    describe("the vocabulary load (EDT-25, EDT-41)", () => {
        it("lands the answer and the state, on both paths", () => {
            const source = new Subject<QualityKinds>();
            const vocabularyState: { value: QualityKinds | null } = { value: null };
            const kindsState: { value: "loading" | "failed" | "ready" } = { value: "loading" };

            const subscription = loadRuleKinds(
                source,
                { set: (value) => (vocabularyState.value = value) },
                { set: (value) => (kindsState.value = value) },
            );

            source.next(KINDS);
            expect(vocabularyState.value).toBe(KINDS);
            expect(kindsState.value).toBe("ready");

            // A failure keeps whatever answer came before and says so. RxJS
            // closes the subscription on the error, so nothing follows.
            source.error(new Error("offline"));
            expect(kindsState.value).toBe("failed");
            expect(vocabularyState.value).toBe(KINDS);
            subscription.unsubscribe();
        });
    });
});
