import { provideHttpClient } from "@angular/common/http";
import { HttpTestingController, provideHttpClientTesting } from "@angular/common/http/testing";
import { TestBed } from "@angular/core/testing";

import { provideFakeAppConfig } from "../../testing/config";
import { SearchRankingTab } from "./search-ranking-tab.component";

/**
 * The Search ranking tab (16.9b, RKW-02..RKW-09): the load and its retry, the
 * tier rows named after their types, the checks and defaults, and save,
 * refusal, reset, discard and the leave prompts.
 */

const URL = "/api/aurelius/v1/search/ranking";

const DEFAULTS = {
    tierMultipliers: { "1": 1, "2": 0.7, "3": 0.4, "4": 0.1 },
    textWeight: 1,
    exactNameBonus: 1,
    semanticWeight: 0.6,
    semanticCandidates: 50,
    semanticMinimum: 0.5,
};

const TIERS = {
    "1": ["m4i_data_entity", "m4i_dataset"],
    "2": ["m4i_data_attribute", "m4i_field"],
    "3": ["m4i_collection", "m4i_data_domain", "m4i_generic_process", "m4i_person"],
    "4": [],
};

const ANSWER = { factors: DEFAULTS, defaults: DEFAULTS, tiers: TIERS };

async function render(answer: object = ANSWER) {
    TestBed.configureTestingModule({
        providers: [provideHttpClient(), provideHttpClientTesting(), provideFakeAppConfig()],
    });
    const fixture = TestBed.createComponent(SearchRankingTab);
    const httpMock = TestBed.inject(HttpTestingController);
    const element = fixture.nativeElement as HTMLElement;
    const settle = async () => {
        fixture.detectChanges();
        await fixture.whenStable();
        fixture.detectChanges();
    };
    httpMock.expectOne(URL).flush(answer);
    await settle();

    const field = (key: string) => element.querySelector<HTMLElement>(`[data-ranking-field="${key}"]`);
    const type = async (key: string, value: string) => {
        const input = field(key)?.querySelector<HTMLInputElement>("input[type=number]");
        if (input === null || input === undefined) {
            throw new Error(`no field ${key}`);
        }
        input.value = value;
        input.dispatchEvent(new Event("input"));
        await settle();
    };
    const button = (text: string) =>
        [...element.querySelectorAll<HTMLButtonElement>("button")].find((candidate) =>
            candidate.textContent?.includes(text),
        );

    return { fixture, element, httpMock, settle, field, type, button };
}

describe("SearchRankingTab (16.9b)", () => {
    it("RKW-02, RKW-03: names each tier after its types, in tier order", async () => {
        const { element, field } = await render();
        const labels = [...element.querySelectorAll('[data-section="tiers"] label')].map((label) =>
            label.textContent?.trim(),
        );

        expect(labels).toEqual([
            "Data Entity, Dataset",
            "Data Attribute, Data Field",
            "Collection, Data Domain, Generic Process + 1 more",
            "No types",
        ]);
        expect(field("tier.3")?.querySelector("[data-ranking-types]")?.textContent?.trim()).toBe(
            "Collection, Data Domain, Generic Process, Person",
        );
        expect(field("tier.4")?.querySelector<HTMLInputElement>("input[type=number]")?.disabled).toBe(false);
    });

    it("RKW-04, RKW-09: the balance section labels and explains each factor", async () => {
        const { element } = await render();
        const labels = [...element.querySelectorAll('[data-section="balance"] label')].map((label) =>
            label.textContent?.trim(),
        );
        const help = element.querySelector('[data-ranking-field="semanticCandidates"]')?.textContent;

        expect(labels).toEqual([
            "Word match weight",
            "Exact name bonus",
            "Meaning weight",
            "Meaning candidates",
            "Meaning minimum",
        ]);
        expect(help).toContain("0 searches by words only");
        for (const input of element.querySelectorAll<HTMLInputElement>("input[type=number]")) {
            expect(element.querySelector(`label[for="${input.id}"]`)).not.toBeNull();
        }
    });

    it("RKW-02: a failed load shows the server's message and a retry, and no form", async () => {
        TestBed.configureTestingModule({
            providers: [provideHttpClient(), provideHttpClientTesting(), provideFakeAppConfig()],
        });
        const fixture = TestBed.createComponent(SearchRankingTab);
        const httpMock = TestBed.inject(HttpTestingController);
        const element = fixture.nativeElement as HTMLElement;
        httpMock
            .expectOne(URL)
            .flush({ errorMessage: "The tenant's store is down" }, { status: 503, statusText: "Unavailable" });
        fixture.detectChanges();

        expect(element.querySelector("[role=alert]")?.textContent).toContain("The tenant's store is down");
        expect(element.querySelector("form")).toBeNull();

        [...element.querySelectorAll("button")].find((button) => button.textContent?.includes("Try again"))?.click();
        httpMock.expectOne(URL).flush(ANSWER);
        fixture.detectChanges();

        expect(element.querySelector("form")).not.toBeNull();
    });

    it("RKW-05: marks a value off its default and names an out-of-bounds value", async () => {
        const { field, type, button } = await render();

        expect(field("textWeight")?.querySelector(".tag")?.textContent).toContain("Default");
        expect(field("textWeight")?.querySelector(".tag")?.classList.contains("is-warning")).toBe(false);

        await type("textWeight", "2");
        expect(field("textWeight")?.querySelector(".tag")?.classList.contains("is-warning")).toBe(true);
        expect(button("Save")?.disabled).toBe(false);

        await type("semanticCandidates", "2.5");
        expect(field("semanticCandidates")?.querySelector(".is-danger[role=alert]")?.textContent?.trim()).toBe(
            "Enter a whole number from 0 to 200.",
        );
        expect(button("Save")?.disabled).toBe(true);
    });

    it("RKW-06: Save sends the whole set and confirms; it is off while nothing changed", async () => {
        const { element, httpMock, type, button, settle } = await render();
        expect(button("Save")?.disabled).toBe(true);

        await type("tier.2", "5");
        button("Save")?.click();
        const request = httpMock.expectOne(URL);
        expect(request.request.method).toBe("PUT");
        expect(request.request.body).toEqual({ ...DEFAULTS, tierMultipliers: { ...DEFAULTS.tierMultipliers, "2": 5 } });
        request.flush({ ...ANSWER, factors: request.request.body });
        await settle();

        expect(element.querySelector("[role=status]")?.textContent).toContain("within 30 seconds");
        expect(button("Save")?.disabled).toBe(true);
    });

    it("RKW-06: a refusal shows each of the server's messages and keeps the edits", async () => {
        const { element, httpMock, type, button, settle, field } = await render();

        await type("textWeight", "3");
        button("Save")?.click();
        httpMock
            .expectOne(URL)
            .flush(
                { errorMessage: "a; b", messages: ["textWeight is odd", "the moon is full"] },
                { status: 400, statusText: "Bad Request" },
            );
        await settle();

        const lines = [...element.querySelectorAll(".aurelius-search-ranking-errors p")].map((line) =>
            line.textContent?.trim(),
        );
        expect(lines).toEqual(["textWeight is odd", "the moon is full"]);
        expect(field("textWeight")?.querySelector<HTMLInputElement>("input[type=number]")?.value).toBe("3");
    });

    it("RKW-07: Reset to defaults asks first, then sends DELETE and takes the answer", async () => {
        const tuned = { ...DEFAULTS, textWeight: 4 };
        const { element, httpMock, button, settle, field } = await render({ ...ANSWER, factors: tuned });

        button("Reset to defaults")?.click();
        await settle();
        httpMock.expectNone(URL);
        const modal = element.querySelector("aurelius-atlas-ui-modal");
        const confirm = [...(modal?.querySelectorAll<HTMLButtonElement>("footer button") ?? [])].find((candidate) =>
            candidate.textContent?.includes("Reset to defaults"),
        );
        confirm?.click();
        const request = httpMock.expectOne(URL);
        expect(request.request.method).toBe("DELETE");
        request.flush(ANSWER);
        await settle();

        expect(field("textWeight")?.querySelector<HTMLInputElement>("input[type=number]")?.value).toBe("1");
    });

    it("RKW-07: Discard changes restores the stored factors without a request", async () => {
        const { httpMock, type, button, field, settle } = await render();

        await type("semanticWeight", "9");
        button("Discard changes")?.click();
        await settle();

        httpMock.expectNone(URL);
        expect(field("semanticWeight")?.querySelector<HTMLInputElement>("input[type=number]")?.value).toBe("0.6");
    });

    it("RKW-08: leaving with unsaved changes asks; leaving without them does not", async () => {
        const { fixture, type } = await render();
        const confirm = vi.spyOn(globalThis, "confirm").mockReturnValue(false);

        expect(fixture.componentInstance.confirmLeave()).toBe(true);
        expect(confirm).not.toHaveBeenCalled();

        await type("textWeight", "2");
        expect(fixture.componentInstance.confirmLeave()).toBe(false);
        expect(confirm).toHaveBeenCalledOnce();

        const unload = new Event("beforeunload", { cancelable: true });
        globalThis.dispatchEvent(unload);
        expect(unload.defaultPrevented).toBe(true);
        confirm.mockRestore();
    });
});
