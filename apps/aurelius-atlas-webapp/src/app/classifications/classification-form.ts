import { SOURCE_LOCALE } from "../search/meta/classification-names.store";

/**
 * The internal names the dialog accepts (CLD-08, DD-1004): a letter, then
 * letters, digits, and `_` — the part of Atlas's trait-name pattern
 * (`AtlasTypeUtil.TRAIT_NAME_REGEX`) without space and dot, so the name
 * never needs quoting in DSL.
 */
export const INTERNAL_NAME_PATTERN = /^[a-zA-Z]\w*$/;

/** The prefix a derived name gets when it does not start with a letter (CLD-08). */
const LETTER_PREFIX = "c_";

/** The names the dialog holds: one per locale, as typed. */
export type LocaleNames = Readonly<Record<string, string>>;

/** Why a name field is refused (CLD-07). */
export type NameProblem = "required" | "taken";

/** Why the internal name is refused (CLD-08). */
export type InternalNameProblem = "required" | "pattern" | "taken";

/**
 * The internal name derived from the English name (CLD-08, DD-1004): letters
 * lose their diacritics, every run outside `[A-Za-z0-9]` becomes one `_`,
 * leading and trailing `_` go, the result is lower-cased, and a result that
 * does not start with a letter gets the prefix `c_`. An English name with no
 * letter or digit derives the empty name.
 * @param english the English name, as typed
 * @returns the derived internal name
 */
export function deriveInternalName(english: string): string {
    const plain = english
        .normalize("NFD")
        .replaceAll(/[̀-ͯ]/g, "")
        .replaceAll(/[^A-Za-z0-9]+/g, "_")
        .replaceAll(/^_+|_+$/g, "")
        .toLowerCase();

    return plain === "" || /^[a-z]/.test(plain) ? plain : `${LETTER_PREFIX}${plain}`;
}

/**
 * The problem of each name field (CLD-07): the English field is required,
 * after trimming, and the others are optional; a filled field may not repeat,
 * ignoring case, a name another classification shows in that locale. An
 * empty optional field has no problem.
 * @param names the names as typed, by locale
 * @param locales the locales the dialog offers, in order
 * @param taken the names other classifications show in a locale, lower-cased
 * @returns each locale's problem; a locale without one is absent
 */
export function nameProblems(
    names: LocaleNames,
    locales: readonly string[],
    taken: (locale: string) => ReadonlySet<string>,
): Partial<Record<string, NameProblem>> {
    const problems: Partial<Record<string, NameProblem>> = {};
    for (const locale of locales) {
        const name = (names[locale] ?? "").trim();
        if (name === "") {
            if (locale === SOURCE_LOCALE) {
                problems[locale] = "required";
            }
        } else if (taken(locale).has(name.toLowerCase())) {
            problems[locale] = "taken";
        }
    }

    return problems;
}

/**
 * The problem of a new classification's internal name (CLD-08): required,
 * matching {@link INTERNAL_NAME_PATTERN}, and not the name of any type
 * definition of any category.
 * @param name the internal name, as typed or derived
 * @param typeNames the names of every type definition of the tenant
 * @returns the problem, or `undefined`
 */
export function internalNameProblem(name: string, typeNames: ReadonlySet<string>): InternalNameProblem | undefined {
    if (name === "") {
        return "required";
    }
    if (!INTERNAL_NAME_PATTERN.test(name)) {
        return "pattern";
    }

    return typeNames.has(name) ? "taken" : undefined;
}

/**
 * The options a save sends (CLD-01, CLD-09): the definition's other options
 * as read, and one `displayName.<locale>` key per filled name, trimmed. A
 * locale left empty sends no key, so a rename that empties it removes it.
 * @param previous the definition's options as read, if any
 * @param names the names as typed, by locale
 * @param locales the locales the dialog offers
 * @param prefix the option prefix, `displayName.`
 * @returns the options to send
 */
export function optionsWithNames(
    previous: Readonly<Record<string, string>> | null | undefined,
    names: LocaleNames,
    locales: readonly string[],
    prefix: string,
): Record<string, string> {
    const options: Record<string, string> = {};
    for (const [key, value] of Object.entries(previous ?? {})) {
        if (!key.startsWith(prefix)) {
            options[key] = value;
        }
    }
    for (const locale of locales) {
        const name = (names[locale] ?? "").trim();
        if (name !== "") {
            options[`${prefix}${locale}`] = name;
        }
    }

    return options;
}

/**
 * A language's own name, for a field label (CLD-06): `English` for `en-US`,
 * `Nederlands` for `nl-NL`, read from the browser's `Intl.DisplayNames` in
 * that language, so adding a locale needs no table. Falls back to the code.
 * @param locale the locale, such as `nl-NL`
 * @returns the language's name in itself
 */
export function languageName(locale: string): string {
    const language = locale.split("-")[0];
    try {
        const name = new Intl.DisplayNames([locale], { type: "language" }).of(language);

        return name === undefined ? locale : name.charAt(0).toLocaleUpperCase(locale) + name.slice(1);
    } catch {
        return locale;
    }
}
