import { TestBed } from "@angular/core/testing";
import { By } from "@angular/platform-browser";
import { Modal } from "aurelius-atlas-ui";

import { type ClassificationDraft, ClassificationDialog } from "./classification-dialog.component";

/**
 * The create and rename dialog (CLD-06..CLD-09): a field per locale, the
 * English one required and the others falling back, the derived internal name
 * on create and the fixed one on rename, and the draft it hands back.
 */

const LOCALES = ["en-US", "nl-NL"];

function render(inputs: Record<string, unknown> = {}) {
    const fixture = TestBed.createComponent(ClassificationDialog);
    fixture.componentRef.setInput("mode", "create");
    fixture.componentRef.setInput("locales", LOCALES);
    for (const [name, value] of Object.entries(inputs)) {
        fixture.componentRef.setInput(name, value);
    }
    fixture.componentRef.setInput("active", true);
    fixture.detectChanges();
    const element = fixture.nativeElement as HTMLElement;
    const drafts: ClassificationDraft[] = [];
    fixture.componentInstance.saved.subscribe((draft) => drafts.push(draft));

    const field = (id: string) => element.querySelector<HTMLInputElement>(`#${id}`);
    const type = (id: string, value: string) => {
        const input = field(id);
        if (input === null) {
            throw new Error(`no field ${id}`);
        }
        input.value = value;
        input.dispatchEvent(new Event("input"));
        fixture.detectChanges();
    };
    const save = () =>
        [...element.querySelectorAll<HTMLButtonElement>("[modal-footer] button")].find((button) =>
            button.textContent?.includes("Save"),
        );

    return { fixture, element, drafts, field, type, save };
}

describe("ClassificationDialog (CLD-06)", () => {
    it("CLD-06: offers one field per locale, in order, labelled with the language's own name", () => {
        const { element } = render();
        const labels = [...element.querySelectorAll("label.label")].map((label) =>
            label.textContent?.replaceAll(/\s+/g, " ").trim(),
        );

        expect(labels).toEqual(["English (en-US)*", "Nederlands (nl-NL)", "Internal name"]);
        expect(element.querySelector("#classification-name-nl-NL")?.getAttribute("lang")).toBe("nl-NL");
    });

    it("CLD-06: a background click keeps the draft; the modal is told so", () => {
        const { fixture } = render();
        const modal = fixture.debugElement.query(By.directive(Modal)).componentInstance as Modal;

        expect(modal.backdropDismiss()).toBe(false);
    });

    it("7.71: the footer has no Cancel button; the modal's X closes it", () => {
        const { element } = render();
        const footerButtons = [...element.querySelectorAll<HTMLButtonElement>("[modal-footer] button")];

        expect(footerButtons.map((button) => button.textContent?.trim())).toEqual(["Save"]);
        expect(element.querySelector("dialog.aurelius-modal .modal-card-head .delete")).not.toBeNull();
    });

    it("WP-08: closing and reopening captures fresh inputs", () => {
        const { fixture, element, type, field, drafts } = render({
            initialNames: { "en-US": "Initial" },
        });
        type("classification-name-en-US", "Cancelled draft");
        fixture.componentRef.setInput("active", false);
        fixture.detectChanges();

        expect(fixture.componentInstance.active()).toBe(false);
        expect(drafts).toEqual([]);

        fixture.componentRef.setInput("initialNames", { "en-US": "Fresh" });
        fixture.componentRef.setInput("active", true);
        fixture.detectChanges();

        expect(field("classification-name-en-US")?.value).toBe("Fresh");
        expect(element.querySelector(".is-danger")).toBeNull();
    });
});

describe("ClassificationDialog create (CLD-07, CLD-08)", () => {
    it("CLD-07: Save waits for the English name; the Dutch one may stay empty and shows the English as placeholder", () => {
        const { save, type, field, element } = render();

        expect(save()?.disabled).toBe(true);
        // A fresh dialog is clean: the required error waits for the field to be touched.
        expect(element.textContent).not.toContain("The English name is required.");

        type("classification-name-en-US", "Sensitive");

        expect(save()?.disabled).toBe(false);
        expect(field("classification-name-nl-NL")?.placeholder).toBe("Sensitive");
        expect(element.textContent).toContain("Left empty, the English name shows.");
    });

    it("7.71: a fresh dialog shows no errors until a field is touched", () => {
        const { element } = render();

        expect(element.querySelector(".is-danger")).toBeNull();
        expect(element.textContent).not.toContain("The English name is required.");
        expect(element.textContent).not.toContain("An internal name is required.");
    });

    it("7.71: clearing the English name shows its required error", () => {
        const { type, element } = render();

        type("classification-name-en-US", "Sensitive");
        type("classification-name-en-US", "");

        expect(element.textContent).toContain("The English name is required.");
    });

    it("CLD-07: a name another classification shows is refused", () => {
        const taken = (locale: string) => new Set(locale === "nl-NL" ? ["gevoelig"] : []);
        const { save, type, element } = render({ taken });

        type("classification-name-en-US", "Sensitive");
        type("classification-name-nl-NL", "GEVOELIG");

        expect(save()?.disabled).toBe(true);
        expect(element.textContent).toContain("Another classification already has this name.");
    });

    it("CLD-08: derives the internal name from the English one until the person edits it", () => {
        const { type, field } = render();

        type("classification-name-en-US", "High risk");
        expect(field("classification-internal-name")?.value).toBe("high_risk");

        type("classification-internal-name", "risk_high");
        type("classification-name-en-US", "Higher risk");
        expect(field("classification-internal-name")?.value).toBe("risk_high");
    });

    it("CLD-08: refuses an internal name that breaks the pattern or names an existing type", () => {
        const { save, type, element } = render({ typeNames: new Set(["high_risk"]) });

        type("classification-name-en-US", "High risk");
        expect(save()?.disabled).toBe(true);
        type("classification-internal-name", "high_risk");
        expect(element.textContent).toContain("A type with this name already exists.");

        type("classification-internal-name", "9lives");
        expect(element.textContent).toContain("Start with a letter");
    });

    it("CLD-08: Save hands back the internal name and the names as typed", () => {
        const { save, type, drafts } = render();

        type("classification-name-en-US", "Sensitive");
        type("classification-name-nl-NL", "Gevoelig");
        save()?.click();

        expect(drafts).toEqual([
            { name: "sensitive", names: { "en-US": "Sensitive", "nl-NL": "Gevoelig" }, entityTypes: [] },
        ]);
    });

    it("CLD-08: Save waits while the page's save is under way", () => {
        const { fixture, save, type, drafts } = render();
        type("classification-name-en-US", "Sensitive");

        fixture.componentRef.setInput("pending", true);
        fixture.detectChanges();
        save()?.click();

        expect(save()?.disabled).toBe(true);
        expect(drafts).toEqual([]);
    });
});

describe("ClassificationDialog rename (CLD-09)", () => {
    it("CLD-09: opens with the given names and the fixed internal name", () => {
        const { field, element } = render({
            mode: "rename",
            internalName: "c_beta",
            initialNames: { "en-US": "Beta" },
        });

        expect(field("classification-name-en-US")?.value).toBe("Beta");
        expect(field("classification-name-nl-NL")?.value).toBe("");
        expect(field("classification-internal-name")?.value).toBe("c_beta");
        expect(field("classification-internal-name")?.readOnly).toBe(true);
        expect(element.textContent).toContain("The internal name cannot change");
    });

    it("CLD-09: Save hands back the stored internal name and the new names", () => {
        const { type, save, drafts } = render({
            mode: "rename",
            internalName: "c_beta",
            initialNames: { "en-US": "Beta", "nl-NL": "Bèta" },
        });

        type("classification-name-en-US", "Gamma");
        type("classification-name-nl-NL", "");
        save()?.click();

        expect(drafts).toEqual([{ name: "c_beta", names: { "en-US": "Gamma", "nl-NL": "" }, entityTypes: [] }]);
    });

    it("CLD-09: each opening starts again from the given names", () => {
        const { fixture, type, field } = render({
            mode: "rename",
            internalName: "c_beta",
            initialNames: { "en-US": "Beta" },
        });
        type("classification-name-en-US", "Draft");

        fixture.componentRef.setInput("active", false);
        fixture.detectChanges();
        fixture.componentRef.setInput("active", true);
        fixture.detectChanges();

        expect(field("classification-name-en-US")?.value).toBe("Beta");
    });

    it("CLD-09: an input change while the dialog is open leaves the person's edits alone", () => {
        const { fixture, element, type, field, save, drafts } = render({
            entityTypes: ["m4i_data_entity", "m4i_dataset"],
        });

        type("classification-name-en-US", "High risk");
        type("classification-internal-name", "risk_high");
        const types = element.querySelector<HTMLInputElement>("#editor-classification-input");
        if (types === null) {
            throw new Error("no entity types field");
        }
        types.value = "m4i_data_entity";
        types.dispatchEvent(new Event("input"));
        types.dispatchEvent(new KeyboardEvent("keyup", { key: "Enter" }));
        fixture.detectChanges();

        // The page re-reads while the dialog is open: the inputs change under it.
        fixture.componentRef.setInput("initialNames", { "en-US": "Beta", "nl-NL": "Bèta" });
        fixture.componentRef.setInput("initialEntityTypes", ["m4i_dataset"]);
        fixture.componentRef.setInput("entityTypes", ["m4i_data_entity", "m4i_dataset", "m4i_person"]);
        fixture.detectChanges();

        expect(field("classification-name-en-US")?.value).toBe("High risk");
        expect(field("classification-internal-name")?.value).toBe("risk_high");
        save()?.click();
        expect(drafts).toEqual([
            { name: "risk_high", names: { "en-US": "High risk" }, entityTypes: ["m4i_data_entity"] },
        ]);
    });
});

describe("ClassificationDialog shape (CLD-21)", () => {
    it("CLD-21: the wide modal, a General information grid, and an Applies to section naming its box", () => {
        const { fixture, element } = render();
        const modal = fixture.debugElement.query(By.directive(Modal)).componentInstance as Modal;
        const sections = [...element.querySelectorAll("section[data-section]")];

        expect(modal.size()).toBe("wide");
        expect(sections.map((section) => section.getAttribute("data-section"))).toEqual(["general", "types"]);
        expect(sections[0].querySelector("h3")?.textContent?.trim()).toBe("General information");
        expect(sections[0].classList).toContain("aurelius-classification-grid");
        expect(sections[0].querySelector("#classification-name-nl-NL")).not.toBeNull();
        expect(
            sections[0].querySelector(".aurelius-classification-full-row #classification-internal-name"),
        ).not.toBeNull();
        expect(sections[1].querySelector("h3")?.id).toBe("classification-entity-types-label");
        expect(sections[1].querySelector("input[role=combobox]")?.getAttribute("aria-labelledby")).toBe(
            "classification-entity-types-label",
        );
    });
});
