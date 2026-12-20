import { ChangeDetectionStrategy, Component, computed, inject, signal } from "@angular/core";
import { Router } from "@angular/router";
import { SearchField, SortableTable, TableColumn, TableRow } from "aurelius-atlas-ui";

import { nameDisplay } from "../search/meta/type-display";
import { languageName } from "./classification-form";
import { type ClassificationRow, ClassificationsPageStore } from "./classifications-page.store";

/** One row of the sortable table: the classification row plus one key per locale for sorting. */
type ClassificationTableRow = Record<string, unknown> & ClassificationRow;

/**
 * The Classifications tab (7.71): the tenant's classifications with their
 * names in each language, the types they apply to, and how many entities
 * carry each one. New classification and Edit navigate the `editor` aux
 * outlet to the routed classification editor; Delete asks for confirmation
 * in a modal. The tab is a page inside the admin panel, not a modal.
 */
@Component({
    imports: [SearchField, SortableTable, TableColumn, TableRow],
    selector: "aurelius-atlas-webapp-classifications-tab",
    templateUrl: "./classifications-tab.component.html",
    styleUrl: "./classifications-tab.component.scss",
    changeDetection: ChangeDetectionStrategy.OnPush,
    providers: [ClassificationsPageStore],
})
export class ClassificationsTab {
    private readonly router = inject(Router);

    protected readonly store = inject(ClassificationsPageStore);

    /** The search text filtering the table (7.71): matches the internal name and every localized name. */
    protected readonly query = signal<string | null>(null);

    /** The rows the sortable table renders: filtered by the search text, each with one sort key per locale. */
    protected readonly tableRows = computed<readonly ClassificationTableRow[]>(() => {
        const needle = (this.query() ?? "").trim().toLowerCase();

        return this.store
            .rows()
            .filter((row) => needle === "" || this.matches(row, needle))
            .map((row) => ({
                ...row,
                ...Object.fromEntries(this.store.locales.map((locale) => [`name_${locale}`, row.names[locale] ?? ""])),
            }));
    });

    /** The search field's placeholder. */
    protected readonly searchPlaceholder = $localize`:@@classifications.admin.searchPlaceholder:Filter classifications...`;

    /** The search field's submit label. */
    protected readonly searchLabel = $localize`:@@classifications.admin.search:Filter`;

    /** The search field's clear label. */
    protected readonly clearLabel = $localize`:@@classifications.admin.clearFilter:Clear filter`;

    /** The line shown when the filter matches no classification. */
    protected readonly noMatches = $localize`:@@classifications.admin.noMatches:No classifications match the filter.`;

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
     * The sort key of a locale's name column.
     * @param locale the locale
     * @returns the row property to sort by
     */
    protected localeSortKey(locale: string): string {
        return `name_${locale}`;
    }

    /**
     * A row's "Applies to" cell (CLD-18): its entity types by shown name, or
     * "All" when it has none.
     * @param row the row
     * @returns the cell's items
     */
    protected appliesTo(row: ClassificationRow): string[] {
        return row.entityTypes.length === 0
            ? [$localize`:@@classifications.admin.allEntityTypes:All`]
            : row.entityTypes.map((name) => nameDisplay(name));
    }

    /** Open the routed editor for a new classification (CLD-08). */
    protected openCreate(): void {
        this.store.dismissError();
        void this.router.navigate([{ outlets: { editor: ["classification", "create"] } }]);
    }

    /**
     * Open the routed editor for a row's rename (CLD-09).
     * @param row the row
     */
    protected openRename(row: ClassificationRow): void {
        this.store.dismissError();
        void this.router.navigate([{ outlets: { editor: ["classification", "edit", row.name] } }]);
    }

    /**
     * Whether a row matches the search text (7.71): the internal name or any
     * localized name contains it, ignoring case.
     * @param row the row
     * @param needle the lower-cased search text
     * @returns whether the row matches
     */
    private matches(row: ClassificationRow, needle: string): boolean {
        return (
            row.name.toLowerCase().includes(needle) ||
            Object.values(row.names).some((name) => name.toLowerCase().includes(needle))
        );
    }
}
