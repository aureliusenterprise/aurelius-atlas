import { computed, DestroyRef, inject, Injectable, signal } from "@angular/core";
import { LineageModelService, type LineageModelResponse } from "aurelius-atlas-data-access";

import { ReadIntoSignals } from "../search/shared/read-into-signals";
import { LineageModelState } from "./lineage-state";
import { parseAr3Model } from "./parse-ar3";

/**
 * The lineage read of the details page (22.4, LGY-01..04, DD-921/DD-922):
 * the store that starts the LDG-01 call, provided by the details screen
 * beside `DetailsState`, so one component owns both reads (DET-08's rule
 * the plan's finding 3 asks for). Before 22.4 the child box started the
 * call (DD-400) while the page rendered its signals — the page could show a
 * pending stat for a fetch it never started, and the answer outlived the page.
 *
 * The store owns the read, not the answer's home: the model and the metadata
 * signals live on the root `LineageModelState`, because the routed quickview
 * can read only a root store (DD-415, DD-922). This class is their only
 * writer outside a test: {@link load} releases the shared surface first, and
 * destroying this store releases it again (LGY-04, DD-924) — the page's life
 * is the document's life.
 *
 * The three fetch values keep the box's three states (LDG-10, LGY-06):
 * pending while the seam's ask is in flight (FCH-03), drawn on a model, and
 * at rest for the 204, a failure, or an unparseable document — all of which
 * rest empty (DD-392's single fallback, kept: the drawer is the error
 * channel). The seam brings the supersede guard and the teardown (FCH-01,
 * FCH-04), so the newest ask is the only one that paints and a destroyed
 * page's pending ask ends silently.
 */
@Injectable()
export class LineageReadState {
    private readonly shared = inject(LineageModelState);

    private readonly lineageModel = inject(LineageModelService);

    /** The read seam (22.2): owns the loading flag, the supersede guard, and
     * the teardown. Declared before {@link loading}, which reads it. */
    private readonly read = new ReadIntoSignals<LineageModelResponse | null>();

    /** Whether this store has asked once. The seam's own flag begins false
     * (FCH-03), and the box's first state is the loading line, so
     * {@link loading} stands for true until the first ask (DD-400's initial
     * value, kept by LGY-06). */
    private readonly asked = signal(false);

    /** Whether the newest ask is in flight (LDG-10's pending state, FCH-03) —
     * pending from the store's creation until the first ask answers. */
    readonly loading = computed(() => !this.asked() || this.read.loading());

    /** The parsed model (LDG-10): the root signal's value (DD-922), read by
     * the box's drawn state and the LDG-32 stat through this store — one
     * signal, one read path (LGY-06). */
    readonly model = computed(() => this.shared.model());

    constructor() {
        // The page is gone: nothing in flight (the seam's own FCH-04
        // teardown) and nothing left in the shared surface (LGY-04, DD-924),
        // so a quickview opened later cannot answer from this document.
        inject(DestroyRef).onDestroy(() => this.shared.release());
    }

    /**
     * Read one guid (LDG-01): release the old document first (LGY-03), then
     * ask — unless the guid is empty, which is the screen's way of saying the
     * layout carries no Lineage Model box (LDG-09): nothing may be sent
     * (DD-921) and a call still in flight stops (FCH-04). A 204 answers null
     * (LDG-03), a malformed document throws in the reader (LDG-11), and a
     * failure lands on the error handler: all three rest at the empty state,
     * as before the split (LGY-06, DD-392).
     * @param guid the route's entity address, or "" for no box
     */
    load(guid: string): void {
        this.shared.release();
        if (guid === "") {
            // Nothing to read (FCH-04): a call still in flight belongs to the
            // document release just dropped, so it stops — its answer would
            // drop at the guard anyway, and the loading flag must not stand.
            // The store is now answering, so it rests instead of staying
            // pending from creation (LDG-10's at-rest state).
            this.read.stop();
            this.asked.set(true);
            return;
        }
        this.asked.set(true);
        this.read.ask(this.lineageModel.getLineageModel(guid), {
            next: (response) => {
                // A 204 answers null: release already left the empty state.
                if (response === null) {
                    return;
                }
                try {
                    this.shared.model.set(parseAr3Model(response.model));
                    this.shared.metadata.set(response.metadata);
                } catch {
                    // LDG-11: the reader threw on a broken document (DV-68's
                    // contract) — rest empty (the state release left).
                }
            },
            // DD-392: the legacy's silent catch, kept — the drawer is this
            // app's error channel (the widened 7.19 chain). Rest empty.
            error: () => {
                /* release left the empty state */
            },
        });
    }
}
