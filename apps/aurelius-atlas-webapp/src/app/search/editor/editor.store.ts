import { Injectable, computed, signal } from "@angular/core";
import {
    type AtlasClassificationDef,
    type AtlasEntity,
    type AtlasEntityDef,
    type AtlasEnumDef,
    type AtlasRelationshipDef,
    type AtlasTypeDefHeader,
    type EntityView,
} from "aurelius-atlas-data-access";

import { nameDisplay } from "../meta/type-display";
import { TYPE_ICONS } from "../meta/type-icons";

import { type AlertNotice } from "../shared/alert-on-failure";
import { entityFromView } from "../shared/entity-from-view";
import type { AuditRestore } from "./history/audit-details";

/** The editor's mode, read off its own route segment (EDT-01, DD-325). */
export type EditorMode = "edit" | "create";

/** A picker row: the type name and the label to show (EDT-04). */
export type PickerType = { name: string; label: string };

/** What a conflict replaced (VDE-07, DD-610): the view held before it, and the stored one. */
export type ConflictEvent = { from: EntityView | null; to: EntityView };

/**
 * The editor drawer's store on the view doors (VDE-01..VDE-10, DD-608..DD-612):
 * the entity read the drawer owns (EDT-02, DD-322 kept — no shared store with
 * the screen underneath) now rides the read door (VDE-01, DD-608); the form's
 * type material comes from the for-type chain and three small slices, cached
 * by name (VDE-02, DD-611); the tag box starts at the view's own tags
 * (VDE-03 — the client's DD-326 filter retires); and a save is one door POST
 * (VDE-05, DD-609), whose conflict re-edits from the stored view (VDE-07,
 * DD-610). The delete stays Atlas's (VDE-11) — the door does not delete.
 *
 * The create seeds no temporary guid (VDE-05, DD-592): the draft carries the
 * qualified name the client generates, the body names no guid, and the
 * answer's view carries the server's (AVW-06) — the `guidAssignments` remap
 * of DD-325 retires.
 */
@Injectable()
export class EditorStore {
    /** The create-mode draft (VDE-05, DD-592): the type and the client's qualified name. */
    private readonly draft = signal<AtlasEntity | null>(null);

    /** The view's draft, kept as a computed so the view read and the draft stay apart. */
    private readonly viewedEntity = computed(() => {
        const view = this.view();

        return view === null ? null : entityFromView(view);
    });

    /** The editor's mode, set once by the route component from its route. */
    readonly mode = signal<EditorMode>("edit");

    /** The failures awaiting the screen's relay (DD-871), oldest first. */
    readonly failures = signal<readonly AlertNotice[]>([]);

    /**
     * The view the save merges onto (DD-608): the read door's answer, or — after
     * a conflict — the stored view the answer carried (VDE-07, DD-610). Null
     * before the read, on a failed read, and through create (the draft below).
     */
    readonly view = signal<EntityView | null>(null);

    /** The entity the editor renders (VDE-01, DD-608): the view's draft, or the create seed. */
    readonly entity = computed(() => this.viewedEntity() ?? this.draft());

    /** The create-mode type the picker chose (EDT-04), null before the pick. */
    readonly selectedTypeName = signal<string | null>(null);

    /** The classification names the tag box holds (EDT-05, VDE-03). */
    readonly chosen = signal<readonly string[]>([]);

    /** The entity type chain of the type being edited (VDE-02, AVW-11), through the door's client cache. */
    readonly chainDefs = signal<readonly AtlasEntityDef[]>([]);

    /** The classification defs the tag box offers (VDE-02, DD-611's slice). */
    readonly classificationDefs = signal<readonly AtlasClassificationDef[]>([]);

    /** The enum defs the form's enum fields read (VDE-02, DD-611's slice). */
    readonly enumDefs = signal<readonly AtlasEnumDef[]>([]);

    /** The relationship defs the pickers read the opposite end from, so a
     * parent-side picker can filter its search (RPS-07). */
    readonly relationshipDefs = signal<readonly AtlasRelationshipDef[]>([]);

    /** The entity typedef headers the create picker lists (VDE-02, TYR-08). */
    readonly entityHeaders = signal<readonly AtlasTypeDefHeader[]>([]);

    /** The conflict the component must re-seed from, or null (VDE-07, DD-610). */
    readonly conflict = signal<ConflictEvent | null>(null);

    /** Whether the entity read is in flight (EDT-02's loading line). */
    readonly loading = signal(false);

    /** Whether a save is in flight (the Save button's busy state). */
    readonly saving = signal(false);

    /** Whether a delete is in flight (the Delete button's busy state, EDT-19). */
    readonly deleting = signal(false);

    /** The attribute a restore write is in flight for (HST-11, DD-822), or
     * null. The name is what the pressed change-list line goes busy on, and
     * the one-write-at-a-time rule of the save and delete paths holds here too. */
    readonly restoring = signal<string | null>(null);

    /** The pair a restore re-read (HST-11): the view held before the write and
     * the stored one that answered it. The component merges them into the form
     * the way the save conflict does (VDE-07, DD-610) and then clears the
     * event. Null when nothing waits. */
    readonly reloaded = signal<ConflictEvent | null>(null);

    /** The restore whose write landed (HST-19, DD-958): the attribute and the
     * value that went back, published on a successful write and not on a
     * refusal. The shell reads it to fill the outcome line with both names and
     * to refresh the trail in place, and then clears it. It rides its own
     * event rather than {@link reloaded} because a restore that wrote well and
     * then lost its entity re-read still has to leave the tab current. Null
     * when nothing waits. */
    readonly restored = signal<AuditRestore | null>(null);

    /** Whether any write is in flight (finding 2): a save, a delete, or a
     * restore. The three write paths are mutually exclusive — a save or delete
     * pressed while a restore runs would race the restore's re-read and its
     * `restoring` flag — so every guard and both foot buttons read this one
     * computed. Declared after the three signals it reads (ORD-04). */
    readonly writing = computed(() => this.saving() || this.deleting() || this.restoring() !== null);

    /** The entity type the form renders (edit: the entity's, create: the pick). */
    readonly typeName = computed(() =>
        this.mode() === "create" ? this.selectedTypeName() : (this.entity()?.typeName ?? null),
    );

    /**
     * The chain's entity definitions by name (VDE-02): the walked type and its
     * supertypes, each typedef whole from the for-type door — enough for
     * `buildFields` and `buildRelationshipFields` to walk unchanged.
     */
    readonly entityDefsByName = computed(() => {
        const byName = new Map<string, AtlasEntityDef>();
        for (const def of this.chainDefs()) {
            if (def.name) {
                byName.set(def.name, def);
            }
        }

        return byName;
    });

    /** Every enum definition by name (EDT-03's enum lookup + values, VDE-02). */
    readonly enumsByName = computed(() => {
        const byName = new Map<string, AtlasEnumDef>();
        for (const def of this.enumDefs()) {
            if (def.name) {
                byName.set(def.name, def);
            }
        }

        return byName;
    });

    /**
     * The create-mode picker list (EDT-04 as scoped by MMS-07, VDE-02): only
     * the metamodel types — the entity typedef headers the icon map names — so
     * the base-model supertypes an author never creates directly (`Asset`,
     * `DataSet`, `Process`, `Referenceable`, …) and the scaffold types without
     * an icon (`m4i_referenceable`, `m4i_dq_score`) stay
     * out, as do the glossary types and the `__`-prefixed internals (EDT-04 kept;
     * the icon map is the metamodel boundary — ADR 068, MMS-05, DV-180).
     * Labelled by alias else the dictionary display name, sorted. Headers carry
     * no `displayName`, so the label is the `nameDisplay` of the name (DD-379
     * kept); the order is the labels' (DD-497): a picker a person reads is a
     * word list, so the rows sort by the text they show.
     */
    readonly pickerTypes = computed<readonly PickerType[]>(() => {
        const rows: PickerType[] = [];
        for (const header of this.entityHeaders()) {
            const name = header.name ?? "";
            if (name === "" || !Object.hasOwn(TYPE_ICONS, name)) {
                continue;
            }
            rows.push({ name, label: nameDisplay(name) });
        }

        return rows.sort((a, b) => a.label.localeCompare(b.label));
    });

    /**
     * The classification types the tag box offers (EDT-05, VDE-02, CLD-16):
     * the defs whose `entityTypes` include the entity's type or one of its
     * supertypes — the chain's own names answer the lineage (AVW-11) — and
     * those with no `entityTypes`, which apply to every type, as Atlas's
     * `AtlasClassificationType.canApplyToEntityType` reads an empty list;
     * minus the chosen ones.
     */
    readonly applicableClassifications = computed<readonly AtlasClassificationDef[]>(() => {
        const typeName = this.typeName();
        if (!typeName) {
            return [];
        }
        const lineage = new Set(
            this.chainDefs()
                .map((def) => def.name ?? "")
                .filter((name) => name !== ""),
        );
        const chosenNames = new Set(this.chosen());

        return this.classificationDefs().filter((def) => {
            if (!def.name || chosenNames.has(def.name)) {
                return false;
            }
            const applies = def.entityTypes ?? [];

            return applies.length === 0 || applies.some((type) => lineage.has(type));
        });
    });

    /** Mark the held failures shown ({@link alertOnFailure}, DD-871). */
    handled(): void {
        this.failures.set([]);
    }

    /** The component has re-seeded from the conflict (VDE-07): the event is spent. */
    conflictHandled(): void {
        this.conflict.set(null);
    }

    /** The component has merged the restore's re-read (HST-11): the event is spent. */
    restoreHandled(): void {
        this.reloaded.set(null);
    }

    /** The component has filled the outcome line and refreshed the trail for
     * the finished restore (HST-19): the event is spent. */
    restoredHandled(): void {
        this.restored.set(null);
    }

    /**
     * Add a classification tag (EDT-05, VDE-03): the box holds names — the
     * door's `classifications` key takes the full desired set of names.
     * @param typeName the classification type chosen in the box
     */
    addClassification(typeName: string): void {
        if (typeName === "" || this.chosen().includes(typeName)) {
            return;
        }
        this.chosen.update((tags) => [...tags, typeName]);
    }

    /**
     * Remove a classification tag (EDT-05).
     * @param typeName the tag to drop
     */
    removeClassification(typeName: string): void {
        this.chosen.update((tags) => tags.filter((tag) => tag !== typeName));
    }

    /**
     * Seed the create-mode entity (VDE-05, DD-592): the type and a uuid
     * `qualifiedName` the client generates (the server does not invent one).
     * No temporary guid rides (DD-325's seed retires): the save body names no
     * guid, and the answer's view carries the server's (AVW-06).
     * @param typeName the type the picker chose
     */
    beginCreate(typeName: string): void {
        this.selectedTypeName.set(typeName);
        this.draft.set({ typeName, attributes: { qualifiedName: crypto.randomUUID() } });
        this.chosen.set([]);
    }
    /** Hold one failure for the screen's relay (DD-871). */
    pushFailure(notice: AlertNotice): void {
        this.failures.update((held) => [...held, notice]);
    }
}
