import type { EntityRelation, EntityView, ViewSectionInput } from "aurelius-atlas-data-access";

/**
 * Related entities whose cached overviews can change when a save replaces
 * relationship ends. Only the changed ends are returned, so an attribute-only
 * save does not invalidate every related view.
 */
export function changedRelatedGuids(
    before: EntityView | null,
    after: readonly ViewSectionInput[] | undefined,
): string[] {
    if (after === undefined) {
        return [];
    }

    const previous = new Map((before?.sections ?? []).map((section) => [section.attribute, guidsOf(section)]));
    const changed = new Set<string>();
    for (const section of after) {
        const next = guidsOf(section);
        const old = previous.get(section.attribute) ?? [];
        if (!sameGuids(old, next)) {
            for (const guid of [...old, ...next]) {
                changed.add(guid);
            }
        }
    }
    return [...changed];
}

function guidsOf(section: Pick<EntityRelation, "entities"> | ViewSectionInput): string[] {
    return (section.entities ?? []).map((entity) => (typeof entity === "string" ? entity : entity.guid));
}

function sameGuids(left: readonly string[], right: readonly string[]): boolean {
    return left.length === right.length && left.every((guid, index) => guid === right[index]);
}
