import { Component, signal } from "@angular/core";
import { ComponentFixture, TestBed } from "@angular/core/testing";
import { FormsModule } from "@angular/forms";
import { faSortAlphaDown, faSortAlphaUp, type IconDefinition } from "@fortawesome/free-solid-svg-icons";
import { CardSortOption, DetailsCardSection } from "./details-card-section.component";
import { TableColumn, TableRow } from "../sortable-table/table-column";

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

/** A caller-owned table: headers and cells are content, not section models. */
@Component({
    imports: [DetailsCardSection, TableColumn, TableRow],
    template: `
        <aurelius-atlas-ui-details-card-section
            title="Relationships"
            viewMode="table"
            [rows]="rows()"
            [count]="rows().length"
            [sortOptions]="options"
            [allLoaded]="allLoaded()"
            [loading]="loading()"
            tableCaption="Related entities"
            tableLabel="Related entities table"
            (nextPage)="pages.set(pages() + 1)"
        >
            <ng-template aurelius-atlas-ui-table-column>Name</ng-template>
            <ng-template aurelius-atlas-ui-table-column>Type</ng-template>
            <ng-template aurelius-atlas-ui-table-row let-row>
                <th scope="row">{{ row.name }}</th>
                <td>{{ row.type }}</td>
            </ng-template>
        </aurelius-atlas-ui-details-card-section>
    `,
})
class TableHost {
    readonly options: CardSortOption[] = [{ key: "relevance", label: "Relevance" }];
    readonly rows = signal<TableRowData[]>([
        { name: "gene_symbol", type: "Data Element" },
        { name: "assembly", type: "Data Element" },
    ]);
    readonly allLoaded = signal(false);
    readonly loading = signal(false);
    readonly pages = signal(0);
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
        expect(normalize(withTable.nativeElement.querySelector("tbody th")?.textContent)).toBe("gene_symbol");
        expect(normalize(withTable.nativeElement.querySelector("tbody td")?.textContent)).toBe("Data Element");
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

        withTable.componentInstance.rows.set([{ name: "variant_pos", type: "Data Element" }]);
        withTable.componentInstance.allLoaded.set(true);
        withTable.detectChanges();
        await withTable.whenStable();
        expect(root.querySelectorAll("tbody tr")).toHaveLength(1);
        expect(root.querySelector("aurelius-atlas-ui-infinite-scroll-container button")).toBeNull();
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
