import { HttpErrorResponse } from "@angular/common/http";
import { Injectable, computed, inject, signal } from "@angular/core";
import { AdminService, type AtlasClassificationDef, TypeDefsService } from "aurelius-atlas-data-access";
import { firstValueFrom, type Observable } from "rxjs";

import { ClassificationNamesStore, DISPLAY_NAME_OPTION, storedName } from "../search/meta/classification-names.store";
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
}

/** The answer `TYPE_HAS_REFERENCES` gives (CLD-10). */
const IN_USE_STATUS = 409;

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
            }))
            .sort((a, b) => a.shown.localeCompare(b.shown)),
    );

    /** The names of every type definition of the tenant, of any category (CLD-08). */
    readonly typeNames = this.allTypeNames.asReadonly();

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
            next: (headers) => this.allTypeNames.set(new Set(headers.flatMap((header) => header.name ?? []))),
            error: () => this.allTypeNames.set(new Set()),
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
     * Create a classification (CLD-08): the name, the names as options, and
     * no attributes, super types, or entity types.
     * @param name the internal name
     * @param names the names by locale
     * @returns whether it was created
     */
    create(name: string, names: LocaleNames): Promise<boolean> {
        const definition: AtlasClassificationDef = {
            name,
            options: optionsWithNames(undefined, names, this.locales, DISPLAY_NAME_OPTION),
            attributeDefs: [],
            superTypes: [],
            entityTypes: [],
        };

        return this.write(() => this.typedefs.createTypedefs({ classificationDefs: [definition] }));
    }

    /**
     * Rename a classification (CLD-09, DD-1003): the definition as read, with
     * only its `displayName.<locale>` options changed.
     * @param name the internal name
     * @param names the names by locale
     * @returns whether it was renamed
     */
    rename(name: string, names: LocaleNames): Promise<boolean> {
        const stored = this.names.definition(name);
        if (stored === undefined) {
            return Promise.resolve(false);
        }
        const definition: AtlasClassificationDef = {
            ...stored,
            options: optionsWithNames(stored.options, names, this.locales, DISPLAY_NAME_OPTION),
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
            await firstValueFrom(call(), { defaultValue: undefined });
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
 * The page's line for a failed write (CLD-10): "still in use" for 409, the
 * server's own `errorMessage` for any other client error, and a general line
 * for the rest, which the alerts drawer already reports (ALR-05).
 * @param error the failed call's error
 * @returns the message to show
 */
export function failureMessage(error: unknown): string {
    if (error instanceof HttpErrorResponse) {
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
