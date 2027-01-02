import { provideHttpClient } from "@angular/common/http";
import { provideHttpClientTesting } from "@angular/common/http/testing";
import { TestBed } from "@angular/core/testing";
import { type Counter, type Meter } from "@opentelemetry/api";
import { AURELIUS_METER } from "aurelius-atlas-observability";
import Keycloak from "keycloak-js";
import { SseClient } from "ngx-sse-client";
import { EntityViewCache } from "aurelius-atlas-data-access";
import { Subject } from "rxjs";

import { APP_CONFIG } from "../tokens";
import { fakeAppConfig } from "../../testing/config";
import { RealtimeService } from "./realtime.service";

const EVENTS_URL = "/api/aurelius/v1/events";
const METRICS = {
    STREAM_CONNECTIONS: "aurelius_atlas.events.stream_connections",
    RECEIVED_EVENTS: "aurelius_atlas.events.received_events",
    RECONNECTS: "aurelius_atlas.events.reconnects",
    MALFORMED_EVENTS: "aurelius_atlas.events.malformed_events",
    RESYNCHRONIZATIONS: "aurelius_atlas.events.resynchronizations",
} as const;

function createMeterDouble() {
    const counters = new Map<string, Counter>();
    const meter: Meter = {
        createCounter: vi.fn((name: string) => {
            const counter = { add: vi.fn() };
            counters.set(name, counter);
            return counter;
        }),
        createGauge: vi.fn(),
        createHistogram: vi.fn(),
        createUpDownCounter: vi.fn(),
        createObservableGauge: vi.fn(),
        createObservableCounter: vi.fn(),
        createObservableUpDownCounter: vi.fn(),
        addBatchObservableCallback: vi.fn(),
        removeBatchObservableCallback: vi.fn(),
    };

    return { meter, counters };
}

function setup(tokenParsed: Record<string, unknown> = {}, meter?: Meter) {
    const events = new Subject<Event>();
    const streams: Subject<Event>[] = [events];
    let opened = 0;
    const stream = vi.fn().mockImplementation(() => {
        opened++;
        if (opened === 1) {
            return events;
        }
        const connection = new Subject<Event>();
        streams.push(connection);
        return connection;
    });
    TestBed.configureTestingModule({
        providers: [
            provideHttpClient(),
            provideHttpClientTesting(),
            { provide: APP_CONFIG, useValue: fakeAppConfig() },
            { provide: Keycloak, useValue: { authenticated: true, tokenParsed } },
            { provide: SseClient, useValue: { stream } },
            ...(meter === undefined ? [] : [{ provide: AURELIUS_METER, useValue: meter }]),
        ],
    });

    return { service: TestBed.inject(RealtimeService), events, streams, stream };
}

function increments(counters: Map<string, Counter>, name: string): number {
    const counter = counters.get(name);
    return counter === undefined ? 0 : (counter.add as ReturnType<typeof vi.fn>).mock.calls.length;
}

describe("RealtimeService (RT-07, RT-08, RT-09, EVT-03, EVT-06)", () => {
    beforeEach(() => vi.useFakeTimers());
    afterEach(() => {
        vi.useRealTimers();
        TestBed.resetTestingModule();
    });

    it("RT-07: opens the event URL and closes on sign-out", () => {
        const { service, stream } = setup();
        service.start();

        expect(stream).toHaveBeenCalledWith(EVENTS_URL, { keepAlive: false, responseType: "event" });
        service.close();
        expect(stream).toHaveBeenCalledTimes(1);
    });

    it("RT-07, RT-08: reconnects with backoff and resynchronizes", () => {
        const { service, events, stream } = setup();
        service.start();
        events.error(new Error("dropped"));

        vi.advanceTimersByTime(999);
        expect(stream).toHaveBeenCalledTimes(1);
        vi.advanceTimersByTime(1);
        expect(stream).toHaveBeenCalledTimes(2);
        expect(service.event()).toBeNull();
        expect(service.revision()).toBe(0);
        expect(service.resyncRevision()).toBe(1);
    });

    it("RT-07: closes the stream on a 401 or 403 SSE error, but reconnects on other statuses", () => {
        const unauthorized = setup();
        unauthorized.service.start();
        unauthorized.events.next(
            new ErrorEvent("error", {
                error: { status: 401, statusText: "Unauthorized" },
            }),
        );
        expect(unauthorized.service.event()).toBeNull();
        vi.advanceTimersByTime(1_000);
        expect(unauthorized.stream).toHaveBeenCalledTimes(1);

        TestBed.resetTestingModule();
        const forbidden = setup();
        forbidden.service.start();
        forbidden.events.next(
            new ErrorEvent("error", {
                error: { status: 403, statusText: "Forbidden" },
            }),
        );
        vi.advanceTimersByTime(1_000);
        expect(forbidden.stream).toHaveBeenCalledTimes(1);

        TestBed.resetTestingModule();
        const retryable = setup();
        retryable.service.start();
        retryable.events.next(
            new ErrorEvent("error", {
                error: { status: 503, statusText: "Service Unavailable" },
            }),
        );
        vi.advanceTimersByTime(1_000);
        expect(retryable.stream).toHaveBeenCalledTimes(2);
    });

    it("RT-07: accepts only the signed-in tenant's events", () => {
        const { service, events } = setup({ organization: { acme: {} } });
        service.start();

        events.next(
            new MessageEvent("message", {
                data: JSON.stringify({ tenant: "globex", guids: ["g-1"], operation: "update" }),
            }),
        );
        expect(service.event()).toBeNull();
    });

    it("RT-07, RT-09: clears the stream and draft protection on sign-out", () => {
        const { service, stream } = setup();
        const release = service.protect("g-1", () => true);
        service.start();

        service.clear();

        expect(stream).toHaveBeenCalledTimes(1);
        expect(service.isProtected("g-1")).toBe(false);
        release();
    });

    it("RT-08, RT-09: parses an event and evicts its cached GUIDs", () => {
        const { service, events } = setup();
        const evict = vi.spyOn(TestBed.inject(EntityViewCache), "evict");
        service.start();

        events.next(
            new MessageEvent("message", {
                data: JSON.stringify({ tenant: "default", guids: ["g-1"], operation: "update" }),
            }),
        );

        expect(evict).toHaveBeenCalledWith("g-1");
        expect(service.event()?.guids).toEqual(["g-1"]);
    });

    it("RT-09: protects an open dirty draft", () => {
        const { service } = setup();
        let dirty = true;
        service.protect("g-1", () => dirty);

        expect(service.isProtected("g-1")).toBe(true);
        dirty = false;
        expect(service.isProtected("g-1")).toBe(false);
    });

    it("EVT-03: counts connections, valid events, reconnects, malformed events and resynchronizations", () => {
        const { meter, counters } = createMeterDouble();
        const { service, events, streams } = setup({}, meter);
        service.start();

        expect(increments(counters, METRICS.STREAM_CONNECTIONS)).toBe(1);

        events.next(
            new MessageEvent("message", {
                data: JSON.stringify({ tenant: "default", guids: ["g-1"], operation: "update" }),
            }),
        );
        events.next(new MessageEvent("message", { data: "not json" }));
        events.next(
            new MessageEvent("message", {
                data: JSON.stringify({ tenant: "default", guids: "not-an-array", operation: "update" }),
            }),
        );
        events.next(new MessageEvent("message", { data: ": heartbeat" }));
        events.next(new MessageEvent("message", { data: "" }));
        events.next(
            new MessageEvent("message", {
                data: JSON.stringify({ tenant: "globex", guids: ["g-2"], operation: "update" }),
            }),
        );

        expect(increments(counters, METRICS.RECEIVED_EVENTS)).toBe(2);
        expect(increments(counters, METRICS.MALFORMED_EVENTS)).toBe(2);
        expect(service.event()?.guids).toEqual(["g-1"]);

        streams[0].error(new Error("dropped"));
        vi.advanceTimersByTime(1_000);

        expect(increments(counters, METRICS.RECONNECTS)).toBe(1);
        expect(increments(counters, METRICS.STREAM_CONNECTIONS)).toBe(2);
        expect(increments(counters, METRICS.RESYNCHRONIZATIONS)).toBe(1);
        expect(service.event()?.guids).toEqual(["g-1"]);
        expect(service.revision()).toBe(1);
        expect(service.resyncRevision()).toBe(1);
    });

    it("EVT-03: telemetry-off leaves delivery and teardown unchanged", () => {
        const { service, events, stream } = setup();
        service.start();
        events.next(
            new MessageEvent("message", {
                data: JSON.stringify({ tenant: "default", guids: ["g-1"], operation: "update" }),
            }),
        );
        expect(service.event()?.guids).toEqual(["g-1"]);
        events.error(new Error("dropped"));
        vi.advanceTimersByTime(1_000);

        expect(stream).toHaveBeenCalledTimes(2);
        service.close();
        vi.advanceTimersByTime(30_000);
        expect(stream).toHaveBeenCalledTimes(2);
    });

    it("EVT-06: telemetry failures do not change delivery or reconnection", () => {
        const meter = {
            createCounter: vi.fn(() => {
                throw new Error("meter unavailable");
            }),
        } as unknown as Meter;
        const { service, events, stream } = setup({}, meter);
        service.start();

        expect(() =>
            events.next(
                new MessageEvent("message", {
                    data: JSON.stringify({ tenant: "default", guids: ["g-1"], operation: "update" }),
                }),
            ),
        ).not.toThrow();
        expect(service.event()?.guids).toEqual(["g-1"]);
        events.error(new Error("dropped"));
        vi.advanceTimersByTime(1_000);

        expect(stream).toHaveBeenCalledTimes(2);
    });

    it("EVT-06: failing counters do not change delivery or reconnection", () => {
        const counter = {
            add: vi.fn(() => {
                throw new Error("metric unavailable");
            }),
        };
        const meter = { createCounter: vi.fn(() => counter) } as unknown as Meter;
        const { service, events, stream } = setup({}, meter);
        service.start();

        expect(() =>
            events.next(
                new MessageEvent("message", {
                    data: JSON.stringify({ tenant: "default", guids: ["g-1"], operation: "update" }),
                }),
            ),
        ).not.toThrow();
        expect(service.event()?.guids).toEqual(["g-1"]);
        events.error(new Error("dropped"));
        vi.advanceTimersByTime(1_000);

        expect(stream).toHaveBeenCalledTimes(2);
    });

    it("EVT-03: does not label events with entity or tenant values", () => {
        const { meter, counters } = createMeterDouble();
        const { service, events, streams } = setup({}, meter);
        service.start();
        streams[0].next(
            new MessageEvent("message", {
                data: JSON.stringify({ tenant: "default", guids: ["private-guid"], operation: "update" }),
            }),
        );

        expect(increments(counters, METRICS.STREAM_CONNECTIONS)).toBe(1);
        expect(increments(counters, METRICS.RECEIVED_EVENTS)).toBe(1);
        for (const counter of counters.values()) {
            for (const call of (counter.add as ReturnType<typeof vi.fn>).mock.calls) {
                expect(call).toEqual([1]);
            }
        }
        expect(service.event()?.guids).toEqual(["private-guid"]);
    });
});
