/**
 * The persistence seam (SPL-09, DD-160): `UserPreference` is the only code
 * touching localStorage, and it reads and writes its key with the
 * validation each owner supplies. Corruption and a denied storage
 * (private mode) fall back to the initial value — the settings never
 * brick the app (DD-161: a UX convenience, not a data store). THM-01 guards
 * the "only code" claim over the whole source tree, and THM-03 names the seam's
 * second stored fact (the tenant).
 */
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import {
    PAGE_SIZE_KEY,
    persisted,
    readPreference,
    TELEMETRY_KEY,
    TENANT_KEY,
    THEME_KEY,
    TIMEZONE_KEY,
    writePreference,
} from "./user-preference";

describe("user-preference (SPL-09)", () => {
    beforeEach(() => localStorage.clear());
    afterEach(() => localStorage.clear());

    it("names the browser-scoped keys the spec pins (SPL-09, DD-161)", () => {
        // The theme keeps DarkModeService's existing key; the rest share the
        // aurelius-atlas.settings. prefix. Keys carry no user identity.
        expect(THEME_KEY).toBe("data-theme");
        expect(TIMEZONE_KEY).toBe("aurelius-atlas.settings.timezone");
        expect(PAGE_SIZE_KEY).toBe("aurelius-atlas.settings.pageSize");
        expect(TELEMETRY_KEY).toBe("aurelius-atlas.settings.telemetry");
    });

    it("names the tenant as the seam's stored session fact, not a preference (THM-03, DD-634)", () => {
        // TENANT_KEY rides the seam because the seam is the only storage writer
        // (THM-01), not because it is a setting. It stores under the .session.
        // segment and round-trips through the seam like any other stored value.
        expect(TENANT_KEY).toBe("aurelius-atlas.session.tenant");
        expect(TENANT_KEY).not.toContain(".settings.");

        writePreference(TENANT_KEY, "acme");
        expect(localStorage.getItem(TENANT_KEY)).toBe(JSON.stringify("acme"));
        expect(readPreference<string | undefined>(TENANT_KEY, undefined)).toBe("acme");
    });

    it("reads the stored value back after a write (SPL-09)", () => {
        writePreference(TIMEZONE_KEY, "Europe/Amsterdam");

        expect(readPreference(TIMEZONE_KEY, null)).toBe("Europe/Amsterdam");
    });

    it("falls back to the initial when nothing is stored (SPL-09)", () => {
        expect(readPreference(PAGE_SIZE_KEY, 10)).toBe(10);
    });

    it("falls back to the initial on unparseable JSON (SPL-09)", () => {
        localStorage.setItem(TELEMETRY_KEY, "{not json");

        expect(readPreference(TELEMETRY_KEY, true)).toBe(true);
    });

    it("falls back to the initial when validation rejects the stored value (SPL-08, SPL-09)", () => {
        localStorage.setItem(PAGE_SIZE_KEY, JSON.stringify("twelve"));
        const positive = (v: unknown): boolean => typeof v === "number" && Number.isInteger(v) && v > 0;

        expect(readPreference(PAGE_SIZE_KEY, 10, positive)).toBe(10);
    });

    it("survives a storage the browser denies (SPL-09)", () => {
        // Private mode: getItem/setItem throw — reads fall back, writes are
        // swallowed, the session keeps working.
        const original = Object.getOwnPropertyDescriptor(Storage.prototype, "getItem");
        const originalSet = Object.getOwnPropertyDescriptor(Storage.prototype, "setItem");
        Object.defineProperty(Storage.prototype, "getItem", {
            value: () => {
                throw new Error("denied");
            },
        });
        Object.defineProperty(Storage.prototype, "setItem", {
            value: () => {
                throw new Error("denied");
            },
        });
        try {
            expect(readPreference(TIMEZONE_KEY, null)).toBeNull();
            expect(() => writePreference(TIMEZONE_KEY, "Europe/Amsterdam")).not.toThrow();
        } finally {
            if (original?.value) Object.defineProperty(Storage.prototype, "getItem", original);
            if (originalSet?.value) Object.defineProperty(Storage.prototype, "setItem", originalSet);
        }
    });

    it("persisted() reads the stored value at construction and writes back on set (SPL-09)", () => {
        writePreference(PAGE_SIZE_KEY, 20);
        const pref = persisted<number>(PAGE_SIZE_KEY, 10, (v) => typeof v === "number" && v > 0);

        expect(pref.value()).toBe(20);

        pref.set(50);

        expect(pref.value()).toBe(50);
        expect(localStorage.getItem(PAGE_SIZE_KEY)).toBe(JSON.stringify(50));
    });

    it("the app touches storage only through the seam (THM-01, DD-927)", () => {
        // The seam's comment states a rule about the whole tree (SPL-09, DD-160),
        // so a guard over one owner cannot prove it. A scan names every file that
        // breaks it, the same way app.config.spec.ts guards "no updateToken"
        // (APC-07). Anchored at process.cwd(): Vitest virtualises import.meta.url,
        // and the nx test task runs from the repo root.
        const srcDir = join(process.cwd(), "apps/aurelius-atlas-webapp/src");
        const seam = "app/settings/user-preference.ts";
        // A storage method call (`localStorage.getItem`, `sessionStorage.setItem`,
        // ...). A comment that names `localStorage` in prose has no method access,
        // so the rule's own comments are not hits.
        const reachesStorage = /\b(?:localStorage|sessionStorage)\s*\.\s*\w+\s*\(/;

        const offenders = readdirSync(srcDir, { recursive: true })
            .filter((entry): entry is string => typeof entry === "string")
            .filter((entry) => entry.endsWith(".ts") && !entry.endsWith(".spec.ts"))
            .filter((entry) => entry !== seam)
            .filter((entry) => reachesStorage.test(readFileSync(join(srcDir, entry), "utf8")))
            .map((entry) => entry.split("\\").join("/"));

        expect(offenders).toEqual([]);
    });
});
