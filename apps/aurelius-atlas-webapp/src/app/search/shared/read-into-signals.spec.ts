import { Component } from "@angular/core";
import { TestBed } from "@angular/core/testing";
import { Observable, Subject } from "rxjs";

import { ReadIntoSignals } from "./read-into-signals";

/**
 * The read seam's own spec (22.2, FCH-01 to FCH-08): the lifecycle every store
 * used to hand-roll, tested directly so a store's migration cannot silently
 * drop a rule. A tiny host component builds the seam, because the seam injects
 * `DestroyRef` (FCH-04) and only a component fixture has a lifecycle to destroy.
 * A `Subject` plays the store's read: the test flushes it by hand, the way a
 * store's spec flushes an `HttpTestingController`.
 */
const ANSWER = { ok: true };

/**
 * A host component that owns two seams (standalone, SHL-01). It exists so the
 * seam's `inject(DestroyRef)` has a lifecycle to bind to and so destroy fires
 * on demand (FCH-04). Most tests use the one `rules` seam; the two-seam test
 * (FCH-07) uses both, the way the governance box does.
 */
@Component({ template: "" })
class Host {
    readonly rules = new ReadIntoSignals<unknown>();
    readonly verdicts = new ReadIntoSignals<unknown>();
}

/** The seam under test, mounted in a host so destroy fires (FCH-04). */
function setup() {
    TestBed.configureTestingModule({ imports: [Host] });
    const fixture = TestBed.createComponent(Host);
    const seam = fixture.componentInstance.rules;
    const next = vi.fn();
    const error = vi.fn();
    const handlers = { next, error };
    return { fixture, seam, next, error, handlers };
}

describe("Read seam (22.2, FCH-01..08)", () => {
    it("a late answer paints nothing and leaves loading for the current ask (FCH-01)", () => {
        const { seam, next, handlers } = setup();
        const first = new Subject<unknown>();
        const second = new Subject<unknown>();

        seam.ask(first, handlers);
        seam.ask(second, handlers); // the second ask is now current
        expect(seam.loading()).toBe(true);

        first.next(ANSWER); // a late answer to the superseded ask
        expect(next).not.toHaveBeenCalled();
        expect(seam.loading()).toBe(true); // the current ask still owes an answer

        second.next(ANSWER);
        expect(next).toHaveBeenCalledTimes(1);
        expect(seam.loading()).toBe(false);
    });

    it("a late answer errors nothing either (FCH-01)", () => {
        const { seam, error, handlers } = setup();
        const first = new Subject<unknown>();
        const second = new Subject<unknown>();

        seam.ask(first, handlers);
        seam.ask(second, handlers);

        first.error(new Error("gone"));
        expect(error).not.toHaveBeenCalled();

        second.next(ANSWER);
        expect(seam.loading()).toBe(false);
    });

    it("a re-ask of the same key reads again and paints, the guard counting asks (FCH-02)", () => {
        const { seam, next, handlers } = setup();
        let subscribed = 0;
        const read = () =>
            new Observable<unknown>((subscriber) => {
                subscribed++;
                subscriber.next(ANSWER);
                subscriber.complete();
            });

        seam.ask(read(), handlers);
        seam.ask(read(), handlers); // the same key, asked again

        expect(subscribed).toBe(2); // a re-ask is a real second read, not a swallowed one
        expect(next).toHaveBeenCalledTimes(2); // and the newest painted
    });

    it("loading stands from the ask to the answer on both paths (FCH-03)", () => {
        const { seam, handlers } = setup();

        const success = new Subject<unknown>();
        seam.ask(success, handlers);
        expect(seam.loading()).toBe(true);
        success.next(ANSWER);
        expect(seam.loading()).toBe(false);

        const failure = new Subject<unknown>();
        seam.ask(failure, handlers);
        expect(seam.loading()).toBe(true);
        failure.error(new Error("boom"));
        expect(seam.loading()).toBe(false);
    });

    it("a read that opts out of loading never moves the flag (FCH-03, DD-912)", () => {
        const { seam, handlers } = setup();
        const read = new Subject<unknown>();

        seam.ask(read, handlers, { loading: false });
        expect(seam.loading()).toBe(false);
        read.next(ANSWER);
        expect(seam.loading()).toBe(false);
    });

    it("destroy drops the pending ask silently and clears loading (FCH-04)", () => {
        const { fixture, seam, next, error, handlers } = setup();
        const read = new Subject<unknown>();
        seam.ask(read, handlers);
        expect(seam.loading()).toBe(true);

        fixture.destroy(); // the screen the answer was for is gone

        read.next(ANSWER);
        expect(next).not.toHaveBeenCalled();
        expect(error).not.toHaveBeenCalled();
        expect(seam.loading()).toBe(false);
    });

    it("stop drops the pending ask for a state with nothing to read (FCH-04)", () => {
        const { seam, next, handlers } = setup();
        const read = new Subject<unknown>();
        seam.ask(read, handlers);

        seam.stop(); // the store reached its null-entity state
        read.next(ANSWER);
        expect(next).not.toHaveBeenCalled();
        expect(seam.loading()).toBe(false);

        // stop with nothing pending is a no-op, so a null clear is idempotent.
        expect(() => seam.stop()).not.toThrow();
    });

    it("a superseded or stopped ask is dropped, never aborted (DD-909)", () => {
        // The webapp's store specs flush a superseded read (DET-42's stale
        // answers). An unsubscribe would report that read cancelled, so the
        // seam must leave a dropped ask's subscription running: only destroy
        // aborts (FCH-04, DD-910). A Subject that completes on unsubscribe is
        // the smallest probe for "did the seam pull the plug".
        const { seam, handlers } = setup();
        let unsubscribed = 0;
        const read = new Observable<unknown>((subscriber) => {
            subscriber.add(() => {
                unsubscribed++;
            });
        });

        seam.ask(read, handlers);
        seam.ask(read, handlers); // supersede the first ask
        seam.stop(); // and drop the second

        expect(unsubscribed).toBe(0); // neither drop touched the wire
    });

    it("destroy aborts the read that can still answer (DD-910)", () => {
        const { fixture, seam, handlers } = setup();
        let unsubscribed = 0;
        const read = new Observable<unknown>((subscriber) => {
            subscriber.add(() => {
                unsubscribed++;
            });
        });

        seam.ask(read, handlers);
        fixture.destroy();

        expect(unsubscribed).toBe(1); // the screen is gone, so the read is
        expect(seam.loading()).toBe(false);
    });

    it("a failure hands the raw error to the store and records nothing (FCH-05)", () => {
        const { seam, error, handlers } = setup();
        const read = new Subject<unknown>();
        const boom = { status: 500 };

        seam.ask(read, handlers);
        read.error(boom);
        expect(error).toHaveBeenCalledWith(boom); // raw, unmapped, for the store to hold or swallow
    });

    it("a success hands the raw answer to the store unmapped (FCH-06)", () => {
        const { seam, next, handlers } = setup();
        const read = new Subject<unknown>();

        seam.ask(read, handlers);
        read.next(ANSWER);
        expect(next).toHaveBeenCalledWith(ANSWER);
    });

    it("two seams in one store run independently (FCH-07)", () => {
        const rules = new Subject<unknown>();
        const verdicts = new Subject<unknown>();
        const rulesNext = vi.fn();
        const verdictsNext = vi.fn();

        TestBed.configureTestingModule({ imports: [Host] });
        const fixture = TestBed.createComponent(Host);
        const { rules: rulesSeam, verdicts: verdictsSeam } = fixture.componentInstance;

        rulesSeam.ask(rules, { next: rulesNext, error: vi.fn() });
        verdictsSeam.ask(verdicts, { next: verdictsNext, error: vi.fn() });

        rules.next(ANSWER); // one read answers; it must not touch the other's loading
        expect(rulesNext).toHaveBeenCalledTimes(1);
        expect(verdictsNext).not.toHaveBeenCalled();
        expect(rulesSeam.loading()).toBe(false);
        expect(verdictsSeam.loading()).toBe(true); // the decoration read still waits

        verdicts.next(ANSWER);
        expect(verdictsNext).toHaveBeenCalledTimes(1);
        expect(verdictsSeam.loading()).toBe(false);
    });

    it("an ask subscribes immediately, with no debounce (FCH-08)", () => {
        const { seam, next, handlers } = setup();
        let subscribed = 0;
        const immediate = new Observable<unknown>((subscriber) => {
            subscribed++;
            subscriber.next(ANSWER);
            subscriber.complete();
        });

        seam.ask(immediate, handlers);

        expect(subscribed).toBe(1); // subscribed synchronously, no timer
        expect(next).toHaveBeenCalledTimes(1); // answered synchronously, no minimum loading time
    });
});
