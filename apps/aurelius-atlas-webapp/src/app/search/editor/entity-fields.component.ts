import { ChangeDetectionStrategy, Component, computed, input, output } from "@angular/core";
import { Field, FieldTree, FormField } from "@angular/forms/signals";
import { FontAwesomeModule } from "@fortawesome/angular-fontawesome";
import { faXmark } from "@fortawesome/free-solid-svg-icons";

import { MarkdownEditor, Select } from "aurelius-atlas-ui";
import { type GovernanceVerdict } from "aurelius-atlas-data-access";

import { sameTypeAliasGuid, sameTypeAliasLabel } from "../shared/type-alias";
import {
    type EditorField,
    type EnumRow,
    type EditorValue,
    type TypeAliasRow,
    isProseField,
    isWideField,
} from "./form-fields";
import { GovernanceLines } from "./governance-lines.component";

/**
 * The plain attribute fields of the editor form (EDT-03, EDT-07, EDT-20): one
 * control per editable attribute in the field set, each bound to the signal
 * form through `[formField]`. It renders every kind the legacy form had —
 * boolean, enum, multi, markdown, number, date, and the text default — each
 * with its required star (FORM-REQ-001), its error line (EDT-07,
 * FORM-ERR-002), and its governance banner lines (EDT-24, DD-874).
 *
 * It is a renderer, not a store: the form tree, its values, and the "show this
 * error now?" decision (which reads Save-attempted and touched state, EDT-07)
 * all belong to the drawer. The tree and the values ride in as signal inputs,
 * the error predicate as a function input, and the enum pick and multi-row
 * delete ride out. The relationship pickers, the classification box, the
 * quality form, and the commit foot are each their own component (EDT-13,
 * EDT-05, EDT-25, EDT-19), so this one holds only the attribute loop.
 */
@Component({
    imports: [FontAwesomeModule, FormField, GovernanceLines, MarkdownEditor, Select],
    selector: "aurelius-atlas-webapp-entity-fields",
    styleUrl: "./entity-fields.component.scss",
    template: `
        @for (field of shortFields(); track field.name) {
            <div
                class="field aurelius-editor-field"
                [class.aurelius-editor-field-wide]="wide(field)"
                [attr.data-field]="field.name"
            >
                @if (field.kind === "enum") {
                    <aurelius-atlas-ui-select
                        [options]="enumRows(field)"
                        displayField="value"
                        [label]="field.label"
                        [value]="enumSelected(field)"
                        [invalid]="errorFor()(field)"
                        [required]="field.required"
                        [requiredErrorMessage]="nameRequired()"
                        [searchVisible]="false"
                        (valueChange)="enumPicked.emit({ field, row: $event })"
                    ></aurelius-atlas-ui-select>
                } @else if (field.kind === "typeAlias") {
                    <aurelius-atlas-ui-select
                        [options]="typeAliasRows(field)"
                        displayField="label"
                        [label]="field.label"
                        [value]="typeAliasSelected(field)"
                        [disabled]="typeAliasRows(field).length === 0"
                        [clearable]="!field.required"
                        [nullInputMessage]="field.required ? undefined : typeAliasNoneMessage"
                        [noDataMessage]="typeAliasEmptyMessage"
                        [invalid]="errorFor()(field)"
                        [required]="field.required"
                        [requiredErrorMessage]="nameRequired()"
                        [searchVisible]="false"
                        (valueChange)="typeAliasPicked.emit({ field, row: $event })"
                    ></aurelius-atlas-ui-select>
                } @else if (field.kind === "multi") {
                    <label class="label" [for]="'editor-' + field.name + '-0'">
                        {{ field.label }}
                        @if (field.required) {
                            <!-- FORM-REQ-001: the star stays the sighted
                             mark, the words are the announced one. -->
                            <span class="has-text-danger" aria-hidden="true">*</span>
                            <span class="is-sr-only" i18n="@@search.components.editor.attribute.requiredMark"
                                >(required)</span
                            >
                        }
                    </label>
                    <div class="control aurelius-editor-multi">
                        @for (row of multiRows(field.name); track row; let i = $index) {
                            <div class="aurelius-editor-multi-row">
                                <input
                                    type="text"
                                    class="input"
                                    [id]="'editor-' + field.name + '-' + i"
                                    [attr.aria-label]="field.label"
                                    [attr.aria-invalid]="errorFor()(field) ? 'true' : null"
                                    [attr.aria-describedby]="
                                        errorFor()(field) ? 'editor-' + field.name + '-error' : null
                                    "
                                    [class.is-danger]="errorFor()(field)"
                                    [formField]="row"
                                />
                                <button
                                    type="button"
                                    class="button is-small is-ghost aurelius-editor-multi-delete"
                                    [attr.aria-label]="deleteLabel()"
                                    (click)="multiDelete.emit({ field, index: $index })"
                                >
                                    <fa-icon [icon]="faXmark"></fa-icon>
                                </button>
                            </div>
                        }
                    </div>
                } @else {
                    <label class="label" [for]="'editor-' + field.name">
                        {{ field.label }}
                        @if (field.required) {
                            <!-- FORM-REQ-001: the red star is paint only
                             (aria-hidden); the words beside it carry
                             the fact to a reader. -->
                            <span class="has-text-danger" aria-hidden="true">*</span>
                            <span class="is-sr-only" i18n="@@search.components.editor.attribute.requiredMark"
                                >(required)</span
                            >
                        }
                    </label>
                    <div class="control">
                        @switch (field.kind) {
                            @case ("markdown") {
                                <!-- The description keys (EDT-20, DD-352):
                                 the ui library's markdown field. The
                                 control keeps the markdown source
                                 exactly as the textarea did, so the
                                 save body (EDT-06) is untouched. The
                                 component seats the EDT-11 label's
                                 'for' target through textareaId;
                                 its danger state reads this form's
                                 field state (UIC-26, DD-354). -->
                                <aurelius-atlas-ui-markdown-editor
                                    [formField]="textField(field.name)"
                                    [textareaId]="'editor-' + field.name"
                                    [writeLabel]="markdownWriteLabel"
                                    [previewLabel]="markdownPreviewLabel"
                                    [placeholder]="markdownPlaceholder"
                                    [describedBy]="errorFor()(field) ? 'editor-' + field.name + '-error' : undefined"
                                ></aurelius-atlas-ui-markdown-editor>
                            }
                            @case ("number") {
                                <input
                                    type="number"
                                    class="input"
                                    [class.is-danger]="errorFor()(field)"
                                    [id]="'editor-' + field.name"
                                    [attr.aria-invalid]="errorFor()(field) ? 'true' : null"
                                    [attr.aria-describedby]="
                                        errorFor()(field) ? 'editor-' + field.name + '-error' : null
                                    "
                                    [formField]="numberField(field.name)"
                                />
                            }
                            @case ("date") {
                                <input
                                    type="datetime-local"
                                    class="input"
                                    [class.is-danger]="errorFor()(field)"
                                    [id]="'editor-' + field.name"
                                    [attr.aria-invalid]="errorFor()(field) ? 'true' : null"
                                    [attr.aria-describedby]="
                                        errorFor()(field) ? 'editor-' + field.name + '-error' : null
                                    "
                                    [formField]="textField(field.name)"
                                />
                            }
                            @default {
                                <input
                                    type="text"
                                    class="input aurelius-editor-text"
                                    [class.is-danger]="errorFor()(field)"
                                    [id]="'editor-' + field.name"
                                    [attr.aria-invalid]="errorFor()(field) ? 'true' : null"
                                    [attr.aria-describedby]="
                                        errorFor()(field) ? 'editor-' + field.name + '-error' : null
                                    "
                                    [formField]="textField(field.name)"
                                />
                            }
                        }
                    </div>
                }
                <!-- The error line under the control (EDT-07). The enum
                     rides the Select's own help line (its 'invalid'
                     input, DD-332), so it is not duplicated here. The
                     line carries the id every control of this field
                     names (FORM-ERR-002), so the reason travels with
                     the field, not only as red paint. -->
                @if (errorFor()(field) && field.kind !== "enum" && field.kind !== "typeAlias") {
                    <p class="help is-danger aurelius-editor-error" [id]="'editor-' + field.name + '-error'">
                        {{ nameRequired() }}
                    </p>
                }
                <!-- The governance banner lines under the control (EDT-24,
                     DD-446, DD-874): the verdicts that name this control. -->
                <aurelius-atlas-webapp-governance-lines
                    [verdicts]="verdictsFor()(field.name)"
                ></aurelius-atlas-webapp-governance-lines>
            </div>
        }
        @if (checkboxFields().length > 0) {
            <!-- The checkbox grid (EDT-40 as amended, DD-1015): the boolean
                 fields render together in their own two-column grid, after
                 every short field and before the prose key. The group
                 carries the grid's class so the section's rules reach it,
                 and each checkbox stays a grid item of it. -->
            <div class="aurelius-editor-checkbox-grid aurelius-editor-grid">
                @for (field of checkboxFields(); track field.name) {
                    <div
                        class="field aurelius-editor-field"
                        [class.aurelius-editor-field-wide]="wide(field)"
                        [attr.data-field]="field.name"
                    >
                        <!-- Bulma's checkbox anatomy (EDT-03): the label wraps
                         the input and a bare text node — no wrapper span,
                         which would drop the gap Bulma gives the text. -->
                        <label class="checkbox aurelius-editor-checkbox">
                            <input type="checkbox" [formField]="booleanField(field.name)" />
                            {{ field.label }}
                        </label>
                        <!-- The error line under the control (EDT-07). -->
                        @if (errorFor()(field)) {
                            <p class="help is-danger aurelius-editor-error" [id]="'editor-' + field.name + '-error'">
                                {{ nameRequired() }}
                            </p>
                        }
                        <!-- The governance banner lines under the control
                         (EDT-24, DD-446, DD-874). -->
                        <aurelius-atlas-webapp-governance-lines
                            [verdicts]="verdictsFor()(field.name)"
                        ></aurelius-atlas-webapp-governance-lines>
                    </div>
                }
            </div>
        }
        @if (proseField(); as field) {
            <!-- The prose field closes the section (DD-990): the tallest
                 control rides last, after the checkbox grid, so no short
                 field waits behind its two rows. -->
            <div
                class="field aurelius-editor-field"
                [class.aurelius-editor-field-wide]="wide(field)"
                [attr.data-field]="field.name"
            >
                @if (field.kind === "markdown") {
                    <label class="label" [for]="'editor-' + field.name">
                        {{ field.label }}
                        @if (field.required) {
                            <span class="has-text-danger" aria-hidden="true">*</span>
                            <span class="is-sr-only" i18n="@@search.components.editor.attribute.requiredMark"
                                >(required)</span
                            >
                        }
                    </label>
                    <div class="control">
                        <aurelius-atlas-ui-markdown-editor
                            [formField]="textField(field.name)"
                            [textareaId]="'editor-' + field.name"
                            [writeLabel]="markdownWriteLabel"
                            [previewLabel]="markdownPreviewLabel"
                            [placeholder]="markdownPlaceholder"
                            [describedBy]="errorFor()(field) ? 'editor-' + field.name + '-error' : undefined"
                        ></aurelius-atlas-ui-markdown-editor>
                    </div>
                }
                @if (errorFor()(field)) {
                    <p class="help is-danger aurelius-editor-error" [id]="'editor-' + field.name + '-error'">
                        {{ nameRequired() }}
                    </p>
                }
                <aurelius-atlas-webapp-governance-lines
                    [verdicts]="verdictsFor()(field.name)"
                ></aurelius-atlas-webapp-governance-lines>
            </div>
        }
    `,
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class EntityFields {
    /** The attribute fields to render, in the resolved order (EDT-03). */
    readonly fields = input<readonly EditorField[]>([]);

    /** The signal form the controls bind to (DD-354). The drawer owns it and
     * rebuilds it when the field set changes (EDT-03's type switch). */
    readonly form = input.required<FieldTree<Record<string, EditorValue>>>();

    /** The form's values, one slot per field — the model {@link form} reads.
     * The drawer owns it (the save body and the validate draft read it). */
    readonly values = input.required<Record<string, EditorValue>>();

    /** Whether one field shows its error now (EDT-07): touched or a Save was
     * tried, and invalid. The decision reads the drawer's Save-attempted state. */
    readonly errorFor = input.required<(field: EditorField) => boolean>();

    /** Which governance verdicts measure a control, by its name (EDT-24). The
     * drawer routes the last validation's verdicts; the banner renders them. */
    readonly verdictsFor = input.required<(name: string) => readonly GovernanceVerdict[]>();

    /** "Name is required." — the control error line (EDT-07) and the enum's
     * required message (DD-332). Shared with the relationship picker, so the
     * drawer owns the string and passes it in. */
    readonly nameRequired = input("");

    /** The multi row's delete aria-label (EDT-03). */
    readonly deleteLabel = input("");

    /** The vocabulary entries for the entity's base type. */
    readonly typeAliases = input<readonly { guid: string; alias: string }[]>([]);

    /** An enum pick (EDT-03). The drawer writes it into the values model. */
    readonly enumPicked = output<{ field: EditorField; row: EnumRow | null }>();

    /** A type alias pick. The drawer writes its GUID into the values model. */
    readonly typeAliasPicked = output<{ field: EditorField; row: TypeAliasRow | null }>();

    /** A multi row's delete (EDT-03). The drawer splices the list. */
    readonly multiDelete = output<{ field: EditorField; index: number }>();

    /** The short fields — every non-boolean field except the prose key, in
     * the resolved order (EDT-40 as amended, DD-1015): the loop answers them,
     * and the checkbox grid renders after the whole loop, so the checkboxes
     * always sit after the free-text fields and before the description. */
    protected readonly shortFields = computed(() =>
        this.fields().filter((field) => field.kind !== "boolean" && !isProseField(field)),
    );

    /** The checkbox fields — the boolean kinds, in the resolved order
     * (EDT-40 as amended, DD-1015): they render together in their own
     * two-column grid after every short field, before the prose key. */
    protected readonly checkboxFields = computed(() => this.fields().filter((field) => field.kind === "boolean"));

    /** The prose field — the description key (EDT-20, DD-352), answered last
     * of the section (DD-990): it rides the loop's tail, after the checkbox
     * grid. */
    protected readonly proseField = computed(() => this.fields().find((field) => isProseField(field)) ?? null);

    /** Alias options and the current value, kept in one array for Select identity. */
    protected readonly typeAliasRowsByField = computed<ReadonlyMap<string, TypeAliasRow[]>>(() => {
        const rowsByField = new Map<string, TypeAliasRow[]>();
        for (const field of this.fields()) {
            if (field.kind !== "typeAlias") {
                continue;
            }
            const current = String(this.values()[field.name] ?? "");
            const aliases = this.typeAliases();
            const rows = aliases.map((entry) => ({ value: entry.guid, label: entry.alias }));
            const currentIsGuid = aliases.some((entry) => sameTypeAliasGuid(entry.guid, current));
            const currentLabelMatches = aliases.some((entry) => sameTypeAliasLabel(entry.alias, current));
            if (current !== "" && !currentIsGuid && !currentLabelMatches) {
                rows.push({
                    value: current,
                    label: current,
                });
            }
            rowsByField.set(field.name, rows);
        }
        return rowsByField;
    });

    /** The type alias field's empty and no-alias messages. */
    protected readonly typeAliasEmptyMessage = $localize`:@@admin.typeAliases.empty:There are no type aliases yet.`;
    protected readonly typeAliasNoneMessage = $localize`:@@admin.typeAliases.none:No type alias`;

    /** The banner line's verdict icons live in {@link GovernanceLines}. */
    protected readonly faXmark = faXmark;

    /** The markdown field's three labels (EDT-20, DD-352). */
    protected readonly markdownWriteLabel = $localize`:@@components.markdownEditor.writeLabel:Write`;

    /** The markdown field's preview tab label. */
    protected readonly markdownPreviewLabel = $localize`:@@components.markdownEditor.previewLabel:Preview`;

    /** The markdown field's empty placeholder. */
    protected readonly markdownPlaceholder = $localize`:@@components.markdownEditor.placeholder:Please type some markdown to get started...`;

    /** Whether one field takes the grid's full row (EDT-40, DD-989): the
     * wide kinds the field builder names. The grid itself lives in the
     * section's stylesheet; this class only marks the cell. */
    protected wide(field: EditorField): boolean {
        return isWideField(field);
    }

    /** A text/textarea/date slot, typed for the text-like inputs. */
    protected textField(name: string): Field<string> {
        return this.form()[name] as unknown as Field<string>;
    }

    /** A number slot, typed for the number input (`null` is its empty). */
    protected numberField(name: string): Field<number | null> {
        return this.form()[name] as unknown as Field<number | null>;
    }

    /** A boolean slot, typed for the checkbox. */
    protected booleanField(name: string): Field<boolean> {
        return this.form()[name] as unknown as Field<boolean>;
    }

    /** A multi slot's rows (EDT-03's repeating text list) — the iterable
     * tree over the string array. */
    protected multiRows(name: string): FieldTree<string[]> {
        return this.form()[name] as unknown as FieldTree<string[]>;
    }

    /** The enum field's options (EDT-03's enum kind). */
    protected enumRows(field: EditorField): EnumRow[] {
        return (field.enumValues ?? []).map((value) => ({ value }));
    }

    /** The enum field's selected row, read off the model. */
    protected enumSelected(field: EditorField): EnumRow | null {
        const current = String(this.values()[field.name] ?? "");

        return (field.enumValues ?? []).includes(current) ? { value: current } : null;
    }

    /** The type alias options for one field. */
    protected typeAliasRows(field: EditorField): TypeAliasRow[] {
        return this.typeAliasRowsByField().get(field.name) ?? [];
    }

    /** The selected alias row for one field. */
    protected typeAliasSelected(field: EditorField): TypeAliasRow | null {
        const current = String(this.values()[field.name] ?? "");
        if (current === "") {
            return null;
        }
        const rows = this.typeAliasRows(field);
        const selected = rows.find((row) => sameTypeAliasGuid(row.value, current));
        if (selected) {
            return selected;
        }
        // A legacy value can share a vocabulary label. Keep that row selected
        // without emitting a pick, so an unrelated save retains the stored
        // legacy value (DD-1054).
        return rows.find((row) => sameTypeAliasLabel(row.label, current)) ?? null;
    }
}
