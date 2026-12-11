import { ChangeDetectionStrategy, Component, computed, effect, input, model, output, signal } from "@angular/core";
import { Modal } from "aurelius-atlas-ui";

import { SOURCE_LOCALE } from "../search/meta/classification-names.store";
import {
    deriveInternalName,
    internalNameProblem,
    languageName,
    type LocaleNames,
    nameProblems,
} from "./classification-form";

/** What a save hands the page (CLD-08, CLD-09). */
export interface ClassificationDraft {
    /** The internal name: derived or typed on create, the stored one on rename. */
    readonly name: string;
    /** The names by locale, as typed; an empty one stores no key (CLD-07). */
    readonly names: LocaleNames;
}

/**
 * The create and rename dialog (CLD-06..CLD-09): one name field per locale on
 * the ui-lib modal, with the English name required and the others falling back
 * (CLD-07), and on create the internal name derived from the English one
 * (CLD-08, DD-1004). The dialog checks and hands back a draft; the page saves
 * it, so the dialog owns no server state.
 */
@Component({
    imports: [Modal],
    selector: "aurelius-atlas-webapp-classification-dialog",
    templateUrl: "./classification-dialog.component.html",
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ClassificationDialog {
    /** Whether the dialog shows; the X, Cancel, Escape, and a save close it. */
    readonly active = model(false);

    /** Create a new classification, or rename an existing one (CLD-06). */
    readonly mode = input.required<"create" | "rename">();

    /** The locales offered, in order (CLD-06). */
    readonly locales = input.required<readonly string[]>();

    /** The names the fields open with, by locale (CLD-09); empty on create. */
    readonly initialNames = input<LocaleNames>({});

    /** The internal name being renamed (CLD-09); unused on create. */
    readonly internalName = input("");

    /** The names other classifications show in a locale, lower-cased (CLD-07). */
    readonly taken = input<(locale: string) => ReadonlySet<string>>(() => new Set());

    /** The names of every type definition, which a new internal name may not repeat (CLD-08). */
    readonly typeNames = input<ReadonlySet<string>>(new Set());

    /** Whether the page's save is under way: Save then waits. */
    readonly pending = input(false);

    /** The checked draft, when the person saves. */
    readonly saved = output<ClassificationDraft>();

    /** The locale every other language falls back to, the one field that is required (CLD-07). */
    protected readonly sourceLocale = SOURCE_LOCALE;

    /** The names as typed, by locale. */
    protected readonly names = signal<Record<string, string>>({});

    /** The internal name as typed, once the person edited it (CLD-08). */
    protected readonly typedInternal = signal<string | undefined>(undefined);

    /** The internal name a save sends: typed, else derived from the English name (CLD-08). */
    protected readonly internal = computed(() =>
        this.mode() === "rename"
            ? this.internalName()
            : (this.typedInternal() ?? deriveInternalName(this.names()[SOURCE_LOCALE] ?? "")),
    );

    /** Each name field's problem (CLD-07). */
    protected readonly problems = computed(() => nameProblems(this.names(), this.locales(), this.taken()));

    /** The internal name's problem, on create only (CLD-08). */
    protected readonly internalProblem = computed(() =>
        this.mode() === "create" ? internalNameProblem(this.internal(), this.typeNames()) : undefined,
    );

    /** Whether Save is offered (CLD-07, CLD-08). */
    protected readonly valid = computed(
        () => Object.keys(this.problems()).length === 0 && this.internalProblem() === undefined,
    );

    /** The English name as typed, the placeholder of an empty optional field (CLD-07). */
    protected readonly fallback = computed(() => (this.names()[SOURCE_LOCALE] ?? "").trim());

    /** The card's title (CLD-06). */
    protected readonly title = computed(() =>
        this.mode() === "create"
            ? $localize`:@@classifications.dialog.createTitle:New classification`
            : $localize`:@@classifications.dialog.renameTitle:Rename classification`,
    );

    /** The close control's accessible name. */
    protected readonly closeLabel = $localize`:@@classifications.dialog.close:Close`;

    constructor() {
        // Each opening starts from the caller's names (CLD-09) and forgets an
        // edited internal name, so a cancelled draft never leaks into the next.
        effect(() => {
            if (this.active()) {
                this.names.set({ ...this.initialNames() });
                this.typedInternal.set(undefined);
            }
        });
    }

    /**
     * A language's own name, for its field's label (CLD-06).
     * @param locale the locale
     * @returns the label
     */
    protected languageName(locale: string): string {
        return languageName(locale);
    }

    /**
     * Take a name field's typed value.
     * @param locale the field's locale
     * @param event the input event
     */
    protected setName(locale: string, event: Event): void {
        const value = (event.target as HTMLInputElement).value;
        this.names.update((names) => ({ ...names, [locale]: value }));
    }

    /**
     * Take the internal name's typed value (CLD-08): from now on it no longer
     * follows the English field.
     * @param event the input event
     */
    protected setInternal(event: Event): void {
        this.typedInternal.set((event.target as HTMLInputElement).value.trim());
    }

    /** Hand the checked draft to the page (CLD-08, CLD-09). */
    protected save(): void {
        if (!this.valid() || this.pending()) {
            return;
        }
        this.saved.emit({ name: this.internal(), names: { ...this.names() } });
    }

    /** Close without saving. */
    protected cancel(): void {
        this.active.set(false);
    }
}
