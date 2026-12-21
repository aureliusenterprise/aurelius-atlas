import { HttpErrorResponse } from "@angular/common/http";

/** The longest alias the vocabulary accepts (7.72, TAL-03). */
export const MAX_ALIAS_LENGTH = 200;

/** The server's validation refusal (TAL-03, TAL-10). */
const BAD_REQUEST = 400;

/** The server's duplicate-alias refusal (TAL-03, TAL-10). */
const CONFLICT = 409;

/** Why an alias field is refused (7.73, TAL-10). */
export type AliasProblem = "required" | "typeRequired" | "tooLong" | "taken";

/**
 * The webapp's advisory key of an alias: trimmed and lower-cased, so
 * case-only duplicates collide in the dialog (7.72, TAL-03). The server
 * remains authoritative for uniqueness (DD-1052).
 * @param alias the alias as typed
 * @returns the normalized key
 */
export function normalizeAlias(alias: string): string {
    return alias.trim().toLowerCase();
}

/**
 * The problem of an alias field (7.73, TAL-10): a base type and alias are
 * required, the alias is at most {@link MAX_ALIAS_LENGTH} Unicode code points,
 * and it does not repeat another alias of the same base type in the webapp's
 * advisory check, ignoring case.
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
    if ([...trimmed].length > MAX_ALIAS_LENGTH) {
        return "tooLong";
    }

    return taken.has(normalizeAlias(trimmed)) ? "taken" : undefined;
}

/**
 * The line for a failed alias write (DD-1052): the server's own
 * `errorMessage` for a 400 or 409 refusal, and the general line otherwise.
 * @param error the failed call's error
 * @returns the message to show
 */
export function failureMessage(error: unknown): string {
    if (error instanceof HttpErrorResponse && (error.status === BAD_REQUEST || error.status === CONFLICT)) {
        const server: unknown = error.error?.errorMessage;
        if (typeof server === "string" && server !== "") {
            return server;
        }
    }

    return $localize`:@@admin.typeAliases.failed:The alias could not be saved. Please try again.`;
}
