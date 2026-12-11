import { signal } from "@angular/core";
import { TestBed } from "@angular/core/testing";
import { provideRouter, Router, UrlTree } from "@angular/router";

import { PermissionsStore } from "../permissions.store";
import { canManageClassificationsGuard } from "./can-manage-classifications";

/**
 * The Classifications route's guard (CLD-03, CLD-14, DD-1009): it waits for the
 * server's answer, lets a manager through, and sends anyone else to search.
 */

function run(manages: boolean) {
    const ensureLoaded = vi.fn(() => Promise.resolve());
    TestBed.configureTestingModule({
        providers: [
            provideRouter([]),
            { provide: PermissionsStore, useValue: { ensureLoaded, manageClassifications: signal(manages) } },
        ],
    });
    const answer = TestBed.runInInjectionContext(() =>
        canManageClassificationsGuard(
            {} as Parameters<typeof canManageClassificationsGuard>[0],
            {} as Parameters<typeof canManageClassificationsGuard>[1],
        ),
    );
    return { answer, ensureLoaded };
}

describe("canManageClassificationsGuard (CLD-03, CLD-14)", () => {
    it("CLD-14: waits for the server's answer and lets a manager through", async () => {
        const { answer, ensureLoaded } = run(true);

        expect(await answer).toBe(true);
        expect(ensureLoaded).toHaveBeenCalledOnce();
    });

    it("CLD-03: sends anyone else to the search page", async () => {
        const answer = await run(false).answer;

        expect(answer).toBeInstanceOf(UrlTree);
        expect(TestBed.inject(Router).serializeUrl(answer as UrlTree)).toBe("/search/browse");
    });
});
