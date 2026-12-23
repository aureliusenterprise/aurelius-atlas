import { ChangeDetectionStrategy, Component, computed, DestroyRef, HostListener, inject, signal } from "@angular/core";
import { NgTemplateOutlet } from "@angular/common";
import { takeUntilDestroyed } from "@angular/core/rxjs-interop";
import { RankingAnswer, RankingTier, SearchRankingService } from "aurelius-atlas-data-access";
import { Modal } from "aurelius-atlas-ui";
import { Observable } from "rxjs";

import { LeaveConfirming } from "./search-ranking-leave.guard";

import {
    BALANCE_KEYS,
    BalanceKey,
    boundsOf,
    differs,
    factorsOf,
    FieldBounds,
    FieldKey,
    fieldKeys,
    fieldProblem,
    failureMessages,
    formOf,
    RankingForm,
    TIERS,
    tierName,
    tierTypes,
    valueOf,
} from "./search-ranking-form";

/** One row of the form: a field, its label, help, bounds, default and state. */
type FieldRow = {
    readonly key: FieldKey;
    readonly label: string;
    readonly help: string;
    readonly bounds: FieldBounds;
    readonly text: string;
    readonly defaultValue: number;
    readonly changed: boolean;
    readonly problem: string | undefined;
};

/** One tier row: its name, every type it holds, and its multiplier's field. */
type TierRow = FieldRow & { readonly types: string };

/**
 * The Search ranking tab (16.9b, RKW-01..RKW-09): the tenant's factors for a
 * hybrid search. One section holds the type tiers' multipliers, named after
 * their types; one holds the balance of words and meaning. Save sends the
 * whole set, Reset to defaults removes it after a confirmation, Discard
 * changes restores the stored set. The route's leave guard and the browser's
 * own prompt ask before unsaved changes are lost (RKW-08).
 */
@Component({
    imports: [Modal, NgTemplateOutlet],
    selector: "aurelius-atlas-webapp-search-ranking-tab",
    templateUrl: "./search-ranking-tab.component.html",
    styleUrl: "./search-ranking-tab.component.scss",
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class SearchRankingTab implements LeaveConfirming {
    private readonly service = inject(SearchRankingService);

    private readonly destroyRef = inject(DestroyRef);

    /** Whether the form differs from the stored factors (RKW-06, RKW-08). */
    readonly dirty = computed(() => {
        const answer = this.answer();
        const form = this.form();

        return (
            answer !== undefined &&
            form !== undefined &&
            fieldKeys().some((key) => differs(form[key], valueOf(answer.factors, key)))
        );
    });

    /** The last answer of the server: the stored factors, the defaults and the tiers (RNK-03). */
    protected readonly answer = signal<RankingAnswer | undefined>(undefined);

    /** The form as typed (RKW-05). */
    protected readonly form = signal<RankingForm | undefined>(undefined);

    /** Why the load failed; the tab then shows these and a retry, and no form (RKW-02). */
    protected readonly loadErrors = signal<readonly string[]>([]);

    /** Why the last save or reset failed (RKW-06). */
    protected readonly saveErrors = signal<readonly string[]>([]);

    /** The confirmation after a save or reset (RKW-06). */
    protected readonly saved = signal(false);

    /** Whether a save or reset is on its way. */
    protected readonly pending = signal(false);

    /** Whether the reset confirmation is open (RKW-07). */
    protected readonly confirmingReset = signal(false);

    /** The tier rows, in tier order (RKW-03). */
    protected readonly tierRows = computed<readonly TierRow[]>(() => {
        const answer = this.answer();
        const form = this.form();
        if (answer === undefined || form === undefined) {
            return [];
        }

        return TIERS.map((tier: RankingTier) => {
            const types = answer.tiers[tier] ?? [];
            const key: FieldKey = `tier.${tier}`;

            return { ...this.row(key, form, answer), label: tierName(types), types: tierTypes(types) };
        });
    });

    /** The balance rows (RKW-04). */
    protected readonly balanceRows = computed<readonly FieldRow[]>(() => {
        const answer = this.answer();
        const form = this.form();
        if (answer === undefined || form === undefined) {
            return [];
        }

        return BALANCE_KEYS.map((key: BalanceKey) => this.row(key, form, answer));
    });

    /** Whether every field holds a number within its bounds (RKW-05). */
    protected readonly valid = computed(() => {
        const form = this.form();

        return form !== undefined && fieldKeys().every((key) => fieldProblem(key, form[key]) === undefined);
    });

    /** Save is enabled only for a changed, valid form (RKW-06). */
    protected readonly canSave = computed(() => this.dirty() && this.valid() && !this.pending());

    /** The confirmation's title (RKW-07). */
    protected readonly resetTitle = $localize`:@@admin.searchRanking.resetTitle:Reset the search ranking?`;

    /** The confirmation's confirm label (RKW-07). */
    protected readonly resetConfirm = $localize`:@@admin.searchRanking.resetConfirm:Reset to defaults`;

    /** The confirmation's cancel label (RKW-07). */
    protected readonly resetCancel = $localize`:@@admin.searchRanking.cancel:Cancel`;

    /** The confirmation's close label. */
    protected readonly closeLabel = $localize`:@@admin.searchRanking.close:Close`;

    constructor() {
        this.load();
    }

    /**
     * Whether leaving loses unsaved changes, and the person accepts that
     * (RKW-08). The route's `canDeactivate` guard asks this.
     * @returns whether the tab may be left
     */
    confirmLeave(): boolean {
        return (
            !this.dirty() ||
            globalThis.confirm(
                $localize`:@@admin.searchRanking.leave:The search ranking has unsaved changes. Leave without saving?`,
            )
        );
    }

    /**
     * The browser's own prompt when the page is closed or reloaded with
     * unsaved changes (RKW-08).
     * @param event the unload event
     */
    @HostListener("window:beforeunload", ["$event"])
    protected onBeforeUnload(event: BeforeUnloadEvent): void {
        if (this.dirty()) {
            event.preventDefault();
        }
    }

    /** Read the factors (RKW-02); also the retry. */
    protected load(): void {
        this.loadErrors.set([]);
        this.service
            .get()
            .pipe(takeUntilDestroyed(this.destroyRef))
            .subscribe({
                next: (answer) => this.take(answer),
                error: (error: unknown) =>
                    this.loadErrors.set(
                        failureMessages(
                            error,
                            $localize`:@@admin.searchRanking.loadFailed:The search ranking could not be loaded.`,
                        ),
                    ),
            });
    }

    /**
     * Take an edit of a field (RKW-05).
     * @param key the field
     * @param text the field's new text
     */
    protected edit(key: FieldKey, text: string): void {
        const form = this.form();
        if (form !== undefined) {
            this.form.set({ ...form, [key]: text });
            this.saved.set(false);
        }
    }

    /** Send the whole set (RKW-06). */
    protected save(): void {
        const form = this.form();
        if (form === undefined || !this.canSave()) {
            return;
        }
        this.send(this.service.put(factorsOf(form)));
    }

    /** Open the reset confirmation (RKW-07). */
    protected askReset(): void {
        this.confirmingReset.set(true);
    }

    /** Reset to the defaults, confirmed (RKW-07). */
    protected reset(): void {
        this.confirmingReset.set(false);
        this.send(this.service.reset());
    }

    /** Restore the stored factors without a request (RKW-07). */
    protected discard(): void {
        const answer = this.answer();
        if (answer !== undefined) {
            this.form.set(formOf(answer.factors));
            this.saveErrors.set([]);
            this.saved.set(false);
        }
    }

    private send(call: Observable<RankingAnswer>): void {
        this.pending.set(true);
        this.saveErrors.set([]);
        this.saved.set(false);
        call.pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
            next: (answer) => {
                this.pending.set(false);
                this.take(answer);
                this.saved.set(true);
            },
            error: (error: unknown) => {
                this.pending.set(false);
                this.saveErrors.set(
                    failureMessages(
                        error,
                        $localize`:@@admin.searchRanking.saveFailed:The search ranking could not be saved. Please try again.`,
                    ),
                );
            },
        });
    }

    private take(answer: RankingAnswer): void {
        this.answer.set(answer);
        this.form.set(formOf(answer.factors));
    }

    private row(key: FieldKey, form: RankingForm, answer: RankingAnswer): FieldRow {
        const text = form[key];
        const defaultValue = valueOf(answer.defaults, key);

        return {
            key,
            label: LABELS[key],
            help: HELP[key],
            bounds: boundsOf(key),
            text,
            defaultValue,
            changed: differs(text, defaultValue),
            problem: fieldProblem(key, text),
        };
    }
}

/** Each balance field's label (RKW-09); a tier row is named after its types (RKW-03). */
const LABELS: Readonly<Record<FieldKey, string>> = {
    "tier.1": "",
    "tier.2": "",
    "tier.3": "",
    "tier.4": "",
    textWeight: $localize`:@@admin.searchRanking.textWeight:Word match weight`,
    exactNameBonus: $localize`:@@admin.searchRanking.exactNameBonus:Exact name bonus`,
    semanticWeight: $localize`:@@admin.searchRanking.semanticWeight:Meaning weight`,
    semanticCandidates: $localize`:@@admin.searchRanking.semanticCandidates:Meaning candidates`,
    semanticMinimum: $localize`:@@admin.searchRanking.semanticMinimum:Meaning minimum`,
};

/** A tier's help: the multiplier scales the whole score (HYB-04). */
const TIER_HELP = $localize`:@@admin.searchRanking.tierHelp:Multiplies the whole score of these types. 0 hides them from a search by Both.`;

/** Each field's help, in HYB-02 to HYB-05's terms (RKW-04). */
const HELP: Readonly<Record<FieldKey, string>> = {
    "tier.1": TIER_HELP,
    "tier.2": TIER_HELP,
    "tier.3": TIER_HELP,
    "tier.4": TIER_HELP,
    textWeight: $localize`:@@admin.searchRanking.textWeightHelp:How much matching the words counts. The best word match scores this much.`,
    exactNameBonus: $localize`:@@admin.searchRanking.exactNameBonusHelp:Added, times the word match weight, when a name equals the search, ignoring case.`,
    semanticWeight: $localize`:@@admin.searchRanking.semanticWeightHelp:How much closeness in meaning counts. The closest candidate scores this much.`,
    semanticCandidates: $localize`:@@admin.searchRanking.semanticCandidatesHelp:How many records closest in meaning a search by Both considers. 0 searches by words only.`,
    semanticMinimum: $localize`:@@admin.searchRanking.semanticMinimumHelp:A candidate without the words joins the answer only from this closeness on, from 0 (the farthest) to 1 (the closest).`,
};
