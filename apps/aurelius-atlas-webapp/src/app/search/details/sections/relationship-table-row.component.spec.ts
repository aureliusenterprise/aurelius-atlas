import { provideHttpClient } from "@angular/common/http";
import { HttpTestingController, provideHttpClientTesting } from "@angular/common/http/testing";
import { ChangeDetectionStrategy, Component, TemplateRef, viewChild } from "@angular/core";
import { TestBed } from "@angular/core/testing";
import type { EntityCard } from "aurelius-atlas-data-access";
import { DetailsCardSection, DetailsCardSectionColumn, DetailsCardSectionRow } from "aurelius-atlas-ui";

import {
    RELATIONSHIP_TABLE_COLUMNS,
    RelationshipTableRow,
    relationshipTableRows,
} from "./relationship-table-row.component";
import type { SectionCard } from "./related-sections.store";

import { normalize } from "../../../../testing/dom";
import { card, crumb, propagated, quality } from "../../../../testing/view-fixtures";

const CARD: EntityCard = card({
    guid: "entity-1",
    name: "cost_centre_code",
    displayText: "cost_centre_code",
    typeName: "m4i_data_attribute",
    definition: "The **code** of the cost centre.",
    classificationNames: ["PII"],
    breadcrumb: [crumb("domain-1", "Finance")],
    relations: [
        {
            attribute: "m4i_person",
            entities: [
                { guid: "person-1", name: "Gerrit Lorenz", typeName: "m4i_person" },
                { guid: "person-1", name: "Gerrit Lorenz", typeName: "m4i_person" },
            ],
        },
    ],
    quality: [quality("overall", 0.9, { count: 2 }), quality("accuracy", 0.75, { count: 1 })],
    propagatedClassifications: [
        propagated("PII", [
            {
                guid: "source-1",
                name: "source_table",
                typeName: "m4i_dataset",
                breadcrumb: [crumb("domain-0", "Genomics")],
            },
        ]),
    ],
});

const RESOLVED: SectionCard = { kind: "card", guid: CARD.guid, displayText: CARD.displayText, card: CARD };
const LOADING: SectionCard = { kind: "loading", guid: "pending-1", displayText: "Pending entity" };

/** The direct owner declares every template and passes the ordered descriptors. */
@Component({
    imports: [DetailsCardSection, RelationshipTableRow],
    template: `
        <ng-template #nameHeader>Name</ng-template>
        <ng-template #typeHeader>Type</ng-template>
        <ng-template #descriptionHeader>Description</ng-template>
        <ng-template #classificationsHeader>Classifications</ng-template>
        <ng-template #peopleHeader>People</ng-template>
        <ng-template #qualityHeader>Quality</ng-template>
        <ng-template #breadcrumbHeader>Breadcrumb</ng-template>
        <ng-template #nameCell let-row>
            <aurelius-atlas-webapp-relationship-table-row
                column="name"
                [card]="row"
                (cardClicked)="lastCard = $event"
            />
        </ng-template>
        <ng-template #typeCell let-row>
            <aurelius-atlas-webapp-relationship-table-row column="type" [card]="row" />
        </ng-template>
        <ng-template #descriptionCell let-row>
            <aurelius-atlas-webapp-relationship-table-row column="description" [card]="row" />
        </ng-template>
        <ng-template #classificationsCell let-row>
            <aurelius-atlas-webapp-relationship-table-row
                column="classifications"
                [card]="row"
                (sourceClicked)="lastSource = $event"
            />
        </ng-template>
        <ng-template #peopleCell let-row>
            <aurelius-atlas-webapp-relationship-table-row
                column="people"
                [card]="row"
                (cardClicked)="lastCard = $event"
            />
        </ng-template>
        <ng-template #qualityCell let-row>
            <aurelius-atlas-webapp-relationship-table-row column="quality" [card]="row" />
        </ng-template>
        <ng-template #breadcrumbCell let-row>
            <aurelius-atlas-webapp-relationship-table-row
                column="breadcrumb"
                [card]="row"
                [pageGuid]="'opened-entity'"
                (cardClicked)="lastCard = $event"
            />
        </ng-template>
        <ng-template #loadingCell let-row let-index="index">
            <span class="relationship-loading">Loading {{ row?.displayText }} {{ index }}</span>
        </ng-template>
        <aurelius-atlas-ui-details-card-section
            viewMode="table"
            [columns]="columns()"
            [rows]="rows()"
            [loadingTemplate]="loadingCell"
            tableCaption="Relationships"
            tableLabel="Relationships"
        />
    `,
    changeDetection: ChangeDetectionStrategy.OnPush,
})
class Host {
    readonly nameHeader = viewChild.required<TemplateRef<unknown>>("nameHeader");
    readonly typeHeader = viewChild.required<TemplateRef<unknown>>("typeHeader");
    readonly descriptionHeader = viewChild.required<TemplateRef<unknown>>("descriptionHeader");
    readonly classificationsHeader = viewChild.required<TemplateRef<unknown>>("classificationsHeader");
    readonly peopleHeader = viewChild.required<TemplateRef<unknown>>("peopleHeader");
    readonly qualityHeader = viewChild.required<TemplateRef<unknown>>("qualityHeader");
    readonly breadcrumbHeader = viewChild.required<TemplateRef<unknown>>("breadcrumbHeader");
    readonly nameCell = viewChild.required<TemplateRef<{ $implicit: SectionCard; index: number }>>("nameCell");
    readonly typeCell = viewChild.required<TemplateRef<{ $implicit: SectionCard; index: number }>>("typeCell");
    readonly descriptionCell =
        viewChild.required<TemplateRef<{ $implicit: SectionCard; index: number }>>("descriptionCell");
    readonly classificationsCell =
        viewChild.required<TemplateRef<{ $implicit: SectionCard; index: number }>>("classificationsCell");
    readonly peopleCell = viewChild.required<TemplateRef<{ $implicit: SectionCard; index: number }>>("peopleCell");
    readonly qualityCell = viewChild.required<TemplateRef<{ $implicit: SectionCard; index: number }>>("qualityCell");
    readonly breadcrumbCell =
        viewChild.required<TemplateRef<{ $implicit: SectionCard; index: number }>>("breadcrumbCell");
    readonly loadingCell =
        viewChild.required<TemplateRef<{ $implicit: SectionCard | null; index: number }>>("loadingCell");

    cards: readonly SectionCard[] = [RESOLVED];
    lastCard: string | null = null;
    lastSource: string | null = null;

    rows(): DetailsCardSectionRow<SectionCard>[] {
        return relationshipTableRows(this.cards);
    }

    columns(): DetailsCardSectionColumn<SectionCard>[] {
        const templates = {
            name: { headerTemplate: this.nameHeader(), cellTemplate: this.nameCell() },
            type: { headerTemplate: this.typeHeader(), cellTemplate: this.typeCell() },
            description: { headerTemplate: this.descriptionHeader(), cellTemplate: this.descriptionCell() },
            classifications: {
                headerTemplate: this.classificationsHeader(),
                cellTemplate: this.classificationsCell(),
            },
            people: { headerTemplate: this.peopleHeader(), cellTemplate: this.peopleCell() },
            quality: { headerTemplate: this.qualityHeader(), cellTemplate: this.qualityCell() },
            breadcrumb: { headerTemplate: this.breadcrumbHeader(), cellTemplate: this.breadcrumbCell() },
        };
        return RELATIONSHIP_TABLE_COLUMNS.map(({ key, label, rowHeader }) => ({
            key,
            label,
            ...(rowHeader === true ? { rowHeader: true } : {}),
            headerTemplate: templates[key].headerTemplate,
            cellTemplate: templates[key].cellTemplate,
        }));
    }
}

function mount(cards: Host["cards"] = [RESOLVED]): ReturnType<typeof TestBed.createComponent<Host>> {
    TestBed.configureTestingModule({
        imports: [Host],
        providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    const fixture = TestBed.createComponent(Host);
    fixture.componentInstance.cards = cards;
    fixture.detectChanges();
    return fixture;
}

describe("Relationship table row adapter (DET-72)", () => {
    it("uses the seven specified columns and marks only Name as the row header (DET-72)", () => {
        expect(RELATIONSHIP_TABLE_COLUMNS.map(({ key }) => key)).toEqual([
            "name",
            "type",
            "description",
            "classifications",
            "people",
            "quality",
            "breadcrumb",
        ]);
        expect(RELATIONSHIP_TABLE_COLUMNS.filter((column) => column.rowHeader === true).map(({ key }) => key)).toEqual([
            "name",
        ]);
        const fixture = mount();
        expect(
            [...fixture.nativeElement.querySelectorAll("thead th")].map((header: Element) =>
                normalize(header.textContent),
            ),
        ).toEqual(["Name", "Type", "Description", "Classifications", "People", "Quality", "Breadcrumb"]);
        expect(fixture.nativeElement.querySelectorAll("tbody th[scope='row']")).toHaveLength(1);
    });

    it("renders the existing type badge, description, classifications, people, quality, and trail (DET-72)", () => {
        const fixture = mount();
        expect(normalize(fixture.nativeElement.querySelector(".aurelius-relationship-table-name")?.textContent)).toBe(
            "cost_centre_code",
        );
        expect(normalize(fixture.nativeElement.querySelector("aurelius-atlas-ui-type-name")?.textContent)).toContain(
            "Data Attribute",
        );
        expect(
            fixture.nativeElement.querySelector(".aurelius-relationship-table-description strong")?.textContent,
        ).toBe("code");
        expect(
            normalize(fixture.nativeElement.querySelector(".aurelius-relationship-table-classifications")?.textContent),
        ).toContain("Has PII");
        expect(normalize(fixture.nativeElement.querySelector(".aurelius-people-row")?.textContent)).toBe(
            "People : Gerrit Lorenz",
        );
        expect(
            normalize(fixture.nativeElement.querySelector(".aurelius-relationship-table-quality")?.textContent),
        ).toContain("75% Accuracy");
        expect(
            [...fixture.nativeElement.querySelectorAll(".aurelius-relationship-table-breadcrumb li")].map(
                (crumb: Element) => normalize(crumb.textContent),
            ),
        ).toEqual(["Finance", "cost_centre_code"]);
    });

    it("emits GUIDs for name, person, classification source, and trail activations (DET-72)", () => {
        const fixture = mount();
        (fixture.nativeElement.querySelector(".aurelius-relationship-table-name") as HTMLAnchorElement).click();
        expect(fixture.componentInstance.lastCard).toBe("entity-1");
        (fixture.nativeElement.querySelector(".aurelius-people-row a") as HTMLAnchorElement).click();
        expect(fixture.componentInstance.lastCard).toBe("person-1");
        (fixture.nativeElement.querySelector(".aurelius-details-source-name") as HTMLButtonElement).click();
        expect(fixture.componentInstance.lastSource).toBe("source-1");
        (fixture.nativeElement.querySelector(".aurelius-relationship-table-breadcrumb a") as HTMLAnchorElement).click();
        expect(fixture.componentInstance.lastCard).toBe("domain-1");
    });

    it("omits optional blocks when their values are missing (DET-72)", () => {
        const bare = card({
            guid: "bare-1",
            displayText: "bare",
            typeName: "spark_application",
            definition: null,
            classificationNames: [],
            relations: [],
            quality: [],
            breadcrumb: [],
        });
        const fixture = mount([{ kind: "card", guid: bare.guid, displayText: bare.displayText, card: bare }]);
        expect(fixture.nativeElement.querySelector(".aurelius-relationship-table-description")).toBeNull();
        expect(fixture.nativeElement.querySelector(".aurelius-relationship-table-classifications")).toBeNull();
        expect(fixture.nativeElement.querySelector(".aurelius-people-row")).toBeNull();
        expect(fixture.nativeElement.querySelector(".aurelius-relationship-table-quality")).toBeNull();
        expect(fixture.nativeElement.querySelector(".aurelius-relationship-table-breadcrumb")).toBeNull();
    });

    it("maps an unresolved relationship row to a seven-column loading descriptor without normal cells (DET-72)", () => {
        const fixture = mount([LOADING]);
        const rows = fixture.nativeElement.querySelectorAll("tbody tr");
        expect(rows).toHaveLength(1);
        const cell = rows[0].querySelector("td")!;
        expect(cell.getAttribute("colspan")).toBe("7");
        expect(normalize(cell.textContent)).toBe("Loading Pending entity 0");
        expect(cell.querySelector(".relationship-loading")).toBeTruthy();
        expect(cell.querySelector(".aurelius-relationship-table-name")).toBeNull();
        expect(cell.querySelector("aurelius-atlas-ui-type-name")).toBeNull();
    });

    it("does not issue an HTTP request from the adapter itself (DET-72/DD-1085)", () => {
        mount();
        TestBed.inject(HttpTestingController).verify();
    });
});
