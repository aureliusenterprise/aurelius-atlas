import { provideHttpClient } from "@angular/common/http";
import { HttpTestingController, provideHttpClientTesting } from "@angular/common/http/testing";
import { Component, effect, inject, input, signal } from "@angular/core";
import { ComponentFixture, TestBed } from "@angular/core/testing";
import { Router } from "@angular/router";
import Keycloak from "keycloak-js";
import { describe, expect, it } from "vitest";

import fixture from "../../../tests/fixtures/lineage-graph.extract.json";
import { VersionService } from "../shell/version.service";
import { APP_CONFIG } from "../tokens";

import { LineageModel } from "./lineage-model.component";
import { LineageModelState } from "./lineage.store";
import { LineageReadState } from "./lineage-read.store";

/**
 * The Lineage Model box (LDG-09/LDG-10, DD-392): the three states of the
 * LDG-01 call — pending, empty, diagram — and the failure state's single
 * fallback to the empty message. The diagram itself is the viewer's own
 * spec; here the box only hands it the parsed model and the page's guid.
 * The answer body is the vendored 8.2 chain fixture (DD-391), the same
 * bytes the aux route answers in the 8.2 scenarios.
 *
 * 22.4 moved the trigger (LGY-01, DD-921): the box no longer starts the
 * read, the page does. Most tests therefore mount the box inside a small
 * host that provides the page's read store and loads the guid the way the
 * details screen's effect does — the host stands in for the screen, and the
 * box's own spec still pins only what the box renders.
 */
/**
 * The LDG-01 call: the aux route's root with the always-sent query (the
 * client's own spec pins the full parameter set; here the guid identifies
 * the request).
 */
const lineageCall = (guid: string) => (req: { url: string; params: { get(key: string): string | null } }) =>
    req.url === "/lineage-model/" && req.params.get("guid") === guid;

/** The 8.2 chain's answer for the fixture graph: `{ model, metadata }`. */
const MODEL_ANSWER = { model: fixture.model, metadata: [] };

/** The shared harness providers (the viewer's save flow reads these). */
const HARNESS_PROVIDERS = [
    provideHttpClient(),
    provideHttpClientTesting(),
    LineageReadState,
    { provide: Keycloak, useValue: { tokenParsed: {} } },
    { provide: APP_CONFIG, useValue: { appName: "Aurelius Atlas" } },
    // The viewer's save flow reads the version (VER-01, DD-725): the
    // read is the service's own spec, not this box's.
    { provide: VersionService, useValue: { version: signal("0.0.0") } },
];

/**
 * The stand-in page (22.4, DD-921): provides the read store the way the
 * details screen does, carries the box, and starts the read on its guid —
 * the screen's effect, in miniature. Its lifecycle is what the store's
 * teardown binds to (DD-924).
 */
@Component({
    imports: [LineageModel],
    template: `<aurelius-atlas-webapp-lineage-model [guid]="guid()" />`,
})
class PageHost {
    readonly guid = input.required<string>();

    readonly read = inject(LineageReadState);

    constructor() {
        effect(() => {
            const guid = this.guid();
            if (guid !== "") {
                this.read.load(guid);
            }
        });
    }
}

function setup(guid = "ds-1"): {
    fixture: ComponentFixture<PageHost>;
    compiled: HTMLElement;
    httpMock: HttpTestingController;
} {
    TestBed.configureTestingModule({
        imports: [PageHost],
        // DD-921: the read store is the page's; this host is the page.
        providers: HARNESS_PROVIDERS,
    });
    const fixture = TestBed.createComponent(PageHost);
    fixture.componentRef.setInput("guid", guid);
    fixture.detectChanges(); // the host's effect fires the LDG-01 call
    return { fixture, compiled: fixture.nativeElement as HTMLElement, httpMock: TestBed.inject(HttpTestingController) };
}

describe("LineageModel box (LDG-09/LDG-10, DD-392)", () => {
    it("LDG-10: the box waits with the loading message while the page's call is in flight", () => {
        const { compiled, httpMock } = setup("ds-1");

        // LDG-01's call: the aux route's root with the guid (the client's
        // own spec pins the full parameter set).
        const request = httpMock.expectOne(lineageCall("ds-1"));
        expect(request.request.method).toBe("GET");

        expect(compiled.querySelector(".aurelius-lineage-loading")).toBeTruthy();
        expect(compiled.querySelector(".aurelius-lineage-empty")).toBeNull();
        expect(compiled.querySelector("aurelius-atlas-webapp-lineage-viewer")).toBeNull();

        request.flush(null, { status: 204, statusText: "No Content" });
    });

    it("LDG-10: the 204 (no lineage) shows the empty message", () => {
        const { fixture, compiled, httpMock } = setup();

        httpMock.expectOne(lineageCall("ds-1")).flush(null, { status: 204, statusText: "No Content" });
        fixture.detectChanges();

        expect(compiled.querySelector(".aurelius-lineage-empty")).toBeTruthy();
        expect(compiled.querySelector(".aurelius-lineage-loading")).toBeNull();
        expect(compiled.querySelector("aurelius-atlas-webapp-lineage-viewer")).toBeNull();
    });

    it("LDG-10, DD-392: a failed call shows the empty message too", () => {
        const { fixture, compiled, httpMock } = setup();

        // The box's single fallback (the legacy's catch): the 502 reads like
        // the 204; the drawer carries the failure (the widened 7.19 chain).
        httpMock.expectOne(lineageCall("ds-1")).flush({}, { status: 502, statusText: "Bad Gateway" });
        fixture.detectChanges();

        expect(compiled.querySelector(".aurelius-lineage-empty")).toBeTruthy();
        expect(compiled.querySelector(".aurelius-lineage-loading")).toBeNull();
    });

    it("LDG-11: a model that fails to parse reads as the empty state", () => {
        const { fixture, compiled, httpMock } = setup();

        // A producer that broke DV-68's contract: the reader throws (LDG-11)
        // and the box rests at the same message (DD-392's posture).
        httpMock.expectOne(lineageCall("ds-1")).flush({ model: '{"not_ar3": true}', metadata: [] });
        fixture.detectChanges();

        expect(compiled.querySelector(".aurelius-lineage-empty")).toBeTruthy();
        expect(compiled.querySelector("aurelius-atlas-webapp-lineage-viewer")).toBeNull();
    });

    it("LDG-09: a model draws the viewer under the drawn view's name", () => {
        const { fixture, compiled, httpMock } = setup("00000000-0000-4000-8000-000000000001");

        httpMock.expectOne(lineageCall("00000000-0000-4000-8000-000000000001")).flush(MODEL_ANSWER);
        fixture.detectChanges();
        fixture.detectChanges(); // the viewer's zoom effect

        // LDG-09's header: the drawn view's own name — the server's rule
        // names the view "Lineage" (the model's data, not a catalogue key).
        expect(compiled.querySelector(".aurelius-lineage-title")?.textContent?.trim()).toBe("Lineage");

        // The viewer draws the fixture's three nodes.
        expect(compiled.querySelectorAll("aurelius-atlas-webapp-lineage-viewer g.node")).toHaveLength(3);

        // LDG-18 through the box: the page's guid rides the viewer's input,
        // and the opened entity's node carries the highlight.
        const highlighted = compiled.querySelectorAll("g.node.is-highlighted");
        expect(highlighted).toHaveLength(1);
        expect(highlighted[0].classList.contains("dataset")).toBe(true);

        expect(compiled.querySelector(".aurelius-lineage-empty")).toBeNull();
    });

    it("LDG-27/DD-415: the header's Browse routes the quickview open", () => {
        const { fixture, compiled, httpMock } = setup("00000000-0000-4000-8000-000000000001");

        httpMock.expectOne(lineageCall("00000000-0000-4000-8000-000000000001")).flush(MODEL_ANSWER);
        fixture.detectChanges();
        fixture.detectChanges();

        // The legacy's level-right: label plus search icon (LDG-27).
        const browse = compiled.querySelector<HTMLButtonElement>(".aurelius-lineage-browse");
        expect(browse?.textContent?.trim()).toBe("Browse the model");
        expect(browse?.querySelector("span.icon fa-icon")).toBeTruthy();

        // DD-415: the click reaches the quickview through the outlet route —
        // the panel is no longer the viewer's child, so the seam is the URL.
        const navigate = vi.spyOn(TestBed.inject(Router), "navigate");
        browse?.click();
        // DD-416: the overlay's route leaves the page's scroll where it is.
        expect(navigate).toHaveBeenCalledWith([{ outlets: { drawer: ["lineage", "browse"] } }], { scroll: "manual" });
    });

    it("LGY-01, DD-921: a mounted box alone starts no read", () => {
        // The trigger left the box (22.4): the page starts the read, so the
        // box's own mount cannot be a fetch. It renders pending (LDG-10) and
        // sends nothing until a page store loads a guid.
        TestBed.configureTestingModule({ imports: [LineageModel], providers: HARNESS_PROVIDERS });
        const fixture = TestBed.createComponent(LineageModel);
        fixture.componentRef.setInput("guid", "ds-1");
        fixture.detectChanges();

        expect((fixture.nativeElement as HTMLElement).querySelector(".aurelius-lineage-loading")).toBeTruthy();
        TestBed.inject(HttpTestingController).expectNone(() => true);
    });

    it("LGY-06, DD-922: the box, the store, and the root signals answer from one model", () => {
        // One fact, one signal: the store's model is the root signal the
        // quickview reads, so a drawn box and a drawer opened against it
        // cannot disagree (LGY-06).
        const guid = "00000000-0000-4000-8000-000000000001";
        const { fixture, compiled, httpMock } = setup(guid);
        const read = fixture.componentInstance.read;
        const shared = TestBed.inject(LineageModelState);

        httpMock.expectOne(lineageCall(guid)).flush(MODEL_ANSWER);
        fixture.detectChanges();

        expect(read.model()).toBe(shared.model());
        expect(read.loading()).toBe(false);
        expect(compiled.querySelector("aurelius-atlas-webapp-lineage-viewer")).toBeTruthy();
    });
});
