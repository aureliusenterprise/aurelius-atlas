import { provideHttpClient } from "@angular/common/http";
import { HttpTestingController, provideHttpClientTesting } from "@angular/common/http/testing";
import { TestBed } from "@angular/core/testing";

import { provideApiBaseUrl } from "../api-config";
import { TypeAliasesService } from "./type-aliases.service";

/**
 * The type alias vocabulary service (7.73, TAL-02..TAL-05): the list, create,
 * and delete calls under `/api/aurelius/v1/type-aliases`.
 */

const URL = "/api/aurelius/v1/type-aliases";

function setup() {
    TestBed.configureTestingModule({
        providers: [provideHttpClient(), provideHttpClientTesting(), provideApiBaseUrl("/api")],
    });

    return { service: TestBed.inject(TypeAliasesService), httpMock: TestBed.inject(HttpTestingController) };
}

describe("TypeAliasesService (7.73)", () => {
    const entry = { guid: "g-1", typeName: "m4i_dataset", alias: "Kafka Topic" };

    it("TAL-02: lists the tenant's aliases", () => {
        const { service, httpMock } = setup();
        let aliases: readonly { guid: string; typeName: string; alias: string }[] = [];
        service.list().subscribe((answer) => (aliases = answer.aliases));

        const request = httpMock.expectOne(URL);
        expect(request.request.method).toBe("GET");
        request.flush({ aliases: [entry] });

        expect(aliases).toEqual([entry]);
    });

    it("TAL-03: creates an alias for a base type", () => {
        const { service, httpMock } = setup();
        service.create("m4i_dataset", "Kafka Topic").subscribe();

        const request = httpMock.expectOne(URL);
        expect(request.request.method).toBe("POST");
        expect(request.request.body).toEqual({ typeName: "m4i_dataset", alias: "Kafka Topic" });
        request.flush({ aliases: [entry] });
    });

    it("TAL-10: renames an alias by its GUID", () => {
        const { service, httpMock } = setup();
        service.rename("g-1", "Kafka Stream").subscribe();

        const request = httpMock.expectOne(`${URL}/g-1`);
        expect(request.request.method).toBe("PUT");
        expect(request.request.body).toEqual({ alias: "Kafka Stream" });
        request.flush({ aliases: [{ ...entry, alias: "Kafka Stream" }] });
    });

    it("TAL-05: removes an alias by its GUID", () => {
        const { service, httpMock } = setup();
        service.remove("g-1").subscribe();

        const request = httpMock.expectOne(`${URL}/g-1`);
        expect(request.request.method).toBe("DELETE");
        request.flush(null);
    });
});
