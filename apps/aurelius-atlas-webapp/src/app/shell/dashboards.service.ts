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

    /** The catalogue dashboard's address, `undefined` while unknown or when the user may not see it (TDL-08). */
    readonly url = this._url.asReadonly();

    constructor() {
        if (!inject(TENANCY).enabled) {
            return;
        }
        inject(TenancyService)
            .readDashboards()
            .subscribe({
                next: (answer) => this._url.set(typeof answer?.url === "string" ? answer.url : undefined),
                error: () => this._url.set(undefined),
            });
    }

    /**
     * Forget the link, so the next signed-in person gets their own (CCH-03,
     * CCH-04, DD-920). The sign-out path calls it before the browser leaves.
     */
    clear(): void {
        this._url.set(undefined);
    }
}
