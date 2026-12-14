/**
 * The state both rule forms share (DD-1021): the vocabulary reads, the parameter
 * rows, the chips edits, and the draft attributes that the dataset rule
 * (`quality-fields.ts`) and the governance rule (`gov-quality-fields.ts`) answer
 * the same way. Each form keeps its own value model, its own seed, and its own
 * template (DD-1019); only the logic that is the same for every rule type rides
 * here. The functions are pure: each takes the values and returns new ones, so
 * a component stays a thin owner of one signal.
 */
import { Observable, Subscription } from "rxjs";

import type { AtlasEntity, QualityKind, QualityKinds } from "aurelius-atlas-data-access";

/** The vocabulary's load state (EDT-25/41): while it loads the form is the
 * loading line; a failure says so and offers nothing. */
export type RuleKindsState = "loading" | "failed" | "ready";

/** A Select row over a string (the kinds, the castable types). */
export type RuleRow = { name: string; label: string };

/** One parameter row for the template: the engine's name and its rendering.
 * `K` is the form's own control-kind union, so a template narrows on its own
 * literals (`"chips"`, `"number"`) without seeing the other form's. */
export type RuleParamField<K extends string> = {
    readonly name: string;
    readonly stored: string;
    readonly label: string;
    readonly kind: K;
    readonly required: boolean;
};

/** One entry of a form's parameter table: the control it rides, its label, and
 * the attribute the vocabulary patch carries. */
export type RuleParamTableEntry<K extends string> = { kind: K; label: string; stored: string };

/** The rule fields every form holds (EDT-07's shape): the chosen kind,
 * `active`, and its parameters. A form extends this with its own fields — the
 * dataset rule adds `threshold`, the governance rule its two verdict messages. */
export type RuleValuesBase = {
    readonly kind: string;
    readonly active: boolean;
    readonly params: Readonly<Record<string, string | string[]>>;
};

/** The human name of each dimension (EDT-31/43): the same copy rule as the
 * kinds, keyed by the engine's name, raw name as the fallback. Both forms show
 * the engine's five dimensions, so the table is one. */
const DIMENSION_NAMES: Readonly<Record<string, string>> = {
    ACCURACY: $localize`:@@search.components.editor.dataQualityRule.dimension.ACCURACY:Accuracy`,
    COMPLETENESS: $localize`:@@search.components.editor.dataQualityRule.dimension.COMPLETENESS:Completeness`,
    TIMELINESS: $localize`:@@search.components.editor.dataQualityRule.dimension.TIMELINESS:Timeliness`,
    UNIQUENESS: $localize`:@@search.components.editor.dataQualityRule.dimension.UNIQUENESS:Uniqueness`,
    VALIDITY: $localize`:@@search.components.editor.dataQualityRule.dimension.VALIDITY:Validity`,
};

/** The vocabulary's own labels, shared by both forms (EDT-25/27, EDT-41/42). */
export const RULE_KIND_LABEL = $localize`:@@search.components.editor.dataQualityRule.checkKind:Check kind`;

export const RULE_ACTIVE_LABEL = $localize`:@@search.components.editor.dataQualityRule.active:Active`;

export const RULE_DIMENSION_LABEL = $localize`:@@search.components.editor.govQuality.dimension:Dimension`;

export const RULE_ADD_VALUE_LABEL = $localize`:@@search.components.editor.dataQualityRule.addValue:Add a value...`;

export const RULE_KINDS_FAILED_LINE = $localize`:@@search.components.editor.dataQualityRule.kindsFailed:The rule kinds could not be loaded.`;

/** The chips' delete label (the drawer's, UIC-24). */
export const RULE_DELETE_LABEL = $localize`:@@search.components.editor.delete:Delete`;

/** Whether a stored attribute value is a usable vocabulary kind name
 * (EDT-25/29, EDT-41/45). A stored legacy expression rule carries none. */
export function storedCheckKind(entity: AtlasEntity | null): string {
    const raw = entity?.attributes?.["dqcheckkind"];

    return typeof raw === "string" && raw !== "" ? raw : "";
}

/** The kind rows (EDT-25/31, EDT-41/43): each labelled by its human name from
 * `names` — the raw engine name is never shown — and ordered by that label, so
 * the picker reads as a word list rather than the resource's internal order. */
export function ruleKindRows(vocabulary: QualityKinds | null, names: Readonly<Record<string, string>>): RuleRow[] {
    return (vocabulary?.kinds ?? [])
        .map((kind) => ({ name: kind.name, label: names[kind.name] ?? kind.name }))
        .sort((a, b) => a.label.localeCompare(b.label));
}

/** The chosen kind's resource entry, or null before the first pick. */
export function ruleSelectedKind(vocabulary: QualityKinds | null, kindName: string): QualityKind | null {
    return (vocabulary?.kinds ?? []).find((kind) => kind.name === kindName) ?? null;
}

/** The chosen kind's description line (EDT-31/43): the form's own catalogue,
 * empty for a kind it does not name. Each form passes its own table, so the
 * two catalogues stay separate documents. */
export function ruleKindDescription(descriptions: Readonly<Record<string, string>>, kindName: string): string {
    return descriptions[kindName] ?? "";
}

/** The Select's selected row for a value, matched by name (the Select matches
 * its value by identity, so the row has to come from the current rows). */
export function ruleRowFor(rows: readonly RuleRow[], name: string): RuleRow | null {
    return rows.find((row) => row.name === name) ?? null;
}

/** The read-only dimension line (EDT-25/31, EDT-41/43): the kind's own
 * dimension, in its human name (raw engine name as the fallback). */
export function ruleDimensionText(selected: QualityKind | null): string {
    const dimension = selected?.dimension ?? "";

    return DIMENSION_NAMES[dimension] ?? dimension;
}

/** The parameter row: the table's entry, or a text row for a parameter the
 * table never saw (DD-491's consequence: a new kind still renders). */
export function ruleParamField<K extends string>(
    table: Readonly<Record<string, RuleParamTableEntry<K>>>,
    name: string,
    required: boolean,
): RuleParamField<K> {
    const known = table[name];

    return known === undefined
        ? { name, stored: `dq${name}`, label: name, kind: "text" as K, required }
        : { name, stored: known.stored, label: known.label, kind: known.kind, required };
}

/** The parameter controls (EDT-25/26, EDT-41): the chosen kind's required then
 * optional parameters, in the order the resource lists them. Empty before the
 * first pick. */
export function ruleParamFields<K extends string>(
    vocabulary: QualityKinds | null,
    kindName: string,
    table: Readonly<Record<string, RuleParamTableEntry<K>>>,
): RuleParamField<K>[] {
    const kind = ruleSelectedKind(vocabulary, kindName);
    if (kind === null) {
        return [];
    }

    return [
        ...kind.required.map((name) => ruleParamField(table, name, true)),
        ...kind.optional.map((name) => ruleParamField(table, name, false)),
    ];
}

/** The chosen kind's parameter names (required then optional). */
export function ruleParamNames(vocabulary: QualityKinds | null, kindName: string): readonly string[] {
    const kind = ruleSelectedKind(vocabulary, kindName);

    return kind === null ? [] : [...kind.required, ...kind.optional];
}

/** Whether a required parameter carries a value (EDT-07's check). */
export function ruleParamFilled(params: Readonly<Record<string, string | string[]>>, name: string): boolean {
    const raw = params[name];
    if (typeof raw === "string") {
        return raw.trim() !== "";
    }

    return Array.isArray(raw) && raw.length > 0;
}

/** Whether the rule's own half can draft what the engine could read
 * (EDT-07's rule shape): a kind and every required parameter of that kind. */
export function ruleValid<K extends string>(
    kind: string,
    fields: readonly RuleParamField<K>[],
    params: Readonly<Record<string, string | string[]>>,
): boolean {
    return (
        kind !== "" && fields.filter((field) => field.required).every((field) => ruleParamFilled(params, field.name))
    );
}

/** The chosen kind's `dq` parameters as stored attributes: only the kind names
 * (EDT-27/42), empty controls absent. A control whose kind `numericKinds` names
 * parses to a number; an unparsed number text never reaches the body (the
 * engine reads numbers). */
export function ruleParamAttributes<K extends string>(
    fields: readonly RuleParamField<K>[],
    params: Readonly<Record<string, string | string[]>>,
    numericKinds: readonly K[],
): Record<string, unknown> {
    const attributes: Record<string, unknown> = {};
    for (const field of fields) {
        const raw = params[field.name];
        if (typeof raw === "string") {
            const text = raw.trim();
            const numeric = numericKinds.includes(field.kind);
            if (text !== "" && !(numeric && Number.isNaN(Number(text)))) {
                attributes[field.stored] = numeric ? Number(text) : text;
            }
        } else if (Array.isArray(raw) && raw.length > 0) {
            attributes[field.stored] = raw;
        }
    }

    return attributes;
}

/** The stored parameters of one kind, read for the seed (EDT-29/45): only the
 * kind's own names, under the table's stored names; a number arrives as text so
 * the control shows what the store holds. Foreign `dq` attributes are ignored. */
export function ruleSeedParams<K extends string>(
    vocabulary: QualityKinds | null,
    kindName: string,
    table: Readonly<Record<string, RuleParamTableEntry<K>>>,
    attributes: Readonly<Record<string, unknown>>,
): Record<string, string | string[]> {
    const params: Record<string, string | string[]> = {};
    for (const name of ruleParamNames(vocabulary, kindName)) {
        const raw = attributes[table[name]?.stored ?? ""];
        if (typeof raw === "string") {
            params[name] = raw;
        } else if (Array.isArray(raw)) {
            params[name] = raw.map((value) => String(value ?? ""));
        } else if (typeof raw === "number") {
            params[name] = String(raw);
        }
    }

    return params;
}

/** The chips a parameter box holds (EDT-26/41). */
export function ruleChipsOf(params: Readonly<Record<string, string | string[]>>, name: string): readonly string[] {
    const current = params[name];

    return Array.isArray(current) ? current : [];
}

/** A text parameter's value as text (the input's own value). */
export function ruleParamText(params: Readonly<Record<string, string | string[]>>, name: string): string {
    const current = params[name];

    return typeof current === "string" ? current : "";
}

/** Enter commits the typed value as a chip (the classification box's rule,
 * DD-335): trimmed, non-empty, never a duplicate of a chip the box already
 * holds. Null means nothing was added, so the caller keeps the text. */
export function ruleChipAdded(
    params: Readonly<Record<string, string | string[]>>,
    name: string,
    text: string,
): Record<string, string | string[]> | null {
    const trimmed = text.trim();
    if (trimmed === "") {
        return null;
    }
    const list = ruleChipsOf(params, name);
    if (list.includes(trimmed)) {
        return null;
    }

    return { ...params, [name]: [...list, trimmed] };
}

/** Remove one chip (the value list is the field's full value). */
export function ruleChipRemoved(
    params: Readonly<Record<string, string | string[]>>,
    name: string,
    index: number,
): Record<string, string | string[]> {
    const list = ruleChipsOf(params, name);

    return { ...params, [name]: list.filter((_, i) => i !== index) };
}

/** A parameter field's new text (EDT-26/41). */
function ruleParamSet(
    params: Readonly<Record<string, string | string[]>>,
    name: string,
    text: string,
): Record<string, string | string[]> {
    return { ...params, [name]: text };
}

/** Choose or switch the kind (EDT-26/41): the old kind's parameters clear, the
 * same switch EDT-04's type pick does. */
export function ruleKindPicked<V extends RuleValuesBase>(current: V, name: string): V {
    return { ...current, kind: name, params: {} };
}

/** The `active` checkbox (EDT-27/42). */
export function ruleActiveChanged<V extends RuleValuesBase>(current: V, active: boolean): V {
    return { ...current, active };
}

/** A text parameter field's text (EDT-26/41). */
export function ruleParamChanged<V extends RuleValuesBase>(current: V, name: string, text: string): V {
    return { ...current, params: ruleParamSet(current.params, name, text) };
}

/** The attributes every rule draft carries before its own form adds anything
 * (EVL-02): the `id` (create seeds -1, the legacy editor's idiom), `active`,
 * and `qualifiedName` when the entity holds one. `dqcheckkind` is the caller's
 * to add beside its own fields. */
export function ruleBaseAttributes(
    mode: "create" | "edit",
    entity: AtlasEntity | null,
    active: boolean,
): Record<string, unknown> {
    const attributes: Record<string, unknown> = {
        id: mode === "create" ? -1 : (entity?.attributes?.["id"] ?? -1),
        active,
    };
    const qualifiedName = entity?.attributes?.["qualifiedName"];
    if (typeof qualifiedName === "string" && qualifiedName !== "") {
        attributes["qualifiedName"] = qualifiedName;
    }

    return attributes;
}

/** The vocabulary load on open (EDT-25/41): the answer lands in `vocabulary`
 * and the state in `kindsState`. The service caches after its first success, so
 * a second drawer open answers without a call.
 * @returns the subscription, for a form that holds it
 */
export function loadRuleKinds(
    source: Observable<QualityKinds>,
    vocabulary: { set(value: QualityKinds | null): void },
    kindsState: { set(value: RuleKindsState): void },
): Subscription {
    return source.subscribe({
        next: (answer) => {
            vocabulary.set(answer);
            kindsState.set("ready");
        },
        error: () => {
            kindsState.set("failed");
        },
    });
}
