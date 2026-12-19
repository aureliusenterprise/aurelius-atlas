import { inject, Injectable, signal } from "@angular/core";
import { TenancyService } from "aurelius-atlas-data-access";

import { TENANCY } from "../tenancy";

/**
 * The signed-in user's link to their tenant's dashboards in Grafana, read once
 * per page load with tenancy on (TDL-08, DD-768).
 *
 * The server decides who may see them (TDL-06): the tenant's stewards and
 * administrators and the operators. It answers 200 with the link for them,
 * and 403 or 404 for everyone else. The menu shows the item only on 200; any
 * other answer, or none, leaves the link undefined and makes no noise (TDL-09).
 * With tenancy off there is nothing to ask, and no request is made.
 */
@Injectable({ providedIn: "root" })
export class DashboardsService {
    private readonly _url = signal<string | undefined>(undefined);

    /** The read generation: a clear drops the answer of a read started before it (CCH-04). */
    private generation = 0;

    /** The catalogue dashboard's address, `undefined` while unknown or when the user may not see it (TDL-08). */
    readonly url = this._url.asReadonly();

    constructor() {
        if (!inject(TENANCY).enabled) {
            return;
        }
        const generation = this.generation;
        inject(TenancyService)
            .readDashboards()
            .subscribe({
                next: (answer) => {
                    if (this.generation !== generation) {
                        return; // cleared while the read was in flight (CCH-04)
                    }
                    this._url.set(typeof answer?.url === "string" ? answer.url : undefined);
                },
                error: () => {
                    if (this.generation !== generation) {
                        return;
                    }
                    this._url.set(undefined);
                },
            });
    }

    /**
     * Forget the link, so the next signed-in person gets their own (CCH-03,
     * CCH-04, DD-920). The sign-out path calls it before the browser leaves.
     * A read still in flight belongs to the person who left and paints nothing.
     */
    clear(): void {
        this.generation++;
        this._url.set(undefined);
    }
}
