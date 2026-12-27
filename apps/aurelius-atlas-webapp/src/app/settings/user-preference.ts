import { signal, Signal, WritableSignal } from "@angular/core";

/**
 * The persistence seam (DD-160): the only code in the app that reads or
 * writes `localStorage` for settings. An owner service creates its
 * preference here; a server-backed store replaces this module's internals
 * (GET/PUT behind the same signal API) without touching owners, facade, or
 * panel. The keys are browser-scoped (DD-161) — see each owner for what it
 * stores. `user-preference.spec.ts` walks the source tree and fails if any
 * other file under `src/` reaches `localStorage` directly (THM-01, DD-927).
 *
 * One exception is written down (THM-02, DD-928): the theme owner
 * `DarkModeService` lives in the UI library and writes its `data-theme` key
 * itself, storing the bare word `dark`/`light` and not JSON. The pre-render in
 * `index.html` reads that word before Angular runs, and CSP allows that script
 * only by its hash (CHT-112), so the value stays raw.
 */

/** The theme's key — `DarkModeService`'s existing one, kept (SPL-04). */
export const THEME_KEY = "data-theme";

/** The time zone id SPL-07 stores. */
export const TIMEZONE_KEY = "aurelius-atlas.settings.timezone";

/** The default table page size SPL-08 stores. */
export const PAGE_SIZE_KEY = "aurelius-atlas.settings.pageSize";

/** The telemetry switch SPL-11 stores. */
export const TELEMETRY_KEY = "aurelius-atlas.settings.telemetry";

/** The search mode: how the search field searches (SBX-01, DD-473). */
export const SEARCH_MODE_KEY = "aurelius-atlas.settings.searchMode";

/** The relationship details presentation: cards or table (SPL-18, DD-1084). */
export const RELATIONSHIP_VIEW_MODE_KEY = "aurelius-atlas.settings.relationshipViewMode";

/**
 * The tenant the browser last signed in to, the silent check's choice (TNW-05,
 * DD-634). This is the seam's second stored fact, and it is a session fact, not
 * a preference (THM-03, DD-929): it records which tenant the browser tried last,
 * and it is not a setting the person configures. It stays here because the seam
 * is the only storage writer (THM-01), and `tenancy.ts` reads and writes it
 * through these functions.
 */
export const TENANT_KEY = "aurelius-atlas.session.tenant";

/**
 * Read a stored preference. The bootstrap gate (telemetry, `DATE_PIPE_DEFAULT_OPTIONS`)
 * reads through this before any service exists — `localStorage` is
 * synchronous, so a provider can branch on a setting (SPL-07, SPL-11).
 * @param key the storage key
 * @param initial the value when nothing is stored, stored is unparseable,
 *   or the browser denies storage access (private mode)
 * @param validate narrows the parsed value; return `false` to fall back to
 *   `initial`
 * @returns the stored value, narrowed and validated
 */
export function readPreference<T>(key: string, initial: T, validate?: (value: unknown) => boolean): T {
    let raw: string | null;
    try {
        raw = localStorage.getItem(key);
    } catch {
        return initial;
    }
    if (raw === null) {
        return initial;
    }
    let value: unknown;
    try {
        value = JSON.parse(raw) as unknown;
    } catch {
        return initial;
    }
    return validate && !validate(value) ? initial : (value as T);
}

/**
 * Persist a value. A write the browser denies (private mode) is swallowed —
 * the setting keeps working for the session.
 * @param key the storage key
 * @param value the value to store
 */
export function writePreference(key: string, value: unknown): void {
    try {
        localStorage.setItem(key, JSON.stringify(value));
    } catch {
        // Private mode: the session keeps its value, nothing persists.
    }
}

/** A signal with a setter: reads its storage key, writes through on set. */
export interface Persisted<T> {
    /** The current value, as a signal. */
    readonly value: Signal<T>;
    /** Set the value and persist it. */
    set(value: T): void;
}

/**
 * A preference signal (SPL-09): the stored value at construction — read
 * synchronously, so bootstrap can act on it — written back on every set.
 * @param key the storage key
 * @param initial the value when nothing is stored
 * @param validate narrows the stored value; `false` falls back to `initial`
 * @returns a signal-like with a persisting setter
 */
export function persisted<T>(key: string, initial: T, validate?: (value: unknown) => boolean): Persisted<T> {
    const state: WritableSignal<T> = signal(readPreference(key, initial, validate));

    return {
        value: state.asReadonly(),
        set(value: T): void {
            state.set(value);
            writePreference(key, value);
        },
    };
}
