/**
 * WFE-06: the badge alias is a shared rule, not details' (DD-807). The unit
 * cases prove the rule itself (DET-26), and the last case proves the shape the
 * rule moved for: the editor tree never imports from the details feature, so a
 * details refactor cannot break the editor over a display rule.
 */
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";

import { describe, expect, it } from "vitest";

import { cardTypeAlias, isTypeAliasGuid, sameTypeAliasGuid, sameTypeAliasLabel } from "./type-alias";

describe("the badge alias (DET-26, WFE-06)", () => {
    it("reads the alias out of the entity's attributes (DET-26)", () => {
        expect(cardTypeAlias({ attributes: { typeAlias: "Dataset" } })).toBe("Dataset");
    });

    it("gives nothing when there is no usable alias (DET-26)", () => {
        expect(cardTypeAlias({ attributes: {} })).toBeUndefined();
        expect(cardTypeAlias({ attributes: undefined })).toBeUndefined();
        // An empty string is no alias: the badge shows the type name alone.
        expect(cardTypeAlias({ attributes: { typeAlias: "" } })).toBeUndefined();
        // A non-string is a broken metamodel value, not a badge.
        expect(cardTypeAlias({ attributes: { typeAlias: 7 } })).toBeUndefined();
    });

    it("reads it from the view shape too, the door the editor rides (DET-26, WFE-06)", () => {
        expect(
            cardTypeAlias({
                typeAlias: "Data Entity",
                attributes: { typeAlias: "00000000-0000-4000-8000-000000000001" },
            }),
        ).toBe("Data Entity");
        expect(
            cardTypeAlias({
                typeAlias: undefined,
                attributes: { typeAlias: "00000000-0000-4000-8000-000000000001" },
            }),
        ).toBeUndefined();
        // A UUID-shaped value in the resolved view field is legacy display text (DD-1049).
        expect(
            cardTypeAlias({
                typeAlias: "00000000-0000-4000-8000-000000000001",
                attributes: { typeAlias: "00000000-0000-4000-8000-000000000001" },
            }),
        ).toBe("00000000-0000-4000-8000-000000000001");
        // Without a resolved view field, the door decided there is no display alias (TGA-04).
        expect(
            cardTypeAlias({
                attributes: { typeAlias: "00000000-0000-4000-8000-00000000000A" },
            }),
        ).toBeUndefined();
    });
});

describe("the vocabulary GUID comparison (DD-1047)", () => {
    it("compares GUIDs case-insensitively in canonical lower-case form", () => {
        const lower = "00000000-0000-4000-8000-00000000000a";
        const upper = lower.toUpperCase();

        expect(sameTypeAliasGuid(lower, upper)).toBe(true);
        expect(sameTypeAliasGuid(upper, lower)).toBe(true);
        expect(sameTypeAliasGuid(upper, upper)).toBe(true);
        expect(sameTypeAliasGuid(lower, lower)).toBe(true);
    });

    it("keeps non-GUID values and undefined comparisons unchanged", () => {
        expect(sameTypeAliasGuid("Kafka Topic", "Kafka Topic")).toBe(true);
        expect(sameTypeAliasGuid("Kafka Topic", "kafka topic")).toBe(false);
        expect(sameTypeAliasGuid(undefined, undefined)).toBe(true);
        expect(sameTypeAliasGuid(undefined, "00000000-0000-4000-8000-00000000000a")).toBe(false);
        expect(sameTypeAliasGuid("00000000-0000-4000-8000-00000000000a", undefined)).toBe(false);
    });

    it("recognises upper-case GUID text as a GUID", () => {
        expect(isTypeAliasGuid("00000000-0000-4000-8000-00000000000A".toUpperCase())).toBe(true);
        expect(isTypeAliasGuid("Kafka Topic")).toBe(false);
    });
});

describe("the dropdown alias label comparison (DD-1054)", () => {
    it("compares labels case-insensitively after trimming", () => {
        expect(sameTypeAliasLabel("Variant Set", "variant set")).toBe(true);
        expect(sameTypeAliasLabel(" Variant Set ", "VARIANT SET")).toBe(true);
        expect(sameTypeAliasLabel("Variant Set", "Variant Set")).toBe(true);
        expect(sameTypeAliasLabel("Variant Set", "Variant Sets")).toBe(false);
    });
});

describe("the editor's feature boundary (WFE-06, DD-807)", () => {
    it("the editor tree imports nothing from the details feature (WFE-06)", () => {
        // The shape app.config.spec.ts's APC-07 scan sets: the webapp's source,
        // read from disk, so the guard cannot be satisfied by a deleted test.
        const editorDir = join(process.cwd(), "apps/aurelius-atlas-webapp/src/app/search/editor");
        const sources = readdirSync(editorDir)
            .filter((entry) => entry.endsWith(".ts"))
            .map((entry) => ({ path: entry, text: readFileSync(join(editorDir, entry), "utf8") }));

        expect(sources.length).toBeGreaterThan(0);

        // `details/` (any path through it) is the details feature's tree.
        const reaching = sources
            .filter((source) => /from\s+["'][^"']*details\//.test(source.text))
            .map((source) => source.path);

        expect(reaching).toEqual([]);
    });
});
