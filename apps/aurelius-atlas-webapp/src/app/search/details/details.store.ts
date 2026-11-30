import { HttpErrorResponse } from "@angular/common/http";
import { Injectable, inject, signal } from "@angular/core";
import { type EntityView, ViewEntityService } from "aurelius-atlas-data-access";

import { type AlertNotice } from "../shared/alert-on-failure";
import { ReadIntoSignals } from "../shared/read-into-signals";

/**
 * The details screen's read store (DET-08, DET-13, DD-318, VDR-01): the
 * legacy `EntityDetailsService` ported to signals — the view for one guid,
 * in flight, and the failure alert — now reading the view family's door
 * (ADR 064) instead of the Atlas entity GET.
 *
 * The fetch follows the route's `:guid` (the URL is the screen's whole
 * address, DET-07): {@link load} is the one entry, called whenever the guid
 * changes. The shared read seam holds the fetch lifecycle (22.2, DD-907): its
 * counter guard drops an answer for a superseded guid — DET-08's
 * `latestEntityId` posture, now counting asks (DD-908), which is what lets
 * {@link reload} re-read the guid the screen already shows. A failed read
 * clears the entity and holds an error failure (the `SearchStore` idiom,
 * DD-214's visible failure path) for the screen's relay to alert (DD-871); a
 * 404 answers no entity, which the screen renders as the DET-02 empty state
 * (VDR-08). The view cache ADR 064 schedules lives in
 * {@link ViewEntityService}, not here (DD-605, which supersedes DD-318's
 * no-cache posture); this store keeps DD-318's fetch states and {@link reload}
 * evicts one guid before re-reading, the editor's save tick (DD-327, VDR-07).
 */
@Injectable()
export class DetailsStore {
    private readonly views = inject(ViewEntityService);

    /** The read seam (22.2): owns loading, the supersede guard, the teardown.
     * Declared before {@link loading}, which reads it. */
    private readonly read = new ReadIntoSignals<EntityView>();

    /** The view the newest load answered, or null (DET-09). */
    readonly entity = signal<EntityView | null>(null);

    /** Whether a load is in flight (DET-13's loading line). Owned by the seam
     * (FCH-03): it clears only for the current ask, so an answer for a
     * superseded guid no longer flickers it off while the newest read runs. */
    readonly loading = this.read.loading;

    /** The failed read awaiting the screen's relay (DD-871), oldest first. */
    readonly failures = signal<readonly AlertNotice[]>([]);

    /** Mark the held failures shown ({@link alertOnFailure}, DD-871). */
    handled(): void {
        this.failures.set([]);
    }

    /**
     * Fetch the entity for one guid (DET-08): the newest ask wins, a
     * superseded answer paints nothing (the seam's guard, FCH-01). A cached
     * guid answers without a request (VDR-07, DD-605).
     * @param guid the route's entity address
     */
    load(guid: string): void {
        this.read.ask(this.views.view(guid), {
            next: (view) => {
                this.entity.set(view);
            },
            error: (error: unknown) => {
                // A failed read leaves no entity: the screen renders the
                // DET-02 empty state (DET-13). The server's 404 is the
                // feature's own not-found handling and stays out of the
                // drawer (ALR-05's 4xx rule); every other failure holds the
                // legacy retrieve line for the screen's relay (DD-214's
                // visible path, DD-871's seam). The seam keeps the raw error
                // and alerts nothing (FCH-05); this handler owns the posture.
                this.entity.set(null);
                if (!isNotFound(error)) {
                    this.failures.update((held) => [
                        ...held,
                        {
                            severity: "error",
                            message: $localize`:@@search.services.entityDetails.retrieve:Retrieving the entity details`,
                        },
                    ]);
                }
            },
        });
    }

    /**
     * Re-read one guid the screen just saw change (VDR-07, DD-327): the
     * editor's save tick drops the cached view first, so the answer is the
     * door's, not the memory's. Because the seam counts asks, this re-ask of
     * the shown guid paints (FCH-02, DD-908). Every other arrival rides
     * {@link load}.
     * @param guid the entity the editor saved
     */
    reload(guid: string): void {
        this.views.evict(guid);
        this.load(guid);
    }
}

/**
 * Whether a failed read is the server's 404 (an unknown guid): the
 * screen's empty state answers it, the drawer does not (ALR-05's 4xx
 * rule, DET-13).
 * @param error the failed call's error
 * @returns whether the answer was 404
 */
function isNotFound(error: unknown): boolean {
    return error instanceof HttpErrorResponse && error.status === 404;
}
