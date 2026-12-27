import { ChangeDetectionStrategy, Component, TemplateRef, viewChild } from "@angular/core";
import { TestBed } from "@angular/core/testing";
import { DetailsCardSection, DetailsCardSectionColumn, DetailsCardSectionRow } from "aurelius-atlas-ui";

import { GOV_QUALITY_TABLE_COLUMNS, GovQualityTableRow, govQualityTableRows } from "./gov-quality-table-row.component";
import type { GovQualityRow } from "./gov-quality.store";

import { normalize } from "../../../../testing/dom";

const COMPLIANT: GovQualityRow = {
    guid: "r1",
    name: "Person has a name",
    description: "A name is stored.",
    dimension: "COMPLETENESS",
    ruleType: "COLUMN",
    compliant: true,
};
const BROKEN: GovQualityRow = {
    guid: "r2",
    name: "Person has an email address",
    description: "",
    dimension: "accuracy",
    ruleType: "TABLE",
    compliant: false,
};
const UNVERDICTED: GovQualityRow = {
    guid: "r3",
    name: "Person has a role",
    description: "",
    dimension: "",
    ruleType: "",
    compliant: null,
};

/**
 * The direct owner of the section: it declares every template and passes ordered descriptors.
 * The adapter is only mounted inside those caller-owned cell templates.
 */
@Component({
    imports: [DetailsCardSection, GovQualityTableRow],
    template: `
        <ng-template #nameHeader>Name</ng-template>
        <ng-template #ruleTypeHeader>Rule type</ng-template>
        <ng-template #descriptionHeader>Description</ng-template>
        <ng-template #dimensionHeader>Dimension</ng-template>
        <ng-template #complianceHeader>Compliance</ng-template>
        <ng-template #nameCell let-row>
            <aurelius-atlas-webapp-gov-quality-table-row column="name" [row]="row" (ruleClicked)="lastRule = $event" />
        </ng-template>
        <ng-template #ruleTypeCell let-row>
            <aurelius-atlas-webapp-gov-quality-table-row column="ruleType" [row]="row" />
        </ng-template>
        <ng-template #descriptionCell let-row>
            <aurelius-atlas-webapp-gov-quality-table-row column="description" [row]="row" />
        </ng-template>
        <ng-template #dimensionCell let-row>
            <aurelius-atlas-webapp-gov-quality-table-row column="dimension" [row]="row" />
        </ng-template>
        <ng-template #complianceCell let-row>
            <aurelius-atlas-webapp-gov-quality-table-row column="compliance" [row]="row" />
        </ng-template>
        <ng-template #loadingCell let-row let-index="index">
            <span class="gov-loading">Loading more results {{ row === null ? "empty" : row.name }} {{ index }}</span>
        </ng-template>
        <aurelius-atlas-ui-details-card-section
            viewMode="table"
            [columns]="columns()"
            [rows]="rows()"
            [loadingTemplate]="loadingCell"
            tableCaption="Governance Quality Rules"
            tableLabel="Governance Quality Rules"
        />
    `,
    changeDetection: ChangeDetectionStrategy.OnPush,
})
class Host {
    readonly nameHeader = viewChild.required<TemplateRef<unknown>>("nameHeader");
    readonly ruleTypeHeader = viewChild.required<TemplateRef<unknown>>("ruleTypeHeader");
    readonly descriptionHeader = viewChild.required<TemplateRef<unknown>>("descriptionHeader");
    readonly dimensionHeader = viewChild.required<TemplateRef<unknown>>("dimensionHeader");
    readonly complianceHeader = viewChild.required<TemplateRef<unknown>>("complianceHeader");
    readonly nameCell = viewChild.required<TemplateRef<{ $implicit: GovQualityRow; index: number }>>("nameCell");
    readonly ruleTypeCell =
        viewChild.required<TemplateRef<{ $implicit: GovQualityRow; index: number }>>("ruleTypeCell");
    readonly descriptionCell =
        viewChild.required<TemplateRef<{ $implicit: GovQualityRow; index: number }>>("descriptionCell");
    readonly dimensionCell =
        viewChild.required<TemplateRef<{ $implicit: GovQualityRow; index: number }>>("dimensionCell");
    readonly complianceCell =
        viewChild.required<TemplateRef<{ $implicit: GovQualityRow; index: number }>>("complianceCell");
    readonly loadingCell =
        viewChild.required<TemplateRef<{ $implicit: GovQualityRow | null; index: number }>>("loadingCell");

    ruleRows: readonly GovQualityRow[] = [COMPLIANT, BROKEN, UNVERDICTED];
    loading = false;
    lastRule: string | null = null;

    rows(): DetailsCardSectionRow<GovQualityRow>[] {
        return govQualityTableRows({ loading: this.loading, rows: this.ruleRows });
    }

    columns(): DetailsCardSectionColumn<GovQualityRow>[] {
        const templates = {
            name: { headerTemplate: this.nameHeader(), cellTemplate: this.nameCell() },
            ruleType: { headerTemplate: this.ruleTypeHeader(), cellTemplate: this.ruleTypeCell() },
            description: { headerTemplate: this.descriptionHeader(), cellTemplate: this.descriptionCell() },
            dimension: { headerTemplate: this.dimensionHeader(), cellTemplate: this.dimensionCell() },
            compliance: { headerTemplate: this.complianceHeader(), cellTemplate: this.complianceCell() },
        };
        return GOV_QUALITY_TABLE_COLUMNS.map(({ key, label, rowHeader }) => ({
            key,
            label,
            ...(rowHeader === true ? { rowHeader: true } : {}),
            headerTemplate: templates[key].headerTemplate,
            cellTemplate: templates[key].cellTemplate,
        }));
    }
}

function mount(
    rows: Host["ruleRows"] = [COMPLIANT, BROKEN, UNVERDICTED],
    loading = false,
): ReturnType<typeof TestBed.createComponent<Host>> {
    const fixture = TestBed.createComponent(Host);
    fixture.componentInstance.ruleRows = rows;
    fixture.componentInstance.loading = loading;
    fixture.detectChanges();
    return fixture;
}

describe("Governance Quality Rules table row adapter (DET-73)", () => {
    it("uses the five specified columns and marks only Name as the row header (DET-73)", () => {
        expect(GOV_QUALITY_TABLE_COLUMNS.map(({ key }) => key)).toEqual([
            "name",
            "ruleType",
            "description",
            "dimension",
            "compliance",
        ]);
        expect(GOV_QUALITY_TABLE_COLUMNS.filter((column) => column.rowHeader === true).map(({ key }) => key)).toEqual([
            "name",
        ]);
        const fixture = mount();
        const headers = [...fixture.nativeElement.querySelectorAll("thead th")];
        expect(headers.map((header: Element) => normalize(header.textContent))).toEqual([
            "Name",
            "Rule type",
            "Description",
            "Dimension",
            "Compliance",
        ]);
        expect(fixture.nativeElement.querySelectorAll("tbody th[scope='row']")).toHaveLength(3);
    });

    it("shows the Gov. Quality badge, full name, description, and titlecased dimension (DET-73)", () => {
        const fixture = mount([COMPLIANT]);
        expect(normalize(fixture.nativeElement.querySelector(".aurelius-gov-quality-table-name")?.textContent)).toBe(
            "Person has a name",
        );
        expect(
            normalize(fixture.nativeElement.querySelector(".aurelius-gov-quality-table-rule-type")?.textContent),
        ).toContain("Gov. Quality");
        expect(
            normalize(fixture.nativeElement.querySelector(".aurelius-gov-quality-table-description")?.textContent),
        ).toBe("A name is stored.");
        expect(
            normalize(fixture.nativeElement.querySelector(".aurelius-gov-quality-table-dimension")?.textContent),
        ).toBe("Completeness");
    });

    it("renders success for true, warning for false, and no icon for null (DET-73)", () => {
        const fixture = mount();
        const rows = [...fixture.nativeElement.querySelectorAll("tbody tr")];
        expect(
            rows[0].querySelector(".aurelius-gov-quality-table-compliance")?.classList.contains("has-text-success"),
        ).toBe(true);
        expect(
            rows[1].querySelector(".aurelius-gov-quality-table-compliance")?.classList.contains("has-text-warning"),
        ).toBe(true);
        expect(rows[2].querySelector(".aurelius-gov-quality-table-compliance")).toBeNull();
    });

    it("omits empty optional description and dimension blocks (DET-73)", () => {
        const fixture = mount([BROKEN, UNVERDICTED]);
        expect(fixture.nativeElement.querySelectorAll(".aurelius-gov-quality-table-description")).toHaveLength(0);
        expect(fixture.nativeElement.querySelectorAll(".aurelius-gov-quality-table-dimension")).toHaveLength(1);
        expect(
            normalize(fixture.nativeElement.querySelector(".aurelius-gov-quality-table-dimension")?.textContent),
        ).toBe("Accuracy");
    });

    it("emits the rule GUID on Name activation without routing in the adapter (DET-73)", () => {
        const fixture = mount([BROKEN]);
        (fixture.nativeElement.querySelector(".aurelius-gov-quality-table-name") as HTMLAnchorElement).click();
        expect(fixture.componentInstance.lastRule).toBe("r2");
    });

    it("keeps a section-level null-row loading placeholder out of normal cells and spans five columns (DET-73)", () => {
        const fixture = mount([], true);
        const rows = fixture.nativeElement.querySelectorAll("tbody tr");
        expect(rows).toHaveLength(1);
        const cell = rows[0].querySelector("td")!;
        expect(cell.getAttribute("colspan")).toBe("5");
        expect(normalize(cell.textContent)).toContain("Loading more results empty 0");
        expect(cell.querySelector(".gov-loading")).toBeTruthy();
        expect(cell.querySelector(".aurelius-gov-quality-table-name")).toBeNull();
        expect(cell.querySelector(".aurelius-gov-quality-table-rule-type")).toBeNull();
    });
});
