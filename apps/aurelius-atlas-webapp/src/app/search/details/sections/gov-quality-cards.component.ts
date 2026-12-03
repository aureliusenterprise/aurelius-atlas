import { ChangeDetectionStrategy, Component, input, output } from "@angular/core";
import { FontAwesomeModule } from "@fortawesome/angular-fontawesome";
import { faCheckCircle, faExclamationTriangle } from "@fortawesome/free-solid-svg-icons";
import { EntityCard } from "aurelius-atlas-ui";

import { nameDisplay } from "../../meta/type-display";
import { typeIcon } from "../../meta/type-icons";
import type { GovQualityRow } from "./gov-quality.store";

/**
 * The rows of the Governance Quality Rules box (DET-42 as amended by 7.25a,
 * DD-521/DD-841): the dumb half of the box. One card per rule — the 7.13
 * card with the rule's name as its link title and the badge of its type —
 * and the legacy card's body projected into its `card-content` slot: the
 * rule's description line, then the verdict line (the success or warning
 * icon of the rule's verdict for the opened record, then the rule's
 * dimension titlecased; no icon at no verdict, the unread rule of VEV-03).
 *
 * The box is a card section now, so the shared chrome (UIC-27) owns the
 * title, count line, funnel, sort and keyword — and the card grid. This part
 * projects its rows into that grid as plain columns and takes no box of its
 * own (`display: contents`, the propagated chips' idiom): each row's column
 * joins the chrome's `.columns` directly (7.25a, DD-841).
 *
 * The state lives with the screen's store (`gov-quality.store.ts`); this
 * part knows nothing but the rows it is handed (the DD-136 split). A title
 * click emits `ruleClicked(guid)` — the screen routes, the part never does
 * (DET-06).
 */
@Component({
    imports: [EntityCard, FontAwesomeModule],
    selector: "aurelius-atlas-webapp-gov-quality-cards",
    styles: [
        `
            /* The rows are the chrome grid's columns, not a grid of their
             * own (7.25a, DD-841): the card section's columns container is
             * the grid, so the host must take no box of its own — Bulma's
             * column sizing only applies to a direct child of a columns row.
             */
            :host {
                display: contents;
            }

            /* The rule name is the one fact this box exists to carry, so it
             * wraps instead of truncating (DET-68, DD-949). The shared card
             * clamps its title to one ellipsised line for every other screen
             * (DD-377); this box releases that clamp for its own cards only,
             * reaching the card's own markup through the host. */
            :host ::ng-deep .media-content .title {
                overflow: visible;
                text-overflow: clip;
                white-space: normal;
            }

            /* The cards fill the row's height together (DET-69, DD-955): the
             * chrome stretches each column of the grid to the tallest, but a
             * bare column grows no child — the short card ended above the
             * tall one's bottom, the misaligned edge of the field review.
             * The column becomes a flex column and its card grows into the
             * height the row already gave it (the details screen's own
             * columns carry the same rule). */
            .column {
                display: flex;
                flex-direction: column;
            }

            .column > aurelius-atlas-ui-entity-card {
                flex: 1;
            }
        `,
    ],
    template: `
        @for (row of rows(); track row.guid) {
            <!-- The grid's column sizing rides the DET-22 helpers: three
                 across on a desktop at most. -->
            <div class="column is-half-tablet is-one-third-desktop">
                <aurelius-atlas-ui-entity-card
                    [guid]="row.guid"
                    [name]="row.name"
                    [typeName]="ruleTypeName"
                    [typeIcon]="ruleIcon?.icon"
                    [typeIconClass]="ruleIcon?.classIcon"
                    [showQuality]="false"
                    (entityClicked)="ruleClicked.emit($event)"
                >
                    <div card-content class="aurelius-gov-quality-body">
                        @if (row.description !== "") {
                            <p class="aurelius-gov-quality-description">{{ row.description }}</p>
                        }
                        <p class="is-size-7 aurelius-gov-quality-verdict">
                            <span class="icon-text">
                                @if (row.compliant !== null) {
                                    <span
                                        class="icon"
                                        [class.has-text-success]="row.compliant"
                                        [class.has-text-warning]="!row.compliant"
                                    >
                                        @if (row.compliant) {
                                            <fa-icon aria-hidden="true" [icon]="faCheckCircle"></fa-icon>
                                        } @else {
                                            <fa-icon aria-hidden="true" [icon]="faExclamationTriangle"></fa-icon>
                                        }
                                    </span>
                                }
                                @if (row.dimension !== "") {
                                    <span class="aurelius-gov-quality-dimension">{{ titlecase(row.dimension) }}</span>
                                }
                            </span>
                        </p>
                    </div>
                </aurelius-atlas-ui-entity-card>
            </div>
        }
    `,
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class GovQualityCards {
    /** The box's rows, name-ordered by the store (DET-42). */
    readonly rows = input.required<readonly GovQualityRow[]>();

    /** Emits the clicked rule's guid — the screen routes (DET-06). */
    readonly ruleClicked = output<string>();

    protected readonly faCheckCircle = faCheckCircle;
    protected readonly faExclamationTriangle = faExclamationTriangle;

    /** The badge's type name: the rule type's dictionary name (DET-26's rule). */
    protected readonly ruleTypeName = nameDisplay("m4i_gov_data_quality");

    /** The badge's icon: the same type-to-icon map the cards ride. */
    protected readonly ruleIcon = typeIcon("m4i_gov_data_quality");

    /**
     * The dimension word, titlecased — the legacy card's `| titlecase`.
     * @param dimension the stored dimension, e.g. `COMPLETENESS`
     * @returns the word with its first letter upper, the rest lower
     */
    protected titlecase(dimension: string): string {
        return dimension.charAt(0).toUpperCase() + dimension.slice(1).toLowerCase();
    }
}
