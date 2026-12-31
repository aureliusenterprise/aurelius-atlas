import { Directive, effect, model, output } from "@angular/core";

/**
 * The lifecycle shared by draft dialogs: opening captures a fresh draft,
 * submission hands back the captured draft, and cancellation closes without
 * submitting it.
 */
@Directive()
export abstract class DialogSession<TDraft> {
    /** Whether the dialog shows; the X, Escape, and a save close it. */
    readonly active = model(false);

    /** The checked draft, when the person saves. */
    readonly saved = output<TDraft>();

    /** The dialog was dismissed without saving. */
    readonly cancelled = output<void>();

    constructor() {
        let previouslyActive = false;
        effect(() => {
            const active = this.active();
            if (active && !previouslyActive) {
                this.resetDraft();
            }
            previouslyActive = active;
        });
    }

    /** Start a session from the current inputs without discarding edits while open. */
    protected abstract resetDraft(): void;

    /** Capture a valid draft, or null when submission must wait. */
    protected abstract captureDraft(): TDraft | null;

    /** Hand the checked draft to the page. */
    protected save(): void {
        const draft = this.captureDraft();
        if (draft !== null) {
            this.saved.emit(draft);
        }
    }

    /** Close the dialog without saving and tell its owner it was cancelled. */
    protected onCancelRequested(): void {
        this.active.set(false);
        this.cancelled.emit();
    }
}
