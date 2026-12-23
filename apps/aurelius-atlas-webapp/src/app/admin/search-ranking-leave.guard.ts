import { CanDeactivateFn } from "@angular/router";

/** A routed page that asks before unsaved changes are lost (RKW-08). */
export type LeaveConfirming = {
    /** Whether the page may be left: nothing unsaved, or the person accepts the loss. */
    confirmLeave(): boolean;
};

/**
 * The Search ranking tab's leave guard (16.9b, RKW-08): leaving the tab, or
 * the admin menu, with unsaved changes asks the person first. It names the
 * tab by {@link LeaveConfirming}, so the routes do not load the tab eagerly.
 *
 * @param page the page being left
 * @returns whether the navigation may go on
 */
export const leaveSearchRankingGuard: CanDeactivateFn<LeaveConfirming> = (page) => page.confirmLeave();
