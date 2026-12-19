import { Injectable, LOCALE_ID, computed, inject, signal } from "@angular/core";
import { type AtlasClassificationDef, TypeDefsService } from "aurelius-atlas-data-access";

import { catalogueName } from "./type-display";

/** The prefix of the options that hold a classification's name per locale (CLD-01, DD-1002). */
export const DISPLAY_NAME_OPTION = "displayName.";

/** The locale whose stored name every other language falls back to, and the one a name is required in (CLD-07). */
export const SOURCE_LOCALE = "en-US";

/**
 * A classification's stored name in a locale (CLD-01): the value of its
 * `displayName.<locale>` option, or `undefined` when none is stored or the
 * stored one is blank.
 * @param definition the classification definition, if any
 * @param locale the locale, such as `nl-NL`
 * @returns the stored name, or `undefined`
 */
export function storedName(definition: AtlasClassificationDef | undefined, locale: string): string | undefined {
    const value = definition?.options?.[`${DISPLAY_NAME_OPTION}${locale}`]?.trim();

    return value === undefined || value === "" ? undefined : value;
}

/**
 * The tenant's classification definitions and the name each shows (CLD-02,
 * DD-1008): the stored name for the active locale, else the build-time
 * catalogue's (already in the active locale), else the stored English name,
 * else the raw name. The values stored and sent stay the raw name (EDT-16).
 *
 * Root-scoped: one answer for every screen, so a rename on the
 * Classifications page shows on the chips, the cards, and the tag box
 * without a reload. It reads the tenant's definitions once, on the first
 * {@link ensureLoaded}, and again on every {@link refresh}. It keeps one
 * tenant's answer, so it sits on the sign-out list (CLD-12, CCH-04) and
 * {@link clear} empties it.
 */
@Injectable({ providedIn: "root" })
export class ClassificationNamesStore {
    private readonly typedefs = inject(TypeDefsService);

    private readonly locale = inject(LOCALE_ID);

    private readonly stored = signal<readonly AtlasClassificationDef[]>([]);

    private readonly loadedOnce = signal(false);

    private readonly byName = computed(
        () => new Map(this.stored().map((definition) => [definition.name ?? "", definition] as const)),
    );

    private requested = false;

    /** The read generation: a clear drops the answer of a read started before it (CCH-04). */
    private generation = 0;

    /** The tenant's classification definitions, as last read. */
    readonly definitions = this.stored.asReadonly();

    /** Whether a read has answered since the page loaded, or since the last clear. */
    readonly loaded = this.loadedOnce.asReadonly();

    /** Read the definitions unless a read was already asked for since the page loaded (CLD-02). */
    ensureLoaded(): void {
        if (!this.requested) {
            this.refresh();
        }
    }

    /**
     * Read the definitions again (CLD-02): after a save or delete on the
     * Classifications page. A failed read keeps the last answer: the names
     * then fall back to the catalogue, which every screen can live with.
     */
    refresh(): void {
        this.requested = true;
        const generation = ++this.generation;
        this.typedefs.getTypedefs({ type: "CLASSIFICATION" }).subscribe({
            next: (answer) => {
                if (this.generation !== generation) {
                    return; // cleared while the read was in flight (CCH-04)
                }
                this.stored.set(answer.classificationDefs ?? []);
                this.loadedOnce.set(true);
            },
            error: () => {
                if (this.generation !== generation) {
                    return;
                }
                this.loadedOnce.set(true);
            },
        });
    }

    /**
     * The name a classification shows in a locale (CLD-02).
     * @param name the raw classification name
     * @param locale the locale to show it in; the active one by default
     * @returns the shown name
     */
    display(name: string, locale: string = this.locale): string {
        const definition = this.byName().get(name);

        return (
            storedName(definition, locale) ??
            (locale === this.locale ? catalogueName(name) : undefined) ??
            storedName(definition, SOURCE_LOCALE) ??
            name
        );
    }

    /**
     * Every name a classification answers to when someone types (CLD-17): the
     * raw name, its stored name in each language, and the catalogue's, so
     * the tag box finds it whatever language the person types in.
     * @param name the raw classification name
     * @returns the names, each once, in no promised order
     */
    searchNames(name: string): readonly string[] {
        const options = this.byName().get(name)?.options ?? {};
        const stored = Object.entries(options)
            .filter(([key]) => key.startsWith(DISPLAY_NAME_OPTION))
            .map(([, value]) => value.trim())
            .filter((value) => value !== "");
        const catalogue = catalogueName(name);

        return [...new Set([name, ...stored, ...(catalogue === undefined ? [] : [catalogue])])];
    }

    /** The stored definition of a classification name, if the last read had one. */
    definition(name: string): AtlasClassificationDef | undefined {
        return this.byName().get(name);
    }

    /**
     * Forget the tenant's definitions, so the next person signed in reads
     * their own (CLD-12, CCH-03). A read still in flight belongs to the person
     * who left and paints nothing (CCH-04).
     */
    clear(): void {
        this.generation++;
        this.stored.set([]);
        this.loadedOnce.set(false);
        this.requested = false;
    }
}
