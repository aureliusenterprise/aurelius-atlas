import { inject, Injectable, signal } from "@angular/core";
import { PermissionsService } from "aurelius-atlas-data-access";
import { firstValueFrom } from "rxjs";

/**
 * What the server says the signed-in person may do beyond their token's roles
 * (CLD-14, DD-1009), read once per page load.
 *
 * Who manages a tenant's classifications is the tenant's choice, or the
 * deployment's: administrators only, or stewards too. The token carries the
 * roles but not that choice, so the menu entry and the Classifications route
 * ask the server. Any failed read counts as "may not": the server stays the
 * real gate, and a refused page helps nobody.
 */
@Injectable({ providedIn: "root" })
export class PermissionsStore {
    private readonly _service = inject(PermissionsService);

    private readonly _manageClassifications = signal(false);

    private _reading: Promise<void> | undefined;

    /** Whether the person may create, rename, and delete classifications (CLD-03, CLD-14). */
    readonly manageClassifications = this._manageClassifications.asReadonly();

    /**
     * Read the permissions, once: later calls share the first read.
     * @returns a promise that settles once the answer, or its failure, is in
     */
    ensureLoaded(): Promise<void> {
        this._reading ??= firstValueFrom(this._service.readPermissions()).then(
            (answer) => this._manageClassifications.set(answer?.manageClassifications === true),
            () => this._manageClassifications.set(false),
        );
        return this._reading;
    }

    /**
     * Forget the answer, so the next signed-in person gets their own (CLD-12).
     * The sign-out path calls it before the browser leaves.
     */
    clear(): void {
        this._reading = undefined;
        this._manageClassifications.set(false);
    }
}
