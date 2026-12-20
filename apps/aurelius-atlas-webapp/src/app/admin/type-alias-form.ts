/** The longest alias the vocabulary accepts (7.72, TAL-03). */
export const MAX_ALIAS_LENGTH = 200;

/** Why an alias field is refused (7.73, TAL-10). */
export type AliasProblem = "required" | "typeRequired" | "tooLong" | "taken";

/**
 * The key of an alias: trimmed and lower-cased, so case-only duplicates
 * collide (7.72, TAL-03).
 * @param alias the alias as typed
 * @returns the normalized key
 */
export function normalizeAlias(alias: string): string {
    return alias.trim().toLowerCase();
}

/**
 * The problem of an alias field (7.73, TAL-10): a base type and alias are
 * required, the alias is at most {@link MAX_ALIAS_LENGTH} characters, and it
 * does not repeat another alias of the same base type, ignoring case.
 * @param alias the alias as typed
 * @param typeName the selected base entity type
 * @param taken the other aliases' normalized keys in that base type
 * @returns the problem, or undefined
 */
export function aliasProblem(alias: string, typeName: string, taken: ReadonlySet<string>): AliasProblem | undefined {
    if (typeName === "") {
        return "typeRequired";
    }
    const trimmed = alias.trim();
    if (trimmed === "") {
        return "required";
    }
    if (trimmed.length > MAX_ALIAS_LENGTH) {
        return "tooLong";
    }

    return taken.has(normalizeAlias(trimmed)) ? "taken" : undefined;
}
