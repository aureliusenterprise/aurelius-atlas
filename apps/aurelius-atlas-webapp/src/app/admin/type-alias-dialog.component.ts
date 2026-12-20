import { ChangeDetectionStrategy, Component, computed, effect, input, model, output, signal } from "@angular/core";
import { Holdable, Modal, Select } from "aurelius-atlas-ui";

import { nameDisplay } from "../search/meta/type-display";
import { aliasProblem, type AliasProblem } from "./type-alias-form";

/** One base-type option row for the create field. */
type TypeNameRow = Record<string, unknown> & { readonly name: string; readonly label: string };

/** What a save hands the editor (7.73, TAL-10). */
export interface TypeAliasDraft {
    /** The base entity type. */
    readonly typeName: string;
    /** The alias text, trimmed. */
    readonly alias: string;
}

/**
 * The create and edit dialog for a type alias (7.73, TAL-10): a base type and
 * alias field on the ui-lib modal in the entity editor's shape. The base type
 * is chosen on create and fixed on edit; the alias is required and unique
 * within that base type, ignoring case. Edit mode shows a hold-to-confirm
 * Delete button. The dialog checks and hands back a draft; the editor saves
 * it, so the dialog owns no server state.
 */
@Component({
    imports: [Holdable, Modal, Select],
    selector: "aurelius-atlas-webapp-type-alias-dialog",
    templateUrl: "./type-alias-dialog.component.html",
    styleUrl: "./type-alias-dialog.component.scss",
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class TypeAliasDialog {
    /** Whether the dialog shows; the X, Escape, and a save close it. */
    readonly active = model(false);

    /** Create a new alias, or edit an existing one (7.73). */
    readonly mode = input.required<"create" | "edit">();

    /** The alias the field opens with (edit mode); empty on create. */
    readonly initialAlias = input("");

    /** The base type the field opens with (edit mode); empty on create. */
    readonly initialTypeName = input("");

    /** The base entity types the create field offers. */
    readonly typeNames = input<readonly string[]>([]);

    /** The other aliases' normalized keys in a base type. */
    readonly takenFor = input<(typeName: string) => ReadonlySet<string>>(() => new Set());

    /** The editor's message for the last failed save, shown in the dialog. */
    readonly error = input<string | undefined>(undefined);

    /** Whether the editor's save or delete is under way. */
    readonly pending = input(false);

    /** Whether the Delete button shows: edit mode only. */
    readonly deleteShown = input(false);

    /** The checked draft, when the person saves. */
    readonly saved = output<TypeAliasDraft>();

    /** The dialog was dismissed without saving (X or Escape). */
    readonly cancelled = output<void>();

    /** The person held Delete to confirm. */
    readonly deleted = output<void>();

    /** The alias as typed. */
    protected readonly alias = signal("");

    /** The base type as selected. */
    protected readonly typeName = signal("");

    /** Whether the alias field has been touched, so errors wait for it. */
    protected readonly touched = signal(false);

    /** Whether the base-type field has been touched, independently of the alias field. */
    protected readonly typeTouched = signal(false);

    /** The base-type options, labelled by the dictionary display name. */
    protected readonly typeRows = computed<TypeNameRow[]>(() =>
        this.typeNames().map((name) => ({ name, label: nameDisplay(name) })),
    );

    /** The selected base-type row, matched by raw type name. */
    protected readonly selectedType = computed<TypeNameRow | null>(
        () => this.typeRows().find((row) => row.name === this.typeName()) ?? null,
    );

    /** The base type's display name, for the fixed edit-mode field. */
    protected readonly typeDisplay = computed(() => nameDisplay(this.typeName()));

    /** The field's problem (7.73). */
    protected readonly problem = computed(() =>
        aliasProblem(this.alias(), this.typeName(), this.takenFor()(this.typeName())),
    );

    /** Whether the base-type field shows its problem. */
    protected readonly showsTypeProblem = computed(() => this.typeTouched() && this.problem() === "typeRequired");

    /** Whether the alias field shows its problem. */
    protected readonly showsProblem = computed(
        () => this.touched() && this.problem() !== undefined && this.problem() !== "typeRequired",
    );

    /** Whether Save is offered. */
    protected readonly valid = computed(() => this.problem() === undefined);

    /** The card's title. */
    protected readonly title = computed(() =>
        this.mode() === "create"
            ? $localize`:@@admin.typeAliases.dialog.createTitle:New type alias`
            : $localize`:@@admin.typeAliases.dialog.editTitle:Edit type alias`,
    );

    /** The base-type field's label. */
    protected readonly typeLabel = $localize`:@@admin.typeAliases.dialog.type:Base type`;

    /** The close control's accessible name. */
    protected readonly closeLabel = $localize`:@@classifications.dialog.close:Close`;

    /** The Delete button's label. */
    protected readonly deleteLabel = $localize`:@@classifications.admin.delete:Delete`;

    /** The Delete button's hold, in seconds (EDT-19's shape). */
    protected readonly deleteHoldSeconds: number = 3;

    /** The Delete button's hold instruction (EDT-19's shape). */
    protected readonly deleteTooltip =
        this.deleteHoldSeconds === 1
            ? $localize`:@@holdable.tooltip.single:Hold for ${this.deleteHoldSeconds}:seconds: second`
            : $localize`:@@holdable.tooltip.plural:Hold for ${this.deleteHoldSeconds}:seconds: seconds`;

    constructor() {
        // Each opening starts from the caller's alias and clears the touched
        // flag, so a cancelled draft never leaks into the next.
        let previousActive = false;
        effect(() => {
            const active = this.active();
            if (active && !previousActive) {
                this.alias.set(this.initialAlias());
                this.typeName.set(this.initialTypeName());
                this.touched.set(false);
                this.typeTouched.set(false);
            }
            previousActive = active;
        });
    }

    /**
     * Take the alias field's typed value.
     * @param event the input event
     */
    protected setAlias(event: Event): void {
        this.alias.set((event.target as HTMLInputElement).value);
        this.touched.set(true);
    }

    /** Take the base type selected in the create field. */
    protected setTypeName(row: TypeNameRow | null): void {
        this.typeName.set(row?.name ?? "");
        this.typeTouched.set(true);
    }

    /** Hand the checked draft to the editor. */
    protected save(): void {
        if (!this.valid() || this.pending()) {
            return;
        }
        this.saved.emit({ typeName: this.typeName(), alias: this.alias().trim() });
    }

    /**
     * The Delete hold completed: hand the delete to the editor.
     * @param confirmed whether the hold completed
     */
    protected deleteHeld(confirmed: boolean): void {
        if (confirmed && !this.pending()) {
            this.deleted.emit();
        }
    }

    /** The modal's X or Escape closed it: tell the editor to clear the outlet. */
    protected onCancelRequested(): void {
        this.active.set(false);
        this.cancelled.emit();
    }

    /** The problem's message key, for the template's switch. */
    protected problemMessage(problem: AliasProblem | undefined): string {
        switch (problem) {
            case "typeRequired":
                return $localize`:@@admin.typeAliases.dialog.typeRequired:A base type is required.`;
            case "required":
                return $localize`:@@admin.typeAliases.dialog.required:An alias is required.`;
            case "tooLong":
                return $localize`:@@admin.typeAliases.dialog.tooLong:The alias must be at most 200 characters.`;
            case "taken":
                return $localize`:@@admin.typeAliases.dialog.taken:Another type alias already has this name.`;
            default:
                return "";
        }
    }
}
