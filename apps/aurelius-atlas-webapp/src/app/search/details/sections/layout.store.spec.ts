import { provideHttpClient } from "@angular/common/http";
import { HttpTestingController, provideHttpClientTesting } from "@angular/common/http/testing";
import { Component, inject } from "@angular/core";
import { TestBed } from "@angular/core/testing";

import { LAYOUTS } from "./layouts";
import { LayoutStore } from "./layout.store";

/**
 * The layout dispatch (DET-15, DD-366; 7.21c's eighth name, DET-33/DD-383):
 * the eight names answer directly, a type naming one of them among its super
 * types inherits that layout, and everything else — built-in errors among
 * them — keeps the default. The typedef cache rule: one read per name, one
 * URL (APC-01, TYP-01), kept for the answers that are definite about the
 * name (22.1, TYP-02/TYP-03, DD-904). The store injects `DestroyRef` (finding
 * 7), so a tiny host component owns it.
 */
const TYPEDEF_URL = "/api/atlas/v2/types/typedef/name/";

/**
 * The two answers that are definite about a name (TYP-02). The server's
 * `typedef_store.get_by_name` raises them (TYR-01), so a fixture that means
 * "this type has no typedef to walk" names one of them — not any other
 * failure, which the cache drops (TYP-03).
 */
const SYSTEM_TYPE = { errorCode: "ATLAS-400-00-024", errorMessage: "x is a System-type" };
const TYPE_NOT_FOUND = { errorCode: "ATLAS-404-00-001", errorMessage: "Given typename x was invalid" };

/** An entity typedef answer with the given super types. */
function entityDef(superTypes: string[]): Record<string, unknown> {
    return { category: "ENTITY_DEF", name: "whatever", superTypes };
}

/** A failed read: the status and the body the server sent with it. */
type ReadFailure = { readonly status: number; readonly body: Record<string, unknown> };

/** The server's "no typedef for this name" answers (TYP-02). */
function noTypedef(body: typeof SYSTEM_TYPE | typeof TYPE_NOT_FOUND): ReadFailure {
    return { status: body === SYSTEM_TYPE ? 400 : 404, body };
}

/** A read that failed for a reason that says nothing about the name (TYP-03). */
function gatewayFailure(): ReadFailure {
    return { status: 500, body: { detail: "upstream connect error" } };
}

/** The host that owns the store, so destroy has a lifecycle (finding 7). */
@Component({ template: "", providers: [LayoutStore] })
class Host {
    readonly store = inject(LayoutStore);
}

function setup(): { store: LayoutStore; httpMock: HttpTestingController; destroy: () => void } {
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

/** Settle every in-flight typedef read with the given answer. */
function flushTypeDefs(httpMock: HttpTestingController, answer: Record<string, unknown>) {
    for (const request of httpMock.match((r) => r.url.startsWith(TYPEDEF_URL))) {
        request.flush(answer);
    }
}

/** Fail every in-flight typedef read with the given status and body. */
function failTypeDefs(httpMock: HttpTestingController, failure: ReadFailure) {
    for (const request of httpMock.match((r) => r.url.startsWith(TYPEDEF_URL))) {
        request.flush(failure.body, { status: failure.status, statusText: "Error" });
    }
}

/** Let the walk's promise chain settle. */
async function settle() {
    await new Promise((resolve) => setTimeout(resolve));
}

describe("Layout dispatch (DET-15)", () => {
    it("each of the eight names answers its layout without a read (DET-15, DET-33)", () => {
        const { store, httpMock } = setup();

        for (const name of Object.keys(LAYOUTS)) {
            store.resolve(name);
            expect(store.layout()).toBe(LAYOUTS[name as keyof typeof LAYOUTS]);
        }
        httpMock.expectNone(TYPEDEF_URL); // a direct hit never reads a typedef
        httpMock.verify();
    });

    it("the built-in Process keeps the default: the walk ends at its error (DET-33)", async () => {
        const { store, httpMock } = setup();

        // DET-33's row names the m4i type, as the legacy's dispatch did; a
        // plain `Process` (the Atlas built-in) walks, its typedef read
        // answers SYSTEM_TYPE, and the branch ends at the default.
        store.resolve("Process");
        expect(store.layout()).toBeUndefined();
        failTypeDefs(httpMock, noTypedef(SYSTEM_TYPE));
        await settle();

        expect(store.layout()).toBeUndefined();
        httpMock.verify();
    });

    it("a non-m4i type whose supertypes are all plain keeps the default (DET-15)", async () => {
        const { store, httpMock } = setup();

        store.resolve("DataSet");
        expect(store.layout()).toBeUndefined(); // default chrome while unresolved
        flushTypeDefs(httpMock, entityDef(["Asset", "Process"]));
        await settle();
        // Each non-m4i supertype is read in turn; none has a typedef of
        // its own (the "no typedef" answer ends the branch, TYP-02) and none
        // names one of the seven, so the walk ends at the default.
        failTypeDefs(httpMock, noTypedef(SYSTEM_TYPE));
        await settle();
        failTypeDefs(httpMock, noTypedef(SYSTEM_TYPE));
        await settle();

        expect(store.layout()).toBeUndefined();
        httpMock.verify();
    });

    it("a subtype of one of the seven takes that layout (DET-15)", async () => {
        const { store, httpMock } = setup();

        store.resolve("my_custom_entity");
        flushTypeDefs(httpMock, entityDef(["m4i_data_entity"]));
        await settle();

        expect(store.layout()).toBe(LAYOUTS.m4i_data_entity);
        httpMock.verify();
    });

    it("walks past a non-m4i supertype to the m4i name (DET-15)", async () => {
        const { store, httpMock } = setup();

        store.resolve("deep_type");
        // The first supertype is not m4i; its own walk finds the m4i root.
        const first = httpMock.expectOne(`${TYPEDEF_URL}deep_type`);
        first.flush(entityDef(["middle_type"]));
        await settle();
        const second = httpMock.expectOne(`${TYPEDEF_URL}middle_type`);
        second.flush(entityDef(["m4i_data_attribute"]));
        await settle();

        expect(store.layout()).toBe(LAYOUTS.m4i_data_attribute);
        httpMock.verify();
    });

    it("the walk stops at a built-in: its error answer ends the branch (DET-15)", async () => {
        const { store, httpMock } = setup();

        store.resolve("plain_asset");
        flushTypeDefs(httpMock, entityDef(["Referenceable"]));
        await settle();
        // Referenceable is a built-in: its read answers SYSTEM_TYPE (the
        // definite "no typedef" answer, TYP-02), the branch ends there with
        // a null memo, and no further URL rides the walk.
        failTypeDefs(httpMock, noTypedef(SYSTEM_TYPE));
        await settle();

        expect(store.layout()).toBeUndefined();
        httpMock.verify(); // the two reads above, nothing more
    });

    it("reads each name once: the typedef cache, and a re-resolve is free (DET-15, TYP-01)", async () => {
        const { store, httpMock } = setup();

        store.resolve("typed_once");
        flushTypeDefs(httpMock, entityDef(["m4i_field"]));
        await settle();
        expect(store.layout()).toBe(LAYOUTS.m4i_field);

        // The same name again: no request, same layout once the cached
        // walk settles (the guard answers from the typedef cache).
        store.resolve("m4i_data_domain");
        store.resolve("typed_once");
        httpMock.expectNone(TYPEDEF_URL);
        await settle();
        expect(store.layout()).toBe(LAYOUTS.m4i_field);

        // A second entity whose walk reaches the cached name: the cache
        // answers — one read of the new name, none of the old.
        store.resolve("another_type");
        const request = httpMock.expectOne(`${TYPEDEF_URL}another_type`);
        request.flush(entityDef(["typed_once"]));
        await settle();
        httpMock.expectNone(TYPEDEF_URL);

        // The layout inherits through the cached name: typed_once leads to
        // m4i_field, so the layout arrives without a second typedef read.
        expect(store.layout()).toBe(LAYOUTS.m4i_field);
        httpMock.verify();
    });

    it("a reset clears the layout and a quick switch cannot flash the old one (DET-15)", async () => {
        const { store, httpMock } = setup();

        store.resolve("slow_type"); // no answer yet — a walk is in flight
        store.resolve("m4i_system"); // a direct answer arrives at once
        expect(store.layout()).toBe(LAYOUTS.m4i_system);

        // The slow walk answers late: its answer is stale, the direct one
        // stands (the re-resolve guard).
        flushTypeDefs(httpMock, entityDef(["m4i_data_domain"]));
        await settle();
        expect(store.layout()).toBe(LAYOUTS.m4i_system);

        store.resolve(null);
        expect(store.layout()).toBeUndefined();
        httpMock.verify();
    });

    it("a built-in's SYSTEM_TYPE is kept: a second walk reaching it asks nothing (TYP-02)", async () => {
        const { store, httpMock } = setup();

        store.resolve("asset_once");
        flushTypeDefs(httpMock, entityDef(["Referenceable"]));
        await settle();
        failTypeDefs(httpMock, noTypedef(SYSTEM_TYPE)); // ATLAS-400-00-024
        await settle();
        expect(store.layout()).toBeUndefined();

        // The answer is definite about the name, so it stands (TYP-02): a
        // second entity whose walk reaches Referenceable reads only itself.
        store.resolve("asset_twice");
        const request = httpMock.expectOne(`${TYPEDEF_URL}asset_twice`);
        request.flush(entityDef(["Referenceable"]));
        await settle();
        httpMock.expectNone(TYPEDEF_URL);
        expect(store.layout()).toBeUndefined();
        httpMock.verify();
    });

    it("an unknown name's TYPE_NAME_NOT_FOUND is kept like any answer (TYP-02)", async () => {
        const { store, httpMock } = setup();

        store.resolve("draft_type");
        flushTypeDefs(httpMock, entityDef(["gone_type"]));
        await settle();
        failTypeDefs(httpMock, noTypedef(TYPE_NOT_FOUND)); // ATLAS-404-00-001
        await settle();
        expect(store.layout()).toBeUndefined();

        store.resolve("other_type");
        const request = httpMock.expectOne(`${TYPEDEF_URL}other_type`);
        request.flush(entityDef(["gone_type"]));
        await settle();
        httpMock.expectNone(TYPEDEF_URL);
        expect(store.layout()).toBeUndefined();
        httpMock.verify();
    });

    it("a read that failed for another reason is dropped: the next walk asks again (TYP-03)", async () => {
        const { store, httpMock } = setup();

        store.resolve("flaky_type");
        failTypeDefs(httpMock, gatewayFailure()); // a 500 that names nothing
        await settle();
        expect(store.layout()).toBeUndefined(); // the default, as today

        // The failed read said nothing about the name, so the cache holds
        // nothing (TYP-03): the next walk that needs it reads it again.
        store.resolve("another_type");
        const first = httpMock.expectOne(`${TYPEDEF_URL}another_type`);
        first.flush(entityDef(["flaky_type"]));
        await settle();
        const second = httpMock.expectOne(`${TYPEDEF_URL}flaky_type`);
        second.flush(entityDef(["m4i_data_entity"]));
        await settle();

        // The retry answers, and the layout arrives through it.
        expect(store.layout()).toBe(LAYOUTS.m4i_data_entity);
        httpMock.verify();
    });

    it("an entity whose read dropped keeps the default and re-walks on its next arrival (TYP-04)", async () => {
        const { store, httpMock } = setup();

        store.resolve("flaky_type");
        failTypeDefs(httpMock, gatewayFailure());
        await settle();
        expect(store.layout()).toBeUndefined();

        // The store repairs nothing behind the screen's back (TYP-04): no
        // timer and no read of its own, and no alert (DD-906).
        httpMock.verify();
        await settle();
        expect(store.layout()).toBeUndefined();

        // The walk a dropped read cut short never resolved the type, so the
        // guard lets the next arrival walk again (DD-905) and the layout
        // arrives once the read answers.
        store.resolve("flaky_type");
        const request = httpMock.expectOne(`${TYPEDEF_URL}flaky_type`);
        request.flush(entityDef(["m4i_data_entity"]));
        await settle();
        expect(store.layout()).toBe(LAYOUTS.m4i_data_entity);
        httpMock.verify();
    });

    it("a destroyed store writes nothing when the walk settles (finding 7)", async () => {
        const { store, httpMock, destroy } = setup();

        store.resolve("late_type");
        expect(store.layout()).toBeUndefined(); // the walk is in flight
        destroy();
        flushTypeDefs(httpMock, entityDef(["m4i_data_entity"]));
        await settle();

        // The store is gone: the late answer must not write its signal.
        expect(store.layout()).toBeUndefined();
        httpMock.verify();
    });

    it("a cyclic supertype graph settles to the default layout instead of hanging (finding 7)", async () => {
        const { store, httpMock } = setup();

        store.resolve("cycle_a");
        const first = httpMock.expectOne(`${TYPEDEF_URL}cycle_a`);
        first.flush(entityDef(["cycle_b"]));
        await settle();
        const second = httpMock.expectOne(`${TYPEDEF_URL}cycle_b`);
        second.flush(entityDef(["cycle_a"]));
        await settle();

        // The walk stops at the repeat instead of recursing without end, and
        // the cycle names no layout: the default stands.
        expect(store.layout()).toBeUndefined();
        httpMock.verify();
    });
});
