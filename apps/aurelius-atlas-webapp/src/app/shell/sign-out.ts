import { inject, Injectable } from "@angular/core";
import { ClassificationMetadataService, EntityViewCache, ViewTypeService } from "aurelius-atlas-data-access";

import { LineageStore } from "../lineage/lineage.store";
import { ClassificationNamesStore } from "../search/meta/classification-names.store";
import { TypeAliasesStore } from "../search/meta/type-aliases.store";
import { DashboardsService } from "./dashboards.service";
import { RealtimeService } from "../realtime/realtime.service";

/** What a member of the sign-out list must offer (CCH-03). */
export interface ClearOnSignOut {
    /** Empty the store, so the next read asks the door (CCH-03). */
    clear(): void;
}

/**
 * The sign-out list (CCH-04, DD-918): every root-scoped store that keeps an
 * answer in memory past one person's session. Signing out walks it and clears
 * every member, before the browser leaves for the provider (SHC-05).
 *
 * Today that is safe only because Keycloak logout is a full page redirect, and
 * neither code nor test enforced it. This file is the enforcement: the list is
 * the whole rule, and the header's logout path calls it. When a new root-scoped
 * store keeps another person's answer, it joins the list and its own spec names
 * that rule — the webapp's `AGENTS.md` states it. A store that keeps no person's
 * answer stays off it: the alert groups, the session identity, the version, and
 * the stored preferences are not a person's data (DD-920).
 */
@Injectable({ providedIn: "root" })
export class SignOut {
    /**
     * The list. The order carries no rule today: each member empties its own
     * memory and reads none of the others.
     */
    private readonly stores: readonly ClearOnSignOut[] = [
        inject(EntityViewCache),
        inject(RealtimeService),
        inject(ViewTypeService),
        inject(ClassificationMetadataService),
        inject(DashboardsService),
        // The lineage model, metadata, selection, drawn view, and categories (DD-922): the routed
        // quickview reads them from the root, so they outlive the page that read them.
        inject(LineageStore),
        // The tenant's classification names (CLD-12): the next person may sign in to another tenant.
        inject(ClassificationNamesStore),
        // The tenant's curated type alias vocabulary (7.73): the next person may sign in to another tenant.
        inject(TypeAliasesStore),
    ];

    /**
     * Empty every store on the list, so the next person to sign in reads the
     * door for everything (CCH-04).
     */
    clearAll(): void {
        for (const store of this.stores) {
            store.clear();
        }
    }
}
