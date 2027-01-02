import { ChangeDetectionStrategy, Component, computed, inject, input, signal } from "@angular/core";
import { Router } from "@angular/router";

import { ClassificationNamesStore, SOURCE_LOCALE, storedName } from "../search/meta/classification-names.store";
import { type LocaleNames } from "./classification-form";
import { ClassificationDialog, type ClassificationDraft } from "./classification-dialog.component";
import { ClassificationEditorStore } from "./classification-editor.store";
import { takenNames } from "./classification-write";

/**
 * The routed classification editor (7.71): the create and edit dialog in the
 * `editor` aux outlet, reached from the Classifications tab's New and Edit
 * actions. The route data names the mode (`create` or `edit`), and edit mode
 * carries the classification's internal name as `:name`. The dialog stays
 * presentational; this component owns the store and closes the outlet on a
 * save or a dismissal.
 */
@Component({
    imports: [ClassificationDialog],
    selector: "aurelius-atlas-webapp-classification-editor",
    template: `
        @if (isCreate() || loaded()) {
            <aurelius-atlas-webapp-classification-dialog
                [(active)]="active"
                [mode]="dialogMode()"
                [locales]="store.locales"
                [initialNames]="initialNames()"
                [internalName]="name()"
                [taken]="taken()"
                [typeNames]="store.typeNames()"
                [entityTypes]="store.entityTypes()"
                [initialEntityTypes]="initialEntityTypes()"
                [error]="store.error()"
                [pending]="store.busy()"
                [deleteShown]="!isCreate()"
                [entityCount]="entityCount()"
                (saved)="onSaved($event)"
                (deleted)="onDeleted()"
                (cancelled)="close()"
            />
        }
    `,
    changeDetection: ChangeDetectionStrategy.OnPush,
    providers: [ClassificationEditorStore],
})
export class ClassificationEditor {
    private readonly names = inject(ClassificationNamesStore);

    private readonly router = inject(Router);

    /** The route's `editorMode` data. */
    readonly editorMode = input<"create" | "edit">("edit");

    /** The route's `:name` (edit mode). */
    readonly name = input("");

    protected readonly store = inject(ClassificationEditorStore);

    /** Whether the dialog shows; closing it leaves the editor outlet. */
    protected readonly active = signal(true);

    /** Whether the names have answered, so edit mode opens with its definition. */
    protected readonly loaded = this.names.loaded;

    /** Whether the route opens create or edit mode. */
    protected readonly isCreate = computed(() => this.editorMode() === "create");

    /** The dialog's mode input. */
    protected readonly dialogMode = computed<"create" | "rename">(() => (this.isCreate() ? "create" : "rename"));

    /** The names the dialog opens with (CLD-09): the stored ones, the English one at least shown. */
    protected readonly initialNames = computed<LocaleNames>(() => {
        if (this.isCreate()) {
            return {};
        }
        const name = this.name();
        const definition = this.names.definition(name);

        return {
            ...Object.fromEntries(
                this.store.locales.flatMap((locale) => {
                    const stored = storedName(definition, locale);
                    return stored === undefined ? [] : [[locale, stored]];
                }),
            ),
            [SOURCE_LOCALE]: storedName(definition, SOURCE_LOCALE) ?? this.names.display(name, SOURCE_LOCALE),
        };
    });

    /** The entity types the dialog opens with (CLD-18): the stored list on edit, none on create. */
    protected readonly initialEntityTypes = computed<readonly string[]>(() => {
        if (this.isCreate()) {
            return [];
        }

        return this.names.definition(this.name())?.entityTypes ?? [];
    });

    /** How many entities carry the classification being edited (CLD-10). */
    protected readonly entityCount = computed(() => (this.isCreate() ? 0 : this.store.countOf(this.name())));

    /** The no-repeat check of the dialog (CLD-07): an edit may keep its own names. */
    protected readonly taken = computed(() => {
        const except = this.isCreate() ? undefined : this.name();

        return (locale: string) =>
            takenNames(this.names.definitions(), (name, at) => this.names.display(name, at), locale, except);
    });

    constructor() {
        this.names.ensureLoaded();
        this.store.load();
    }

    /**
     * Save the dialog's draft (CLD-08, CLD-09); the dialog closes on success
     * and stays open, with the store's message, on failure.
     * @param draft the checked draft
     */
    protected async onSaved(draft: ClassificationDraft): Promise<void> {
        const saved = this.isCreate()
            ? await this.store.create(draft.name, draft.names, draft.entityTypes)
            : await this.store.rename(draft.name, draft.names, draft.entityTypes);
        if (saved) {
            this.close();
        }
    }

    /** Delete the classification being edited (CLD-10); the modal closes on success. */
    protected async onDeleted(): Promise<void> {
        if (this.isCreate()) {
            return;
        }
        const removed = await this.store.remove(this.name());
        if (removed) {
            this.close();
        }
    }

    /** Close the modal: the `editor` outlet empties and the admin page stays. */
    protected close(): void {
        this.active.set(false);
        void this.router.navigate([{ outlets: { editor: null } }]);
    }
}
