import { HttpClient } from "@angular/common/http";
import { inject, Injectable } from "@angular/core";
import { Observable } from "rxjs";
import { API_BASE_URL } from "../api-config";
import { ViewForTypeAnswer } from "../atlas/atlas-view";
import { CachedQuery } from "./cached-query";

/**
 * The client of the view family's form-slice door (VDE-02, AVW-11): one read
 * answers the whole type chain an editor needs to build a form for one type —
 * the named entity type and each of its supertypes, every typedef whole —
 * behind the same {@link API_BASE_URL} and authentication as the entity doors.
 *
 * Each chain is kept in memory by type name (DD-611): a second editor for the
 * same type, and the create flow that learns the type before the entity exists,
 * ask once. The last answers are what a session edits, and a loaded registry
 * entry cannot change under a name mid-session (a type edit through the door is
 * refused, AVW-04's type rule). Sign-out clears the chains and detaches reads
 * that started before it (CCH-04).
 */
@Injectable({
    providedIn: "root",
})
export class ViewTypeService {
    private readonly http = inject(HttpClient);
    private readonly baseUrl = inject(API_BASE_URL);
    private readonly chains = new CachedQuery<ViewForTypeAnswer>();

    /**
     * The type chain of one entity type: from memory when the session asked,
     * from the door otherwise (VDE-02).
     * @param name the entity type to build a form for
     * @returns the named type and its supertype chain, each typedef whole
     */
    forType(name: string): Observable<ViewForTypeAnswer> {
        return this.chains.read(name, () =>
            this.http.get<ViewForTypeAnswer>(`${this.baseUrl}/aurelius/v1/types/for-type/${encodeURIComponent(name)}`),
        );
    }

    /** Drop one type's remembered chain, so the next read asks the door. */
    invalidate(name: string): void {
        this.chains.invalidate(name);
    }

    /** Empty every remembered chain and detach in-flight reads (CCH-04). */
    clear(): void {
        this.chains.clear();
    }
}
