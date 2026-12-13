/**
 * The governance rule form (EDT-41..EDT-45, DD-1018/DD-1019): the body of the
 * drawer's "Rule configuration" section for `m4i_gov_data_quality`. It renders
 * the pass/fail shape the engine's governance vocabulary states (GQ-01): the
 * kind picker, the kind's dimension, its two parameters, the `active` checkbox,
 * and the rule's two verdict messages. The threshold pair (EDT-32) does not
 * render, and the validate and save bodies carry no `threshold`.
 *
 * The section, its heading, its grid and its notification are the drawer's
 * (DD-1017), as are the two shared fields (name, rule description), which the
 * general section renders through the generic field renderer like every other
 * type's (EDT-41). The editor drawer owns the Save button: this component
 * answers {@link valid} for the rule half and {@link ruleAttributes} for the
 * rule's own attributes, and raises {@link edits} so the drawer can clear the
 * verdict line on any edit (EDT-44).
 *
 * The values ride one signal record and plain handlers, not the signals
 * schema (DD-491's shape, mirrored): the field set changes with every kind
 * switch, which a static schema cannot express. The Save's required rule
 * (EDT-07's, shared): the drawer's half carries the name, this one a kind and
 * every required parameter of that kind.
 */
import { ChangeDetectionStrategy, Component, computed, effect, inject, input, output, signal } from "@angular/core";
import { Subscription } from "rxjs";

import { ClassificationChip, Select } from "aurelius-atlas-ui";
import { QualityRuleService, type AtlasEntity, type QualityKind, type QualityKinds } from "aurelius-atlas-data-access";

/** The editor drawer this form belongs to (EDT-41): the governance rule type. */
export const GOV_QUALITY_TYPE_NAME = "m4i_gov_data_quality";

/** One parameter's control kind (EDT-41's map): text or a chips box. */
type GovParamKind = "text" | "chips";

/**
 * The parameter table (EDT-41): the engine's parameter name, the control it
 * rides, and the label the vocabulary patch's attribute definition carries
 * (`002-gov_data_quality_vocabulary.json`). A parameter the table does not
 * name renders as text (DD-491's consequence, mirrored): a kind added to the
 * engine appears in the form with no webapp change.
 */
const GOV_PARAMS: Readonly<Record<string, { kind: GovParamKind; label: string; stored: string }>> = {
    attribute: { kind: "text", label: "Attribute", stored: "dqattribute" },
    anyOf: { kind: "chips", label: "Any Of", stored: "dqanyOf" },
};

/**
 * The human name of each governance check kind (EDT-43, mirroring EDT-31,
 * DD-493): webapp copy in both catalogues, keyed by the engine's name. A kind
 * the table does not name falls back to its raw name. The stored value and
 * the validate body keep the engine's names.
 */
const GOV_KIND_NAMES: Readonly<Record<string, string>> = {
    ATTRIBUTE_PRESENT: $localize`:@@search.components.editor.dataQualityRule.kind.ATTRIBUTE_PRESENT:Attribute present`,
    ATTRIBUTE_NOT_EMPTY: $localize`:@@search.components.editor.dataQualityRule.kind.ATTRIBUTE_NOT_EMPTY:Attribute not empty`,
};

/**
 * The one-line description of each governance check kind (EDT-43, mirroring
 * EDT-31): what the check looks for, in plain words, shown when the kind is
 * picked. A kind the table does not name shows no line.
 */
const GOV_KIND_DESCRIPTIONS: Readonly<Record<string, string>> = {
    ATTRIBUTE_PRESENT: $localize`:@@search.components.editor.dataQualityRule.kindDescription.ATTRIBUTE_PRESENT:The record carries the attribute.`,
    ATTRIBUTE_NOT_EMPTY: $localize`:@@search.components.editor.dataQualityRule.kindDescription.ATTRIBUTE_NOT_EMPTY:The attribute holds a value to show.`,
};

/** The human name of each dimension (EDT-43): the same copy rule as the kinds. */
const GOV_DIMENSION_NAMES: Readonly<Record<string, string>> = {
    ACCURACY: $localize`:@@search.components.editor.dataQualityRule.dimension.ACCURACY:Accuracy`,
    COMPLETENESS: $localize`:@@search.components.editor.dataQualityRule.dimension.COMPLETENESS:Completeness`,
    TIMELINESS: $localize`:@@search.components.editor.dataQualityRule.dimension.TIMELINESS:Timeliness`,
    UNIQUENESS: $localize`:@@search.components.editor.dataQualityRule.dimension.UNIQUENESS:Uniqueness`,
    VALIDITY: $localize`:@@search.components.editor.dataQualityRule.dimension.VALIDITY:Validity`,
};

/** One parameter row for the template: the engine's name and its rendering. */
export type GovQualityParamField = {
    readonly name: string;
    readonly stored: string;
    readonly label: string;
    readonly kind: GovParamKind;
    readonly required: boolean;
};

/** The values the governance form holds (EDT-41/42): the rule's own fields —
 * the chosen kind, `active`, the two verdict messages and its parameters — as
 * the controls hold them. The shared name and rule description ride the
 * drawer's own value model (DD-1017). There is no threshold: a governance
 * verdict is boolean (GQ-01). */
type GovQualityValues = {
    readonly kind: string;
    readonly active: boolean;
    readonly compliantMessage: string;
    readonly nonCompliantMessage: string;
    readonly params: Readonly<Record<string, string | string[]>>;
};

/** A Select row over a string (the kinds). */
type Row = { name: string; label: string };

/** Whether a stored attribute value is a usable governance vocabulary kind name (EDT-41/45). */
export function storedGovCheckKind(entity: AtlasEntity | null): string {
    const raw = entity?.attributes?.["dqcheckkind"];

    return typeof raw === "string" && raw !== "" ? raw : "";
}

@Component({
    imports: [ClassificationChip, Select],
    selector: "aurelius-atlas-webapp-gov-quality-fields",
    templateUrl: "./gov-quality-fields.html",
    styleUrl: "./gov-quality-fields.scss",
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class GovQualityFields {
    private readonly qualityRule = inject(QualityRuleService);

    /** The vocabulary answer once loaded (the kind rows). */
    private readonly vocabulary = signal<QualityKinds | null>(null);

    /** The kinds call (the drawer's dismissal cannot cancel it; the service
     * caches the answer for every later open, EDT-41). */
    private kindsSubscription: Subscription | null = null;

    /** The entity guid the values were seeded from (the seed runs once). */
    private seededFrom: string | null = null;

    /** The entity being edited (edit mode) — the seed source (EDT-45);
     * create passes the seeded entity for its `qualifiedName` and `id`. */
    readonly entity = input.required<AtlasEntity | null>();

    /** The drawer's mode: create defaults `active` to checked (EDT-42). */
    readonly mode = input.required<"create" | "edit">();

    /** The loading line's text, the drawer's (EDT-41's "the drawer's loading line"). */
    readonly loadingLabel = input("");

    /** An edit in the rule's own half (EDT-44's "a later edit clears the
     * line"): the drawer holds the verdict line, so it hears the edit here
     * and drops the line itself (DD-1017). */
    readonly edits = output<void>();

    /** The vocabulary's load state (EDT-41): while it loads the form is the
     * loading line; a failure says so and offers nothing. */
    protected readonly kindsState = signal<"loading" | "failed" | "ready">("loading");

    /** The form's values (EDT-41/42). */
    protected readonly values = signal<GovQualityValues>({
        kind: "",
        active: true,
        compliantMessage: "",
        nonCompliantMessage: "",
        params: {},
    });

    /** The chips box's typed text (one box is ever on screen: a kind carries
     * `anyOf`, the one list control). */
    protected readonly chipText = signal("");

    /** The kind rows (EDT-41, EDT-43): each labelled by its human name —
     * the raw engine name is never shown — and ordered by that label. */
    protected readonly kindRows = computed<Row[]>(() =>
        (this.vocabulary()?.kinds ?? [])
            .map((kind) => ({
                name: kind.name,
                label: GOV_KIND_NAMES[kind.name] ?? kind.name,
            }))
            .sort((a, b) => a.label.localeCompare(b.label)),
    );

    /** The chosen kind's description line (EDT-43): shown between the kind
     * and the dimension, empty for a kind the catalogue does not name. */
    protected readonly kindDescription = computed<string>(() => GOV_KIND_DESCRIPTIONS[this.values().kind] ?? "");

    /** The kind Select's selected row, off the values (identity match). */
    protected readonly kindSelected = computed<Row | null>(
        () => this.kindRows().find((row) => row.name === this.values().kind) ?? null,
    );

    /** The chosen kind's resource entry, or null before the first pick. */
    protected readonly selectedKind = computed<QualityKind | null>(
        () => (this.vocabulary()?.kinds ?? []).find((kind) => kind.name === this.values().kind) ?? null,
    );

    /** The parameter controls (EDT-41): the chosen kind's required then
     * optional parameters, in the order the resource lists them. */
    protected readonly paramFields = computed<GovQualityParamField[]>(() => {
        const kind = this.selectedKind();
        if (kind === null) {
            return [];
        }

        return [
            ...kind.required.map((name) => this.paramFieldOf(name, true)),
            ...kind.optional.map((name) => this.paramFieldOf(name, false)),
        ];
    });

    /** The read-only dimension line (EDT-41, EDT-43): the kind's own
     * dimension, in its human name (raw engine name as the fallback). */
    protected readonly dimensionText = computed(() => {
        const dimension = this.selectedKind()?.dimension ?? "";

        return GOV_DIMENSION_NAMES[dimension] ?? dimension;
    });

    protected readonly dimensionLabel = $localize`:@@search.components.editor.govQuality.dimension:Dimension`;

    /** The vocabulary's own labels (EDT-41/42). */
    protected readonly kindLabel = $localize`:@@search.components.editor.dataQualityRule.checkKind:Check kind`;

    protected readonly activeLabel = $localize`:@@search.components.editor.dataQualityRule.active:Active`;

    /** The two verdict messages (EDT-42, GQ-06): the rule's own sentences for
     * its two verdicts, the legacy editor's fields carried over (DV-148). */
    protected readonly compliantMessageLabel = $localize`:@@search.components.editor.attribute.compliantMessage:Compliant Message`;

    protected readonly nonCompliantMessageLabel = $localize`:@@search.components.editor.attribute.nonCompliantMessage:Non-compliant Message`;

    /** The chips box's placeholder (EDT-41, the classification box's shape). */
    protected readonly addValueLabel = $localize`:@@search.components.editor.dataQualityRule.addValue:Add a value...`;

    /** The kinds load failed (EDT-41): the form says so and offers nothing. */
    protected readonly kindsFailedLine = $localize`:@@search.components.editor.dataQualityRule.kindsFailed:The rule kinds could not be loaded.`;

    /** The chips' delete label (the drawer's, UIC-24). */
    protected readonly deleteLabel = $localize`:@@search.components.editor.delete:Delete`;

    constructor() {
        // The vocabulary loads on open (EDT-41); the service caches after its
        // first success, so a second drawer open answers without a call.
        this.kindsSubscription = this.qualityRule.govKinds().subscribe({
            next: (answer) => {
                this.kindsSubscription = null;
                this.vocabulary.set(answer);
                this.kindsState.set("ready");
            },
            error: () => {
                this.kindsSubscription = null;
                this.kindsState.set("failed");
            },
        });

        // The seed (EDT-45): an existing rule opens with its kind, the kind's
        // parameters, its `active` and its two verdict messages — under the
        // EDT-41 names, foreign stored `dq` attributes ignored.
        effect(() => {
            const entity = this.entity();
            const guid = entity?.guid ?? null;
            if (entity === null || guid === null || guid === this.seededFrom || this.kindsState() === "loading") {
                return;
            }
            this.seededFrom = guid;
            const kind = storedGovCheckKind(entity);
            const attributes = entity.attributes ?? {};
            const params: Record<string, string | string[]> = {};
            for (const name of this.paramNamesOf(kind)) {
                const raw = attributes[GOV_PARAMS[name]?.stored ?? ""];
                if (typeof raw === "string") {
                    params[name] = raw;
                } else if (Array.isArray(raw)) {
                    params[name] = raw.map((value) => String(value ?? ""));
                } else if (typeof raw === "number") {
                    params[name] = String(raw);
                }
            }
            this.values.set({
                kind,
                active: this.mode() === "create" ? true : attributes["active"] === true,
                compliantMessage:
                    typeof attributes["compliantMessage"] === "string" ? String(attributes["compliantMessage"]) : "",
                nonCompliantMessage:
                    typeof attributes["nonCompliantMessage"] === "string"
                        ? String(attributes["nonCompliantMessage"])
                        : "",
                params,
            });
        });
    }

    /** Whether the rule's own half can draft what the engine could read
     * (EDT-07's quality-mode shape): a kind and every required parameter of
     * that kind. The name is the general section's half of the rule (DD-1017),
     * so the drawer's own form validity answers it. */
    valid(): boolean {
        const values = this.values();

        return (
            values.kind !== "" &&
            this.paramFields()
                .filter((field) => field.required)
                .every((field) => this.paramFilled(field.name))
        );
    }

    /**
     * The rule's own attributes for the validate call and the save (EDT-42):
     * `active`, `dqcheckkind`, only the chosen kind's `dq` parameters, and the
     * two verdict messages when non-empty. There is no `threshold`: a
     * governance rule is a boolean verdict (GQ-01). The mandatory
     * `qualifiedName` and `id` ride the entity (EVL-02). The shared `name`
     * and `ruleDescription` are the drawer's to carry (DD-1017).
     * @returns the attributes, in the names the store keeps (GQ-07)
     */
    ruleAttributes(): Record<string, unknown> {
        const values = this.values();
        const entity = this.entity();
        const attributes: Record<string, unknown> = {
            id: this.mode() === "create" ? -1 : (entity?.attributes?.["id"] ?? -1),
            active: values.active,
            dqcheckkind: values.kind,
        };
        const qualifiedName = entity?.attributes?.["qualifiedName"];
        if (typeof qualifiedName === "string" && qualifiedName !== "") {
            attributes["qualifiedName"] = qualifiedName;
        }
        const compliant = values.compliantMessage.trim();
        if (compliant !== "") {
            attributes["compliantMessage"] = compliant;
        }
        const nonCompliant = values.nonCompliantMessage.trim();
        if (nonCompliant !== "") {
            attributes["nonCompliantMessage"] = nonCompliant;
        }

        return Object.assign(attributes, this.paramAttributes());
    }

    /** Choose or switch the kind (EDT-41): the old kind's parameters clear,
     * the same switch EDT-04's type pick does. */
    protected kindPicked(row: Row | null): void {
        this.touch((current) => ({ ...current, kind: row?.name ?? "", params: {} }));
    }

    /** The `active` checkbox (EDT-42). */
    protected activeChanged(checked: boolean): void {
        this.touch((current) => ({ ...current, active: checked }));
    }

    /** The compliant message field (EDT-42). */
    protected compliantMessageChanged(text: string): void {
        this.touch((current) => ({ ...current, compliantMessage: text }));
    }

    /** The non-compliant message field (EDT-42). */
    protected nonCompliantMessageChanged(text: string): void {
        this.touch((current) => ({ ...current, nonCompliantMessage: text }));
    }

    /** A text parameter field's text (EDT-41). */
    protected paramChanged(name: string, text: string): void {
        this.touch((current) => ({ ...current, params: { ...current.params, [name]: text } }));
    }

    /** The chips box's typed text (EDT-41's list control). */
    protected chipTextChanged(text: string): void {
        this.chipText.set(text);
    }

    /** Enter commits the typed value as a chip (the classification box's
     * rule, DD-335): trimmed, non-empty, never a duplicate of a chip the
     * box already holds. The text clears only on a real add. */
    protected addChip(name: string): void {
        const text = this.chipText().trim();
        if (text === "") {
            return;
        }
        const current = this.values().params[name];
        const list = Array.isArray(current) ? current : [];
        if (list.includes(text)) {
            this.chipText.set("");

            return;
        }
        this.touch((values) => ({ ...values, params: { ...values.params, [name]: [...list, text] } }));
        this.chipText.set("");
    }

    /** Remove one chip (the value list is the field's full value). */
    protected removeChip(name: string, index: number): void {
        const current = this.values().params[name];
        const list = Array.isArray(current) ? current : [];
        this.touch((values) => ({
            ...values,
            params: { ...values.params, [name]: list.filter((_, i) => i !== index) },
        }));
    }

    /** The chips a parameter box holds (EDT-41). */
    protected chipsOf(name: string): readonly string[] {
        const current = this.values().params[name];

        return Array.isArray(current) ? current : [];
    }

    /** A text parameter's value as text (the input's own value). */
    protected paramText(name: string): string {
        const current = this.values().params[name];

        return typeof current === "string" ? current : "";
    }

    /** The chosen kind's `dq` parameters as stored attributes: only the kind
     * names (EDT-42), empty controls absent. */
    private paramAttributes(): Record<string, unknown> {
        const attributes: Record<string, unknown> = {};
        for (const field of this.paramFields()) {
            const raw = this.values().params[field.name];
            if (typeof raw === "string") {
                const text = raw.trim();
                if (text !== "") {
                    attributes[field.stored] = text;
                }
            } else if (Array.isArray(raw) && raw.length > 0) {
                attributes[field.stored] = raw;
            }
        }

        return attributes;
    }

    /** One edit: write the values and tell the drawer (EDT-44's "a later
     * edit clears the line") — the verdict line is the drawer's to hold
     * since DD-1017, so it hears the edit and drops the line itself. */
    private touch(edit: (current: GovQualityValues) => GovQualityValues): void {
        this.values.update(edit);
        this.edits.emit();
    }

    /** The chosen kind's parameter names (required then optional). */
    private paramNamesOf(kindName: string): readonly string[] {
        const kind = (this.vocabulary()?.kinds ?? []).find((entry) => entry.name === kindName);

        return kind === undefined ? [] : [...kind.required, ...kind.optional];
    }

    /** Whether a required parameter carries a value (EDT-07's check). */
    private paramFilled(name: string): boolean {
        const raw = this.values().params[name];
        if (typeof raw === "string") {
            return raw.trim() !== "";
        }

        return Array.isArray(raw) && raw.length > 0;
    }

    /** The parameter row: the table's entry, or a text row for a parameter
     * the table never saw (DD-491's consequence: a new kind still renders). */
    private paramFieldOf(name: string, required: boolean): GovQualityParamField {
        const known = GOV_PARAMS[name];

        return known === undefined
            ? { name, stored: `dq${name}`, label: name, kind: "text", required }
            : { name, stored: known.stored, label: known.label, kind: known.kind, required };
    }
}
