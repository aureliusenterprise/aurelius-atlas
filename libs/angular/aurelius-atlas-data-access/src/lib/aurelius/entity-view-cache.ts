import { Injectable } from "@angular/core";
import { Observable, of } from "rxjs";
import { EntityView } from "../atlas/atlas-view";
import { CachedQuery } from "./cached-query";

/** How many views the cache remembers, the cap ADR 064's cache clause sets (DD-605, VDR-07, CCH-02). */
const CACHE_SIZE = 50;

/**
 * The in-memory entity views (CCH-01, DD-915). The map, its cap, the eviction
 * order, and the clear all live here, so a reader names the policy and a caller
 * can empty it. {@link ViewEntityService} reads through this and holds no map of
 * its own.
 *
 * The last {@link CACHE_SIZE} views are kept (VDR-07, DD-605): a crumb or a
 * property link opened again in the session paints without a request, the save
 * tick evicts the saved guid, and a re-read moves its view to the front. A page
 * reload clears the memory, and signing out calls {@link clear} (CCH-04).
 */
@Injectable({
    providedIn: "root",
})
export class EntityViewCache {
    private readonly views = new Map<string, EntityView>();
    private readonly reads = new CachedQuery<EntityView>();

    /**
     * The remembered view of one guid, `undefined` when the cache does not hold
     * it (CCH-01).
     * @param guid the entity to look up
     * @returns the view the session read, or nothing
     */
    get(guid: string): EntityView | undefined {
        return this.views.get(guid);
    }

    read(guid: string, load: () => Observable<EntityView>): Observable<EntityView> {
        const remembered = this.views.get(guid);
        if (remembered !== undefined) return of(remembered);
        return this.reads.read(guid, load, (view) => this.remember(view));
    }

    /**
     * Keep ``view`` as the freshest, dropping the oldest past the cap (CCH-02).
     * @param view the answer to remember
     */
    remember(view: EntityView): void {
        this.views.delete(view.guid); // a re-read keeps one entry, at the front
        this.views.set(view.guid, view);
        if (this.views.size > CACHE_SIZE) {
            const oldest = this.views.keys().next();
            if (!oldest.done) {
                this.views.delete(oldest.value);
                this.reads.invalidate(oldest.value);
            }
        }
    }

    /**
     * Drop one entity's remembered view, so the next read asks the door (VDR-07:
     * the editor's save tick calls this before re-reading).
     * @param guid the entity whose view is no longer current
     */
    evict(guid: string): void {
        this.views.delete(guid);
        this.reads.invalidate(guid);
    }

    /**
     * Empty the cache, so the next read of any guid goes to the door (CCH-03,
     * DD-917). The sign-out path calls this (CCH-04).
     */
    clear(): void {
        this.views.clear();
        this.reads.clear();
    }
}
