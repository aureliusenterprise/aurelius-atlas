import { HttpClient } from "@angular/common/http";
import { inject, Injectable } from "@angular/core";
import { Observable } from "rxjs";
import { API_BASE_URL } from "../api-config";

/**
 * What the server says the signed-in user may do beyond their token's roles
 * (`routes/permissions.py`, CLD-14, DD-1009).
 */
export interface PermissionsAnswer {
    /** Whether the user may create, rename, and delete classifications in their tenant. */
    manageClassifications: boolean;
}

/**
 * The client of the server's permissions route (CLD-14, DD-1009). Who manages
 * a tenant's classifications is the tenant's choice, which the token does not
 * carry, so the webapp asks the server instead of reading the roles.
 */
@Injectable({
    providedIn: "root",
})
export class PermissionsService {
    private readonly http = inject(HttpClient);
    private readonly baseUrl = inject(API_BASE_URL);

    /**
     * The signed-in user's permissions (CLD-14).
     * @returns the answer, or the caller's error when the server refuses
     */
    readPermissions(): Observable<PermissionsAnswer> {
        return this.http.get<PermissionsAnswer>(`${this.baseUrl}/aurelius/v1/permissions`);
    }
}
