import { HttpClient } from "@angular/common/http";
import { inject, Injectable } from "@angular/core";
import { Observable } from "rxjs";
import { API_BASE_URL } from "../api-config";

/** The four tiers of a hybrid search, most important first (16.9a, HYB-01). */
export type RankingTier = "1" | "2" | "3" | "4";

/** The tenant's ranking factors (16.9a, RNK-02). */
export type RankingFactors = {
    readonly tierMultipliers: Readonly<Record<RankingTier, number>>;
    readonly textWeight: number;
    readonly exactNameBonus: number;
    readonly semanticWeight: number;
    readonly semanticCandidates: number;
    readonly semanticMinimum: number;
};

/** What every ranking route answers: the factors, the defaults, and each tier's types (16.9a, RNK-03). */
export type RankingAnswer = {
    readonly factors: RankingFactors;
    readonly defaults: RankingFactors;
    readonly tiers: Readonly<Record<RankingTier, readonly string[]>>;
};

/**
 * The tenant's search ranking factors (16.9b, RKW-02, RKW-06, RKW-07): the read,
 * the store, and the reset under `/api/aurelius/v1/search/ranking`. Every URL
 * composes from the injected {@link API_BASE_URL} (APC-01).
 */
@Injectable({ providedIn: "root" })
export class SearchRankingService {
    private readonly http = inject(HttpClient);

    private readonly baseUrl = inject(API_BASE_URL);

    /**
     * The tenant's factors, the defaults and the tiers (RNK-03).
     * @returns the ranking answer
     */
    get(): Observable<RankingAnswer> {
        return this.http.get<RankingAnswer>(this.url());
    }

    /**
     * Store a whole set of factors (RNK-04).
     * @param factors the factors to rank with
     * @returns the ranking answer, with the stored factors
     */
    put(factors: RankingFactors): Observable<RankingAnswer> {
        return this.http.put<RankingAnswer>(this.url(), factors);
    }

    /**
     * Remove the tenant's factors, so it ranks with the defaults (RNK-05).
     * @returns the ranking answer, with the defaults as factors
     */
    reset(): Observable<RankingAnswer> {
        return this.http.delete<RankingAnswer>(this.url());
    }

    private url(): string {
        return `${this.baseUrl}/aurelius/v1/search/ranking`;
    }
}
