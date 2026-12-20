import { Injectable, inject, signal } from "@angular/core";
import { TypeAlias, TypeAliasesService } from "aurelius-atlas-data-access";
import { firstValueFrom } from "rxjs";

/**
 * The tenant's curated type alias vocabulary (7.73, TAL-02..TAL-05): the
 * aliases the admin panel manages and the entity editor offers. Root-scoped,
 * so the admin tab and the editor read one answer; it clears on sign-out
 * (CCH-04, DD-918).
 */
@Injectable({ providedIn: "root" })
export class TypeAliasesStore {
    private readonly service = inject(TypeAliasesService);

    private readonly stored = signal<readonly TypeAlias[]>([]);

    private readonly loadedOnce = signal(false);

    private requested = false;

    /** The read generation: a clear drops the answer of a read started before it (CCH-04). */
    private generation = 0;

    /** The tenant's aliases, sorted by base type and text (TAL-02). */
    readonly aliases = this.stored.asReadonly();

    /** Whether a read has answered since the page loaded, or since the last clear. */
    readonly loaded = this.loadedOnce.asReadonly();

    /** Read the aliases unless a read was already asked for since the page loaded. */
    ensureLoaded(): void {
        if (!this.requested) {
            this.refresh();
        }
    }

    /** Read the aliases again, after a create or delete. */
    refresh(): void {
        this.requested = true;
        const generation = ++this.generation;
        this.service.list().subscribe({
            next: (answer) => {
                if (this.generation !== generation) {
                    return;
                }
                this.stored.set(answer.aliases ?? []);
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
     * Add one alias to the vocabulary (TAL-03).
     * @param typeName the base entity type
     * @param alias the alias to add
     * @returns whether it was added
     */
    async create(typeName: string, alias: string): Promise<boolean> {
        try {
            await firstValueFrom(this.service.create(typeName, alias));
            this.refresh();

            return true;
        } catch {
            return false;
        }
    }

    /**
     * Rename one alias in the vocabulary (7.73, TAL-10).
     * @param guid the alias entry's GUID
     * @param newAlias the new alias text
     * @returns whether it was renamed
     */
    async rename(guid: string, newAlias: string): Promise<boolean> {
        try {
            await firstValueFrom(this.service.rename(guid, newAlias));
            this.refresh();

            return true;
        } catch {
            return false;
        }
    }

    /**
     * Remove one alias from the vocabulary (TAL-05).
     * @param guid the alias entry's GUID
     * @returns whether it was removed
     */
    async remove(guid: string): Promise<boolean> {
        try {
            await firstValueFrom(this.service.remove(guid));
            this.refresh();

            return true;
        } catch {
            return false;
        }
    }

    /** Empty the store, so the next person reads the door (CCH-04). */
    clear(): void {
        this.generation++;
        this.requested = false;
        this.stored.set([]);
        this.loadedOnce.set(false);
    }
}
