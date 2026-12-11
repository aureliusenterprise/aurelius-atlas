import { ChangeDetectionStrategy, Component, computed, inject, signal } from "@angular/core";
import { Router } from "@angular/router";
import { Modal } from "aurelius-atlas-ui";

import { ClassificationNamesStore, SOURCE_LOCALE } from "../search/meta/classification-names.store";
import { nameDisplay } from "../search/meta/type-display";
import { languageName, type LocaleNames } from "./classification-form";
import { ClassificationDialog, type ClassificationDraft } from "./classification-dialog.component";
import { type ClassificationRow, ClassificationsPageStore } from "./classifications-page.store";

/**
 * The Classifications overview (CLD-03..CLD-10, CLD-22): the tenant's
 * classifications with their names in each language, the types they apply
 * to, and how many entities carry each one, and the create, edit, and delete
 * actions. A modal in the `admin` aux outlet over the current screen
 * (DD-1012), reached from the account menu under "Switch tenant" (CLD-04,
 * DD-1007), and only by a holder of `atlas-classifications` or `atlas-types`
 * (CLD-03, CLD-14: the route's guard).
 */
@Component({
    imports: [ClassificationDialog, Modal],
    selector: "aurelius-atlas-webapp-classifications-page",
    templateUrl: "./classifications-page.component.html",
    styleUrl: "./classifications-page.component.scss",
    changeDetection: ChangeDetectionStrategy.OnPush,
    providers: [ClassificationsPageStore],
})
export class ClassificationsPage {
    private readonly names = inject(ClassificationNamesStore);

    private readonly router = inject(Router);

    protected readonly store = inject(ClassificationsPageStore);

    /** Whether the overview modal shows (CLD-22); closing it leaves the outlet. */
    protected readonly active = signal(true);

    /** The overview modal's title. */
    protected readonly overviewTitle = $localize`:@@classifications.admin.title:Classifications`;

    /** The overview modal's close control. */
    protected readonly closeLabel = $localize`:@@classifications.dialog.close:Close`;

    /** Which dialog is open: create, or rename of one row (CLD-06). */
    protected readonly editing = signal<{ mode: "create" | "rename"; name: string } | undefined>(undefined);

    /** The row whose delete waits for confirmation (CLD-10). */
    protected readonly confirming = signal<ClassificationRow | undefined>(undefined);

    /** Whether the create or rename dialog shows, two-way bound to it. */
    protected readonly dialogOpen = signal(false);

    /** Whether the delete confirmation shows, two-way bound to it. */
    protected readonly confirmOpen = signal(false);

    /** The names the open dialog starts from (CLD-09): the stored ones, the English one at least shown. */
    protected readonly dialogNames = computed<LocaleNames>(() => {
        const open = this.editing();
        if (open?.mode !== "rename") {
            return {};
        }
        const row = this.store.rows().find((candidate) => candidate.name === open.name);

        return {
            ...row?.names,
            [SOURCE_LOCALE]: row?.names[SOURCE_LOCALE] ?? this.names.display(open.name, SOURCE_LOCALE),
        };
    });

    /** The entity types the open dialog starts from (CLD-18): the stored list on rename, none on create. */
    protected readonly dialogEntityTypes = computed<readonly string[]>(() => {
        const open = this.editing();
        if (open?.mode !== "rename") {
            return [];
        }

        return this.store.rows().find((candidate) => candidate.name === open.name)?.entityTypes ?? [];
    });

    /** The no-repeat check of the open dialog (CLD-07): a rename may keep its own names. */
    protected readonly taken = computed(() => {
        const except = this.editing()?.name;

        return (locale: string) => this.store.takenNames(locale, except === "" ? undefined : except);
    });

    /** The delete confirmation's title (CLD-10). */
    protected readonly confirmTitle = $localize`:@@classifications.admin.deleteTitle:Delete classification`;

    /** The delete confirmation's confirm label. */
    protected readonly deleteLabel = $localize`:@@classifications.admin.delete:Delete`;

    /** The delete confirmation's cancel label. */
    protected readonly cancelLabel = $localize`:@@classifications.dialog.cancel:Cancel`;

    constructor() {
        this.store.load();
    }

    /**
     * A language's own name, for a column heading (CLD-05).
     * @param locale the locale
     * @returns the heading
     */
    protected languageName(locale: string): string {
        return languageName(locale);
    }

    /**
     * A row's "Applies to" cell (CLD-18): its entity types by shown name, or
     * "All" when it has none. Each name is its own item, so the cell wraps
     * between names and never inside one (CLD-22: the modal's narrower table).
     * @param row the row
     * @returns the cell's items
     */
    protected appliesTo(row: ClassificationRow): string[] {
        return row.entityTypes.length === 0
            ? [$localize`:@@classifications.admin.allEntityTypes:All`]
            : row.entityTypes.map((name) => nameDisplay(name));
    }

    /**
     * The title of a row's disabled Delete (CLD-10): how many entities carry it.
     * @param count the entity count
     * @returns the title
     */
    protected inUseTitle(count: number): string {
        return $localize`:@@classifications.admin.inUseCount:Carried by ${count}:count: entities`;
    }

    /** Close the overview (CLD-22): the `admin` outlet empties and the screen underneath stays. */
    protected close(): void {
        this.active.set(false);
        void this.router.navigate([{ outlets: { admin: null } }], { queryParamsHandling: "preserve" });
    }

    /** Open the dialog for a new classification (CLD-08). */
    protected openCreate(): void {
        this.store.dismissError();
        this.editing.set({ mode: "create", name: "" });
        this.dialogOpen.set(true);
    }

    /**
     * Open the dialog for a row's rename (CLD-09).
     * @param row the row
     */
    protected openRename(row: ClassificationRow): void {
        this.store.dismissError();
        this.editing.set({ mode: "rename", name: row.name });
        this.dialogOpen.set(true);
    }

    /**
     * Ask before deleting a row (CLD-10).
     * @param row the row
     */
    protected askDelete(row: ClassificationRow): void {
        this.store.dismissError();
        this.confirming.set(row);
        this.confirmOpen.set(true);
    }

    /**
     * Save the dialog's draft (CLD-08, CLD-09); the dialog closes on success
     * and stays open, with the page's message, on failure.
     * @param draft the checked draft
     */
    protected async onSaved(draft: ClassificationDraft): Promise<void> {
        const saved =
            this.editing()?.mode === "rename"
                ? await this.store.rename(draft.name, draft.names, draft.entityTypes)
                : await this.store.create(draft.name, draft.names, draft.entityTypes);
        if (saved) {
            this.dialogOpen.set(false);
        }
    }

    /** Delete the confirmed row (CLD-10); the confirmation closes either way. */
    protected async onDeleteConfirmed(): Promise<void> {
        const row = this.confirming();
        this.confirmOpen.set(false);
        if (row !== undefined) {
            await this.store.remove(row.name);
        }
    }
}
