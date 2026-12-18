/**
 * The auth wiring {@link initialize} assembles (7.3): the Keycloak init options
 * (APC-05), the bearer-token interceptor config (APC-06), and the API base URL
 * (APC-01) — plus the absence of a hand-written token-refresh loop (APC-07).
 *
 * The wiring is tested at its seams: the two config decisions are exported from
 * `app.config.ts` and asserted directly, and the provider list is inspected for the
 * bearer config. The interceptor itself is driven end-to-end with the *real*
 * `includeBearerTokenInterceptor` from keycloak-angular and a stubbed `Keycloak`
 * instance — the seam keycloak-angular itself documents (`authenticated` /
 * `updateToken` / `getToken`). The real `keycloak-js` client is constructed by
 * `provideKeycloak` (its constructor validates the config — the APC-05 plumbing), and
 * its `init` is never called here: jsdom cannot run the SSO round-trip; that flow is
 * the e2e suite's (APC-10). `aurelius-atlas-observability` is NOT mocked: a
 * `vi.mock` of the alias path intercepts only this spec's import —
 * `app.config` assembles the real module's providers, so mock tokens never
 * match them (the 7.14 gate tests below). The real SDK is safe in the unit
 * environment: its provider functions are lazy — the OTel SDK starts in an
 * app initializer, which TestBed never runs here.
 */
import { HttpClient } from "@angular/common/http";
import { HttpTestingController, provideHttpClientTesting } from "@angular/common/http/testing";
import { DATE_PIPE_DEFAULT_OPTIONS, ViewportScroller } from "@angular/common";
import { ApplicationConfig, Provider } from "@angular/core";
import { TestBed } from "@angular/core/testing";
import { API_BASE_URL, LINEAGE_MODEL_BASE_URL, VALIDATE_ENTITY_BASE_URL } from "aurelius-atlas-data-access";
import { AURELIUS_METER_PROVIDER, AURELIUS_WEB_TRACER_PROVIDER } from "aurelius-atlas-observability";
import Keycloak from "keycloak-js";
import { INCLUDE_BEARER_TOKEN_INTERCEPTOR_CONFIG } from "keycloak-angular";
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";

import { AlertsStore } from "./alerts/alerts.store";
import {
    bearerTokenConfig,
    initialize,
    keycloakInitOptions,
    metricsUrl,
    NAVBAR_SCROLL_OFFSET,
    setNavbarScrollOffset,
} from "./app.config";
import { parseAppConfig } from "./config";
import { TELEMETRY_KEY, TIMEZONE_KEY } from "./settings/user-preference";
import { TENANCY } from "./tenancy";

const configPayload = {
    keycloak: { clientId: "aurelius", realm: "master", url: "https://keycloak.localhost:8443" },
    apiBaseUrl: "/api",
    otelExporterUrl: "/otel/v1/traces",
    appName: "Aurelius Atlas Data Governance",
};

/**
 * The Keycloak seams `includeBearerTokenInterceptor` reads: `updateToken()` before
 * adding the header (keycloak-angular's `conditionallyUpdateToken`) and the `token`
 * property it writes into the header (its `addAuthorizationHeader`).
 */
type KeycloakStub = {
    authenticated: boolean;
    token: string;
    updateToken: ReturnType<typeof vi.fn>;
};

function makeKeycloakStub(): KeycloakStub {
    return {
        authenticated: true,
        token: "test-token",
        updateToken: vi.fn(async () => true),
    };
}

/**
 * Run {@link initialize} against a stubbed `/config.json` and configure TestBed with
 * its providers plus HTTP testing and the Keycloak stub (the last provider wins for
 * the `Keycloak` token, so the real client `provideKeycloak` built is never consulted;
 * its `init` app-initializer never runs — TestBed initializers run at component
 * creation, which these tests never do).
 * @returns the provider list, for inspection
 */
async function bootstrap(
    keycloak: KeycloakStub,
    payload: unknown = configPayload,
    tenancy: unknown = { enabled: false },
): Promise<Provider[]> {
    // The config at /config.json, the server's tenancy at its own path (TNW-02).
    vi.stubGlobal(
        "fetch",
        vi.fn(
            async (url: string) =>
                new Response(JSON.stringify(url.endsWith("/tenancy") ? tenancy : payload), { status: 200 }),
        ),
    );
    const appConfig: ApplicationConfig = await initialize();
    vi.unstubAllGlobals();

    TestBed.configureTestingModule({
        providers: [...appConfig.providers, provideHttpClientTesting(), { provide: Keycloak, useValue: keycloak }],
    });
    return appConfig.providers as Provider[];
}

/**
 * Whether the provider set — entries nest: an EnvironmentProviders object
 * carries its list under `ɵproviders` — registers a token.
 * @param providers the assembled (nested) provider list
 * @param token the token to look for
 * @returns true when some entry provides the token
 */
function providesToken(providers: readonly Provider[], token: unknown): boolean {
    return providers.some((p) => {
        if (Array.isArray(p)) return providesToken(p as Provider[], token);
        if (typeof p !== "object" || p === null) return false;
        if ("provide" in p && p.provide === token) return true;
        const nested = (p as { ɵproviders?: Provider[] }).ɵproviders;

        return Array.isArray(nested) && providesToken(nested, token);
    });
}

describe("app providers (7.3)", () => {
    afterEach(() => TestBed.resetTestingModule());

    it("keycloakInitOptions is check-sso with the silent-SSO redirect (APC-05)", () => {
        expect(keycloakInitOptions()).toEqual({
            onLoad: "check-sso",
            silentCheckSsoRedirectUri: `${globalThis.location.origin}/silent-check-sso.html`,
        });
    });

    it("keycloakInitOptions asks the silent check for the remembered tenant with tenancy on (TNW-03, TNW-05)", () => {
        const on = { enabled: true, operatorOrganization: "operators", operatorRole: "atlas-operator" };

        expect(keycloakInitOptions({ enabled: false }, "acme")).not.toHaveProperty("scope");
        expect(keycloakInitOptions(on, "acme")).toMatchObject({ scope: "openid organization:acme" });
        expect(keycloakInitOptions(on, undefined)).toMatchObject({ scope: "openid organization" });
    });

    it("provides the server's tenancy, read before signing in (TNW-02)", async () => {
        const on = { enabled: true, operatorOrganization: "operators", operatorRole: "atlas-operator" };
        await bootstrap(makeKeycloakStub(), configPayload, on);

        expect(TestBed.inject(TENANCY)).toEqual(on);
    });

    it("initialize fails loudly when the tenancy can't be read (TNW-02)", async () => {
        vi.stubGlobal(
            "fetch",
            vi.fn(async (url: string) =>
                url.endsWith("/tenancy")
                    ? new Response("down", { status: 502, statusText: "Bad Gateway" })
                    : new Response(JSON.stringify(configPayload), { status: 200 }),
            ),
        );

        await expect(initialize()).rejects.toThrow(/Failed to load the tenancy .*: 502 Bad Gateway/);
        vi.unstubAllGlobals();
    });

    it("bearerTokenConfig covers /api, /lineage-model and /validate-entity calls only (APC-06, LDG-05, EDT-22)", () => {
        expect(bearerTokenConfig).toHaveLength(3);
        const [api, lineageModel, validateEntity] = bearerTokenConfig;
        expect(api.urlPattern.test("/api/atlas/admin/version")).toBe(true);
        expect(api.urlPattern.test("/api/atlas/v2/types/typedefs")).toBe(true);
        expect(lineageModel.urlPattern.test("/lineage-model/?guid=g-1")).toBe(true);
        expect(lineageModel.urlPattern.test("/api/atlas/admin/version")).toBe(false);
        expect(validateEntity.urlPattern.test("/validate-entity/")).toBe(true);
        expect(validateEntity.urlPattern.test("/api/atlas/admin/version")).toBe(false);
        expect(api.urlPattern.test("/otel/v1/traces")).toBe(false);
        expect(api.urlPattern.test("/config.json")).toBe(false);
    });

    it("bearerTokenConfig never matches a cross-origin URL (APC-06)", () => {
        // The patterns are anchored to same-origin relative paths: an absolute
        // URL that happens to contain /api/ must not receive the token.
        expect(bearerTokenConfig[0].urlPattern.test("https://evil.example/api/x")).toBe(false);
        expect(bearerTokenConfig[1].urlPattern.test("https://evil.example/lineage-model/x")).toBe(false);
        expect(bearerTokenConfig[2].urlPattern.test("https://evil.example/validate-entity/x")).toBe(false);
    });

    it("assembles the bearer config into the provider set (APC-06)", async () => {
        const providers = await bootstrap(makeKeycloakStub());

        const bearerProvider = providers
            .filter(
                (p): p is { provide: unknown; useValue: unknown } =>
                    typeof p == "object" && p != null && "provide" in p,
            )
            .find((p) => p.provide === INCLUDE_BEARER_TOKEN_INTERCEPTOR_CONFIG);

        expect(bearerProvider?.useValue).toBe(bearerTokenConfig);
    });

    it("seats the router's anchor jumps below the fixed navbar (DD-381)", async () => {
        // The scroller's `scrollOffset` option is read only on the
        // RouterModule.forRoot path, and this app takes provideRouter —
        // so the initializer carries the navbar's height to the seam the
        // anchor jump actually reads.
        await bootstrap(makeKeycloakStub());

        const setOffset = vi.spyOn(TestBed.inject(ViewportScroller), "setOffset");
        TestBed.runInInjectionContext(setNavbarScrollOffset);

        expect(setOffset).toHaveBeenCalledWith(NAVBAR_SCROLL_OFFSET);
    });

    it("provides the API base URL from the runtime config (APC-01)", async () => {
        await bootstrap(makeKeycloakStub());
        expect(TestBed.inject(API_BASE_URL)).toBe("/api");
    });

    it("leaves the lineage-model default when the config omits the key (LDG-07)", async () => {
        await bootstrap(makeKeycloakStub());
        expect(TestBed.inject(LINEAGE_MODEL_BASE_URL)).toBe("/lineage-model");
    });

    it("provides the lineage-model base URL from the runtime config (LDG-07)", async () => {
        await bootstrap(makeKeycloakStub(), { ...configPayload, lineageModelBaseUrl: "/aux/lineage" });
        expect(TestBed.inject(LINEAGE_MODEL_BASE_URL)).toBe("/aux/lineage");
    });

    it("leaves the validate-entity default when the config omits the key (EDT-22, DD-445)", async () => {
        await bootstrap(makeKeycloakStub());
        expect(TestBed.inject(VALIDATE_ENTITY_BASE_URL)).toBe("/validate-entity");
    });

    it("provides the validate-entity base URL from the runtime config (EDT-22)", async () => {
        await bootstrap(makeKeycloakStub(), { ...configPayload, validateEntityBaseUrl: "/aux/validate" });
        expect(TestBed.inject(VALIDATE_ENTITY_BASE_URL)).toBe("/aux/validate");
    });

    it("assembles the SDK providers when telemetry is on, the default (SPL-11)", async () => {
        // The gate reads the stored switch at bootstrap; the default is on,
        // so the SDK's provider set joins the app's (SHL-14, unchanged).
        const providers = await bootstrap(makeKeycloakStub());

        expect(providesToken(providers, AURELIUS_WEB_TRACER_PROVIDER)).toBe(true);
        expect(providesToken(providers, AURELIUS_METER_PROVIDER)).toBe(true);
    });

    it("assembles no SDK providers when the stored switch is off (SPL-11, DD-158)", async () => {
        // Off at bootstrap = the SDK is never assembled (the gate skips
        // both provide calls). The token probe, not an HTTP call: with the
        // SDK absent, the OTLP interceptor's tracer injection is the
        // gate-off runtime question the interceptor's own spec pins.
        localStorage.setItem(TELEMETRY_KEY, JSON.stringify(false));
        try {
            const providers = await bootstrap(makeKeycloakStub());

            expect(providesToken(providers, AURELIUS_WEB_TRACER_PROVIDER)).toBe(false);
            expect(providesToken(providers, AURELIUS_METER_PROVIDER)).toBe(false);
        } finally {
            localStorage.removeItem(TELEMETRY_KEY);
        }
    });

    it("sends API calls with the switch off: no tracer, no crash (SPL-11, DD-158)", async () => {
        // The composed-app version of the gate-off pin: the real chain runs,
        // and the OTLP interceptor — the outermost — finds no tracer. A
        // required injection there threw NG0201 on every call and the
        // reloaded app served nothing (found while wiring 7.26's chain test).
        localStorage.setItem(TELEMETRY_KEY, JSON.stringify(false));
        try {
            await bootstrap(makeKeycloakStub());
            const http = TestBed.inject(HttpClient);
            const controller = TestBed.inject(HttpTestingController);
            let answer: unknown;

            http.get("/api/atlas/admin/status").subscribe({ next: (body) => (answer = body) });
            await new Promise((resolve) => setTimeout(resolve));

            const req = controller.expectOne("/api/atlas/admin/status");
            expect(req.request.headers.has("traceparent")).toBe(false);
            req.flush("ok");
            expect(answer).toBe("ok");
        } finally {
            localStorage.removeItem(TELEMETRY_KEY);
        }
    });

    it("provides the date-pipe time zone from the store (SPL-07)", async () => {
        await bootstrap(makeKeycloakStub());
        // Nothing stored: no zone on the options, which makes DatePipe use
        // the system zone — the app's behaviour before the setting existed.
        expect(TestBed.inject(DATE_PIPE_DEFAULT_OPTIONS)?.timezone).toBeUndefined();

        localStorage.setItem(TIMEZONE_KEY, JSON.stringify("Europe/Amsterdam"));
        try {
            TestBed.resetTestingModule();
            await bootstrap(makeKeycloakStub());

            expect(TestBed.inject(DATE_PIPE_DEFAULT_OPTIONS)?.timezone).toBe("Europe/Amsterdam");
        } finally {
            localStorage.removeItem(TIMEZONE_KEY);
        }
    });

    it("the bearer interceptor signs /api calls (APC-06)", async () => {
        await bootstrap(makeKeycloakStub());

        TestBed.inject(HttpClient).get("/api/atlas/admin/version").subscribe();
        // The interceptor resolves updateToken/getToken asynchronously; flush microtasks.
        await new Promise((resolve) => setTimeout(resolve));

        const req = TestBed.inject(HttpTestingController).expectOne("/api/atlas/admin/version");
        expect(req.request.headers.get("Authorization")).toBe("Bearer test-token");
        req.flush({});
    });

    it("the bearer interceptor signs /lineage-model calls (APC-06, LDG-05)", async () => {
        await bootstrap(makeKeycloakStub());

        TestBed.inject(HttpClient)
            .get("/lineage-model/", { params: { guid: "g-1" } })
            .subscribe();
        await new Promise((resolve) => setTimeout(resolve));

        const req = TestBed.inject(HttpTestingController).expectOne("/lineage-model/?guid=g-1");
        expect(req.request.headers.get("Authorization")).toBe("Bearer test-token");
        req.flush({});
    });

    it("the bearer interceptor leaves non-/api calls alone (APC-06)", async () => {
        const keycloak = makeKeycloakStub();
        await bootstrap(keycloak);

        TestBed.inject(HttpClient).get("/other/thing").subscribe();
        await new Promise((resolve) => setTimeout(resolve));

        const req = TestBed.inject(HttpTestingController).expectOne("/other/thing");
        expect(req.request.headers.has("Authorization")).toBe(false);
        expect(keycloak.updateToken).not.toHaveBeenCalled();
        req.flush({});
    });

    // These ride the default telemetry gate (on): the SDK providers are
    // lazy, and the tracer token the OTel interceptor injects only exists
    // inside the gate — with it off, any HttpClient call throws NG0201
    // (the gate-off pin above checks the token list, never a call). The
    // zoneless app has no fakeAsync (it needs zone.js/testing), so the
    // retry's 150 ms wait rides vitest fake timers; the async advance also
    // flushes the bearer interceptor's token microtasks (APC-06).
    it("the retry sits inside the alerts chain, so a saved call never reaches the drawer (APC-12, APC-13)", async () => {
        await bootstrap(makeKeycloakStub());
        const http = TestBed.inject(HttpClient);
        const controller = TestBed.inject(HttpTestingController);
        const alerts = TestBed.inject(AlertsStore);
        let answer: unknown;

        vi.useFakeTimers();
        try {
            http.get("/api/atlas/v2/types/typedefs").subscribe((body) => (answer = body));
            await vi.advanceTimersByTimeAsync(1);
            controller
                .expectOne("/api/atlas/v2/types/typedefs")
                .flush(null, { status: 0, statusText: "Unknown Error" });
            await vi.advanceTimersByTimeAsync(150);
            controller.expectOne("/api/atlas/v2/types/typedefs").flush({ entityDefs: [] });
        } finally {
            vi.useRealTimers();
        }

        expect(answer).toEqual({ entityDefs: [] });
        expect(alerts.alerts()).toHaveLength(0);
    });

    it("the reporter still alerts when the retry fails too (APC-13, ALR-05)", async () => {
        await bootstrap(makeKeycloakStub());
        const http = TestBed.inject(HttpClient);
        const controller = TestBed.inject(HttpTestingController);
        const alerts = TestBed.inject(AlertsStore);

        vi.useFakeTimers();
        try {
            http.get("/api/atlas/admin/status").subscribe({ error: () => undefined });
            await vi.advanceTimersByTimeAsync(1);
            controller.expectOne("/api/atlas/admin/status").flush(null, { status: 0, statusText: "Unknown Error" });
            await vi.advanceTimersByTimeAsync(150);
            controller.expectOne("/api/atlas/admin/status").flush(null, { status: 0, statusText: "Unknown Error" });
            await vi.advanceTimersByTimeAsync(200);
        } finally {
            vi.useRealTimers();
        }

        expect(alerts.alerts()).toHaveLength(1);
        expect(alerts.alerts()[0].message).toBe("Request failed: GET /api/atlas/admin/status no response");
    });

    it("ships no hand-written updateToken scheduler (APC-07)", () => {
        // Anchored at process.cwd(): Vitest virtualises import.meta.url to
        // <workspace-root>/spec-app-*.js, and __dirname is the Vite root — either
        // recursive walk would scan node_modules (keycloak-js declares updateToken
        // in its own typings).
        const appDir = join(process.cwd(), "apps/aurelius-atlas-webapp/src/app");
        const sources = readdirSync(appDir, { recursive: true })
            .filter((entry): entry is string => typeof entry == "string")
            .filter((entry) => entry.endsWith(".ts") && !entry.endsWith(".spec.ts"))
            .map((entry) => ({ path: entry, text: readFileSync(join(appDir, entry), "utf8") }));

        // APC-07 bans the legacy periodic updateToken loop. Not even the
        // 7.17 ingest seam (DD-193) refreshes here: its on-demand
        // updateToken(30) lives in aurelius-atlas-observability's
        // createAureliusOtelIngestAuth, keyed to OTLP exports — the app
        // tree carries no refresh call site at all.
        const refreshCallers = sources.filter((source) => source.text.includes("updateToken("));

        expect(sources.length).toBeGreaterThan(0);
        expect(refreshCallers.map((source) => source.path)).toEqual([]);
    });

    it("metricsUrl prefers the explicit endpoint (SHL-14)", () => {
        const cfg = parseAppConfig({
            ...configPayload,
            otelMetricsExporterUrl: "https://m.example:4318/v1/metrics",
        });

        expect(metricsUrl(cfg)).toBe("https://m.example:4318/v1/metrics");
    });

    it("metricsUrl derives it from the traces endpoint (SHL-14)", () => {
        const cfg = parseAppConfig(configPayload);

        expect(metricsUrl(cfg)).toBe("/otel/v1/metrics");
    });

    it("metricsUrl derives it from a traces endpoint with a trailing slash (SHL-14)", () => {
        const cfg = parseAppConfig({ ...configPayload, otelExporterUrl: "/otel/v1/traces/" });

        expect(metricsUrl(cfg)).toBe("/otel/v1/metrics/");
    });

    it("metricsUrl fails loudly when the traces endpoint has an unexpected shape (SHL-14)", () => {
        const cfg = parseAppConfig({ ...configPayload, otelExporterUrl: "/otel/v1/spans" });

        expect(() => metricsUrl(cfg)).toThrow(/Cannot derive the metrics endpoint/);
    });

    it("initialize fails loudly when /config.json answers 500 (SHL-02)", async () => {
        // The app initializer awaits initialize(); a config failure rejects
        // bootstrap, so the operator sees the error instead of a silently
        // dead UI (SHL-02: config boot is fail-fast, never defaults).
        vi.stubGlobal(
            "fetch",
            vi.fn(async () => new Response("upstream exploded", { status: 500, statusText: "Server Error" })),
        );

        await expect(initialize()).rejects.toThrow(/Failed to load app config \(\/config\.json\): 500 Server Error/);
        vi.unstubAllGlobals();
    });
});
