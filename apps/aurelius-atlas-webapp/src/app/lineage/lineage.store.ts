import { computed, Injectable, signal } from "@angular/core";
import type { CategoryMap } from "aurelius-atlas-ui";
import type { LineageModelMetadata } from "aurelius-atlas-data-access";

import type { Ar3Model, Ar3View } from "./parse-ar3";

/**
 * The diagram's shared surface (DD-415's need, reshaped by 22.4's DD-921 to
 * DD-923): the app-scoped signals the canvas and the routed quickview both
 * read, because the quickview lives in the root `drawer` aux outlet and a
 * route there cannot see a page-level provider. It holds the selection, the
 * view the reader chose, the colour view's categories, the picked colours,
 * and — for the same reason — the model and its metadata (DD-922).
 *
 * The store owns no read (22.4). `LineageReadStore`, provided by the details
 * screen, starts the LDG-01 call and is the only writer of the model and the
 * metadata outside a test; it calls {@link release} when a new read replaces
 * the document and when the page that owns the read is destroyed (LGY-03,
 * LGY-04). Before 22.4 this class owned the call as well (DD-400), so a child
 * box started a fetch the page then read, and the answer outlived the page.
 */
@Injectable({ providedIn: "root" })
export class LineageStore {
    /**
     * The parsed model, or null for the empty/failed states (LDG-10). Written
     * by the page's read store (DD-922); read here by the viewer, the box's
     * drawn state through {@link activeView}, and the routed quickview.
     */
    readonly model = signal<Ar3Model | null>(null);

    /**
     * The answer's metadata rows (LDG-02's list): 7.22c's quickview merges
     * them into the Selection tab's Properties table (LDG-21), so they ride
     * beside the parsed model. The page's read store writes them (DD-922).
     */
    readonly metadata = signal<readonly LineageModelMetadata[]>([]);

    /**
     * The selected concept (LDG-25's one signal, DD-415): the viewer
     * paints it, the routed drawer reads and writes it. A concept id, or
     * null for none — the same value the URL's `drawer:lineage:...`
     * segment carries while the Selection tab is open.
     */
    readonly selected = signal<string | null>(null);

    /**
     * The view the reader chose (LDG-23, DD-415): null for the document's
     * first (LDG-12's default, {@link activeView}).
     */
    readonly drawnViewId = signal<string | null>(null);

    /**
     * The colour view's categories (UIC-30, DD-420, the legacy's
     * `bucketMapping`): concept id → category name. The legacy fed it only
     * from a host with a bucketing producer (model-compare, a violation
     * report) and the details page never had one; the same is true here —
     * null until a producer (a heatmap, a metric) writes it. The canvas
     * fills its elements from it and the View tab's legend table lists it.
     */
    readonly categories = signal<CategoryMap | null>(null);

    /**
     * The picked category colours (UIC-31, the legacy's legend edits):
     * category name → hex, written by the View tab's colour picker.
     * Session-only, as the legacy's were — a picked colour lives until the
     * categories change or the page reloads (DD-420).
     */
    readonly categoryColors = signal<CategoryMap | null>(null);

    /**
     * The view actually drawn (LDG-12's default resolved once, DD-415):
     * the chosen one, else the document's first, else none. The viewer
     * draws it; the drawer marks it selected and reads its concept (the
     * View tab's condition) — one resolution, both surfaces.
     */
    readonly activeView = computed<Ar3View | null>(() => {
        const model = this.model();
        if (model === null) {
            return null;
        }
        const id = this.drawnViewId();
        if (id === null) {
            return model.views[0] ?? null;
        }
        return model.views.find((view) => view.id === id) ?? null;
    });

    /**
     * One category's picked colour (UIC-31): the legacy's
     * `updateLegendColor` — write the pick, every element in the category
     * repaints through the canvas's legend join.
     * @param category the legend row's category
     * @param color the picked hex
     */
    setCategoryColor(category: string, color: string): void {
        this.categoryColors.update((current) => ({ ...current, [category]: color }));
    }

    /**
     * Drop the current document and everything keyed into it (LGY-03, LGY-04,
     * DD-924): the model and its metadata, plus the selection, the drawn view,
     * and the categories — all three are ids into the document being replaced,
     * so a routed quickview must not keep them (the harm the plan's finding 3
     * names). The picked colours stay: UIC-31's picks are keyed by category
     * name and live for the session (DD-420), and an override for a category
     * the next document has no row for simply colours nothing, as in the
     * legacy's regenerated legend.
     */
    release(): void {
        this.model.set(null);
        this.metadata.set([]);
        this.selected.set(null);
        this.drawnViewId.set(null);
        this.categories.set(null);
    }

    /**
     * Empty the store on sign-out (CCH-03, CCH-04, DD-918): the model, its
     * metadata, and everything keyed into it belong to the person who read
     * them, so the next person to sign in reads the door again. The sign-out
     * list calls it; it is {@link release} under the name the list asks for.
     */
    clear(): void {
        this.release();
    }
}
