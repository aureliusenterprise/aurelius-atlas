import { ChangeDetectionStrategy, Component, input, output } from "@angular/core";
import { FontAwesomeModule } from "@fortawesome/angular-fontawesome";
import { faCheckCircle, faExclamationTriangle } from "@fortawesome/free-solid-svg-icons";
import { TypeName, type DetailsCardSectionRow } from "aurelius-atlas-ui";

import { nameDisplay } from "../../meta/type-display";
import { typeIcon } from "../../meta/type-icons";
import type { GovQualityRow } from "./gov-quality.store";

/** The governance view fields the adapter needs; rows stay readonly at this presentation boundary. */
export interface GovQualityTableView {
    readonly loading: boolean;
    readonly rows: readonly GovQualityRow[];
}

export type GovQualityTableColumn = "name" | "ruleType" | "description" | "dimension" | "compliance";

export interface GovQualityTableColumnDefinition {
    readonly key: GovQualityTableColumn;
    readonly label: string;
    readonly rowHeader?: boolean;
}

/** The five governance descriptors' metadata, in DET-73 order. The host supplies templates. */
export const GOV_QUALITY_TABLE_COLUMNS: readonly GovQualityTableColumnDefinition[] = [
    { key: "name", label: $localize`:@@search.components.editor.history.name:Name`, rowHeader: true },
    { key: "ruleType", label: $localize`:@@search.components.editor.govQuality.ruleType:Rule type` },
    { key: "description", label: $localize`:@@search.details.govQuality.description:Description` },
    { key: "dimension", label: $localize`:@@dataqualityruledimension:Dimension` },
    { key: "compliance", label: $localize`:@@search.details.tableView.compliance:Compliance` },
];

/** Map real rows, or the one allowed section-level loading placeholder. */
export function govQualityTableRows(view: GovQualityTableView): DetailsCardSectionRow<GovQualityRow>[] {
    return view.loading && view.rows.length === 0
        ? [{ row: null, loading: true }]
        : view.rows.map((row) => ({ row, loading: false }));
}

/** One governance cell (DET-73, DD-1083/DD-1085), rendered by the direct host's template. */
@Component({
    selector: "aurelius-atlas-webapp-gov-quality-table-row",
    imports: [FontAwesomeModule, TypeName],
    template: `
        @switch (column()) {
            @case ("name") {
                <a href="#" class="aurelius-gov-quality-table-name" [attr.title]="row().name" (click)="open($event)">
                    {{ row().name }}
                </a>
            }
            @case ("ruleType") {
                <aurelius-atlas-ui-type-name
                    class="aurelius-gov-quality-table-rule-type"
                    [typeName]="ruleTypeName"
                    [icon]="ruleIcon?.icon"
                    [iconClass]="ruleIcon?.classIcon"
                />
            }
            @case ("description") {
                @if (row().description !== "") {
                    <p class="aurelius-gov-quality-table-description">{{ row().description }}</p>
                }
            }
            @case ("dimension") {
                @if (row().dimension !== "") {
                    <span class="aurelius-gov-quality-table-dimension">{{ titlecase(row().dimension) }}</span>
                }
            }
            @case ("compliance") {
                @if (row().compliant !== null) {
                    <span
                        class="icon aurelius-gov-quality-table-compliance"
                        [class.has-text-success]="row().compliant"
                        [class.has-text-warning]="!row().compliant"
                    >
                        @if (row().compliant) {
                            <fa-icon aria-hidden="true" [icon]="faCheckCircle"></fa-icon>
                        } @else {
                            <fa-icon aria-hidden="true" [icon]="faExclamationTriangle"></fa-icon>
                        }
                    </span>
                }
            }
        }
    `,
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class GovQualityTableRow {
    /** The real governance store row, unchanged. */
    readonly row = input.required<GovQualityRow>();
    /** The cell rendered by the direct host's template. */
    readonly column = input.required<GovQualityTableColumn>();
    /** Emits the rule GUID for the details screen's existing handler (DET-06). */
    readonly ruleClicked = output<string>();

    protected readonly faCheckCircle = faCheckCircle;
    protected readonly faExclamationTriangle = faExclamationTriangle;
    protected readonly ruleTypeName = nameDisplay("m4i_gov_data_quality");
    protected readonly ruleIcon = typeIcon("m4i_gov_data_quality");

    /** Open through the existing details handler, never the router in this adapter. */
    protected open(event: Event): void {
        event.preventDefault();
        this.ruleClicked.emit(this.row().guid);
    }

    /** The stored dimension with the legacy card's titlecase rule (DET-73). */
    protected titlecase(dimension: string): string {
        return dimension.charAt(0).toUpperCase() + dimension.slice(1).toLowerCase();
    }
}
