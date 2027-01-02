import { DestroyRef, Injectable, inject, Injector, signal } from "@angular/core";
import { type Counter } from "@opentelemetry/api";
import Keycloak from "keycloak-js";
import { SseClient } from "ngx-sse-client";
import { Subscription, timer } from "rxjs";

import { EntityViewCache } from "aurelius-atlas-data-access";
import { AURELIUS_METER } from "aurelius-atlas-observability";

import { NO_TENANCY, TENANCY, tenantOf } from "../tenancy";
import { APP_CONFIG } from "../tokens";

export interface EntityChangeEvent {
    readonly tenant: string;
    readonly guids: readonly string[];
    readonly operation: string;
}

const INITIAL_BACKOFF_MS = 1_000;
const MAX_BACKOFF_MS = 30_000;

const STREAM_CONNECTIONS = "aurelius_atlas.events.stream_connections";
const RECEIVED_EVENTS = "aurelius_atlas.events.received_events";
const RECONNECTS = "aurelius_atlas.events.reconnects";
const MALFORMED_EVENTS = "aurelius_atlas.events.malformed_events";
const RESYNCHRONIZATIONS = "aurelius_atlas.events.resynchronizations";

function isEntityChangeEvent(value: unknown): value is EntityChangeEvent {
    if (typeof value !== "object" || value === null) {
        return false;
    }
    const event = value as Partial<EntityChangeEvent>;

    return (
        typeof event.tenant === "string" &&
        Array.isArray(event.guids) &&
        event.guids.every((guid) => typeof guid === "string") &&
        typeof event.operation === "string"
    );
}

/** The authenticated tenant's entity-change stream (RT-07, RT-08). */
@Injectable({ providedIn: "root" })
export class RealtimeService {
    private readonly injector = inject(Injector);
    private readonly destroyRef = inject(DestroyRef);
    private readonly meter = inject(AURELIUS_METER, { optional: true });
    private readonly connections = this.createCounter(STREAM_CONNECTIONS);
    private readonly received = this.createCounter(RECEIVED_EVENTS);
    private readonly reconnects = this.createCounter(RECONNECTS);
    private readonly malformed = this.createCounter(MALFORMED_EVENTS);
    private readonly resynchronizations = this.createCounter(RESYNCHRONIZATIONS);
    private readonly drafts = signal<readonly { guid: () => string; dirty: () => boolean }[]>([]);
    private subscription: Subscription | null = null;
    private reconnect: Subscription | null = null;
    private generation = 0;
    private failures = 0;
    private started = false;
    private tenant: string | undefined;

    readonly event = signal<EntityChangeEvent | null>(null);
    readonly revision = signal(0);
    readonly resyncRevision = signal(0);

    constructor() {
        this.destroyRef.onDestroy(() => this.close());
    }

    start(): void {
        const keycloak = this.injector.get(Keycloak, null);
        if (this.started || keycloak === null || !keycloak.authenticated) {
            return;
        }
        this.started = true;
        const tenancy = this.injector.get(TENANCY, NO_TENANCY);
        this.tenant = tenancy.enabled ? tenantOf(keycloak.tokenParsed) : undefined;
        this.open(true);
    }

    close(): void {
        this.generation++;
        this.failures = 0;
        this.started = false;
        this.tenant = undefined;
        this.subscription?.unsubscribe();
        this.reconnect?.unsubscribe();
        this.subscription = null;
        this.reconnect = null;
        this.event.set(null);
        this.drafts.set([]);
    }

    clear(): void {
        this.close();
    }

    protect(guid: string | (() => string), dirty: () => boolean): () => void {
        const draft = { guid: typeof guid === "string" ? () => guid : guid, dirty };
        this.drafts.update((drafts) => [...drafts, draft]);

        return () => this.drafts.update((drafts) => drafts.filter((entry) => entry !== draft));
    }

    isProtected(guid: string): boolean {
        return this.drafts().some((draft) => draft.guid() === guid && draft.dirty());
    }

    private open(initial: boolean): void {
        const keycloak = this.injector.get(Keycloak, null);
        const config = this.injector.get(APP_CONFIG, null);
        if (keycloak === null || config === null || !keycloak.authenticated) {
            return;
        }
        const generation = ++this.generation;
        const url = `${config.apiBaseUrl.replace(/\/$/, "")}/aurelius/v1/events`;
        if (!initial) {
            this.resyncRevision.update((revision) => revision + 1);
            this.count(this.resynchronizations);
        }
        this.subscription?.unsubscribe();
        const stream = this.injector.get(SseClient).stream(url, { keepAlive: false, responseType: "event" });
        this.count(this.connections);
        this.subscription = stream.subscribe({
            next: (event) => {
                if (generation !== this.generation) {
                    return;
                }
                if (event.type === "error") {
                    const error = (event as ErrorEvent).error as { status?: number } | null;
                    const status = error?.status;
                    if (status === 401 || status === 403) {
                        this.close();

                        return;
                    }
                    this.scheduleReconnect(generation);

                    return;
                }
                this.failures = 0;
                const message = event as MessageEvent<string>;
                if (
                    typeof message.data !== "string" ||
                    message.data.trim() === "" ||
                    message.data.trimStart().startsWith(":")
                ) {
                    // Empty payloads and SSE comments are heartbeats, not invalidations.
                    return;
                }
                let parsed: unknown;
                try {
                    parsed = JSON.parse(message.data);
                } catch {
                    this.count(this.malformed);
                    return;
                }
                if (!isEntityChangeEvent(parsed)) {
                    this.count(this.malformed);
                    return;
                }
                this.count(this.received);
                if (parsed.tenant !== (this.tenant ?? "default")) {
                    return;
                }
                this.receive(parsed);
            },
            error: () => this.scheduleReconnect(generation),
            complete: () => this.scheduleReconnect(generation),
        });
    }

    private receive(event: EntityChangeEvent): void {
        const cache = this.injector.get(EntityViewCache, null);
        for (const guid of event.guids) {
            cache?.evict(guid);
        }
        this.event.set(event);
        this.revision.update((revision) => revision + 1);
    }

    private createCounter(name: string): Counter | null {
        if (this.meter === null) {
            return null;
        }
        try {
            return this.meter.createCounter(name);
        } catch {
            return null;
        }
    }

    private count(counter: Counter | null): void {
        try {
            counter?.add(1);
        } catch {
            // Telemetry is observational; never interrupt event delivery.
        }
    }

    private scheduleReconnect(generation: number): void {
        if (generation !== this.generation || this.reconnect !== null || !this.started) {
            return;
        }
        const delay = Math.min(INITIAL_BACKOFF_MS * 2 ** this.failures++, MAX_BACKOFF_MS);
        this.reconnect = timer(delay).subscribe(() => {
            this.reconnect = null;
            if (generation === this.generation && this.started) {
                this.count(this.reconnects);
                this.open(false);
            }
        });
    }
}
