/**
 * The History trail's read store (HST-03, HST-05, HST-06, HST-08, DD-817,
 * DD-820) and its in-place refresh (HST-19, DD-958): the newest page, the
 * older pages behind the eventKey cursor, the failures held for the shell's
 * relay, and the refresh a restore asks for — which clears nothing, keeps the
 * paged rows and the open rows, and coalesces behind a read in flight. The
 * pane's own rendering is specced at `history-tab.component.spec.ts`; this
 * file pins the store's signals on the wire. The store injects `DestroyRef`
 * (FCH-04), so a tiny host component owns it.
 */
import { provideHttpClient } from "@angular/common/http";
import { HttpTestingController, provideHttpClientTesting } from "@angular/common/http/testing";
import { Component, inject } from "@angular/core";
import { TestBed } from "@angular/core/testing";
import { of } from "rxjs";
import { describe, expect, it, vi } from "vitest";

import { AtlasEntitiesService, type EntityAuditEventV2 } from "aurelius-atlas-data-access";

import { AUDIT_RETRIEVE_LINE, AuditStore } from "./audit.store";

/** The entity the trail opens for. */
const GUID = "7a1b";
/** A second entity, for the guid-switch tests (finding 5). */
const OTHER_GUID = "9c2d";
/** The newest-page read (HST-08): the page size named explicitly (DD-820). */
const AUDIT_URL = `/api/atlas/v2/entity/${GUID}/audit?count=100`;
/** The second entity's newest-page read (finding 5). */
const OTHER_AUDIT_URL = `/api/atlas/v2/entity/${OTHER_GUID}/audit?count=100`;

/** One audit row of a page, newest first as the server answers it (AUD-08). */
function event(key: string, guid = GUID): EntityAuditEventV2 {
    return {
        entityId: guid,
        eventKey: `${key}:0`,
        timestamp: Number(key),
        user: "analyst-3",
        action: "ENTITY_UPDATE",
    };
}

/** A newest-first page of `count` rows ending at `newest` (HST-08). */
function page(newest: number, count: number): EntityAuditEventV2[] {
    return Array.from({ length: count }, (_, index) => event(String(newest - index)));
}

/** The host that owns the store, so destroy has a lifecycle (FCH-04). */
@Component({ template: "", providers: [AuditStore] })
class Host {
    readonly trail = inject(AuditStore);
}

function setup(): { trail: AuditStore; httpMock: HttpTestingController } {
    TestBed.configureTestingModule({
        imports: [Host],
        providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    const fixture = TestBed.createComponent(Host);
    fixture.detectChanges(); // the store's constructor runs in the fixture's injection context
    return { trail: fixture.componentInstance.trail, httpMock: TestBed.inject(HttpTestingController) };
}

describe("AuditStore (HST-03, HST-05, HST-06, HST-08)", () => {
    it("an open reads one newest page and lists the rows as answered (HST-03, AUD-08)", () => {
        const { trail, httpMock } = setup();

        trail.open(GUID);
        expect(trail.auditsLoading()).toBe(true);
        const request = httpMock.expectOne(AUDIT_URL);
        expect(request.request.method).toBe("GET");
        expect(request.request.params.get("offset")).toBeNull();
        expect(request.request.params.get("sortBy")).toBeNull(); // AUD-07's path
        request.flush(page(3, 2));

        expect(trail.auditsLoading()).toBe(false);
        expect(trail.audits().map((row) => row.eventKey)).toEqual(["3:0", "2:0"]);
        expect(trail.auditsAllLoaded()).toBe(true); // short page ends the trail
        httpMock.verify();
    });

    it("a second open while a read runs asks nothing (HST-03)", () => {
        const { trail, httpMock } = setup();

        trail.open(GUID);
        trail.open(GUID);
        httpMock.expectOne(AUDIT_URL).flush([]);
        httpMock.verify();
    });

    it("a failed read holds its failure once and leaves the list empty (HST-06)", () => {
        const { trail, httpMock } = setup();

        trail.open(GUID);
        httpMock.expectOne(AUDIT_URL).flush({}, { status: 500, statusText: "Server Error" });

        expect(trail.auditsLoading()).toBe(false);
        expect(trail.audits()).toEqual([]);
        expect(trail.failures()).toEqual([{ severity: "error", message: AUDIT_RETRIEVE_LINE }]);
        trail.handled();
        expect(trail.failures()).toEqual([]);
    });

    it("loadMore pages from the oldest eventKey as the inclusive cursor (HST-08, AUD-08)", () => {
        const { trail, httpMock } = setup();

        trail.open(GUID);
        httpMock.expectOne(AUDIT_URL).flush(page(200, 100));
        expect(trail.auditsAllLoaded()).toBe(false);

        trail.loadMore();
        const older = httpMock.expectOne(
            (request) =>
                request.url === `/api/atlas/v2/entity/${GUID}/audit` &&
                request.params.get("startKey") === "101:0" &&
                request.params.get("count") === "100",
        );
        older.flush(page(101, 3));

        // The cursor row the endpoint repeats is dropped from the answer.
        expect(trail.audits().map((row) => row.eventKey)).toEqual([
            ...page(200, 100).map((row) => row.eventKey),
            "100:0",
            "99:0",
        ]);
        expect(trail.auditsAllLoaded()).toBe(true);
        httpMock.verify();
    });

    it("a failed page keeps the rows and the sentinel, so the ask can be made again (HST-06, HST-08)", () => {
        const { trail, httpMock } = setup();

        trail.open(GUID);
        httpMock.expectOne(AUDIT_URL).flush(page(200, 100));
        trail.loadMore();
        httpMock
            .expectOne((request) => request.params.get("startKey") === "101:0")
            .flush({}, { status: 500, statusText: "Server Error" });

        expect(trail.audits()).toHaveLength(100);
        expect(trail.auditsAllLoaded()).toBe(false);
        expect(trail.failures()).toHaveLength(1);

        // The retry of the failed page asks again from the same cursor.
        trail.loadMore();
        httpMock.expectOne((request) => request.params.get("startKey") === "101:0").flush(page(101, 2));
        expect(trail.auditsAllLoaded()).toBe(true);
        httpMock.verify();
    });

    it("the open rows survive every read (HST-10)", () => {
        const { trail, httpMock } = setup();

        trail.open(GUID);
        // A full page keeps the sentinel shown, so the older ask below runs (HST-08).
        httpMock.expectOne(AUDIT_URL).flush(page(200, 100));
        const row = trail.audits()[0];
        trail.toggleChanges(row);
        expect(trail.changeOpen(row)).toBe(true);

        trail.loadMore();
        httpMock.expectOne((request) => request.params.get("startKey") === "101:0").flush([]);
        expect(trail.changeOpen(trail.audits()[0])).toBe(true);
    });

    it("a guid switch supersedes the read in flight and the old answer paints nothing (finding 5)", () => {
        const { trail, httpMock } = setup();

        trail.open(GUID);
        const first = httpMock.expectOne(AUDIT_URL);

        // A different entity is a different trail: the read in flight belongs
        // to the entity left, so the switch asks for the new one at once.
        trail.open(OTHER_GUID);
        const second = httpMock.expectOne(OTHER_AUDIT_URL);

        // The first entity's answer lands late: it paints nothing, and the
        // loading flag still stands for the read that owes an answer.
        first.flush(page(3, 2));
        expect(trail.audits()).toEqual([]);
        expect(trail.auditsLoading()).toBe(true);

        second.flush([event("7", OTHER_GUID), event("6", OTHER_GUID)]);
        expect(trail.audits().map((row) => row.eventKey)).toEqual(["7:0", "6:0"]);
        expect(trail.audits().every((row) => row.entityId === OTHER_GUID)).toBe(true);
        expect(trail.auditsLoading()).toBe(false);
        httpMock.verify();
    });

    it("a guid switch clears the open rows and the held failures (finding 5)", () => {
        const { trail, httpMock } = setup();

        trail.open(GUID);
        httpMock.expectOne(AUDIT_URL).flush(page(3, 2));
        const row = trail.audits()[0];
        trail.toggleChanges(row);
        expect(trail.changeOpen(row)).toBe(true);

        // A failed refresh holds a failure for the shell's relay (HST-06).
        trail.refresh();
        httpMock.expectOne(AUDIT_URL).flush({}, { status: 500, statusText: "Server Error" });
        expect(trail.failures()).toHaveLength(1);

        trail.open(OTHER_GUID);
        httpMock.expectOne(OTHER_AUDIT_URL).flush([event("7", OTHER_GUID)]);

        // Nothing of the entity left rides into the new trail.
        expect(trail.auditsOpen().size).toBe(0);
        expect(trail.failures()).toEqual([]);
        expect(trail.audits().map((row) => row.eventKey)).toEqual(["7:0"]);
        httpMock.verify();
    });

    it("a read that answers synchronously leaves the store open for the next ask (finding 5)", () => {
        const { trail, httpMock } = setup();
        const entities = TestBed.inject(AtlasEntitiesService);
        const read = vi.spyOn(entities, "getAuditEvents").mockReturnValue(of([event("3"), event("2")]));

        trail.open(GUID);

        expect(trail.audits().map((row) => row.eventKey)).toEqual(["3:0", "2:0"]);
        expect(trail.auditsLoading()).toBe(false);

        // The synchronous answer must not leave a closed subscription behind
        // to block the next ask: a switch to another entity still reads.
        trail.open(OTHER_GUID);
        expect(read).toHaveBeenCalledTimes(2);
        expect(trail.audits().map((row) => row.eventKey)).toEqual(["3:0", "2:0"]);

        read.mockRestore();
        httpMock.verify();
    });
});

describe("AuditStore refresh (HST-19, DD-958)", () => {
    it("a refresh prepends the fresh rows and keeps what is listed (HST-19, DD-958)", () => {
        const { trail, httpMock } = setup();

        trail.open(GUID);
        httpMock.expectOne(AUDIT_URL).flush(page(3, 3));
        expect(trail.audits().map((row) => row.eventKey)).toEqual(["3:0", "2:0", "1:0"]);

        // The server answers the restore's own row plus the rows already
        // listed; the listed ones drop by their eventKey and the fresh row
        // joins the front, newest first (AUD-08).
        trail.refresh();
        httpMock.expectOne(AUDIT_URL).flush([event("4"), event("3"), event("2"), event("1")]);

        expect(trail.audits().map((row) => row.eventKey)).toEqual(["4:0", "3:0", "2:0", "1:0"]);
        expect(trail.auditsLoading()).toBe(false);
        httpMock.verify();
    });

    it("a refresh clears nothing: the paged rows, the open rows and the cursor stay (HST-19, DD-958)", () => {
        const { trail, httpMock } = setup();

        trail.open(GUID);
        httpMock.expectOne(AUDIT_URL).flush(page(200, 100));
        trail.loadMore();
        // Two full pages: the trail is not ended, so the cursor below still pages.
        httpMock.expectOne((request) => request.params.get("startKey") === "101:0").flush(page(101, 100));
        const opened = trail.audits().at(-1);
        trail.toggleChanges(opened!);

        trail.refresh();
        // The server answers the newest page whole: the restore's own row plus
        // every row already listed. The listed ones drop by their `eventKey`,
        // so only the new row joins the front (HST-19).
        httpMock.expectOne(AUDIT_URL).flush([event("201"), ...page(200, 100), ...page(101, 100)]);

        // The paged-out depth is still listed (unlike `open`, which clears),
        // the opened row is still open, and the oldest cursor still pages.
        expect(trail.audits()).toHaveLength(200);
        expect(trail.changeOpen(trail.audits().at(-1)!)).toBe(true);
        expect(trail.audits().at(-1)?.eventKey).toBe("2:0");

        trail.loadMore();
        httpMock.expectOne((request) => request.params.get("startKey") === "2:0").flush([]);
        httpMock.verify();
    });

    it("a refresh leaves the trail's end as the oldest page settled it (HST-19)", () => {
        const { trail, httpMock } = setup();

        trail.open(GUID);
        httpMock.expectOne(AUDIT_URL).flush(page(3, 3)); // short page: ended
        expect(trail.auditsAllLoaded()).toBe(true);

        trail.refresh();
        httpMock.expectOne(AUDIT_URL).flush(page(100, 100)); // a full newest page

        // The refresh says nothing about the oldest page (DD-958): the answer
        // of the page that settled the trail's end stands.
        expect(trail.auditsAllLoaded()).toBe(true);
        httpMock.verify();
    });

    it("several refreshes during one read run it once after (HST-19): coalesced", () => {
        const { trail, httpMock } = setup();

        trail.open(GUID);
        const first = httpMock.expectOne(AUDIT_URL);

        trail.refresh();
        trail.refresh(); // behind the read in flight — coalesced into one ask
        first.flush(page(3, 2));

        const queued = httpMock.expectOne(AUDIT_URL);
        queued.flush([event("4"), ...page(3, 2)]);
        httpMock.expectNone(AUDIT_URL);
        expect(trail.audits().map((row) => row.eventKey)).toEqual(["4:0", "3:0", "2:0"]);
    });

    it("a failed refresh holds its failure and leaves the rows alone (HST-19, HST-06)", () => {
        const { trail, httpMock } = setup();

        trail.open(GUID);
        httpMock.expectOne(AUDIT_URL).flush(page(3, 2));
        const listed = trail.audits();

        trail.refresh();
        httpMock.expectOne(AUDIT_URL).flush({}, { status: 500, statusText: "Server Error" });

        expect(trail.audits()).toBe(listed);
        expect(trail.auditsLoading()).toBe(false);
        expect(trail.failures()).toEqual([{ severity: "error", message: AUDIT_RETRIEVE_LINE }]);
        httpMock.verify();
    });

    it("a refresh before any trail opened asks nothing (HST-19)", () => {
        const { trail, httpMock } = setup();

        trail.refresh();

        httpMock.expectNone((request) => request.url.includes("audit"));
    });
});
