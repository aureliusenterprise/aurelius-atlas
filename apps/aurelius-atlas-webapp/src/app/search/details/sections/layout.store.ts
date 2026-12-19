import { HttpErrorResponse } from "@angular/common/http";
import { DestroyRef, inject, Injectable, signal } from "@angular/core";
import { TypeDefsService, isAtlasErrorBody, type AtlasEntityDef, type AtlasTypeDef } from "aurelius-atlas-data-access";

import { layoutForTypeName } from "./layouts";
import type { TypeLayout } from "./section.model";

/** A typedef answer: the definition, or null for a name without one. */
type TypeDefAnswer = AtlasTypeDef | null;

/**
 * What one typedef read said about the name it read (TYP-02, TYP-03).
 * `dropped` marks the reads that said nothing about the name at all — a
 * timeout, a 500, a body that is not an Atlas error — so the caller can
 * forget them.
 */
type TypeDefRead = { readonly typedef: TypeDefAnswer; readonly dropped: boolean };

/** One walk's outcome (TYP-04): the layout it found, and whether a dropped
 * read (TYP-03) could have hidden one. */
type WalkOutcome = { readonly layout: TypeLayout | undefined; readonly truncated: boolean };

/**
 * The Atlas codes that answer "this name has no typedef to walk" (TYP-02):
 * `SYSTEM_TYPE` for a built-in, array or map type and `TYPE_NAME_NOT_FOUND`
 * for a name the registry does not hold (`typedef_store.get_by_name`,
 * TYR-01). Both end the walk's branch and both stay cached, which is the
 * reason DET-15's cache keeps errors at all.
 */
const NO_TYPEDEF_CODES = new Set(["ATLAS-400-00-024", "ATLAS-404-00-001"]);

/**
 * Whether a failed read is the server's definite "no typedef for this name"
 * (TYP-02). Anything else — another status, another code, a body that is not
 * an Atlas error body, a transport failure — said nothing about the name.
 * @param error the failed read's error
 * @returns true when the cache may keep the answer
 */
function isNoTypedefAnswer(error: unknown): boolean {
    return (
        error instanceof HttpErrorResponse &&
        isAtlasErrorBody(error.error) &&
        NO_TYPEDEF_CODES.has(error.error.errorCode)
    );
}

/**
 * The layout dispatch (DET-15, DD-366): the entity's type name selects a
 * layout — the name itself when it is one of the seven, else the first of
 * the seven found among the type's super types, walking the typedef
 * answers upward. Every other type, and every no-entity state, keeps the
 * DET-01 default layout (the store answers `undefined`).
 *
 * The walk reads `GET /v2/types/typedef/name/{name}` (APC-01: one URL, the
 * base the service carries), memoized per name — the typedef cache DET-15
 * names, kept here because `TypeDefsService` holds none, so no second
 * typedef call is ever made for one name (TYP-01). The cache keeps an answer
 * that is definite about the name: a definition, or the server's "no typedef
 * for this name" (TYP-02, `ATLAS-400-00-024` and `ATLAS-404-00-001`). A read
 * that failed for any other reason is dropped, so a later walk asks again
 * (TYP-03) — one timeout must not cost a type its layout for the page
 * session.
 */
@Injectable()
export class LayoutStore {
    private readonly typeDefs = inject(TypeDefsService);

    /** The typedef answers by name — DET-15's cache, one read per name. */
    private readonly typedefs = new Map<string, Promise<TypeDefRead>>();

    /** The entity type the layout answers for — the re-resolve guard. */
    private resolvedFor: string | null = null;

    /** Whether this store's owner is gone (finding 7): a walk that settles
     * after the destroy writes nothing. */
    private destroyed = false;

    /** The layout of the resolved entity type, or undefined (the default). */
    readonly layout = signal<TypeLayout | undefined>(undefined);

    constructor() {
        // Finding 7: the store is page-scoped, so a walk still in flight when
        // the page goes must not write its signals afterwards.
        inject(DestroyRef).onDestroy(() => {
            this.destroyed = true;
        });
    }

    /**
     * Resolve the layout for one entity type (DET-15): the direct hit
     * answers synchronously, a supertype walk on the next microtask — the
     * screen keeps the default chrome until the layout is known, so
     * dispatch never flashes a half-layout. Called on every entity
     * arrival; the same type answers from the guard, the cache, or the
     * layout without a second read. A no-entity state (null) resets to the
     * default.
     * @param typeName the entity's type name, or null for no entity
     */
    resolve(typeName: string | null): void {
        if (typeName === null) {
            this.resolvedFor = null;
            this.layout.set(undefined);
            return;
        }
        if (typeName === this.resolvedFor) {
            return;
        }

        const direct = layoutForTypeName(typeName);
        if (direct !== undefined) {
            this.resolvedFor = typeName;
            this.layout.set(direct);
            return;
        }

        this.resolvedFor = typeName;
        // The walk is in flight: the default chrome until it answers (DET-15
        // — dispatch never flashes the previous entity's half-layout).
        this.layout.set(undefined);
        void this.layoutOf(typeName).then((outcome) => {
            // Finding 7: a destroyed store writes nothing, and a stale walk
            // (another type resolved since) writes nothing either.
            if (this.destroyed || this.resolvedFor !== typeName) {
                return;
            }
            this.layout.set(outcome.layout);
            // TYP-04: a walk a dropped read (TYP-03) could have cut short did
            // not resolve this name, so the next arrival walks again. A walk
            // that found a layout, or that ran whole on definite answers,
            // stays resolved (DET-15's guard).
            if (outcome.layout === undefined && outcome.truncated) {
                this.resolvedFor = null;
            }
        });
    }

    /**
     * The layout of one type name: a direct hit, else the first layout
     * among its super types' answers (the legacy dispatch's `getSuperTypes`
     * rule), breadth-deep in declaration order.
     *
     * Finding 7: the walk carries the names it has already entered, so a
     * cyclic supertype graph (A to B to A) stops at the repeat instead of
     * recursing without end. A repeat names no layout, so the branch ends at
     * the default the way a built-in's does.
     * @param typeName the type name
     * @param visited the names this walk has already entered
     * @returns the layout, or undefined for the default, and whether a
     * dropped read cut the search short (TYP-04)
     */
    private async layoutOf(typeName: string, visited: Set<string> = new Set()): Promise<WalkOutcome> {
        const direct = layoutForTypeName(typeName);
        if (direct !== undefined) {
            return { layout: direct, truncated: false };
        }
        if (visited.has(typeName)) {
            return { layout: undefined, truncated: false };
        }
        visited.add(typeName);

        const read = await this.typedefOf(typeName);
        const superTypes =
            read.typedef !== null && "superTypes" in read.typedef
                ? ((read.typedef as AtlasEntityDef).superTypes ?? [])
                : [];

        let truncated = read.dropped;
        for (const superType of superTypes) {
            const found = await this.layoutOf(superType, visited);
            if (found.layout !== undefined) {
                return found;
            }
            truncated = truncated || found.truncated;
        }
        return { layout: undefined, truncated };
    }

    /**
     * The typedef of one name, memoized (DET-15's cache, TYP-01). The entry
     * stands for an answer that is definite about the name — a definition or
     * the server's "no typedef for this name" (TYP-02). A read that failed
     * for another reason is forgotten, so a later walk asks again (TYP-03).
     * @param typeName the type name
     * @returns the typedef, or null, and whether the read dropped
     */
    private typedefOf(typeName: string): Promise<TypeDefRead> {
        const cached = this.typedefs.get(typeName);
        if (cached !== undefined) {
            return cached;
        }

        const answer = new Promise<TypeDefRead>((resolve) => {
            this.typeDefs.getTypeDefByName(typeName).subscribe({
                next: (typedef) => resolve({ typedef, dropped: false }),
                error: (error: unknown) => resolve({ typedef: null, dropped: !isNoTypedefAnswer(error) }),
            });
        });
        this.typedefs.set(typeName, answer);

        // TYP-03, after the set so the entry exists to drop: a read that
        // failed for a reason the "no typedef" codes do not cover is no
        // answer about this name, and one timeout must not keep a type at
        // the default layout for the rest of the page session.
        void answer.then(({ dropped }) => {
            if (dropped) {
                this.typedefs.delete(typeName);
            }
        });
        return answer;
    }
}
