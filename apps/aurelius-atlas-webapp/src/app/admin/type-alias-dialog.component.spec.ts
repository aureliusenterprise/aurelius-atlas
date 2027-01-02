import { TestBed } from "@angular/core/testing";
import { By } from "@angular/platform-browser";
import { Modal } from "aurelius-atlas-ui";

import { type TypeAliasDraft, TypeAliasDialog } from "./type-alias-dialog.component";

/**
 * The type alias create and edit dialog (7.73, TAL-10): the alias field, its
 * checks, the draft it hands back, and the hold-to-confirm Delete.
 */

function render(inputs: Record<string, unknown> = {}) {
    const fixture = TestBed.createComponent(TypeAliasDialog);
    fixture.componentRef.setInput("mode", "create");
    for (const [name, value] of Object.entries(inputs)) {
        fixture.componentRef.setInput(name, value);
    }
    fixture.componentRef.setInput("active", true);
    fixture.detectChanges();
    const element = fixture.nativeElement as HTMLElement;
    const drafts: TypeAliasDraft[] = [];
    fixture.componentInstance.saved.subscribe((draft) => drafts.push(draft));

    const field = () => element.querySelector<HTMLInputElement>("#type-alias-name");
    const type = (value: string) => {
        const input = field();
        if (input === null) {
            throw new Error("no alias field");
        }
        input.value = value;
        input.dispatchEvent(new Event("input"));
        fixture.detectChanges();
    };
    const selectType = (value: string) => {
        const select = element.querySelector<HTMLSelectElement>("aurelius-atlas-ui-select select");
        if (select === null) {
            throw new Error("no base type field");
        }
        const option = [...select.options].find((candidate) => candidate.textContent?.trim() === value);
        if (option === undefined) {
            throw new Error(`no base type option ${value}`);
        }
        select.value = option.value;
        select.dispatchEvent(new Event("change"));
        fixture.detectChanges();
    };
    const save = () =>
        [...element.querySelectorAll<HTMLButtonElement>("[modal-footer] button")].find((button) =>
            button.textContent?.includes("Save"),
        );

    return { fixture, element, drafts, field, type, selectType, save };
}

describe("TypeAliasDialog (7.73)", () => {
    it("7.73: a fresh dialog is clean and Save waits for a base type and alias", () => {
        const { element, save } = render({ typeNames: ["m4i_dataset"] });

        expect(save()?.disabled).toBe(true);
        expect(element.querySelector(".is-danger")).toBeNull();
        expect(element.textContent).not.toContain("An alias is required.");
    });

    it("7.73: choosing a base type does not mark the untouched alias as invalid", () => {
        const { selectType, element } = render({ typeNames: ["m4i_dataset"] });

        selectType("Dataset");

        expect(element.textContent).not.toContain("An alias is required.");
        expect(element.querySelector("#type-alias-name")?.classList.contains("is-danger")).toBe(false);
    });

    it("7.73: a blank alias shows its required error after the field is touched", () => {
        const { type, selectType, element } = render({ typeNames: ["m4i_dataset"] });

        selectType("Dataset");
        type("   ");

        expect(element.textContent).toContain("An alias is required.");
    });

    it("7.73: a duplicate alias is refused, ignoring case", () => {
        const { type, selectType, save, element } = render({
            typeNames: ["m4i_dataset"],
            takenFor: () => new Set(["kafka topic"]),
        });

        selectType("Dataset");
        type("Kafka Topic");

        expect(save()?.disabled).toBe(true);
        expect(element.textContent).toContain("Another type alias already has this name.");
    });

    it("7.73: counts Unicode code points at the alias length limit (DD-1052)", () => {
        const { type, selectType, save, element } = render({ typeNames: ["m4i_dataset"] });

        selectType("Dataset");
        type("a".repeat(199) + "😀");

        expect(save()?.disabled).toBe(false);
        expect(element.textContent).not.toContain("The alias must be at most 200 characters.");

        type("a".repeat(200) + "😀");

        expect(save()?.disabled).toBe(true);
        expect(element.textContent).toContain("The alias must be at most 200 characters.");
    });

    it("7.73: Save hands back the base type and trimmed alias", () => {
        const { type, selectType, save, drafts } = render({ typeNames: ["m4i_dataset"] });

        selectType("Dataset");
        type("  Kafka Topic  ");
        save()?.click();

        expect(drafts).toEqual([{ typeName: "m4i_dataset", alias: "Kafka Topic" }]);
    });

    it("7.73: edit mode opens with a disabled base type, the alias, and Delete", () => {
        const { field, element } = render({
            mode: "edit",
            initialTypeName: "m4i_dataset",
            initialAlias: "Kafka Topic",
            deleteShown: true,
        });

        const baseType = element.querySelector<HTMLInputElement>("#type-alias-type");
        expect(field()?.value).toBe("Kafka Topic");
        expect(baseType?.value).toBe("Dataset");
        expect(baseType?.disabled).toBe(true);
        expect(element.querySelector("button.aurelius-type-alias-delete")).not.toBeNull();
    });

    it("7.73: create mode shows no Delete button", () => {
        const { element } = render();

        expect(element.querySelector("button.aurelius-type-alias-delete")).toBeNull();
    });

    it("7.73: the modal is wide and keeps the draft on a background click", () => {
        const { fixture } = render();
        const modal = fixture.debugElement.query(By.directive(Modal)).componentInstance as Modal;

        expect(modal.size()).toBe("wide");
        expect(modal.backdropDismiss()).toBe(false);
    });

    it("WP-08: closing and reopening captures fresh inputs", () => {
        const { fixture, element, type, field, drafts } = render({ initialAlias: "Initial" });
        type("Cancelled draft");
        fixture.componentRef.setInput("active", false);
        fixture.detectChanges();

        expect(fixture.componentInstance.active()).toBe(false);
        expect(drafts).toEqual([]);

        fixture.componentRef.setInput("initialAlias", "Fresh");
        fixture.componentRef.setInput("active", true);
        fixture.detectChanges();

        expect(field()?.value).toBe("Fresh");
        expect(element.querySelector(".is-danger")).toBeNull();
    });

    it("WP-08: input changes while open do not reset the draft", () => {
        const { fixture, type, field } = render({ initialAlias: "Initial" });
        type("Edited");

        fixture.componentRef.setInput("initialAlias", "Fresh");
        fixture.detectChanges();

        expect(field()?.value).toBe("Edited");
    });
});
