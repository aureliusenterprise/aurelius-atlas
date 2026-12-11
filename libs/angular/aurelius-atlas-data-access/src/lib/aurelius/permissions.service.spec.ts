import { provideHttpClient } from "@angular/common/http";
import { HttpTestingController, provideHttpClientTesting } from "@angular/common/http/testing";
import { TestBed } from "@angular/core/testing";
import { firstValueFrom } from "rxjs";
import { API_BASE_URL } from "../api-config";
import { PermissionsService } from "./permissions.service";

/**
 * The permissions client (CLD-14, DD-1009): the read of `routes/permissions.py`
 * behind a typed method. Who may manage classifications is the server's rule;
 * this proves only the call the client sends.
 */
describe("PermissionsService.readPermissions (CLD-14)", () => {
    let service: PermissionsService;
    let httpMock: HttpTestingController;

    beforeEach(() => {
        TestBed.configureTestingModule({
            providers: [provideHttpClient(), provideHttpClientTesting(), { provide: API_BASE_URL, useValue: "/api" }],
        });
        service = TestBed.inject(PermissionsService);
        httpMock = TestBed.inject(HttpTestingController);
    });

    afterEach(() => httpMock.verify());

    it("reads the permissions below the API base", async () => {
        const answered = firstValueFrom(service.readPermissions());

        const request = httpMock.expectOne("/api/aurelius/v1/permissions");
        expect(request.request.method).toBe("GET");
        request.flush({ manageClassifications: true });

        expect(await answered).toEqual({ manageClassifications: true });
    });
});
