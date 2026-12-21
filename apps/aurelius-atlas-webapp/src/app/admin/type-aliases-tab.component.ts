import { ChangeDetectionStrategy, Component, computed, inject, signal } from "@angular/core";
import { Router } from "@angular/router";
import { SearchField, SortableTable, TableColumn, TableRow } from "aurelius-atlas-ui";

import { TypeAliasesStore } from "../search/meta/type-aliases.store";
import { nameDisplay } from "../search/meta/type-display";

/** One row of the sortable table: the alias entry. */
type TypeAliasTableRow = Record<string, unknown> & {
    readonly guid: string;
    readonly typeName: string;
    readonly typeDisplay: string;
    readonly alias: string;
};

/**
 * The Type aliases tab (7.73, TAL-02..TAL-05, TAL-10): the tenant's curated
 * alias vocabulary. The search field filters the table as the person types;
 * the table sorts by base type and alias. New type alias and the alias link
 * navigate the `editor` aux outlet to the routed type alias editor; Delete
 * lives in the editor.
 */
@Component({
    imports: [SearchField, SortableTable, TableColumn, TableRow],
    selector: "aurelius-atlas-webapp-type-aliases-tab",
    templateUrl: "./type-aliases-tab.component.html",
    styleUrl: "./type-aliases-tab.component.scss",
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class TypeAliasesTab {
    private readonly router = inject(Router);

    protected readonly store = inject(TypeAliasesStore);

    /** The search text filtering the table (7.73): matches the alias text, ignoring case. */
    protected readonly query = signal<string | null>(null);

    /** The rows the sortable table renders: filtered by the search text. */
    protected readonly tableRows = computed<readonly TypeAliasTableRow[]>(() => {
        const needle = (this.query() ?? "").trim().toLowerCase();

        return this.store
            .aliases()
            .filter(
                (entry) =>
                    needle === "" ||
                    entry.alias.toLowerCase().includes(needle) ||
                    entry.typeName.toLowerCase().includes(needle) ||
                    nameDisplay(entry.typeName).toLowerCase().includes(needle),
            )
            .map((entry) => ({
                guid: entry.guid,
                typeName: entry.typeName,
                typeDisplay: nameDisplay(entry.typeName),
                alias: entry.alias,
            }));
    });

    /** The search field's placeholder. */
    protected readonly searchPlaceholder = $localize`:@@admin.typeAliases.searchPlaceholder:Filter type aliases...`;

    /** The search field's submit label. */
    protected readonly searchLabel = $localize`:@@admin.typeAliases.search:Filter`;

    /** The search field's clear label. */
    protected readonly clearLabel = $localize`:@@admin.typeAliases.clearFilter:Clear filter`;

    /** The line shown when the filter matches no alias. */
    protected readonly noMatches = $localize`:@@admin.typeAliases.noMatches:No type aliases match the filter.`;

    constructor() {
        this.store.ensureLoaded();
    }

    /** Open the routed editor for a new type alias. */
    protected openCreate(): void {
        void this.router.navigate([{ outlets: { editor: ["type-alias", "create"] } }]);
    }

    /**
     * Open the routed editor for an alias entry.
     * @param guid the alias entry's GUID
     */
    protected openEdit(guid: string): void {
        void this.router.navigate([{ outlets: { editor: ["type-alias", "edit", guid] } }]);
    }
}
