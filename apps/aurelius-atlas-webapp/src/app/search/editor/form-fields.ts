import {
    AtlasAttributeDef,
    AtlasEntity,
    AtlasEntityDef,
    AtlasEnumDef,
    AtlasRelatedEntity,
    AtlasRelationshipAttributeDef,
    AtlasRelationshipDef,
} from "aurelius-atlas-data-access";

/** The input one editor field renders. */
export type EditorFieldKind = "text" | "markdown" | "number" | "boolean" | "date" | "enum" | "multi" | "typeAlias";

/** One model slot: the value a field of any kind holds (DD-354). The drawer
 * owns the model and the field renderer reads it, so the type sits here with
 * the field shape both of them speak. */
export type EditorValue = string | number | boolean | string[] | null;

/** An enum option row (EDT-03's enum kind — the Select's `displayField`). */
export type EnumRow = { value: string };

/** A type alias option row: its vocabulary GUID and display label. */
export type TypeAliasRow = { value: string; label: string };

/** One form control: its name, the input to render, and its label/state. */
export type EditorField = {
    /** The entity attribute this control writes. */
    readonly name: string;
    readonly kind: EditorFieldKind;
    /** The label text (the catalogue string, `displayName`, or the name). */
    readonly label: string;
    readonly required: boolean;
    /** A unique attribute other than `name` — it locates the entity (EDT-03). */
    readonly disabled: boolean;
    /** The enum's values, by ordinal — only for `kind === "enum"`. */
    readonly enumValues?: readonly string[];
};

/**
 * The localized strings for the attributes the catalogue names (EDT-11, and
 * every attribute the shipped metamodel renders since 7-33: `name`,
 * `description`, and one key per attribute — EDT-33). The component builds
 * these with `$localize` and passes them in — the helper stays pure.
 */
export type EditorLabels = Readonly<Record<string, string>>;

/** The attribute key the details box shows as the description (DET-10/DD-320).
 * It was two keys until 18.8 (ADR 070), which retired `definition` in favour of
 * Atlas's own `description`. Exported only so the WFE-05 guard
 * (`form-rules.spec.ts`) can hold it against the fixture the server's own tests
 * produce (DD-805). */
export const DESCRIPTION_KEYS = ["description"] as const;

/** The base attributes no Aurelius editor offers (EDT-37, DD-832): the owner,
 * the display name the header already shows, and Atlas's free-text note. The
 * store still holds all three and the details panels still print them; the
 * editor builds no control for them and its save body names none of the three
 * keys, so the door leaves what is stored untouched (AVW-05). Exported for the
 * body builder (`view-as-entity.ts`), which drops the keys it would otherwise
 * carry back from the read. */
export const HIDDEN_BASE_ATTRIBUTES = new Set(["owner", "displayName", "userDescription"]);

/** The primitive numeric `typeName`s (Atlas's built-in numeric types). Exported only
 * for the same WFE-05 guard; `bigint` was never one (the server's primitives carry
 * `biginteger` and `bigdecimal`), which is the drift that guard exists to catch. */
export const NUMERIC_TYPES = new Set(["int", "long", "float", "double", "byte", "short", "biginteger", "bigdecimal"]);

/** The name that never renders and the header field that is never an attribute. */
const DROPPED_ATTRIBUTES = new Set(["qualifiedName", "guid"]);

/** The static reading order of the editor's fields (EDT-03/EDT-13 as amended,
 * DD-1014): the fields that logically sit side by side, in the order the team
 * reads them — the identity pair (`typeAlias` beside `name`, the shape the
 * data domain's mockup drew), then the relationships the team has pinned:
 * the data entity's (domain, attributes, parent, child, owner, steward,
 * source), the data attribute's (entity, fields, owner, steward, source),
 * the dataset's (collections, fields, parent, child, input, output, source),
 * and the data domain's (domain lead, source, entity) — the source tail is
 * shared by every pinned form, so the list carries it once and each type's
 * own ends ride ahead of it. The remaining relationship ends and plain
 * attributes follow, and the prose field closes the form. The order is keyed
 * by attribute name and shared by both builders (the pickers read the same
 * list), so a translation never moves a field away from its logical
 * neighbour. A field the list does not name is not dropped: it still renders,
 * after every named one and in the alphabetical order of its label
 * (DD-727's rule kept as the tail), so an installed type's own attributes
 * keep a readable place. The list holds every attribute the shipped
 * metamodel renders plus the legacy model's people/lineage names the
 * catalogue still labels. */
export const STATIC_FIELD_ORDER = [
    // Identity: the alias names the type, the name names the entity.
    "typeAlias",
    "name",
    // The data entity's relationships, in the order the team reads them:
    // where it sits (domain, parent, children) before what it holds
    // (attributes), then the people pair and the source.
    "dataDomain",
    "parentEntity",
    "childEntity",
    "attributes",
    // The data attribute's relationships: its entity and fields ride ahead
    // of the people pair the three forms share.
    "dataEntity",
    "fields",
    // The dataset's relationships: its collections, parent and child ride
    // ahead of the people pair and the source the pinned forms share.
    "collections",
    "parentDataset",
    "childDataset",
    "inputToProcesses",
    "outputFromProcesses",
    // The people pair, shared by the domain, entity and attribute forms.
    "businessOwner",
    "steward",
    // The source tail, shared by every pinned form.
    "source",
    // The data domain's own ends (its lead rides the people block).
    "domainLead",
    // The remaining relationship ends and the type's own attributes.
    "processOwner",
    "attributeType",
    "fieldType",
    "optionalField",
    "childField",
    "childSystem",
    "systems",
    "datasets",
    "processes",
    // The prose field closes the form (DD-990): it is the tallest control,
    // so nothing short waits behind its two rows.
    "description",
] as const;

/** Whether one field name sits in {@link STATIC_FIELD_ORDER}. */
function isNamedField(name: string): boolean {
    return staticRank(name) < STATIC_FIELD_ORDER.length;
}

/** Relationship ends the editor never offers a picker for (EDT-36, DD-828).
 * `meanings` is the glossary model's term assignments — the `Referenceable`
 * end every shipped type inherits. No Aurelius screen reads term assignments
 * back: the details table drops the attribute under DET-11. Dropping the def
 * here means no picker is built, so the save body carries no `meanings` key
 * and the door leaves any stored assignments untouched (AVW-05).
 *
 * `source` is hidden by the team's choice (DD-1023), not because the end is
 * wrong: source attribution is being reworked, and until that lands the
 * picker is not offered on any form. The drop is the same mechanism as
 * `meanings`' — no picker, no `source` key in the save body — so a stored
 * source edge survives an unrelated edit untouched (AVW-05). The name stays
 * in {@link STATIC_FIELD_ORDER} and the override lists so restoring the
 * picker is one line back. */
const HIDDEN_RELATIONSHIPS = new Set(["meanings", "source"]);

/**
 * The field kinds for the shipped store's `typeName` values, so a reviewer can
 * see the coverage (EDT-03): string/`boolean`/`date`/enum → their inputs;
 * the numeric set → number; `array<string>` with LIST/SET cardinality → multi;
 * every other type (struct, `map<…>`, `array<struct>`, `array<entity>`) and
 * every relationship attribute renders nothing and passes a save untouched.
 */
function kindOf(def: AtlasAttributeDef, enumNames: ReadonlySet<string>): EditorFieldKind | null {
    const typeName = def.typeName ?? "";

    if (enumNames.has(typeName)) {
        return "enum";
    }
    if (def.cardinality === "LIST" || def.cardinality === "SET") {
        // Only a list of plain strings is editable here; a list of entity or
        // struct references (Process inputs, replicatedFrom) is 7.7c's.
        return typeName === "array<string>" ? "multi" : null;
    }
    if (typeName === "string") {
        if (def.name === "typeAlias") {
            return "typeAlias";
        }
        // The one prose key rides the markdown field (EDT-20, DD-352); every
        // other string stays a plain text input (EDT-03).
        return DESCRIPTION_KEYS.includes(def.name as (typeof DESCRIPTION_KEYS)[number]) ? "markdown" : "text";
    }
    if (typeName === "boolean") {
        return "boolean";
    }
    if (typeName === "date") {
        return "date";
    }
    if (NUMERIC_TYPES.has(typeName)) {
        return "number";
    }
    return null;
}

/**
 * The definition and its supertype chain, each definition yielded once in
 * BFS order (the shipped defs carry only their own attributes, so `DataSet`'s
 * fields live on `Asset`/`Referenceable` — the walk is required, EDT-03).
 * Shared by the plain attributes and the relationship attributes (EDT-13).
 * @param def the entity definition to walk
 * @param defsByName every entity definition by name (for the supertype links)
 * @returns the definitions of the chain, the walked definition first
 */
function* walkDefChain(
    def: AtlasEntityDef,
    defsByName: ReadonlyMap<string, AtlasEntityDef>,
): Generator<AtlasEntityDef> {
    const seenDefs = new Set<string>();
    const queue: AtlasEntityDef[] = [def];

    while (queue.length > 0) {
        const current = queue.shift() as AtlasEntityDef;
        if (current.name) {
            if (seenDefs.has(current.name)) {
                continue;
            }
            seenDefs.add(current.name);
        }
        yield current;
        for (const superName of current.superTypes ?? []) {
            const superDef = defsByName.get(superName);
            if (superDef) {
                queue.push(superDef);
            }
        }
    }
}

/**
 * The definition and its supertype chain, first-wins by attribute name (EDT-03).
 * @param def the entity definition to walk
 * @param defsByName every entity definition by name (for the supertype links)
 * @returns the merged attribute definitions, definition's own first
 */
function collectAttributeDefs(
    def: AtlasEntityDef,
    defsByName: ReadonlyMap<string, AtlasEntityDef>,
): AtlasAttributeDef[] {
    const merged: AtlasAttributeDef[] = [];
    const seenNames = new Set<string>();

    for (const current of walkDefChain(def, defsByName)) {
        for (const attribute of current.attributeDefs ?? []) {
            if (attribute.name && !seenNames.has(attribute.name)) {
                seenNames.add(attribute.name);
                merged.push(attribute);
            }
        }
    }

    return merged;
}

/**
 * The localized label for an attribute or relationship-attribute name
 * (EDT-03, EDT-33, EDT-34): the catalogue string, else `displayName`, else the
 * raw name. A trailing `*` is dropped: the legacy catalogue bakes the required
 * star into the label (`Name*`/`Naam*`) while the editor template paints its
 * own red one, which would print the star twice (DD-356). The change list
 * shares this lookup so its tables name a field as the form does (HST-12).
 * @param name the attribute's wire name
 * @param labels the localized strings for the catalogue-named attributes
 * @param displayName the definition's own display name, when it carries one
 * @returns the label to show
 */
export function fieldLabel(name: string, labels: EditorLabels, displayName?: string | null): string {
    const label = labels[name] ?? displayName ?? name;

    // One backward scan drops the star run, then the space before it — no
    // regex, so a whitespace/star-heavy label cannot backtrack (S5852).
    const trimmed = label.trimEnd();
    let end = trimmed.length;
    while (end > 0 && trimmed.charAt(end - 1) === "*") {
        end -= 1;
    }

    return trimmed.slice(0, end).trimEnd();
}

/**
 * The field's label (EDT-03): its name through {@link fieldLabel}.
 * @param def the attribute definition
 * @param labels the localized strings for the catalogue-named attributes
 * @returns the label to show
 */
function labelOf(def: AtlasAttributeDef, labels: EditorLabels): string {
    return fieldLabel(def.name ?? "", labels, def.displayName);
}

/** The per-type relationship order overrides (EDT-13 as amended, DD-1016): a
 * type whose relationships read in an order the shared list cannot carry —
 * the dataset's Collections ahead of Fields, the data field's Dataset ahead
 * of its attributes — names its own sequence here, keyed by the type's name.
 * The override replaces the shared list's slots for the names it carries;
 * every other name keeps the shared list's rank, and a name no list carries
 * keeps the alphabetical tail. An override is a list of the type's own
 * relationship-attribute names, in reading order. */
const TYPE_RELATIONSHIP_ORDER: Readonly<Record<string, readonly string[]>> = {
    // The dataset reads Collections → Parent → Child → Fields → Input →
    // Output → Source: where it sits before what it holds, the way every
    // pinned form reads. The shared list carries Fields ahead of Collections
    // for the data attribute's sake, so the dataset overrides its own seven.
    m4i_dataset: [
        "collections",
        "parentDataset",
        "childDataset",
        "fields",
        "inputToProcesses",
        "outputFromProcesses",
        "source",
    ],
    // The data field reads Dataset → Parent → Child → Data Attributes →
    // Data Quality → Source; the shared list carries `attributes` and
    // `datasets` far apart, so the field overrides its own six.
    m4i_field: ["datasets", "parentField", "childField", "attributes", "dataQuality", "source"],
    // The collection reads Systems → Datasets → Source; the shared list
    // carries `datasets` ahead of `systems`, so the collection overrides
    // its own three.
    m4i_collection: ["systems", "datasets", "source"],
    // The system reads Parent → Child → Collections → Processes → Source:
    // where it sits before what it holds. The shared list carries `processes`
    // far from `collections`, so the system overrides its own five.
    m4i_system: ["parentSystem", "childSystem", "collections", "processes", "source"],
    // The data domain reads Data Entities → Domain Leads → Source; the
    // shared list carries `domainLead` behind the people pair and the
    // source, so the domain overrides its own three.
    m4i_data_domain: ["dataEntity", "domainLead", "source"],
    // The person reads Domain Leads → Business Owner Entities → Business
    // Owner Attributes → Steward Entities → Steward Attributes → Process
    // Owners → Sources, the order the role groups read in the mockup (the owner pair,
    // then the steward pair, then the process); the shared list carries the
    // owner/steward names far apart, so the person overrides its own seven.
    // `ProcessOwner` is the metamodel's own spelling (capital P) — the
    // picker's name, not the list's.
    m4i_person: [
        "domainLead",
        "businessOwnerEntity",
        "businessOwnerAttribute",
        "stewardEntity",
        "stewardAttribute",
        "ProcessOwner",
        "source",
    ],
    // The process reads System → Process Owners → Inputs → Outputs → Sources;
    // `inputs` and `outputs` are not in the shared list at all, so the
    // process overrides its own five.
    m4i_generic_process: ["system", "processOwner", "inputs", "outputs", "source"],
};

/** The static order rank of one field name (DD-1014): its position in
 * {@link STATIC_FIELD_ORDER}, or a rank past every named field so an
 * unnamed field sorts after them all.
 * @param name the field's attribute name
 * @returns the rank the sort reads
 */
function staticRank(name: string): number {
    const rank = STATIC_FIELD_ORDER.indexOf(name as (typeof STATIC_FIELD_ORDER)[number]);

    return rank === -1 ? STATIC_FIELD_ORDER.length : rank;
}

/** The per-type rank of one relationship name (DD-1016): its position in the
 * type's override list, or null when the type carries no override or the
 * name is not in it — the shared list's rank then reads.
 * @param typeName the entity type being edited
 * @param name the relationship's attribute name
 * @returns the override rank, or null
 */
function typeRank(typeName: string, name: string): number | null {
    const override = TYPE_RELATIONSHIP_ORDER[typeName];
    if (!override) {
        return null;
    }

    const rank = override.indexOf(name);

    return rank === -1 ? null : rank;
}

/**
 * The editor's field sort (EDT-03/EDT-13 as amended, DD-1014/DD-1016): both
 * builders ride one comparator, so a plain field and a picker answer the
 * same reading order. A field the static list names sits at its listed slot;
 * a type with an override list (DD-1016) reads its own names in that list's
 * order, ahead of the shared list's ranks. A field no list names keeps an
 * affordance of its own — it still renders, after every named one and in the
 * alphabetical order of the label the reader sees (DD-727's rule kept as the
 * tail), with the raw name only breaking a tie — so an installed type's own
 * attributes never disappear from the form.
 * @param a the first field
 * @param b the second field
 * @param typeName the entity type being edited (the override lookup's key)
 * @returns the sort comparison
 */
function compareFields(
    a: { name: string; label: string },
    b: { name: string; label: string },
    typeName: string,
): number {
    const rankA = typeRank(typeName, a.name) ?? staticRank(a.name);
    const rankB = typeRank(typeName, b.name) ?? staticRank(b.name);
    const namedA = typeRank(typeName, a.name) !== null || isNamedField(a.name);
    const namedB = typeRank(typeName, b.name) !== null || isNamedField(b.name);
    if (namedA && namedB) {
        return rankA - rankB;
    }
    if (namedA !== namedB) {
        return namedA ? -1 : 1;
    }

    return a.label.localeCompare(b.label) || a.name.localeCompare(b.name);
}

/**
 * The editor's form fields for an entity definition, in the static reading
 * order {@link STATIC_FIELD_ORDER} states (EDT-03 as amended, DD-1014): the
 * identity pair, the people pairs, the type's own attributes, the prose field
 * last. A field the list does not name falls back to DD-727's rule — by the
 * label the reader sees, the name only breaking a tie — so an installed
 * type's own fields still read alphabetically after the named ones. The
 * prose field rides the list's last slot, so a short control never waits
 * behind the markdown editor's two rows in the two-column grid
 * (EDT-40, DD-989/DD-990).
 * @param entityDef the entity's own definition
 * @param defsByName every entity definition by name (the supertype walk)
 * @param enumsByName every enum definition by name (the enum values + the
 *   `typeName` → enum lookup)
 * @param labels the localized strings for the catalogue-named attributes
 * @returns the fields to render
 */
export function buildFields(
    entityDef: AtlasEntityDef,
    defsByName: ReadonlyMap<string, AtlasEntityDef>,
    enumsByName: ReadonlyMap<string, AtlasEnumDef>,
    labels: EditorLabels = {},
): EditorField[] {
    const enumNames = new Set(enumsByName.keys());
    const fields: EditorField[] = [];

    for (const def of collectAttributeDefs(entityDef, defsByName)) {
        if (!def.name || DROPPED_ATTRIBUTES.has(def.name) || HIDDEN_BASE_ATTRIBUTES.has(def.name)) {
            continue;
        }
        const kind = kindOf(def, enumNames);
        if (!kind) {
            continue;
        }
        fields.push({
            name: def.name,
            kind,
            label: labelOf(def, labels),
            required: def.name === "name" || def.isOptional === false,
            disabled: Boolean(def.isUnique) && def.name !== "name",
            ...(kind === "enum"
                ? {
                      enumValues: (enumsByName.get(def.typeName ?? "")?.elementDefs ?? [])
                          .slice()
                          .sort((a, b) => (a.ordinal ?? 0) - (b.ordinal ?? 0))
                          .map((element) => element.value ?? "")
                          .filter((value) => value !== ""),
                  }
                : {}),
        });
    }

    // The static reading order (EDT-03 as amended, DD-1014), with the
    // alphabetical fallback the shared comparator carries: a field the list
    // does not name still renders — after every named one, by the label the
    // reader sees — so an installed type's own attributes are never dropped
    // from the form. The type's override list (DD-1016) reads first for the
    // names it carries.
    return fields.sort((a, b) => compareFields(a, b, entityDef.name ?? ""));
}

/** The shared fields a quality rule edits beside its own configuration
 * (EDT-27): the rule's name and its rule description. Every other attribute
 * of `m4i_data_quality` belongs to the rule form's own controls (EDT-25/26)
 * or stays out of the editor (EDT-27's body rule). */
const QUALITY_GENERAL_FIELDS = ["name", "ruleDescription"] as const;

/**
 * The general section's fields for a quality rule (EDT-27, DD-1017): the two
 * shared attributes — `name` and `ruleDescription` — built exactly as
 * {@link buildFields} builds them, so the rule's general half rides the same
 * renderer, the same grid and the same save merge as every other type's. The
 * rule description is the prose key of this type, so it rides the markdown
 * editor (EDT-20's shape) and takes the grid's full row (EDT-40).
 * @param entityDef the rule type's own definition
 * @param defsByName every entity definition by name (the supertype walk)
 * @param enumsByName every enum definition by name
 * @param labels the localized strings for the catalogue-named attributes
 * @returns the two fields, name first
 */
export function buildQualityGeneralFields(
    entityDef: AtlasEntityDef,
    defsByName: ReadonlyMap<string, AtlasEntityDef>,
    enumsByName: ReadonlyMap<string, AtlasEnumDef>,
    labels: EditorLabels = {},
): EditorField[] {
    const wanted = new Set<string>(QUALITY_GENERAL_FIELDS);

    return (
        buildFields(entityDef, defsByName, enumsByName, labels)
            .filter((field) => wanted.has(field.name))
            // `ruleDescription` is the rule's prose key (EDT-27): it rides the
            // markdown editor and the grid's full row, the way `description`
            // does for every other type (EDT-20, DD-352). The kind is the only
            // difference; the label, the required mark and the merge do not move.
            .map((field) => (field.name === "ruleDescription" ? { ...field, kind: "markdown" as const } : field))
    );
}

/**
 * Whether one plain attribute field is the prose field — the markdown
 * editor over the description key (EDT-20, DD-352). It is the one control
 * whose anatomy is two rows tall (its Write/Preview tabs over its textarea),
 * so the resolver answers it last in the field set (EDT-03, DD-990) and the
 * grid gives it the full row (EDT-40). The kind carries the fact: only the
 * description key maps to `markdown` (EDT-20, SPA-06).
 * @param field the field the resolver built
 * @returns whether the field is the prose field
 */
export function isProseField(field: EditorField): boolean {
    return field.kind === "markdown";
}

/**
 * Whether one plain attribute field takes the full row of the editor's
 * two-column grid (EDT-40, DD-989). The wide set is the kinds that cannot
 * be read or used at half width: the prose field (a markdown editor), the
 * repeating list (its rows need the room), and the checkbox (its label and
 * banner lines wrap badly beside another field). Every other kind (text,
 * number, date, enum) takes half a row and pairs with its neighbour in the
 * resolved order — `name` among them, so the type field and the Name field
 * share the grid's first row, as the mockup draws them. The classification
 * box and the relationship pickers ride their own sections and are full-row
 * by their anatomy, outside this rule. Exported for the field renderer,
 * which paints the full-row class.
 * @param field the field the resolver built
 * @returns whether the field spans both columns
 */
export function isWideField(field: EditorField): boolean {
    return field.kind === "markdown" || field.kind === "multi" || field.kind === "boolean";
}

/**
 * One relationship-attribute picker's field (EDT-13): the def-driven data the
 * editor renders and the save writes. The picker component itself lives in
 * the webapp (DD-341); the descriptor and the merge/seed rules live here,
 * next to the plain fields' own (EDT-15/EDT-16).
 */
export type RelationshipField = {
    /** The `relationshipAttributes` key this picker owns. */
    readonly name: string;
    /** The label text: the catalogue string, else the attribute's `displayName`, else
     * its name (EDT-34, 7.33). The target type is not repeated here — the chips lead
     * with it (DD-341, DD-724). */
    readonly label: string;
    /** The entity type the picker searches for (the def's, unwrapped). */
    readonly targetType: string;
    /** `SINGLE` holds one entity, `SET`/`LIST` hold many (EDT-13). */
    readonly single: boolean;
    /** A definition whose `isOptional` is `false` carries the marker (EDT-13/17). */
    readonly required: boolean;
    /** The definition's relationship type, sent in every entry (EDT-16). */
    readonly relationshipTypeName?: string;
    /** The 18.3 parent group this field's `mutuallyExclusive` constraint names
     * (PME-10), only when another field of the same type shares it — a lone
     * group enforces nothing (PME-03), so it is omitted. The editor reads it
     * to make the group's members mutually exclusive in the form. */
    readonly parentGroup?: string;
    /** Whether the picker adds children (RPS-07): a `SET` whose relationship's
     * other end is a `SINGLE` child end (HCA-01). The picker filters its search
     * to candidates that hold no parent on it, since a held candidate would
     * move. Omitted for every other picker, so the child-side and the plain
     * association pickers search everything as before. */
    readonly parentSide?: boolean;
};

/** The constraint type of 18.3's parent choice (PME-01) and its group parameter
 * — the same strings the server's model and metamodel use. */
const CONSTRAINT_MUTUAL_EXCLUSION = "mutuallyExclusive";
const CONSTRAINT_PARAM_GROUP = "group";

/** The parent group one relationship definition names (PME-01, PME-03): the
 * `group` param of a `mutuallyExclusive` constraint, or null when it carries
 * none or names a blank group.
 * @param def the derived relationship-attribute definition
 * @returns the group name, or null
 */
function parentGroupOf(def: AtlasRelationshipAttributeDef): string | null {
    for (const constraint of def.constraints ?? []) {
        if (constraint?.type !== CONSTRAINT_MUTUAL_EXCLUSION) {
            continue;
        }
        const group = constraint.params?.[CONSTRAINT_PARAM_GROUP];

        return typeof group === "string" && group !== "" ? group : null;
    }

    return null;
}

/** Whether one relationship attribute adds children (RPS-07): a `SET` whose
 * relationship's other end is a `SINGLE` child end (HCA-01). The attribute's
 * name picks its own end — the two ends of a relationship always name
 * different attributes, so the name alone tells them apart.
 * @param def the derived relationship-attribute definition
 * @param relationships every relationship definition by name
 */
function parentSideOf(
    def: AtlasRelationshipAttributeDef,
    relationships: ReadonlyMap<string, AtlasRelationshipDef>,
): boolean {
    if (def.cardinality !== "SET") {
        return false;
    }
    const relationship = relationships.get(def.relationshipTypeName ?? "");
    const ends = [relationship?.endDef1, relationship?.endDef2].filter((end) => end !== null && end !== undefined);
    const mine = ends.find((end) => end.name === def.name);
    const opposite = ends.find((end) => end !== mine);

    return mine !== undefined && opposite?.cardinality === "SINGLE";
}

/** One chosen relationship target — a chip's value and a save entry (EDT-15). */
export type RelationshipPick = {
    readonly guid: string;
    readonly typeName: string;
    readonly displayText?: string;
    readonly qualifiedName?: string;
};

/** `array<X>` → `X`; anything else unchanged (EDT-13's target unwrap). */
function unwrapArrayType(typeName: string): string {
    const match = /^array<(.+)>$/.exec(typeName);

    return match?.[1] ?? typeName;
}

/**
 * The definition and its supertype chain, first-wins by relationship-attribute
 * name — the same walk and merge the plain attributes get (EDT-13, DD-338).
 * A dropped attribute, a hidden end (EDT-36), and a name two definitions carry
 * are left to the first.
 * @param def the entity definition to walk
 * @param defsByName every entity definition by name (for the supertype links)
 * @returns the merged relationship-attribute definitions, by name
 */
function collectRelationshipAttributeDefs(
    def: AtlasEntityDef,
    defsByName: ReadonlyMap<string, AtlasEntityDef>,
): Map<string, AtlasRelationshipAttributeDef> {
    const merged = new Map<string, AtlasRelationshipAttributeDef>();

    for (const current of walkDefChain(def, defsByName)) {
        for (const attribute of current.relationshipAttributeDefs ?? []) {
            if (
                attribute.name &&
                !merged.has(attribute.name) &&
                !DROPPED_ATTRIBUTES.has(attribute.name) &&
                !HIDDEN_RELATIONSHIPS.has(attribute.name)
            ) {
                merged.set(attribute.name, attribute);
            }
        }
    }

    return merged;
}

/**
 * The relationship-attribute fields for an entity definition, from its own
 * `relationshipAttributeDefs` and its supertype chain — the same walk and the
 * same first-wins merge EDT-03 makes (EDT-13, DD-338). A name two definitions
 * carry once keeps the first definition's `relationshipTypeName`.
 * @param entityDef the entity's own definition
 * @param defsByName every entity definition by name (for the supertype links)
 * @param labels the localized strings, shared with the plain fields (EDT-34)
 * @param relationshipDefs every relationship definition by name — the parent-side
 * test reads the opposite end from them (RPS-07); without them no picker filters
 * @param pluralLabels the plural strings for the names that read singular on
 * one form and plural on another (EDT-34 as amended, DD-1026); a `SET`/`LIST`
 * picker reads this map first, a `SINGLE` picker reads `labels` alone
 * @returns the picker fields, in the static order {@link STATIC_FIELD_ORDER}
 * states (DD-1014); a name the list does not carry falls back to label order
 */
export function buildRelationshipFields(
    entityDef: AtlasEntityDef,
    defsByName: ReadonlyMap<string, AtlasEntityDef>,
    labels: EditorLabels = {},
    relationshipDefs: readonly AtlasRelationshipDef[] = [],
    pluralLabels: EditorLabels = {},
): RelationshipField[] {
    const merged = collectRelationshipAttributeDefs(entityDef, defsByName);

    const byRelationship = new Map<string, AtlasRelationshipDef>();
    for (const def of relationshipDefs) {
        if (def.name) {
            byRelationship.set(def.name, def);
        }
    }

    const fields: RelationshipField[] = [];
    for (const def of merged.values()) {
        const typeName = def.typeName ?? "";
        if (typeName !== "") {
            const name = def.name as string;
            const single = (def.cardinality ?? "SINGLE") === "SINGLE";
            // A multi-valued picker reads its plural string where the catalogue
            // carries one (DD-1026); a single-valued one never does.
            const label = single ? labels[name] : (pluralLabels[name] ?? labels[name]);
            fields.push(
                relationshipFieldOf(
                    def,
                    name,
                    unwrapArrayType(typeName),
                    label,
                    parentGroupOf(def),
                    parentSideOf(def, byRelationship),
                ),
            );
        }
    }

    // A group only enforces when a second field of the type shares it (PME-03):
    // count the members, then drop the group from any field that stands alone.
    const membersPerGroup = new Map<string, number>();
    for (const field of fields) {
        if (field.parentGroup !== undefined) {
            membersPerGroup.set(field.parentGroup, (membersPerGroup.get(field.parentGroup) ?? 0) + 1);
        }
    }
    const enforced: RelationshipField[] = fields.map((field) =>
        field.parentGroup !== undefined && membersPerGroup.get(field.parentGroup) === 1
            ? { ...field, parentGroup: undefined }
            : field,
    );

    // The same static reading order as the plain fields, on the same
    // comparator (EDT-13 as amended, DD-1014/DD-1016): the pickers sit where
    // {@link STATIC_FIELD_ORDER} places them — or where the type's override
    // list (DD-1016) places the names it carries — and a picker name no list
    // carries still renders, after every named one, by the label the reader
    // sees, so an installed type's own end is never dropped.
    return enforced.sort((a, b) => compareFields(a, b, entityDef.name ?? ""));
}

/**
 * The pickers currently blocked by 18.3's parent choice (PME-10, DD-751):
 * a field of a parent group whose *other* members already hold a value.
 * Filling one member makes the others unfillable — the rule the server
 * enforces on save (PME-07), made impossible in the form instead of reported
 * after the fact. The check rides the picker values, so it moves with the
 * edits, and it never blocks a field that holds a value itself: the one the
 * user filled stays live, so it can be deleted and the choice switched. A
 * field with no parent group is never blocked.
 *
 * This is the pure rule (WFE-04, DD-806): the component only feeds it its
 * fields and current picker values, and reads the disabled flag off the
 * result. PME-01 and PME-03 build the fields' `parentGroup`s; this decides
 * which of them the current edits block.
 * @param fields the picker fields (their `parentGroup`s, PME-01/PME-03)
 * @param picksByName the current picks per field name — a non-empty list is
 *  a held member (the editor's `relationshipValues()`)
 * @returns the names of the fields a filled sibling of the same group blocks
 */
export function blockedRelationshipNames(
    fields: readonly RelationshipField[],
    picksByName: ReadonlyMap<string, readonly unknown[]>,
): ReadonlySet<string> {
    const held = new Set<string>();
    for (const field of fields) {
        if (field.parentGroup !== undefined && (picksByName.get(field.name)?.length ?? 0) > 0) {
            held.add(field.parentGroup);
        }
    }
    if (held.size === 0) {
        return new Set<string>();
    }

    return new Set(
        fields
            .filter(
                (field) =>
                    field.parentGroup !== undefined &&
                    held.has(field.parentGroup) &&
                    (picksByName.get(field.name)?.length ?? 0) === 0,
            )
            .map((field) => field.name),
    );
}

/** The picker field one merged relationship definition becomes (EDT-13).
 * The label is the catalogue string where one exists, else the `displayName`,
 * else the name — the legacy's translated string alone, with no target-type
 * bracket (EDT-34, 7.33, DD-724): the chips already lead with the type (DD-341).
 * `targetType` keeps the raw name the search and save ride. */
function relationshipFieldOf(
    def: AtlasRelationshipAttributeDef,
    name: string,
    target: string,
    label?: string,
    parentGroup?: string | null,
    parentSide?: boolean,
): RelationshipField {
    return {
        name,
        label: label ?? def.displayName ?? name,
        targetType: target,
        single: (def.cardinality ?? "SINGLE") === "SINGLE",
        required: def.isOptional === false,
        ...(def.relationshipTypeName ? { relationshipTypeName: def.relationshipTypeName } : {}),
        ...(parentGroup !== null && parentGroup !== undefined ? { parentGroup } : {}),
        ...(parentSide === true ? { parentSide: true } : {}),
    };
}

/**
 * What a search answer's row must carry to become a pick: the Atlas header
 * (EDT-14's old door) and the view family's card (EDT-33, DD-711) both fit
 * it structurally, so no conversion rides between the picker and the value.
 */
export type RelationshipPickSource = {
    guid?: string | null;
    typeName?: string | null;
    displayText?: string | null;
    qualifiedName?: string | null;
};

/** The entry a found entity or a seed row becomes, or null without a guid. */
function pickFrom(source: RelationshipPickSource): RelationshipPick | null {
    if (typeof source.guid !== "string" || source.guid === "") {
        return null;
    }

    return {
        guid: source.guid,
        typeName: source.typeName ?? "",
        ...(typeof source.displayText === "string" && source.displayText !== ""
            ? { displayText: source.displayText }
            : {}),
        ...(typeof source.qualifiedName === "string" && source.qualifiedName !== ""
            ? { qualifiedName: source.qualifiedName }
            : {}),
    };
}

/**
 * The pick entry a search answer contributes (EDT-14's pick path — the
 * component keeps no copy of the wire shape).
 * @param entity the search result's row — an Atlas header or a view card
 * @returns the chip's value, or null when it carries no guid to attach
 */
export function relationshipEntry(entity: RelationshipPickSource): RelationshipPick | null {
    return pickFrom(entity);
}

/** A read's `relationshipAttributes` value as a list of related entities. */
function asRelatedList(value: unknown): AtlasRelatedEntity[] {
    if (Array.isArray(value)) {
        return value as AtlasRelatedEntity[];
    }
    if (value !== null && typeof value === "object") {
        return [value as AtlasRelatedEntity];
    }

    return [];
}

/**
 * The picker seeds for the fields, read off the entity (EDT-15): each key's
 * list keeps only the `ACTIVE` entries (the server keeps removed edges in the
 * read as `DELETED`); a `SINGLE` field seeds from the first ACTIVE entry;
 * create mode (no `relationshipAttributes`) seeds nothing.
 * @param entity the entity being edited
 * @param fields the picker fields to seed
 * @returns the field name → chips map
 */
export function seedRelationshipValues(
    entity: AtlasEntity,
    fields: readonly RelationshipField[],
): Record<string, RelationshipPick[]> {
    const stored = entity.relationshipAttributes ?? {};
    const values: Record<string, RelationshipPick[]> = {};

    for (const field of fields) {
        const picks: RelationshipPick[] = [];
        for (const row of asRelatedList(stored[field.name])) {
            if (row.relationshipStatus !== undefined && row.relationshipStatus !== "ACTIVE") {
                continue; // EDT-15: a DELETED edge is never seeded, shown, or echoed
            }
            const pick = pickFrom(row);
            if (pick !== null) {
                picks.push(pick);
            }
            if (field.single) {
                break;
            }
        }
        values[field.name] = picks;
    }

    return values;
}

/** The save entry one chip becomes (EDT-16's shape — no relationshipGuid). */
function saveEntry(pick: RelationshipPick, field: RelationshipField): Record<string, unknown> {
    return {
        guid: pick.guid,
        typeName: pick.typeName,
        ...(pick.displayText !== undefined ? { displayText: pick.displayText } : {}),
        ...(field.relationshipTypeName !== undefined ? { relationshipType: field.relationshipTypeName } : {}),
        relationshipStatus: "ACTIVE",
    };
}

/**
 * The merged entity for a relationship save (EDT-16), applied on top of
 * {@link mergeOntoEntity}'s attribute merge. For every picker the form
 * rendered, `relationshipAttributes` carries that key's full value — the
 * entry list for a multi field (`[]` empties it), the one entry or null for
 * a `SINGLE` one (null clears the edge; `[]` would answer 400, probed). Each
 * rendered key also drops from `attributes`: the picker owns the key, and a
 * reference left there re-attaches the edge the picker removed (the server's
 * `compactAttributes` moves it back, probed — DD-340). A key no picker
 * rendered passes through untouched; a `DELETED` seed is never echoed (the
 * seed never holds one, EDT-15).
 * @param entity the merged entity (attributes already written)
 * @param fields the picker fields the form rendered
 * @param values the picker values, by field name
 * @returns the entity to POST
 */
export function mergeRelationshipsOntoEntity(
    entity: AtlasEntity,
    fields: readonly RelationshipField[],
    values: ReadonlyMap<string, readonly RelationshipPick[]>,
): AtlasEntity {
    const relationshipAttributes: Record<string, unknown> = { ...entity.relationshipAttributes };
    const attributes: Record<string, unknown> = { ...entity.attributes };

    for (const field of fields) {
        const picks = values.get(field.name);
        if (picks === undefined) {
            continue; // a picker the form did not render: the key passes through
        }
        delete attributes[field.name];
        if (field.single) {
            const only = picks[0];
            relationshipAttributes[field.name] = only === undefined ? null : saveEntry(only, field);
        } else {
            relationshipAttributes[field.name] = picks.map((pick) => saveEntry(pick, field));
        }
    }

    return { ...entity, attributes, relationshipAttributes };
}

/** A `datetime-local` input value from epoch milliseconds, local time. */
function toDateTimeLocal(epochMs: number): string {
    const date = new Date(epochMs);
    const pad = (value: number): string => String(value).padStart(2, "0");

    return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

/**
 * The form's initial values for the fields, read off the entity (EDT-02).
 * @param entity the entity being edited (create passes a bare entity)
 * @param fields the fields to seed
 * @returns the control name → value map
 */
export function toFormValues(entity: AtlasEntity, fields: readonly EditorField[]): Record<string, unknown> {
    const attributes = entity.attributes ?? {};
    const values: Record<string, unknown> = {};

    for (const field of fields) {
        const raw = attributes[field.name];
        switch (field.kind) {
            case "date":
                values[field.name] = typeof raw === "number" ? toDateTimeLocal(raw) : "";
                break;
            case "multi":
                values[field.name] = Array.isArray(raw) ? raw.map(textOf) : [];
                break;
            case "boolean":
                values[field.name] = raw === true;
                break;
            default:
                values[field.name] = textOf(raw);
        }
    }

    return values;
}

/** One form value as the text the text/number fields store; a non-text is "". */
function textOf(raw: unknown): string {
    if (typeof raw === "string") {
        return raw;
    }
    if (typeof raw === "number" || typeof raw === "boolean" || typeof raw === "bigint") {
        // A number rides a date/number field (a seeded entity carries epoch ms).
        return String(raw);
    }

    // An object/array/null (a stray relationship or struct value) is not text.
    return "";
}

/**
 * Write one field's form value into `attributes` in its wire shape (EDT-06):
 * an empty value removes the key, a date becomes epoch milliseconds, a number
 * text becomes a number when it parses, a multi keeps its non-empty rows.
 * @param attributes the attributes map to write into
 * @param field the field the value belongs to
 * @param raw the form's value for it
 */
function writeAttributeValue(attributes: Record<string, unknown>, field: EditorField, raw: unknown): void {
    if (field.kind === "boolean") {
        attributes[field.name] = raw === true;
        return;
    }
    if (field.kind === "multi") {
        writeList(attributes, field, raw);
        return;
    }
    if (field.kind === "date") {
        writeDate(attributes, field, raw);
        return;
    }
    const text = textOf(raw).trim();
    if (field.kind === "number" && text !== "") {
        const parsed = Number(text);

        attributes[field.name] = Number.isNaN(parsed) ? text : parsed;
        return;
    }
    writeTrimmedText(attributes, field, text);
}

/** Store a multi value as its non-empty rows, or remove the key when empty. */
function writeList(attributes: Record<string, unknown>, field: EditorField, raw: unknown): void {
    const list = Array.isArray(raw) ? raw.map((value) => textOf(value).trim()).filter((value) => value !== "") : [];

    writeTrimmedText(attributes, field, list);
}

/** Store a date as epoch milliseconds, or remove the key when unparseable. */
function writeDate(attributes: Record<string, unknown>, field: EditorField, raw: unknown): void {
    const parsed = raw ? new Date(textOf(raw)).getTime() : Number.NaN;

    if (Number.isNaN(parsed)) {
        delete attributes[field.name];
    } else {
        attributes[field.name] = parsed;
    }
}

/** Store a value (text or list), or remove the key when it is empty. */
function writeTrimmedText(attributes: Record<string, unknown>, field: EditorField, value: string | unknown[]): void {
    if (value.length === 0) {
        delete attributes[field.name];
    } else {
        attributes[field.name] = value;
    }
}

/**
 * The merged entity for a save: a clone of `entity` with each field's value
 * written back to `attributes`; everything else — `relationshipAttributes`,
 * `classifications`, unwritten attributes — passes through untouched (EDT-06).
 * @param entity the fetched (create: seeded) entity
 * @param fields the fields the form wrote
 * @param values the form's values
 * @returns the entity to POST
 */
export function mergeOntoEntity(
    entity: AtlasEntity,
    fields: readonly EditorField[],
    values: Record<string, unknown>,
): AtlasEntity {
    const attributes: Record<string, unknown> = { ...entity.attributes };

    for (const field of fields) {
        writeAttributeValue(attributes, field, values[field.name]);
    }

    return { ...entity, attributes };
}
