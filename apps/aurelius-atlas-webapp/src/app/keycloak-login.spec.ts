/**
 * One sign-in navigation per page load (DD-1028): the guard's sign-in and the
 * expired-session sign-in must not both navigate, because Firefox aborts the
 * pair and strands the page.
 *
 * The Keycloak client is stubbed to match the shipped default adapter, whose
 * `login` navigates the window and then returns a promise that never settles —
 * so the lock cannot wait for the settle alone, and each test drives the timer
 * that bounds it.
 */
import type Keycloak from "keycloak-js";

const OPTIONS = { redirectUri: "https://app.test/en-US/search/browse" };

/** The window `signInOnce` holds the lock for, above which a stranded page recovers. */
const WINDOW_MS = 5_000;

/** A `login` like the default adapter's: it navigates, and its promise never settles. */
function navigatingLogin() {
    return vi.fn().mockImplementation(() => new Promise<void>(() => undefined));
}

function keycloakWith(login: ReturnType<typeof vi.fn>): Keycloak {
    return { login } as unknown as Keycloak;
}

// The lock is module state that lives for the page load, so each test must see
// a fresh module instance rather than the one the previous test left behind.
let signInOnce: typeof import("./keycloak-login").signInOnce;

beforeEach(async () => {
    vi.useFakeTimers();
    vi.resetModules();
    ({ signInOnce } = await import("./keycloak-login"));
});

// The Angular unit-test runner shares one module registry between the spec
// files of a worker (`isolate: false`), so a test that leaves a sign-in in
// flight would leave the lock held for whichever spec imports the module next:
// session-expiry.spec.ts then saw no sign-in at all. Fire the release timer
// before the real timers return, and drop this file's instance.
afterEach(() => {
    vi.runOnlyPendingTimers();
    vi.useRealTimers();
    vi.resetModules();
});

describe("signInOnce (DD-1028)", () => {
    it("starts one sign-in for concurrent callers (DD-1028)", () => {
        const login = navigatingLogin();
        const keycloak = keycloakWith(login);

        const first = signInOnce(keycloak, OPTIONS);
        const second = signInOnce(keycloak, OPTIONS);

        expect(login).toHaveBeenCalledTimes(1);
        expect(login).toHaveBeenCalledWith(OPTIONS);
        expect(second).toBe(first);
    });

    it("keeps the lock while the navigation is in flight (DD-1028)", async () => {
        // The real adapter's promise settles only on Keycloak's page, so on the
        // way out the page is never released: a later caller joins the sign-in
        // already navigating rather than starting a second document request.
        const login = navigatingLogin();
        const keycloak = keycloakWith(login);

        signInOnce(keycloak, OPTIONS);
        await vi.advanceTimersByTimeAsync(WINDOW_MS - 1);
        signInOnce(keycloak, OPTIONS);

        expect(login).toHaveBeenCalledTimes(1);
    });

    it("releases the lock when the navigation never leaves the page (DD-1028)", async () => {
        // A blocked or aborted `assign` leaves the document in place with a
        // promise that settles never. Without the window the page could never
        // sign in again; with it, the next caller's sign-in starts.
        const login = navigatingLogin();
        const keycloak = keycloakWith(login);

        signInOnce(keycloak, OPTIONS);
        await vi.advanceTimersByTimeAsync(WINDOW_MS);
        signInOnce(keycloak, OPTIONS);

        expect(login).toHaveBeenCalledTimes(2);
    });

    it("signs in again after a settled sign-in, without waiting out the window (DD-1028)", async () => {
        const login = vi.fn().mockResolvedValue(undefined);
        const keycloak = keycloakWith(login);

        await signInOnce(keycloak, OPTIONS);
        await signInOnce(keycloak, OPTIONS);

        expect(login).toHaveBeenCalledTimes(2);
        // The settle cleared its own timer rather than leaving it to fire.
        expect(vi.getTimerCount()).toBe(0);
    });

    it("signs in again after a failed sign-in (DD-1028)", async () => {
        // Vitest fails the run on an unhandled rejection, so the helper's own
        // bookkeeping copy of the rejection is checked by this test passing.
        const login = vi
            .fn()
            .mockImplementationOnce(() => Promise.reject(new Error("no route to the IdP")))
            .mockResolvedValue(undefined);
        const keycloak = keycloakWith(login);

        await signInOnce(keycloak, OPTIONS).catch(() => undefined);
        await signInOnce(keycloak, OPTIONS);

        expect(login).toHaveBeenCalledTimes(2);
        expect(vi.getTimerCount()).toBe(0);
    });

    it("lets only the sign-in that holds the lock clear it (DD-1028)", async () => {
        // The window expires on the first sign-in and a second starts. When the
        // first's promise then settles late, its release must not clear the
        // second one's lock — a third caller still joins the second sign-in.
        let settleFirst!: () => void;
        const login = vi
            .fn()
            .mockImplementationOnce(
                () =>
                    new Promise<void>((resolve) => {
                        settleFirst = resolve;
                    }),
            )
            .mockImplementation(() => new Promise<void>(() => undefined));
        const keycloak = keycloakWith(login);

        const first = signInOnce(keycloak, OPTIONS);
        await vi.advanceTimersByTimeAsync(WINDOW_MS);
        const second = signInOnce(keycloak, OPTIONS);
        expect(login).toHaveBeenCalledTimes(2);

        settleFirst();
        await Promise.resolve();
        expect(signInOnce(keycloak, OPTIONS)).toBe(second);
        expect(login).toHaveBeenCalledTimes(2);
        expect(second).not.toBe(first);
    });
});
