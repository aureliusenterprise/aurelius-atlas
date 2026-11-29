import { HttpClient } from "@angular/common/http";
import { inject, Injectable } from "@angular/core";
import { Observable } from "rxjs";
import { API_BASE_URL } from "../api-config";
import { DashboardsAnswer, TenancyAnswer } from "./atlas-tenancy";

/**
 * The client of the server's tenancy routes (`routes/tenancy.py`, CCH-05,
 * DD-916). The two reads share one file because they share one contract: the
 * signed-in read of the tenant's dashboards link (TDL-08) is the injectable
 * method, and the read that runs before sign-in is {@link loadTenancyAnswer},
 * because no provider exists yet when it runs (TNW-02).
 */
@Injectable({
    providedIn: "root",
})
export class TenancyService {
    private readonly http = inject(HttpClient);
    private readonly baseUrl = inject(API_BASE_URL);

    /**
     * The signed-in user's link to their tenant's catalogue dashboard (TDL-08).
     * The server decides who may see it and answers 403 or 404 for everyone
     * else (TDL-06, TDL-07), so the caller treats a failed read as "no link".
     * @returns the answer, or the caller's error when the server refuses
     */
    readDashboards(): Observable<DashboardsAnswer> {
        return this.http.get<DashboardsAnswer>(`${this.baseUrl}/aurelius/v1/tenancy/dashboards`);
    }
}

/**
 * The tenancy answer, read before any sign-in (TNW-02, DD-919).
 *
 * The library function rather than the injectable, because the read runs in the
 * webapp's `initialize()`, before `provideHttpClient` or `provideKeycloak`
 * exist. It sends no bearer token — there is no session yet — and it composes
 * its own URL the same way the services do (APC-01). What the answer must
 * contain is the webapp's rule, so {@link parseTenancy} stays there.
 *
 * @param apiBaseUrl the API's base, the value the app gives `API_BASE_URL`
 * @returns the server's answer, unparsed
 * @throws If the server does not answer, because the start cannot pick its
 * sign-in scope without it (TNW-02, SHL-02).
 */
export async function loadTenancyAnswer(apiBaseUrl: string): Promise<TenancyAnswer> {
    const url = tenancyUrl(apiBaseUrl);
    const response = await fetch(url);
    if (!response.ok) {
        throw new Error(`Failed to load the tenancy (${url}): ${response.status} ${response.statusText}`);
    }
    return (await response.json()) as TenancyAnswer;
}

/**
 * The answer's URL, on the webapp's own origin (TNW-02).
 *
 * The base is same-origin by the config's own contract, and the URL is rebuilt
 * from its encoded segments, so no scheme, host or `//` of the base can send the
 * read to another origin.
 *
 * @param apiBaseUrl the API's base, `/api`
 * @returns the same-origin path of the answer
 */
export function tenancyUrl(apiBaseUrl: string): string {
    const segments = apiBaseUrl
        .split("/")
        .filter((segment) => segment.length > 0)
        .map((segment) => encodeURIComponent(segment));

    return `/${segments.join("/")}/aurelius/v1/tenancy`.replace(/^\/\//, "/");
}
