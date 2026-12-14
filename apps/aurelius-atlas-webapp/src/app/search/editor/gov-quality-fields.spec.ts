/**
 * The governance rule form (EDT-41..EDT-45): the vocabulary-driven branch of
 * the editor drawer for `m4i_gov_data_quality`. The specs ride the dataset
 * quality form's idiom (quality-fields.spec.ts) — the real http client through
 * HttpTestingController — over a test host that drives the component's inputs
 * and reads its `valid()` / `ruleAttributes()` answers the Save uses. The
 * drawer's own wiring (the mode seam, the validate-before-save, and the two
 * shared fields on its general section, DD-1017) is specced at
 * `entity-editor.component.spec.ts` (EDT-41/EDT-44); the service and its gov
 * cache at the data-access lib (EDT-41).
 */
import { provideHttpClient } from "@angular/common/http";
import { HttpTestingController, provideHttpClientTesting } from "@angular/common/http/testing";
import { Component, viewChild } from "@angular/core";
import { ComponentFixture, TestBed } from "@angular/core/testing";

import type { AtlasEntity, QualityKinds } from "aurelius-atlas-data-access";

import { GOV_QUALITY_TYPE_NAME, GovQualityFields, storedGovCheckKind } from "./gov-quality-fields";

const GOV_KINDS_URL = "/api/aurelius/v1/quality/gov/kinds";

/** The served governance vocabulary (QRE-06's shape, GQ-01/GQ-02): a boolean
 * verdict over one attribute, the `anyOf` fallback list optional. Both kinds
 * measure COMPLETENESS (GQ-03). `MYSTERY_CHECK` stands for a kind the
 * catalogues do not name yet (EDT-43's fallback). */
const GOV_KINDS: QualityKinds = {
    kinds: [
        {
            name: "ATTRIBUTE_NOT_EMPTY",
            dimension: "COMPLETENESS",
            required: ["attribute"],
            optional: ["anyOf"],
            reason: "the attribute holds no value to show",
        },
        {
            name: "ATTRIBUTE_PRESENT",
            dimension: "COMPLETENESS",
            required: ["attribute"],
            optional: ["anyOf"],
            reason: "the record does not carry the attribute",
        },
        {
            name: "MYSTERY_CHECK",
            dimension: "VALIDITY",
            required: ["attribute"],
            optional: [],
            reason: "A kind newer than the catalogues.",
        },
    ],
    // A governance rule is a boolean verdict (GQ-01): no castable types, no
    // threshold bounds ride the answer — the fields are there for the shared
    // type but empty, and the form reads neither.
    castableTypes: [],
    thresholdMin: 0,
    thresholdMax: 1,
};

/** A test host: the child with its drawer-side inputs set (create mode). */
@Component({
    imports: [GovQualityFields],
    template: `
        <aurelius-atlas-webapp-gov-quality-fields
            [entity]="entity"
            mode="create"
            [loadingLabel]="loading"
            (edits)="edits = edits + 1"
        ></aurelius-atlas-webapp-gov-quality-fields>
    `,
})
class CreateHost {
    readonly child = viewChild.required(GovQualityFields);
    entity: AtlasEntity | null = {
        guid: "-7",
        typeName: GOV_QUALITY_TYPE_NAME,
        attributes: { qualifiedName: "gov_rule@cluster" },
    };
    readonly loading = "Retrieving the entity details";
    edits = 0;
}

/** The edit-mode host: an existing vocabulary rule seeds the form (EDT-45). */
@Component({
    imports: [GovQualityFields],
    template: `
        <aurelius-atlas-webapp-gov-quality-fields
            [entity]="entity"
            mode="edit"
            [loadingLabel]="loading"
        ></aurelius-atlas-webapp-gov-quality-fields>
    `,
})
class EditHost {
    readonly child = viewChild.required(GovQualityFields);
    entity: AtlasEntity = {
        guid: "g1",
        typeName: GOV_QUALITY_TYPE_NAME,
        attributes: {
            name: "email_present",
            qualifiedName: "email_present@cluster",
            id: 12,
            ruleDescription: "The e-mail must be carried.",
            dqcheckkind: "ATTRIBUTE_PRESENT",
            dqattribute: "email",
            dqanyOf: ["fallbackEmail"],
            compliantMessage: "The e-mail is there.",
            nonCompliantMessage: "The e-mail is missing.",
            active: true,
            // Foreign leftovers the store materialized (EWR-09) and a stale
            // expression's pair: EDT-41's rule draws neither.
            dqpattern: "leftover",
            expression: "length('email', 1)",
        },
    };
    readonly loading = "Retrieving the entity details";
}

/** Bring the child up and answer the gov kinds call (EDT-41's load on open). */
function arrive<T>(fixture: ComponentFixture<T>): HttpTestingController {
    const httpMock = TestBed.inject(HttpTestingController);
    fixture.detectChanges();
    const request = httpMock.match((req) => req.url === GOV_KINDS_URL)[0];
    request?.flush(GOV_KINDS);
    fixture.detectChanges();

    return httpMock;
}

/** Set a text input and fire its `input` event. */
function typeInto(fixture: ComponentFixture<unknown>, selector: string, value: string): void {
    const input = (fixture.nativeElement as HTMLElement).querySelector<HTMLInputElement>(selector)!;
    input.value = value;
    input.dispatchEvent(new Event("input"));
    fixture.detectChanges();
}

/** The kind Select's native control, and pick one row by its label. */
function pickOption(fixture: ComponentFixture<unknown>, selector: string, label: string): void {
    const compiled = fixture.nativeElement as HTMLElement;
    const select = compiled.querySelector<HTMLSelectElement>(`${selector} select`)!;
    const option = [...select.options].find((entry) => entry.textContent?.trim() === label)!;
    select.value = option.value;
    select.dispatchEvent(new Event("change"));
    fixture.detectChanges();
}

function textOf(fixture: ComponentFixture<unknown>, selector: string): string | null {
    const element = (fixture.nativeElement as HTMLElement).querySelector(selector);

    return element?.textContent?.replace(/\s+/g, " ").trim() ?? null;
}

describe("GovQualityFields (EDT-41, EDT-42, EDT-43, EDT-45)", () => {
    function setupCreate(): {
        fixture: ComponentFixture<CreateHost>;
        host: CreateHost;
    } {
        TestBed.configureTestingModule({
            imports: [CreateHost],
            providers: [provideHttpClient(), provideHttpClientTesting()],
        });
        const fixture = TestBed.createComponent(CreateHost);

        return { fixture, host: fixture.componentInstance };
    }

    it("loads the gov kinds on open and renders the kind Select over them (EDT-41)", () => {
        const { fixture } = setupCreate();
        const httpMock = TestBed.inject(HttpTestingController);
        fixture.detectChanges();

        // The loading line rides the drawer's text while the call is open.
        expect(textOf(fixture, ".aurelius-editor-loading")).toBe("Retrieving the entity details");
        httpMock.expectOne(GOV_KINDS_URL).flush(GOV_KINDS);
        fixture.detectChanges();

        // The kind Select orders its rows by the EDT-43 human label, not the
        // resource's order — the raw engine name never shows (an unmapped
        // kind sorts by its raw name). No shared fields render here (DD-1017).
        const kindOptions = [
            ...((fixture.nativeElement as HTMLElement).querySelectorAll<HTMLSelectElement>(
                ".aurelius-quality-kind select",
            )[0]?.options ?? []),
        ].map((option) => option.textContent?.trim());
        expect(kindOptions.slice(1)).toEqual(["Attribute not empty", "Attribute present", "MYSTERY_CHECK"]);
        expect((fixture.nativeElement as HTMLElement).querySelector("#editor-name")).toBeFalsy();
        expect((fixture.nativeElement as HTMLElement).querySelectorAll(".aurelius-quality-param").length).toBe(0);
    });

    it("says so and offers nothing when the gov kinds fail (EDT-41)", () => {
        const { fixture } = setupCreate();
        const httpMock = TestBed.inject(HttpTestingController);
        fixture.detectChanges();

        httpMock.expectOne(GOV_KINDS_URL).flush({}, { status: 500, statusText: "Server Error" });
        fixture.detectChanges();

        expect(textOf(fixture, ".aurelius-quality-kinds-failed")).toBe("The rule kinds could not be loaded.");
        expect((fixture.nativeElement as HTMLElement).querySelector(".aurelius-quality-kind")).toBeFalsy();
        expect(fixture.componentInstance.child().valid()).toBe(false);
    });

    it("draws the chosen kind's parameters only, required then optional (EDT-41)", () => {
        const { fixture } = setupCreate();
        arrive(fixture);

        pickOption(fixture, ".aurelius-quality-kind", "Attribute present");

        // ATTRIBUTE_PRESENT: attribute (required, text) then anyOf (optional,
        // chips) — the order the resource lists them (EDT-41).
        const fields = [
            ...(fixture.nativeElement as HTMLElement).querySelectorAll<HTMLElement>(".aurelius-quality-param"),
        ];
        expect(fields.map((field) => field.getAttribute("data-field"))).toEqual(["dqattribute", "dqanyOf"]);
        expect(fields[0]?.querySelector("input[type='text']")).toBeTruthy(); // text control
        expect(fields[1]?.querySelector(".aurelius-quality-chips-box")).toBeTruthy(); // chips control

        // The dimension line is the kind's own, read-only and localized
        // (EDT-41, EDT-43), and the description line sits above it (EDT-43).
        expect(textOf(fixture, ".aurelius-quality-dimension-value")).toBe("Completeness");
        expect(textOf(fixture, ".aurelius-quality-kind-description")).toBe("The record carries the attribute.");
    });

    it("the kind picker shows the human name and never the raw engine name (EDT-43)", () => {
        const { fixture } = setupCreate();
        arrive(fixture);

        const kindOptions = [
            ...((fixture.nativeElement as HTMLElement).querySelectorAll<HTMLSelectElement>(
                ".aurelius-quality-kind select",
            )[0]?.options ?? []),
        ].map((option) => option.textContent?.trim());
        // The raw engine name never appears among the human names (EDT-43);
        // only the unmapped fallback row (MYSTERY_CHECK) shows a raw name.
        expect(kindOptions).not.toContain("ATTRIBUTE_PRESENT");
        expect(kindOptions).not.toContain("ATTRIBUTE_NOT_EMPTY");
    });

    it("a chips box commits typed values on Enter and drops them on delete (EDT-41)", () => {
        const { fixture, host } = setupCreate();
        arrive(fixture);
        pickOption(fixture, ".aurelius-quality-kind", "Attribute present");
        typeInto(fixture, "#editor-dqattribute", "email");

        const chipLabels = () =>
            [...(fixture.nativeElement as HTMLElement).querySelectorAll(".aurelius-quality-chip")].map((chip) =>
                chip.textContent?.trim(),
            );
        const chipsInput = () =>
            (fixture.nativeElement as HTMLElement).querySelector<HTMLInputElement>(".aurelius-quality-chips-input")!;

        // Enter commits the trimmed value; a duplicate of a held chip adds
        // nothing (the classification box's rule, DD-335).
        typeInto(fixture, ".aurelius-quality-chips-input", " fallback ");
        chipsInput().dispatchEvent(new KeyboardEvent("keyup", { key: "Enter" }));
        fixture.detectChanges();
        expect(chipLabels()).toEqual(["fallback"]);

        typeInto(fixture, ".aurelius-quality-chips-input", "fallback");
        chipsInput().dispatchEvent(new KeyboardEvent("keyup", { key: "Enter" }));
        fixture.detectChanges();
        expect(chipLabels()).toEqual(["fallback"]);

        typeInto(fixture, ".aurelius-quality-chips-input", "backup");
        chipsInput().dispatchEvent(new KeyboardEvent("keyup", { key: "Enter" }));
        fixture.detectChanges();
        expect(chipLabels()).toEqual(["fallback", "backup"]);

        // Delete drops the chip; the body carries the list that is left.
        (fixture.nativeElement as HTMLElement)
            .querySelector<HTMLButtonElement>(".aurelius-quality-chip button")!
            .click();
        fixture.detectChanges();
        expect(chipLabels()).toEqual(["backup"]);
        expect(host.child().ruleAttributes()).toMatchObject({ dqanyOf: ["backup"] });
    });

    it("a kind switch clears the old kind's parameters (EDT-41)", () => {
        const { fixture, host } = setupCreate();
        arrive(fixture);

        pickOption(fixture, ".aurelius-quality-kind", "Attribute present");
        typeInto(fixture, "#editor-dqattribute", "email");
        typeInto(fixture, ".aurelius-quality-chips-input", "backup");
        (fixture.nativeElement as HTMLElement)
            .querySelector<HTMLInputElement>(".aurelius-quality-chips-input")!
            .dispatchEvent(new KeyboardEvent("keyup", { key: "Enter" }));
        fixture.detectChanges();

        pickOption(fixture, ".aurelius-quality-kind", "Attribute not empty");

        // The typed parameter is gone with the switch (EDT-41's clear): the
        // draft names only the new kind, no parameter until re-typed.
        expect(host.child().ruleAttributes()).toEqual({
            id: -1,
            active: true,
            dqcheckkind: "ATTRIBUTE_NOT_EMPTY",
            qualifiedName: "gov_rule@cluster",
        });
    });

    it("the save body carries no threshold and only the kind's parameters (EDT-42)", () => {
        const { fixture, host } = setupCreate();
        arrive(fixture);
        pickOption(fixture, ".aurelius-quality-kind", "Attribute present");
        typeInto(fixture, "#editor-dqattribute", "email");
        typeInto(fixture, ".aurelius-quality-chips-input", "backup");
        (fixture.nativeElement as HTMLElement)
            .querySelector<HTMLInputElement>(".aurelius-quality-chips-input")!
            .dispatchEvent(new KeyboardEvent("keyup", { key: "Enter" }));
        fixture.detectChanges();
        typeInto(fixture, "#editor-compliantMessage", "The e-mail is there.");
        typeInto(fixture, "#editor-nonCompliantMessage", "The e-mail is missing.");

        // The rule's own half of the minimal body (EDT-42): active, the kind,
        // its parameters, and the two verdict messages. No `threshold` — a
        // governance verdict is boolean (GQ-01). `qualifiedName`/`id` ride the
        // seeded entity (EVL-02); the shared name/ruleDescription ride the
        // drawer (DD-1017), so this half carries neither.
        expect(host.child().ruleAttributes()).toEqual({
            id: -1,
            active: true,
            dqcheckkind: "ATTRIBUTE_PRESENT",
            qualifiedName: "gov_rule@cluster",
            dqattribute: "email",
            dqanyOf: ["backup"],
            compliantMessage: "The e-mail is there.",
            nonCompliantMessage: "The e-mail is missing.",
        });
        expect(host.child().ruleAttributes()["threshold"]).toBeUndefined();
        // No `dq` attribute the kind does not name.
        const stored = Object.keys(host.child().ruleAttributes()).filter((key) => key.startsWith("dq"));
        expect(stored.sort()).toEqual(["dqanyOf", "dqattribute", "dqcheckkind"]);
    });

    it("empty verdict messages stay out of the body (EDT-42)", () => {
        const { fixture, host } = setupCreate();
        arrive(fixture);
        pickOption(fixture, ".aurelius-quality-kind", "Attribute not empty");
        typeInto(fixture, "#editor-dqattribute", "email");

        const body = host.child().ruleAttributes();
        expect(body["compliantMessage"]).toBeUndefined();
        expect(body["nonCompliantMessage"]).toBeUndefined();
    });

    it("valid() answers for the kind and its required parameter (EDT-42)", () => {
        const { fixture, host } = setupCreate();
        arrive(fixture);

        // No kind yet: the rule half is incomplete.
        expect(host.child().valid()).toBe(false);

        pickOption(fixture, ".aurelius-quality-kind", "Attribute present");
        // A kind but no attribute: still incomplete (the required parameter).
        expect(host.child().valid()).toBe(false);

        typeInto(fixture, "#editor-dqattribute", "email");
        // The optional anyOf does not gate validity.
        expect(host.child().valid()).toBe(true);
    });

    it("active defaults checked on create (EDT-42)", () => {
        const { fixture } = setupCreate();
        arrive(fixture);

        expect(
            (fixture.nativeElement as HTMLElement).querySelector<HTMLInputElement>(".aurelius-quality-active input")
                ?.checked,
        ).toBe(true);
    });

    it("an edit raises `edits` so the drawer clears its verdict line (EDT-44)", () => {
        const { fixture, host } = setupCreate();
        arrive(fixture);

        expect(host.edits).toBe(0);
        // The kind pick itself is an edit (EDT-44's "any edit").
        pickOption(fixture, ".aurelius-quality-kind", "Attribute present");
        expect(host.edits).toBeGreaterThan(0);
        const afterKind = host.edits;
        typeInto(fixture, "#editor-dqattribute", "email");
        expect(host.edits).toBeGreaterThan(afterKind);
    });

    it("an existing rule seeds its kind, parameters, active, and messages (EDT-45)", () => {
        TestBed.configureTestingModule({
            imports: [EditHost],
            providers: [provideHttpClient(), provideHttpClientTesting()],
        });
        const fixture = TestBed.createComponent(EditHost);
        arrive(fixture);

        // The kind seeds: its parameter controls and its own dimension line
        // render, localized (EDT-43).
        expect(textOf(fixture, ".aurelius-quality-dimension-value")).toBe("Completeness");
        expect(textOf(fixture, ".aurelius-quality-kind-description")).toBe("The record carries the attribute.");

        // The stored rule's own values ride the controls (EDT-45).
        expect(
            (fixture.nativeElement as HTMLElement).querySelector<HTMLInputElement>("#editor-dqattribute")?.value,
        ).toBe("email");
        expect(
            (fixture.nativeElement as HTMLElement).querySelector<HTMLTextAreaElement>("#editor-compliantMessage")
                ?.value,
        ).toBe("The e-mail is there.");
        expect(
            (fixture.nativeElement as HTMLElement).querySelector<HTMLTextAreaElement>("#editor-nonCompliantMessage")
                ?.value,
        ).toBe("The e-mail is missing.");
        expect(
            (fixture.nativeElement as HTMLElement).querySelector<HTMLInputElement>(".aurelius-quality-active input")
                ?.checked,
        ).toBe(true);
        const chips = [...(fixture.nativeElement as HTMLElement).querySelectorAll(".aurelius-quality-chip")].map(
            (chip) => chip.textContent?.trim(),
        );
        expect(chips).toEqual(["fallbackEmail"]);

        // The foreign stored attributes (expression, dqpattern) never re-enter
        // the body (EWR-09's leftovers, EDT-45's read). The edit keeps its
        // own id, not create's -1.
        const body = fixture.componentInstance.child().ruleAttributes();
        expect(body["id"]).toBe(12);
        expect(body["dqpattern"]).toBeUndefined();
        expect(body["expression"]).toBeUndefined();
    });

    it("storedGovCheckKind reads the stored kind, empty for a legacy rule", () => {
        expect(
            storedGovCheckKind({ guid: "g", typeName: GOV_QUALITY_TYPE_NAME, attributes: { dqcheckkind: "X" } }),
        ).toBe("X");
        expect(
            storedGovCheckKind({ guid: "g", typeName: GOV_QUALITY_TYPE_NAME, attributes: { expression: "x" } }),
        ).toBe("");
        expect(storedGovCheckKind(null)).toBe("");
    });
});
