import {
    ChangeDetectionStrategy,
    Component,
    DestroyRef,
    computed,
    ElementRef,
    effect,
    inject,
    input,
    Injector,
    signal,
    untracked,
    viewChild,
} from "@angular/core";
import { disabled, FieldTree, form, required, SchemaPathTree } from "@angular/forms/signals";
import { Router } from "@angular/router";

import { Holdable, Modal } from "aurelius-atlas-ui";
import { type EntityValidationResponse, type GovernanceVerdict, ViewEntityService } from "aurelius-atlas-data-access";

import { cardTypeAlias, isTypeAliasGuid, sameTypeAliasGuid } from "../shared/type-alias";
import { TypeAliasesStore } from "../meta/type-aliases.store";
import { entityFromView } from "../shared/entity-from-view";
import {
    type AuditAttributeChange,
    type AuditProseChange,
    type AuditRestore,
    restoreOf,
} from "./history/audit-details";
import { attributeLabels, attributeLabelsPlural } from "./attribute-labels";
import { alertOnFailure } from "../shared/alert-on-failure";
import { canWriteEntities } from "../shared/can-write-entities";
import { ClassificationCombobox } from "./classification-combobox.component";
import { EditorStore, type PickerType } from "./editor.store";
import { EditorCommands } from "./editor.commands";
import { AUDIT_RETRIEVE_LINE, AuditStore } from "./history/audit.store";
import { EntityFields } from "./entity-fields.component";
import { HistoryTab } from "./history/history-tab.component";
import { EntityRelationshipInput } from "./entity-relationship-input.component";
import { GovernanceLines } from "./governance-lines.component";
import { TypeField, type EditorTypeBadge } from "./type-field.component";
import { EntityWritten } from "../shared/entity-written";
import {
    type EditorField,
    type EditorLabels,
    type EditorValue,
    type EnumRow,
    type TypeAliasRow,
    type RelationshipField,
    type RelationshipPick,
    blockedRelationshipNames,
    buildFields,
    buildQualityGeneralFields,
    buildRelationshipFields,
    fieldLabel,
    mergeOntoEntity,
    mergeRelationshipsOntoEntity,
    seedRelationshipValues,
    toFormValues,
} from "./form-fields";
import { bodyFromEdits, picksAfterConflict, valuesAfterConflict } from "./view-as-entity";
import { QualityFields, QUALITY_FIELDS_RELATIONSHIP, QUALITY_TYPE_NAME, storedCheckKind } from "./quality-fields";
import { GovQualityFields, GOV_QUALITY_TYPE_NAME, storedGovCheckKind } from "./gov-quality-fields";
import { RealtimeService } from "../../realtime/realtime.service";

/** The drawer's pane (HST-01, DD-816): the entity form or the audit list. */
type EditorTab = "entity" | "history";

/**
 * The entity editor modal (EDT-01..EDT-08, DD-322, DD-985, DD-996): the routed
 * panel in its own `editor` aux outlet, beside the `drawer` outlet that carries
 * the reading panels (the AlertsPanel shape — the open state rides the URL,
 * dismissal navigates the outlet away), carried by the ui-lib modal in card
 * anatomy (7.64) and reached from the details pencil (`edit/:guid`) and the
 * search hero's `+` (`create`). The editor owns its entity read (EDT-02) and
 * shares no store with the screen underneath (DD-322).
 *
 * The form is generic: one control per attribute the entity's own definition
 * (plus its supertype chain) carries (EDT-03, DD-323); create mode picks the
 * type from a picker over the shipped entity typedefs (EDT-04) — the chosen
 * type rides the route (`create/<type>`, DD-330), so the picker stays
 * above the form as a field and a re-pick switches the type, re-seeding the
 * form. The footer is Save only (EDT-10 — the Delete is 7.9's, and there is
 * no Cancel: dismissal is the modal's X or Escape, and backdrop dismiss is
 * off (DD-985) so a stray click never discards the draft, EDT-01). Save
 * merges the form onto the entity, POSTs it, then replaces the
 * classifications through the one PUT (EDT-06, DD-326), and lands on the
 * entity's details screen.
 *
 * Since 7.24 the editor also carries the governance banner (EDT-23/EDT-24 as
 * amended by 12.7, DD-446/DD-498): the draft rides the validate-entity aux API
 * on open and after every change debounced 200 ms, and the answer's verdicts
 * render as lines under the control their attribute names — failures swallow
 * quietly.
 *
 * Since 7.35 the editor carries the legacy's Entity/History tab pair in edit
 * mode (HST-01, DD-816): the History pane lists the entity's newest audit
 * events, re-read from the Atlas v2 audit endpoint on every switch (HST-03,
 * DD-817), and the commit foot belongs to the Entity pane alone (HST-07).
 * Since 7.36 the pane scrolls the trail instead of capping it: the rows ride
 * the results list's infinite-scroll container and older pages ride the
 * endpoint's key cursor (HST-08, DD-820). Since 7.37 a state row opens to the
 * changes it made, diffed in the client from the two stored bodies the trail
 * already holds (HST-10, DD-821).
 */
@Component({
    imports: [
        ClassificationCombobox,
        EntityFields,
        EntityRelationshipInput,
        GovQualityFields,
        GovernanceLines,
        HistoryTab,
        Holdable,
        Modal,
        QualityFields,
        TypeField,
    ],
    providers: [EditorStore, EditorCommands, AuditStore],
    selector: "aurelius-atlas-webapp-entity-editor",
    templateUrl: "./entity-editor.component.html",
    styleUrl: "./entity-editor.component.scss",
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class EntityEditor {
    /** The tabs in display order — the pair the arrow keys walk. */
    private static readonly TAB_ORDER: readonly EditorTab[] = ["entity", "history"];

    private readonly router = inject(Router);

    /** The write-tick bus (DD-327, DD-803): the code that performs a save
     * or a delete fires its outcome here, heard to fill the outcome line
     * (LR-005, WFE-01 — never inferred from the alerts store, DD-802). */
    private readonly entityWritten = inject(EntityWritten);

    private readonly realtime = inject(RealtimeService);

    private readonly views = inject(ViewEntityService);

    private draftEdited = false;

    /** The tenant's curated aliases for the editor's type alias field. */
    private readonly typeAliasesStore = inject(TypeAliasesStore);

    /** The quality form, once the quality-mode branch renders it (EDT-25,
     * DD-477). The drawer owns the Save button, so it reads the child's
     * validity and draft body and hands it the engine's verdict line. */
    private readonly qualityForm = viewChild(QualityFields);

    /** The governance form, once the governance-mode branch renders it
     * (EDT-41, DD-1019). The drawer owns the Save button, so it reads the
     * child's validity and draft body and hands it the engine's verdict line. */
    private readonly govQualityForm = viewChild(GovQualityFields);

    /** The verdicts of the last validation (EDT-23 as amended by 12.7). */
    private readonly validation = signal<EntityValidationResponse | null>(null);

    /** Whether the open-time validation fired — only the first round is
     * undebounced, the legacy's entityDetails-vs-valueChanges split. */
    private validatedOpen = false;

    /** The rendered type the last open round validated (EDT-23): a type
     * switch is a new open, so the next round validates immediately. */
    private validatedType: string | null = null;

    /** Every field label the catalogue names (EDT-33): one localized string
     * per attribute the shipped metamodel can render (7-33, DD-722). */
    private readonly labels: EditorLabels = attributeLabels();

    /** The plural labels for the pickers that read singular on one form and
     * plural on another (EDT-34 as amended, DD-1026). */
    private readonly pluralLabels: EditorLabels = attributeLabelsPlural();

    private readonly injector = inject(Injector);

    /** The write-bus sequence last consumed — a tick from an earlier drawer
     * is not this editor's outcome (LR-005). */
    private initialWriteSeq = this.entityWritten.latest()?.seq ?? 0;

    /** The field-set signature the last build used (the rebuild guard). */
    private builtSignature = "";

    /** The Entity tab button, so an arrow-key switch carries focus (the
     * markdown field's roving-tabindex pattern, UIC-26). */
    private readonly entityTabRef = viewChild<ElementRef<HTMLButtonElement>>("entityTab");

    /** The History tab button. */
    private readonly historyTabRef = viewChild<ElementRef<HTMLButtonElement>>("historyTab");

    /** The quality rule's verdict line (EDT-28): the engine's refusal reason,
     * or the generic "could not check" line when the validate call itself
     * failed. It rides the drawer's one notification (EDT-07's place at the
     * top of the form, DD-1017), never a box of the rule section's own; an
     * edit in either half clears it, and the next Save re-arms it. */
    private readonly qualityVerdict = signal<string | null>(null);

    /** The generic line for a validate call that failed on transport or a
     * non-2xx (EDT-28): a rule never saves unchecked. */
    private readonly couldNotCheckLine = $localize`:@@search.components.editor.dataQualityRule.couldNotCheck:The rule could not be checked against the server. Try again.`;

    /** The modal's open state — true for the panel's whole life (EDT-01). */
    readonly active = signal(true);

    /** The route's `:guid` (edit mode) — the editor reads its own entity. */
    readonly guid = input("");

    /** The route's `editorMode` data. */
    readonly editorMode = input<"create" | "edit">();

    /** The route's `:type` (create mode, DD-330) — "" before the first pick. */
    readonly type = input<string | undefined>(undefined);

    protected readonly editorDisabled = computed(() => this.state.entity()?.status === "DELETED");

    protected readonly remoteChange = signal<"update" | "delete" | null>(null);

    protected readonly isCreate = computed(() => (this.editorMode() ?? "edit") === "create");

    protected readonly state = inject(EditorStore);

    protected readonly commands = inject(EditorCommands);

    /** The aliases for the entity's base type, with GUIDs as their saved values. */
    protected readonly typeAliases = computed(() => {
        const applicableTypes = new Set(this.state.chainDefs().map((definition) => definition.name ?? ""));
        return this.typeAliasesStore
            .aliases()
            .filter((entry) => applicableTypes.has(entry.typeName))
            .map((entry) => ({ guid: entry.guid, alias: entry.alias }));
    });

    /** The History trail's read store (HST-03..HST-10, DD-872): the drawer
     * opens it on a History visit and hands it to the tab. */
    protected readonly trail = inject(AuditStore);

    /** Whether a Save was attempted — shows the notification (EDT-07). */
    protected readonly saveAttempted = signal(false);

    /** Whether the notification's X hid it — until the next Save (DD-331). */
    protected readonly notificationDismissed = signal(false);

    /** The drawer's pane (HST-01, DD-816): the form or the audit list. */
    protected readonly tab = signal<EditorTab>("entity");

    /** The route's `:type` (create mode, DD-330) — "" before the first pick. */
    protected readonly routeType = computed(() => this.type() ?? "");

    /** The fields the form renders (EDT-03), from the store's typedefs. A
     * quality rule answers only its two shared fields (EDT-27, DD-1017) —
     * the rule's own controls live in the quality form's section — so the
     * general section, its grid, and its save merge read one field set for
     * every type, the type field's top row included. */
    protected readonly fields = computed(() => {
        const typeName = this.state.typeName();
        const defs = this.state.entityDefsByName();
        const def = typeName ? defs.get(typeName) : undefined;
        if (!def) {
            return [];
        }

        return this.qualityMode() || this.govQualityMode()
            ? buildQualityGeneralFields(def, defs, this.state.enumsByName(), this.labels)
            : buildFields(def, defs, this.state.enumsByName(), this.labels);
    });

    // The form trio sits below `fields` on purpose: `form()` compiles the
    // schema eagerly, and the schema pass reads the field set (DD-354).

    /** The form's values, one slot per field — the model {@link form} reads
     * (EDT-02's seed, EDT-06's source, DD-354). */
    protected readonly values = signal<Record<string, EditorValue>>({});

    /** The signal form over {@link values}. A field-set rebuild replaces it
     * (EDT-03) so a type switch also clears the touched/dirty state, the way
     * the rebuilt group used to (DD-354). */
    protected readonly form = signal(this.newForm());

    /** The relationship pickers the form renders (EDT-13, DD-338), from the
     * def's `relationshipAttributeDefs` and its supertype chain. The
     * relationship defs ride along so a parent-side picker is recognised and
     * can filter its search (RPS-07). */
    protected readonly relationshipFields = computed(() => {
        const typeName = this.state.typeName();
        const defs = this.state.entityDefsByName();
        const def = typeName ? defs.get(typeName) : undefined;

        return def
            ? buildRelationshipFields(def, defs, this.labels, this.state.relationshipDefs(), this.pluralLabels)
            : [];
    });

    /** The picker values the form holds (EDT-15's seed, EDT-14's edits). They
     * ride their own signal, not the form model: a picker's value is a chip
     * list the save merges separately (EDT-16), not an attribute field. */
    protected readonly relationshipValues = signal<ReadonlyMap<string, readonly RelationshipPick[]>>(new Map());

    /**
     * Whether the form is the quality rule form (EDT-25, DD-477): the type is
     * the rule type and the rule is a vocabulary one — create mode always,
     * edit mode when the entity names a `dqcheckkind`. A legacy rule without
     * the kind stays in the generic form (EDT-29, DD-492): the quality form
     * offers only kinds, and converting one is a human act, not a rewrite.
     */
    protected readonly qualityMode = computed(
        () =>
            this.state.typeName() === QUALITY_TYPE_NAME &&
            (this.isCreate() || storedCheckKind(this.state.entity()) !== ""),
    );

    /**
     * Whether the form is the governance rule form (EDT-41, DD-1019): the type
     * is the governance rule type and the rule is a vocabulary one — create
     * mode always, edit mode when the entity names a `dqcheckkind`. A legacy
     * rule without the kind stays in the generic form (EDT-45): the
     * governance form offers only kinds, and converting one is a human act,
     * not a rewrite.
     */
    protected readonly govQualityMode = computed(
        () =>
            this.state.typeName() === GOV_QUALITY_TYPE_NAME &&
            (this.isCreate() || storedGovCheckKind(this.state.entity()) !== ""),
    );

    /**
     * The pickers the template renders: the whole relationship set, or (in
     * quality mode, EDT-25) the rule's own `fields` end alone — the derived
     * typedefs also carry the DataSet/Referenceable lineage ends, which the
     * rule form has no business editing.
     */
    protected readonly renderedRelationshipFields = computed(() => {
        const all = this.relationshipFields();

        return this.qualityMode() || this.govQualityMode()
            ? all.filter((field) => field.name === QUALITY_FIELDS_RELATIONSHIP)
            : all;
    });

    /** The pickers the parent choice blocks right now (PME-10, DD-751): the
     * pure rule of `form-fields.ts` (WFE-04, DD-806) over the fields and the
     * current picker values — a filled member of a parent group blocks its
     * empty siblings, and holds nothing itself. */
    protected readonly blockedRelationships = computed<ReadonlySet<string>>(() =>
        blockedRelationshipNames(this.relationshipFields(), this.relationshipValues()),
    );

    /** The classification box's applicable type names (EDT-05): the defs the
     * chain answers, minus the chosen ones (VDE-02) — the combobox filters
     * and renders them, the store owns the chosen set (WFE-03, DD-804). */
    protected readonly suggestions = computed(() =>
        this.state.applicableClassifications().map((def) => def.name ?? ""),
    );

    /** Whether the Entity/History tab pair renders (HST-01): edit mode only.
     * A create has no entity, so it has no audit trail to show. */
    protected readonly tabsShown = computed(() => !this.isCreate());

    /**
     * Edit mode's static type badge (EDT-04, DD-330): the type never changes
     * there, so the field shows the entity's type instead of a picker. The
     * drawer answers it off the stored entity (null in create mode — where the
     * entity is a seeded draft, not a read — and until the read names a type);
     * {@link TypeField} resolves the display name and the icon (DD-379, DD-378)
     * and paints the shared type-name part in the details header's shape
     * (MMS-09, DD-721).
     */
    protected readonly typeBadge = computed<EditorTypeBadge | null>(() => {
        if (this.isCreate()) {
            return null;
        }
        const entity = this.state.entity();
        const typeName = entity?.typeName ?? "";
        if (entity === null || typeName === "") {
            return null;
        }
        const view = this.state.view();
        const stored = entity.attributes?.["typeAlias"];
        const resolved = this.typeAliases().find((entry) => sameTypeAliasGuid(entry.guid, stored as string))?.alias;
        // A raw GUID stays hidden until the vocabulary and type chain have answered. Once they have,
        // an absent entry is legacy display text under DD-1049, not an unresolved GUID to hide.
        const vocabularyReady = this.typeAliasesStore.loaded() && this.state.chainDefs().length > 0;
        const legacyStored =
            typeof stored === "string" &&
            stored !== "" &&
            (!isTypeAliasGuid(stored) || (vocabularyReady && resolved === undefined))
                ? stored
                : undefined;
        const alias = resolved || (view === null ? undefined : cardTypeAlias(view)) || legacyStored;
        return { typeName, alias };
    });

    /** Whether a create type switch is in flight (the form's loading slot). */
    protected readonly typeSwitching = computed(
        () => this.isCreate() && this.routeType() !== "" && this.state.selectedTypeName() !== this.routeType(),
    );

    /** Whether the form renders: create once a type is seeded (not mid-
     * switch), edit once the read answered (EDT-02's loading line). */
    protected readonly formVisible = computed(() =>
        this.isCreate()
            ? this.state.typeName() !== null && !this.typeSwitching()
            : !this.state.loading() || this.state.entity() !== null,
    );

    /**
     * Whether the type field takes the general section's whole first row
     * (EDT-40, DD-991): create mode, when the section holds no plain
     * attribute field to sit beside it. The team's note on the mockup's
     * create shape — a lone half-width picker reads as a mistake — so the
     * picker spans both columns whenever it is alone: on the bare route
     * (no type yet, EDT-04), during a type switch (the fields un-mount
     * while the picker survives, DD-330), and for a type whose
     * attributes all stay out of the editor (EDT-37). Once the plain fields
     * render, the picker shares its row with the Name field — the mockup's
     * top row. A quality rule rides the same rule: its two shared fields
     * (EDT-27, DD-1017) bring the picker back to the half row beside Name.
     * The edit-mode badge never asks to grow: the type always
     * exists to badge once the read answers, so fields ride beside it.
     */
    protected readonly typeFieldFullRow = computed(
        () => this.isCreate() && (!this.formVisible() || this.fields().length === 0),
    );

    protected readonly modalTitle = computed(() => (this.isCreate() ? this.createTitle : this.editTitle));

    /** Whether the form currently fails its rules (EDT-07) — read through the
     * field-state signals, not the old FormGroup's `invalid` (DD-354). */
    protected readonly formInvalid = computed(() => this.form()().invalid());

    /** The classification box's chip tooltips (UIC-16) by name: the defs'
     * descriptions, read off the classification slice (VDE-02, DD-612). */
    protected readonly classificationTooltips = computed<Record<string, string | undefined>>(() =>
        Object.fromEntries(
            this.state.classificationDefs().map((def) => [def.name ?? "", def.description ?? undefined]),
        ),
    );

    protected readonly closeLabel = $localize`:@@components.modal.close:Close`;

    protected readonly refreshLabel = $localize`:@@editor.refresh:Refresh`;

    protected readonly remoteUpdateLine = $localize`:@@editor.remoteUpdate:This entity changed in another session.`;

    protected readonly remoteRefreshWarning = $localize`:@@editor.remoteRefreshWarning:Refreshing replaces your unsaved edits.`;

    protected readonly editTitle = $localize`:@@search.editEntity.editEntity:Edit entity`;

    protected readonly createTitle = $localize`:@@search.createEntity.newEntity:Create new entity`;

    protected readonly deleteLabel = $localize`:@@search.components.editor.delete:Delete`;

    protected readonly saveLabel = $localize`:@@search.components.editor.save:Save`;

    protected readonly nameRequired = $localize`:@@search.components.editor.attribute.nameRequired:Name is required.`;

    protected readonly notificationLine = $localize`:@@search.components.editor.attribute.notification:This entity can't be saved because one or more required fields are missing.`;

    protected readonly loadingLine = $localize`:@@search.services.entityDetails.retrieve:Retrieving the entity details`;

    /** The History pane's loading line (HST-05): the same const the trail's
     * failure alert uses (one key for both states, DD-872). */
    protected readonly auditRetrieveLine = AUDIT_RETRIEVE_LINE;

    protected readonly savingLine = $localize`:@@search.services.entityUpdate.save:Saving the entity`;

    protected readonly deletingLine = $localize`:@@search.services.entityDelete.delete:Deleting the entity`;

    /** Whether the token may write (EDT-09) — the Delete's gate (EDT-19). */
    protected readonly canWrite = canWriteEntities();

    /**
     * Whether the Delete shows (EDT-19): an existing entity (edit mode —
     * create has no guid to delete) that the token may write. The reference
     * gates the same two ways (role, and a guid that is not a create's
     * temporary negative one).
     */
    protected readonly deleteShown = computed(() => !this.isCreate() && this.canWrite());

    /**
     * The Delete's hold, in seconds (EDT-19): the reference's hold-to-delete
     * counts three. The same value rides the directive's `holdFor`, the
     * ring's CSS animation duration (`--aurelius-hold-duration`), and the
     * tooltip's number, so the drawing, the clock, and the words can never
     * drift apart. Typed `number`, not the literal, so the tooltip's
     * singular/plural choice (the legacy rule, DD-351) compiles for any
     * count and marks both bridge keys.
     */
    protected readonly deleteHoldSeconds: number = 3;

    /**
     * The Delete's hold instruction (EDT-19, DD-351): the vendored
     * `holdable.tooltip.*` pair, single or plural by the hold's seconds —
     * the legacy directive's own rule. The caller carries it (DD-348 keeps
     * the directive paint- and text-free) as the button's native tooltip.
     */
    protected readonly deleteTooltip =
        this.deleteHoldSeconds === 1
            ? $localize`:@@holdable.tooltip.single:Hold for ${this.deleteHoldSeconds}:seconds: second`
            : $localize`:@@holdable.tooltip.plural:Hold for ${this.deleteHoldSeconds}:seconds: seconds`;

    /** The foot's status line: whichever write is in flight names itself. */
    protected readonly busyLine = computed(() => (this.state.deleting() ? this.deletingLine : this.savingLine));

    /**
     * The loading line's text (LR-002): the live region above the form is
     * always mounted — only its text comes and goes — so a screen reader
     * already watches a region before the line lands in it, instead of one
     * created and filled in the same frame.
     */
    protected readonly loadingText = computed(() =>
        this.state.loading() && this.state.entity() === null ? this.loadingLine : "",
    );

    /**
     * The commit outcome (LR-005): the save/delete success paths fill the
     * editor's persistent status line just before they navigate away, so
     * the outcome is said aloud and not only acted on.
     */
    protected readonly outcomeLine = signal("");

    /** Whether the last Save lost the version race (VDE-07, DD-610): one
     * line above the form says the entity changed since it opened — no
     * alert, no error page (DD-591's reload-and-reedit path). */
    protected readonly conflictShown = signal(false);

    /** The conflict line (VDE-07): the drawer stays open, the edits stay,
     * and a second Save carries the stored version. */
    protected readonly conflictLine = $localize`:@@search.components.editor.conflict:This entity changed since you opened it. Your edits are kept — save again to write them over the stored version.`;

    protected readonly savedLine = $localize`:@@search.components.editor.saved:Entity saved`;

    protected readonly deletedLine = $localize`:@@ENTITY_DELETE:Entity deleted`;

    constructor() {
        this.commands.loadSlices();

        effect(() => {
            if (this.fields().some((field) => field.kind === "typeAlias")) {
                this.typeAliasesStore.ensureLoaded();
            }
        });

        // EditorStore's held failures reach the drawer through the shared
        // relay (DD-871): the one place this drawer's store alerts.
        alertOnFailure(this.state);

        // The trail's held failures reach the drawer through the same shared
        // relay (DD-871, DD-872): the tab's store alerts through the shell.
        alertOnFailure(this.trail);

        effect(() => {
            this.state.mode.set(this.editorMode() ?? "edit");
        });

        const releaseDraftProtection = this.realtime.protect(
            () => this.guid(),
            () => this.draftDirty(),
        );
        inject(DestroyRef).onDestroy(releaseDraftProtection);

        effect(() => {
            const event = this.realtime.event();
            const guid = this.guid();
            if (event === null || guid === "" || !event.guids.includes(guid)) {
                return;
            }
            this.remoteChange.set("update");
            this.refreshRemoteEntity();
        });

        effect(() => {
            const guid = this.guid();
            if (!this.isCreate() && guid) {
                this.commands.loadEntity(guid);
            }
        });

        effect(() => {
            const typeName = this.state.typeName();
            if (typeName !== null) {
                this.commands.loadChain(typeName);
            }
        });

        effect(() => {
            const type = this.routeType();
            if (this.isCreate() && type !== "" && this.state.selectedTypeName() !== type) {
                this.state.beginCreate(type);
            }
        });

        // (Re)build the form when the field set changes: create at the type
        // pick or switch, edit once the entity and the typedefs have both
        // answered. The type names the signature (DD-330) so a switch to a
        // field-less type still drops the old form. The model and the form
        // are both replaced, so the touched/dirty state clears with the old
        // field set (DD-354). The pickers re-seed from the entity here too
        // (EDT-15).
        effect(() => {
            const signature = `${this.state.typeName() ?? ""}|${this.fields()
                .map((field) => `${field.name}:${field.kind}`)
                .join(",")}`;
            if (signature !== this.builtSignature) {
                this.builtSignature = signature;
                this.draftEdited = false;
                this.values.set(this.seedValues());
                // `form()` builds its own management effects, which Angular
                // forbids inside a reactive context. The schema's reads need
                // no tracking either — the signature above already names the
                // field set (DD-354).
                untracked(() => this.form.set(this.newForm()));
                const seeded = new Map(
                    Object.entries(seedRelationshipValues(this.state.entity() ?? {}, this.relationshipFields())),
                );
                this.relationshipValues.set(seeded);
            }
        });

        // The write's outcome (LR-005, WFE-01, WFE-02): the store fires the
        // write tick with its outcome (DD-327, DD-803) just before it
        // navigates, so the tick is the success signal that reaches the
        // drawer before its view goes away — a refusal rides no tick, so
        // nothing fills the line and the alerts carry the refusal. The
        // sequence guard skips a tick from an earlier drawer. The outcome
        // arrives as data (WFE-01): a reworded delete or save line changes
        // no outcome (DD-802).
        effect(() => {
            const latest = this.entityWritten.latest();
            if (latest && latest.seq > this.initialWriteSeq) {
                this.initialWriteSeq = latest.seq;
                this.outcomeLine.set(latest.outcome === "deleted" ? this.deletedLine : this.savedLine);
            }
        });

        // The conflict's re-edit (VDE-07, DD-610): the store already moved
        // the base to the stored view and re-seeded the tag box; here every
        // control and picker the person never touched answers the stored
        // value, and every one they changed keeps their value — the value
        // comparison runs against the seed the old view gave (the signal
        // form exposes no dirty flag). The line says the entity changed
        // since it opened; the next Save rides the stored updateTime
        // because the body now merges onto the new base. A lost race is
        // not a mistake: no touched marking, no alert (DD-591).
        effect(() => {
            const event = this.state.conflict();
            if (event === null) {
                return;
            }
            this.values.set(valuesAfterConflict(event.from, event.to, this.fields(), this.values()));
            this.relationshipValues.set(
                picksAfterConflict(event.from, event.to, this.relationshipFields(), this.relationshipValues()),
            );
            this.conflictShown.set(true);
            untracked(() => this.state.conflictHandled());
        });

        // The restore's re-read (HST-11, DD-822): the store already moved the
        // base to the stored view, and the merge here is the conflict's (VDE-07,
        // DD-610) — the control the person never touched answers the restored
        // value, and the one they touched keeps its value. The pane, the open
        // row and the drawer all stay as the person left them.
        effect(() => {
            const event = this.state.reloaded();
            if (event === null) {
                return;
            }
            this.values.set(valuesAfterConflict(event.from, event.to, this.fields(), this.values()));
            this.relationshipValues.set(
                picksAfterConflict(event.from, event.to, this.relationshipFields(), this.relationshipValues()),
            );
            untracked(() => this.state.restoreHandled());
        });

        // The restore's outcome and the trail's refresh (HST-19, DD-958): the
        // store publishes the finished write's attribute and value, and this
        // effect names them on the outcome line (LR-005) and asks the trail for
        // its newest page, so the restore's own row appears without the person
        // leaving the History tab. It sits after the write tick's effect on
        // purpose, so the tick's generic saved line cannot overwrite the named
        // outcome (WFE-02), and it reads the completion rather than the
        // re-read, so a lost entity read still leaves the tab current.
        effect(() => {
            const restore = this.state.restored();
            if (restore === null) {
                return;
            }
            this.outcomeLine.set(this.auditRestoredLine(restore));
            untracked(() => this.trail.refresh());
            untracked(() => this.state.restoredHandled());
        });

        // The multi lists repeat: the blank trailing row becomes real on
        // typing and a new blank row joins (EDT-03). The effect reads the
        // model, so it sees post-update values, unlike a DOM handler.
        effect(() => {
            const values = this.values();
            for (const field of this.fields()) {
                if (field.kind !== "multi") {
                    continue;
                }
                const list = values[field.name] as string[] | undefined;
                if (list !== undefined && list.length > 0 && String(list.at(-1) ?? "").trim() !== "") {
                    this.values.update((current) => ({
                        ...current,
                        [field.name]: [...((current[field.name] as string[]) ?? []), ""],
                    }));
                    return; // one list per pass; the update re-runs the effect
                }
            }
        });

        // The verdict line's clear (EDT-28, DD-1017): an edit to the general
        // half's fields drops the quality rule's verdict line. The rule half's
        // own controls raise the form's `edits` output and clear it there.
        // The verdict is read untracked: the effect wakes on a values change
        // only — reading it as a dependency would make the clear its own
        // trigger and no line could ever show.
        effect(() => {
            this.values();
            if (untracked(() => this.qualityVerdict()) !== null) {
                this.qualityVerdict.set(null);
            }
        });

        // The governance validation (EDT-23, DD-446): the draft rides the
        // validate-entity aux API when the form opens — the legacy's
        // entityDetails merge, immediate — and after every change debounced
        // 200 ms — the legacy's valueChanges.debounceTime(200). The re-run's
        // cleanup unsubscribes the in-flight request, so an older answer can
        // never land (the generation guard, DET-08's sibling). A failed call
        // renders no lines and alerts nothing (the quiet swallow, the
        // legacy's catchError-to-empty): the validation is advisory while a
        // record is drafted, and the drawer stays usable.
        effect((onCleanup) => {
            if (!this.formVisible()) {
                return;
            }
            // The chain answers first (VDE-02): in edit mode the for-type door
            // is asked from the view's type, so it lands a beat after the read
            // — and the draft's fields ride it. An open round before the chain
            // would validate a field set the form never shows.
            const renderedType = this.state.typeName();
            if (renderedType !== null && !this.state.chainDefs().some((def) => def.name === renderedType)) {
                return;
            }
            // The draft's sources, read so any change re-fires (EDT-23).
            const entity = this.state.entity();
            const fields = this.fields();
            const values = this.values();
            const relationshipFields = this.relationshipFields();
            const relationshipValues = this.relationshipValues();
            if (!entity?.typeName) {
                // Nothing to validate yet (the failed read, the bare create).
                this.validation.set(null);

                return;
            }
            const draft = () =>
                mergeRelationshipsOntoEntity(
                    mergeOntoEntity(entity, fields, values as Record<string, unknown>),
                    relationshipFields,
                    relationshipValues,
                );
            if (renderedType !== this.validatedType) {
                this.validatedType = renderedType;
                this.validatedOpen = false;
            }
            if (!this.validatedOpen) {
                this.validatedOpen = true;
                this.validateDraft(draft);

                return;
            }
            const timer = setTimeout(() => this.validateDraft(draft), 200);
            onCleanup(() => clearTimeout(timer));
        });
    }

    /** Whether one picker is blocked by a filled sibling of its parent group
     * (PME-10). The template's disabled input — the rule itself lives in
     * `form-fields.ts` with its direct tests.
     * @param field the picker's field
     */
    protected relationshipBlocked(field: RelationshipField): boolean {
        return this.blockedRelationships().has(field.name);
    }

    /** The verdicts that measure a rendered control (EDT-24 as amended by
     * 12.7/12.7a/12.7b and 18.8, DD-498/DD-633/DD-636): the answer's flat
     * array grouped by the names a rule measures. A verdict rides its
     * `attribute` and every `anyOf` alternative (VEV-09), so it paints under
     * each control the rule names — once each, since the set keeps one copy.
     * Each verdict names its own control: 18.8 retired the `definition`
     * attribute, so the description control's one-way borrow of the
     * `definition` verdict (DD-633) fell away with it (SPA-06). A control no
     * rule measures renders nothing; `unreadRules` renders no line (VEV-03).
     * An arrow property since 7.49: the field renderer binds it as its
     * `verdictsFor` input, and an ordinary method would lose `this`. */
    protected readonly validationItems = (name: string): readonly GovernanceVerdict[] => {
        const answer = this.validation();
        if (!answer) {
            return [];
        }

        return answer.verdicts.filter((verdict) => [verdict.attribute, ...(verdict.anyOf ?? [])].includes(name));
    };

    /** Whether a control shows its error (touched, or a Save was tried, EDT-07).
     * An arrow property since 7.49: the field renderer binds it as its
     * `errorFor` input, and an ordinary method would lose `this`. The typed
     * per-kind slot readers moved into that renderer with the controls. */
    protected readonly showError = (field: EditorField): boolean => {
        const state = this.form()[field.name]();

        return state.invalid() && (state.touched() || this.saveAttempted());
    };

    /** Drop one multi row; the list always keeps its blank trailing row.
     * The renderer's delete button answers here (7.49). */
    protected removeMultiRow(field: EditorField, index: number): void {
        this.draftEdited = true;
        this.values.update((current) => {
            const list = [...((current[field.name] as string[]) ?? [])];
            list.splice(index, 1);

            return { ...current, [field.name]: list.length === 0 ? [""] : list };
        });
    }

    /** Write an enum pick into the model (the Select carries no accessor).
     * The renderer's Select answers here (7.49). */
    protected enumPicked(field: EditorField, row: EnumRow | null): void {
        this.draftEdited = true;
        this.values.update((current) => ({ ...current, [field.name]: row?.value ?? "" }));
    }

    /** Write a type alias pick's GUID into the model. */
    protected typeAliasPicked(field: EditorField, row: TypeAliasRow | null): void {
        this.draftEdited = true;
        this.values.update((current) => ({ ...current, [field.name]: row?.value ?? "" }));
    }

    /**
     * Choose or switch the create-mode type (EDT-04, DD-330): navigate the
     * editor segment to the new type — the URL is the state, so the seed
     * effect above rebuilds the form. An empty pick (the placeholder) is
     * ignored: there is no type-less form to show.
     */
    protected pickType(row: PickerType | null): void {
        if (row && row.name !== this.routeType()) {
            void this.router.navigate([{ outlets: { editor: ["create", row.name] } }]);
        }
    }

    /** Hide the dismissed notification's X; the next Save shows it again. */
    protected dismissNotification(): void {
        this.notificationDismissed.set(true);
    }

    /** An edit in the rule's own half (EDT-28's "a later edit clears the
     * line"): the verdict line is the drawer's to hold (DD-1017), so the rule
     * form's `edits` output lands here. */
    protected clearQualityVerdict(): void {
        this.draftEdited = true;
        this.qualityVerdict.set(null);
    }

    /** Record a classification edit without changing the store's write path (RT-09). */
    protected classificationEdited(name: string, added: boolean): void {
        this.draftEdited = true;
        if (added) {
            this.state.addClassification(name);
        } else {
            this.state.removeClassification(name);
        }
    }

    /** The chips a picker holds (the template's seed + the editor's store). */
    protected picksOf(field: RelationshipField): readonly RelationshipPick[] {
        return this.relationshipValues().get(field.name) ?? [];
    }

    /** A picker answers its full new list (EDT-14): the editor holds the value. */
    protected pickRelationship(field: RelationshipField, picks: readonly RelationshipPick[]): void {
        this.draftEdited = true;
        this.relationshipValues.update((values) => new Map(values).set(field.name, picks));
    }

    /** Whether a required picker is empty (EDT-17): an invalid form, one more
     * way. A picker the parent choice blocks (PME-10) stands down — its
     * emptiness is the rule working, not a missing value, and a disabled
     * control the user cannot fill must never hold the save hostage. */
    protected relationshipInvalid(field: RelationshipField): boolean {
        return field.required && !this.relationshipBlocked(field) && this.picksOf(field).length === 0;
    }

    /** Whether a picker shows its error (EDT-17 as EDT-07): after a save
     * attempt only — a fresh empty picker is not yet a mistake. */
    protected relationshipErrorShown(field: RelationshipField): boolean {
        return this.relationshipInvalid(field) && this.saveAttempted();
    }

    /** Whether the notification shows (EDT-07/EDT-17, EDT-28). One box, the
     * drawer's own at the top of the form (DD-1017): the quality rule's
     * verdict line leads when a Save carried the draft to the engine and the
     * engine refused it (or the call failed), and the required-fields line
     * answers a Save over an incomplete form — in quality mode that reads
     * both halves, the two shared fields and the rule's own controls. */
    protected notificationShown(): boolean {
        if (this.notificationDismissed()) {
            return false;
        }

        return this.qualityVerdict() !== null || (this.saveAttempted() && this.formIncomplete());
    }

    /** The notification's line (EDT-07, EDT-28): the engine's verdict when
     * one is held, the required-fields line otherwise. */
    protected notificationLineText(): string {
        return this.qualityVerdict() ?? this.notificationLine;
    }

    /**
     * Save (EDT-06/07/16, VDE-05): invalid (a control, or a required picker
     * with no chip, EDT-17) bails marked-touched; valid posts one mutation-door
     * body (DD-609) — attributes, tags, and ends in one request.
     * The quality branch (EDT-28, DD-477) answers first: the draft rides the
     * validate endpoint before the door POST, whose body is the minimal
     * quality body (EDT-27).
     */
    protected save(): void {
        this.saveAttempted.set(true);
        this.notificationDismissed.set(false);
        this.qualityVerdict.set(null);
        const qualityForm = this.qualityForm();
        if (this.qualityMode() && qualityForm) {
            this.saveQualityRule(qualityForm);

            return;
        }
        const govQualityForm = this.govQualityForm();
        if (this.govQualityMode() && govQualityForm) {
            this.saveGovQualityRule(govQualityForm);

            return;
        }
        const formState = this.form()();
        if (formState.invalid() || this.relationshipsMissing()) {
            formState.markAsTouched();

            return;
        }
        const entity = this.state.entity();
        if (!entity?.typeName) {
            return;
        }

        this.commands.save(this.doorBody(), (stored) => this.loadChain(stored.typeName));
    }

    /**
     * Open one pane (HST-02): the tab click and the arrow keys both land
     * here. Switching to History fires the audit read (HST-03); the panes
     * stay mounted and the inactive hides, so the form keeps its DOM state.
     * @param tab the pane to show
     */
    protected showTab(tab: EditorTab): void {
        this.tab.set(tab);
        if (tab === "history") {
            this.trail.open(this.auditEndActiveGuid());
        }
    }

    /**
     * The tablist's keys (HST-02, UIC-26): Left/Right move the active tab
     * (wrapping), Home/End jump to the ends — the buttons carry the roving
     * tabindex, so focus follows the active tab. Activation is the native
     * button's (click/Space/Enter), nothing to re-implement here.
     * @param event the keydown event bubbling from the active tab
     */
    protected onTabKeys(event: KeyboardEvent): void {
        const order = EntityEditor.TAB_ORDER;
        const current = order.indexOf(this.tab());
        let next: number;
        switch (event.key) {
            case "ArrowRight":
                next = (current + 1) % order.length;
                break;
            case "ArrowLeft":
                next = (current - 1 + order.length) % order.length;
                break;
            case "Home":
                next = 0;
                break;
            case "End":
                next = order.length - 1;
                break;
            default:
                return;
        }
        event.preventDefault();
        this.showTab(order[next]);
        const active = order[next] === "entity" ? this.entityTabRef() : this.historyTabRef();
        active?.nativeElement.focus();
    }

    /** The entity the change lists' crumbs are read against (HST-12): the
     * edited entity's guid, so the crumb of that entity prints as plain text
     * and never as a link back to the screen behind the drawer (UIC-11). */
    protected auditEndActiveGuid(): string {
        return this.state.entity()?.guid ?? this.guid();
    }

    /**
     * A relationship line's crumb was pressed (HST-12): open that entity's
     * details screen and close the drawer, the way a finished save leaves the
     * screen. Nothing is written and nothing is read for it — the audit wire
     * stays read-only (AUD-06).
     * @param guid the clicked end entity's guid
     */
    protected openAuditEnd(guid: string): void {
        this.active.set(false);
        void this.router.navigate([{ outlets: { primary: ["search", "details", guid], editor: null } }]);
    }

    /** Whether a change-list line can offer a restore at all (HST-11, EDT-09):
     * the edit-mode drawer of a person who holds the entity-write privilege.
     * Anywhere else the line stays plain text and asks nothing. */
    protected auditRestoreShown(): boolean {
        return !this.isCreate() && this.canWrite() && this.state.entity()?.status !== "DELETED";
    }

    /** The status line a finished restore fills (HST-11, LR-005, HST-19 as
     * added by 7.62, DD-958): the outcome names the attribute and the value
     * that went back, so the person can check the line against the row they
     * pressed instead of trusting a generic word. It uses the same localized
     * attribute name the change list prints (HST-14). */
    protected auditRestoredLine(restore: AuditRestore): string {
        return $localize`:@@search.components.editor.history.restoredValue:${this.auditRestoreName(
            restore.name,
        )}:name: set back to "${String(restore.value)}:value:"`;
    }

    /**
     * Put one attribute back to the value an open change-list line shows
     * (HST-11 as amended by 7.62, DD-822): the store's single-attribute write
     * carries the stored old value (EWR-15) and nothing else, so the person's
     * unsaved edits in every other field stay. The drawer stays where it is —
     * the person came from the change list they were reading — and the outcome
     * line names what went back (LR-005, HST-19). A refusal alerts once
     * (HST-06's shape) and changes nothing. The gate re-runs here against the
     * stored view (DD-957): a line that lost its button on a refresh cannot
     * write from a stale template render, and no request leaves for a value
     * the entity already holds.
     * @param change the line pressed, an attribute row or a prose block
     */
    protected restoreAttribute(change: AuditAttributeChange | AuditProseChange): void {
        const view = this.state.view();
        const restore = restoreOf(change, view === null ? {} : (entityFromView(view).attributes ?? {}));
        const guid = this.state.entity()?.guid ?? this.guid();
        if (restore !== null && guid !== "") {
            this.commands.restore(guid, restore.name, restore.value, (view) => this.loadChain(view.typeName));
        }
    }

    /**
     * The Delete's hold (EDT-19): the directive fires true only after the
     * three-second hold; a release before that fires false and does nothing
     * — the hold is the confirmation, no dialog. The edit-mode guid is the
     * store's own entity read (EDT-02).
     */
    protected deleteHeld(confirmed: boolean): void {
        const guid = this.state.entity()?.guid;
        if (confirmed && guid) {
            this.commands.delete(guid);
        }
    }

    protected refreshRemoteEntity(): void {
        const guid = this.guid();
        if (guid === "") {
            return;
        }
        this.remoteChange.set(null);
        this.views.evict(guid);
        this.commands.loadEntity(guid, (entity) => {
            if (entity !== null) {
                this.draftEdited = false;
                this.builtSignature = "";
                this.values.set(this.seedValues());
                this.form.set(this.newForm());
                this.relationshipValues.set(
                    new Map(Object.entries(seedRelationshipValues(entity, this.relationshipFields()))),
                );
                this.state.chosen.set(entity.classificationNames ?? []);
            }
        });
    }

    /** Dismiss (EDT-01): X or Escape (backdrop dismiss is off, DD-985) —
     * navigate the outlet away. */
    protected close(): void {
        this.active.set(false);
        void this.router.navigate([{ outlets: { editor: null } }]);
    }

    /** Whether the open form, tags, pickers, or create draft has unsaved changes (RT-09). */
    private draftDirty(): boolean {
        if (!this.active()) {
            return false;
        }
        if (this.isCreate()) {
            return true;
        }

        return this.draftEdited || this.form()().dirty();
    }

    /** Whether the form cannot be saved as it stands: a control the generic
     * half leaves invalid, a required picker with no chip, or (quality mode)
     * the rule's own half incomplete (EDT-07's rule, split across the two
     * components since DD-1017). */
    private formIncomplete(): boolean {
        const qualityForm = this.qualityForm();
        const govQualityForm = this.govQualityForm();

        return (
            this.formInvalid() ||
            this.relationshipsMissing() ||
            (this.qualityMode() && qualityForm !== undefined && !qualityForm.valid()) ||
            (this.govQualityMode() && govQualityForm !== undefined && !govQualityForm.valid())
        );
    }

    /** The restore outcome's attribute name (HST-14): the field's localized
     * label, the same word the change list and the form show for it.
     * @param name the attribute's wire name */
    private auditRestoreName(name: string): string {
        return fieldLabel(name, this.labels);
    }

    /** One validation round (EDT-23): the draft rides the aux API (EDT-21);
     * its answer replaces the verdicts, a failure clears them (DD-446 — the
     * quiet swallow, no alert). The in-flight subscription rides a field so
     * the effect's cleanup can drop it — the last draft wins. */
    private validateDraft(draft: () => unknown): void {
        this.commands.validateDraft(draft(), (answer) => this.validation.set(answer));
    }

    /** A fresh signal form over {@link values}, with the current field set's
     * rules (EDT-03, DD-354). The injector rides because a rebuild calls
     * this outside an injection context. */
    private newForm(): FieldTree<Record<string, EditorValue>> {
        return form(this.values, (path) => this.applyRules(path), { injector: this.injector });
    }

    /** The form's rules, one pass over the rendered fields (DD-354): the
     * required marker of EDT-03 becomes `required`, the unique-attribute
     * lock becomes `disabled`. A boolean skips the rule on purpose: the old
     * control-level required let `false` through (an unchecked box is a
     * value, not a gap), and the library's required calls `false` empty. */
    private applyRules(path: SchemaPathTree<Record<string, EditorValue>>): void {
        for (const field of this.fields()) {
            const fieldPath = path[field.name];
            if (field.required && field.kind !== "boolean") {
                required(fieldPath);
            }
            if (field.disabled) {
                disabled(fieldPath, { when: () => true });
            }
        }
    }

    /** The model for the current field set, seeded from the entity (EDT-02).
     * The number slots seed `null` when empty — the number input's own
     * empty value (DD-354); the multi lists seed with the blank trailing
     * row EDT-03 renders (EDT-02). */
    private seedValues(): Record<string, EditorValue> {
        // The helper writes a string, a boolean, or a string list per kind;
        // the cast states that invariant at the model boundary (DD-354).
        const seeded: Record<string, EditorValue> = {
            ...(toFormValues(this.state.entity() ?? {}, this.fields()) as Record<string, EditorValue>),
        };
        for (const field of this.fields()) {
            if (field.kind === "number" && seeded[field.name] === "") {
                seeded[field.name] = null;
            }
            if (field.kind === "multi") {
                seeded[field.name] = [...((seeded[field.name] as string[]) ?? []), ""];
            }
        }

        return seeded;
    }

    /** Whether any required picker is empty — the picker half of the form's validity. */
    private relationshipsMissing(): boolean {
        return this.relationshipFields().some((field) => this.relationshipInvalid(field));
    }

    /**
     * The door body for the current draft (VDE-03/04/05, DD-609/612): the base
     * view (edit) or null (create), the merged attribute map, the tag box's
     * names, and one `sections` entry per picker this call renders. The quality
     * branch passes its minimal rule body (EDT-27) and only the `fields` end.
     * @param overrides the quality branch's full attribute map and rendered pickers
     */
    private doorBody(overrides: Partial<Parameters<typeof bodyFromEdits>[0]> = {}): ReturnType<typeof bodyFromEdits> {
        const entity = this.state.entity();

        return bodyFromEdits({
            base: this.state.view(),
            entity: entity ?? {},
            typeName: entity?.typeName ?? "",
            fields: this.fields(),
            values: this.values() as Record<string, unknown>,
            relationshipFields: this.relationshipFields(),
            relationshipValues: this.relationshipValues(),
            classifications: this.state.chosen(),
            ...overrides,
        });
    }

    /**
     * The quality-mode Save (EDT-28, DD-476/DD-477, VDE-11): the draft's
     * stored-rule attributes ride 12.5's validate call first — a rule never
     * saves unchecked. `{valid: true}` continues with the door save over the
     * minimal body (EDT-27) plus the pickers rendered by quality mode (the
     * `fields` end); `{valid: false}` answers the engine's reason in the
     * child's notification line and does not POST (a later edit clears it,
     * EDT-28); a transport or non-2xx failure answers the generic "could not
     * check" line instead. The form's own completeness (name, kind, the
     * kind's required parameters — EDT-07's rule in quality mode) bails
     * before the call: an incomplete draft has nothing to check.
     */
    private saveQualityRule(qualityForm: QualityFields): void {
        if (!qualityForm.valid() || this.formInvalid() || this.relationshipsMissing()) {
            return;
        }
        const entity = this.state.entity();
        if (!entity?.typeName) {
            return;
        }
        const attributes = { ...this.qualitySharedAttributes(), ...qualityForm.ruleAttributes() };
        this.commands.validateQualityRule(attributes, false, (answer) => {
            if (answer?.valid) {
                this.commands.save(
                    this.doorBody({
                        attributes,
                        relationshipFields: this.renderedRelationshipFields(),
                    }),
                    (stored) => this.loadChain(stored.typeName),
                );
            } else {
                this.qualityVerdict.set(answer === null ? this.couldNotCheckLine : (answer.reason ?? ""));
            }
        });
    }

    /**
     * The governance-mode Save (EDT-44, DD-1020): the draft's stored-rule
     * attributes ride 12.10's validate call first — a rule never saves
     * unchecked. `{valid: true}` continues with the door save over the minimal
     * body (EDT-42); `{valid: false}` answers the engine's reason in the
     * drawer's notification line and does not POST (a later edit clears it,
     * EDT-44); a transport or non-2xx failure answers the generic "could not
     * check" line instead. The form's own completeness (name, kind, the
     * kind's required parameters — EDT-07's rule in governance mode) bails
     * before the call: an incomplete draft has nothing to check.
     */
    private saveGovQualityRule(govQualityForm: GovQualityFields): void {
        if (!govQualityForm.valid() || this.formInvalid() || this.relationshipsMissing()) {
            return;
        }
        const entity = this.state.entity();
        if (!entity?.typeName) {
            return;
        }
        const attributes = { ...this.qualitySharedAttributes(), ...govQualityForm.ruleAttributes() };
        this.commands.validateQualityRule(attributes, true, (answer) => {
            if (answer?.valid) {
                this.commands.save(
                    this.doorBody({
                        attributes,
                        relationshipFields: this.renderedRelationshipFields(),
                    }),
                    (stored) => this.loadChain(stored.typeName),
                );
            } else {
                this.qualityVerdict.set(answer === null ? this.couldNotCheckLine : (answer.reason ?? ""));
            }
        });
    }

    private loadChain(typeName: string): void {
        if (typeName) {
            this.commands.loadChain(typeName);
        }
    }

    /**
     * The quality draft's shared fields (EDT-27), read from the drawer's own
     * value model: the general section holds `name` and `ruleDescription`
     * since DD-1017, and the rule's validate body and save body carry them
     * from there — the minimal body EDT-27 keeps, built from nothing rather
     * than merged onto the read, so no foreign stored attribute rides it.
     * @returns the shared attributes the draft carries
     */
    private qualitySharedAttributes(): Record<string, unknown> {
        const attributes: Record<string, unknown> = {};
        for (const name of ["name", "ruleDescription"]) {
            const raw = this.values()[name];
            if (typeof raw === "string" && raw.trim() !== "") {
                attributes[name] = raw.trim();
            }
        }

        return attributes;
    }
}
