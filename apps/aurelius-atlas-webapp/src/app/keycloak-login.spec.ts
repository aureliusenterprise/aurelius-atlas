/**
 * One sign-in navigation per page load (DD-1028): the guard's sign-in and the
 * expired-session sign-in must not both navigate, because Firefox aborts the
 * pair and strands the page. The Keycloak client is stubbed — the settle of
 * the shared promise is what releases the lock.
 */
import type Keycloak from "keycloak-js";

import { signInOnce } from "./keycloak-login";

const OPTIONS = { redirectUri: "https://app.test/en-US/search/browse" };

describe("signInOnce (DD-1028)", () => {
    it("starts one sign-in for concurrent callers (DD-1028)", async () => {
        const login = vi.fn().mockResolvedValue(undefined);
        const keycloak = { login } as unknown as Keycloak;

        await Promise.all([signInOnce(keycloak, OPTIONS), signInOnce(keycloak, OPTIONS)]);

        expect(login).toHaveBeenCalledTimes(1);
        expect(login).toHaveBeenCalledWith(OPTIONS);
    });

    it("signs in again after the first sign-in settles (DD-1028)", async () => {
        const login = vi.fn().mockResolvedValue(undefined);
        const keycloak = { login } as unknown as Keycloak;

        await signInOnce(keycloak, OPTIONS);
        await signInOnce(keycloak, OPTIONS);

        expect(login).toHaveBeenCalledTimes(2);
    });

    it("signs in again after a failed sign-in (DD-1028)", async () => {
        const login = vi
            .fn()
            .mockImplementationOnce(() => Promise.reject(new Error("no route to the IdP")))
            .mockResolvedValue(undefined);
        const keycloak = { login } as unknown as Keycloak;

        // The handler goes on at once — a rejected sign-in must not read as
        // an unhandled rejection on its way to the caller's own error path.
        await signInOnce(keycloak, OPTIONS).catch(() => undefined);
        await signInOnce(keycloak, OPTIONS);

        expect(login).toHaveBeenCalledTimes(2);
    });
});
