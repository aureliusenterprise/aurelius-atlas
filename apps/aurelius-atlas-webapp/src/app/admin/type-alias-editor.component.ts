import { ChangeDetectionStrategy, Component, computed, inject, signal } from "@angular/core";
import { toSignal } from "@angular/core/rxjs-interop";
import { ActivatedRoute, Router } from "@angular/router";
import { map } from "rxjs";

import { TypeDefsService } from "aurelius-atlas-data-access";

import { TypeAliasesStore } from "../search/meta/type-aliases.store";
import { nameDisplay } from "../search/meta/type-display";
import { sameTypeAliasGuid } from "../search/shared/type-alias";
import { TYPE_ICONS } from "../search/meta/type-icons";
import { TypeAliasDialog, type TypeAliasDraft } from "./type-alias-dialog.component";
import { TypeAliasEditorStore } from "./type-alias-editor.store";
import { normalizeAlias } from "./type-alias-form";

/**
 * The routed type alias editor (7.73, TAL-10): the create and edit dialog in
 * the `editor` aux outlet, reached from the Type aliases tab. The route data
 * names the mode (`create` or `edit`), and edit mode carries the entry's GUID
 * as `:guid`. The dialog stays presentational; this component owns the store
 * and closes the outlet on a save, delete, or dismissal.
 */
@Component({
    imports: [TypeAliasDialog],
    selector: "aurelius-atlas-webapp-type-alias-editor",
    template: `
        @if (loaded()) {
            @if (!isCreate && !entry()) {
                <div class="notification is-warning is-light aurelius-type-alias-not-found" role="alert">
                    {{ notFoundMessage }}
                    <button type="button" class="button is-small" (click)="close()" i18n="@@components.modal.close">
                        Close
                    </button>
                </div>
            } @else {
                <aurelius-atlas-webapp-type-alias-dialog
                    [(active)]="active"
                    [mode]="dialogMode()"
                    [initialAlias]="initialAlias()"
                    [initialTypeName]="initialTypeName()"
                    [typeNames]="typeNames()"
                    [takenFor]="takenFor.bind(this)"
                    [error]="store.error()"
                    [pending]="store.busy()"
                    [deleteShown]="!isCreate"
                    (saved)="onSaved($event)"
                    (deleted)="onDeleted()"
                    (cancelled)="close()"
                />
            }
        }
    `,
    changeDetection: ChangeDetectionStrategy.OnPush,
    providers: [TypeAliasEditorStore],
})
export class TypeAliasEditor {
    private readonly aliases = inject(TypeAliasesStore);

    private readonly router = inject(Router);

    private readonly route = inject(ActivatedRoute);

    private readonly typedefs = inject(TypeDefsService);

    protected readonly store = inject(TypeAliasEditorStore);

    /** Whether the dialog shows; closing it leaves the editor outlet. */
    protected readonly active = signal(true);

    /** Whether the alias vocabulary has answered, so edit mode opens with its entry. */
    protected readonly loaded = this.aliases.loaded;

    /** The route's `:guid` (edit mode) — the alias entry being edited. */
    protected readonly guid = toSignal(this.route.paramMap.pipe(map((params) => params.get("guid") ?? "")), {
        initialValue: "",
    });

    /** The base entity types the create field offers. */
    protected readonly typeNames = signal<readonly string[]>([]);

    /** Whether the route opens create or edit mode. */
    protected readonly isCreate = this.route.snapshot.data["editorMode"] === "create";

    /** The dialog's mode input. */
    protected readonly dialogMode = computed<"create" | "edit">(() => (this.isCreate ? "create" : "edit"));

    /** The entry the dialog opens with on edit, or undefined on create. */
    protected readonly entry = computed(() =>
        this.isCreate ? undefined : this.aliases.aliases().find((alias) => sameTypeAliasGuid(alias.guid, this.guid())),
    );

    /** The alias the dialog opens with: the entry's alias on edit, empty on create. */
    protected readonly initialAlias = computed(() => this.entry()?.alias ?? "");

    /** The base type the dialog opens with: the entry's type on edit, empty on create. */
    protected readonly initialTypeName = computed(() => this.entry()?.typeName ?? "");

    /** The localized line for an edit route whose entry is absent (DD-1053). */
    protected readonly notFoundMessage = $localize`:@@admin.typeAliases.unresolved:The current alias is not in the vocabulary.`;

    constructor() {
        this.aliases.ensureLoaded();
        this.typedefs.getTypedefHeaders({ type: "ENTITY" }).subscribe({
            next: (headers) => {
                const names = headers
                    .flatMap((header) => header.name ?? [])
                    .filter((name) => name !== "" && Object.hasOwn(TYPE_ICONS, name));
                this.typeNames.set(names.sort((a, b) => nameDisplay(a).localeCompare(nameDisplay(b))));
            },
            error: () => this.typeNames.set([]),
        });
    }

    /**
     * The other aliases' normalized keys in a base type.
     * @param typeName the base entity type
     * @returns the taken normalized keys
     */
    protected takenFor(typeName: string): ReadonlySet<string> {
        const except = this.entry()?.guid;

        return new Set(
            this.aliases
                .aliases()
                .filter((alias) => alias.typeName === typeName && !sameTypeAliasGuid(alias.guid, except))
                .map((alias) => normalizeAlias(alias.alias)),
        );
    }

    /**
     * Save the dialog's draft; the dialog closes on success and stays open,
     * with the store's message, on failure.
     * @param draft the checked draft
     */
    protected async onSaved(draft: TypeAliasDraft): Promise<void> {
        if (!this.isCreate && !this.entry()) {
            return;
        }
        const saved = this.isCreate
            ? await this.store.create(draft.typeName, draft.alias)
            : await this.store.rename(this.guid(), draft.alias);
        if (saved) {
            this.close();
        }
    }

    /** Delete the alias being edited; the modal closes on success. */
    protected async onDeleted(): Promise<void> {
        if (this.isCreate || !this.entry()) {
            return;
        }
        const removed = await this.store.remove(this.guid());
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
