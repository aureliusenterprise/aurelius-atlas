import { ChangeDetectionStrategy, Component, effect, inject } from "@angular/core";
import { toSignal } from "@angular/core/rxjs-interop";
import { ActivatedRoute, Router } from "@angular/router";
import { EntityCard as ViewCard } from "aurelius-atlas-data-access";
import { FacetList, InfiniteScrollContainer } from "aurelius-atlas-ui";
import { map } from "rxjs";

import { CatalogueCard } from "../shared/catalogue-card.component";
import { FACET_SHOW_LESS, FACET_SHOW_MORE, FILTER_NOT_AVAILABLE, LOAD_NEXT_PAGE } from "../shared/labels";
import { SearchStore } from "../search.store";

/**
 * The results screen (SRH-02..07, SDX-03..05): the legacy
 * `results.component` as the Aurelius shape — a one-third filter column
 * (7.4a's shell, SRH-07, now filled by the facet sidebar, SDX-03) and a
 * results box with the count, the infinite-scroll card list, and the
 * no-results card. Every facet the answer carries renders (the store's
 * `facets`, SDX-02); with none the column keeps the legacy empty state.
 *
 * The URL's `?query=` is the screen's whole address (SRH-02, DD-219): on
 * arrival and on every query-parameter change the store's search follows
 * the URL (the legacy `QueryResolver` with `paramsOrQueryParamsChange`,
 * read as a signal effect). Pages accumulate in the layout-scoped store
 * (SRH-04), never in the URL.
 *
 * A card click opens the entity's details — the entry into the 7.6 skeleton
 * its deferral table assigns here (SRH-05); the card's `entityClicked` is
 * the guid, routing is the app's (DD-154).
 */
@Component({
    imports: [CatalogueCard, FacetList, InfiniteScrollContainer],
    selector: "aurelius-atlas-webapp-search-results",
    templateUrl: "./results.component.html",
    styleUrl: "./results.component.scss",
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class Results {
    private readonly router = inject(Router);

    protected readonly search = inject(SearchStore);

    /** The facet-list component's show-more labels (UIC-34, DD-136's caller-supplied rule). */
    protected readonly showMoreLabel = FACET_SHOW_MORE;

    /** The show-less label (UIC-34). */
    protected readonly showLessLabel = FACET_SHOW_LESS;

    /** The count header's word ("results" / "resultaten", SRH-05). */
    protected readonly resultsWord = $localize`:@@search.results.results:results`;

    /** The header's word by meaning: the entities shown are the closest, not a total (SBW-04, DD-479). */
    protected readonly closestWord = $localize`:@@search.results.closestMatches:closest matches`;

    /** The "Load next page..." label (SRH-04, UIC-21's caller-supplied string). */
    protected readonly loadLabel = LOAD_NEXT_PAGE;

    /** The filter shell's line (SRH-07, the legacy `#noFilters` twin). */
    protected readonly noFilters = FILTER_NOT_AVAILABLE;

    /** The no-results heading (SRH-06, the legacy `search.results.noResults`). */
    protected readonly noResultsMessage = $localize`:@@search.results.noResults:No results found`;

    /** The invitation below it (SRH-06, the legacy `search.results.anotherQuery`). */
    protected readonly anotherQueryMessage = $localize`:@@search.results.anotherQuery:Please, try to make another query.`;

    constructor() {
        // The resolver twin (SRH-02): the URL leads, the store follows —
        // on arrival and on every query-parameter change.
        const urlQuery = toSignal(inject(ActivatedRoute).queryParamMap.pipe(map((params) => params.get("query"))));
        effect(() => this.search.applyUrl(urlQuery() ?? undefined));
    }

    /**
     * A card's title click routes to the entity's details (SRH-05).
     * @param guid the clicked card's entity
     */
    protected openDetails(guid: string): void {
        void this.router.navigate(["/search/details", guid]);
    }

    /**
     * A checkbox of any section (SDX-04, RFS-05, UIC-34): the store toggles the
     * section's ticks and re-runs the search at page one. An alias row carries the
     * type its alias belongs to, which names the pair its tick filters (SDX-14).
     * @param key the section's door name
     * @param event the emitted wire value, new state, and alias row's type
     */
    protected onFacetToggled(
        key: string,
        event: { value: string; checked: boolean; aliasOfType?: string; guid?: string },
    ): void {
        this.search.toggle(key, event.value, event.checked, event.aliasOfType, event.guid);
    }

    /**
     * The `trackBy` of the card list (the legacy `trackByGuid`).
     * @param _index the row position (unused)
     * @param card the result card
     * @returns the entity's guid
     */
    protected trackByGuid(_index: number, card: ViewCard): string {
        return card.guid;
    }
}
