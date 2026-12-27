import { Injectable, Signal } from "@angular/core";

import { persisted, Persisted, RELATIONSHIP_VIEW_MODE_KEY } from "./user-preference";

/**
 * The relationship details presentation (SPL-18, DD-1084): the existing cards
 * or the denser table.
 */
export type RelationshipViewMode = "cards" | "table";

/** The modes the settings panel offers, in its order: Cards, Table. */
export const RELATIONSHIP_VIEW_MODES: readonly RelationshipViewMode[] = ["cards", "table"];

/**
 * The relationship view mode's owner (SPL-18, DD-1084): a browser-local
 * preference written through `persisted()`, so this owner is the key's sole
 * storage writer (THM-01, DD-160, DD-161). It stays a preference owner under
 * NMG-03, not an eighteenth feature store. A browser that stored none, or a
 * corrupt store, shows the Cards presentation.
 */
@Injectable({ providedIn: "root" })
export class RelationshipViewModeService {
    private readonly pref: Persisted<RelationshipViewMode> = persisted<RelationshipViewMode>(
        RELATIONSHIP_VIEW_MODE_KEY,
        "cards",
        (value): value is RelationshipViewMode => RELATIONSHIP_VIEW_MODES.includes(value as RelationshipViewMode),
    );

    /** The chosen presentation. Read-only — writing goes through {@link set}. */
    readonly mode: Signal<RelationshipViewMode> = this.pref.value;

    /**
     * Store the chosen presentation.
     * @param mode cards or table
     */
    set(mode: RelationshipViewMode): void {
        this.pref.set(mode);
    }
}
