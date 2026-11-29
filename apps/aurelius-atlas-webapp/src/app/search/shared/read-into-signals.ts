import { DestroyRef, inject, signal } from "@angular/core";
import { type Observable, type Subscription } from "rxjs";

/** What one seam does with one ask's answer or error (FCH-05, FCH-06). */
export interface ReadHandlers<T> {
    /** The ask answered. The seam calls this only while the ask is still
     * current, with the raw answer — the store maps it (FCH-06). */
    next(value: T): void;
    /** The ask failed, with the raw error. The seam alerts nothing: the store
     * holds, swallows, or clears, as it chose before the seam (DD-911). */
    error(error: unknown): void;
}

/** One ask, handed to {@link ReadIntoSignals.ask}. */
export interface ReadOptions {
    /** Whether the seam's loading flag stands while the ask is in flight
     * (FCH-03). The ask sets it true and clears it when its own answer lands.
     * A decoration read that paints nothing until a data read lands passes
     * false, which is the governance box's verdict read (DD-912). */
    loading?: boolean;
}

/**
 * The one request lifecycle a store's read needs (22.2, findings 2 and 8):
 * the loading flag, the dropped-late-answer guard, the teardown, and the
 * dispatch of an answer or an error to the store's own handlers. It owns
 * nothing else (DD-907).
 *
 * A store creates one seam per read it hand-rolls and keeps its own value
 * signal, because an answer often writes two fields of one record at once and
 * the seam must not split that (DD-907). The store's ask is
 * {@link ReadIntoSignals.ask}: hand over the `Observable` and the two
 * handlers, and the seam subscribes immediately (FCH-08, no debounce) with
 * three rules the store no longer writes:
 *
 * 1. The newest ask is the current ask. A late answer calls neither handler,
 *    so nothing paints (FCH-01). The guard counts asks, not keys, so a re-ask
 *    of the same key reads again and paints (FCH-02) — the rule the retired
 *    `latestGuid` compare could not express (DD-908).
 * 2. {@link ReadIntoSignals.loading} is true from an ask until that ask's
 *    answer lands, on the success and the failure path alike (FCH-03). A
 *    superseded ask leaves the flag alone, because the current ask still owes
 *    an answer.
 * 3. When the store's provider is destroyed, {@link ReadIntoSignals.stop}
 *    drops the pending ask silently (FCH-04). The screen that would have read
 *    the answer is gone, and a loading flag no one can clear is the bug this
 *    closes (DD-910).
 *
 * The seam alerts nothing (FCH-05): 7.45's `FailureHolder` and
 * `alertOnFailure` stay the failure seam, and the store's error handler keeps
 * its own posture (quiet, or hold for the relay). A superseded ask loses its
 * subscription, not its HTTP request — unsubscribing never recalled the
 * message, and the guard's promise was always about what paints (DD-909).
 *
 * @typeParam T the answer the store reads
 */
export class ReadIntoSignals<T> {
    /** The seam's loading flag (FCH-03): owned here, read by the store's own
     * signal or exposed as it is. */
    readonly loading = signal(false);

    /** The ask count: the guard's key (FCH-01, FCH-02). */
    private generation = 0;

    /** The newest ask's subscription, so destroy can end it. A superseded ask
     * is deliberately left running — its answer drops at the guard, never by
     * aborting it (DD-909) — so it needs no handle here, and the newest
     * subscription replaces it on the next ask. */
    private current: Subscription | null = null;

    constructor() {
        // Every seam tears down with its provider (DD-910), which is today's
        // one store's DestroyRef usage (audit.store.ts:80) made universal.
        inject(DestroyRef).onDestroy(() => this.teardown());
    }

    /**
     * Ask once (FCH-08): subscribe now, and let the seam route the answer.
     * @param source the store's read call, cold until this subscribes
     * @param handlers what to do with the answer or the error, unmapped
     * @param options whether this read carries the loading flag (FCH-03)
     */
    ask(source: Observable<T>, handlers: ReadHandlers<T>, options: ReadOptions = {}): void {
        const generation = ++this.generation;
        const carriesLoading = options.loading !== false;
        if (carriesLoading) {
            this.loading.set(true);
        }
        const subscription = source.subscribe({
            next: (value) => {
                if (this.generation !== generation) {
                    return; // a newer ask superseded this answer (FCH-01)
                }
                if (carriesLoading) {
                    this.loading.set(false);
                }
                handlers.next(value);
            },
            error: (error: unknown) => {
                if (this.generation !== generation) {
                    return;
                }
                if (carriesLoading) {
                    this.loading.set(false);
                }
                handlers.error(error);
            },
        });
        // Kept for the teardown only. It is assigned after the subscribe call
        // above, so a read that answers synchronously never leaves a handler
        // reading it. A settled read stays here until the next ask replaces
        // it, which is harmless: unsubscribing a closed subscription does
        // nothing, and dropping a superseded ask never aborts it (DD-909).
        this.current = subscription;
    }

    /**
     * Drop the pending ask without asking for another (FCH-04): the store
     * reaches a state that has nothing to read — no entity, no search — and
     * the answer in flight belongs to a state the store left. Nothing paints,
     * records, or alerts, and the loading flag clears because the ask that set
     * it can no longer answer. The read itself is not aborted: an answer that
     * lands afterwards drops at the guard (DD-909). A store with no pending ask
     * does nothing.
     */
    stop(): void {
        this.generation++;
        this.loading.set(false);
    }

    /** The provider is gone: end the read still in flight (FCH-04, DD-910).
     * Unsubscribing is what stops a network read here, and it is the one place
     * the seam reaches for it — the screen that would have painted the answer
     * no longer exists, and its loading flag must not stand forever. */
    private teardown(): void {
        this.current?.unsubscribe();
        this.current = null;
        this.stop();
    }
}
