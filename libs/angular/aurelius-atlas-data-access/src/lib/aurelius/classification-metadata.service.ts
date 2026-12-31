import { inject, Injectable } from "@angular/core";
import { Observable } from "rxjs";
import { AdminService } from "../atlas/admin.service";
import { AtlasMetrics } from "../atlas/atlas-metrics";
import { AtlasTypeDefHeader, TypeDefsFilter } from "../atlas/atlas-typedef";
import { TypeDefsService } from "../atlas/type-defs.service";
import { CachedQuery } from "./cached-query";

/** The typedef headers and entity metrics shared by tenant-aware screens. */
@Injectable({ providedIn: "root" })
export class ClassificationMetadataService {
    private readonly typedefs = inject(TypeDefsService);
    private readonly admin = inject(AdminService);
    private readonly headersCache = new CachedQuery<AtlasTypeDefHeader[]>();
    private readonly metricsCache = new CachedQuery<AtlasMetrics>();

    getTypedefHeaders(filter: TypeDefsFilter = {}): Observable<AtlasTypeDefHeader[]> {
        return this.headersCache.read(JSON.stringify(filter), () => this.typedefs.getTypedefHeaders(filter));
    }

    getMetrics(): Observable<AtlasMetrics> {
        return this.metricsCache.read("metrics", () => this.admin.metrics());
    }

    /** Forget every filtered header answer after a successful metadata write. */
    invalidateTypedefHeaders(): void {
        this.headersCache.clear();
    }

    /** Forget the metrics after a successful metadata write. */
    invalidateMetrics(): void {
        this.metricsCache.invalidate("metrics");
    }

    /** Forget both shared metadata reads on sign-out (CCH-04). */
    clear(): void {
        this.invalidateTypedefHeaders();
        this.invalidateMetrics();
    }
}
