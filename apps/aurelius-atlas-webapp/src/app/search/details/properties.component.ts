import { ChangeDetectionStrategy, Component, effect, inject, input, output, viewChild } from "@angular/core";
import { toSignal } from "@angular/core/rxjs-interop";
import { ActivatedRoute } from "@angular/router";
import { Accordion, PropertiesItem } from "aurelius-atlas-ui";
import { map } from "rxjs";

import { type DetailProperty } from "./property-filter";

/**
 * The properties accordion (DET-11): the opened entity's attributes as the
 * legacy `sortable-table-shell` swap inside an expandable box — with rows, the
 * two-column table (a Key header, a Value header, one row per attribute, each
 * value the shared property-value renderer); with none, the "No data available"
 * line in place of the whole table, headers included. Zero rows is every
 * no-entity state (DET-02) and an entity whose attributes all ride the header,
 * the box, or the blacklist.
 *
 * A painter, not a store: the rows arrive from the screen (the view's merge,
 * filtered, sorted, and blacklisted there), and the accordion opens on its own
 * with the title it is handed. A property link re-emits its guid as `linkClicked`
 * for the screen to route (DD-154) — only the screen touches the router (DET-06).
 * The accordion keeps its legacy anchor id (`#properties-details`, the side
 * navigation's and the stats bar's scroll target) and opens collapsed, the
 * legacy detail page's default (DET-67, DD-948): the raw attribute table is no
 * longer the first thing under the fold. The one read of the route this part
 * keeps is the URL fragment — the `#properties-details` jump (the side
 * navigation's and the stats bar's own link) opens the box as a read of the
 * anchor, not a stored state (DD-948). It injects no store or client.
 */
@Component({
    imports: [Accordion, PropertiesItem],
    selector: "aurelius-atlas-webapp-details-properties",
    template: `
        <aurelius-atlas-ui-accordion id="properties-details" class="block">
            <ng-container header>
                <h2 class="title is-3 aurelius-details-properties-title">{{ title() }}</h2>
            </ng-container>
            <ng-container content>
                <!-- The legacy 'sortable-table-shell' swap (DET-11): with
                         rows, the table; with none, its noData line in place of
                         the whole table, headers included. Zero rows is every
                         no-entity state (DET-02) and an entity whose attributes
                         all ride the header, the box, or the blacklist. -->
                @if (rows().length > 0) {
                    <table class="table is-fullwidth aurelius-details-properties">
                        <thead>
                            <tr>
                                <th i18n="@@search.details.components.properties.key">Key</th>
                                <th i18n="@@search.details.components.properties.value">Value</th>
                            </tr>
                        </thead>
                        <tbody>
                            @for (property of rows(); track property.key) {
                                <tr>
                                    <td>{{ property.key }}</td>
                                    <td>
                                        <aurelius-atlas-ui-properties-item
                                            [value]="property.value"
                                            (itemClicked)="linkClicked.emit($event)"
                                        />
                                    </td>
                                </tr>
                            }
                        </tbody>
                    </table>
                } @else {
                    <p class="content has-text-centered aurelius-details-properties-empty">
                        <span><i i18n="@@components.sortableTableShell.noData">No data available</i></span>
                    </p>
                }
            </ng-container>
        </aurelius-atlas-ui-accordion>
    `,
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class DetailsProperties {
    private readonly route = inject(ActivatedRoute);

    /** The accordion, opened by the anchor jump below, once it stands. */
    private readonly accordion = viewChild(Accordion);

    /** The rendered property rows (DET-11), filtered and sorted by the screen. */
    readonly rows = input.required<DetailProperty[]>();

    /** The accordion's title (DET-11: the layout's own key, else the default). */
    readonly title = input.required<string>();

    /** The clicked property link's guid (DD-154) — the screen routes the screen. */
    readonly linkClicked = output<string>();

    /**
     * The `#properties-details` jump opens the box (DET-67, DD-948): the
     * side navigation and the stats bar link their fragment, the router
     * scrolls to the always-present anchor, and this read expands the box
     * so the jump lands on the open table. A person who collapsed it and
     * jumps again sees it reopen — the jump is a read of the anchor, and
     * every other arrival leaves the accordion's own state alone. The box is
     * read if it stands: on a cold arrival the URL already names the anchor
     * before the accordion exists, and the read simply waits for it.
     */
    constructor() {
        const jumpToProperties = toSignal(
            this.route.fragment.pipe(map((fragment) => fragment === "properties-details")),
            { initialValue: false },
        );
        effect(() => {
            if (jumpToProperties()) {
                this.accordion()?.expand();
            }
        });
    }
}
