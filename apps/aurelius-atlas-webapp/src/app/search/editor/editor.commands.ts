import { HttpErrorResponse } from "@angular/common/http";
import { Injectable, inject } from "@angular/core";
import { Router } from "@angular/router";
import {
    AtlasEntitiesService,
    QualityRuleService,
    TypeDefsService,
    ValidateEntityService,
    ViewEntityService,
    ViewSaveService,
    ViewTypeService,
    isAtlasErrorBody,
    viewConflictFrom,
    type AtlasEntity,
    type EntityValidationResponse,
    type EntityView,
    type QualityRuleValidation,
    type ViewSaveRequest,
} from "aurelius-atlas-data-access";
import { Subscription } from "rxjs";

import { EntityWritten } from "../shared/entity-written";
import { ReadIntoSignals } from "../shared/read-into-signals";
import { EditorStore } from "./editor.store";
import { changedRelatedGuids } from "./relationship-changes";
import { tagsAfterConflict } from "./view-as-entity";

/** The editor's server commands. The store owns the state those commands update. */
@Injectable()
export class EditorCommands {
    private readonly entities = inject(AtlasEntitiesService);
    private readonly views = inject(ViewEntityService);
    private readonly saves = inject(ViewSaveService);
    private readonly types = inject(ViewTypeService);
    private readonly typedefs = inject(TypeDefsService);
    private readonly router = inject(Router);
    private readonly entityWritten = inject(EntityWritten);
    private readonly validateEntity = inject(ValidateEntityService);
    private readonly qualityRule = inject(QualityRuleService);
    private readonly state = inject(EditorStore);

    private readonly read = new ReadIntoSignals<EntityView>();

    /** The in-flight draft validation, cancelled when a newer draft arrives. */
    private validationPending: Subscription | null = null;

    /** Whether the current entity read is in flight. */
    readonly loading = this.state.loading;

    /** Load the entity through the view door. */
    loadEntity(guid: string, onEntity?: (entity: AtlasEntity | null) => void): void {
        this.state.loading.set(true);
        this.read.ask(this.views.view(guid), {
            next: (view) => {
                this.state.loading.set(this.read.loading());
                this.state.view.set(view);
                this.state.chosen.set(view.classificationNames ?? []);
                onEntity?.(this.state.entity());
            },
            error: () => {
                this.state.loading.set(this.read.loading());
                this.state.view.set(null);
                onEntity?.(null);
                this.state.chosen.set([]);
                this.state.pushFailure({
                    severity: "error",
                    message: $localize`:@@search.services.entityDetails.retrieve:Retrieving the entity details`,
                });
            },
        });
    }

    /** Load the type chain through the view door. */
    loadChain(typeName: string): void {
        if (!typeName) {
            return;
        }
        if (this.state.chainDefs().some((definition) => definition.name === typeName)) {
            return;
        }
        this.types.forType(typeName).subscribe({
            next: (answer) => {
                if (this.state.mode() !== "create" || this.state.typeName() === typeName) {
                    this.state.chainDefs.set([answer.type, ...answer.superTypes]);
                }
            },
            error: () => this.typesFailed(),
        });
    }

    /** Load the four typedef slices used by the form. */
    loadSlices(): void {
        this.typedefs.getTypedefs({ type: "CLASSIFICATION" }).subscribe({
            next: (answer) => this.state.classificationDefs.set(answer.classificationDefs ?? []),
            error: () => this.typesFailed(),
        });
        this.typedefs.getTypedefs({ type: "ENUM" }).subscribe({
            next: (answer) => this.state.enumDefs.set(answer.enumDefs ?? []),
            error: () => this.typesFailed(),
        });
        this.typedefs.getTypedefs({ type: "RELATIONSHIP" }).subscribe({
            next: (answer) => this.state.relationshipDefs.set(answer.relationshipDefs ?? []),
            error: () => this.typesFailed(),
        });
        this.typedefs.getTypedefHeaders({ type: "ENTITY" }).subscribe({
            next: (headers) => this.state.entityHeaders.set(headers),
            error: () => this.typesFailed(),
        });
    }

    /** Save the draft through the mutation door. */
    save(body: ViewSaveRequest, onConflict?: (stored: EntityView) => void): void {
        if (this.state.writing()) {
            return;
        }
        this.state.saving.set(true);
        this.saves.save(body).subscribe({
            next: (answer) => {
                this.state.saving.set(false);
                this.views.evict(answer.guid);
                const relatedGuids = changedRelatedGuids(this.state.view(), body.sections);
                for (const guid of relatedGuids) {
                    this.views.evict(guid);
                }
                this.entityWritten.notify(answer.guid, "saved", relatedGuids);
                void this.router.navigate([
                    { outlets: { primary: ["search", "details", answer.guid], editor: null, drawer: null } },
                ]);
            },
            error: (error: HttpErrorResponse) => {
                this.state.saving.set(false);
                const conflict = viewConflictFrom(error);
                if (conflict !== null) {
                    this.applyConflict(conflict.view, onConflict);
                    return;
                }
                if (this.isNameTaken(error)) {
                    this.state.pushFailure({
                        severity: "error",
                        message: $localize`:@@search.components.editor.nameTaken:That name is already held by another entity.`,
                    });
                    return;
                }
                this.state.pushFailure({
                    severity: "error",
                    message: $localize`:@@search.services.entityUpdate.save:Saving the entity`,
                });
            },
        });
    }

    /** Delete the entity through the Atlas door. */
    delete(guid: string): void {
        if (this.state.writing()) {
            return;
        }
        this.state.deleting.set(true);
        this.entities.deleteEntityByGuid(guid).subscribe({
            next: () => {
                this.state.deleting.set(false);
                this.views.evict(guid);
                this.entityWritten.notify(guid, "deleted");
                void this.router.navigate([{ outlets: { primary: ["search", "browse"], editor: null, drawer: null } }]);
            },
            error: () => {
                this.state.deleting.set(false);
                this.state.pushFailure({
                    severity: "error",
                    message: $localize`:@@search.services.entityDelete.delete:Deleting the entity`,
                });
            },
        });
    }

    /** Restore one attribute and re-read the stored view. */
    restore(guid: string, name: string, value: string | number | boolean, onReload?: (view: EntityView) => void): void {
        if (this.state.writing()) {
            return;
        }
        this.state.restoring.set(name);
        const before = this.state.view();
        this.entities.partialUpdateAttribute(guid, value, name).subscribe({
            next: () => {
                this.state.restored.set({ name, value });
                this.views.evict(guid);
                this.entityWritten.notify(guid, "saved");
                this.views.view(guid).subscribe({
                    next: (view) => {
                        this.state.restoring.set(null);
                        this.state.view.set(view);
                        this.state.chosen.set(view.classificationNames ?? []);
                        this.state.reloaded.set({ from: before, to: view });
                        onReload?.(view);
                    },
                    error: () => {
                        this.state.restoring.set(null);
                        this.state.pushFailure({
                            severity: "error",
                            message: $localize`:@@search.services.entityDetails.retrieve:Retrieving the entity details`,
                        });
                    },
                });
            },
            error: () => {
                this.state.restoring.set(null);
                this.state.pushFailure({
                    severity: "error",
                    message: $localize`:@@search.components.editor.history.restoreFailed:Restoring the attribute`,
                });
            },
        });
    }

    /** Validate a draft, dropping the previous in-flight request. */
    validateDraft(draft: unknown, onAnswer: (answer: EntityValidationResponse | null) => void): void {
        this.validationPending?.unsubscribe();
        this.validationPending = this.validateEntity.validateEntity(draft).subscribe({
            next: (answer) => {
                this.validationPending = null;
                onAnswer(answer);
            },
            error: () => {
                this.validationPending = null;
                onAnswer(null);
            },
        });
    }

    /** Validate a quality or governance rule through its owning service. */
    validateQualityRule(
        attributes: Record<string, unknown>,
        governance: boolean,
        onAnswer: (answer: QualityRuleValidation | null) => void,
    ): void {
        const source = governance
            ? this.qualityRule.validateGovRule(attributes)
            : this.qualityRule.validateRule(attributes);
        source.subscribe({
            next: (answer) => onAnswer(answer),
            error: () => onAnswer(null),
        });
    }

    private typesFailed(): void {
        this.state.pushFailure({
            severity: "error",
            message: $localize`:@@search.components.classification.retrieve:Retrieving the classification type definition`,
        });
    }

    private isNameTaken(error: HttpErrorResponse): boolean {
        return error.status === 409 && isAtlasErrorBody(error.error) && error.error.errorCode === "ENTITY_NAME_TAKEN";
    }

    private applyConflict(stored: EntityView, onConflict?: (stored: EntityView) => void): void {
        const before = this.state.view();
        this.state.view.set(stored);
        this.state.chosen.set(tagsAfterConflict(before, stored, this.state.chosen()));
        this.state.conflict.set({ from: before, to: stored });
        onConflict?.(stored);
    }
}
