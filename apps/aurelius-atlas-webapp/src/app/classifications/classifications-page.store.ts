import { HttpErrorResponse } from "@angular/common/http";
import { Injectable, computed, inject, signal } from "@angular/core";
import { AdminService, type AtlasClassificationDef, TypeDefsService } from "aurelius-atlas-data-access";
import { firstValueFrom, type Observable } from "rxjs";

import { ClassificationNamesStore, DISPLAY_NAME_OPTION, storedName } from "../search/meta/classification-names.store";
import { nameDisplay } from "../search/meta/type-display";
import { LOCALES } from "../settings/locale-navigation.service";
import { type LocaleNames, optionsWithNames } from "./classification-form";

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

/** The answer `TYPE_HAS_REFERENCES` gives (CLD-10). */
const IN_USE_STATUS = 409;

/**
 * The entity types the "Applies to" field offers (CLD-19): the data
 * dictionary's own, which people tag. Atlas's base types and the rest of the
 * model stay off the list.
 */
export const OFFERED_ENTITY_TYPES: ReadonlySet<string> = new Set([
    "m4i_data_domain",
    "m4i_data_entity",
    "m4i_data_attribute",
    "m4i_collection",
    "m4i_system",
    "m4i_person",
    "m4i_dataset",
    "m4i_field",
    "m4i_generic_process",
]);

/** The code of the server's refusal to leave a tagged entity's type out (CLD-20, DV-214). */
const ENTITY_TYPES_IN_USE = "AURELIUS-409-00-002";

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

    private readonly admin = inject(AdminService);

    private readonly counts = signal<Readonly<Record<string, number>>>({});

    private readonly allTypeNames = signal<ReadonlySet<string>>(new Set());

    private readonly allEntityTypes = signal<readonly string[]>([]);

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
    readonly typeNames = this.allTypeNames.asReadonly();

    /** The entity types the field offers, each once, sorted by their shown name (CLD-19). */
    readonly entityTypes = this.allEntityTypes.asReadonly();

    /** The message of the last failed save or delete, until the next one starts (CLD-10). */
    readonly error = this.failure.asReadonly();

    /** Whether a save or delete is under way. */
    readonly busy = this.saving.asReadonly();

    /** Read the definitions, the counts, and the type names (CLD-05). */
    load(): void {
        this.names.refresh();
        this.admin.metrics().subscribe({
            next: (metrics) => this.counts.set(tagCounts(metrics.data)),
            error: () => this.counts.set({}),
        });
        this.typedefs.getTypedefHeaders().subscribe({
            next: (headers) => {
                this.allTypeNames.set(new Set(headers.flatMap((header) => header.name ?? [])));
                this.allEntityTypes.set(entityTypeNames(headers));
            },
            error: () => {
                this.allTypeNames.set(new Set());
                this.allEntityTypes.set([]);
            },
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
        return new Set(
            this.names
                .definitions()
                .filter((definition) => definition.name && definition.name !== except)
                .map((definition) => this.names.display(definition.name ?? "", locale).toLowerCase()),
        );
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
        const definition: AtlasClassificationDef = {
            name,
            options: optionsWithNames(undefined, names, this.locales, DISPLAY_NAME_OPTION),
            attributeDefs: [],
            superTypes: [],
            entityTypes: [...entityTypes],
        };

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
        const definition: AtlasClassificationDef = {
            ...stored,
            options: optionsWithNames(stored.options, names, this.locales, DISPLAY_NAME_OPTION),
            entityTypes: entityTypes === undefined ? (stored.entityTypes ?? []) : [...entityTypes],
        };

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

/**
 * The entity count per classification name (CLD-05): `admin/metrics`'
 * `tag.tagEntities`, numbers only.
 * @param data the metrics' groups
 * @returns the counts by name
 */
export function tagCounts(data: Record<string, Record<string, unknown>> | null | undefined): Record<string, number> {
    const entities = data?.["tag"]?.["tagEntities"];
    if (entities === null || typeof entities !== "object") {
        return {};
    }

    return Object.fromEntries(
        Object.entries(entities as Record<string, unknown>).filter(
            (entry): entry is [string, number] => typeof entry[1] === "number",
        ),
    );
}

/**
 * The entity types the field offers (CLD-19): the tenant's `ENTITY` headers
 * among {@link OFFERED_ENTITY_TYPES}, each once, sorted by their shown name
 * (DD-128). A type the tenant has not loaded is not offered.
 * @param headers the typedef headers
 * @returns the names
 */
export function entityTypeNames(headers: readonly { name?: string | null; category?: string | null }[]): string[] {
    const names = new Set(
        headers
            .filter((header) => header.category === "ENTITY")
            .flatMap((header) => header.name ?? [])
            .filter((name) => OFFERED_ENTITY_TYPES.has(name)),
    );

    return [...names].sort((a, b) => nameDisplay(a).localeCompare(nameDisplay(b)) || a.localeCompare(b));
}

/**
 * The page's line for a failed write (CLD-10, CLD-20): "still in use" for a
 * delete's 409, "a tagged entity's type is left out" for the entity types', the
 * server's own `errorMessage` for any other client error, and a general line
 * for the rest, which the alerts drawer already reports (ALR-05).
 * @param error the failed call's error
 * @returns the message to show
 */
export function failureMessage(error: unknown): string {
    if (error instanceof HttpErrorResponse) {
        if (error.status === IN_USE_STATUS && error.error?.errorCode === ENTITY_TYPES_IN_USE) {
            return $localize`:@@classifications.admin.entityTypesInUse:Entities of a type this list leaves out carry this classification. Keep their types, or remove the classification from them first.`;
        }
        if (error.status === IN_USE_STATUS) {
            return $localize`:@@classifications.admin.inUse:This classification is still in use. Remove it from every entity first.`;
        }
        const server: unknown = error.error?.errorMessage;
        if (error.status >= 400 && error.status < 500 && typeof server === "string" && server !== "") {
            return server;
        }
    }

    return $localize`:@@classifications.admin.failed:The change could not be saved. Please try again.`;
}
