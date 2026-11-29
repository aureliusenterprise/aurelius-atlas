import { provideHttpClient } from "@angular/common/http";
import { HttpTestingController, provideHttpClientTesting } from "@angular/common/http/testing";
import { Component, inject } from "@angular/core";
import { TestBed } from "@angular/core/testing";
import { describe, expect, it } from "vitest";

import fixture from "../../../tests/fixtures/lineage-graph.extract.json";

import { LineageModelState } from "./lineage-state";
import { LineageReadState } from "./lineage-read-state";

/**
 * The page-scoped lineage read (22.4, LGY-01..06): the store the plan's risk
 * row asks to pin in a unit test — the three fetch states on the new owner,
 * with no box and no drawer in sight. A tiny host owns the store, because it
 * injects `DestroyRef` (FCH-04, DD-924) and only a component lifecycle can
 * destroy it.
 */
/** The LDG-01 call for one guid. */
const lineageCall = (guid: string) => (req: { url: string; params: { get(key: string): string | null } }) =>
    req.url === "/lineage-model/" && req.params.get("guid") === guid;

/** The 8.2 chain's answer for the fixture graph (DD-391). */
const MODEL_ANSWER = { model: fixture.model, metadata: [{ id: "e-1", data: { owner: "team-a" } }] };

/** The host that owns the store, so destroy has a lifecycle (FCH-04). */
@Component({ template: "", providers: [LineageReadState] })
class Host {
    readonly read = inject(LineageReadState);
}

function setup(): {
    read: LineageReadState;
    shared: LineageModelState;
    httpMock: HttpTestingController;
    destroy: () => void;
} {
    TestBed.configureTestingModule({
        imports: [Host],
        providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    const fixture = TestBed.createComponent(Host);
    fixture.detectChanges(); // the store's constructor runs in the fixture's injection context
    const host = fixture.componentInstance;
    return {
        read: host.read,
        shared: TestBed.inject(LineageModelState),
        httpMock: TestBed.inject(HttpTestingController),
        destroy: () => fixture.destroy(),
    };
}

describe("Lineage read store (22.4, LGY-01..06)", () => {
    it("LGY-02, DD-921: the shared store owns no read — the page store does", () => {
        // The split, pinned on the shapes: the root store has no call and no
        // loading flag (they left with 22.4), and the read lives here —
        // `loading` and `load` exist on the page store only.
        const { read, shared } = setup();
        const root = shared as unknown as Record<string, unknown>;
        expect(root["load"]).toBeUndefined();
        expect(root["loading"]).toBeUndefined();
        expect(typeof read.load).toBe("function");
        expect(read.loading()).toBe(true); // pending from creation (LDG-10)
    });

    it("LGY-06: the store begins pending and a model lands as drawn", () => {
        const { read, shared, httpMock } = setup();

        // Pending (LDG-10): the store starts there, before any answer — the
        // box shows the loading line for it, never the empty message.
        expect(read.loading()).toBe(true);
        expect(read.model()).toBeNull();

        read.load("ds-1");
        expect(read.loading()).toBe(true);

        httpMock.expectOne(lineageCall("ds-1")).flush(MODEL_ANSWER);

        // Drawn: the answer's model and rows land on the shared signals
        // (DD-922), and the store's own reads show them.
        expect(read.loading()).toBe(false);
        expect(read.model()).toBe(shared.model());
        expect(read.model()?.views).toHaveLength(1);
        expect(shared.metadata()).toEqual(MODEL_ANSWER.metadata);
    });

    it("LGY-06: the 204, a failure, and an unreadable document all rest empty", () => {
        const { read, shared, httpMock } = setup();

        // The 204 is an empty answer (LDG-03), not an error.
        read.load("ds-1");
        httpMock.expectOne(lineageCall("ds-1")).flush(null, { status: 204, statusText: "No Content" });
        expect(read.loading()).toBe(false);
        expect(read.model()).toBeNull();
        expect(shared.model()).toBeNull();

        // A failure rests the same way (DD-392's single fallback — the drawer
        // is the error channel, not this store).
        read.load("ds-1");
        httpMock.expectOne(lineageCall("ds-1")).flush({}, { status: 502, statusText: "Bad Gateway" });
        expect(read.loading()).toBe(false);
        expect(read.model()).toBeNull();

        // A document the reader cannot parse (LDG-11) rests there too.
        read.load("ds-1");
        httpMock.expectOne(lineageCall("ds-1")).flush({ model: '{"not_ar3": true}', metadata: [] });
        expect(read.loading()).toBe(false);
        expect(read.model()).toBeNull();
    });

    it("LGY-03: a new read releases the old document before it asks", () => {
        const { read, shared, httpMock } = setup();

        read.load("ds-1");
        httpMock.expectOne(lineageCall("ds-1")).flush(MODEL_ANSWER);
        shared.selected.set("e-1");
        shared.drawnViewId.set("view-1");
        shared.categories.set({ "e-1": "bronze" });

        read.load("ds-2");

        // The replaced document leaves with everything keyed into it (LGY-03):
        // no half-painted diagram while the next answer is in flight.
        expect(shared.model()).toBeNull();
        expect(shared.metadata()).toEqual([]);
        expect(shared.selected()).toBeNull();
        expect(shared.drawnViewId()).toBeNull();
        expect(shared.categories()).toBeNull();
        // UIC-31's picks are keyed by category name and live for the session.
        expect(shared.categoryColors()).toBeNull();
        expect(read.loading()).toBe(true);

        httpMock.expectOne(lineageCall("ds-2")).flush(null, { status: 204, statusText: "No Content" });
    });

    it("LGY-03, FCH-01: a superseded answer paints nothing", () => {
        const { read, shared, httpMock } = setup();

        read.load("ds-1");
        read.load("ds-2");
        const first = httpMock.expectOne(lineageCall("ds-1"));
        const second = httpMock.expectOne(lineageCall("ds-2"));

        // The late answer of the superseded ask lands first: nothing paints
        // and the flag still waits for the current ask (FCH-01, FCH-03).
        first.flush(MODEL_ANSWER);
        expect(shared.model()).toBeNull();
        expect(read.loading()).toBe(true);

        second.flush(null, { status: 204, statusText: "No Content" });
        expect(read.loading()).toBe(false);
        expect(shared.model()).toBeNull();
    });

    it("LGY-04, DD-924: destroying the page store empties the shared surface", () => {
        const { read, shared, httpMock, destroy } = setup();

        read.load("ds-1");
        httpMock.expectOne(lineageCall("ds-1")).flush(MODEL_ANSWER);
        shared.selected.set("e-1");
        shared.categoryColors.set({ bronze: "#654321" });

        destroy();

        // The page is gone: the model, the metadata, and everything keyed into
        // it leave, so a quickview opened later cannot answer from them. The
        // session's picked colours stay (DD-420).
        expect(shared.model()).toBeNull();
        expect(shared.metadata()).toEqual([]);
        expect(shared.selected()).toBeNull();
        expect(shared.drawnViewId()).toBeNull();
        expect(shared.categories()).toBeNull();
        expect(shared.categoryColors()).toEqual({ bronze: "#654321" });
    });

    it("LGY-01, DD-921: an empty guid releases and sends nothing", () => {
        // The screen's way of saying the layout carries no Lineage Model box
        // (LDG-09): the previous document releases, and no call leaves (the
        // legacy sent one only for a page with the box).
        const { read, shared, httpMock } = setup();

        read.load("ds-1");
        httpMock.expectOne(lineageCall("ds-1")).flush(MODEL_ANSWER);

        read.load("");

        expect(shared.model()).toBeNull();
        expect(read.loading()).toBe(false); // the empty state is a rest, not a wait
        httpMock.expectNone(() => true);
    });
});
