import type { AtlasEntity, EntityView } from "aurelius-atlas-data-access";

/**
 * The badge alias of a screen's entity (DET-26, DD-371): the header badge
 * of the details screen and the editor's static badge read it from the
 * entity's own attributes. The card bodies read their fields off the
 * view-family card since 16.5d (DD-616 superseded DD-367's field set: the
 * uniform body became the shared rich card, whose description is the
 * card's `definition`, DD-614), and a card badge reads the card shape's
 * own `typeAlias` field since 18.1 (MMS-09, DD-721).
 *
 * It lives in `search/shared/` because both screens own it (WFE-06, DD-807):
 * it started life in the details feature and the editor reached across for
 * it, which let a details refactor break the editor over a display rule
 * neither feature owns alone.
 */

/** What the rule reads: an entity's attribute values, from either door. */
type AttributeRecord = Pick<AtlasEntity, "attributes"> | Pick<EntityView, "attributes" | "typeAlias">;

/**
 * The badge's alias (DET-26): the view's resolved `typeAlias` when it is a
 * non-empty string, else `attributes.typeAlias` when it is legacy text. A
 * UUID-shaped value in the resolved field is display text too (DD-1049); only
 * an unresolved stored GUID is left out. No icon (DD-371 keeps DD-341's refusal).
 *
 * Callers must supply the view door's resolved view. When that view carries no
 * resolved `typeAlias`, the door decided there is no display alias (TGA-04), so
 * a UUID-shaped stored value is deliberately left out rather than shown raw.
 * @param entity the entity whose attributes hold the alias
 * @returns the alias, or undefined
 */
export function cardTypeAlias(entity: AttributeRecord): string | undefined {
    if ("typeAlias" in entity && typeof entity.typeAlias === "string" && entity.typeAlias !== "") {
        return entity.typeAlias;
    }
    const stored = entity.attributes?.["typeAlias"];
    return typeof stored === "string" && stored !== "" && !isTypeAliasGuid(stored) ? stored : undefined;
}

/** Whether a stored alias is a vocabulary GUID rather than legacy display text. */
export function isTypeAliasGuid(value: string | undefined): boolean {
    return value !== undefined && /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(value);
}

/**
 * Whether two vocabulary GUIDs name the same entry, compared case-insensitively
 * in canonical lower-case form (DD-1047). Non-GUID values compare as-is.
 */
export function sameTypeAliasGuid(left: string | undefined, right: string | undefined): boolean {
    if (left === undefined || right === undefined) {
        return left === right;
    }
    if (!isTypeAliasGuid(left) || !isTypeAliasGuid(right)) {
        return left === right;
    }
    return left.toLowerCase() === right.toLowerCase();
}

/**
 * The webapp's advisory label key: trimmed and lower-cased, matching the
 * server's case-insensitive alias comparison (DD-1054, DD-1052).
 */
export function normalizeTypeAliasLabel(value: string): string {
    return value.trim().toLowerCase();
}

/**
 * Whether two alias labels name the same option, ignoring case and outer
 * whitespace (DD-1054). The server remains authoritative for uniqueness (DD-1052).
 */
export function sameTypeAliasLabel(left: string, right: string): boolean {
    return normalizeTypeAliasLabel(left) === normalizeTypeAliasLabel(right);
}
