/**
 * The editor drawer's store on the view doors (VDE-01, VDE-05..VDE-10,
 * DD-608..DD-612): the read through `ViewEntityService`, the save as one door
 * POST (edit and create), the conflict re-edit, the name-taken line, a refusal
 * alert, and the success evict, tick, and navigation. The restore of 7.38 rides
 * the Atlas single-attribute write and the read door (HST-11, DD-822). The
 * store is the door's only caller, so the specs ride the real clients through
 * HttpTestingController — the wire each rule names is the one under test.
 */
import { HttpTestingController } from "@angular/common/http/testing";
import { TestBed } from "@angular/core/testing";
import { Router } from "@angular/router";

import { ViewEntityService, type EntityView, type ViewSaveRequest } from "aurelius-atlas-data-access";

import { EditorStore } from "./editor.store";
import { EditorCommands } from "./editor.commands";
import { EntityWritten } from "../shared/entity-written";

import { ATLAS_ENTITY_URL, VIEW_POST_URL, VIEW_URL } from "../../../testing/api";
import { provideScreenTest } from "../../../testing/providers";
import { view as viewFixture } from "../../../testing/view-fixtures";

/** The entity the delete door answers for (VDE-11). */
const ATLAS_DELETE_URL = `${ATLAS_ENTITY_URL}7a1b`;

/** The view the read door answers (VDE-01): the shared view plus the fields
 * this store parses — its own tags (VDE-03), a value the form edits, and one
 * relationship section (VDE-06). */
function view(overrides: Partial<EntityView> = {}): EntityView {
    return viewFixture({
        createTime: 1_700_000_000_000,
        updateTime: 1_700_000_021_000,
        classificationNames: ["PII"],
        attributes: { name: "genomic_variants", qualifiedName: "genomic_variants@cluster", owner: "analyst-3" },
        sections: [
            { attribute: "inputToProcesses", entities: [{ guid: "p1", name: "load_events", status: "ACTIVE" }] },
        ],
        ...overrides,
    });
}

/** One door body the shape the store posts (VDE-05). */
function body(overrides: Partial<ViewSaveRequest> = {}): ViewSaveRequest {
    return {
        guid: "7a1b",
        typeName: "DataSet",
        updateTime: 1_700_000_021_000,
        attributes: { name: "renamed_variants" },
        classifications: ["PII"],
        ...overrides,
    };
}

function setup() {
    TestBed.configureTestingModule({
        providers: [EditorStore, EditorCommands, ...provideScreenTest()],
    });
    const state = TestBed.inject(EditorStore);
    const commands = TestBed.inject(EditorCommands);
    return { state, commands, httpMock: TestBed.inject(HttpTestingController) };
}

describe("EditorStore on the view doors (VDE-01, VDE-05..VDE-11)", () => {
    it("reads its entity through the read door and seeds the tag box (VDE-01, VDE-03)", () => {
        const { state, commands, httpMock } = setup();

        commands.loadEntity("7a1b");
        expect(state.loading()).toBe(true);
        const request = httpMock.expectOne(`${VIEW_URL}7a1b`);
        expect(request.request.method).toBe("GET");
        request.flush(view());

        expect(state.loading()).toBe(false);
        expect(state.view()?.guid).toBe("7a1b");
        // The tag box starts at the view's own names (VDE-03) — no client
        // propagated filter to retire (VDR-05).
        expect(state.chosen()).toEqual(["PII"]);
        // The Atlas-shaped draft the form reads answers from the view (DD-608).
        expect(state.entity()?.attributes?.["name"]).toBe("genomic_variants");
        httpMock.verify();
    });

    it("the second read of the same guid asks nothing — the cache serves it (VDE-01, DD-605)", () => {
        const { state, commands, httpMock } = setup();

        commands.loadEntity("7a1b");
        httpMock.expectOne(`${VIEW_URL}7a1b`).flush(view());
        commands.loadEntity("7a1b");
        // No second request: the read door's client answers (VDR-07).
        httpMock.verify();
        expect(state.view()?.guid).toBe("7a1b");
    });

    it("a failed read holds its failure and keeps the drawer's empty state (EDT-02, VDE-01)", () => {
        const { state, commands, httpMock } = setup();

        commands.loadEntity("missing");
        httpMock.expectOne(`${VIEW_URL}missing`).flush({}, { status: 404, statusText: "Not Found" });

        expect(state.loading()).toBe(false);
        expect(state.view()).toBeNull();
        expect(state.failures()).toEqual([{ severity: "error", message: "Retrieving the entity details" }]);
    });

    it("a failed current read clears the form without hiding a newer read's loading state (FCH-01, FCH-03)", () => {
        const { state, commands, httpMock } = setup();
        state.view.set(view());
        state.chosen.set(["PII"]);

        commands.loadEntity("7a1b");
        const stale = httpMock.expectOne(`${VIEW_URL}7a1b`);
        commands.loadEntity("9c2d");
        const fresh = httpMock.expectOne(`${VIEW_URL}9c2d`);

        stale.flush({}, { status: 500, statusText: "Server Error" });
        expect(state.loading()).toBe(true);
        expect(state.view()?.guid).toBe("7a1b");
        expect(state.chosen()).toEqual(["PII"]);
        expect(state.failures()).toEqual([]);

        fresh.flush({}, { status: 404, statusText: "Not Found" });
        expect(state.loading()).toBe(false);
        expect(state.view()).toBeNull();
        expect(state.entity()).toBeNull();
        expect(state.chosen()).toEqual([]);
        expect(state.failures()).toEqual([{ severity: "error", message: "Retrieving the entity details" }]);
        httpMock.verify();
    });

    it("a newer guid supersedes the read in flight and the old answer paints nothing (FCH-01)", () => {
        const { state, commands, httpMock } = setup();

        // The editor is reused across edit/:guid navigations (routes.ts:166):
        // the first guid's read is left pending while the second is asked.
        commands.loadEntity("7a1b");
        const stale = httpMock.expectOne(`${VIEW_URL}7a1b`);
        commands.loadEntity("9c2d");
        const fresh = httpMock.expectOne(`${VIEW_URL}9c2d`);
        expect(state.loading()).toBe(true);

        // The older guid's answer lands late: it paints nothing — no view, no
        // tags — and the loading flag stays for the current ask (FCH-01, FCH-03).
        stale.flush(view({ classificationNames: ["PII"] }));
        expect(state.view()).toBeNull();
        expect(state.chosen()).toEqual([]);
        expect(state.loading()).toBe(true);

        // The second guid's answer is the one the store holds.
        fresh.flush(
            view({
                guid: "9c2d",
                displayText: "other_entity",
                classificationNames: ["FINANCE"],
                attributes: { name: "other_entity", qualifiedName: "other_entity@cluster" },
            }),
        );
        expect(state.loading()).toBe(false);
        expect(state.view()?.guid).toBe("9c2d");
        expect(state.chosen()).toEqual(["FINANCE"]);
        expect(state.entity()?.attributes?.["name"]).toBe("other_entity");
        httpMock.verify();
    });

    it("a failed read clears the previous entity's form (finding 4)", () => {
        const { state, commands, httpMock } = setup();

        // One entity is on screen first.
        commands.loadEntity("7a1b");
        httpMock.expectOne(`${VIEW_URL}7a1b`).flush(view());
        expect(state.view()?.guid).toBe("7a1b");
        expect(state.chosen()).toEqual(["PII"]);

        // The next guid's read fails: the previous entity's form must not stay.
        commands.loadEntity("missing");
        httpMock.expectOne(`${VIEW_URL}missing`).flush({}, { status: 404, statusText: "Not Found" });

        expect(state.loading()).toBe(false);
        expect(state.view()).toBeNull();
        expect(state.chosen()).toEqual([]);
        expect(state.entity()).toBeNull();
        expect(state.failures()).toEqual([{ severity: "error", message: "Retrieving the entity details" }]);
        httpMock.verify();
    });

    it("an update save is one door POST carrying the base's version (VDE-05, AVW-04)", () => {
        const { state, commands, httpMock } = setup();
        state.view.set(view());
        vi.spyOn(TestBed.inject(Router), "navigate"); // the success path navigates

        commands.save(body());
        const request = httpMock.expectOne(VIEW_POST_URL);
        expect(request.request.method).toBe("POST");
        // One request carries everything: attributes, tags, ends (VDE-03/04/05).
        expect(request.request.body).toEqual(body());
        request.flush(view({ updateTime: 1_700_000_090_000 }));
        httpMock.verify(); // no classification add/delete pair follows (DD-326 retired)
    });

    it("a create save names no guid (VDE-05, DD-592)", () => {
        const { state, commands, httpMock } = setup();

        state.beginCreate("DataSet");
        commands.save({
            typeName: "DataSet",
            attributes: { name: "fresh", qualifiedName: "uuid-1" },
            classifications: [],
        });
        const request = httpMock.expectOne(VIEW_POST_URL);
        const posted = request.request.body as ViewSaveRequest;
        expect("guid" in posted).toBe(false);
        // The answer carries the server's guid (AVW-06): it is evicted and
        // the drawer lands on the entity's details (VDE-10).
        const evict = vi.spyOn(TestBed.inject(ViewEntityService), "evict");
        const navigate = vi.spyOn(TestBed.inject(Router), "navigate");
        request.flush(view({ guid: "9999", updateTime: 1_700_000_090_000 }));
        expect(evict).toHaveBeenCalledWith("9999");
        expect(navigate).toHaveBeenCalledWith([
            { outlets: { primary: ["search", "details", "9999"], editor: null, drawer: null } },
        ]);
    });

    it("a child save evicts and announces the parent as well as the child (VDR-07)", () => {
        const { state, commands, httpMock } = setup();
        vi.spyOn(TestBed.inject(Router), "navigate").mockResolvedValue(true);
        state.view.set(
            view({
                guid: "child",
                sections: [{ attribute: "datasets", entities: [{ guid: "old-parent" }] }],
            }),
        );
        const written = TestBed.inject(EntityWritten);
        const evict = vi.spyOn(TestBed.inject(ViewEntityService), "evict");

        commands.save({
            typeName: "m4i_field",
            attributes: { name: "order_id", qualifiedName: "child@cluster" },
            classifications: [],
            sections: [{ attribute: "datasets", entities: ["parent"] }],
        });
        httpMock
            .expectOne(VIEW_POST_URL)
            .flush(view({ guid: "child", sections: [{ attribute: "datasets", entities: [{ guid: "parent" }] }] }));

        expect(evict).toHaveBeenCalledWith("child");
        expect(evict).toHaveBeenCalledWith("old-parent");
        expect(evict).toHaveBeenCalledWith("parent");
        expect(written.latest()).toMatchObject({
            guid: "child",
            relatedGuids: ["old-parent", "parent"],
            outcome: "saved",
        });
        httpMock.verify();
    });

    it("an attribute-only save leaves related cached views alone (VDR-07)", () => {
        const { state, commands, httpMock } = setup();
        vi.spyOn(TestBed.inject(Router), "navigate").mockResolvedValue(true);
        state.view.set(view({ guid: "child", sections: [{ attribute: "datasets", entities: [{ guid: "parent" }] }] }));
        const evict = vi.spyOn(TestBed.inject(ViewEntityService), "evict");

        commands.save({
            guid: "child",
            typeName: "m4i_field",
            attributes: { name: "renamed", qualifiedName: "child@cluster" },
            classifications: [],
        });
        httpMock
            .expectOne(VIEW_POST_URL)
            .flush(view({ guid: "child", sections: [{ attribute: "datasets", entities: [{ guid: "parent" }] }] }));

        expect(evict).toHaveBeenCalledWith("child");
        expect(evict).not.toHaveBeenCalledWith("parent");
        httpMock.verify();
    });

    it("a success evicts the saved guid, fires the saved tick, and navigates (VDE-10, DD-327, WFE-02)", () => {
        const { state, commands, httpMock } = setup();
        state.view.set(view());
        const evict = vi.spyOn(TestBed.inject(ViewEntityService), "evict");
        const written = TestBed.inject(EntityWritten);
        const before = written.latest()?.seq ?? 0;
        const navigate = vi.spyOn(TestBed.inject(Router), "navigate");

        commands.save(body());
        httpMock.expectOne(VIEW_POST_URL).flush(view({ updateTime: 1_700_000_090_000 }));

        // The eviction runs before the tick, so the details re-read asks the door.
        expect(evict).toHaveBeenCalledWith("7a1b");
        expect(written.latest()?.seq).toBeGreaterThan(before);
        expect(written.latest()?.guid).toBe("7a1b");
        expect(written.latest()?.outcome).toBe("saved");
        expect(navigate).toHaveBeenCalledWith([
            { outlets: { primary: ["search", "details", "7a1b"], editor: null, drawer: null } },
        ]);
    });

    it("a lost version race re-edits from the stored view (VDE-07, DD-610)", () => {
        const { state, commands, httpMock } = setup();
        const before = view();
        state.view.set(before);
        state.chosen.set(["PII"]);
        const navigate = vi.spyOn(TestBed.inject(Router), "navigate");

        const stored = view({ updateTime: 2_000_000_000_000, classificationNames: ["PII", "APPROVED"] });
        commands.save(body());
        httpMock
            .expectOne(VIEW_POST_URL)
            .flush({ errorCode: "ENTITY_VERSION_CONFLICT", view: stored }, { status: 409, statusText: "Conflict" });

        // No held failure, no navigation (DD-591's reload-and-reedit): the base
        // moves to the stored view and the event waits for the component.
        expect(state.failures()).toEqual([]);
        expect(navigate).not.toHaveBeenCalled();
        expect(state.view()?.updateTime).toBe(2_000_000_000_000);
        expect(state.conflict()).toEqual({ from: before, to: stored });
        // The tag box answers the stored set (VDE-07): nothing was removed.
        expect(state.chosen()).toEqual(["PII", "APPROVED"]);

        // A second Save rides the stored updateTime — it merges onto the base.
        state.conflictHandled();
        expect(state.conflict()).toBeNull();
        commands.save(body({ updateTime: 2_000_000_000_000 }));
        httpMock.expectOne(VIEW_POST_URL).flush(stored);
    });

    it("a conflict keeps additions and removals while the stored tags answer the rest (VDE-07)", () => {
        const { state, commands, httpMock } = setup();
        const before = view();
        state.view.set(before);
        state.chosen.set(["CONFIDENTIAL"]);

        const stored = view({ classificationNames: ["PII", "APPROVED"] });
        commands.save(body());
        httpMock
            .expectOne(VIEW_POST_URL)
            .flush({ errorCode: "ENTITY_VERSION_CONFLICT", view: stored }, { status: 409, statusText: "Conflict" });

        expect(state.chosen()).toEqual(["APPROVED", "CONFIDENTIAL"]);
        expect(state.conflict()).toEqual({ from: before, to: stored });
        expect(state.failures()).toEqual([]);
        httpMock.verify();
    });

    it("a taken name answers its own line and keeps the drawer open (VDE-08, AVW-06)", () => {
        const { state, commands, httpMock } = setup();
        state.beginCreate("DataSet");
        const navigate = vi.spyOn(TestBed.inject(Router), "navigate");

        commands.save({
            typeName: "DataSet",
            attributes: { name: "already_there", qualifiedName: "dup" },
            classifications: [],
        });
        httpMock
            .expectOne(VIEW_POST_URL)
            .flush(
                { errorCode: "ENTITY_NAME_TAKEN", errorMessage: "qualifiedName already exists" },
                { status: 409, statusText: "Conflict" },
            );

        // One held failure naming the taken name — not the conflict path, no
        // navigation.
        expect(state.failures()).toEqual([
            { severity: "error", message: "That name is already held by another entity." },
        ]);
        expect(state.conflict()).toBeNull();
        expect(navigate).not.toHaveBeenCalled();
    });

    it("any other failure is the one EDT-08 alert (VDE-09)", () => {
        const { state, commands, httpMock } = setup();
        state.view.set(view());
        const navigate = vi.spyOn(TestBed.inject(Router), "navigate");

        commands.save(body());
        httpMock
            .expectOne(VIEW_POST_URL)
            .flush(
                { errorCode: "ATLAS-403-00-001", errorMessage: "forbidden" },
                { status: 403, statusText: "Forbidden" },
            );

        expect(state.failures()).toEqual([{ severity: "error", message: "Saving the entity" }]);
        expect(state.saving()).toBe(false);
        expect(navigate).not.toHaveBeenCalled();
    });

    it("the delete stays on the Atlas route and lands on browse (VDE-11, EDT-19)", () => {
        const { commands, httpMock } = setup();
        const navigate = vi.spyOn(TestBed.inject(Router), "navigate");

        const written = TestBed.inject(EntityWritten);
        const before = written.latest()?.seq ?? 0;

        commands.delete("7a1b");
        const request = httpMock.expectOne(ATLAS_DELETE_URL);
        expect(request.request.method).toBe("DELETE");
        request.flush({ guidAssignments: {} });

        // The code that performed the delete says so (WFE-01, DD-802): the
        // outcome rides the tick before the navigation takes the drawer away.
        expect(written.latest()?.seq).toBeGreaterThan(before);
        expect(written.latest()?.guid).toBe("7a1b");
        expect(written.latest()?.outcome).toBe("deleted");
        expect(navigate).toHaveBeenCalledWith([
            { outlets: { primary: ["search", "browse"], editor: null, drawer: null } },
        ]);
    });

    it("a delete evicts the guid from the view cache, so a later read asks the door (finding 3)", () => {
        const { state, commands, httpMock } = setup();
        vi.spyOn(TestBed.inject(Router), "navigate");

        // Cache the guid: the read door answers it from memory (VDR-07).
        commands.loadEntity("7a1b");
        httpMock.expectOne(`${VIEW_URL}7a1b`).flush(view());

        commands.delete("7a1b");
        httpMock.expectOne(ATLAS_DELETE_URL).flush({ guidAssignments: {} });

        // The deleted entity is gone from the cache: the next read asks the
        // door instead of resurrecting the deleted view from memory (finding 3).
        commands.loadEntity("7a1b");
        const reread = httpMock.expectOne(`${VIEW_URL}7a1b`);
        expect(reread.request.method).toBe("GET");
        reread.flush({}, { status: 404, statusText: "Not Found" });
        expect(state.view()).toBeNull();
        httpMock.verify();
    });

    it("a restore writes one attribute and re-reads the stored view (HST-11, HST-17, EWR-15, DD-822)", () => {
        const { state, commands, httpMock } = setup();
        commands.loadEntity("7a1b");
        httpMock.expectOne(`${VIEW_URL}7a1b`).flush(view());
        const written = TestBed.inject(EntityWritten);
        const before = written.latest()?.seq ?? 0;

        commands.restore("7a1b", "description", "the old text");
        expect(state.restoring()).toBe("description");

        // The single-attribute door: PUT the value with the name (EWR-15).
        // HST-17's body pin: the text travels as a JSON string — quoted — and
        // the content type says JSON, because the door reads the bytes as JSON
        // and HttpClient sends a bare string as text/plain (DD-950).
        const write = httpMock.expectOne((request) => request.url === ATLAS_DELETE_URL && request.method === "PUT");
        expect(write.request.params.get("name")).toBe("description");
        expect(write.request.body).toBe('"the old text"');
        expect(write.request.headers.get("Content-Type")).toBe("application/json");
        write.flush({});

        // The cache entry goes with the write (VDR-07), so the drawer's own
        // re-read is a real request and not the door's cache (the cache test
        // above proves a second read would otherwise ask nothing).
        const reread = httpMock.expectOne(`${VIEW_URL}7a1b`);
        // The line stays busy through the re-read (DD-957): the gate must not
        // offer the value again from a view the write already changed.
        expect(state.restoring()).toBe("description");
        // The completion publishes with the write (HST-19, DD-958): the shell
        // names the outcome and refreshes the trail from this event.
        expect(state.restored()).toEqual({ name: "description", value: "the old text" });
        reread.flush(
            view({ attributes: { name: "genomic_variants", owner: "analyst-3", description: "the old text" } }),
        );

        expect(state.restoring()).toBeNull();
        expect(state.view()?.attributes?.["description"]).toBe("the old text");
        // The merge pair the component re-seeds the form from (VDE-07, DD-610).
        expect(state.reloaded()?.to.attributes?.["description"]).toBe("the old text");
        expect(state.reloaded()?.from?.attributes?.["description"]).toBeUndefined();
        // The outcome rides the same saved tick a save fires (WFE-01, DD-327).
        expect(written.latest()?.seq).toBeGreaterThan(before);
        expect(written.latest()?.outcome).toBe("saved");
        // The completion is an event, spent once the shell has read it.
        state.restoredHandled();
        expect(state.restored()).toBeNull();
        httpMock.verify(); // no navigation, no further request (DD-822)
    });

    it("a restore re-read failure keeps the completion and the pre-write view (HST-11, HST-19)", () => {
        const { state, commands, httpMock } = setup();
        const before = view();
        state.view.set(before);
        state.chosen.set(["PII"]);

        commands.restore("7a1b", "description", "the old text");
        httpMock.expectOne((request) => request.url === ATLAS_DELETE_URL && request.method === "PUT").flush({});
        expect(state.restored()).toEqual({ name: "description", value: "the old text" });

        httpMock.expectOne(`${VIEW_URL}7a1b`).flush({}, { status: 500, statusText: "Server Error" });

        expect(state.restoring()).toBeNull();
        expect(state.view()).toBe(before);
        expect(state.chosen()).toEqual(["PII"]);
        expect(state.reloaded()).toBeNull();
        expect(state.restored()).toEqual({ name: "description", value: "the old text" });
        expect(state.failures()).toEqual([{ severity: "error", message: "Retrieving the entity details" }]);
        httpMock.verify();
    });

    it("a restore refusal holds its failure once and re-reads nothing (HST-11)", () => {
        const { state, commands, httpMock } = setup();
        state.view.set(view());

        commands.restore("7a1b", "description", "the old text");
        httpMock
            .expectOne((request) => request.url === ATLAS_DELETE_URL && request.method === "PUT")
            .flush({}, { status: 403, statusText: "Forbidden" });

        expect(state.restoring()).toBeNull();
        expect(state.failures()).toEqual([{ severity: "error", message: "Restoring the attribute" }]);
        expect(state.reloaded()).toBeNull();
        // A write that never landed completes nothing (HST-19): the shell gets
        // no outcome line and refreshes nothing.
        expect(state.restored()).toBeNull();
        httpMock.verify(); // nothing re-reads, nothing ticks
    });

    it("the saved tick rides the write, so a failed re-read still tells the details screen (HST-11, WFE-01)", () => {
        const { state, commands, httpMock } = setup();
        state.view.set(view());
        const written = TestBed.inject(EntityWritten);
        const before = written.latest()?.seq ?? 0;

        commands.restore("7a1b", "description", "the old text");
        httpMock.expectOne((request) => request.url === ATLAS_DELETE_URL && request.method === "PUT").flush({});
        expect(state.restored()).toEqual({ name: "description", value: "the old text" });
        httpMock.expectOne(`${VIEW_URL}7a1b`).flush({}, { status: 500, statusText: "Server Error" });

        // The write landed, so the tick fired with it — the details screen
        // underneath re-reads even though the drawer's read failed, which
        // still holds its read failure for the screen's relay.
        expect(written.latest()?.seq).toBeGreaterThan(before);
        expect(written.latest()?.outcome).toBe("saved");
        // The completion published with the write, before the re-read (HST-19,
        // DD-958): the shell's trail refresh rides this event, so the History
        // tab is current even though the drawer's own read failed.
        expect(state.restored()).toEqual({ name: "description", value: "the old text" });
        expect(state.restoring()).toBeNull();
        expect(state.reloaded()).toBeNull();
        expect(state.failures()).toEqual([{ severity: "error", message: "Retrieving the entity details" }]);
    });

    it("one write at a time: a second restore asks nothing (DD-822)", () => {
        const { state, commands, httpMock } = setup();
        state.view.set(view());

        commands.restore("7a1b", "description", "first");
        commands.restore("7a1b", "owner", "other");
        const write = httpMock.expectOne((request) => request.url === ATLAS_DELETE_URL && request.method === "PUT");
        expect(write.request.params.get("name")).toBe("description");
        httpMock.expectNone((request) => request.url === ATLAS_DELETE_URL && request.method === "PUT");
        write.flush({});
        httpMock.expectOne(`${VIEW_URL}7a1b`).flush(view());
    });

    it("one write at a time: a save and a delete are refused while a restore is in flight (finding 2)", () => {
        const { state, commands, httpMock } = setup();
        state.view.set(view());
        const navigate = vi.spyOn(TestBed.inject(Router), "navigate");

        commands.restore("7a1b", "description", "the old text");
        expect(state.restoring()).toBe("description");
        expect(state.writing()).toBe(true);

        // A Save pressed while the restore travels asks nothing: it would race
        // the restore's re-read and its `restoring` flag (finding 2).
        commands.save(body());
        httpMock.expectNone(VIEW_POST_URL);
        expect(state.saving()).toBe(false);

        // A Delete pressed while the restore travels asks nothing either.
        commands.delete("7a1b");
        httpMock.expectNone(ATLAS_DELETE_URL);
        expect(state.deleting()).toBe(false);

        // The restore settles: the write lands and the re-read answers.
        httpMock.expectOne((request) => request.url === ATLAS_DELETE_URL && request.method === "PUT").flush({});
        httpMock.expectOne(`${VIEW_URL}7a1b`).flush(view());

        expect(state.restoring()).toBeNull();
        expect(state.writing()).toBe(false);
        expect(navigate).not.toHaveBeenCalled();
        httpMock.verify();
    });

    it("a create seeds no temporary guid and clears the tag box (VDE-05, DD-592)", () => {
        const { state } = setup();
        state.chosen.set(["PII"]);

        state.beginCreate("DataSet");

        expect(state.selectedTypeName()).toBe("DataSet");
        expect(state.typeName()).toBe("DataSet"); // the form renders the picked type
        expect(state.chosen()).toEqual([]);
        // The draft carries the client's qualified name and no guid.
        expect(state.entity()?.guid).toBeUndefined();
        expect(state.entity()?.attributes?.["qualifiedName"]).toMatch(
            /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/,
        );
    });

    it("CLD-16: the tag box offers a classification with no entity types, which applies to every type", () => {
        const { state, commands, httpMock } = setup();
        state.beginCreate("DataSet");
        commands.loadChain("DataSet");
        httpMock
            .expectOne("/api/aurelius/v1/types/for-type/DataSet")
            .flush({ type: { name: "DataSet" }, superTypes: [{ name: "Asset" }] });
        state.classificationDefs.set([
            { name: "c_everywhere" },
            { name: "c_empty", entityTypes: [] },
            { name: "PII", entityTypes: ["Asset"] },
            { name: "c_elsewhere", entityTypes: ["Process"] },
        ]);
        state.chosen.set(["PII"]);

        expect(state.applicableClassifications().map((def) => def.name)).toEqual(["c_everywhere", "c_empty"]);
    });

    it("the chain read caches by name so a re-pick asks nothing (VDE-02, DD-611)", () => {
        const { state, commands, httpMock } = setup();

        commands.loadChain("DataSet");
        httpMock
            .expectOne("/api/aurelius/v1/types/for-type/DataSet")
            .flush({ type: { name: "DataSet" }, superTypes: [{ name: "Asset" }, { name: "Referenceable" }] });
        expect(state.chainDefs().map((def) => def.name)).toEqual(["DataSet", "Asset", "Referenceable"]);

        // Already in hand: the guard asks nothing (a re-pick of the same type).
        commands.loadChain("DataSet");
        commands.loadChain("Asset"); // a supertype the door already answered whole
        httpMock.verify();
    });

    it("drops a late chain answer after the selected create type changes (VDE-02)", () => {
        const { state, commands, httpMock } = setup();
        state.mode.set("create");
        state.beginCreate("DataSet");

        commands.loadChain("DataSet");
        const stale = httpMock.expectOne("/api/aurelius/v1/types/for-type/DataSet");
        state.beginCreate("Collection");
        stale.flush({ type: { name: "DataSet" }, superTypes: [{ name: "Asset" }] });

        expect(state.chainDefs()).toEqual([]);
        httpMock.verify();
    });

    it("a failed chain read holds its failure and leaves the chain empty (VDE-02)", () => {
        const { state, commands, httpMock } = setup();

        commands.loadChain("DataSet");
        httpMock
            .expectOne("/api/aurelius/v1/types/for-type/DataSet")
            .flush({}, { status: 500, statusText: "Server Error" });

        expect(state.chainDefs()).toEqual([]);
        expect(state.failures()).toEqual([
            { severity: "error", message: "Retrieving the classification type definition" },
        ]);
        httpMock.verify();
    });

    it("the four slices feed the tag box, the enums, the pickers, and the type picker (VDE-02, DD-611)", () => {
        const { state, commands, httpMock } = setup();

        commands.loadSlices();
        httpMock
            .expectOne("/api/atlas/v2/types/typedefs?type=CLASSIFICATION")
            .flush({ classificationDefs: [{ name: "PII", entityTypes: ["DataSet"] }, { name: "FINANCE" }] });
        httpMock.expectOne("/api/atlas/v2/types/typedefs?type=ENUM").flush({ enumDefs: [{ name: "RiskLevel" }] });
        httpMock.expectOne("/api/atlas/v2/types/typedefs?type=RELATIONSHIP").flush({
            relationshipDefs: [
                {
                    name: "m4i_dataset_parent_assignment",
                    endDef1: { type: "m4i_dataset", name: "parentDataset", cardinality: "SINGLE" },
                    endDef2: { type: "m4i_dataset", name: "childDataset", cardinality: "SET" },
                },
            ],
        });
        httpMock
            .expectOne("/api/atlas/v2/types/typedefs/headers?type=ENTITY")
            .flush([{ name: "m4i_dataset" }, { name: "DataSet" }, { name: "AtlasGlossary" }, { name: "__Internal" }]);

        expect(state.classificationDefs().map((def) => def.name)).toEqual(["PII", "FINANCE"]);
        expect(state.enumsByName().has("RiskLevel")).toBe(true);
        // The relationship slice rides the picker's parent-side test (RPS-07).
        expect(state.relationshipDefs().map((def) => def.name)).toEqual(["m4i_dataset_parent_assignment"]);
        // The picker keeps the metamodel type and drops the base supertype with
        // it (EDT-04 as scoped by MMS-07), the glossary types and the internals
        // (EDT-04).
        expect(state.pickerTypes().map((row) => row.name)).toEqual(["m4i_dataset"]);
    });

    it("a slice failure holds its failure once and leaves its list empty (VDE-02)", () => {
        const { state, commands, httpMock } = setup();

        commands.loadSlices();
        httpMock
            .expectOne("/api/atlas/v2/types/typedefs?type=CLASSIFICATION")
            .flush({}, { status: 500, statusText: "Server Error" });
        httpMock.expectOne("/api/atlas/v2/types/typedefs?type=ENUM").flush({ enumDefs: [] });
        httpMock.expectOne("/api/atlas/v2/types/typedefs?type=RELATIONSHIP").flush({ relationshipDefs: [] });
        httpMock.expectOne("/api/atlas/v2/types/typedefs/headers?type=ENTITY").flush([]);

        expect(state.classificationDefs()).toEqual([]);
        expect(state.failures()).toEqual([
            { severity: "error", message: "Retrieving the classification type definition" },
        ]);
    });

    it("a tag add and remove move the chosen names the door body carries (VDE-03, EDT-05)", () => {
        const { state } = setup();
        state.chosen.set(["PII"]);

        state.addClassification("CONFIDENTIAL");
        expect(state.chosen()).toEqual(["PII", "CONFIDENTIAL"]);
        state.addClassification("PII"); // already held — no repeat
        expect(state.chosen()).toEqual(["PII", "CONFIDENTIAL"]);
        state.removeClassification("PII");
        expect(state.chosen()).toEqual(["CONFIDENTIAL"]);
    });
});
