import type { Meta, StoryObj } from "@storybook/angular";
import { expect, fireEvent, userEvent, within } from "storybook/test";
import { Modal } from "./modal.component";

/**
 * A dialog overlay with a content slot, opened and closed through its
 * exposed open()/close() methods — with a close button, a title and
 * confirm/cancel actions the caller supplies.
 */
const meta: Meta<Modal> = {
    component: Modal,
    title: "Modal",
};
export default meta;

type Story = StoryObj<Modal>;

const primaryTemplate = `
<aurelius-atlas-ui-modal #modal [active]="active" [showCloseButton]="showCloseButton">
    <ng-container modal-content>
        <figure class="image is-square">
            <img
                src="/assets/logo.jpg"
                alt="Modal Image"
            />
        </figure>
    </ng-container>
</aurelius-atlas-ui-modal>
<button class="button is-primary" (click)="modal.open()">Open Modal</button>
`;

const emptyTemplate = `
<aurelius-atlas-ui-modal #modal [active]="active" [showCloseButton]="showCloseButton"></aurelius-atlas-ui-modal>
<button class="button is-primary" (click)="modal.open()">Open Modal</button>
`;

const cardTemplate = `
<aurelius-atlas-ui-modal
    #modal
    [active]="active"
    [title]="title"
    [confirmLabel]="confirmLabel"
    [cancelLabel]="cancelLabel"
    [showCloseButton]="false"
>
    <ng-container modal-content>
        <p>Removing a branch cannot be undone.</p>
    </ng-container>
</aurelius-atlas-ui-modal>
<button class="button is-primary" (click)="modal.open()">Open Modal</button>
`;

/**
 * An image modal: the button opens it, the corner close button dismisses
 * it (the play() drives both).
 */
export const Primary: Story = {
    args: {
        active: false,
        showCloseButton: true,
    },
    render: (args) => ({
        props: args,
        template: primaryTemplate,
    }),
    play: async ({ canvasElement }) => {
        const canvas = within(canvasElement);
        await userEvent.click(canvas.getByRole("button", { name: "Open Modal" }));
        await expect(canvas.getByRole("img", { name: "Modal Image" })).toBeInTheDocument();
        await userEvent.click(canvas.getByRole("button", { name: "Close" }));
        await expect(canvas.queryByRole("img", { name: "Modal Image" })).toBeNull();
    },
};

/**
 * A confirm dialog: "Delete branch" with Delete and Cancel actions and no
 * corner close button.
 */
export const CardAnatomy: Story = {
    args: {
        active: false,
        title: "Delete branch",
        confirmLabel: "Delete",
        cancelLabel: "Cancel",
    },
    render: (args) => ({
        props: args,
        template: cardTemplate,
    }),
    play: async ({ canvasElement }) => {
        const canvas = within(canvasElement);
        await userEvent.click(canvas.getByRole("button", { name: "Open Modal" }));
        await expect(canvas.getByText("Delete branch")).toBeInTheDocument();
        await userEvent.click(canvas.getByRole("button", { name: "Cancel" }));
        await expect(canvas.queryByText("Delete branch")).toBeNull();
    },
};

const keptCardTemplate = `
<aurelius-atlas-ui-modal
    #modal
    [active]="active"
    title="Edit entity"
    ariaLabel="Close"
    size="wide"
    [backdropDismiss]="false"
>
    <nav modal-subhead class="tabs is-fullwidth story-editor-tabs" role="tablist">
        <ul>
            <li class="is-active">
                <button
                    type="button"
                    role="tab"
                    id="story-entity-tab"
                    tabindex="0"
                    aria-selected="true"
                    aria-controls="story-entity-pane"
                >
                    Entity
                </button>
            </li>
            <li>
                <button
                    type="button"
                    role="tab"
                    id="story-history-tab"
                    tabindex="-1"
                    aria-selected="false"
                    aria-controls="story-history-pane"
                >
                    History
                </button>
            </li>
        </ul>
    </nav>
    <div class="content">
        <div id="story-entity-pane" role="tabpanel" aria-labelledby="story-entity-tab">
            <p class="title is-6">Qualified name</p>
            <input class="input" value="cluster1.table1.column1" />
        </div>
        <div id="story-history-pane" role="tabpanel" aria-labelledby="story-history-tab" hidden></div>
    </div>
    <div modal-footer class="buttons is-right">
        <button type="button" class="button is-danger">Delete</button>
        <button type="button" class="button is-primary">Save</button>
    </div>
</aurelius-atlas-ui-modal>
`;

/**
 * The editor's card (UIC-45, UIC-46, DD-985/DD-986): the wide card the entity
 * editor asks for, with the tab pair in the subhead slot and the commit pair in
 * the foot, both outside the scrolling body. The play() pins the wide width,
 * the slot order, and that a scrim click keeps the card and its draft — only
 * the head's X closes it.
 */
export const WideCardKeepsOnScrim: Story = {
    args: { active: true },
    play: async ({ canvas, canvasElement }) => {
        const dialog = canvas.getByRole("dialog", { name: "Edit entity" });
        const card = dialog.querySelector<HTMLElement>(".modal-card");
        await expect(card?.classList.contains("is-wide")).toBe(true);
        // The wide card is the drawer panel's 44rem floor and it grows with
        // the screen, no further than the 60rem ceiling (UIC-46, DD-986,
        // DD-995, DD-1027). The unit spec pins the three declared lengths;
        // this is the browser, where they resolve to pixels and have to beat
        // Bulma's own sizing to do it. The rem is read rather than assumed, so
        // a theme that changes the root size cannot pass by luck, and the
        // runner's screen is read rather than assumed for the same reason.
        const rootRem = parseFloat(getComputedStyle(document.documentElement).fontSize);
        const viewport = window.innerWidth;
        const floor = 44 * rootRem;
        const growth = Math.min(viewport * 0.75, 60 * rootRem);
        const ceiling = Math.min(60 * rootRem, viewport - 2.5 * rootRem);
        const style = getComputedStyle(card!);
        // The two bounds resolve to their own pixels here, which is how the
        // rule beats Bulma's sizing on the card. The declared `width` string
        // is the unit spec's job (jsdom hands it back verbatim); in the browser
        // `getComputedStyle().width` is the *used* width, so it reads the clamp
        // of all three, not the 44rem floor on its own.
        await expect(parseFloat(style.minWidth)).toBeCloseTo(growth, 0);
        await expect(parseFloat(style.maxWidth)).toBeCloseTo(ceiling, 0);
        // The box obeys the three. The three are the clamp's floor, growth and
        // ceiling, so the used width lands between the floor and the ceiling.
        // On a screen at least 939px wide the three-quarter growth wins — the
        // roomier form the team asked for, which is what the editor opens at.
        const used = Math.max(growth, Math.min(ceiling, floor));
        await expect(parseFloat(style.width)).toBeCloseTo(used, 0);
        await expect(Math.round(card!.getBoundingClientRect().width)).toBe(Math.round(used));
        // The card paints its own surface (UIC-46, DD-986): Bulma paints only
        // the head, body and foot, so a bare child between them — the subhead
        // strip — would show the scrim through. The card fills it with the same
        // surface the head carries. This is the browser, where the token
        // resolves, so the pin compares the card to its own head (theme-agnostic).
        const head = card!.querySelector<HTMLElement>(".modal-card-head")!;
        await expect(getComputedStyle(card!).backgroundColor).toBe(getComputedStyle(head).backgroundColor);
        await expect(getComputedStyle(card!).backgroundColor).not.toBe("rgba(0, 0, 0, 0)");
        // The slots sit outside the scrolling body, in card order.
        await expect([...(card?.children ?? [])].map((child) => child.classList[0])).toEqual([
            "modal-card-head",
            "tabs",
            "modal-card-body",
            "modal-card-foot",
        ]);

        // The scrim is switched off: the draft survives the click (DD-985).
        // fireEvent dispatches straight to the scrim, whose centre point sits
        // under the card, so the pin cannot depend on hit-testing.
        fireEvent.click(canvasElement.querySelector<HTMLButtonElement>(".modal-background")!);
        await expect(canvas.getByRole("dialog", { name: "Edit entity" })).toBeInTheDocument();
    },
    render: () => ({
        template: keptCardTemplate,
        props: { active: true as boolean },
    }),
};

/** The modal with no content projected: an empty sheet. */
export const Empty: Story = {
    args: {
        active: false,
        showCloseButton: true,
    },
    render: (args) => ({
        props: args,
        template: emptyTemplate,
    }),
};
