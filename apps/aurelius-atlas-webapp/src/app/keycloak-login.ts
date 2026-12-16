import Keycloak, { type KeycloakLoginOptions } from "keycloak-js";

/**
 * One sign-in navigation per page load (DD-1028).
 *
 * `keycloak.login()` navigates the window to Keycloak, and its promise only
 * settles on Keycloak's page — so a second call while the first is in flight
 * is a second document request to the same auth URL. Chromium and WebKit let
 * the first one through; Firefox aborts both (`NS_BINDING_ABORTED`) and the
 * page is stranded where it was.
 *
 * Two callers can race: the root guard (APC-05) signs in on navigation, and a
 * `401` on a signed call signs in again (ALR-13). After a sign-out both fire
 * on the same boot — the guard for the missing session, the interceptor for
 * the version read the boot makes with it gone — which is how the sign-in
 * page never appeared on Firefox. Whoever asks first wins; the rest of the
 * page is leaving anyway.
 * @param keycloak the Keycloak client
 * @param options where to return after the sign-in
 * @returns the in-flight sign-in, or an already-settled promise when one started
 */
let pending: Promise<void> | null = null;

export function signInOnce(keycloak: Keycloak, options: KeycloakLoginOptions): Promise<void> {
    pending ??= keycloak.login(options).finally(() => {
        pending = null;
    });

    return pending;
}
