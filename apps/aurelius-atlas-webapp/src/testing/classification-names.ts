import { HttpTestingController } from "@angular/common/http/testing";
import { TestBed } from "@angular/core/testing";

import { type AtlasClassificationDef } from "aurelius-atlas-data-access";

import { ClassificationNamesStore } from "../app/search/meta/classification-names.store";
import { CLASSIFICATION_SLICE_URL } from "./api";

/**
 * Read and answer the tenant's classification names before a screen is
 * created (CLD-02). Every screen that shows a classification asks the names
 * store once per page load; answering it here, with no stored names by
 * default, keeps that read out of a spec that checks the screen's own reads,
 * and the screen's names fall back to the catalogue as before.
 *
 * @param definitions the classification definitions the read answers
 */
export function preloadClassificationNames(definitions: readonly AtlasClassificationDef[] = []): void {
    TestBed.inject(ClassificationNamesStore).ensureLoaded();
    TestBed.inject(HttpTestingController)
        .expectOne(CLASSIFICATION_SLICE_URL)
        .flush({ classificationDefs: definitions });
}
