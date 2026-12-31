import { HttpErrorResponse } from "@angular/common/http";
import { Injectable, computed, inject, signal } from "@angular/core";
import { takeUntilDestroyed } from "@angular/core/rxjs-interop";
import {
    EntityCard as ViewCard,
    FacetEntry,
    ViewSearchAnswer,
    ViewSearchFilters,
    ViewSearchMode,
    ViewSearchRequest,
    ViewSearchService,
} from "aurelius-atlas-data-access";
import { FacetItem } from "aurelius-atlas-ui";

import { SearchModeService } from "../settings/search-mode.service";
import { nameDisplay } from "./meta/type-display";
import { TYPE_ICONS } from "./meta/type-icons";
import { type AlertNotice } from "./shared/alert-on-failure";
import { ReadIntoSignals } from "./shared/read-into-signals";
import { sameTypeAliasGuid } from "./shared/type-alias";

/** The door's type-facet key (VSR-06) — the one facet the screen filters on (DD-426). */
const TYPE_FACET = "typeName";

/** The door's alias-facet key (VSR-11): its pair rows render beside the type rows, never as their own menu. */
const ALIAS_FACET = "typeAlias";

/** The door's source facet (RLF-01): `Technical` or `Business`, the first section (RFS-01). */
const SOURCE_FACET = "sourceType";

/**
 * The door's relation facets (RLF-02) in the sidebar's order (RFS-01): each row
 * is one related entity, its value the GUID a tick filters by and its label the
 * name the door answered (RFS-04, DD-1091).
 */
const RELATION_FACETS = [
    "related.dataDomain",
    "related.dataEntity",
    "related.dataset",
    "related.system",
    "related.collection",
    "related.person",
] as const;

/** The sections whose rows the store keeps by value, beside the type menu (RFS-07, DD-1095). */
const KEPT_FACETS: readonly string[] = [SOURCE_FACET, ...RELATION_FACETS];

/**
 * The section titles (SDX-08, RFS-01): the type title keeps its id; the source
 * and relation titles are new (DD-128). An unknown key renders raw.
 */
const FACET_TITLES: Record<string, string> = {
    [SOURCE_FACET]: $localize`:@@search.components.filter.source:Source`,
    [TYPE_FACET]: $localize`:@@search.components.filter.type:Type`,
    "related.dataDomain": $localize`:@@search.components.filter.dataDomain:Data Domain`,
    "related.dataEntity": $localize`:@@search.components.filter.dataEntity:Data Entity`,
    "related.dataset": $localize`:@@search.components.filter.dataset:Dataset`,
    "related.system": $localize`:@@search.components.filter.system:System`,
    "related.collection": $localize`:@@search.components.filter.collection:Collection`,
    "related.person": $localize`:@@search.components.filter.people:People`,
};

/** The source values' labels (RFS-03); a value the map does not name renders as answered. */
const SOURCE_LABELS: Record<string, string> = {
    Technical: $localize`:@@search.components.filter.sourceTechnical:Technical`,
    Business: $localize`:@@search.components.filter.sourceBusiness:Business`,
};

/** Every section's asked size (VSR-06, RFS-02): DD-093's facet, and the legacy facets, counted 100 values. */
const TYPE_FACET_SIZE = 100;

/** The most entities a search by meaning answers (DD-441, DD-479). */
const MAX_NEAREST = 1000;

/** The server's code for a server without search by meaning (SBM-06, ASV-09). */
const EMBEDDING_OFF = "AURELIUS-404-00-001";

/** One sidebar facet as the results screen renders it (SDX-03, RFS-01). */
export type FacetView = {
    /** The door's facet key (`sourceType`, `typeName`, or a `related.` name). */
    readonly key: string;
    /** The localised menu title (SDX-08). */
    readonly title: string;
    /** The value rows, in display order (SDX-04, RFS-03, RFS-04). */
    readonly items: FacetItem[];
    /** Whether the rows are checkboxes: every section's are (RFS-05). */
    readonly selectable: boolean;
};

/** A source or relation row with its last-seen count (RFS-07): the value a tick filters by, the label shown. */
type KeptRow = {
    readonly value: string;
    readonly label: string;
    readonly count: number;
};

/** A type facet value with its last-seen count (SDX-07's seen row). */
type TypeRow = {
    readonly value: string;
    readonly count: number;
};

/** An alias facet pair with its last-seen count (SDX-12's seen row): the door's `{value, count, typeName, guid?}`. */
type AliasRow = {
    readonly alias: string;
    readonly guid?: string;
    readonly typeName: string;
    readonly count: number;
};

/** A ticked alias row: the pair it filters (SDX-14) — the display value and the type whose entities carry it. */
type AliasPair = {
    readonly alias: string;
    readonly guid?: string;
    readonly typeName: string;
};

function sameAlias(
    left: { alias: string; typeName: string; guid?: string },
    right: { alias: string; typeName: string; guid?: string },
): boolean {
    return (
        left.typeName === right.typeName &&
        (left.guid !== undefined && right.guid !== undefined
            ? sameTypeAliasGuid(left.guid, right.guid)
            : left.alias === right.alias)
    );
}

/**
 * The search slice's session store (SRH-02, DD-219): the query arrives from
 * the URL, pages accumulate here, and nothing in the URL grows past
 * `?query=`. Provided by the layout component — leaving the `/search`
 * subtree destroys the store, so a fresh visit to browse resets the search
 * (the legacy `NavigationEnd` reset, by construction).
 *
 * The query opens the view family's search door (VSR-03, ADR 064, POST
 * `/aurelius/v1/search`) with pages of ten (the legacy page size, SRH-04):
 * one body carries the query, the mode, the filters and the sidebar's
 * facets (RFS-02), and one answer carries the page of cards and every facet's counts
 * (AVR-08) — there is no second request for the sidebar, and no second
 * endpoint for a search by meaning: the stored mode names the body's `mode`
 * key (SBX-02, ASV-01, DD-602). `run` is the hero's
 * submit, `explore` the browse cards' buttons, `nextPage` the
 * infinite-scroll container's, `toggle` the sidebar's checkboxes. A
 * selected type filters entities of that type and of its sub types: the
 * door's `filters` hold an `any` of the names under `typeName` and under
 * `superTypeNames` (VSR-04, DD-600) — the documents carry the whole super
 * chain, so no typedef walk is needed. An empty query with no type
 * selection sends no filter and answers every entity (AVR-11): quick
 * search's every-entity marker left with the wire it belonged to (DD-600),
 * the demo resolver's list-everything default (DD-221) answering on its
 * own. A search the door answers with an error
 * lands in the alerts drawer (the DD-214 failure path, the legacy pipeline
 * strip's successor).
 */
@Injectable()
export class SearchStore {
    /** The legacy `pageSize` (the results store's 10). */
    static readonly PAGE_SIZE = 10;

    private readonly door = inject(ViewSearchService);

    private readonly searchMode = inject(SearchModeService);

    /** The read seam (22.2): owns loading, the supersede guard, the teardown.
     * Declared before {@link loading}, which reads it. */
    private readonly read = new ReadIntoSignals<ViewSearchAnswer>();

    /** The last page came back full: by meaning, the sign there is more (SBW-04, DD-479). */
    private readonly lastPageFull = signal(true);

    /**
     * The type facet's visible rows (SDX-07): every value the sidebar has
     * shown for the current query, the answer's counts where the narrowed
     * answer still carries the value, the last count where it does not
     * (DD-426). Reset when the query changes.
     */
    private readonly typeRows = signal<readonly TypeRow[]>([]);

    /**
     * The alias facet's visible rows (SDX-12): every type and alias pair the sidebar
     * has shown for the current query, kept by pair so two types sharing an alias
     * stay two rows (SDX-13, DD-973). The answer's counts where the narrowed answer
     * still carries the pair, the last count where it does not (SDX-07's rule, DD-426).
     * Reset when the query changes.
     */
    private readonly aliasRows = signal<readonly AliasRow[]>([]);

    /** The ticked alias pairs (SDX-14), each filtering its own type and alias. */
    private readonly aliasSelection = signal<readonly AliasPair[]>([]);

    /** The source and relation sections' seen rows (RFS-07, DD-1095), by section, reset when the query changes. */
    private readonly keptRows = signal<Readonly<Record<string, readonly KeptRow[]>>>({});

    /** The source and relation ticks (RFS-06, RFS-09), by section: the values each section filters by. */
    private readonly picks = signal<Readonly<Record<string, readonly string[]>>>({});

    /** The keys every facet the last answer named, empty ones included (SDX-11). */
    private readonly facetKeys = signal<readonly string[]>([]);

    /** The next page's offset. */
    private offset = 0;

    /** A search has run this session (the URL effect's re-run guard). */
    private searched = false;

    /** The failures awaiting the screen's relay (DD-871), oldest first. */
    readonly failures = signal<readonly AlertNotice[]>([]);

    /** The cards accumulated across pages, in answer order (SRH-04, VSR-07). */
    readonly entries = signal<ViewCard[]>([]);

    /** The door's count of the current search (`total`, AVR-07). */
    readonly total = signal(0);

    /**
     * How the search field searches (SBX-01, DD-473): the stored setting
     * the settings panel writes, never in the URL.
     */
    readonly mode = this.searchMode.mode;

    /**
     * Whether the list is a search by meaning (SBW-03): Meaning or Both,
     * with a query — an empty query lists as before, whatever the mode.
     */
    readonly byMeaning = computed(() => this.mode() !== "words" && this.queryText().trim() !== "");

    /** The header's count (SBW-04, DD-479, VSR-05): the entities shown by meaning, the door's count by words. */
    readonly shownCount = computed(() => (this.byMeaning() ? this.entries().length : this.total()));

    /** A page is in flight — the container's spinner (SRH-04). Owned by the
     * seam (FCH-03): it clears only for the current ask, so an answer for a
     * superseded search no longer flickers it off while the newest read runs. */
    readonly loading = this.read.loading;

    /**
     * The session type selection (SDX-04/06, DD-425): the explore buttons'
     * single filter (SRH-08) and the sidebar's checked values, one list —
     * it is sent as the comma-joined `typeName` (SRC-03) and never enters
     * the URL (DD-219 stands, DD-425).
     */
    readonly typeSelection = signal<readonly string[]>([]);

    /**
     * The sidebar's facets (SDX-03 as narrowed by SDX-11, VSR-06): the type
     * facet first (the store asks it first) when it has a row left after
     * SDX-10's filter, then `status`, `owner` and `serviceType` as the answer
     * names them. A facet the answer named but left empty keeps its title over
     * an empty body (SDX-11, DD-954): a person sees the filter exists and has
     * nothing to pick, rather than the column collapsing to the legacy "No
     * filters available" twin — which the screen keeps for the case where the
     * answer named no facet at all. Only the type facet is selectable
     * (DD-426): the other three answer what quick search's aggregator
     * answered, and the door filters what the sidebar can name (SDX-05).
     */
    readonly facets = computed<FacetView[]>(() => {
        const views: FacetView[] = [];
        const keys = this.facetKeys();
        const source = this.keptView(SOURCE_FACET, (value) => SOURCE_LABELS[value] ?? value);
        // Source keeps SDX-11's empty body once the answer named it (RFS-08).
        if (source.items.length > 0 || keys.includes(SOURCE_FACET)) {
            views.push(source);
        }
        const rows = this.typeRows();
        const aliases = this.aliasRows();
        const typeAsked = keys.includes(TYPE_FACET);
        // The alias rows ride the type menu (SDX-12), so an answer carrying an alias facet
        // without a type facet still shows them (SDX-11's title rule does not hide them).
        if (rows.length > 0 || typeAsked || aliases.length > 0) {
            const selected = this.typeSelection();
            const selectedAliases = this.aliasSelection();
            views.push({
                key: TYPE_FACET,
                title: FACET_TITLES[TYPE_FACET],
                selectable: true,
                items: [
                    ...rows.map((row) => ({
                        value: row.value,
                        label: nameDisplay(row.value) ?? row.value,
                        count: row.count,
                        checked: selected.includes(row.value),
                    })),
                    // The alias rows ride the same menu, after the type rows (SDX-12). A row's value is
                    // its alias and its `aliasOfType` the type it belongs to, so a tick names the pair
                    // and not the alias alone (SDX-14). The label qualifies the alias with the type's
                    // display name: an alias is author text and never translates, the type's does (DD-136).
                    ...aliases.map((row) => ({
                        value: row.alias,
                        label: `${row.alias} (${nameDisplay(row.typeName) ?? row.typeName})`,
                        count: row.count,
                        checked: selectedAliases.some((pair) => sameAlias(pair, row)),
                        aliasOfType: row.typeName,
                        guid: row.guid,
                    })),
                ],
            });
        }
        // A relation section shows only with rows (RFS-08): the legacy dropped an empty facet.
        for (const key of RELATION_FACETS) {
            const view = this.keptView(key, undefined);
            if (view.items.length > 0) {
                views.push(view);
            }
        }
        return views;
    });

    /**
     * Every entity of the search is listed (the legacy equality, SRH-04); by
     * meaning, once a page came back short or 1,000 are shown, as a search
     * by meaning counts what it was asked for (SBW-04, DD-479, VSR-05).
     */
    readonly allLoaded = computed(() => {
        if (this.loading()) {
            return false;
        }
        if (this.byMeaning()) {
            return !this.lastPageFull() || this.entries().length >= MAX_NEAREST;
        }
        return this.entries().length >= this.total();
    });

    /** Cards render (SRH-05). */
    readonly hasResults = computed(() => this.entries().length > 0);

    /** The no-results pair renders (SRH-06): answered zero, or nothing to ask. */
    readonly noResults = computed(() => !this.loading() && this.entries().length === 0 && this.total() === 0);

    /** The search's text, `""` for the explore landings (the hero's field reads it). */
    readonly queryText = signal("");

    constructor() {
        // A mode chosen in the settings panel searches the shown query again
        // (SBX-02); the store ends with the search subtree, and so does this.
        this.searchMode.changed.pipe(takeUntilDestroyed()).subscribe(() => this.modeChanged());
    }

    /** Mark the held failures shown ({@link alertOnFailure}, DD-871). */
    handled(): void {
        this.failures.set([]);
    }

    /**
     * The hero's submit (SRH-01, SRH-02, SDX-06): the query is the search,
     * and the facet selection clears — the legacy `onQuerySubmitted`
     * cleared `filters` before navigating, now for the sidebar's checks
     * too (the rule SRH-02 already had for the explore filter). The layout
     * navigates to the results route alongside; the URL carries the text
     * (SRH-02, DD-219).
     * @param query the submitted query, `null` for a cleared field
     */
    run(query: string | null): void {
        this.queryText.set(query ?? "");
        this.typeSelection.set([]);
        this.aliasSelection.set([]);
        this.picks.set({});
        this.restart(true);
    }

    /**
     * The resolver twin (SRH-02, the legacy `QueryResolver`): the URL's
     * `?query=` is the screen's state — on arrival and on every
     * query-parameter change the query follows the URL, and the type
     * selection survives (SDX-06: the resolver set the store's query,
     * never its filters). The resolver ran on EVERY arrival, query-less
     * included (its `query = ''` default is what lists everything, DD-221);
     * a text the store has already run re-runs nothing — the hero's submit
     * ran it, and the same-URL navigation is a no-op.
     * @param query the URL's query, empty when the parameter is absent
     */
    applyUrl(query = ""): void {
        if (query === this.queryText() && this.searched) {
            return;
        }
        this.queryText.set(query);
        this.restart(true);
    }

    /**
     * A browse card's explore button (SRH-08): the empty query and the
     * card's type in the session selection — the legacy `directTo*` set
     * the in-memory filters and navigated, the URL carried nothing. The
     * selection list is the same field the sidebar ticks (DD-425's
     * consequence: one wire field, one signal).
     * @param typeName the type to explore (the card's own type, DV-84)
     */
    explore(typeName: string): void {
        this.queryText.set("");
        this.typeSelection.set([typeName]);
        this.aliasSelection.set([]);
        this.picks.set({});
        this.restart(true);
    }

    /**
     * A checkbox of the type facet (SDX-04, UIC-34): tick and the value
     * joins the selection, untick and it leaves; the search restarts at
     * page one (SRH-04's restart rule) and the narrowed counts keep every
     * seen value visible (SDX-07, DD-426).
     *
     * An alias row arrives with {@link aliasOfType}, the type its alias belongs to:
     * its tick joins the alias pairs instead of the type names, so the filter narrows
     * to that one type and alias and nothing else (SDX-14, DD-971). The two kinds of
     * tick share the one menu and combine in the one search.
     * @param value the facet value's wire name (a type name, or an alias)
     * @param checked the checkbox's new state
     * @param aliasOfType the type an alias row belongs to, absent on a type row
     */
    toggleType(value: string, checked: boolean, aliasOfType?: string, guid?: string): void {
        if (aliasOfType === undefined) {
            const selected = this.typeSelection();
            const left = selected.filter((name) => name !== value);
            this.typeSelection.set(checked ? [...left, value] : left);
        } else {
            const pairs = this.aliasSelection();
            const current = pairs.find((pair) => sameAlias(pair, { alias: value, guid, typeName: aliasOfType }));
            const wanted = { alias: value, guid: guid ?? current?.guid, typeName: aliasOfType };
            const left = pairs.filter((pair) => pair !== current);
            this.aliasSelection.set(checked ? [...left, wanted] : left);
        }
        this.restart(false);
    }

    /**
     * A checkbox of any section (RFS-05, RFS-06): the type menu's rows go to
     * {@link toggleType}; a source or relation row joins or leaves its section's
     * ticks, and the search restarts at page one with the seen rows kept (RFS-07).
     * @param key the section's door name
     * @param value the row's value: a source value, a related entity's GUID, a type name or an alias
     * @param checked the checkbox's new state
     * @param aliasOfType the type an alias row belongs to, absent elsewhere
     * @param guid an alias row's vocabulary GUID, absent elsewhere
     */
    toggle(key: string, value: string, checked: boolean, aliasOfType?: string, guid?: string): void {
        if (!KEPT_FACETS.includes(key)) {
            this.toggleType(value, checked, aliasOfType, guid);
            return;
        }
        const ticked = this.picks()[key] ?? [];
        const left = ticked.filter((picked) => picked !== value);
        this.picks.update((picks) => ({ ...picks, [key]: checked ? [...left, value] : left }));
        this.restart(false);
    }

    /**
     * Ask for the next page (SRH-04): the container's sentinel or button,
     * guarded against a flight and against the end of the list.
     */
    nextPage(): void {
        if (this.loading() || this.allLoaded()) {
            return;
        }
        this.load();
    }

    /**
     * A new mode from the settings (SBX-02, SBW-05): a search that has a
     * query restarts at its first page, the type selection kept; without a
     * query there is nothing to search differently. The mode is already
     * stored when `changed` emits (`SearchModeService.set` writes the
     * preference first), so the query is the whole condition.
     */
    private modeChanged(): void {
        if (this.queryText().trim() !== "") {
            this.restart(true);
        }
    }

    /**
     * Restart at page one (SRH-04: a query change resets the accumulated
     * list, the legacy `shareReplay` on the query object). A query change
     * also resets the facet seen set (SDX-07); a facet toggle keeps it —
     * that is what its values were kept for (DD-426).
     * @param resetFacets whether the query changed (the seen set's reset rule)
     */
    private restart(resetFacets: boolean): void {
        this.entries.set([]);
        this.total.set(0);
        this.lastPageFull.set(true);
        this.offset = 0;
        if (resetFacets) {
            this.typeRows.set([]);
            this.aliasRows.set([]);
            this.keptRows.set({});
            this.facetKeys.set([]);
        }
        this.load();
    }

    /**
     * The door body of the current page (VSR-03): the query's words, the
     * mode that ranks them (Words asks `keyword`, ASV-01 — an empty query
     * asks it too, as the door refuses a meaning mode without words,
     * ASV-06), the sidebar's four facets, and the page. A selection filters
     * the selected types and every type under them (VSR-04, DD-600); with
     * no selection the body carries no filter, and the door answers every
     * entity (AVR-11).
     */
    private request(): ViewSearchRequest {
        const selection = [...this.typeSelection()];
        const aliases = [...this.aliasSelection()];
        const legs: ViewSearchFilters[] = [];
        if (selection.length > 0) {
            legs.push({ typeName: selection }, { superTypeNames: selection });
        }
        for (const pair of aliases) {
            // An alias tick is its own leg of the `any`: the entity's type must be the pair's type and
            // its alias the pair's alias, so a tick answers exactly that pair and no other (SDX-14).
            legs.push({
                all: [
                    {
                        typeAlias:
                            pair.guid !== undefined && !sameTypeAliasGuid(pair.guid, pair.alias)
                                ? [pair.guid, pair.alias]
                                : pair.alias,
                    },
                    { typeName: pair.typeName },
                ],
            });
        }
        // One leg per section with a tick (RFS-06, DD-1094): a section's list widens, the legs narrow.
        const sections: ViewSearchFilters[] = legs.length > 0 ? [{ any: legs }] : [];
        for (const key of KEPT_FACETS) {
            const ticked = this.picks()[key] ?? [];
            if (ticked.length > 0) {
                sections.push({ [key]: [...ticked] });
            }
        }
        const facets: Record<string, { size: number }> = {};
        for (const key of [SOURCE_FACET, TYPE_FACET, ALIAS_FACET, ...RELATION_FACETS]) {
            facets[key] = { size: TYPE_FACET_SIZE };
        }
        let filters: ViewSearchFilters | undefined;
        if (sections.length === 1) {
            filters = sections[0];
        } else if (sections.length > 1) {
            filters = { all: sections };
        }
        return {
            query: this.queryText(),
            mode: this.doorMode(),
            ...(filters === undefined ? {} : { filters }),
            facets,
            limit: SearchStore.PAGE_SIZE,
            offset: this.offset,
        };
    }

    /**
     * The door's ranking mode (VSR-03, ASV-01): the stored mode's door name,
     * Words being `keyword`. A meaning mode needs words to embed (ASV-06), so
     * an empty query asks `keyword` whatever the stored mode is (SBW-03's
     * rule, the same one the header's count follows).
     */
    private doorMode(): ViewSearchMode {
        if (!this.byMeaning()) {
            return "keyword";
        }
        return this.mode() === "hybrid" ? "hybrid" : "semantic";
    }

    /**
     * Run the current search's next page (SDX-01, VSR-03): one door, whatever
     * the mode — the body's `mode` key names it (ASV-01, DD-602). The read
     * seam holds the lifecycle (22.2, DD-907): a newer ask supersedes the one
     * in flight, so a restart's fresh ask drops the old query's late answer
     * (FCH-01), and the provider's destroy ends the read (FCH-04).
     */
    private load(): void {
        this.searched = true;
        const byMeaning = this.byMeaning();
        this.read.ask(this.door.search(this.request()), {
            next: (answer) => {
                this.total.set(answer.total);
                this.entries.update((entries) => [...entries, ...answer.cards]);
                this.lastPageFull.set(answer.cards.length >= SearchStore.PAGE_SIZE);
                this.offset += SearchStore.PAGE_SIZE;
                this.applyFacets(answer.facets);
            },
            error: (error: unknown) => {
                if (byMeaning && isEmbeddingOff(error)) {
                    this.meaningUnavailable();
                    return;
                }
                this.failures.update((held) => [
                    ...held,
                    // The legacy pipeline's quiet task line ("…loading a page
                    // of search results"), as the alert's message.
                    {
                        severity: "error",
                        message: $localize`:@@search.services.appSearchResults.loading:Loading a page of search results`,
                    },
                ]);
            },
        });
    }

    /**
     * A server without search by meaning (SBW-06): say so and store Words,
     * whose change searches again by the query's words (SBX-02).
     */
    private meaningUnavailable(): void {
        this.failures.update((held) => [
            ...held,
            {
                severity: "warning",
                message: $localize`:@@search.mode.unavailable:Search by meaning is not available on this server`,
            },
        ]);
        // Stored as Words: the setting's change searches again (SBX-02).
        this.searchMode.set("words");
    }

    /**
     * Fold one answer's facets into the sidebar's state (SDX-02, SDX-07,
     * SDX-10, SDX-11, SDX-12, SDX-13, VSR-06, VSR-11): the type facet merges with the
     * seen rows — the answer's values and counts first, in answer order, then the
     * values the narrowed answer no longer carries with their last counts (DD-426) —
     * and the rest is replaced as answered. The type facet lists only the types a
     * person can meaningfully filter, the icon map's metamodel set (SDX-10, DD-953):
     * the Atlas internals (`_`/`__` prefixed) and the base-model supertypes the create
     * picker already hides (EDT-04, MMS-07, DV-180) are dropped here and never reach
     * the seen rows, so a narrowing answer that carries none keeps them off the list
     * too. The alias facet merges the same way, keyed by its type and alias together so
     * two types sharing an alias stay two rows (SDX-13, DD-973), and keeps only the
     * pairs whose type the icon map names (SDX-10's boundary extended, DD-973). The
     * alias facet never rides as its own menu — its rows render inside the type menu —
     * so it is dropped from the other facets beside the type facet. A non-type facet
     * the answer named but left empty rides as its key alone (SDX-11, DD-954) — the
     * legacy `FilterService` dropped an empty facet (SDX-03), Aurelius keeps the title
     * and lets the body stand empty.
     * @param facets the answer's facet counts, keyed by the door's names (AVR-08)
     */
    private applyFacets(facets: Record<string, FacetEntry[]>): void {
        const fresh = (facets[TYPE_FACET] ?? []).filter(
            (entry) => typeof entry.value === "string" && Object.hasOwn(TYPE_ICONS, entry.value),
        );
        const freshValues = new Set(fresh.map((entry) => `${entry.value}`));
        const kept = this.typeRows().filter((row) => !freshValues.has(row.value));
        this.typeRows.set([...fresh.map((entry) => ({ value: `${entry.value}`, count: entry.count })), ...kept]);
        const freshAliases = (facets[ALIAS_FACET] ?? []).filter(
            (entry) =>
                typeof entry.value === "string" &&
                typeof entry.typeName === "string" &&
                Object.hasOwn(TYPE_ICONS, entry.typeName),
        );
        const previousAliases = this.aliasRows();
        const freshRows = freshAliases.map((entry) => ({
            alias: `${entry.value}`,
            guid: entry.guid,
            typeName: `${entry.typeName}`,
            count: entry.count,
        }));
        const keptAliases = previousAliases.filter((row) => !freshRows.some((fresh) => sameAlias(fresh, row)));
        this.aliasRows.set([...freshRows, ...keptAliases]);
        this.facetKeys.set(Object.keys(facets));
        const sections: Record<string, readonly KeptRow[]> = { ...this.keptRows() };
        for (const key of KEPT_FACETS) {
            sections[key] = mergeKept(sections[key] ?? [], facets[key] ?? [], key !== SOURCE_FACET);
        }
        this.keptRows.set(sections);
    }

    /**
     * A source or relation section as the screen renders it (RFS-03, RFS-04): its
     * seen rows, ticked where the section's ticks name them.
     * @param key the section's door name
     * @param label the row label from its value, absent for a relation, whose label is the answered name
     */
    private keptView(key: string, label: ((value: string) => string) | undefined): FacetView {
        const ticked = this.picks()[key] ?? [];
        return {
            key,
            title: FACET_TITLES[key] ?? key,
            selectable: true,
            items: (this.keptRows()[key] ?? []).map((row) => ({
                value: row.value,
                label: label === undefined ? row.label : label(row.value),
                count: row.count,
                checked: ticked.includes(row.value),
            })),
        };
    }
}

/**
 * One section's seen rows after an answer (RFS-07, DD-1095): the answer's rows
 * first, in answer order, then the rows the narrowed answer no longer carries
 * with their last counts. A relation row is keyed by its GUID and labelled with
 * its name (RFS-04); a source row by its value.
 * @param seen the rows shown so far for the current query
 * @param entries the answer's entries of the section
 * @param byGuid whether the section's rows are related entities
 */
function mergeKept(seen: readonly KeptRow[], entries: readonly FacetEntry[], byGuid: boolean): KeptRow[] {
    const fresh = entries
        .filter((entry) => !byGuid || typeof entry.guid === "string")
        .map((entry) => ({
            value: byGuid ? `${entry.guid}` : `${entry.value}`,
            label: `${entry.value}`,
            count: entry.count,
        }));
    const values = new Set(fresh.map((row) => row.value));
    return [...fresh, ...seen.filter((row) => !values.has(row.value))];
}

/**
 * Whether a failed request is the door's answer that the server has no search
 * by meaning (SBM-06, ASV-09, VSR-08): a 404 carrying `AURELIUS-404-00-001`.
 * @param error what the request failed with
 */
function isEmbeddingOff(error: unknown): boolean {
    return (
        error instanceof HttpErrorResponse &&
        error.status === 404 &&
        (error.error as { errorCode?: string } | null)?.errorCode === EMBEDDING_OFF
    );
}
