import { provideHttpClient } from "@angular/common/http";
import { HttpTestingController, provideHttpClientTesting } from "@angular/common/http/testing";
import { Component, inject } from "@angular/core";
import { TestBed } from "@angular/core/testing";
import { EntityCard, FacetEntry, ViewSearchAnswer } from "aurelius-atlas-data-access";

import { SearchMode, SearchModeService } from "../settings/search-mode.service";
import { SearchStore } from "./search.store";

/** The search door's endpoint (VSR-03, AVR-01, APC-11). */
const DOOR = "/api/aurelius/v1/search";

/** Every request asks the sidebar's nine facets at DD-093's size: source, type, alias and the six relations (RFS-02). */
const FACETS = {
    sourceType: { size: 100 },
    typeName: { size: 100 },
    typeAlias: { size: 100 },
    "related.dataDomain": { size: 100 },
    "related.dataEntity": { size: 100 },
    "related.dataset": { size: 100 },
    "related.system": { size: 100 },
    "related.collection": { size: 100 },
    "related.person": { size: 100 },
};

/**
 * Build a door answer: a page of cards named `entity-<offset>…` so
 * accumulation is visible, with the sidebar's facet counts beside it (AVR-08).
 */
function page(
    offset: number,
    count: number,
    total: number,
    facets: Record<string, FacetEntry[]> = {},
): ViewSearchAnswer {
    return {
        cards: Array.from({ length: count }, (_, i): EntityCard => ({
            guid: `g${offset + i}`,
            typeName: "DataSet",
            displayText: `entity-${offset + i}`,
            status: "ACTIVE",
            stale: false,
        })),
        facets,
        total,
    };
}

/** The type facet the door answers (VSR-06); the sidebar no longer asks `status` or `owner` (RFS-01). */
function typeFacet(entries: [string, number][]): Record<string, FacetEntry[]> {
    return {
        typeName: entries.map(([value, count]) => ({ value, count })),
    };
}

/** The type and alias facets, the alias rows as the door answers them (VSR-11): `[alias, typeName, count]`. */
function aliasFacet(
    types: [string, number][],
    aliases: [string, string, number, string?][],
): Record<string, FacetEntry[]> {
    return {
        ...typeFacet(types),
        typeAlias: aliases.map(([value, typeName, count, guid]) => ({ value, count, typeName, guid })),
    };
}

function setup() {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting(), SearchStore] });
    return { store: TestBed.inject(SearchStore), httpMock: TestBed.inject(HttpTestingController) };
}

/** The host that owns the store, so destroy has a lifecycle (FCH-04). */
@Component({ template: "", providers: [SearchStore] })
class Host {
    readonly store = inject(SearchStore);
}

function setupHost(): { store: SearchStore; httpMock: HttpTestingController; destroy: () => void } {
    TestBed.configureTestingModule({
        imports: [Host],
        providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    const fixture = TestBed.createComponent(Host);
    fixture.detectChanges(); // the store's constructor runs in the fixture's injection context
    return {
        store: fixture.componentInstance.store,
        httpMock: TestBed.inject(HttpTestingController),
        destroy: () => fixture.destroy(),
    };
}

describe("SearchStore (SRH-02..06, SDX-01..07, VSR-03..09)", () => {
    it("run posts the door body with the mode, the facets and the page of ten (VSR-03, SRH-04)", () => {
        const { store, httpMock } = setup();

        store.run("data");

        const request = httpMock.expectOne(DOOR);
        expect(request.request.method).toBe("POST");
        expect(request.request.body).toEqual({
            query: "data",
            mode: "keyword",
            facets: FACETS,
            limit: 10,
            offset: 0,
        });
        request.flush(page(0, 3, 3));
        expect(store.entries()).toHaveLength(3);
        expect(store.total()).toBe(3);
        expect(store.queryText()).toBe("data");
    });

    it("one answer feeds the list and the facet signal (SDX-02, VSR-06)", () => {
        const { store, httpMock } = setup();

        store.run("data");
        httpMock.expectOne(DOOR).flush(
            page(
                0,
                3,
                116,
                typeFacet([
                    ["m4i_data_attribute", 75],
                    ["m4i_data_domain", 9],
                ]),
            ),
        );

        // Cards and count read from the one answer (VSR-03); no second request exists (SDX-02).
        expect(store.entries()).toHaveLength(3);
        expect(store.total()).toBe(116);

        const facets = store.facets();
        expect(facets.map((facet) => facet.key)).toEqual(["typeName"]);

        const type = facets[0];
        expect(type.selectable).toBe(true);
        expect(type.title).toBe("Type");
        expect(type.items.map((item) => [item.value, item.count])).toEqual([
            ["m4i_data_attribute", 75],
            ["m4i_data_domain", 9],
        ]);
        // The value's display name rides the dictionary (SDX-08).
        expect(type.items[1].label).toBe("Data Domain");
    });

    it("pages accumulate at the offset and stop at the count (SRH-04, VSR-05)", () => {
        const { store, httpMock } = setup();

        store.run("gene");
        httpMock.expectOne(DOOR).flush(page(0, 10, 25));
        expect(store.entries()).toHaveLength(10);
        expect(store.allLoaded()).toBe(false);

        store.nextPage();
        const second = httpMock.expectOne(DOOR);
        expect(second.request.body).toMatchObject({ offset: 10, limit: 10 });
        second.flush(page(10, 10, 25));

        store.nextPage();
        httpMock.expectOne(DOOR).flush(page(20, 5, 25));
        expect(store.entries()).toHaveLength(25);
        expect(store.allLoaded()).toBe(true);

        // The end of the list: no further request (SRH-04's stop rule).
        store.nextPage();
        httpMock.expectNone(DOOR);
    });

    it("a query change resets the list to page one (SRH-04)", () => {
        const { store, httpMock } = setup();

        store.run("one");
        httpMock.expectOne(DOOR).flush(page(0, 10, 25));

        store.run("two");
        const request = httpMock.expectOne(DOOR);
        expect(request.request.body).toMatchObject({ query: "two", offset: 0 });
        request.flush(page(0, 1, 1));
        expect(store.entries()).toHaveLength(1);
    });

    it("ticking a type re-runs with the sub-type filter and checks the row (SDX-04, VSR-04)", () => {
        const { store, httpMock } = setup();

        store.run("data");
        httpMock.expectOne(DOOR).flush(
            page(
                0,
                3,
                116,
                typeFacet([
                    ["m4i_data_attribute", 75],
                    ["m4i_data_domain", 9],
                ]),
            ),
        );

        store.toggleType("m4i_data_domain", true);
        const request = httpMock.expectOne(DOOR);
        expect(request.request.body).toMatchObject({
            query: "data",
            filters: { any: [{ typeName: ["m4i_data_domain"] }, { superTypeNames: ["m4i_data_domain"] }] },
            offset: 0,
        });
        expect(store.typeSelection()).toEqual(["m4i_data_domain"]);
        request.flush(page(0, 1, 9, typeFacet([["m4i_data_domain", 9]])));
        expect(store.entries()).toHaveLength(1);

        const type = store.facets()[0];
        expect(type.items.find((item) => item.value === "m4i_data_domain")?.checked).toBe(true);
        expect(type.items.find((item) => item.value === "m4i_data_attribute")?.checked).toBe(false);
    });

    it("a duplicate tick keeps one copy of the type in the selection (SDX-04)", () => {
        const { store, httpMock } = setup();

        store.run("data");
        httpMock.expectOne(DOOR).flush(page(0, 3, 116, typeFacet([["m4i_data_domain", 9]])));

        store.toggleType("m4i_data_domain", true);
        httpMock.expectOne(DOOR).flush(page(0, 1, 9, typeFacet([["m4i_data_domain", 9]])));

        // A programmatic second tick of the same row must not duplicate the value.
        store.toggleType("m4i_data_domain", true);
        const request = httpMock.expectOne(DOOR);
        expect(request.request.body).toMatchObject({
            filters: { any: [{ typeName: ["m4i_data_domain"] }, { superTypeNames: ["m4i_data_domain"] }] },
        });
        request.flush(page(0, 1, 9, typeFacet([["m4i_data_domain", 9]])));
        expect(store.typeSelection()).toEqual(["m4i_data_domain"]);
    });

    it("the seen type values stay visible with their last counts while the counts narrow (SDX-07, DD-426)", () => {
        const { store, httpMock } = setup();

        store.run("data");
        httpMock.expectOne(DOOR).flush(
            page(
                0,
                3,
                116,
                typeFacet([
                    ["m4i_data_attribute", 75],
                    ["m4i_data_domain", 9],
                ]),
            ),
        );

        store.toggleType("m4i_data_domain", true);
        httpMock.expectOne(DOOR).flush(page(0, 1, 9, typeFacet([["m4i_data_domain", 9]])));

        // The narrowed answer carries its one type first; the value it no
        // longer carries keeps its last count and stays listed, unchecked.
        const rows = store.facets()[0].items;
        expect(rows.map((row) => [row.value, row.count, row.checked ?? false])).toEqual([
            ["m4i_data_domain", 9, true],
            ["m4i_data_attribute", 75, false],
        ]);

        // Unticking restores the broad answer and its counts (DD-426).
        store.toggleType("m4i_data_domain", false);
        const broad = httpMock.expectOne(DOOR);
        expect(broad.request.body).not.toHaveProperty("filters");
        broad.flush(
            page(
                0,
                3,
                116,
                typeFacet([
                    ["m4i_data_attribute", 75],
                    ["m4i_data_domain", 9],
                ]),
            ),
        );
        expect(store.facets()[0].items.map((row) => [row.value, row.count])).toEqual([
            ["m4i_data_attribute", 75],
            ["m4i_data_domain", 9],
        ]);
    });

    it("a query change resets the facet seen set (SDX-07)", () => {
        const { store, httpMock } = setup();

        store.run("data");
        httpMock.expectOne(DOOR).flush(
            page(
                0,
                3,
                116,
                typeFacet([
                    ["m4i_data_attribute", 75],
                    ["m4i_data_domain", 9],
                ]),
            ),
        );
        store.toggleType("m4i_data_domain", true);
        httpMock.expectOne(DOOR).flush(page(0, 1, 9, typeFacet([["m4i_data_domain", 9]])));

        store.run("other");
        httpMock.expectOne(DOOR).flush(page(0, 0, 0));
        // The seen rows are gone with the query; the next answer's facets stand alone.
        expect(store.facets()).toEqual([]);
    });

    it("the type facet drops internal and base-model types a person cannot pick (SDX-10, DD-953)", () => {
        const { store, httpMock } = setup();

        store.run("data");
        httpMock.expectOne(DOOR).flush(
            page(
                0,
                3,
                3,
                typeFacet([
                    ["m4i_data_domain", 9],
                    ["__AtlasEntity", 4],
                    ["Asset", 12],
                ]),
            ),
        );

        // The icon-map metamodel set is the boundary (EDT-04, MMS-07): the
        // `__`-prefixed internal and the base supertype leave the type facet.
        const type = store.facets().find((facet) => facet.key === "typeName");
        expect(type?.items.map((item) => item.value)).toEqual(["m4i_data_domain"]);
    });

    it("an answer with only unfilterable types keeps the type title empty (SDX-10, SDX-11)", () => {
        const { store, httpMock } = setup();

        store.run("data");
        httpMock.expectOne(DOOR).flush(
            page(0, 3, 3, {
                typeName: [
                    { value: "DataSet", count: 5 },
                    { value: "Process", count: 2 },
                ],
                status: [{ value: "ACTIVE", count: 7 }],
            }),
        );

        // Every type is a base supertype, so none is listed — but the facet the
        // answer named keeps its title over an empty body (SDX-11); a facet the
        // sidebar does not show, such as status, renders nowhere (RFS-01).
        const facets = store.facets();
        expect(facets.map((facet) => [facet.key, facet.items.length])).toEqual([["typeName", 0]]);
    });

    it("an answer naming no facet leaves the sidebar empty (SDX-11)", () => {
        const { store, httpMock } = setup();

        store.run("data");
        httpMock.expectOne(DOOR).flush(page(0, 3, 3));

        // No facet key in the answer: nothing to title, so the screen's own
        // "No filters available" twin stands (the all-empty case).
        expect(store.facets()).toEqual([]);
    });

    it("the type menu carries the type rows then the alias rows with qualified labels (SDX-12, SDX-13)", () => {
        const { store, httpMock } = setup();

        store.run("data");
        httpMock.expectOne(DOOR).flush(
            page(
                0,
                3,
                7,
                aliasFacet(
                    [
                        ["m4i_dataset", 5],
                        ["m4i_data_domain", 2],
                    ],
                    [
                        ["Kafka Topic", "m4i_dataset", 3],
                        ["Postgres Table", "m4i_dataset", 2],
                    ],
                ),
            ),
        );

        // The alias facet is none of the menus of its own (SDX-12).
        expect(store.facets().map((facet) => facet.key)).toEqual(["typeName"]);
        const rows = store.facets()[0].items;
        // The type rows first, then one row per alias pair (SDX-12).
        expect(rows.map((row) => [row.value, row.count])).toEqual([
            ["m4i_dataset", 5],
            ["m4i_data_domain", 2],
            ["Kafka Topic", 3],
            ["Postgres Table", 2],
        ]);
        // The type row is a plain name; the alias row is the alias qualified by the type's
        // display name — an alias is author text, the type name translates (SDX-13, DD-136).
        expect(rows.map((row) => row.label)).toEqual([
            "Dataset",
            "Data Domain",
            "Kafka Topic (Dataset)",
            "Postgres Table (Dataset)",
        ]);
        // Only the alias rows name the type they belong to (SDX-14).
        expect(rows.map((row) => row.aliasOfType)).toEqual([undefined, undefined, "m4i_dataset", "m4i_dataset"]);
    });

    it("an alias facet without a type facet still shows its rows (SDX-12, SDX-11)", () => {
        const { store, httpMock } = setup();

        store.run("data");
        httpMock.expectOne(DOOR).flush(
            page(0, 3, 3, {
                typeAlias: [{ value: "Kafka Topic", typeName: "m4i_dataset", count: 2 }],
                status: [{ value: "ACTIVE", count: 3 }],
            }),
        );

        // The answer named no type facet and carried no type rows, but the alias
        // facet's rows still render in the type menu (SDX-12).
        const facets = store.facets();
        expect(facets.map((facet) => facet.key)).toEqual(["typeName"]);
        expect(facets[0].items.map((row) => [row.value, row.label, row.aliasOfType])).toEqual([
            ["Kafka Topic", "Kafka Topic (Dataset)", "m4i_dataset"],
        ]);
    });

    it("two types sharing one alias keep two rows and two ticks (SDX-13, DD-973)", () => {
        const { store, httpMock } = setup();

        store.run("data");
        httpMock.expectOne(DOOR).flush(
            page(
                0,
                3,
                3,
                aliasFacet(
                    [
                        ["m4i_dataset", 2],
                        ["m4i_collection", 1],
                    ],
                    [
                        ["Kafka Topic", "m4i_dataset", 2],
                        ["Kafka Topic", "m4i_collection", 1],
                    ],
                ),
            ),
        );

        const rows = store.facets()[0].items;
        expect(rows.slice(2).map((row) => [row.value, row.label, row.count])).toEqual([
            ["Kafka Topic", "Kafka Topic (Dataset)", 2],
            ["Kafka Topic", "Kafka Topic (Collection)", 1],
        ]);

        // The two rows tick apart: each names its own pair (SDX-14).
        store.toggleType("Kafka Topic", true, "m4i_collection", "collection-guid");
        httpMock.expectOne(DOOR).flush(page(0, 1, 1));
        expect(store.facets()[0].items[3].checked).toBe(true);
        expect(store.facets()[0].items[2].checked).toBe(false);
    });

    it("an alias row of a type outside the icon map renders nowhere (SDX-10, DD-973)", () => {
        const { store, httpMock } = setup();

        store.run("data");
        httpMock.expectOne(DOOR).flush(
            page(
                0,
                3,
                3,
                aliasFacet(
                    [["m4i_dataset", 3]],
                    [
                        ["Kafka Topic", "m4i_dataset", 2],
                        ["Legacy Thing", "Process", 1],
                    ],
                ),
            ),
        );

        // The base supertype is no filterable type, so its alias row is out too.
        expect(store.facets()[0].items.map((row) => row.value)).toEqual(["m4i_dataset", "Kafka Topic"]);
    });

    it("an alias tick asks its own pair leg beside the type legs (SDX-14)", () => {
        const { store, httpMock } = setup();

        store.run("data");
        httpMock
            .expectOne(DOOR)
            .flush(page(0, 3, 5, aliasFacet([["m4i_dataset", 5]], [["Kafka Topic", "m4i_dataset", 3, "alias-guid"]])));

        store.toggleType("Kafka Topic", true, "m4i_dataset", "alias-guid");
        const request = httpMock.expectOne(DOOR);
        expect(request.request.body).toMatchObject({
            query: "data",
            offset: 0,
            filters: {
                any: [{ all: [{ typeAlias: ["alias-guid", "Kafka Topic"] }, { typeName: "m4i_dataset" }] }],
            },
        });
        request.flush(page(0, 3, 3, aliasFacet([["m4i_dataset", 3]], [["Kafka Topic", "m4i_dataset", 3]])));
        expect(store.facets()[0].items[1].checked).toBe(true);

        // A type tick joins the same `any`, the VSR-04 pair of legs untouched.
        store.toggleType("m4i_data_domain", true);
        const both = httpMock.expectOne(DOOR);
        expect(both.request.body).toMatchObject({
            filters: {
                any: [
                    { typeName: ["m4i_data_domain"] },
                    { superTypeNames: ["m4i_data_domain"] },
                    { all: [{ typeAlias: ["alias-guid", "Kafka Topic"] }, { typeName: "m4i_dataset" }] },
                ],
            },
        });
        both.flush(page(0, 0, 0));

        // Unticking the alias leaves only the type legs (SDX-14).
        store.toggleType("Kafka Topic", false, "m4i_dataset", "alias-guid");
        const typed = httpMock.expectOne(DOOR);
        expect(typed.request.body).toMatchObject({
            filters: { any: [{ typeName: ["m4i_data_domain"] }, { superTypeNames: ["m4i_data_domain"] }] },
        });
        typed.flush(page(0, 0, 0));
    });

    it("matches alias facet rows whose GUID differs only in case (DD-1047)", () => {
        const { store, httpMock } = setup();
        const lower = "00000000-0000-4000-8000-00000000000a";
        const upper = lower.toUpperCase();

        store.run("data");
        httpMock
            .expectOne(DOOR)
            .flush(page(0, 3, 5, aliasFacet([["m4i_dataset", 5]], [["Kafka Topic", "m4i_dataset", 3, lower]])));

        // The row arrives with the lower-case GUID; the tick carries the upper-case one.
        store.toggleType("Kafka Topic", true, "m4i_dataset", upper);
        const request = httpMock.expectOne(DOOR);
        expect(request.request.body).toMatchObject({
            filters: {
                any: [{ all: [{ typeAlias: [upper, "Kafka Topic"] }, { typeName: "m4i_dataset" }] }],
            },
        });
        request.flush(page(0, 3, 3, aliasFacet([["m4i_dataset", 3]], [["Kafka Topic", "m4i_dataset", 3, upper]])));

        // The narrowed answer carries the upper-case GUID; the row stays checked.
        expect(store.facets()[0].items[1].checked).toBe(true);

        // Unticking with the lower-case GUID removes the same pair.
        store.toggleType("Kafka Topic", false, "m4i_dataset", lower);
        const typed = httpMock.expectOne(DOOR);
        expect(typed.request.body).not.toHaveProperty("filters");
        typed.flush(page(0, 0, 0));
    });

    it("keeps an unknown UUID-shaped alias facet row as legacy text (DD-1049)", () => {
        const { store, httpMock } = setup();
        const legacy = "00000000-0000-4000-8000-00000000000A";

        store.run("data");
        httpMock.expectOne(DOOR).flush(page(0, 1, 1, aliasFacet([["m4i_dataset", 1]], [[legacy, "m4i_dataset", 1]])));

        expect(store.facets()[0].items.some((row) => row.value === legacy && row.aliasOfType === "m4i_dataset")).toBe(
            true,
        );
        store.toggleType(legacy, true, "m4i_dataset");
        const request = httpMock.expectOne(DOOR);
        expect(request.request.body.filters).toEqual({
            any: [{ all: [{ typeAlias: legacy }, { typeName: "m4i_dataset" }] }],
        });
        request.flush(page(0, 0, 0));
    });

    it("a hero submit clears the alias ticks too (SDX-06)", () => {
        const { store, httpMock } = setup();

        store.run("data");
        httpMock
            .expectOne(DOOR)
            .flush(page(0, 3, 3, aliasFacet([["m4i_dataset", 3]], [["Kafka Topic", "m4i_dataset", 2]])));
        store.toggleType("Kafka Topic", true, "m4i_dataset");
        httpMock.expectOne(DOOR).flush(page(0, 2, 2));

        store.run("fresh");
        const request = httpMock.expectOne(DOOR);
        expect(request.request.body).not.toHaveProperty("filters");
        request.flush(page(0, 0, 0));
    });

    it("the seen alias pairs stay visible with their last counts while the counts narrow (SDX-07, SDX-12)", () => {
        const { store, httpMock } = setup();

        store.run("data");
        httpMock.expectOne(DOOR).flush(
            page(
                0,
                3,
                7,
                aliasFacet(
                    [
                        ["m4i_dataset", 5],
                        ["m4i_data_domain", 2],
                    ],
                    [
                        ["Kafka Topic", "m4i_dataset", 3],
                        ["Postgres Table", "m4i_dataset", 2],
                    ],
                ),
            ),
        );

        store.toggleType("Kafka Topic", true, "m4i_dataset");
        httpMock
            .expectOne(DOOR)
            .flush(page(0, 3, 3, aliasFacet([["m4i_dataset", 3]], [["Kafka Topic", "m4i_dataset", 3]])));

        // The narrowed answer carries its one pair first; the pair it no longer
        // carries keeps its last count and stays listed, unchecked (DD-426's rule),
        // as does the type row the narrowed answer no longer counts.
        expect(store.facets()[0].items.map((row) => [row.value, row.count, row.checked ?? false])).toEqual([
            ["m4i_dataset", 3, false],
            ["m4i_data_domain", 2, false],
            ["Kafka Topic", 3, true],
            ["Postgres Table", 2, false],
        ]);
    });

    it("a query change resets the alias seen rows too (SDX-07)", () => {
        const { store, httpMock } = setup();

        store.run("data");
        httpMock
            .expectOne(DOOR)
            .flush(page(0, 3, 3, aliasFacet([["m4i_dataset", 3]], [["Kafka Topic", "m4i_dataset", 2]])));

        store.run("other");
        httpMock.expectOne(DOOR).flush(page(0, 0, 0, aliasFacet([["m4i_dataset", 0]], [])));
        // Only the new answer's rows stand: no alias row of the old query survives it.
        expect(store.facets()[0].items.map((row) => row.value)).toEqual(["m4i_dataset"]);
    });

    it("a hero submit clears the selection and a URL change keeps it (SDX-06, DD-425)", () => {
        const { store, httpMock } = setup();

        store.run("data");
        httpMock.expectOne(DOOR).flush(
            page(
                0,
                3,
                116,
                typeFacet([
                    ["m4i_data_attribute", 75],
                    ["m4i_data_domain", 9],
                ]),
            ),
        );
        store.toggleType("m4i_data_domain", true);
        httpMock.expectOne(DOOR).flush(page(0, 1, 9, typeFacet([["m4i_data_domain", 9]])));

        // The resolver twin of the SAME text re-runs nothing and clears nothing.
        store.applyUrl("data");
        httpMock.expectNone(DOOR);
        expect(store.typeSelection()).toEqual(["m4i_data_domain"]);

        // A different URL text (back/forward, a pasted link): the store
        // follows, the selection survives — the legacy resolver set the
        // store's query and never touched its filters (SDX-06).
        store.applyUrl("other");
        const request = httpMock.expectOne(DOOR);
        expect(request.request.body).toMatchObject({ query: "other", offset: 0 });
        expect(store.typeSelection()).toEqual(["m4i_data_domain"]);
        request.flush(page(0, 0, 0));

        // A hero submit clears it (the legacy onQuerySubmitted's reset).
        store.toggleType("m4i_field", true);
        httpMock.expectOne(DOOR).flush(page(0, 0, 0));
        expect(store.typeSelection()).toEqual(["m4i_data_domain", "m4i_field"]);
        store.run("fresh");
        httpMock.expectOne(DOOR).flush(page(0, 0, 0));
        expect(store.typeSelection()).toEqual([]);
    });

    it("a multi-select selection asks both fields for every selected name (VSR-04)", () => {
        const { store, httpMock } = setup();

        store.run("data");
        httpMock.expectOne(DOOR).flush(
            page(
                0,
                3,
                116,
                typeFacet([
                    ["m4i_data_attribute", 75],
                    ["m4i_data_domain", 9],
                ]),
            ),
        );

        store.toggleType("m4i_data_domain", true);
        httpMock.expectOne(DOOR).flush(page(0, 1, 9, typeFacet([["m4i_data_domain", 9]])));
        store.toggleType("m4i_data_attribute", true);
        const request = httpMock.expectOne(DOOR);
        expect(request.request.body).toMatchObject({
            filters: {
                any: [
                    { typeName: ["m4i_data_domain", "m4i_data_attribute"] },
                    { superTypeNames: ["m4i_data_domain", "m4i_data_attribute"] },
                ],
            },
        });
        request.flush(
            page(
                0,
                2,
                84,
                typeFacet([
                    ["m4i_data_attribute", 75],
                    ["m4i_data_domain", 9],
                ]),
            ),
        );
    });

    it("applyUrl follows the URL and re-runs nothing on the same text (SRH-02)", () => {
        const { store, httpMock } = setup();

        store.explore("m4i_data_domain");
        httpMock.expectOne(DOOR).flush(page(0, 1, 1));

        // The results screen's effect fires on arrival with the URL's
        // (absent) query — the store's "" matches, so the explore survives.
        store.applyUrl();
        store.applyUrl("");
        httpMock.expectNone(DOOR);
        expect(store.typeSelection()).toEqual(["m4i_data_domain"]);

        // A hero submit of "term" (run) followed by the URL effect (applyUrl
        // of the same text): one request, not two (DD-219's no-op guard).
        store.run("term");
        httpMock.expectOne(DOOR).flush(page(0, 1, 1));
        store.applyUrl("term");
        httpMock.expectNone(DOOR);

        // A different text (back/forward, a pasted link): the store follows.
        store.applyUrl("other");
        const request = httpMock.expectOne(DOOR);
        expect(request.request.body).toMatchObject({ query: "other", offset: 0 });
        request.flush(page(0, 1, 1));
        expect(store.queryText()).toBe("other");
    });

    it("explore searches the empty query with the card's type in the selection (SRH-08, DV-84)", () => {
        const { store, httpMock } = setup();

        store.explore("m4i_system");

        const request = httpMock.expectOne(DOOR);
        expect(request.request.body).toEqual({
            query: "",
            mode: "keyword",
            filters: { any: [{ typeName: ["m4i_system"] }, { superTypeNames: ["m4i_system"] }] },
            facets: FACETS,
            limit: 10,
            offset: 0,
        });
        request.flush(page(0, 2, 2));
        expect(store.entries()).toHaveLength(2);
    });

    it("the empty query with no selection asks no filter and lists everything (VSR-04, DD-221)", () => {
        const { store, httpMock } = setup();

        store.run(null);

        // The door answers an empty query with everything (AVR-11): the
        // every-entity marker left with the quick-search wire (DD-600).
        const request = httpMock.expectOne(DOOR);
        expect(request.request.body).toEqual({
            query: "",
            mode: "keyword",
            facets: FACETS,
            limit: 10,
            offset: 0,
        });
        expect(request.request.body).not.toHaveProperty("filters");
        request.flush(page(0, 3, 42));
        expect(store.entries()).toHaveLength(3);
        expect(store.total()).toBe(42);
    });

    it("a first arrival at a query-less URL fires the list-everything search (SRH-02, DD-221)", () => {
        const { store, httpMock } = setup();

        // Arriving at /search/results directly (a bookmark, a reload): the
        // legacy resolver ran on every arrival, its query='' default
        // included — the store's "" is not yet "already run".
        store.applyUrl();

        const request = httpMock.expectOne(DOOR);
        expect(request.request.body).toMatchObject({ query: "" });
        expect(request.request.body).not.toHaveProperty("filters");
        request.flush(page(0, 2, 2));
        expect(store.entries()).toHaveLength(2);
    });

    it("a zero answer renders as no results (SRH-06)", () => {
        const { store, httpMock } = setup();

        store.run("nothing");
        httpMock.expectOne(DOOR).flush(page(0, 0, 0));

        expect(store.noResults()).toBe(true);
        expect(store.hasResults()).toBe(false);
    });

    it("a failing page holds its failure and ends the load (SDX-01, DD-214, VSR-08)", () => {
        const { store, httpMock } = setup();

        store.run("boom");
        httpMock
            .expectOne(DOOR)
            .flush(
                { errorCode: "AURELIUS-400-00-002", errorMessage: "nope" },
                { status: 400, statusText: "Bad Request" },
            );

        expect(store.loading()).toBe(false);
        // The store holds the legacy quiet task line for the screen's relay
        // (DD-214's visible path, DD-871's seam) — byte-identical.
        expect(store.failures()).toEqual([{ severity: "error", message: "Loading a page of search results" }]);
    });

    it("a new search supersedes the page in flight and the old answer paints nothing (SRH-04, FCH-01)", () => {
        const { store, httpMock } = setup();

        store.run("one");
        const stale = httpMock.expectOne((request) => request.body.query === "one");

        // A second search while the first is still unanswered: the store asks
        // for it instead of dropping it (finding 1), and the seam makes the
        // second ask current.
        store.run("two");
        const fresh = httpMock.expectOne((request) => request.body.query === "two");
        expect(store.loading()).toBe(true);

        // The old query's answer lands late: it paints nothing — no cards, no
        // count, no facets — and the loading flag stays for the current ask.
        stale.flush(page(0, 3, 3, typeFacet([["m4i_data_domain", 9]])));
        expect(store.entries()).toEqual([]);
        expect(store.total()).toBe(0);
        expect(store.facets()).toEqual([]);
        expect(store.loading()).toBe(true);

        // The second answer is the one that shows.
        fresh.flush(page(0, 2, 2, typeFacet([["m4i_dataset", 2]])));
        expect(store.entries().map((card) => card.displayText)).toEqual(["entity-0", "entity-1"]);
        expect(store.total()).toBe(2);
        expect(store.facets()[0].items.map((item) => item.value)).toEqual(["m4i_dataset"]);
        expect(store.loading()).toBe(false);
        httpMock.verify();
    });

    it("a destroyed store drops a pending answer (FCH-04)", () => {
        const { store, httpMock, destroy } = setupHost();

        store.run("pending");
        const request = httpMock.expectOne(DOOR);
        expect(store.loading()).toBe(true);

        destroy(); // the search subtree is gone

        // The seam's teardown ends the read: the request is cancelled and its
        // answer can never paint.
        expect(request.cancelled).toBe(true);
        expect(() => request.flush(page(0, 3, 3))).toThrow();
        expect(store.entries()).toEqual([]);
        expect(store.total()).toBe(0);
        expect(store.loading()).toBe(false);
    });
});

/** Store a mode as the settings panel does (SBX-01, SBX-02). */
function chooseMode(mode: SearchMode): void {
    TestBed.inject(SearchModeService).set(mode);
}

describe("SearchStore by meaning (SBW-03..SBW-06, SBX-02, VSR-03/05/08/09)", () => {
    // The mode is a stored setting: every test starts, and leaves, with Words.
    beforeEach(() => localStorage.clear());
    afterEach(() => localStorage.clear());

    it("Meaning posts the door body with the semantic mode (VSR-03, ASV-01)", () => {
        const { store, httpMock } = setup();
        chooseMode("semantic");

        store.run("customer address");

        const request = httpMock.expectOne(DOOR);
        expect(request.request.method).toBe("POST");
        expect(request.request.body).toEqual({
            query: "customer address",
            mode: "semantic",
            facets: FACETS,
            limit: 10,
            offset: 0,
        });
        request.flush(page(0, 3, 3, typeFacet([["m4i_data_entity", 3]])));
        expect(store.entries()).toHaveLength(3);
        expect(store.facets()[0].items.map((item) => item.value)).toEqual(["m4i_data_entity"]);
        httpMock.verify();
    });

    it("Both posts the door body with the hybrid mode and the type filter (VSR-03, VSR-04)", () => {
        const { store, httpMock } = setup();
        chooseMode("hybrid");
        store.run("employee");
        httpMock.expectOne(DOOR).flush(page(0, 1, 1, typeFacet([["DataSet", 1]])));

        store.toggleType("DataSet", true);

        const request = httpMock.expectOne(DOOR);
        expect(request.request.body).toMatchObject({
            query: "employee",
            mode: "hybrid",
            filters: { any: [{ typeName: ["DataSet"] }, { superTypeNames: ["DataSet"] }] },
        });
        httpMock.verify();
    });

    it("an empty query lists in words whatever the mode (SBW-03, ASV-06)", () => {
        const { store, httpMock } = setup();
        chooseMode("semantic");

        store.run(null);

        // The door refuses a meaning mode without words (ASV-06): the body
        // carries the keyword mode while none of the query's words are there.
        expect(httpMock.expectOne(DOOR).request.body).toMatchObject({ mode: "keyword" });
        expect(store.byMeaning()).toBe(false);
        httpMock.verify();
    });

    it("by meaning a full page asks for the next and the header counts what is shown (SBW-04, VSR-05)", () => {
        const { store, httpMock } = setup();
        chooseMode("semantic");
        store.run("orders");
        httpMock.expectOne(DOOR).flush(page(0, 10, 10));

        expect(store.allLoaded()).toBe(false);
        expect(store.shownCount()).toBe(10);
        store.nextPage();
        const next = httpMock.expectOne(DOOR);
        expect(next.request.body).toMatchObject({ offset: 10, limit: 10 });
        next.flush(page(10, 4, 14));

        expect(store.shownCount()).toBe(14);
        expect(store.allLoaded()).toBe(true);
        store.nextPage();
        httpMock.verify();
    });

    it("by meaning the list ends at 1,000 entities, never past the door's window (SBW-04, VSR-05, ASV-08)", () => {
        const { store, httpMock } = setup();
        chooseMode("semantic");
        store.run("orders");

        for (let offset = 0; offset < 1000; offset += 10) {
            httpMock.expectOne(DOOR).flush(page(offset, 10, offset + 10));
            store.nextPage();
        }

        expect(store.entries()).toHaveLength(1000);
        expect(store.allLoaded()).toBe(true);
        // The window's end: offset + limit stays at most 1,000 (ASV-08).
        httpMock.verify();
    });

    it("a mode stored in the settings restarts a search with a query at page one, the selection kept (SBX-02, VSR-09)", () => {
        const { store, httpMock } = setup();
        store.run("orders");
        httpMock.expectOne(DOOR).flush(page(0, 10, 30, typeFacet([["DataSet", 30]])));
        store.toggleType("DataSet", true);
        httpMock.expectOne(DOOR).flush(page(0, 10, 30));

        chooseMode("hybrid");

        const request = httpMock.expectOne(DOOR);
        expect(request.request.body).toMatchObject({
            offset: 0,
            mode: "hybrid",
            filters: { any: [{ typeName: ["DataSet"] }, { superTypeNames: ["DataSet"] }] },
        });
        expect(store.entries()).toEqual([]);
        chooseMode("hybrid");
        httpMock.verify();
    });

    it("a mode stored without a query searches nothing until a query comes (SBX-02, VSR-09)", () => {
        const { store, httpMock } = setup();

        chooseMode("semantic");

        httpMock.verify();
        expect(store.mode()).toBe("semantic");
    });

    it("a server without search by meaning says so and searches by words again (SBW-06, VSR-08)", () => {
        const { store, httpMock } = setup();
        chooseMode("semantic");
        store.run("orders");

        httpMock
            .expectOne(DOOR)
            .flush({ errorCode: "AURELIUS-404-00-001", errorMessage: "off" }, { status: 404, statusText: "Not Found" });

        expect(store.failures()).toEqual([
            { severity: "warning", message: "Search by meaning is not available on this server" },
        ]);
        expect(store.mode()).toBe("words");
        const words = httpMock.expectOne(DOOR);
        expect(words.request.body).toMatchObject({ query: "orders", mode: "keyword" });
        httpMock.verify();
    });

    it("any other failure by meaning is the failed page's failure, the mode kept (SBW-06, VSR-08)", () => {
        const { store, httpMock } = setup();
        chooseMode("semantic");
        store.run("orders");

        httpMock.expectOne(DOOR).flush({ errorCode: "AURELIUS-503-00-001" }, { status: 503, statusText: "Down" });

        expect(store.failures()).toEqual([{ severity: "error", message: "Loading a page of search results" }]);
        expect(store.mode()).toBe("semantic");
        expect(store.loading()).toBe(false);
        httpMock.verify();
    });
});

/** An answer's source and relation facets (RLF-01..03): two related data entities share the name `Orders`. */
function relatedFacets(orders: number, sales: number): Record<string, FacetEntry[]> {
    return {
        sourceType: [
            { value: "Technical", count: orders + sales },
            { value: "Business", count: 1 },
        ],
        "related.dataEntity": [
            { value: "Orders", count: orders, guid: "e-orders-a" },
            { value: "Orders", count: 1, guid: "e-orders-b" },
        ],
        "related.system": sales > 0 ? [{ value: "Sales", count: sales, guid: "s-sales" }] : [],
    };
}

describe("SearchStore source and related sections (RFS-01..09)", () => {
    // The mode is a stored setting: every test starts, and leaves, with Words.
    beforeEach(() => localStorage.clear());
    afterEach(() => localStorage.clear());

    it("lists source, type and each relation with rows, in order, a relation per GUID (RFS-01, RFS-03, RFS-04, RFS-08)", () => {
        const { store, httpMock } = setup();

        store.run("data");
        httpMock
            .expectOne(DOOR)
            .flush(page(0, 3, 3, { ...typeFacet([["m4i_data_domain", 2]]), ...relatedFacets(5, 0) }));

        const facets = store.facets();
        // System answered no rows, so it is not shown (RFS-08).
        expect(facets.map((facet) => [facet.key, facet.title, facet.selectable])).toEqual([
            ["sourceType", "Source", true],
            ["typeName", "Type", true],
            ["related.dataEntity", "Data Entity", true],
        ]);
        expect(facets[0].items.map((row) => [row.value, row.label, row.count])).toEqual([
            ["Technical", "Technical", 5],
            ["Business", "Business", 1],
        ]);
        // Two `Orders` stay two rows, each ticked by its own GUID (RFS-04).
        expect(facets[2].items.map((row) => [row.value, row.label, row.count])).toEqual([
            ["e-orders-a", "Orders", 5],
            ["e-orders-b", "Orders", 1],
        ]);
        httpMock.verify();
    });

    it("an empty source facet keeps its title; an answer with no rows anywhere shows nothing to pick (RFS-08)", () => {
        const { store, httpMock } = setup();

        store.run("data");
        httpMock.expectOne(DOOR).flush(page(0, 3, 3, { sourceType: [], "related.person": [] }));

        expect(store.facets().map((facet) => [facet.key, facet.items.length])).toEqual([["sourceType", 0]]);
    });

    it("ticks widen within a section and narrow across sections, beside the type leg (RFS-02, RFS-06)", () => {
        const { store, httpMock } = setup();

        store.run("data");
        httpMock.expectOne(DOOR).flush(page(0, 3, 3, relatedFacets(5, 2)));

        store.toggle("related.dataEntity", "e-orders-a", true);
        httpMock.expectOne(DOOR).flush(page(0, 1, 1, relatedFacets(5, 2)));
        store.toggle("related.dataEntity", "e-orders-b", true);
        httpMock.expectOne(DOOR).flush(page(0, 1, 1, relatedFacets(5, 2)));
        store.toggle("sourceType", "Technical", true);
        httpMock.expectOne(DOOR).flush(page(0, 1, 1, relatedFacets(5, 2)));
        store.toggle("typeName", "m4i_field", true);

        const request = httpMock.expectOne(DOOR);
        expect(request.request.body.facets).toEqual(FACETS);
        expect(request.request.body.filters).toEqual({
            all: [
                { any: [{ typeName: ["m4i_field"] }, { superTypeNames: ["m4i_field"] }] },
                { sourceType: ["Technical"] },
                { "related.dataEntity": ["e-orders-a", "e-orders-b"] },
            ],
        });
        request.flush(page(0, 1, 1, relatedFacets(5, 2)));
        expect(
            store
                .facets()
                .find((facet) => facet.key === "related.dataEntity")
                ?.items.map((row) => row.checked),
        ).toEqual([true, true]);
        httpMock.verify();
    });

    it("unticking the last tick of a section drops its leg (RFS-06)", () => {
        const { store, httpMock } = setup();

        store.run("data");
        httpMock.expectOne(DOOR).flush(page(0, 3, 3, relatedFacets(5, 2)));
        store.toggle("related.system", "s-sales", true);
        httpMock.expectOne(DOOR).flush(page(0, 2, 2, relatedFacets(5, 2)));
        store.toggle("related.system", "s-sales", false);

        const request = httpMock.expectOne(DOOR);
        expect(request.request.body.filters).toBeUndefined();
        request.flush(page(0, 3, 3));
        httpMock.verify();
    });

    it("a narrowed answer keeps the seen rows with their last counts, so a tick can be undone (RFS-07)", () => {
        const { store, httpMock } = setup();

        store.run("data");
        httpMock.expectOne(DOOR).flush(page(0, 3, 3, relatedFacets(5, 2)));
        store.toggle("related.system", "s-sales", true);
        // The narrowed answer counts fewer Orders and names no Business and no second Orders.
        httpMock.expectOne(DOOR).flush(
            page(0, 2, 2, {
                sourceType: [{ value: "Technical", count: 2 }],
                "related.dataEntity": [{ value: "Orders", count: 2, guid: "e-orders-a" }],
                "related.system": [{ value: "Sales", count: 2, guid: "s-sales" }],
            }),
        );

        const facets = store.facets();
        expect(facets[0].items.map((row) => [row.value, row.count])).toEqual([
            ["Technical", 2],
            ["Business", 1],
        ]);
        expect(
            facets.find((facet) => facet.key === "related.dataEntity")?.items.map((row) => [row.value, row.count]),
        ).toEqual([
            ["e-orders-a", 2],
            ["e-orders-b", 1],
        ]);
        httpMock.verify();
    });

    it("a hero submit clears every tick and the seen rows; a mode change keeps the ticks (RFS-09)", () => {
        const { store, httpMock } = setup();

        store.run("data");
        httpMock.expectOne(DOOR).flush(page(0, 3, 3, relatedFacets(5, 2)));
        store.toggle("related.system", "s-sales", true);
        httpMock.expectOne(DOOR).flush(page(0, 2, 2, relatedFacets(5, 2)));

        chooseMode("hybrid");
        const kept = httpMock.expectOne(DOOR);
        expect(kept.request.body.filters).toEqual({ "related.system": ["s-sales"] });
        kept.flush(page(0, 2, 2, relatedFacets(5, 2)));

        store.run("other");
        const cleared = httpMock.expectOne(DOOR);
        expect(cleared.request.body.filters).toBeUndefined();
        cleared.flush(page(0, 1, 1, { "related.system": [] }));
        expect(store.facets()).toEqual([]);
        httpMock.verify();
    });
});
