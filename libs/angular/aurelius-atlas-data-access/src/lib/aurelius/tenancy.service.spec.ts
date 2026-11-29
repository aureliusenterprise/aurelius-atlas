import { provideHttpClient } from "@angular/common/http";
import { HttpTestingController, provideHttpClientTesting } from "@angular/common/http/testing";
import { TestBed } from "@angular/core/testing";
import { firstValueFrom } from "rxjs";
import { API_BASE_URL } from "../api-config";
import { DashboardsAnswer, TenancyAnswer } from "./atlas-tenancy";
import { loadTenancyAnswer, tenancyUrl, TenancyService } from "./tenancy.service";

/**
 * The tenancy client (CCH-05, CCH-06, DD-917): the two reads of
 * `routes/tenancy.py` behind typed methods. Who may see the dashboards link is
 * the server's rule (TDL-06, TDL-07); this proves only the call the client sends.
 */

const DASHBOARDS_URL = "/api/aurelius/v1/tenancy/dashboards";
const TENANCY_URL = "/api/aurelius/v1/tenancy";

describe("TenancyService.readDashboards (TDL-08, CCH-05)", () => {
    let service: TenancyService;
    let httpMock: HttpTestingController;

    const answer: DashboardsAnswer = { url: "https://atlas.example/grafana/d/tenant-catalogue?orgId=7" };

    beforeEach(() => {
        TestBed.configureTestingModule({
            providers: [provideHttpClient(), provideHttpClientTesting(), { provide: API_BASE_URL, useValue: "/api" }],
        });
        service = TestBed.inject(TenancyService);
        httpMock = TestBed.inject(HttpTestingController);
    });

    afterEach(() => httpMock.verify());

    it("reads the dashboards link through the client, below the API base (CCH-05)", async () => {
        const answered = firstValueFrom(service.readDashboards());

        const request = httpMock.expectOne(DASHBOARDS_URL);
        expect(request.request.method).toBe("GET");
        request.flush(answer);

        expect(await answered).toEqual(answer);
    });

    it("passes a refusal through, so the caller decides what it costs (TDL-09)", async () => {
        const failed = firstValueFrom(service.readDashboards());

        httpMock
            .expectOne(DASHBOARDS_URL)
            .flush({ errorCode: "AURELIUS-403-00-006" }, { status: 403, statusText: "Forbidden" });

        await expect(failed).rejects.toBeTruthy();
    });
});

describe("loadTenancyAnswer (TNW-02, CCH-06, DD-919)", () => {
    afterEach(() => {
        vi.unstubAllGlobals();
    });

    it("reads the answer with plain fetch, so it runs before sign-in (CCH-06)", async () => {
        const answer: TenancyAnswer = {
            enabled: true,
            operatorOrganization: "operators",
            operatorRole: "atlas-operator",
        };
        const asked: string[] = [];
        const fetchMock = vi.fn(async (url: string) => {
            asked.push(url);
            return new Response(JSON.stringify(answer), { status: 200 });
        });
        vi.stubGlobal("fetch", fetchMock);

        expect(await loadTenancyAnswer("/api/")).toEqual(answer);
        expect(asked).toEqual([TENANCY_URL]);
    });

    it("sends no bearer token, because no session exists yet (CCH-06)", async () => {
        const inits: (RequestInit | undefined)[] = [];
        const fetchMock = vi.fn(async (_url: string, init?: RequestInit) => {
            inits.push(init);
            return new Response(JSON.stringify({ enabled: false }), { status: 200 });
        });
        vi.stubGlobal("fetch", fetchMock);

        await loadTenancyAnswer("/api");

        // Plain fetch with no options: nothing here can carry a bearer token.
        expect(inits).toEqual([undefined]);
    });

    it("names the URL and the status when the server does not answer (TNW-02)", async () => {
        vi.stubGlobal(
            "fetch",
            vi.fn(async () => new Response("down", { status: 503, statusText: "Unavailable" })),
        );

        await expect(loadTenancyAnswer("/api")).rejects.toThrow(
            /Failed to load the tenancy \(\/api\/aurelius\/v1\/tenancy\): 503 Unavailable/,
        );
    });
});

describe("tenancyUrl (TNW-02)", () => {
    it("keeps the read on the webapp's own origin, whatever the base names (TNW-02)", () => {
        expect(tenancyUrl("/api")).toBe("/api/aurelius/v1/tenancy");
        expect(tenancyUrl("/api/")).toBe("/api/aurelius/v1/tenancy");
        expect(tenancyUrl("/gateway/api")).toBe("/gateway/api/aurelius/v1/tenancy");
        expect(tenancyUrl("//evil.example/api")).toBe("/evil.example/api/aurelius/v1/tenancy");
        expect(tenancyUrl("https://evil.example")).toBe("/https%3A/evil.example/aurelius/v1/tenancy");
        expect(tenancyUrl("")).toBe("/aurelius/v1/tenancy");
    });
});
