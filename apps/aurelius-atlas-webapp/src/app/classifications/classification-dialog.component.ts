import { ChangeDetectionStrategy, Component, computed, effect, input, model, output, signal } from "@angular/core";
import { Holdable, Modal } from "aurelius-atlas-ui";

import { ClassificationCombobox } from "../search/editor/classification-combobox.component";
import { SOURCE_LOCALE } from "../search/meta/classification-names.store";
import { nameDisplay } from "../search/meta/type-display";
import {
    deriveInternalName,
    internalNameProblem,
    languageName,
    type LocaleNames,
    nameProblems,
} from "./classification-form";

/** What a save hands the page (CLD-08, CLD-09). */
export interface ClassificationDraft {
    /** The internal name: derived or typed on create, the stored one on rename. */
    readonly name: string;
    /** The names by locale, as typed; an empty one stores no key (CLD-07). */
    readonly names: LocaleNames;
    /** The entity types it is limited to, in the order chosen; empty for every type (CLD-18). */
    readonly entityTypes: readonly string[];
}

/**
 * The create and edit dialog (CLD-06..CLD-09, CLD-18): one name field per
 * locale and the entity types it applies to, on the ui-lib modal in the
 * entity editor's shape (CLD-21, DD-1011), with the English name required
 * and the others falling back (CLD-07), and on create the internal name
 * derived from the English one
 * (CLD-08, DD-1004). The dialog checks and hands back a draft; the page saves
 * it, so the dialog owns no server state.
 */
@Component({
    imports: [ClassificationCombobox, Holdable, Modal],
    selector: "aurelius-atlas-webapp-classification-dialog",
    templateUrl: "./classification-dialog.component.html",
    styleUrl: "./classification-dialog.component.scss",
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ClassificationDialog {
    /** Whether the dialog shows; the X, Cancel, Escape, and a save close it. */
    readonly active = model(false);

    /** Create a new classification, or rename an existing one (CLD-06). */
    readonly mode = input.required<"create" | "rename">();

    /** The locales offered, in order (CLD-06). */
    readonly locales = input.required<readonly string[]>();

    /** The names the fields open with, by locale (CLD-09); empty on create. */
    readonly initialNames = input<LocaleNames>({});

    /** The internal name being renamed (CLD-09); unused on create. */
    readonly internalName = input("");

    /** The names other classifications show in a locale, lower-cased (CLD-07). */
    readonly taken = input<(locale: string) => ReadonlySet<string>>(() => new Set());

    /** The names of every type definition, which a new internal name may not repeat (CLD-08). */
    readonly typeNames = input<ReadonlySet<string>>(new Set());

    /** The tenant's entity types the "Applies to" field offers, sorted by shown name (CLD-19). */
    readonly entityTypes = input<readonly string[]>([]);

    /** The entity types the field opens with (CLD-18): the stored list on rename, none on create. */
    readonly initialEntityTypes = input<readonly string[]>([]);

    /** The page's message for the last failed save, shown in the dialog (CLD-20). */
    readonly error = input<string | undefined>(undefined);

    /** Whether the page's save is under way: Save then waits. */
    readonly pending = input(false);

    /** Whether the Delete button shows (CLD-10): edit mode only. */
    readonly deleteShown = input(false);

    /** How many entities carry the classification: Delete is disabled while above zero (CLD-10). */
    readonly entityCount = input(0);

    /** The checked draft, when the person saves. */
    readonly saved = output<ClassificationDraft>();

    /** The dialog was dismissed without saving (X, Cancel, Escape). */
    readonly cancelled = output<void>();

    /** The person held Delete to confirm (CLD-10). */
    readonly deleted = output<void>();

    /** The locale every other language falls back to, the one field that is required (CLD-07). */
    protected readonly sourceLocale = SOURCE_LOCALE;

    /** The names as typed, by locale. */
    protected readonly names = signal<Record<string, string>>({});

    /** The fields the person has touched (typed in or left), so errors wait for them. */
    protected readonly touched = signal<ReadonlySet<string>>(new Set());

    /** The entity types chosen, in the order chosen (CLD-18). */
    protected readonly chosenTypes = signal<readonly string[]>([]);

    /** The entity types still offered: every type not chosen (CLD-19). */
    protected readonly offeredTypes = computed(() => {
        const chosen = new Set(this.chosenTypes());

        return this.entityTypes().filter((name) => !chosen.has(name));
    });

    /** The "Applies to" field's placeholder. */
    protected readonly typesPlaceholder = $localize`:@@classifications.dialog.entityTypesPlaceholder:Add an entity type...`;

    /** The "Applies to" field's line when every type is chosen. */
    protected readonly noMoreTypes = $localize`:@@classifications.dialog.noMoreEntityTypes:Every entity type is chosen.`;

    /** The chip delete's accessible name. */
    protected readonly removeTypeLabel = $localize`:@@classifications.dialog.removeEntityType:Remove`;

    /** The internal name as typed, once the person edited it (CLD-08). */
    protected readonly typedInternal = signal<string | undefined>(undefined);

    /** The internal name a save sends: typed, else derived from the English name (CLD-08). */
    protected readonly internal = computed(() =>
        this.mode() === "rename"
            ? this.internalName()
            : (this.typedInternal() ?? deriveInternalName(this.names()[SOURCE_LOCALE] ?? "")),
    );

    /** Each name field's problem (CLD-07). */
    protected readonly problems = computed(() => nameProblems(this.names(), this.locales(), this.taken()));

    /** The internal name's problem, on create only (CLD-08). */
    protected readonly internalProblem = computed(() =>
        this.mode() === "create" ? internalNameProblem(this.internal(), this.typeNames()) : undefined,
    );

    /** Whether Save is offered (CLD-07, CLD-08). */
    protected readonly valid = computed(
        () => Object.keys(this.problems()).length === 0 && this.internalProblem() === undefined,
    );

    /** The English name as typed, the placeholder of an empty optional field (CLD-07). */
    protected readonly fallback = computed(() => (this.names()[SOURCE_LOCALE] ?? "").trim());

    /** The card's title (CLD-06). */
    protected readonly title = computed(() =>
        this.mode() === "create"
            ? $localize`:@@classifications.dialog.createTitle:New classification`
            : $localize`:@@classifications.dialog.renameTitle:Edit classification`,
    );

    /** The close control's accessible name. */
    protected readonly closeLabel = $localize`:@@classifications.dialog.close:Close`;

    /** The Delete button's label (CLD-10). */
    protected readonly deleteLabel = $localize`:@@classifications.admin.delete:Delete`;

    /** The Delete button's hold, in seconds (CLD-10, EDT-19's shape). */
    protected readonly deleteHoldSeconds: number = 3;

    /** The Delete button's hold instruction (CLD-10, EDT-19's shape). */
    protected readonly deleteTooltip =
        this.deleteHoldSeconds === 1
            ? $localize`:@@holdable.tooltip.single:Hold for ${this.deleteHoldSeconds}:seconds: second`
            : $localize`:@@holdable.tooltip.plural:Hold for ${this.deleteHoldSeconds}:seconds: seconds`;

    /** Whether Delete is disabled: entities carry the classification (CLD-10). */
    protected readonly deleteDisabled = computed(() => this.entityCount() > 0 || this.pending());

    /** The title of the disabled Delete (CLD-10): how many entities carry it. */
    protected readonly deleteDisabledTitle = computed(() =>
        this.entityCount() > 0
            ? $localize`:@@classifications.admin.inUseCount:Carried by ${this.entityCount()}:count: entities`
            : null,
    );

    constructor() {
        // Each opening starts from the caller's names (CLD-09) and forgets an
        // edited internal name, so a cancelled draft never leaks into the next.
        // Only the transition into open resets: an input change while the
        // dialog is open leaves the person's edits alone.
        let previousActive = false;
        effect(() => {
            const active = this.active();
            if (active && !previousActive) {
                this.names.set({ ...this.initialNames() });
                this.chosenTypes.set([...this.initialEntityTypes()]);
                this.typedInternal.set(undefined);
                this.touched.set(new Set());
            }
            previousActive = active;
        });
    }

    /** An entity type's shown name (CLD-19, DD-128). */
    protected readonly typeName = (name: string): string => nameDisplay(name);

    /** What typing matches an entity type on: its raw and its shown name (CLD-19). */
    protected readonly typeSpellings = (name: string): readonly string[] => [name, nameDisplay(name)];

    /**
     * A language's own name, for its field's label (CLD-06).
     * @param locale the locale
     * @returns the label
     */
    protected languageName(locale: string): string {
        return languageName(locale);
    }

    /**
     * Whether a name field shows its problem: only after the person touched
     * it, so a fresh dialog is clean (7.71).
     * @param locale the field's locale
     * @returns whether the field shows its problem
     */
    protected showsNameProblem(locale: string): boolean {
        return this.touched().has(locale) && this.problems()[locale] !== undefined;
    }

    /**
     * Whether the internal name field shows its problem: only after the
     * person touched it, so a fresh dialog is clean (7.71).
     * @returns whether the field shows its problem
     */
    protected showsInternalProblem(): boolean {
        return this.touched().has("internal") && this.internalProblem() !== undefined;
    }

    /**
     * Take a name field's typed value.
     * @param locale the field's locale
     * @param event the input event
     */
    protected setName(locale: string, event: Event): void {
        const value = (event.target as HTMLInputElement).value;
        this.names.update((names) => ({ ...names, [locale]: value }));
        this.touched.update((touched) => new Set(touched).add(locale));
    }

    /**
     * Take the internal name's typed value (CLD-08): from now on it no longer
     * follows the English field.
     * @param event the input event
     */
    protected setInternal(event: Event): void {
        this.typedInternal.set((event.target as HTMLInputElement).value.trim());
        this.touched.update((touched) => new Set(touched).add("internal"));
    }

    /**
     * Add an entity type to the list (CLD-18).
     * @param name the type
     */
    protected addType(name: string): void {
        if (!this.chosenTypes().includes(name)) {
            this.chosenTypes.update((types) => [...types, name]);
        }
    }

    /**
     * Drop an entity type from the list (CLD-18, CLD-20: the server checks the tags).
     * @param name the type
     */
    protected removeType(name: string): void {
        this.chosenTypes.update((types) => types.filter((type) => type !== name));
    }

    /** Hand the checked draft to the page (CLD-08, CLD-09). */
    protected save(): void {
        if (!this.valid() || this.pending()) {
            return;
        }
        this.saved.emit({ name: this.internal(), names: { ...this.names() }, entityTypes: [...this.chosenTypes()] });
    }

    /**
     * The Delete hold completed (CLD-10): hand the delete to the editor.
     * @param confirmed whether the hold completed
     */
    protected deleteHeld(confirmed: boolean): void {
        if (confirmed && !this.deleteDisabled()) {
            this.deleted.emit();
        }
    }

    /** The modal's X or Escape closed it: tell the editor to clear the outlet. */
    protected onCancelRequested(): void {
        this.active.set(false);
        this.cancelled.emit();
    }
}
