import { HttpErrorResponse } from "@angular/common/http";
import type { AtlasClassificationDef } from "aurelius-atlas-data-access";

import { DISPLAY_NAME_OPTION } from "../search/meta/classification-names.store";
import { nameDisplay } from "../search/meta/type-display";
import { type LocaleNames, optionsWithNames } from "./classification-form";

/** The answer `TYPE_HAS_REFERENCES` gives (CLD-10). */
const IN_USE_STATUS = 409;

/**
 * The entity types the "Applies to" field offers (CLD-19): the data
 * dictionary's own, which people tag. Atlas's base types and the rest of the
 * model stay off the list.
 */
export const OFFERED_ENTITY_TYPES: ReadonlySet<string> = new Set([
    "m4i_data_domain",
    "m4i_data_entity",
    "m4i_data_attribute",
    "m4i_collection",
    "m4i_system",
    "m4i_person",
    "m4i_dataset",
    "m4i_field",
    "m4i_generic_process",
]);

/** The code of the server's refusal to leave a tagged entity's type out (CLD-20, DV-214). */
const ENTITY_TYPES_IN_USE = "AURELIUS-409-00-002";

/**
 * The entity count per classification name (CLD-05): `admin/metrics`'
 * `tag.tagEntities`, numbers only.
 * @param data the metrics' groups
 * @returns the counts by name
 */
export function tagCounts(data: Record<string, Record<string, unknown>> | null | undefined): Record<string, number> {
    const entities = data?.["tag"]?.["tagEntities"];
    if (entities === null || typeof entities !== "object") {
        return {};
    }

    return Object.fromEntries(
        Object.entries(entities as Record<string, unknown>).filter(
            (entry): entry is [string, number] => typeof entry[1] === "number",
        ),
    );
}

/**
 * The entity types the field offers (CLD-19): the tenant's `ENTITY` headers
 * among {@link OFFERED_ENTITY_TYPES}, each once, sorted by their shown name
 * (DD-128). A type the tenant has not loaded is not offered.
 * @param headers the typedef headers
 * @returns the names
 */
export function entityTypeNames(headers: readonly { name?: string | null; category?: string | null }[]): string[] {
    const names = new Set(
        headers
            .filter((header) => header.category === "ENTITY")
            .flatMap((header) => header.name ?? [])
            .filter((name) => OFFERED_ENTITY_TYPES.has(name)),
    );

    return [...names].sort((a, b) => nameDisplay(a).localeCompare(nameDisplay(b)) || a.localeCompare(b));
}

/**
 * The names other classifications show in a locale, lower-cased, for CLD-07's
 * no-repeat rule.
 * @param definitions the tenant's classification definitions
 * @param display the shown-name resolver
 * @param locale the locale
 * @param except the classification being renamed, which may keep its own name
 * @returns the taken names
 */
export function takenNames(
    definitions: readonly AtlasClassificationDef[],
    display: (name: string, locale?: string) => string,
    locale: string,
    except?: string,
): ReadonlySet<string> {
    return new Set(
        definitions
            .filter((definition) => definition.name && definition.name !== except)
            .map((definition) => display(definition.name ?? "", locale).toLowerCase()),
    );
}

/**
 * The definition a create sends (CLD-08, CLD-18): the name, the names as
 * options, the entity types chosen, and no attributes or super types.
 * @param name the internal name
 * @param names the names by locale
 * @param locales the locales the dialog offers
 * @param entityTypes the entity types it is limited to; empty for every type
 * @returns the definition to create
 */
export function newClassificationDef(
    name: string,
    names: LocaleNames,
    locales: readonly string[],
    entityTypes: readonly string[] = [],
): AtlasClassificationDef {
    return {
        name,
        options: optionsWithNames(undefined, names, locales, DISPLAY_NAME_OPTION),
        attributeDefs: [],
        superTypes: [],
        entityTypes: [...entityTypes],
    };
}

/**
 * The definition a rename sends (CLD-09, CLD-18, DD-1003): the definition as
 * read, with its `displayName.<locale>` options and its entity types changed.
 * @param stored the definition as read
 * @param names the names by locale
 * @param locales the locales the dialog offers
 * @param entityTypes the entity types it is limited to; empty for every type
 * @returns the definition to update
 */
export function renamedClassificationDef(
    stored: AtlasClassificationDef,
    names: LocaleNames,
    locales: readonly string[],
    entityTypes?: readonly string[],
): AtlasClassificationDef {
    return {
        ...stored,
        options: optionsWithNames(stored.options, names, locales, DISPLAY_NAME_OPTION),
        entityTypes: entityTypes === undefined ? (stored.entityTypes ?? []) : [...entityTypes],
    };
}

/**
 * The page's line for a failed write (CLD-10, CLD-20): "still in use" for a
 * delete's 409, "a tagged entity's type is left out" for the entity types', the
 * server's own `errorMessage` for any other client error, and a general line
 * for the rest, which the alerts drawer already reports (ALR-05).
 * @param error the failed call's error
 * @returns the message to show
 */
export function failureMessage(error: unknown): string {
    if (error instanceof HttpErrorResponse) {
        if (error.status === IN_USE_STATUS && error.error?.errorCode === ENTITY_TYPES_IN_USE) {
            return $localize`:@@classifications.admin.entityTypesInUse:Entities of a type this list leaves out carry this classification. Keep their types, or remove the classification from them first.`;
        }
        if (error.status === IN_USE_STATUS) {
            return $localize`:@@classifications.admin.inUse:This classification is still in use. Remove it from every entity first.`;
        }
        const server: unknown = error.error?.errorMessage;
        if (error.status >= 400 && error.status < 500 && typeof server === "string" && server !== "") {
            return server;
        }
    }

    return $localize`:@@classifications.admin.failed:The change could not be saved. Please try again.`;
}
