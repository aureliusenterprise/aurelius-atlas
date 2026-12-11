import { inject } from "@angular/core";
import { type CanActivateFn, Router } from "@angular/router";

import { PermissionsStore } from "../permissions.store";

/**
 * The Classifications route's guard (CLD-03, CLD-14, DD-1005, DD-1009): a
 * person the server does not let manage classifications is sent to the search
 * page. Unlike the editor's routes (EDT-09) the page is guarded, because a page
 * of actions the server would refuse helps nobody. The server stays the real
 * gate.
 *
 * @returns true, or the search page's URL, once the server has answered
 */
export const canManageClassificationsGuard: CanActivateFn = async () => {
    const permissions = inject(PermissionsStore);
    const router = inject(Router);
    await permissions.ensureLoaded();

    return permissions.manageClassifications() || router.createUrlTree(["/search/browse"]);
};
