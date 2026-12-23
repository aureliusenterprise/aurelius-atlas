import { HttpErrorResponse } from "@angular/common/http";
import { RankingFactors, RankingTier } from "aurelius-atlas-data-access";

import { nameDisplay } from "../search/meta/type-display";

/** The tiers, most important first (16.9a, HYB-01). */
export const TIERS: readonly RankingTier[] = ["1", "2", "3", "4"];

/** How many type names a tier's name spells out before "+ N more" (RKW-03). */
const NAMED_TYPES = 3;

/** The balance factors the tab edits, in display order (RKW-04). */
export const BALANCE_KEYS = [
    "textWeight",
    "exactNameBonus",
    "semanticWeight",
    "semanticCandidates",
    "semanticMinimum",
] as const;

/** One balance factor's key. */
export type BalanceKey = (typeof BALANCE_KEYS)[number];

/** A form field's key: a tier's multiplier (`tier.1`) or a balance factor. */
export type FieldKey = `tier.${RankingTier}` | BalanceKey;

/** The form as typed: one text per field, so a half-typed number survives an edit (RKW-05). */
export type RankingForm = Readonly<Record<FieldKey, string>>;

/** One field's bounds and slider step (RNK-02). */
export type FieldBounds = {
    readonly max: number;
    readonly step: number;
    readonly whole: boolean;
};

/** A multiplier or weight: a number from 0 to 10 (RNK-02). */
const WEIGHT: FieldBounds = { max: 10, step: 0.1, whole: false };

/**
 * The bounds of a field (RNK-02): multipliers and weights 0 to 10,
 * `semanticCandidates` a whole number 0 to 200, `semanticMinimum` 0 to 1.
 * @param key the field
 * @returns its bounds
 */
export function boundsOf(key: FieldKey): FieldBounds {
    if (key === "semanticCandidates") {
        return { max: 200, step: 1, whole: true };
    }
    if (key === "semanticMinimum") {
        return { max: 1, step: 0.05, whole: false };
    }

    return WEIGHT;
}

/**
 * Every field's key, tiers first (RKW-03, RKW-04).
 * @returns the keys
 */
export function fieldKeys(): readonly FieldKey[] {
    return [...TIERS.map((tier): FieldKey => `tier.${tier}`), ...BALANCE_KEYS];
}

/**
 * The form showing a set of factors (RKW-02).
 * @param factors the factors
 * @returns the form's texts
 */
export function formOf(factors: RankingFactors): RankingForm {
    const form = {} as Record<FieldKey, string>;
    for (const tier of TIERS) {
        form[`tier.${tier}`] = String(factors.tierMultipliers[tier]);
    }
    for (const key of BALANCE_KEYS) {
        form[key] = String(factors[key]);
    }

    return form;
}

/**
 * A field's value as a number, or undefined when the text is no number.
 * @param text the field's text
 * @returns the number
 */
export function numberOf(text: string): number | undefined {
    const trimmed = text.trim();
    if (trimmed === "") {
        return undefined;
    }
    const value = Number(trimmed);

    return Number.isFinite(value) ? value : undefined;
}

/**
 * Whether a field's text is out of its bounds (RKW-05).
 * @param key the field
 * @param text the field's text
 * @returns the problem's message, or undefined
 */
export function fieldProblem(key: FieldKey, text: string): string | undefined {
    const bounds = boundsOf(key);
    const value = numberOf(text);
    if (bounds.whole && (value === undefined || !Number.isInteger(value) || value < 0 || value > bounds.max)) {
        return $localize`:@@admin.searchRanking.wholeNumber:Enter a whole number from 0 to ${bounds.max}:max:.`;
    }
    if (value === undefined || value < 0 || value > bounds.max) {
        return $localize`:@@admin.searchRanking.number:Enter a number from 0 to ${bounds.max}:max:.`;
    }

    return undefined;
}

/**
 * The factors a valid form holds (RKW-06).
 * @param form the form's texts, every field valid
 * @returns the factors to send
 */
export function factorsOf(form: RankingForm): RankingFactors {
    const read = (key: FieldKey): number => numberOf(form[key]) ?? 0;

    return {
        tierMultipliers: {
            "1": read("tier.1"),
            "2": read("tier.2"),
            "3": read("tier.3"),
            "4": read("tier.4"),
        },
        textWeight: read("textWeight"),
        exactNameBonus: read("exactNameBonus"),
        semanticWeight: read("semanticWeight"),
        semanticCandidates: read("semanticCandidates"),
        semanticMinimum: read("semanticMinimum"),
    };
}

/**
 * Whether a field's text holds a different number than the given one (RKW-05,
 * RKW-06): `1` and `1.0` are the same, and a text that is no number differs.
 * @param text the field's text
 * @param value the number to compare with
 * @returns whether they differ
 */
export function differs(text: string, value: number): boolean {
    return numberOf(text) !== value;
}

/**
 * A field's value in a set of factors.
 * @param factors the factors
 * @param key the field
 * @returns its value
 */
export function valueOf(factors: RankingFactors, key: FieldKey): number {
    return key.startsWith("tier.")
        ? factors.tierMultipliers[key.slice("tier.".length) as RankingTier]
        : factors[key as BalanceKey];
}

/**
 * A tier's name (RKW-03): the display names of its types joined by commas, the
 * first three and "+ N more" past three, "No types" when it has none.
 * @param types the tier's type names, in the server's order
 * @returns the name
 */
export function tierName(types: readonly string[]): string {
    if (types.length === 0) {
        return $localize`:@@admin.searchRanking.noTypes:No types`;
    }
    const named = types.slice(0, NAMED_TYPES).map((type) => nameDisplay(type));
    const rest = types.length - named.length;
    const joined = named.join(", ");

    return rest > 0 ? $localize`:@@admin.searchRanking.moreTypes:${joined}:types: + ${rest}:count: more` : joined;
}

/**
 * Every type of a tier by display name, for the line under its name (RKW-03).
 * @param types the tier's type names
 * @returns the display names joined by commas
 */
export function tierTypes(types: readonly string[]): string {
    return types.map((type) => nameDisplay(type)).join(", ");
}

/** The server's refusal of a set of factors (RNK-04). */
const BAD_REQUEST = 400;

/**
 * The lines for a failed call (RKW-02, RKW-06): each of the server's own
 * messages for a 400 refusal, its `errorMessage` otherwise, and a general
 * line when the answer holds neither.
 * @param error the failed call's error
 * @param general the line to show when the server says nothing
 * @returns the messages to show
 */
export function failureMessages(error: unknown, general: string): readonly string[] {
    if (error instanceof HttpErrorResponse) {
        const body: unknown = error.error;
        if (typeof body === "object" && body !== null) {
            const { messages, errorMessage } = body as { messages?: unknown; errorMessage?: unknown };
            if (error.status === BAD_REQUEST && Array.isArray(messages) && messages.length > 0) {
                return messages.filter((message): message is string => typeof message === "string");
            }
            if (typeof errorMessage === "string" && errorMessage !== "") {
                return [errorMessage];
            }
        }
    }

    return [general];
}
