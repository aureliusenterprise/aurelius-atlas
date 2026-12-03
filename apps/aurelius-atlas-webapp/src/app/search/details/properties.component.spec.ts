import { Component } from "@angular/core";
import { TestBed } from "@angular/core/testing";
import { ActivatedRoute } from "@angular/router";
import { Subject } from "rxjs";

import { DetailsProperties } from "./properties.component";
import { type DetailProperty } from "./property-filter";

/**
 * The properties accordion (DET-11, DET-67): the part mounts through a host —
 * the gov-quality cards' idiom — with the rows and title the screen hands it.
 * The accordion belongs to the person who opened the screen: it is collapsed
 * on open and the chevron flips it (DET-67, DD-948); the `#properties-details`
 * fragment in the URL opens it, because a jump to the anchor reads the box
 * (DD-948). The screen's own arrival rides `details.component.spec.ts`.
 */

/** A minimal host: the part under test with its two inputs. */
@Component({
    template: `<aurelius-atlas-webapp-details-properties [rows]="rows" [title]="title" />`,
    imports: [DetailsProperties],
})
class Host {
    rows: DetailProperty[] = [{ key: "owner", value: "analyst-3" }];
    title = "Properties";
}

/** The fragment feed a real ActivatedRoute carries: push it to move the anchor. */
function mount() {
    const fragment$ = new Subject<string | null>();
    TestBed.configureTestingModule({
        providers: [{ provide: ActivatedRoute, useValue: { fragment: fragment$ } }],
    });
    const fixture = TestBed.createComponent(Host);
    fixture.detectChanges();
    return { fixture, compiled: fixture.nativeElement as HTMLElement, fragment: fragment$ };
}

describe("DetailsProperties (DET-11, DET-67)", () => {
    it("opens collapsed, with the toggle saying so (DET-67)", () => {
        const { compiled } = mount();

        const toggle = compiled.querySelector<HTMLButtonElement>("#properties-details .card-header-icon");
        expect(toggle).toBeTruthy();
        expect(toggle!.getAttribute("aria-expanded")).toBe("false");
        // The panel is not on the page while closed (FORM-CUSTOM-001).
        expect(compiled.querySelector("table.aurelius-details-properties")).toBeNull();
    });

    it("the chevron toggle opens and closes the box (DET-67)", () => {
        const { fixture, compiled } = mount();
        const toggle = () => compiled.querySelector<HTMLButtonElement>("#properties-details .card-header-icon")!;

        toggle().click();
        fixture.detectChanges();
        expect(toggle().getAttribute("aria-expanded")).toBe("true");
        expect(compiled.querySelector("table.aurelius-details-properties")).toBeTruthy();

        toggle().click();
        fixture.detectChanges();
        expect(toggle().getAttribute("aria-expanded")).toBe("false");
        expect(compiled.querySelector("table.aurelius-details-properties")).toBeNull();
    });

    it("the #properties-details jump opens the collapsed box (DET-67, DD-948)", () => {
        const { fixture, compiled, fragment } = mount();
        const toggle = compiled.querySelector<HTMLButtonElement>("#properties-details .card-header-icon")!;
        expect(toggle.getAttribute("aria-expanded")).toBe("false");

        fragment.next("properties-details");
        fixture.detectChanges();

        expect(toggle.getAttribute("aria-expanded")).toBe("true");
        expect(compiled.querySelector("table.aurelius-details-properties")).toBeTruthy();
    });

    it("a jump to another anchor leaves the box as the person left it (DET-67, DD-948)", () => {
        const { fixture, compiled, fragment } = mount();

        fragment.next("description-details");
        fixture.detectChanges();

        expect(
            compiled
                .querySelector<HTMLButtonElement>("#properties-details .card-header-icon")!
                .getAttribute("aria-expanded"),
        ).toBe("false");
    });

    it("renders the rows as the two-column table (DET-11)", () => {
        const { fixture, compiled } = mount();
        compiled.querySelector<HTMLButtonElement>("#properties-details .card-header-icon")!.click();
        fixture.detectChanges();

        const keys = [...compiled.querySelectorAll(".aurelius-details-properties tbody tr td:first-child")].map(
            (cell) => cell.textContent?.trim(),
        );
        expect(keys).toEqual(["owner"]);
    });

    it("shows the noData line at zero rows (DET-11, DET-02)", () => {
        const { fixture, compiled } = mount();
        fixture.componentInstance.rows = [];
        fixture.detectChanges();
        compiled.querySelector<HTMLButtonElement>("#properties-details .card-header-icon")!.click();
        fixture.detectChanges();

        expect(compiled.querySelector("table.aurelius-details-properties")).toBeNull();
        expect(compiled.querySelector(".aurelius-details-properties-empty")?.textContent).toContain(
            "No data available",
        );
    });
});
