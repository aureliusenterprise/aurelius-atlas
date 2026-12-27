import { ChangeDetectionStrategy, Component, computed, inject, input, output } from "@angular/core";
import type { EntityCard } from "aurelius-atlas-data-access";
import {
    Breadcrumbs,
    ClassificationChip,
    Markdown,
    PeopleBox,
    QualityDimensionList,
    TypeName,
    type DetailsCardSectionRow,
    type PeopleRow,
    type QualityDimensionRow,
} from "aurelius-atlas-ui";

import { ClassificationNamesStore } from "../../meta/classification-names.store";
import { nameDisplay } from "../../meta/type-display";
import { typeIcon } from "../../meta/type-icons";
import { cardPeopleRows, rolePeople } from "../../shared/catalogue-card.component";
import { hasScoreSource, printableRuleScore, qualityRows } from "../../shared/quality-mapping";
import { PropagatedChips, type PropagatedChipEntry } from "../../shared/propagated-chips.component";
import { trailOf } from "../../shared/trail";
import type { SectionCard } from "./related-sections.store";

export type RelationshipTableColumn =
    "name" | "type" | "description" | "classifications" | "people" | "quality" | "breadcrumb";

export interface RelationshipTableColumnDefinition {
    readonly key: RelationshipTableColumn;
    readonly label: string;
    readonly rowHeader?: boolean;
}

/** The seven relationship descriptors' metadata, in DET-72 order. The host supplies templates. */
export const RELATIONSHIP_TABLE_COLUMNS: readonly RelationshipTableColumnDefinition[] = [
    { key: "name", label: $localize`:@@search.components.editor.history.name:Name`, rowHeader: true },
    { key: "type", label: $localize`:@@search.components.filter.type:Type` },
    { key: "description", label: $localize`:@@search.components.editor.attribute.description:Description` },
    { key: "classifications", label: $localize`:@@search.components.editor.attribute.classifications:Classifications` },
    { key: "people", label: $localize`:@@derivedperson:People` },
    { key: "quality", label: $localize`:@@search.details.tableView.quality:Quality` },
    { key: "breadcrumb", label: $localize`:@@search.details.tableView.breadcrumb:Breadcrumb` },
];

/** Map store cards to section rows for callers that supply descriptors separately. */
export function relationshipTableRows(cards: readonly SectionCard[]): DetailsCardSectionRow<SectionCard>[] {
    return cards.map((card) => ({ row: card, loading: card.kind === "loading" }));
}

/** One relationship cell (DET-72, DD-1083/DD-1085), rendered by the direct host's template. */
@Component({
    selector: "aurelius-atlas-webapp-relationship-table-row",
    imports: [Breadcrumbs, ClassificationChip, Markdown, PeopleBox, PropagatedChips, QualityDimensionList, TypeName],
    template: `
        @switch (column()) {
            @case ("name") {
                <a
                    href="#"
                    class="aurelius-relationship-table-name"
                    [attr.title]="displayText()"
                    (click)="open($event)"
                >
                    {{ displayText() }}
                </a>
            }
            @case ("type") {
                @if (row(); as card) {
                    <aurelius-atlas-ui-type-name
                        [typeName]="typeName()"
                        [typeAlias]="card.typeAlias || undefined"
                        [icon]="badgeIcon()?.icon"
                        [iconClass]="badgeIcon()?.classIcon"
                    />
                }
            }
            @case ("description") {
                @if (description(); as text) {
                    <aurelius-atlas-ui-markdown class="aurelius-relationship-table-description" [markdown]="text" />
                }
            }
            @case ("classifications") {
                @if (hasClassifications()) {
                    <div class="field is-grouped is-grouped-multiline aurelius-relationship-table-classifications">
                        @for (name of classifications(); track name) {
                            <div class="control"><aurelius-atlas-ui-classification-chip [label]="name" /></div>
                        }
                        <aurelius-atlas-webapp-propagated-chips
                            [entries]="propagated()"
                            (sourceClicked)="sourceClicked.emit($event)"
                        />
                    </div>
                }
            }
            @case ("people") {
                @if (peopleRows().length > 0) {
                    <aurelius-atlas-ui-people-box
                        [rows]="peopleRows()"
                        [showEmpty]="false"
                        (personClicked)="cardClicked.emit($event)"
                    />
                }
            }
            @case ("quality") {
                @if (qualityRows().length > 0) {
                    <aurelius-atlas-ui-quality-dimension-list
                        class="aurelius-relationship-table-quality"
                        [dimensions]="qualityRows()"
                        [showCount]="showScoreCount()"
                    />
                }
            }
            @case ("breadcrumb") {
                @if (trail().length > 0) {
                    <aurelius-atlas-ui-breadcrumbs
                        class="aurelius-relationship-table-breadcrumb"
                        [items]="trail()"
                        [activeGuid]="pageGuid() ?? row()?.guid"
                        (itemClicked)="cardClicked.emit($event)"
                    />
                }
            }
        }
    `,
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class RelationshipTableRow {
    private static readonly peopleLabel = $localize`:@@derivedperson:People`;

    private readonly classificationNames = inject(ClassificationNamesStore);

    /** The existing store row; loading rows are mapped by the direct caller, never rendered as cells. */
    readonly card = input.required<SectionCard>();
    /** The cell rendered by the direct host's template. */
    readonly column = input.required<RelationshipTableColumn>();
    /** The opened entity, whose own trail crumb is not a link (DD-625). */
    readonly pageGuid = input<string | undefined>(undefined);

    /** Name, person, and trail activations emit GUIDs for the existing details handler. */
    readonly cardClicked = output<string>();
    /** Propagated source activations emit GUIDs for the existing source handler. */
    readonly sourceClicked = output<string>();

    readonly row = computed<EntityCard | undefined>(() => {
        const card = this.card();
        return card.kind === "card" ? card.card : undefined;
    });
    readonly displayText = computed(() => this.card().displayText);
    readonly typeName = computed(() => {
        const card = this.row();
        return card === undefined ? undefined : nameDisplay(card.typeName);
    });
    readonly badgeIcon = computed(() => typeIcon(this.row()?.typeName));
    readonly description = computed(() => {
        const definition = this.row()?.definition;
        return typeof definition === "string" ? definition : "";
    });
    readonly classifications = computed(() =>
        (this.row()?.classificationNames ?? [])
            .filter((name) => typeof name === "string" && name !== "")
            .map((name) => this.classificationNames.display(name)),
    );
    readonly propagated = computed<PropagatedChipEntry[]>(() =>
        (this.row()?.propagatedClassifications ?? [])
            .filter((entry) => typeof entry.typeName === "string" && entry.typeName !== "")
            .map((entry) => ({
                label: this.classificationNames.display(entry.typeName ?? ""),
                sources: (entry.entities ?? []).filter(
                    (source) => typeof source.guid === "string" && source.guid !== "",
                ),
            })),
    );
    readonly hasClassifications = computed(() => this.classifications().length > 0 || this.propagated().length > 0);
    readonly peopleRows = computed<PeopleRow[]>(() => {
        const relations = this.row()?.relations ?? [];
        return cardPeopleRows(relations, rolePeople(relations, "m4i_person"), RelationshipTableRow.peopleLabel);
    });
    readonly qualityRows = computed<QualityDimensionRow[]>(() => {
        const card = this.card();
        const ruleRow = printableRuleScore(card.kind === "card" ? card.ruleScore : undefined);
        if (ruleRow !== undefined) {
            return [{ dimension: ruleRow.dimension.toLowerCase(), score: ruleRow.score, count: 0 }];
        }
        const resolved = this.row();
        return resolved !== undefined && hasScoreSource(resolved.quality) ? qualityRows(resolved.quality) : [];
    });
    readonly showScoreCount = computed(() => {
        const card = this.card();
        return printableRuleScore(card.kind === "card" ? card.ruleScore : undefined) === undefined;
    });
    readonly trail = computed(() => {
        const card = this.row();
        return card === undefined ? [] : trailOf(card, typeIcon);
    });

    /** Emit the resolved row's GUID without routing in this adapter. */
    protected open(event: Event): void {
        event.preventDefault();
        const card = this.row();
        if (card !== undefined) this.cardClicked.emit(card.guid);
    }
}
