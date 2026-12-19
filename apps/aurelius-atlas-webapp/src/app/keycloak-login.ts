import Keycloak, { type KeycloakLoginOptions } from "keycloak-js";

/**
 * How long one sign-in may hold the lock (DD-1028).
 *
 * The default adapter navigates the window and then returns a promise that
 * never settles (`keycloak-js`'s own `login` is `assign(...)` followed by
 * `await new Promise(() => {})`), so the settle alone can never release the
 * lock. A navigation that in fact never left the document — an aborted leg, a
 * blocked `assign` — would otherwise strand the page with no way to sign in
 * again for the rest of the load. The window is the navigation's own budget:
 * far above the few milliseconds that separate the guard and the
 * expired-session door on one boot, short enough that a stranded page
 * recovers by itself.
 */
const NAVIGATION_WINDOW_MS = 5_000;

/**
 * The sign-in in flight this load, or none (DD-1028).
 *
 * Module state on purpose: the two callers sit outside any component's tree —
 * one is a route guard function — and the lock has to be shared between them.
 * Its lifetime is the page load, which is the window the race needs. The
 * webapp's `AGENTS.md` names this file under "Where state lives".
 */
let pending: Promise<void> | null = null;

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
 * page is leaving anyway. Both doors ask for the same scopes (TNW-04), so
 * only the return address can be lost.
 * @param keycloak the Keycloak client
 * @param options where to return after the sign-in
 * @returns the in-flight sign-in, or the one already started
 */
/**
 * Drop the in-flight lock so the next caller starts a fresh sign-in.
 *
 * The lock is module state for the page load (DD-1028), and the unit-test
 * runner shares one module registry across every spec file on a worker. A
 * spec that leaves a sign-in in flight — the real adapter's promise never
 * settles — would otherwise strand a later spec's caller on a lock it never
 * took. Each spec that drives a sign-in clears the lock before its tests so
 * they start from an unlocked page. Production never calls this; the lock is
 * released by the settle or the navigation window.
 */
export function resetSignInLockForTests(): void {
    pending = null;
}

export function signInOnce(keycloak: Keycloak, options: KeycloakLoginOptions): Promise<void> {
    if (pending !== null) {
        return pending;
    }

    const started = keycloak.login(options);
    pending = started;

    const release = (): void => {
        globalThis.clearTimeout(timer);
        // Only this sign-in may clear the lock: a later one owns it by then.
        if (pending === started) {
            pending = null;
        }
    };

    // The timer covers what the settle never reaches; both settle handlers are
    // given, so this bookkeeping copy cannot surface as an unhandled rejection.
    // The caller receives `started` and keeps its own error path.
    const timer = globalThis.setTimeout(release, NAVIGATION_WINDOW_MS);
    started.then(release, release);

    return started;
}
