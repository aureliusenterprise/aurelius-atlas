import { provideHttpClient } from "@angular/common/http";
import { HttpTestingController, provideHttpClientTesting } from "@angular/common/http/testing";
import { TestBed } from "@angular/core/testing";
import { firstValueFrom } from "rxjs";
import { API_BASE_URL } from "../api-config";
import { ClassificationMetadataService } from "./classification-metadata.service";

const HEADERS_URL = "/api/atlas/v2/types/typedefs/headers";
const METRICS_URL = "/api/atlas/admin/metrics";
const headers = [{ guid: "g-1", name: "DataSet", category: "ENTITY" }];
const metrics = { data: { classification: { tagEntities: 2 } } };

describe("ClassificationMetadataService", () => {
    let service: ClassificationMetadataService;
    let httpMock: HttpTestingController;

    beforeEach(() => {
        TestBed.configureTestingModule({
            providers: [provideHttpClient(), provideHttpClientTesting(), { provide: API_BASE_URL, useValue: "/api" }],
        });
        service = TestBed.inject(ClassificationMetadataService);
        httpMock = TestBed.inject(HttpTestingController);
    });

    afterEach(() => httpMock.verify());

    it("coalesces concurrent typedef header reads", async () => {
        const first = firstValueFrom(service.getTypedefHeaders());
        const second = firstValueFrom(service.getTypedefHeaders());

        httpMock.expectOne(HEADERS_URL).flush(headers);

        await expect(Promise.all([first, second])).resolves.toEqual([headers, headers]);
        expect(await firstValueFrom(service.getTypedefHeaders())).toEqual(headers);
        httpMock.expectNone(HEADERS_URL);
    });

    it("keeps filtered header queries separate and invalidates all header answers", async () => {
        const all = firstValueFrom(service.getTypedefHeaders());
        httpMock.expectOne(HEADERS_URL).flush(headers);
        await all;
        const entity = firstValueFrom(service.getTypedefHeaders({ type: "ENTITY" }));
        httpMock.expectOne(`${HEADERS_URL}?type=ENTITY`).flush(headers);
        await entity;

        service.invalidateTypedefHeaders();

        const refreshed = firstValueFrom(service.getTypedefHeaders({ type: "ENTITY" }));
        httpMock.expectOne(`${HEADERS_URL}?type=ENTITY`).flush(headers);
        await refreshed;
    });

    it("caches successful metrics and invalidates them explicitly", async () => {
        const first = firstValueFrom(service.getMetrics());
        httpMock.expectOne(METRICS_URL).flush(metrics);
        expect(await first).toEqual(metrics);
        expect(await firstValueFrom(service.getMetrics())).toEqual(metrics);
        httpMock.expectNone(METRICS_URL);

        service.invalidateMetrics();
        const refreshed = firstValueFrom(service.getMetrics());
        httpMock.expectOne(METRICS_URL).flush(metrics);
        expect(await refreshed).toEqual(metrics);
    });

    it("retries failed reads and clears cached and in-flight answers", async () => {
        const failed = firstValueFrom(service.getMetrics());
        httpMock.expectOne(METRICS_URL).flush({}, { status: 500, statusText: "error" });
        await expect(failed).rejects.toBeTruthy();
        const retry = firstValueFrom(service.getMetrics());
        httpMock.expectOne(METRICS_URL).flush(metrics);
        await retry;

        service.clear();
        const afterClear = firstValueFrom(service.getMetrics());
        httpMock.expectOne(METRICS_URL).flush(metrics);
        await afterClear;

        const late = firstValueFrom(service.getTypedefHeaders());
        service.clear();
        httpMock.expectOne(HEADERS_URL).flush(headers);
        await late;
        const fresh = firstValueFrom(service.getTypedefHeaders());
        httpMock.expectOne(HEADERS_URL).flush(headers);
        await fresh;
    });
});
