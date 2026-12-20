import { Injectable, inject, signal } from "@angular/core";

import { TypeAliasesStore } from "../search/meta/type-aliases.store";

/**
 * The routed type alias editor's state (7.73, TAL-10): the outcome of the
 * last save or delete. Provided by {@link TypeAliasEditor}, so its state dies
 * with the modal.
 */
@Injectable()
export class TypeAliasEditorStore {
    private readonly aliases = inject(TypeAliasesStore);

    private readonly failure = signal<string | undefined>(undefined);

    private readonly saving = signal(false);

    /** The message of the last failed save or delete, until the next one starts. */
    readonly error = this.failure.asReadonly();

    /** Whether a save or delete is under way. */
    readonly busy = this.saving.asReadonly();

    /**
     * Create a type alias (7.73, TAL-10).
     * @param typeName the base entity type
     * @param alias the alias text
     * @returns whether it was created
     */
    async create(typeName: string, alias: string): Promise<boolean> {
        return this.write(() => this.aliases.create(typeName, alias));
    }

    /**
     * Rename a type alias (7.73, TAL-10).
     * @param guid the alias entry's GUID
     * @param newAlias the new alias text
     * @returns whether it was renamed
     */
    async rename(guid: string, newAlias: string): Promise<boolean> {
        return this.write(() => this.aliases.rename(guid, newAlias));
    }

    /**
     * Delete a type alias (7.73, TAL-10).
     * @param guid the alias entry's GUID
     * @returns whether it was deleted
     */
    async remove(guid: string): Promise<boolean> {
        return this.write(() => this.aliases.remove(guid));
    }

    /** Forget the last failure, when the person starts something new. */
    dismissError(): void {
        this.failure.set(undefined);
    }

    private async write(call: () => Promise<boolean>): Promise<boolean> {
        this.saving.set(true);
        this.failure.set(undefined);
        try {
            const ok = await call();
            if (!ok) {
                this.failure.set(
                    $localize`:@@admin.typeAliases.failed:The alias could not be saved. Please try again.`,
                );
            }

            return ok;
        } finally {
            this.saving.set(false);
        }
    }
}
