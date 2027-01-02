import { HttpTestingController } from "@angular/common/http/testing";
import { TestBed } from "@angular/core/testing";
import Keycloak from "keycloak-js";
import { SseClient } from "ngx-sse-client";
import { Subject } from "rxjs";

import { RealtimeService } from "../../realtime/realtime.service";
import { APP_CONFIG } from "../../tokens";
import { VIEW_URL } from "../../../testing/api";
import { fakeAppConfig } from "../../../testing/config";
import { provideScreenTest } from "../../../testing/providers";
import { ends, view } from "../../../testing/view-fixtures";
import { DetailsStore } from "./details.store";

function setup() {
    const events = new Subject<Event>();
    const stream = vi.fn().mockReturnValue(events);
    TestBed.configureTestingModule({
        providers: [
            ...provideScreenTest(),
            { provide: APP_CONFIG, useValue: fakeAppConfig() },
            { provide: Keycloak, useValue: { authenticated: true, tokenParsed: {} } },
            { provide: SseClient, useValue: { stream } },
            DetailsStore,
        ],
    });
    const realtime = TestBed.inject(RealtimeService);
    const store = TestBed.inject(DetailsStore);
    return { store, realtime, events, httpMock: TestBed.inject(HttpTestingController) };
}

function emit(realtime: RealtimeService, events: Subject<Event>, guids: string[]) {
    realtime.start();
    events.next(
        new MessageEvent("message", {
            data: JSON.stringify({ tenant: "default", guids, operation: "update" }),
        }),
    );
    TestBed.tick();
}

afterEach(() => TestBed.resetTestingModule());

describe("DetailsStore realtime invalidation (RT-08, RT-09)", () => {
    beforeEach(() => vi.useFakeTimers());
    afterEach(() => {
        vi.useRealTimers();
        TestBed.resetTestingModule();
    });

    it("RT-08: reloads a visible entity after its GUID is invalidated", () => {
        const { store, realtime, events, httpMock } = setup();
        store.guid.set("g-1");
        TestBed.tick();
        httpMock.expectOne(`${VIEW_URL}g-1`).flush(view({ guid: "g-1" }));

        emit(realtime, events, ["g-1"]);

        const reload = httpMock.expectOne(`${VIEW_URL}g-1`);
        reload.flush(view({ guid: "g-1", displayText: "updated" }));
        expect(store.entity()?.displayText).toBe("updated");
    });

    it("RCI-04: reloads the parent when one of its relationship ends changes", () => {
        const { store, realtime, events, httpMock } = setup();
        store.guid.set("parent");
        TestBed.tick();
        httpMock.expectOne(`${VIEW_URL}parent`).flush(
            view({
                guid: "parent",
                sections: [ends("attributes", [{ guid: "child", name: "Child", status: "ACTIVE" }])],
            }),
        );

        emit(realtime, events, ["child"]);

        const reload = httpMock.expectOne(`${VIEW_URL}parent`);
        reload.flush(view({ guid: "parent", sections: [ends("attributes", [])] }));
        expect(store.entity()?.sections).toEqual([{ attribute: "attributes", entities: [] }]);
    });

    it("RT-08: resynchronizes the visible entity after a reconnect", () => {
        const { store, realtime, events, httpMock } = setup();
        store.guid.set("g-1");
        TestBed.tick();
        httpMock.expectOne(`${VIEW_URL}g-1`).flush(view({ guid: "g-1" }));

        realtime.start();
        events.error(new Error("dropped"));
        vi.advanceTimersByTime(1_000);
        TestBed.tick();

        expect(store.entity()?.guid).toBe("g-1");
        httpMock.expectOne(`${VIEW_URL}g-1`).flush(view({ guid: "g-1" }));
    });

    it("RT-09: does not reload an entity while its editor draft is protected", () => {
        const { store, realtime, events, httpMock } = setup();
        store.guid.set("g-1");
        TestBed.tick();
        httpMock.expectOne(`${VIEW_URL}g-1`).flush(view({ guid: "g-1" }));

        const release = realtime.protect("g-1", () => true);
        emit(realtime, events, ["g-1"]);

        httpMock.expectNone(`${VIEW_URL}g-1`);

        release();
        emit(realtime, events, ["g-1"]);
        httpMock.expectOne(`${VIEW_URL}g-1`).flush(view({ guid: "g-1" }));
    });

    it("RT-09: ignores an event for another entity", () => {
        const { store, realtime, events, httpMock } = setup();
        store.guid.set("g-1");
        TestBed.tick();
        httpMock.expectOne(`${VIEW_URL}g-1`).flush(view({ guid: "g-1" }));

        emit(realtime, events, ["other"]);

        httpMock.expectNone(`${VIEW_URL}g-1`);
    });
});
