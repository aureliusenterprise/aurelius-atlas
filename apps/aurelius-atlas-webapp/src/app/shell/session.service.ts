import { Injectable, inject, signal } from "@angular/core";
import Keycloak from "keycloak-js";

import { AccountLanguage } from "../settings/account-language.service";
import { rememberTenant, TENANCY, tenantOf } from "../tenancy";

/**
 * The signed-in session's display identity (SHC-05, SHC-08).
 *
 * The Aurelius header read a `credentials$` from `libs/authentication`; the
 * port reads the Keycloak token directly — injected as the `Keycloak` client
 * instance `provideKeycloak` registers (keycloak-angular's own services
 * inject the same token; its `KeycloakService` is the deprecated v18-era
 * class, which `provideKeycloak` does not provide). The guard (APC-05) has
 * resolved before any component renders, so the parsed token is present when
 * this service is first injected. `preferred_username`, falling back to
 * `e-mail`, is what the legacy header showed.
 *
 * The identity, e-mail, and tenant are read once, at construction, and stay
 * fixed for the page load. A token refresh that changes those claims is not
 * reflected here: the app has no refresh path to hook (APC-07 bans a
 * hand-written `updateToken` loop; refresh is keycloak-angular's), and the
 * fixed reading is correct only because logout is a full page redirect
 * (`keycloak.logout()`), so the next person's session constructs a fresh
 * service. `session.service.spec.ts` pins that the signals stay as constructed
 * across a `tokenParsed` change.
 */
@Injectable({ providedIn: "root" })
export class Session {
    private static readIdentity(keycloak: Keycloak): string {
        const token = keycloak.tokenParsed;

        return token?.["preferred_username"] ?? token?.["email"] ?? "";
    }

    private static readEmail(keycloak: Keycloak): string {
        return keycloak.tokenParsed?.["email"] ?? "";
    }
    private readonly keycloak = inject(Keycloak);

    private readonly identityState = signal(Session.readIdentity(this.keycloak));

    private readonly emailState = signal(Session.readEmail(this.keycloak));

    /**
     * The one organization the token names while tenancy is on, `undefined` for
     * none (TNW-06); remembered for the next silent check (TNW-05, DD-634).
     */
    readonly tenant = signal(inject(TENANCY).enabled ? tenantOf(this.keycloak.tokenParsed) : undefined).asReadonly();

    /** The identity to greet the user by, `""` when no session is readable. */
    readonly identity = this.identityState.asReadonly();

    /**
     * The signed-in user's e-mail (SRH-08, the governance card's
     * `directToUser`): the token's `email`, the legacy
     * `credentials.email` the Aurelius service read.
     */
    readonly email = this.emailState.asReadonly();

    constructor() {
        const tenant = this.tenant();
        if (tenant !== undefined) {
            rememberTenant(tenant);
        }
        this.syncAccountLanguage();
    }

    /**
     * Keycloak's account console and sign-in speak the webapp's language
     * (SHC-10, DD-665). Best-effort and awaited by nobody: the account save
     * rides on after the session is up, and a failure changes nothing here —
     * which is why the constructor only kicks it off.
     */
    private syncAccountLanguage(): void {
        void inject(AccountLanguage).save();
    }
}
