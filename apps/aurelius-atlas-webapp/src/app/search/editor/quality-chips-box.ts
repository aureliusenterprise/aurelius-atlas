/**
 * The chips control of one rule parameter (EDT-26, EDT-41): the bordered box
 * every list control in this drawer wears (the classification box's anatomy,
 * DD-335/DD-341) minus the suggestions — a typed value commits on Enter, and
 * the chips carry the parameter's whole value list.
 *
 * Both rule forms draw it (`quality-fields.ts`, `gov-quality-fields.ts`), so
 * the box owns the label, the ids that pair them, the typed text, and the
 * commit rule (DD-335). It holds no value of its own: the parameter map is the
 * parent's, and every edit leaves through {@link paramsChange} as a new map.
 */
import { ChangeDetectionStrategy, Component, computed, input, output, signal } from "@angular/core";
import { ClassificationChip } from "aurelius-atlas-ui";

import { ruleChipAdded, ruleChipRemoved, ruleChipsOf, RULE_ADD_VALUE_LABEL, RULE_DELETE_LABEL } from "./rule-form";

@Component({
    imports: [ClassificationChip],
    selector: "aurelius-atlas-webapp-quality-chips-box",
    templateUrl: "./quality-chips-box.html",
    styleUrl: "./quality-chips-box.scss",
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class QualityChipsBox {
    /** The rule's parameter map — the parent's source of truth. */
    readonly params = input<Readonly<Record<string, string | string[]>>>({});

    /** Which parameter of the map this box edits. */
    readonly name = input.required<string>();

    /** The stored attribute name the parameter rides (DQ-01): it mints the
     * input's id and its label's, which the input names back. */
    readonly stored = input.required<string>();

    /** The parameter's own label, from the form's parameter table. */
    readonly label = input("");

    /** Whether the parameter is required: the label carries the star. */
    readonly required = input(false);

    /** The placeholder while a value may be added (the caller localises it). */
    readonly placeholder = input(RULE_ADD_VALUE_LABEL);

    /** The chip delete's accessible name (UIC-24). */
    readonly deleteLabel = input(RULE_DELETE_LABEL);

    /** The map with one chip added or removed — the parent writes it back. */
    readonly paramsChange = output<Record<string, string | string[]>>();

    /** The box's typed text, held here so a rejected value can stay put. */
    protected readonly text = signal("");

    /** The chips the box holds. */
    protected readonly chips = computed(() => ruleChipsOf(this.params(), this.name()));

    protected readonly labelId = computed(() => `editor-${this.stored()}-label`);

    protected readonly inputId = computed(() => `editor-${this.stored()}`);

    /** A keystroke in the box. */
    protected typed(text: string): void {
        this.text.set(text);
    }

    /** Enter commits the typed value (DD-335). A blank box leaves the text for
     * the user to finish; a duplicate drops it, since it says nothing new. */
    protected add(): void {
        const params = ruleChipAdded(this.params(), this.name(), this.text());
        if (params === null) {
            if (this.text().trim() !== "") {
                this.text.set("");
            }

            return;
        }
        this.paramsChange.emit(params);
        this.text.set("");
    }

    /** A chip's delete (the value list is the parameter's full value). */
    protected remove(index: number): void {
        this.paramsChange.emit(ruleChipRemoved(this.params(), this.name(), index));
    }
}
