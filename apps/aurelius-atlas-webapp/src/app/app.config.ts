import { provideHttpClient, withInterceptors, withXhr } from "@angular/common/http";
import { DATE_PIPE_DEFAULT_OPTIONS, ViewportScroller } from "@angular/common";
import {
    ApplicationConfig,
    ErrorHandler,
    inject,
    provideAppInitializer,
    provideBrowserGlobalErrorListeners,
    provideZonelessChangeDetection,
} from "@angular/core";
import { provideRouter, TitleStrategy, withComponentInputBinding, withInMemoryScrolling } from "@angular/router";
import {
    loadTenancyAnswer,
    provideApiBaseUrl,
    provideLineageModelBaseUrl,
    provideValidateEntityBaseUrl,
} from "aurelius-atlas-data-access";
import { OTLPMetricExporter } from "@opentelemetry/exporter-metrics-otlp-http";
import { OTLPTraceExporter } from "@opentelemetry/exporter-trace-otlp-http";
import {
    aureliusOpenTelemetryHttpInterceptor,
    createAureliusOtelIngestAuth,
    createAureliusSessionResource,
    provideAureliusOpenTelemetry,
    provideAureliusOpenTelemetryMetrics,
} from "aurelius-atlas-observability";
import {
    INCLUDE_BEARER_TOKEN_INTERCEPTOR_CONFIG,
    includeBearerTokenInterceptor,
    provideKeycloak,
} from "keycloak-angular";
import Keycloak, { type KeycloakInitOptions } from "keycloak-js";

import { AppConfig, parseAppConfig } from "./config";
import { AtlasTitleStrategy } from "./title-strategy";
import { alertsErrorHandlerFactory } from "./alerts/alerts-error-handler";
import { alertsHttpInterceptor } from "./alerts/alerts-http.interceptor";
import { retryHttpInterceptor } from "./http/retry-http.interceptor";
import { routes } from "./routes";
import { TelemetryService } from "./settings/telemetry.service";
import { TimezoneService } from "./settings/timezone.service";
import { NO_TENANCY, parseTenancy, rememberedTenant, silentScope, type Tenancy, TENANCY } from "./tenancy";
import { APP_CONFIG } from "./tokens";

/**
 * Load and validate the runtime configuration served at `/config.json`.
 *
 * Fails loudly (rather than blank-screening) when the file is missing, not
 * reachable, or has the wrong shape (SHL-02).
 * @returns The typed {@link AppConfig}.
 */
async function loadConfig(): Promise<AppConfig> {
    const response = await fetch("/config.json");

    if (!response.ok) {
        throw new Error(`Failed to load app config (/config.json): ${response.status} ${response.statusText}`);
    }

    return parseAppConfig(await response.json());
}

/**
 * Metric signal URL: explicit config wins, else the traces endpoint with its
 * last path segment swapped (`.../v1/traces` -> `.../v1/metrics`). The URL is
 * parsed rather than string-replaced, so a trailing slash or a custom path
 * still lands on the metrics signal; an endpoint whose last segment is not
 * `traces` fails loudly instead of posting metrics to the traces endpoint.
 * @param config The parsed app config.
 * @returns The OTLP metrics endpoint.
 */
export function metricsUrl(config: AppConfig): string {
    if (config.otelMetricsExporterUrl !== undefined) {
        return config.otelMetricsExporterUrl;
    }

    const raw = config.otelExporterUrl;
    const absolute = /^[a-z][a-z0-9+.-]*:/i.test(raw);
    const url = new URL(raw, "http://localhost");
    const trailingSlash = url.pathname.endsWith("/");
    const segments = url.pathname.split("/");
    const lastIndex = trailingSlash ? segments.length - 2 : segments.length - 1;

    if (segments[lastIndex] !== "traces") {
        throw new Error(
            `Cannot derive the metrics endpoint from otelExporterUrl "${raw}": expected the last path segment to be "traces"`,
        );
    }
    segments[lastIndex] = "metrics";
    url.pathname = segments.join("/");

    return absolute ? url.toString() : `${url.pathname}${url.search}${url.hash}`;
}

/**
 * The Keycloak init options: `check-sso` (an existing SSO session signs in without a
 * click; the root guard in `routes.ts` redirects everyone else) with a silent-SSO
 * redirect at the origin root, where the `silent-check-sso.html` asset is served
 * (APC-05). With tenancy on, the silent check asks for the remembered tenant's
 * organization, else for the organization scope (TNW-05, DD-634).
 * @param tenancy the server's tenancy (TNW-02)
 * @param remembered the tenant this browser signed in to last
 * @returns the init options for {@link provideKeycloak}
 */
export function keycloakInitOptions(
    tenancy: Tenancy = NO_TENANCY,
    remembered: string | undefined = rememberedTenant(),
): KeycloakInitOptions {
    const scope = silentScope(tenancy, remembered);

    return {
        onLoad: "check-sso",
        silentCheckSsoRedirectUri: globalThis.location.origin + "/silent-check-sso.html",
        ...(scope === undefined ? {} : { scope }),
    };
}

/**
 * The bearer-token interceptor config (APC-06, DD-004): the token rides every
 * same-origin `/api` call — the Atlas API — every `/lineage-model` call, the
 * aux API's data path since 7.22a (LDG-05), and every `/validate-entity` call,
 * the editor's governance path since 7.24 (EDT-22). Nothing else. Since 6.1a
 * the server verifies it (AUT-02); it was sent from day one (DD-141). The aux
 * APIs verify it too (LM-08, VE-03) and forward it upstream unchanged (LM-04);
 * the verifier accepts the browser client through its extra-audience join
 * (DD-385). The patterns are anchored to same-origin relative paths, so an
 * absolute cross-origin URL that happens to contain `/api/` never matches.
 */
export const bearerTokenConfig = [
    { urlPattern: /^\/api\// },
    { urlPattern: /^\/lineage-model\// },
    { urlPattern: /^\/validate-entity\// },
];

/**
 * The height of the fixed navbar in px, the gap an anchor jump must clear
 * (DD-381). It is the brand's `--bulma-navbar-height` (4.25rem = 68px, the
 * legacy scroll directive's own 68px offset); the router's scroller takes a
 * pixel pair, not a CSS length, so the value is spelled out here.
 */
export const NAVBAR_SCROLL_OFFSET: [number, number] = [0, 68];

/**
 * The app initializer that seats the router's anchor jumps below the fixed
 * navbar (DD-381).
 *
 * `withInMemoryScrolling`'s `scrollOffset` option reaches the scroller only on
 * the `RouterModule.forRoot` path; on the `provideRouter` path this app takes,
 * the option is read by nothing. The offset goes to the `ViewportScroller`
 * itself, which is where the anchor jump reads it. Runs at bootstrap, before
 * the first navigation.
 */
export function setNavbarScrollOffset(): void {
    inject(ViewportScroller).setOffset(NAVBAR_SCROLL_OFFSET);
}

/**
 * Load the application configuration and assemble the providers.
 *
 * Increment 7.1 wires the shell (config + router) and the operational
 * telemetry (SHL-14): traces, metrics with Core Web Vitals, uncaught errors as
 * span events, and `traceparent` propagation on HTTP calls — all through
 * `aurelius-atlas-observability`, replacing the Aurelius Google Analytics and
 * clickstream paths (DD-129). Increment 7.3 adds the auth wiring (DD-133):
 * Keycloak with check-sso + silent-SSO (APC-05) and the bearer-token
 * interceptor on `/api` (APC-06, DD-004's in-memory token store), replacing the
 * Aurelius `libs/authentication` wholesale (DD-141) — the same provider set the
 * example app proves.
 * @returns The {@link ApplicationConfig} to bootstrap with.
 */
export async function initialize(): Promise<ApplicationConfig> {
    const config = await loadConfig();
    // Whether the server serves tenants, read before signing in (TNW-02, DD-636).
    // The read is the client's (CCH-05); the validation is the start's (DD-919).
    const tenancy = parseTenancy(await loadTenancyAnswer(config.apiBaseUrl));
    const sessionResource = createAureliusSessionResource();
    // The OTLP credential seam (DD-193, aurelius-atlas-observability): the
    // exporters read the user's token through its headers factory, lazily —
    // per export, from the live Keycloak client the gate's initializer
    // attaches below. No ordering is read into that attach: the factory
    // resolves the token at export time, when check-sso has long settled.
    const ingestAuth = createAureliusOtelIngestAuth();

    return {
        providers: [
            provideBrowserGlobalErrorListeners(),
            // Uncaught errors (window.onerror + unhandledrejection) become
            // exception events on the active span, or a standalone error
            // span — and, above it (ALR-04, DD-172), an alert in the drawer.
            // The chain records first, then delegates: SHL-14 is untouched.
            { provide: ErrorHandler, useFactory: alertsErrorHandlerFactory },
            // The telemetry gate (SPL-11, DD-158): the stored switch decides
            // at bootstrap. Off = no providers at all — the OTLP interceptor
            // finds no tracer and passes calls through untracked (an
            // unprovided token must stay an optional injection there, or the
            // first call throws NG0201); TelemetryService's optional token
            // injections return null exactly then. On = the SDK is assembled
            // as before (SHL-14).
            ...(TelemetryService.storedEnabled()
                ? [
                      provideAureliusOpenTelemetry({
                          exporter: new OTLPTraceExporter({
                              url: config.otelExporterUrl,
                              // The user token rides every push (DD-193):
                              // the OTLP leg is outside HttpClient, so the
                              // bearer interceptor above cannot cover it.
                              headers: ingestAuth.headers,
                          }),
                          name: "aurelius-atlas-webapp",
                          resource: sessionResource,
                      }),
                      provideAureliusOpenTelemetryMetrics({
                          exporter: new OTLPMetricExporter({
                              url: metricsUrl(config),
                              headers: ingestAuth.headers,
                          }),
                          name: "aurelius-atlas-webapp",
                          resource: sessionResource,
                      }),
                      // The seam's other end (DD-193, CIA-02): the live
                      // Keycloak client — the same DI instance the bearer
                      // interceptor reads — into the headers factory. Inside
                      // the gate: with telemetry off there is no exporter to
                      // feed, and no credential to stage.
                      provideAppInitializer(() => ingestAuth.attach(inject(Keycloak))),
                  ]
                : []),
            // The display time zone (SPL-07): the stored choice, unset = the
            // system default. DatePipe formats against it (the token replaces
            // the legacy DATE_TIME_ZONE, removed in Angular 22; the options
            // token supersedes DATE_PIPE_DEFAULT_TIMEZONE); changing it takes
            // effect on reload, which the settings panel states.
            {
                provide: DATE_PIPE_DEFAULT_OPTIONS,
                useFactory: () => ({ timezone: TimezoneService.storedTimezone() ?? undefined }),
            },
            // The REST client composes every URL from this base — the Aurelius
            // deployment-proxy coupling is not ported (APC-01, DD-139).
            provideApiBaseUrl(config.apiBaseUrl),
            // The lineage-model client's own base (LDG-07, DD-387): the config
            // key when set, the client's `/lineage-model` default when not —
            // the token is provided only for the override.
            ...(config.lineageModelBaseUrl ? [provideLineageModelBaseUrl(config.lineageModelBaseUrl)] : []),
            // The validate-entity client's own base (7.24, EDT-22, DD-445):
            // the config key when set, the client's `/validate-entity` default
            // when not — the token is provided only for the override.
            ...(config.validateEntityBaseUrl ? [provideValidateEntityBaseUrl(config.validateEntityBaseUrl)] : []),
            // check-sso + silent-SSO: an existing SSO session signs in without a
            // click; the root guard (routes.ts) redirects everyone else (APC-05).
            provideKeycloak({
                config: config.keycloak,
                initOptions: keycloakInitOptions(tenancy),
            }),
            { provide: TENANCY, useValue: tenancy },
            // Bearer token on every /api call (APC-06, DD-004). The server
            // verifies it since 6.1a (AUT-02; sent from day one, DD-141), and
            // refresh is keycloak-angular's — the legacy updateToken loop is
            // not ported (APC-07).
            {
                provide: INCLUDE_BEARER_TOKEN_INTERCEPTOR_CONFIG,
                useValue: bearerTokenConfig,
            },
            provideZonelessChangeDetection(),
            provideRouter(
                routes,
                withComponentInputBinding(),
                // Aurelius routes with `scrollPositionRestoration: 'enabled'` (SHL-06).
                // `anchorScrolling` is the router's own anchor jump (DD-381): a URL
                // fragment scrolls to its box, so the details screen's section links
                // ride the router and the address carries the section.
                withInMemoryScrolling({ anchorScrolling: "enabled", scrollPositionRestoration: "enabled" }),
            ),
            // The document title follows the route (TITLE-001, WCAG 2.4.2)
            // instead of staying the static index.html string; the strategy
            // reads each route's data.title (routes.ts).
            { provide: TitleStrategy, useClass: AtlasTitleStrategy },
            // The navbar's height on the anchor jump (DD-381): the scroller's
            // option does not reach this path, so the offset is set where the
            // jump reads it.
            provideAppInitializer(setNavbarScrollOffset),
            // The OTLP interceptor adds W3C traceparent to every API call so
            // browser and server spans join one trace (ADR 016); the bearer
            // interceptor adds the Keycloak token to /api (APC-06); the alerts
            // reporter watches /api responses and records 5xx/network failures
            // as alerts, re-throwing untouched (ALR-05, DD-173); the retry
            // interceptor sits innermost (APC-13, DD-449) and resends an
            // idempotent call once when its connection dies (APC-12), so the
            // reporter and the tracer see only the outcome after the retry.
            provideHttpClient(
                withXhr(),
                withInterceptors([
                    aureliusOpenTelemetryHttpInterceptor,
                    includeBearerTokenInterceptor,
                    alertsHttpInterceptor,
                    retryHttpInterceptor,
                ]),
            ),
            // The validated config is provided so feature slices read it from DI
            // instead of fetching it themselves (SHL-10: one settings channel).
            { provide: APP_CONFIG, useValue: config },
        ],
    };
}
