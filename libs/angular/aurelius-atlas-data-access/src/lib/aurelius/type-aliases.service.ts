import { HttpClient } from "@angular/common/http";
import { inject, Injectable } from "@angular/core";
import { Observable } from "rxjs";
import { API_BASE_URL } from "../api-config";

/** One alias in the context of its base entity type (7.73, TAL-02). */
export type TypeAlias = {
    readonly guid: string;
    readonly typeName: string;
    readonly alias: string;
};

/** What `GET /api/aurelius/v1/type-aliases` answers (7.73, TAL-02). */
export type TypeAliasesAnswer = {
    readonly aliases: readonly TypeAlias[];
};

/**
 * The tenant's curated type alias vocabulary (7.73, TAL-02..TAL-05): the list,
 * the create, and the delete under `/api/aurelius/v1/type-aliases`. Every URL
 * composes from the injected {@link API_BASE_URL} (APC-01).
 */
@Injectable({ providedIn: "root" })
export class TypeAliasesService {
    private readonly http = inject(HttpClient);

    private readonly baseUrl = inject(API_BASE_URL);

    /**
     * The tenant's aliases, sorted (TAL-02).
     * @returns the aliases
     */
    list(): Observable<TypeAliasesAnswer> {
        return this.http.get<TypeAliasesAnswer>(`${this.baseUrl}/aurelius/v1/type-aliases`);
    }

    /**
     * Add one alias to the vocabulary (TAL-03).
     * @param typeName the base entity type
     * @param alias the alias to add
     * @returns the alias added
     */
    create(typeName: string, alias: string): Observable<TypeAliasesAnswer> {
        return this.http.post<TypeAliasesAnswer>(`${this.baseUrl}/aurelius/v1/type-aliases`, { typeName, alias });
    }

    /**
     * Rename one alias in the vocabulary (7.73, TAL-10).
     * @param guid the alias entry's GUID
     * @param newAlias the new alias text
     * @returns the alias renamed
     */
    rename(guid: string, newAlias: string): Observable<TypeAliasesAnswer> {
        return this.http.put<TypeAliasesAnswer>(
            `${this.baseUrl}/aurelius/v1/type-aliases/${encodeURIComponent(guid)}`,
            { alias: newAlias },
        );
    }

    /**
     * Remove one alias from the vocabulary (TAL-05).
     * @param guid the alias entry's GUID
     */
    remove(guid: string): Observable<void> {
        return this.http.delete<void>(`${this.baseUrl}/aurelius/v1/type-aliases/${encodeURIComponent(guid)}`);
    }
}
