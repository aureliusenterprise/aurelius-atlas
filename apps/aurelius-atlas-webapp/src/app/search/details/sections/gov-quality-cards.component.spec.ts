import { ChangeDetectionStrategy, Component } from "@angular/core";
import { TestBed } from "@angular/core/testing";

import { GovQualityCards } from "./gov-quality-cards.component";
import type { GovQualityRow } from "./gov-quality.store";

import { normalize } from "../../../../testing/dom";

/**
 * The Governance Quality Rules cards (DET-42, DD-521): one card per row —
 * the rule's name as the title link, the badge of its type — and the body
 * with the description line, the verdict icon (success / warning / none),
 * and the titlecased dimension. A title click emits the rule's guid.
 * These specs mount the part through a host, the card-content spec's
 * idiom; the in-screen wiring rides `details.component.spec.ts`.
 */

/** A minimal host: the part under test with one rows input. */
@Component({
    template: `<aurelius-atlas-webapp-gov-quality-cards [rows]="rows" (ruleClicked)="lastRule = $event" />`,
    imports: [GovQualityCards],
    changeDetection: ChangeDetectionStrategy.OnPush,
})
class Host {
    rows: readonly GovQualityRow[] = [];
    lastRule: string | null = null;
}

/** One row of each verdict shape. */
const COMPLIANT: GovQualityRow = {
    guid: "r1",
    name: "Person has a name",
    description: "A name is stored.",
    dimension: "COMPLETENESS",
    ruleType: "COLUMN",
    compliant: true,
};
const BROKEN: GovQualityRow = {
    guid: "r2",
    name: "Person has an email address",
    description: "",
    dimension: "accuracy",
    ruleType: "TABLE",
    compliant: false,
};
const UNVERDICTED: GovQualityRow = {
    guid: "r3",
    name: "Person has a role",
    description: "",
    dimension: "",
    ruleType: "",
    compliant: null,
};

function mount(rows: readonly GovQualityRow[]): {
    fixture: ReturnType<typeof TestBed.createComponent<Host>>;
    host: Host;
} {
    const fixture = TestBed.createComponent(Host);
    fixture.componentInstance.rows = rows;
    fixture.detectChanges();
    return { fixture, host: fixture.componentInstance };
}

describe("Gov-quality cards (DET-42)", () => {
    it("renders one card per row with the rule name as its title (DET-42)", () => {
        const { fixture } = mount([COMPLIANT, BROKEN, UNVERDICTED]);
        const cards = fixture.nativeElement.querySelectorAll("aurelius-atlas-ui-entity-card");
        expect(cards).toHaveLength(3);
        const titles = [...fixture.nativeElement.querySelectorAll(".title.is-4 a")].map((link: Element) =>
            normalize(link.textContent),
        );
        expect(titles).toEqual(["Person has a name", "Person has an email address", "Person has a role"]);
        // The badge names the rule type (DET-26's resolver, applied to it).
        expect(
            normalize(cards[0].querySelector(".aurelius-type-name, aurelius-atlas-ui-type-name")?.textContent),
        ).toContain("Gov. Quality");
    });

    it("shows the description line only when the rule stores one (DET-42)", () => {
        const { fixture } = mount([COMPLIANT, BROKEN]);
        const bodies = [...fixture.nativeElement.querySelectorAll(".aurelius-gov-quality-description")];
        expect(bodies).toHaveLength(1);
        expect(normalize(bodies[0].textContent)).toBe("A name is stored.");
    });

    it("marks a compliant rule with the success icon (DET-42)", () => {
        const { fixture } = mount([COMPLIANT]);
        const icon = fixture.nativeElement.querySelector(".aurelius-gov-quality-verdict .icon");
        expect(icon.classList.contains("has-text-success")).toBe(true);
    });

    it("marks a non-compliant rule with the warning icon (DET-42)", () => {
        const { fixture } = mount([BROKEN]);
        const icon = fixture.nativeElement.querySelector(".aurelius-gov-quality-verdict .icon");
        expect(icon.classList.contains("has-text-warning")).toBe(true);
    });

    it("draws no icon at no verdict, the unread rule (DET-42, VEV-03)", () => {
        const { fixture } = mount([UNVERDICTED]);
        expect(fixture.nativeElement.querySelector(".aurelius-gov-quality-verdict .icon")).toBeNull();
    });

    it("titlecases the dimension word (DET-42, the legacy's titlecase pipe)", () => {
        const { fixture } = mount([COMPLIANT, BROKEN, UNVERDICTED]);
        const words = [...fixture.nativeElement.querySelectorAll(".aurelius-gov-quality-dimension")].map(
            (word: Element) => normalize(word.textContent),
        );
        expect(words).toEqual(["Completeness", "Accuracy"]); // the empty dimension draws no word
    });

    it("a title click emits the rule's guid (DET-42, DET-06)", () => {
        const { fixture, host } = mount([COMPLIANT, BROKEN]);
        const link = fixture.nativeElement.querySelectorAll(".title.is-4 a")[1] as HTMLElement;
        link.click();
        expect(host.lastRule).toBe("r2");
    });

    it("carries a whole rule name as the card title (DET-68)", () => {
        const longName = "System has a collection or a subsystem of systems within its domain";
        const { fixture } = mount([{ ...COMPLIANT, guid: "r9", name: longName }]);

        // The name reaches the DOM whole: the card's title link carries every
        // word (DET-68). The truncation was a presentational clamp, so the
        // string was always here — the pin below is what keeps it visible.
        const title = fixture.nativeElement.querySelector(".title.is-4 a");
        expect(normalize(title.textContent)).toBe(longName);
        expect(title.getAttribute("title")).toBe(longName);
    });

    it("releases the card's one-line clamp so rule names wrap (DET-68, DD-949)", () => {
        // jsdom resolves no stylesheet cascade, so the pin reads the part's
        // own compiled styles (the lineage specs' idiom): the shared card
        // clamps its title to one ellipsised line for every other screen
        // (DD-377); this box must release that clamp for its own cards, or
        // "System has a collection…" is all a person ever reads (DET-68).
        // The source rule is a host-scoped ::ng-deep, which Angular compiles
        // to a descendant of the component's host attribute — narrow, and it
        // never leaks to the cards on another screen.
        const def = (GovQualityCards as unknown as { ɵcmp: { styles?: string[] } }).ɵcmp;
        const styles = (def.styles ?? []).join("\n");
        const released = /\[_nghost-%COMP%\][^{{]*\.media-content \.title\s*\{([^}]*)\}/.exec(styles);

        expect(released, "the card title clamp is released for these cards").toBeTruthy();
        expect(released![1]).toContain("white-space: normal");
        expect(released![1]).toContain("overflow: visible");
        // An ellipsis needs nowrap to survive at all: no leg of the clamp stays.
        expect(released![1]).not.toContain("nowrap");
        expect(released![1]).not.toContain("text-overflow: ellipsis");
    });

    it("grows its cards into the row's stretched columns (DET-69, DD-955)", () => {
        // The chrome stretches each grid column to the tallest card, but a
        // bare column grows no child, so a short card ended above the tall
        // one's bottom (DET-69). The pin reads the part's own compiled
        // styles, the DET-68 idiom: the column turns a flex column and the
        // card inside it grows. The row's ragged edge was the field review's
        // misalignment, and only these two rules together carry the height.
        const def = (GovQualityCards as unknown as { ɵcmp: { styles?: string[] } }).ɵcmp;
        const styles = (def.styles ?? []).join("\n");
        const column = /\.column\[_ngcontent-%COMP%\]\s*\{([^}]*)\}/.exec(styles);
        const grown =
            /\.column\[_ngcontent-%COMP%\]\s*>\s*aurelius-atlas-ui-entity-card\[_ngcontent-%COMP%\]\s*\{([^}]*)\}/.exec(
                styles,
            );

        expect(column, "the part's column is no flex column").toBeTruthy();
        expect(column![1]).toContain("flex-direction: column");
        expect(grown, "the part's column grows no card").toBeTruthy();
        expect(grown![1]).toContain("flex: 1");
    });
});
