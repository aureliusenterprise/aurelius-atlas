import { HttpErrorResponse } from "@angular/common/http";
import {
    Injectable,
    computed,
    effect,
    inject,
    linkedSignal,
    resource,
    signal,
    untracked,
    type ResourceSnapshot,
    type ResourceStreamItem,
} from "@angular/core";
import { type EntityView, ViewEntityService } from "aurelius-atlas-data-access";

import { type AlertNotice } from "../shared/alert-on-failure";
import { RealtimeService } from "../../realtime/realtime.service";

interface DetailsRequest {
    guid: string;
    reload: number;
}

/**
 * The details screen's read store (DET-08, DET-13, DD-318, VDR-01): the
 * route's `:guid` drives an Angular resource through the view family's door
 * (ADR 064). The resource owns request cancellation and stale-response
 * handling; the linked projection retains the shown view while a new guid is
 * loading and clears it when the current read fails (DET-12, DET-13).
 *
 * {@link ViewEntityService} remains the only HTTP and cache door. A failed
 * read exposes the legacy retrieve failure to the screen's relay (DD-871),
 * except for a 404, which is the DET-02 empty state (VDR-08).
 */
@Injectable()
export class DetailsStore {
    private readonly views = inject(ViewEntityService);

    private readonly realtime = inject(RealtimeService, { optional: true });

    /** A new request for the same guid, including a save re-read. */
    private readonly reloads = signal(0);

    /** The request whose answer the resource is still waiting for. */
    private readonly pending = signal<DetailsRequest | null>(null);

    /** The error already shown by the screen's relay (DD-871). */
    private readonly handledError = signal<Error | undefined>(undefined);

    /** The route-driven entity read (DET-08). A streaming loader keeps the
     * cached door's synchronous answer synchronous; the resource still owns
     * request cancellation and the current entity and error. */
    private readonly read = resource<EntityView | undefined, DetailsRequest | undefined>({
        params: () => {
            const guid = this.guid();
            return guid === "" ? undefined : { guid, reload: this.reloads() };
        },
        stream: ({ params, abortSignal }) => {
            const stream = signal<ResourceStreamItem<EntityView | undefined>>({ value: undefined });
            this.pending.set(params);
            let settled = false;
            const subscription = this.views.view(params.guid).subscribe({
                next: (value) => {
                    if (abortSignal.aborted) return;
                    settled = true;
                    stream.set({ value });
                    if (this.pending() === params) this.pending.set(null);
                },
                error: (error: unknown) => {
                    if (abortSignal.aborted) return;
                    settled = true;
                    stream.set({ error: error instanceof Error ? error : new Error(String(error), { cause: error }) });
                    if (this.pending() === params) this.pending.set(null);
                },
                complete: () => {
                    if (settled || abortSignal.aborted) return;
                    settled = true;
                    stream.set({ error: new Error("The entity read completed without an answer") });
                    if (this.pending() === params) this.pending.set(null);
                },
            });
            abortSignal.addEventListener(
                "abort",
                () => {
                    subscription.unsubscribe();
                    if (this.pending() === params) this.pending.set(null);
                },
                { once: true },
            );
            return stream;
        },
    });

    /** The last successfully shown entity, retained during background refreshes. */
    private readonly retained = signal<EntityView | null>(null);

    /** The route's entity address (DET-07), set by the screen's input. */
    readonly guid = signal("");

    /** Whether the current resource read is in flight (DET-13). A guid change
     * retains the current view rather than showing a new loading line (DET-12). */
    readonly loading = computed(() => {
        const entity = this.entity();
        if (entity !== null && entity.guid !== this.guid()) {
            return false;
        }
        return this.read.isLoading() || this.pending() !== null;
    });

    /** The view the current read answered, or null (DET-09). A guid change
     * keeps the previous view until the new read answers (DET-12). */
    readonly entity = linkedSignal<ResourceSnapshot<EntityView | undefined>, EntityView | null>({
        source: () => this.read.snapshot(),
        computation: (snapshot, previous) => {
            if (snapshot.status === "error") {
                return previous?.value?.guid === this.guid() ? previous.value : null;
            }
            return snapshot.value ?? previous?.value ?? this.retained();
        },
    });

    /** The current failed read awaiting the screen's relay (DD-871). */
    readonly failures = computed<readonly AlertNotice[]>(() => {
        const error = this.read.error();
        if (error === undefined || error === this.handledError() || isNotFound(error)) {
            return [];
        }
        return [
            {
                severity: "error",
                message: $localize`:@@search.services.entityDetails.retrieve:Retrieving the entity details`,
            },
        ];
    });

    constructor() {
        const realtime = this.realtime;
        if (realtime !== null) {
            let seenRevision = realtime.revision();
            let seenResyncRevision = realtime.resyncRevision();
            effect(() => {
                const revision = realtime.revision();
                if (revision === seenRevision) {
                    return;
                }
                seenRevision = revision;
                untracked(() => {
                    const guid = this.guid();
                    const event = realtime.event();
                    if (guid === "" || event === null || realtime.isProtected(guid)) {
                        return;
                    }
                    const related = (this.entity()?.sections ?? []).some((section) =>
                        (section.entities ?? []).some((entity) => event.guids.includes(entity.guid)),
                    );
                    if (event.guids.includes(guid) || related) {
                        this.reload(guid);
                    }
                });
            });
            effect(() => {
                const revision = realtime.resyncRevision();
                if (revision === seenResyncRevision) {
                    return;
                }
                seenResyncRevision = revision;
                untracked(() => {
                    const guid = this.guid();
                    if (guid !== "" && !realtime.isProtected(guid)) {
                        this.reload(guid);
                    }
                });
            });
        }
    }

    /** Mark the current resource failure shown ({@link alertOnFailure}, DD-871). */
    handled(): void {
        this.handledError.set(this.read.error());
    }

    /**
     * Re-read the route's guid after the editor saves it (VDR-07, DD-327):
     * evict the cached view before the resource asks the door again. The
     * reload counter also re-asks while an earlier read is still in flight.
     * @param guid the entity the editor saved
     */
    reload(guid: string): void {
        this.views.evict(guid);
        this.retained.set(this.guid() === guid ? this.entity() : null);
        if (guid === this.guid()) {
            this.reloads.update((reload) => reload + 1);
        }
    }
}

/**
 * Whether a failed read is the server's 404 (an unknown guid): the
 * screen's empty state answers it, the drawer does not (ALR-05's 4xx
 * rule, DET-13).
 * @param error the failed call's error
 * @returns whether the answer was 404
 */
function isNotFound(error: unknown): boolean {
    if (error instanceof HttpErrorResponse) {
        return error.status === 404;
    }
    if (error instanceof Error && error.cause instanceof HttpErrorResponse) {
        return error.cause.status === 404;
    }
    return false;
}
