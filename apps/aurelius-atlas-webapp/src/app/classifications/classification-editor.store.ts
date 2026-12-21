import { Injectable, Injector, inject, signal } from "@angular/core";
import { toObservable } from "@angular/core/rxjs-interop";
import { AdminService, type AtlasClassificationDef, TypeDefsService } from "aurelius-atlas-data-access";
import { filter, firstValueFrom, type Observable } from "rxjs";

import { ClassificationNamesStore } from "../search/meta/classification-names.store";
import { LOCALES } from "../settings/locale-navigation.service";
import type { LocaleNames } from "./classification-form";
import {
    entityTypeNames,
    failureMessage,
    newClassificationDef,
    renamedClassificationDef,
    tagCounts,
} from "./classification-write";

/**
 * The routed classification editor's state (7.71): the type names and entity
 * types the dialog offers, the outcome of the last save, and the create and
 * rename writes. Provided by {@link ClassificationEditor}, so its state dies
 * with the modal.
 */
@Injectable()
export class ClassificationEditorStore {
    private readonly names = inject(ClassificationNamesStore);

    private readonly typedefs = inject(TypeDefsService);

    private readonly admin = inject(AdminService);

    private readonly injector = inject(Injector);

    private readonly namesLoaded = toObservable(this.names.loaded, { injector: this.injector });

    private readonly counts = signal<Readonly<Record<string, number>>>({});

    private readonly allTypeNames = signal<ReadonlySet<string>>(new Set());

    private readonly allEntityTypes = signal<readonly string[]>([]);

    private readonly failure = signal<string | undefined>(undefined);

    private readonly saving = signal(false);

    /** The locales the dialog offers, in order (CLD-06). */
    readonly locales: readonly string[] = LOCALES;

    /** The names of every type definition of the tenant, of any category (CLD-08). */
    readonly typeNames = this.allTypeNames.asReadonly();

    /** The entity types the field offers, each once, sorted by their shown name (CLD-19). */
    readonly entityTypes = this.allEntityTypes.asReadonly();

    /** The message of the last failed save, until the next one starts (CLD-20). */
    readonly error = this.failure.asReadonly();

    /** Whether a save or delete is under way. */
    readonly busy = this.saving.asReadonly();

    /**
     * How many entities carry the classification being edited (CLD-10): the
     * Delete button is disabled while this is above zero.
     * @param name the internal name
     * @returns the entity count
     */
    countOf(name: string): number {
        return this.counts()[name] ?? 0;
    }

    /** Read the type names, entity types, and entity counts the dialog offers (CLD-08, CLD-10, CLD-19). */
    load(): void {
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
        this.admin.metrics().subscribe({
            next: (metrics) => this.counts.set(tagCounts(metrics.data)),
            error: () => this.counts.set({}),
        });
    }

    /**
     * Create a classification (CLD-08, CLD-18).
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
     * Save an existing classification (CLD-09, CLD-18, DD-1003).
     * @param name the internal name
     * @param names the names by locale
     * @param entityTypes the entity types it is limited to; empty for every type
     * @returns whether it was saved
     */
    async rename(name: string, names: LocaleNames, entityTypes?: readonly string[]): Promise<boolean> {
        let stored: AtlasClassificationDef | undefined = this.names.definition(name);
        if (stored === undefined) {
            this.names.ensureLoaded();
            if (!this.names.loaded()) {
                await firstValueFrom(this.namesLoaded.pipe(filter((loaded) => loaded)), { defaultValue: false });
            }
            stored = this.names.definition(name);
        }
        if (stored === undefined) {
            return false;
        }
        const definition = renamedClassificationDef(stored, names, this.locales, entityTypes);

        return this.write(() => this.typedefs.updateTypedefs({ classificationDefs: [definition] }));
    }

    /**
     * Delete a classification (CLD-10). The server refuses one in use with
     * 409, and the dialog then says so.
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
            await firstValueFrom(call());
            this.names.refresh();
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
