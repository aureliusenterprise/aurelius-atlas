import { ChangeDetectionStrategy, Component, computed, effect, inject, input, output, signal } from "@angular/core";
import { Select } from "aurelius-atlas-ui";
import { QualityRuleService, type AtlasEntity, type QualityKind, type QualityKinds } from "aurelius-atlas-data-access";

import { QualityChipsBox } from "./quality-chips-box";
import {
    loadRuleKinds,
    ruleActiveChanged,
    ruleBaseAttributes,
    ruleDimensionText,
    ruleKindDescription,
    ruleKindPicked,
    ruleKindRows,
    ruleRowFor,
    ruleParamAttributes,
    ruleParamChanged,
    ruleParamFields,
    ruleParamText,
    ruleSelectedKind,
    ruleSeedParams,
    ruleValid,
    storedCheckKind,
    RULE_ACTIVE_LABEL,
    RULE_DIMENSION_LABEL,
    RULE_KINDS_FAILED_LINE,
    RULE_KIND_LABEL,
    type RuleKindsState,
    type RuleParamField,
    type RuleParamTableEntry,
    type RuleRow,
    type RuleValuesBase,
} from "./rule-form";

// The drawer and the specs read the stored kind through this module (EDT-25/29).
export { storedCheckKind };

/** The editor drawer this form belongs to (EDT-25): the rule type. */
export const QUALITY_TYPE_NAME = "m4i_data_quality";

/** The rule's relationship to the fields it measures (DET-35's box seeds
 * from its other end): the one picker the quality form renders (EDT-25). */
export const QUALITY_FIELDS_RELATIONSHIP = "fields";

/** One parameter's control kind (EDT-26's map): text, a chips box, a number,
 * a whole number, or a Select over the resource's castable types. */
type ParamKind = "text" | "chips" | "number" | "integer" | "type";

/**
 * The parameter table (EDT-26): the engine's parameter name, the control it
 * rides, and the label the vocabulary patch's attribute definition carries
 * (`001-data_quality_vocabulary.json`). A parameter the table does not name
 * renders as text (DD-491's consequence): a kind added to the engine appears
 * in the form with no webapp change.
 */
const PARAMS: Readonly<Record<string, RuleParamTableEntry<ParamKind>>> = {
    column: { kind: "text", label: "Column", stored: "dqcolumn" },
    pattern: { kind: "text", label: "Pattern", stored: "dqpattern" },
    values: { kind: "chips", label: "Values", stored: "dqvalues" },
    columns: { kind: "chips", label: "Columns", stored: "dqcolumns" },
    otherColumn: { kind: "text", label: "Other Column", stored: "dqotherColumn" },
    type: { kind: "type", label: "Type", stored: "dqtype" },
    min: { kind: "number", label: "Minimum", stored: "dqmin" },
    max: { kind: "number", label: "Maximum", stored: "dqmax" },
    maxAgeHours: { kind: "number", label: "Max Age Hours", stored: "dqmaxAgeHours" },
    minColumns: { kind: "integer", label: "Min Columns", stored: "dqminColumns" },
};

/** The controls whose text the store keeps as a number (EDT-26): the two
 * numeric kinds. A text field's value reaches the body as text. */
const NUMERIC_PARAM_KINDS: readonly ParamKind[] = ["number", "integer"];

/**
 * The human name of each check kind (EDT-31, DD-493): webapp copy in both
 * catalogues, keyed by the engine's name. A kind the table does not name
 * falls back to its raw name (a new engine kind still renders, untranslated).
 * The stored value and the validate body keep the engine's names.
 */
const KIND_NAMES: Readonly<Record<string, string>> = {
    COLUMN_COMPOSITE_UNIQUE: $localize`:@@search.components.editor.dataQualityRule.kind.COLUMN_COMPOSITE_UNIQUE:Composite unique`,
    COLUMN_EQUALS_COLUMN_RATIO: $localize`:@@search.components.editor.dataQualityRule.kind.COLUMN_EQUALS_COLUMN_RATIO:Columns match`,
    COLUMN_IN_SET: $localize`:@@search.components.editor.dataQualityRule.kind.COLUMN_IN_SET:Values from a set`,
    COLUMN_MATCHES_REGEX: $localize`:@@search.components.editor.dataQualityRule.kind.COLUMN_MATCHES_REGEX:Matches a pattern`,
    COLUMN_NOT_NULL_RATIO: $localize`:@@search.components.editor.dataQualityRule.kind.COLUMN_NOT_NULL_RATIO:Not empty`,
    COLUMN_TYPE_CASTABLE: $localize`:@@search.components.editor.dataQualityRule.kind.COLUMN_TYPE_CASTABLE:Convertible type`,
    COLUMN_UNIQUE_RATIO: $localize`:@@search.components.editor.dataQualityRule.kind.COLUMN_UNIQUE_RATIO:No duplicates`,
    COLUMN_WITHIN_RANGE: $localize`:@@search.components.editor.dataQualityRule.kind.COLUMN_WITHIN_RANGE:Within a range`,
    ROW_FRESHNESS_MAX_AGE: $localize`:@@search.components.editor.dataQualityRule.kind.ROW_FRESHNESS_MAX_AGE:Fresh rows`,
    ROW_NOT_EMPTY: $localize`:@@search.components.editor.dataQualityRule.kind.ROW_NOT_EMPTY:Row filled`,
};

/**
 * The one-line description of each check kind (EDT-31): what the check
 * looks for, in plain words, shown when the kind is picked. A kind the
 * table does not name shows no line.
 */
const KIND_DESCRIPTIONS: Readonly<Record<string, string>> = {
    COLUMN_COMPOSITE_UNIQUE: $localize`:@@search.components.editor.dataQualityRule.kindDescription.COLUMN_COMPOSITE_UNIQUE:The chosen columns together never repeat across rows.`,
    COLUMN_EQUALS_COLUMN_RATIO: $localize`:@@search.components.editor.dataQualityRule.kindDescription.COLUMN_EQUALS_COLUMN_RATIO:Two columns hold the same value in at least part of the rows.`,
    COLUMN_IN_SET: $localize`:@@search.components.editor.dataQualityRule.kindDescription.COLUMN_IN_SET:Every value comes from the list you set.`,
    COLUMN_MATCHES_REGEX: $localize`:@@search.components.editor.dataQualityRule.kindDescription.COLUMN_MATCHES_REGEX:Every value follows the text pattern you set.`,
    COLUMN_NOT_NULL_RATIO: $localize`:@@search.components.editor.dataQualityRule.kindDescription.COLUMN_NOT_NULL_RATIO:One column carries a value in at least part of the rows.`,
    COLUMN_TYPE_CASTABLE: $localize`:@@search.components.editor.dataQualityRule.kindDescription.COLUMN_TYPE_CASTABLE:Every value converts to the type you set.`,
    COLUMN_UNIQUE_RATIO: $localize`:@@search.components.editor.dataQualityRule.kindDescription.COLUMN_UNIQUE_RATIO:One column's values repeat no more than the share you set.`,
    COLUMN_WITHIN_RANGE: $localize`:@@search.components.editor.dataQualityRule.kindDescription.COLUMN_WITHIN_RANGE:Every value sits between the minimum and the maximum.`,
    ROW_FRESHNESS_MAX_AGE: $localize`:@@search.components.editor.dataQualityRule.kindDescription.ROW_FRESHNESS_MAX_AGE:Rows were written no longer ago than the age you set.`,
    ROW_NOT_EMPTY: $localize`:@@search.components.editor.dataQualityRule.kindDescription.ROW_NOT_EMPTY:Every row carries all of the chosen columns.`,
};

/** One parameter row for the template: the engine's name and its rendering. */
export type QualityParamField = RuleParamField<ParamKind>;

/** The values the quality form holds (EDT-26/27): the rule's own fields — the
 * chosen kind, `active`, `threshold` and its parameters — as the controls hold
 * them (texts and numbers as typed strings, the chips as lists). The shared
 * name and rule description ride the drawer's own value model (DD-1017). */
type QualityValues = RuleValuesBase & {
    readonly threshold: string;
};

/** A Select row over a string (the kinds, the castable types). */
type Row = RuleRow;

/**
 * The quality rule form (EDT-25..EDT-26/29, DD-477/DD-491/DD-1017): the body
 * of the drawer's "Rule configuration" section for `m4i_data_quality`. It
 * replaces the generic attribute form for the rule's own controls — the field
 * set would draw all twelve `dq` attributes for every kind and accept a shape
 * the engine rejects (DQS-08). The kind list, the dimension, and the parameter
 * set come from the served vocabulary (QRE-01 through
 * {@link QualityRuleService}, the only caller of the route); the typedefs
 * draw nothing here (DD-491).
 *
 * The section, its heading, its grid and its notification are the drawer's
 * (DD-1017), as are the two shared fields (name, rule description), which the
 * general section renders through the generic field renderer like every other
 * type's (EDT-27). The editor drawer owns the Save button: this component
 * answers {@link valid} for the rule half and {@link ruleAttributes} for the
 * rule's own attributes, and raises {@link edits} so the drawer can clear the
 * verdict line on any edit (EDT-28).
 *
 * The values ride one signal record and plain handlers, not the signals
 * schema (DD-491): the field set changes with every kind switch, which a
 * static schema cannot express. The Save's required rule (EDT-07's, shared):
 * the drawer's half carries the name, this one a kind and every required
 * parameter of that kind.
 */
@Component({
    imports: [QualityChipsBox, Select],
    selector: "aurelius-atlas-webapp-quality-fields",
    templateUrl: "./quality-fields.html",
    styleUrl: "./quality-fields.scss",
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class QualityFields {
    private readonly qualityRule = inject(QualityRuleService);

    /** The vocabulary answer once loaded (the kind rows, the castable types). */
    private readonly vocabulary = signal<QualityKinds | null>(null);

    /** The percentage field's raw typed text (EDT-32), kept beside the
     * ratio so a half-typed value ("0", "9.") survives the next redraw.
     * The slider and the seed clear it: then the field shows the current
     * threshold read as a percentage. */
    private readonly thresholdBox = signal("");

    /** The entity guid the values were seeded from (the seed runs once). */
    private seededFrom: string | null = null;

    /** The entity being edited (edit mode) — the seed source (EDT-29);
     * create passes the seeded entity for its `qualifiedName` and `id`. */
    readonly entity = input.required<AtlasEntity | null>();

    /** The drawer's mode: create defaults `active` to checked (EDT-27). */
    readonly mode = input.required<"create" | "edit">();

    /** The loading line's text, the drawer's (EDT-25's "the drawer's loading line"). */
    readonly loadingLabel = input("");

    /** An edit in the rule's own half (EDT-28's "a later edit clears the
     * line"): the drawer holds the verdict line, so it hears the edit here
     * and drops the line itself (DD-1017). */
    readonly edits = output<void>();

    /** The vocabulary's load state (EDT-25): while it loads the form is the
     * loading line; a failure says so and offers nothing (the save stays
     * closed — there is no kind to draft without it). */
    protected readonly kindsState = signal<RuleKindsState>("loading");

    /** The form's values (EDT-26/27). */
    protected readonly values = signal<QualityValues>({
        kind: "",
        active: true,
        threshold: "",
        params: {},
    });

    /** The kind rows (EDT-25, EDT-31): each labelled by its human name —
     * the raw engine name is never shown — and ordered by that label, so
     * the picker reads as a word list rather than the resource's internal
     * order. Rebuilt per answer; the Select matches its value by identity. */
    protected readonly kindRows = computed<Row[]>(() => ruleKindRows(this.vocabulary(), KIND_NAMES));

    /** The chosen kind's description line (EDT-31): shown between the kind
     * and the dimension, empty for a kind the catalogue does not name. */
    protected readonly kindDescription = computed<string>(() =>
        ruleKindDescription(KIND_DESCRIPTIONS, this.values().kind),
    );

    /** The kind Select's selected row, off the values (identity match). */
    protected readonly kindSelected = computed<Row | null>(() => ruleRowFor(this.kindRows(), this.values().kind));

    /** The chosen kind's resource entry, or null before the first pick. */
    protected readonly selectedKind = computed<QualityKind | null>(() =>
        ruleSelectedKind(this.vocabulary(), this.values().kind),
    );

    /** The parameter controls (EDT-25/26): the chosen kind's required then
     * optional parameters, in the order the resource lists them. */
    protected readonly paramFields = computed<QualityParamField[]>(() =>
        ruleParamFields(this.vocabulary(), this.values().kind, PARAMS),
    );

    /** The castable-types rows for the `type` parameter (EDT-26). */
    protected readonly typeRows = computed<Row[]>(() =>
        (this.vocabulary()?.castableTypes ?? []).map((value) => ({ name: value, label: value })),
    );

    /** The `type` Select's selected row, off the values (identity match). */
    protected readonly typeSelected = computed<Row | null>(() => {
        const current = this.values().params["type"];
        const text = typeof current === "string" ? current : "";

        return this.typeRows().find((row) => row.name === text) ?? null;
    });

    /** The read-only dimension line (EDT-25, EDT-31): the kind's own
     * dimension, in its human name (raw engine name as the fallback). */
    protected readonly dimensionText = computed(() => ruleDimensionText(this.selectedKind()));

    /** The slider's low bound (EDT-32, DD-494): the served
     * `thresholdMin` (QRE-01), 0 before the vocabulary loads. */
    protected readonly thresholdMin = computed(() => this.vocabulary()?.thresholdMin ?? 0);

    /** The slider's high bound (EDT-32): the served `thresholdMax`, 1
     * before the vocabulary loads. */
    protected readonly thresholdMax = computed(() => this.vocabulary()?.thresholdMax ?? 1);

    /** The slider's position (EDT-32): the typed threshold, or the engine's
     * default 1.0 while the number field is empty — the resting place the
     * default shows without writing a value (EDT-27's empty rule). */
    protected readonly thresholdSliderValue = computed(() => {
        const text = this.values().threshold.trim();
        const parsed = text === "" ? Number.NaN : Number(text);
        const value = Number.isNaN(parsed) ? 1.0 : parsed;

        return Math.min(Math.max(value, this.thresholdMin()), this.thresholdMax());
    });

    /** The percentage field's text (EDT-32): the typed text while it holds
     * one, else the current threshold read as a percentage — an untouched
     * or cleared field shows the resting default (EDT-27's empty rule) as
     * 100, so the box names the live percentage and never sits empty. */
    protected readonly thresholdPercentValue = computed(() => {
        const typed = this.thresholdBox();
        if (typed !== "") {
            return typed;
        }
        const text = this.values().threshold.trim();
        const parsed = text === "" ? Number.NaN : Number(text);
        const ratio = Number.isNaN(parsed) ? 1.0 : parsed;

        return String(Math.round(ratio * 10000) / 100);
    });

    /** Whether the kind is chosen (a required half of EDT-07's rule here). */
    protected readonly kindMissing = computed(() => this.values().kind === "");

    protected readonly dimensionLabel = RULE_DIMENSION_LABEL;

    /** The vocabulary's own labels (EDT-25/27). */
    protected readonly kindLabel = RULE_KIND_LABEL;

    protected readonly activeLabel = RULE_ACTIVE_LABEL;

    protected readonly thresholdLabel = $localize`:@@search.components.editor.dataQualityRule.threshold:Threshold`;

    /** The kinds load failed (EDT-25): the form says so and offers nothing. */
    protected readonly kindsFailedLine = RULE_KINDS_FAILED_LINE;

    constructor() {
        // The vocabulary loads on open (EDT-25); the service caches after its
        // first success, so a second drawer open answers without a call.
        loadRuleKinds(this.qualityRule.kinds(), this.vocabulary, this.kindsState);

        // The seed (EDT-29): an existing rule opens with its kind, the kind's
        // parameters, its `active` and `threshold` — under the EDT-26 names,
        // foreign stored `dq` attributes ignored (only the kind's own render,
        // and DD-461 keeps them out of the engine's draft).
        effect(() => {
            const entity = this.entity();
            const guid = entity?.guid ?? null;
            if (entity === null || guid === null || guid === this.seededFrom || this.kindsState() === "loading") {
                return;
            }
            this.seededFrom = guid;
            const kind = storedCheckKind(entity);
            const attributes = entity.attributes ?? {};
            const threshold = attributes["threshold"];
            this.thresholdBox.set("");
            this.values.set({
                kind,
                active: this.mode() === "create" ? true : attributes["active"] === true,
                threshold: typeof threshold === "number" ? String(threshold) : "",
                params: ruleSeedParams(this.vocabulary(), kind, PARAMS, attributes),
            });
        });
    }

    /** Whether the rule's own half can draft what the engine could read
     * (EDT-07's quality-mode shape): a kind and every required parameter of
     * that kind. The name is the general section's half of the rule (DD-1017),
     * so the drawer's own form validity answers it. */
    valid(): boolean {
        const values = this.values();

        return ruleValid(values.kind, this.paramFields(), values.params);
    }

    /**
     * The rule's own attributes for the validate call and the save (EDT-27):
     * `active`, `threshold`, `dqcheckkind`, and only the chosen kind's `dq`
     * parameters — never an attribute the kind does not name, so no foreign
     * or stale parameter rides a rule (DD-461 keeps the stored ones out of the
     * engine anyway). The mandatory `qualifiedName` and `id` ride the entity
     * (EVL-02: a full update demands them; the legacy editor's create seeds
     * `id` -1, the same idiom, `gov-quality-editor.component.ts:67`). An empty
     * threshold means the engine's default 1.0 — sent as 1.0, because the
     * store would otherwise materialize the omitted double to 0.0 (EWR-09).
     * The shared `name` and `ruleDescription` are the drawer's to carry
     * (DD-1017).
     * @returns the attributes, in the names the store keeps (DQ-01)
     */
    ruleAttributes(): Record<string, unknown> {
        const values = this.values();
        const attributes = ruleBaseAttributes(this.mode(), this.entity(), values.active);
        attributes["threshold"] = values.threshold.trim() === "" ? 1.0 : Number(values.threshold);
        attributes["dqcheckkind"] = values.kind;

        return Object.assign(attributes, ruleParamAttributes(this.paramFields(), values.params, NUMERIC_PARAM_KINDS));
    }

    /** Choose or switch the kind (EDT-26): the old kind's parameters clear,
     * the same switch EDT-04's type pick does. */
    protected kindPicked(row: Row | null): void {
        this.touch((current) => ruleKindPicked(current, row?.name ?? ""));
    }

    /** The `active` checkbox (EDT-27). */
    protected activeChanged(checked: boolean): void {
        this.touch((current) => ruleActiveChanged(current, checked));
    }

    /** The slider's move (EDT-32): the dragged ratio becomes the value and
     * the percentage field leaves its typed text to show it (one value,
     * both move). */
    protected thresholdChanged(text: string): void {
        this.thresholdBox.set("");
        this.touch((current) => ({ ...current, threshold: text }));
    }

    /** The percentage field's text (EDT-32): kept as typed for the field,
     * stored as the engine's 0..1 ratio inside the served bounds (EDT-27:
     * empty is the engine's default 1.0). A percentage outside them stores
     * the nearer bound — the slider clamps natively to the same pair. */
    protected thresholdPercentChanged(text: string): void {
        this.thresholdBox.set(text);
        const trimmed = text.trim();
        const parsed = trimmed === "" ? Number.NaN : Number(trimmed);
        const ratio = Number.isNaN(parsed) ? "" : String(this.clampRatio(parsed / 100));
        this.touch((current) => ({ ...current, threshold: ratio }));
    }

    /** Leaving the percentage field (EDT-32): the box drops its typed text
     * and re-renders the live threshold as a clean percentage — which also
     * shows a clamped value as the bound it was clamped to (a typed "150"
     * rests as "100"). A half-typed or unreadable text already rests the
     * draft at the engine's default. */
    protected thresholdBoxBlurred(): void {
        this.thresholdBox.set("");
    }

    /** A text/number parameter field's text (EDT-26). */
    protected paramChanged(name: string, text: string): void {
        this.touch((current) => ruleParamChanged(current, name, text));
    }

    /** The `type` Select's pick (EDT-26). */
    protected typePicked(row: Row | null): void {
        this.touch((current) => ({ ...current, params: { ...current.params, type: row?.name ?? "" } }));
    }

    /** A chips box's edit (EDT-26): the box owns the commit rule (DD-335) and
     * hands back the parameter map with one chip added or removed. */
    protected paramsReplaced(params: Record<string, string | string[]>): void {
        this.touch((values) => ({ ...values, params }));
    }

    /** A text/number parameter's value as text (the input's own value). */
    protected paramText(name: string): string {
        return ruleParamText(this.values().params, name);
    }

    /** Pull a ratio into the served `thresholdMin`/`thresholdMax` (EDT-32,
     * QRE-01): the one clamp both halves of the pair share. */
    private clampRatio(value: number): number {
        return Math.min(Math.max(value, this.thresholdMin()), this.thresholdMax());
    }

    /** One edit: write the values and tell the drawer (EDT-28's "a later
     * edit clears the line") — the verdict line is the drawer's to hold
     * since DD-1017, so it hears the edit and drops the line itself. */
    private touch(edit: (current: QualityValues) => QualityValues): void {
        this.values.update(edit);
        this.edits.emit();
    }
}
