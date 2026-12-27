import { Component, signal } from "@angular/core";
import { ComponentFixture, TestBed } from "@angular/core/testing";

import { ClassificationChip } from "./classification-chip.component";

/** The host projects the sources slot — the content the chip must render (DD-189). */
@Component({
    imports: [ClassificationChip],
    template: `
        <aurelius-atlas-ui-classification-chip
            [label]="label()"
            [tooltip]="tooltip()"
            [leadLabel]="leadLabel()"
            [leadColor]="leadColor()"
            [showLead]="showLead()"
            [loading]="loading()"
            [propagated]="propagated()"
            [originLabel]="originLabel()"
            [deletable]="deletable()"
            [deleteLabel]="deleteLabel()"
            (remove)="remove()"
        >
            <div class="dropdown-divider" chip-sources></div>
            <div class="dropdown-item source-row" chip-sources>Source entity</div>
        </aurelius-atlas-ui-classification-chip>
    `,
})
class HostComponent {
    readonly label = signal("PII");
    // Signal fields: under zoneless, plain host-field writes never mark
    // the view dirty (the lib's spec convention).
    readonly tooltip = signal<string | undefined>("Personally identifiable information");
    readonly leadLabel = signal<string | undefined>(undefined);
    readonly leadColor = signal("is-primary");
    readonly showLead = signal(true);
    readonly loading = signal(false);
    readonly propagated = signal(false);
    readonly originLabel = signal<string | undefined>(undefined);
    readonly deletable = signal(false);
    readonly deleteLabel = signal("Delete");
    removed = 0;
    remove(): void {
        this.removed++;
    }
}

describe("ClassificationChip", () => {
    let fixture: ComponentFixture<HostComponent>;
    let host: HostComponent;

    beforeEach(async () => {
        await TestBed.configureTestingModule({
            imports: [HostComponent],
        }).compileComponents();

        fixture = TestBed.createComponent(HostComponent);
        host = fixture.componentInstance;
        fixture.detectChanges();
    });

    const tags = () => (fixture.nativeElement as HTMLElement).querySelectorAll(".tags.has-addons > .tag");

    it("keeps the lead and label tags on one line", () => {
        const styles = ((ClassificationChip as unknown as { ɵcmp: { styles?: string[] } }).ɵcmp.styles ?? []).join(
            "\n",
        );
        expect(styles).toMatch(/\.tags\.has-addons[^{]*\{[^}]*flex-wrap:\s*nowrap/s);
    });

    it("renders the addons chip with the hashtag lead and the label (UIC-16)", () => {
        expect(tags()).toHaveLength(2);
        const lead = fixture.nativeElement.querySelector(".tags .tag.is-primary");
        expect(lead.getAttribute("title")).toBe("Classification");
        expect(lead.getAttribute("aria-hidden")).toBe("true");
        expect(lead.querySelector(".icon svg")).toBeTruthy();
        expect([...tags()].at(-1)!.textContent).toContain("PII");
    });

    it("tooltips the label tag with the caller's description (UIC-16)", () => {
        const label = [...tags()].at(-1) as HTMLElement;
        expect(label.getAttribute("title")).toBe("Personally identifiable information");
    });

    it("omits the title when the caller has no description (UIC-16)", () => {
        host.tooltip.set(undefined);
        fixture.detectChanges();
        expect([...tags()].at(-1)!.hasAttribute("title")).toBe(false);
    });

    it("renders the lead as the kind's word — the term chip (UIC-16, DD-189)", () => {
        host.leadLabel.set("Term");
        host.leadColor.set("is-info");
        fixture.detectChanges();

        const lead = fixture.nativeElement.querySelector(".tags .tag.is-info");
        expect(lead.textContent.trim()).toBe("Term");
        expect(lead.querySelector(".icon svg")).toBeNull();
    });

    it("drops the lead tag and colours the label tag when showLead is off (DD-1021)", () => {
        host.showLead.set(false);
        host.leadColor.set("is-info");
        host.deletable.set(true);
        fixture.detectChanges();

        // The picker's pill (DD-1021): no lead tag, and the label tag takes
        // the lead's colour so the pill still reads as a coloured tag.
        expect(tags()).toHaveLength(1);
        const label = tags()[0] as HTMLElement;
        expect(label.classList.contains("is-info")).toBe(true);
        expect(label.textContent).toContain("PII");
        expect(label.querySelector(".aurelius-classification-chip-delete")).toBeTruthy();
        expect(fixture.nativeElement.querySelector(".icon svg")).toBeNull();
    });

    it("swaps the label for the loader tag while loading (UIC-16)", () => {
        host.loading.set(true);
        fixture.detectChanges();

        expect(fixture.nativeElement.textContent).not.toContain("PII");
        expect(fixture.nativeElement.querySelector(".tag .loader")).toBeTruthy();
    });

    it("adds the propagation trigger with the Aurelius defaults (UIC-16, UIC-20)", () => {
        host.propagated.set(true);
        fixture.detectChanges();

        const trigger = fixture.nativeElement.querySelector(".tag.is-primary.dropdown.is-hoverable");
        expect(trigger).toBeTruthy();
        expect(trigger.getAttribute("title")).toBe("Is propagated");
        expect(trigger.querySelector(".dropdown-item strong").textContent).toBe("PII");
        expect(trigger.querySelector(".dropdown-item span").textContent).toBe("originates from the following sources:");
        expect(trigger.querySelector(".icon svg")).toBeTruthy();
        // The lead line is one flex line of prose: Angular's template
        // compaction drops the space between the two elements, so the class
        // carrying the CSS gap must sit on the line that holds them (VDR-12).
        const origin = trigger.querySelector(".aurelius-classification-chip-origin");
        expect(origin.querySelector("strong")).toBeTruthy();
        expect(origin.querySelector("span")).toBeTruthy();
    });

    it("projects the caller's sources rows into the dropdown (UIC-16, DD-189)", () => {
        host.propagated.set(true);
        fixture.detectChanges();

        const rows = fixture.nativeElement.querySelectorAll(".dropdown-item.source-row");
        expect(rows).toHaveLength(1);
        expect(rows[0].textContent).toBe("Source entity");
    });

    it("gives the propagation trigger a keyboard-focusable button (VDR-12)", () => {
        // Bulma's is-hoverable opens on :hover alone, so the marker's
        // trigger must be a real button for Tab to reach the sources (the
        // :focus-within rule that opens the menu is exercised in the webapp's
        // e2e, where CSS applies).
        host.propagated.set(true);
        fixture.detectChanges();

        const trigger = fixture.nativeElement.querySelector(".aurelius-classification-chip-propagated-trigger");
        expect(trigger.tagName).toBe("BUTTON");
        expect(trigger.getAttribute("aria-label")).toBe("Is propagated");
        // The sources ride inside the same dropdown, so the tab order passes
        // from the trigger into the menu.
        const menu = fixture.nativeElement.querySelector(".dropdown-menu");
        expect(menu.querySelector(".dropdown-item.source-row")).toBeTruthy();
    });

    it("is not a menu to assistive tech — the popover carries no menu roles (ROLE-MENU-MISUSE)", () => {
        // The propagation popover once claimed role="menu" while holding
        // read-only rows, so screen readers announced a menu with no items.
        host.propagated.set(true);
        fixture.detectChanges();

        expect(fixture.nativeElement.querySelector("[role='menu']")).toBeNull();
        expect(fixture.nativeElement.querySelector("[role='menuitem']")).toBeNull();
        // The popover and its rows stay as they were (UIC-16).
        expect(fixture.nativeElement.querySelector(".dropdown-menu .dropdown-item strong").textContent).toBe("PII");
    });

    it("omits the delete control by default (UIC-24)", () => {
        expect(fixture.nativeElement.querySelector(".aurelius-classification-chip-delete")).toBeNull();
    });

    it("seats a Bulma delete in the label tag and emits remove (UIC-24)", () => {
        host.deletable.set(true);
        fixture.detectChanges();

        const button = fixture.nativeElement.querySelector(".aurelius-classification-chip-delete");
        expect(button).toBeTruthy();
        expect(button.classList.contains("delete")).toBe(true);
        expect(button.getAttribute("aria-label")).toBe("Delete"); // the default label
        expect([...tags()].at(-1)!.contains(button)).toBe(true); // inside the label tag
        button.click();
        expect(host.removed).toBe(1);
    });

    it("localises the origin line from the caller (UIC-20, DD-136)", () => {
        host.propagated.set(true);
        host.originLabel.set("komt voor uit de volgende bronnen:");
        fixture.detectChanges();

        expect(fixture.nativeElement.querySelector(".dropdown-item span").textContent).toBe(
            "komt voor uit de volgende bronnen:",
        );
    });
});
