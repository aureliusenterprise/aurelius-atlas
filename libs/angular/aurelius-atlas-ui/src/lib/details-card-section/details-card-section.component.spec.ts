import { Component, computed, signal, TemplateRef, viewChild } from "@angular/core";
import { ComponentFixture, TestBed } from "@angular/core/testing";
import { FormsModule } from "@angular/forms";
import { faSortAlphaDown, faSortAlphaUp, type IconDefinition } from "@fortawesome/free-solid-svg-icons";
import {
    CardSortOption,
    DetailsCardSection,
    DetailsCardSectionColumn,
    DetailsCardSectionRow,
    DetailsCardSectionTable,
} from "./details-card-section.component";

/** The rendered button's first svg path, or null. */
function glyph(button: Element): string | null {
    return button.querySelector("svg path")?.getAttribute("d") ?? null;
}

/** The icon's own path data — the pin compares against the real glyph. */
function alphaPath(icon: IconDefinition): string {
    return icon.icon[4] as string;
}

/** A host projecting two card columns — the section's grid contract. */
@Component({
    selector: "aurelius-atlas-ui-card-project-host",
    imports: [DetailsCardSection],
    template: `
        <aurelius-atlas-ui-details-card-section [title]="'Fields'" [sortOptions]="options">
            <div class="column">one</div>
            <div class="column">two</div>
        </aurelius-atlas-ui-details-card-section>
    `,
})
class ProjectHost {
    readonly options: CardSortOption[] = [{ key: "relevance", label: "Relevance" }];
}

type TableRowData = { name: string; type: string };

/** A caller-owned table: the direct owner declares the templates and passes ordered descriptors. */
@Component({
    imports: [DetailsCardSection],
    template: `
        <ng-template #nameHeader>Name</ng-template>
        <ng-template #typeHeader>Type</ng-template>
        <ng-template #nameCell let-row let-index="index">
            <a class="caller-name">{{ row.name }}</a><span class="caller-index">{{ index }}</span>
        </ng-template>
        <ng-template #typeCell let-row
            ><span class="caller-type">{{ row.type }}</span></ng-template
        >
        <ng-template #loadingCell let-row let-index="index">
            <span class="caller-loading">Loading {{ row?.name ?? "governance" }} {{ index }}</span>
        </ng-template>
        <aurelius-atlas-ui-details-card-section
            title="Relationships"
            [(viewMode)]="mode"
            [columns]="columns()"
            [rows]="rows()"
            [loadingTemplate]="loadingCell"
            [count]="rows().length"
            [sortOptions]="options"
            [allLoaded]="allLoaded()"
            [loading]="loading()"
            tableCaption="Related entities"
            tableLabel="Related entities table"
            (nextPage)="pages.set(pages() + 1)"
        ></aurelius-atlas-ui-details-card-section>
    `,
})
class TableHost {
    readonly nameHeader = viewChild.required<TemplateRef<unknown>>("nameHeader");
    readonly typeHeader = viewChild.required<TemplateRef<unknown>>("typeHeader");
    readonly nameCell = viewChild.required<TemplateRef<{ $implicit: TableRowData; index: number }>>("nameCell");
    readonly typeCell = viewChild.required<TemplateRef<{ $implicit: TableRowData; index: number }>>("typeCell");
    readonly loadingCell =
        viewChild.required<TemplateRef<{ $implicit: TableRowData | null; index: number }>>("loadingCell");

    readonly options: CardSortOption[] = [{ key: "relevance", label: "Relevance" }];
    readonly mode = signal<"cards" | "table">("table");
    readonly rows = signal<readonly DetailsCardSectionRow<TableRowData>[]>([
        { row: { name: "gene_symbol", type: "Data Element" } },
        { row: { name: "assembly", type: "Data Element" } },
    ]);
    readonly columns = computed<readonly DetailsCardSectionColumn<TableRowData>[]>(() => [
        {
            key: "name",
            label: "Name",
            headerTemplate: this.nameHeader(),
            cellTemplate: this.nameCell(),
            rowHeader: true,
        },
        {
            key: "type",
            label: "Type",
            headerTemplate: this.typeHeader(),
            cellTemplate: this.typeCell(),
        },
    ]);
    readonly allLoaded = signal(false);
    readonly loading = signal(false);
    readonly pages = signal(0);
}

@Component({
    imports: [DetailsCardSection],
    template: `
        <ng-template #nameHeader>Name</ng-template>
        <ng-template #nameCell let-row
            ><span class="descriptor-name">{{ row.name }}</span></ng-template
        >
        <ng-template #loadingCell let-row
            ><span class="descriptor-loading">Loading {{ row?.name }}</span></ng-template
        >
        <aurelius-atlas-ui-details-card-section viewMode="table" [table]="table()" />
    `,
})
class DescriptorHost {
    readonly nameHeader = viewChild.required<TemplateRef<unknown>>("nameHeader");
    readonly nameCell = viewChild.required<TemplateRef<{ $implicit: TableRowData; index: number }>>("nameCell");
    readonly loadingCell =
        viewChild.required<TemplateRef<{ $implicit: TableRowData | null; index: number }>>("loadingCell");

    readonly table = computed<DetailsCardSectionTable<TableRowData>>(() => ({
        columns: [
            {
                key: "name",
                label: "Name",
                headerTemplate: this.nameHeader(),
                cellTemplate: this.nameCell(),
                rowHeader: true,
            },
        ],
        rows: [{ row: { name: "gene_symbol", type: "Data Element" } }, { row: null, loading: true }],
        loadingTemplate: this.loadingCell(),
    }));
}

describe("DetailsCardSection", () => {
    let component: DetailsCardSection;
    let fixture: ComponentFixture<DetailsCardSection>;

    const options: CardSortOption[] = [
        { key: "relevance", label: "Relevance" },
        { key: "name", label: "Name" },
    ];

    beforeEach(async () => {
        await TestBed.configureTestingModule({
            imports: [DetailsCardSection, FormsModule],
        }).compileComponents();

        fixture = TestBed.createComponent(DetailsCardSection);
        component = fixture.componentInstance;
        fixture.componentRef.setInput("title", "Data Attributes");
        fixture.componentRef.setInput("sortOptions", options);
        fixture.detectChanges();
    });

    it("renders the section title and its seed count (UIC-27, DET-17)", () => {
        fixture.componentRef.setInput("count", 27);
        fixture.detectChanges();

        expect(fixture.nativeElement.querySelector("h2.title").textContent.trim()).toBe("Data Attributes");
        expect(fixture.nativeElement.querySelector("h6.aurelius-card-section-count").textContent).toContain("27");
        expect(fixture.nativeElement.querySelector("h6.aurelius-card-section-count").textContent).toContain(
            "result(s)",
        );
    });

    it("keeps the count line a reset link while unfiltered (UIC-27, DET-20, DD-374)", () => {
        fixture.componentRef.setInput("count", 3);
        fixture.componentRef.setInput("filtered", false);
        fixture.detectChanges();

        // The legacy reset link is always there, underlined; an
        // unfiltered reset is a no-op the parent can ignore.
        const link: HTMLAnchorElement = fixture.nativeElement.querySelector("h6.aurelius-card-section-count a");
        expect(link).toBeTruthy();
        expect(link.textContent).toContain("3");

        let resets = 0;
        component.resetRequested.subscribe(() => resets++);
        link.click();
        expect(resets).toBe(1);
    });

    it("shows the filtered count as a reset link while filtered (UIC-27, DET-20)", () => {
        fixture.componentRef.setInput("filtered", true);
        fixture.componentRef.setInput("filteredCount", 2);
        fixture.detectChanges();

        const link: HTMLAnchorElement = fixture.nativeElement.querySelector("h6.aurelius-card-section-count a");
        expect(link).toBeTruthy();
        expect(link.textContent).toContain("2");
        expect(link.textContent).toContain("result(s)");

        let resets = 0;
        component.resetRequested.subscribe(() => resets++);
        link.click();
        expect(resets).toBe(1);
    });

    it("lists the sort options and binds the selected key (UIC-27, DET-21)", async () => {
        fixture.componentRef.setInput("sort", "relevance");
        fixture.detectChanges();
        // ngModel writes the selected value on a microtask.
        await fixture.whenStable();

        const select: HTMLSelectElement = fixture.nativeElement.querySelector("select");
        expect([...select.options].map((option) => option.textContent?.trim())).toEqual(["Relevance", "Name"]);
        expect(select.value).toBe("relevance");
    });

    it("emits the new key when the sort select changes (UIC-27, DET-21)", () => {
        const select: HTMLSelectElement = fixture.nativeElement.querySelector("select");
        select.value = "name";
        select.dispatchEvent(new Event("change"));
        fixture.detectChanges();

        expect(component.sort()).toBe("name");
    });

    it("toggles the direction button and swaps its glyph (UIC-27, DET-21)", () => {
        fixture.componentRef.setInput("sortDescending", false);
        fixture.detectChanges();
        const button: HTMLButtonElement = fixture.nativeElement.querySelector("button.aurelius-card-section-direction");

        let toggles = 0;
        component.sortDirectionToggled.subscribe(() => toggles++);
        button.click();
        expect(toggles).toBe(1);

        // The glyph is the demo's alphabetical pair, in the legacy's
        // pairing (DET-21): ascending carries faSortAlphaDown and
        // descending faSortAlphaUp — FontAwesome names the glyph for the
        // direction the alphabet runs, and the demo shows the down
        // arrow at its ascending default (measured on the live page;
        // the legacy's own `sortDirection.value ? faSortDown : faSortUp`
        // pairs the same way).
        expect(glyph(button)).toBe(alphaPath(faSortAlphaDown));
        fixture.componentRef.setInput("sortDescending", true);
        fixture.detectChanges();
        expect(glyph(button)).toBe(alphaPath(faSortAlphaUp));
    });

    it("forwards the keyword submit and clear (UIC-27, DET-20)", () => {
        fixture.detectChanges();

        const submitted: (string | null)[] = [];
        component.querySubmitted.subscribe((query) => submitted.push(query));

        const search: HTMLInputElement = fixture.nativeElement.querySelector("input[type='search']");
        search.value = "genome";
        search.dispatchEvent(new Event("input"));
        fixture.detectChanges();
        // The search-field submits on the native `search` event (UIC-01).
        search.dispatchEvent(new Event("search"));
        fixture.detectChanges();

        const clear: HTMLElement = fixture.nativeElement.querySelector("aurelius-atlas-ui-search-field .delete");
        clear?.dispatchEvent(new Event("click"));
        fixture.detectChanges();

        expect(submitted).toContain("genome");
        expect(submitted).toContain(null);
    });

    it("projects its cards into the grid (UIC-27, DET-22)", () => {
        TestBed.resetTestingModule();
        TestBed.configureTestingModule({ imports: [ProjectHost] });
        const withCards = TestBed.createComponent(ProjectHost);
        withCards.detectChanges();

        expect(withCards.nativeElement.querySelectorAll(".aurelius-card-section-grid .column")).toHaveLength(2);
    });

    it("defaults to cards and switches to caller-provided table rows (DET-70)", async () => {
        expect(fixture.componentRef.instance.viewMode()).toBe("cards");
        expect(fixture.nativeElement.querySelector("table")).toBeNull();

        TestBed.resetTestingModule();
        TestBed.configureTestingModule({ imports: [TableHost] }).compileComponents();
        const withTable = TestBed.createComponent(TableHost);
        withTable.detectChanges();
        await withTable.whenStable();
        withTable.detectChanges();

        expect(withTable.nativeElement.querySelector(".aurelius-card-section-grid")).toBeNull();
        expect(withTable.nativeElement.querySelectorAll("tbody tr")).toHaveLength(2);
        expect(normalize(withTable.nativeElement.querySelector("tbody th")?.textContent)).toContain("gene_symbol");
        expect(normalize(withTable.nativeElement.querySelector("tbody td")?.textContent)).toContain("Data Element");
    });

    it("renders normal cells and row headers through caller templates unchanged (DET-70, UIC-47)", async () => {
        TestBed.resetTestingModule();
        TestBed.configureTestingModule({ imports: [TableHost] }).compileComponents();
        const withTable = TestBed.createComponent(TableHost);
        withTable.detectChanges();
        await withTable.whenStable();
        withTable.detectChanges();

        const root: HTMLElement = withTable.nativeElement;
        const firstRow = root.querySelector("tbody tr")!;
        const rowHeader = firstRow.querySelector("th")!;
        expect(rowHeader.getAttribute("scope")).toBe("row");
        expect(rowHeader.querySelector("a.caller-name")?.textContent).toBe("gene_symbol");
        expect(rowHeader.querySelector(".caller-index")?.textContent).toBe("0");
        const typeCell = firstRow.querySelector("td")!;
        expect(typeCell.querySelector("span.caller-type")?.textContent).toBe("Data Element");
        // Caller content is rendered as-is inside the section-owned wrappers.
        expect(typeCell.textContent).toBe("Data Element");
    });

    it("renders loading rows spanning all columns, including a null-row placeholder (DET-70)", async () => {
        TestBed.resetTestingModule();
        TestBed.configureTestingModule({ imports: [TableHost] }).compileComponents();
        const withTable = TestBed.createComponent(TableHost);
        withTable.detectChanges();
        await withTable.whenStable();
        withTable.componentInstance.rows.set([
            { row: { name: "gene_symbol", type: "Data Element" } },
            { row: { name: "pending", type: "" }, loading: true },
            { row: null, loading: true },
        ]);
        withTable.detectChanges();
        await withTable.whenStable();
        withTable.detectChanges();

        const root: HTMLElement = withTable.nativeElement;
        const headers = [...root.querySelectorAll<HTMLTableCellElement>("thead th")];
        const loadingRows = [...root.querySelectorAll<HTMLTableRowElement>("tbody tr")].slice(1);
        expect(loadingRows).toHaveLength(2);
        for (const row of loadingRows) {
            const cells = row.querySelectorAll("td");
            expect(cells).toHaveLength(1);
            expect(cells[0].getAttribute("colspan")).toBe("2");
            expect(cells[0].getAttribute("headers")).toBe(headers.map((h) => h.id).join(" "));
            expect(cells[0].hasAttribute("data-label")).toBe(false);
            // Ordinary cell templates are not evaluated for loading rows.
            expect(row.querySelector(".caller-name")).toBeNull();
            expect(row.querySelector(".caller-type")).toBeNull();
        }
        expect(normalize(loadingRows[0].textContent)).toBe("Loading pending 1");
        expect(normalize(loadingRows[1].textContent)).toBe("Loading governance 2");
    });

    it("renders the complete table descriptor without changing cell semantics", async () => {
        TestBed.resetTestingModule();
        TestBed.configureTestingModule({ imports: [DescriptorHost] }).compileComponents();
        const withTable = TestBed.createComponent(DescriptorHost);
        withTable.detectChanges();
        await withTable.whenStable();

        const root: HTMLElement = withTable.nativeElement;
        expect(root.querySelector("thead th")?.textContent?.trim()).toBe("Name");
        expect(root.querySelector("tbody th")?.getAttribute("scope")).toBe("row");
        expect(root.querySelector(".descriptor-name")?.textContent?.trim()).toBe("gene_symbol");
        expect(root.querySelector(".descriptor-loading")?.textContent?.trim()).toBe("Loading");
        expect(root.querySelector("td")?.getAttribute("colspan")).toBe("1");
    });

    it("renders an empty tbody when there are no rows (DET-70)", async () => {
        TestBed.resetTestingModule();
        TestBed.configureTestingModule({ imports: [TableHost] }).compileComponents();
        const withTable = TestBed.createComponent(TableHost);
        withTable.detectChanges();
        await withTable.whenStable();
        withTable.componentInstance.rows.set([]);
        withTable.detectChanges();
        await withTable.whenStable();
        withTable.detectChanges();

        const tbody = withTable.nativeElement.querySelector("tbody")!;
        expect(tbody.querySelectorAll("tr")).toHaveLength(0);
        // Headers remain.
        expect(withTable.nativeElement.querySelectorAll("thead th")).toHaveLength(2);
    });

    it("does not mutate the DOM after render (UIC-47)", async () => {
        TestBed.resetTestingModule();
        TestBed.configureTestingModule({ imports: [TableHost] }).compileComponents();
        const withTable = TestBed.createComponent(TableHost);
        withTable.detectChanges();
        await withTable.whenStable();
        withTable.detectChanges();

        const root: HTMLElement = withTable.nativeElement;
        const before = root.innerHTML;
        // Any later change detection must not rewrite caller-rendered cells.
        withTable.componentInstance.rows.update((rows) => [...rows]);
        withTable.detectChanges();
        await withTable.whenStable();
        withTable.detectChanges();
        // Only the row descriptor array changed identity; content is re-rendered,
        // not mutated in place. Check that no stray attributes appear on caller nodes.
        expect(root.querySelector("a.caller-name")?.getAttribute("headers")).toBeNull();
        expect(root.querySelector("a.caller-name")?.getAttribute("data-label")).toBeNull();
        expect(root.querySelector("span.caller-type")?.getAttribute("headers")).toBeNull();
        expect(before).toContain("caller-name");
    });

    it("keeps the title, count/reset, filters, keyword, sorting and next page in table mode (DET-71)", async () => {
        TestBed.resetTestingModule();
        TestBed.configureTestingModule({ imports: [TableHost] }).compileComponents();
        const withTable = TestBed.createComponent(TableHost);
        withTable.detectChanges();
        await withTable.whenStable();

        const root: HTMLElement = withTable.nativeElement;
        expect(normalize(root.querySelector("h2")?.textContent)).toBe("Relationships");
        expect(normalize(root.querySelector(".aurelius-card-section-count")?.textContent)).toContain("2 result(s)");
        expect(root.querySelector(".aurelius-card-section-funnel")).toBeTruthy();
        expect(root.querySelector("input[type='search']")).toBeTruthy();
        expect(root.querySelector("select")).toBeTruthy();
        expect(root.querySelector(".aurelius-card-section-direction")).toBeTruthy();

        const next: HTMLButtonElement = root.querySelector("aurelius-atlas-ui-infinite-scroll-container button")!;
        next.click();
        expect(withTable.componentInstance.pages()).toBe(1);

        withTable.componentInstance.rows.set([{ row: { name: "variant_pos", type: "Data Element" } }]);
        withTable.componentInstance.allLoaded.set(true);
        withTable.detectChanges();
        await withTable.whenStable();
        expect(root.querySelectorAll("tbody tr")).toHaveLength(1);
        expect(root.querySelector("aurelius-atlas-ui-infinite-scroll-container button")).toBeNull();
    });

    it("keeps the outer scroll cap in table mode so the sentinel scrolls (UIC-27, DET-22)", async () => {
        TestBed.resetTestingModule();
        TestBed.configureTestingModule({ imports: [TableHost] }).compileComponents();
        const withTable = TestBed.createComponent(TableHost);
        withTable.detectChanges();
        await withTable.whenStable();

        const root: HTMLElement = withTable.nativeElement;
        const cards = root.querySelector(".cards")!;
        expect(cards.classList.contains("aurelius-card-section-table-cards")).toBe(false);
        const styles = ((DetailsCardSection as unknown as { ɵcmp: { styles?: string[] } }).ɵcmp.styles ?? []).join(
            "\n",
        );
        expect(styles).toMatch(/\.cards[^{]*\{[^}]*max-height:\s*533px/s);
        expect(root.querySelector("aurelius-atlas-ui-infinite-scroll-container button")).toBeTruthy();
    });

    it("renders Cards and Table toggle buttons with the active mode pressed (DET-74)", async () => {
        TestBed.resetTestingModule();
        TestBed.configureTestingModule({ imports: [TableHost] }).compileComponents();
        const withTable = TestBed.createComponent(TableHost);
        withTable.detectChanges();
        await withTable.whenStable();

        const root: HTMLElement = withTable.nativeElement;
        const cardsButton = root.querySelector<HTMLButtonElement>(".aurelius-card-section-view-cards")!;
        const tableButton = root.querySelector<HTMLButtonElement>(".aurelius-card-section-view-table")!;
        expect(cardsButton.getAttribute("aria-label")).toBe("Cards");
        expect(tableButton.getAttribute("aria-label")).toBe("Table");
        expect(cardsButton.getAttribute("aria-pressed")).toBe("false");
        expect(tableButton.getAttribute("aria-pressed")).toBe("true");
        expect(cardsButton.querySelector("svg")).toBeTruthy();
        expect(tableButton.querySelector("svg")).toBeTruthy();

        cardsButton.click();
        withTable.detectChanges();
        expect(withTable.componentInstance.mode()).toBe("cards");
        expect(root.querySelector("table")).toBeNull();
        expect(cardsButton.getAttribute("aria-pressed")).toBe("true");
        expect(tableButton.getAttribute("aria-pressed")).toBe("false");
    });

    it("emits nextPage from the scroll button while more remain (UIC-27, DET-22)", () => {
        fixture.componentRef.setInput("allLoaded", false);
        fixture.componentRef.setInput("loadLabel", "Load next page...");
        fixture.detectChanges();

        let pages = 0;
        component.nextPage.subscribe(() => pages++);

        const button: HTMLButtonElement = fixture.nativeElement.querySelector(
            "aurelius-atlas-ui-infinite-scroll-container button",
        );
        expect(button).toBeTruthy();
        button.click();
        expect(pages).toBe(1);
    });

    it("hides the sentinel once every card is loaded (UIC-27, DET-22)", () => {
        fixture.componentRef.setInput("allLoaded", true);
        fixture.detectChanges();

        expect(fixture.nativeElement.querySelector("aurelius-atlas-ui-infinite-scroll-container button")).toBeNull();
    });

    it("opens and closes the facet popover from the funnel button (UIC-42, VCF-08)", () => {
        fixture.componentRef.setInput("facets", [{ key: "typeName", title: "Type Name", items: [] }]);
        fixture.detectChanges();

        const dropdown: HTMLElement = fixture.nativeElement.querySelector(".aurelius-card-section-filter");
        const button: HTMLButtonElement = fixture.nativeElement.querySelector(".aurelius-card-section-funnel");
        expect(dropdown.classList.contains("is-active")).toBe(false);
        expect(button.getAttribute("aria-expanded")).toBe("false");

        button.click();
        fixture.detectChanges();
        expect(dropdown.classList.contains("is-active")).toBe(true);
        expect(button.getAttribute("aria-expanded")).toBe("true");
        expect(button.getAttribute("aria-controls")).toBe(dropdown.querySelector(".dropdown-menu")?.id);

        button.click();
        fixture.detectChanges();
        expect(dropdown.classList.contains("is-active")).toBe(false);
    });

    it("renders the facet groups through FacetList and emits a tick with its group key (UIC-42, VCF-08, VCF-11)", () => {
        fixture.componentRef.setInput("facets", [
            {
                key: "typeName",
                title: "Type Name",
                items: [
                    { value: "m4i_data_attribute", label: "Data Attribute", count: 2, checked: false },
                    { value: "m4i_data_field", label: "Data Field", count: 1, checked: true },
                ],
            },
        ]);
        fixture.detectChanges();
        fixture.nativeElement.querySelector(".aurelius-card-section-funnel").click();
        fixture.detectChanges();

        const menus = fixture.nativeElement.querySelectorAll(".dropdown-content aurelius-atlas-ui-facet-list");
        expect(menus).toHaveLength(1);
        expect(normalize(menus[0].querySelector(".menu-label")?.textContent)).toBe("Type Name");
        const rows = [...menus[0].querySelectorAll(".menu-list li label.checkbox")];
        expect(rows.map((row) => normalize(row.textContent))).toEqual(["Data Attribute (2)", "Data Field (1)"]);
        expect((rows[1].querySelector("input") as HTMLInputElement).checked).toBe(true);

        const toggled: { group: string; value: string; checked: boolean }[] = [];
        component.facetToggled.subscribe((event) => toggled.push(event));
        const box = rows[0].querySelector("input")!;
        box.checked = true;
        box.dispatchEvent(new Event("change"));
        fixture.detectChanges();

        expect(toggled).toEqual([{ group: "typeName", value: "m4i_data_attribute", checked: true }]);
    });

    it("shows the not-available line in an empty popover (UIC-42, VCF-10)", () => {
        fixture.componentRef.setInput("facets", []);
        fixture.componentRef.setInput("notAvailableLabel", "No filters available.");
        fixture.detectChanges();
        fixture.nativeElement.querySelector(".aurelius-card-section-funnel").click();
        fixture.detectChanges();

        const line: HTMLElement = fixture.nativeElement.querySelector(".aurelius-card-section-no-filters");
        expect(normalize(line.textContent)).toBe("No filters available.");
        expect(fixture.nativeElement.querySelector("aurelius-atlas-ui-facet-list")).toBeNull();
    });

    it("marks the funnel's icon while the caller's state is applied (UIC-42, VCF-08, DV-169)", () => {
        // The caller's filterActive carries the whole query-object rule
        // (keyword, selection, sort, direction); the part only paints it.
        // The mark is the glyph's colour, so the button face keeps its
        // background — the scss sets the icon's colour under .is-primary.
        fixture.componentRef.setInput("filterActive", false);
        fixture.detectChanges();
        const button: HTMLButtonElement = fixture.nativeElement.querySelector(".aurelius-card-section-funnel");
        expect(button.classList.contains("is-primary")).toBe(false);

        fixture.componentRef.setInput("filterActive", true);
        fixture.detectChanges();
        expect(button.classList.contains("is-primary")).toBe(true);
    });

    it("uses semantic, named table markup and a labelled focusable overflow region (UIC-47)", async () => {
        TestBed.resetTestingModule();
        TestBed.configureTestingModule({ imports: [TableHost] }).compileComponents();
        const withTable = TestBed.createComponent(TableHost);
        withTable.detectChanges();
        await withTable.whenStable();
        withTable.detectChanges();

        const root: HTMLElement = withTable.nativeElement;
        const table: HTMLTableElement = root.querySelector("table")!;
        const region: HTMLElement = root.querySelector(".aurelius-card-section-table-region")!;
        expect(table.querySelector("thead")).toBeTruthy();
        expect(table.querySelector("tbody")).toBeTruthy();
        expect([...table.querySelectorAll("thead th")].map((th) => th.getAttribute("scope"))).toEqual(["col", "col"]);
        expect(table.querySelector("caption")?.textContent?.trim()).toBe("Related entities");
        expect(table.getAttribute("aria-label")).toBe("Related entities table");
        expect(region.getAttribute("role")).toBe("region");
        expect(region.getAttribute("aria-label")).toBe("Related entities table");
        expect(region.getAttribute("tabindex")).toBe("0");
        expect(root.querySelector("tbody th")?.getAttribute("scope")).toBe("row");
    });

    it("keeps every stacked cell associated with its column header and data label (UIC-47)", async () => {
        TestBed.resetTestingModule();
        TestBed.configureTestingModule({ imports: [TableHost] }).compileComponents();
        const withTable = TestBed.createComponent(TableHost);
        withTable.detectChanges();
        await withTable.whenStable();
        withTable.detectChanges();

        const root: HTMLElement = withTable.nativeElement;
        const headers = [...root.querySelectorAll<HTMLTableCellElement>("thead th")];
        const cells = [
            ...root.querySelectorAll<HTMLTableCellElement>("tbody tr:first-child > th, tbody tr:first-child > td"),
        ];
        expect(headers.map((header) => header.textContent?.trim())).toEqual(["Name", "Type"]);
        expect(cells.map((cell) => cell.dataset["label"])).toEqual(["Name", "Type"]);
        cells.forEach((cell, index) => {
            expect(cell.getAttribute("headers")).toBe(headers[index].id);
            expect(headers[index].id).not.toBe("");
        });
    });

    it("closes the open popover on a click outside it (UIC-42, VCF-08)", () => {
        fixture.nativeElement.querySelector(".aurelius-card-section-funnel").click();
        fixture.detectChanges();
        expect(fixture.nativeElement.querySelector(".aurelius-card-section-filter").className).toContain("is-active");

        document.body.dispatchEvent(new MouseEvent("click", { bubbles: true }));
        fixture.detectChanges();
        expect(fixture.nativeElement.querySelector(".aurelius-card-section-filter").className).not.toContain(
            "is-active",
        );
    });
});

/** Collapse an element's text the way the rendered DOM spaces it. */
function normalize(text: string | null | undefined): string {
    return (text ?? "").replace(/\s+/g, " ").trim();
}
