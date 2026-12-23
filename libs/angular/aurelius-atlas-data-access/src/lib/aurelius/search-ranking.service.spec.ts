import { provideHttpClient } from "@angular/common/http";
import { HttpTestingController, provideHttpClientTesting } from "@angular/common/http/testing";
import { TestBed } from "@angular/core/testing";

import { provideApiBaseUrl } from "../api-config";
import { RankingAnswer, RankingFactors, SearchRankingService } from "./search-ranking.service";

/**
 * The search ranking service (16.9b): the read, store and reset calls under
 * `/api/aurelius/v1/search/ranking` (RNK-03..RNK-05).
 */

const URL = "/api/aurelius/v1/search/ranking";

const FACTORS: RankingFactors = {
    tierMultipliers: { "1": 1, "2": 0.7, "3": 0.4, "4": 0.1 },
    textWeight: 1,
    exactNameBonus: 1,
    semanticWeight: 0.6,
    semanticCandidates: 50,
    semanticMinimum: 0.5,
};

const ANSWER: RankingAnswer = {
    factors: FACTORS,
    defaults: FACTORS,
    tiers: { "1": ["m4i_data_entity", "m4i_dataset"], "2": [], "3": [], "4": [] },
};

function setup() {
    TestBed.configureTestingModule({
        providers: [provideHttpClient(), provideHttpClientTesting(), provideApiBaseUrl("/api")],
    });

    return { service: TestBed.inject(SearchRankingService), httpMock: TestBed.inject(HttpTestingController) };
}

describe("SearchRankingService (16.9b)", () => {
    it("RNK-03: reads the tenant's factors, the defaults and the tiers", () => {
        const { service, httpMock } = setup();
        let answer: RankingAnswer | undefined;
        service.get().subscribe((found) => (answer = found));

        const request = httpMock.expectOne(URL);
        expect(request.request.method).toBe("GET");
        request.flush(ANSWER);

        expect(answer).toEqual(ANSWER);
    });

    it("RNK-04: stores a whole set of factors", () => {
        const { service, httpMock } = setup();
        const tuned = { ...FACTORS, textWeight: 2 };
        service.put(tuned).subscribe();

        const request = httpMock.expectOne(URL);
        expect(request.request.method).toBe("PUT");
        expect(request.request.body).toEqual(tuned);
        request.flush({ ...ANSWER, factors: tuned });
    });

    it("RNK-05: resets to the defaults", () => {
        const { service, httpMock } = setup();
        service.reset().subscribe();

        const request = httpMock.expectOne(URL);
        expect(request.request.method).toBe("DELETE");
        request.flush(ANSWER);
        httpMock.verify();
    });
});
