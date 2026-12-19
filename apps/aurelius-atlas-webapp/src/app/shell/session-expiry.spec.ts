/**
 * The expired-session door (ALR-13): a `401` on a signed URL becomes one
 * `warning` alert and one interactive sign-in back to the page shown. A dead
 * session fails every in-flight call at once, so the sign-in must fire once.
 */
import { TestBed } from "@angular/core/testing";
import Keycloak from "keycloak-js";

import { AlertsStore } from "../alerts/alerts.store";
import { resetSignInLockForTests } from "../keycloak-login";
import { NO_TENANCY, type Tenancy, TENANCY } from "../tenancy";
import { SessionExpiry } from "./session-expiry";

const TENANCY_ON: Tenancy = { enabled: true, operatorOrganization: "operators", operatorRole: "atlas-operator" };

function setup(tenancy: Tenancy = NO_TENANCY, login = vi.fn().mockResolvedValue(undefined)) {
    TestBed.configureTestingModule({
        providers: [
            { provide: Keycloak, useValue: { login } },
            { provide: TENANCY, useValue: tenancy },
        ],
    });

    return {
        expiry: TestBed.inject(SessionExpiry),
        alerts: TestBed.inject(AlertsStore),
        login,
    };
}

describe("SessionExpiry (ALR-13)", () => {
    // `signInOnce` holds a module-level lock for the page load (DD-1028), and
    // the door reaches it through `SessionExpiry`. The suite runs non-isolated,
    // so that lock is shared across every spec file on the worker: a file that
    // leaves a sign-in in flight (the `keycloak-login` spec's never-settling
    // navigation) would strand this door on a lock it never took. Each test
    // starts from an unlocked page, so the door always calls `login`.
    beforeEach(() => {
        resetSignInLockForTests();
    });

    it("warns and signs in to the page shown", () => {
        const { expiry, alerts, login } = setup();

        expiry.expired();

        expect(alerts.alerts()).toHaveLength(1);
        expect(alerts.alerts()[0]).toMatchObject({ severity: "warning" });
        expect(alerts.alerts()[0].message).toBe("Your session has expired. Signing you in again.");
        expect(login).toHaveBeenCalledTimes(1);
        expect(login).toHaveBeenCalledWith({ redirectUri: globalThis.location.href });
    });

    it("asks the sign-in for the organization scope with tenancy on (TNW-04, DD-582)", () => {
        // The door shares one sign-in with the root guard (DD-1028) and whoever
        // asks first decides the scopes, so with tenancy on it must ask for the
        // organization scope exactly as the guard does.
        const { expiry, login } = setup(TENANCY_ON);

        expiry.expired();

        expect(login).toHaveBeenCalledWith({
            redirectUri: globalThis.location.href,
            scope: "openid organization",
        });
    });

    it("signs in only once, however many calls report the expiry", () => {
        const { expiry, alerts, login } = setup();

        // A dead session fails every in-flight call at once, so the door's own
        // flag must swallow the later reports (ALR-13).
        expiry.expired();
        expiry.expired();

        expect(login).toHaveBeenCalledTimes(1);
        expect(alerts.alerts()).toHaveLength(1);
    });

    it("lets a later 401 try again after a sign-in that failed (ALR-13)", async () => {
        // A sign-in that never navigated (the IdP unreachable) must not leave
        // the page silently stuck on a dead session: the door re-arms, and the
        // next 401 gets a fresh alert and a fresh attempt.
        const login = vi
            .fn()
            .mockImplementationOnce(() => Promise.reject(new Error("no route to the IdP")))
            .mockResolvedValue(undefined);
        const { expiry, alerts } = setup(NO_TENANCY, login);

        expiry.expired();
        // The rejection propagates through multiple microtask hops (the
        // internal .then(release,release) and the caller's .catch), so we
        // yield enough ticks for both to complete.
        await new Promise((r) => setTimeout(r, 0));

        expect(login).toHaveBeenCalledTimes(1);
        expect(alerts.alerts()).toHaveLength(1);

        expiry.expired();

        expect(login).toHaveBeenCalledTimes(2);
        // The second alert merges into the same group (same severity, source,
        // message within the grouping window), so the group count grows.
        expect(alerts.alerts()).toHaveLength(1);
        expect(alerts.alerts()[0].count).toBe(2);
    });
});
