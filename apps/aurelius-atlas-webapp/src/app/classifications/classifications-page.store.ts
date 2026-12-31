import { Injectable, computed, inject, signal } from "@angular/core";
import {
    type AtlasClassificationDef,
    type AtlasMetrics,
    type AtlasTypeDefHeader,
    ClassificationMetadataService,
    TypeDefsService,
} from "aurelius-atlas-data-access";
import { firstValueFrom, type Observable } from "rxjs";

import { ClassificationNamesStore, storedName } from "../search/meta/classification-names.store";
import { LOCALES } from "../settings/locale-navigation.service";
import type { LocaleNames } from "./classification-form";
import {
    entityTypeNames,
    failureMessage,
    newClassificationDef,
    renamedClassificationDef,
    tagCounts,
    takenNames,
} from "./classification-write";

/** One row of the page (CLD-05). */
export interface ClassificationRow {
    /** The internal name, never changed by a rename (DD-1003). */
    readonly name: string;
    /** The name the row shows in the active locale (CLD-02); the sort key. */
    readonly shown: string;
    /** The stored name per locale; a locale without one is absent (CLD-01). */
    readonly names: Readonly<Record<string, string>>;
    /** How many entities carry it, from `admin/metrics` (0 when absent). */
    readonly count: number;
    /** The entity types it is limited to, as stored; empty for every type (CLD-18). */
    readonly entityTypes: readonly string[];
}

/**
 * The Classifications page's state (CLD-05, CLD-08..CLD-10): the rows, the
 * entity counts, every type name (so a new internal name is checked against
 * them), and the outcome of the last save or delete. The definitions
 * themselves are the root {@link ClassificationNamesStore}'s, so a save here
 * refreshes the names every other screen shows (CLD-02). Provided by the
 * page, so its counts and messages die with it.
 */
@Injectable()
export class ClassificationsPageStore {
    private readonly names = inject(ClassificationNamesStore);

    private readonly typedefs = inject(TypeDefsService);

    private readonly metadata = inject(ClassificationMetadataService);

    private readonly headers = signal<readonly AtlasTypeDefHeader[]>([]);

    private readonly metrics = signal<AtlasMetrics | undefined>(undefined);

    private readonly counts = computed(() => tagCounts(this.metrics()?.data));

    private readonly failure = signal<string | undefined>(undefined);

    private readonly saving = signal(false);

    /** The locales the page and the dialog offer, in order (CLD-06). */
    readonly locales: readonly string[] = LOCALES;

    /** Whether the definitions have answered (CLD-05). */
    readonly loaded = this.names.loaded;

    /** The rows, sorted by their shown name in the active locale (CLD-05). */
    readonly rows = computed<readonly ClassificationRow[]>(() =>
        this.names
            .definitions()
            .filter((definition): definition is AtlasClassificationDef & { name: string } => !!definition.name)
            .map((definition) => ({
                name: definition.name,
                shown: this.names.display(definition.name),
                names: Object.fromEntries(
                    this.locales.flatMap((locale) => {
                        const name = storedName(definition, locale);
                        return name === undefined ? [] : [[locale, name]];
                    }),
                ),
                count: this.counts()[definition.name] ?? 0,
                entityTypes: definition.entityTypes ?? [],
            }))
            .sort((a, b) => a.shown.localeCompare(b.shown)),
    );

    /** The names of every type definition of the tenant, of any category (CLD-08). */
    readonly typeNames = computed(() => new Set(this.headers().flatMap((header) => header.name ?? [])));

    /** The entity types the field offers, each once, sorted by their shown name (CLD-19). */
    readonly entityTypes = computed(() => entityTypeNames(this.headers()));

    /** The message of the last failed save or delete, until the next one starts (CLD-10). */
    readonly error = this.failure.asReadonly();

    /** Whether a save or delete is under way. */
    readonly busy = this.saving.asReadonly();

    /** Read the definitions, the counts, and the type names (CLD-05). */
    load(): void {
        this.names.refresh();
        this.metadata.getMetrics().subscribe({
            next: (metrics) => this.metrics.set(metrics),
            error: () => this.metrics.set(undefined),
        });
        this.metadata.getTypedefHeaders().subscribe({
            next: (headers) => this.headers.set(headers),
            error: () => this.headers.set([]),
        });
    }

    /**
     * The names other classifications show in a locale, lower-cased, for
     * CLD-07's no-repeat rule.
     * @param locale the locale
     * @param except the classification being renamed, which may keep its own name
     * @returns the taken names
     */
    takenNames(locale: string, except?: string): ReadonlySet<string> {
        return takenNames(this.names.definitions(), (name, at) => this.names.display(name, at), locale, except);
    }

    /**
     * Create a classification (CLD-08, CLD-18): the name, the names as
     * options, the entity types chosen, and no attributes or super types.
     * @param name the internal name
     * @param names the names by locale
     * @param entityTypes the entity types it is limited to; empty for every type
     * @returns whether it was created
     */
    create(name: string, names: LocaleNames, entityTypes: readonly string[] = []): Promise<boolean> {
        const definition = newClassificationDef(name, names, this.locales, entityTypes);

        return this.write(() => this.typedefs.createTypedefs({ classificationDefs: [definition] }));
    }

    /**
     * Save an existing classification (CLD-09, CLD-18, DD-1003): the
     * definition as read, with its `displayName.<locale>` options and its
     * entity types changed. The server refuses a list that leaves a tagged
     * entity's type out (CLD-20).
     * @param name the internal name
     * @param names the names by locale
     * @param entityTypes the entity types it is limited to; empty for every type
     * @returns whether it was saved
     */
    rename(name: string, names: LocaleNames, entityTypes?: readonly string[]): Promise<boolean> {
        const stored = this.names.definition(name);
        if (stored === undefined) {
            return Promise.resolve(false);
        }
        const definition = renamedClassificationDef(stored, names, this.locales, entityTypes);

        return this.write(() => this.typedefs.updateTypedefs({ classificationDefs: [definition] }));
    }

    /**
     * Delete a classification (CLD-10). The server refuses one in use with
     * 409, and the page then says so.
     * @param name the internal name
     * @returns whether it was deleted
     */
    remove(name: string): Promise<boolean> {
        return this.write(() => this.typedefs.deleteTypedefByName(name));
    }

    /** Forget the last failure, when the person starts something new. */
    dismissError(): void {
        this.failure.set(undefined);
    }

    private async write(call: () => Observable<unknown>): Promise<boolean> {
        this.saving.set(true);
        this.failure.set(undefined);
        try {
            // The doors are HTTP calls, which always emit — a 204 delete emits
            // `null` — so an empty completion is not a success: `firstValueFrom`
            // rejects with `EmptyError` and the write reports its failure.
            await firstValueFrom(call());
            this.metadata.invalidateTypedefHeaders();
            this.metadata.invalidateMetrics();
            this.load();

            return true;
        } catch (error: unknown) {
            this.failure.set(failureMessage(error));

            return false;
        } finally {
            this.saving.set(false);
        }
    }
}
