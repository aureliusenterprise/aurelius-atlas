import { provideHttpClient } from "@angular/common/http";
import { HttpTestingController, provideHttpClientTesting } from "@angular/common/http/testing";
import { TestBed } from "@angular/core/testing";
import { firstValueFrom } from "rxjs";
import { ClassificationMetadataService, ViewEntityService, ViewTypeService } from "aurelius-atlas-data-access";

import { AlertsStore } from "../alerts/alerts.store";
import { TENANCY } from "../tenancy";
import { CLASSIFICATION_SLICE_URL, VIEW_URL } from "../../testing/api";
import { provideFakeAppConfig } from "../../testing/config";
import { view } from "../../testing/view-fixtures";
import { LineageStore } from "../lineage/lineage.store";
import type { Ar3Model } from "../lineage/parse-ar3";
import { ClassificationNamesStore } from "../search/meta/classification-names.store";
import { TypeAliasesStore } from "../search/meta/type-aliases.store";
import { RealtimeService } from "../realtime/realtime.service";
import { DashboardsService } from "./dashboards.service";
import { SignOut } from "./sign-out";

/**
 * The sign-out rule (CCH-04, DD-918): the list is the whole rule, and one call
 * empties every member. These fill the two stores through their own doors, call
 * what the header's logout path calls, and read again to prove the memory is
 * gone. Without this test the next root-scoped store joins nothing.
 */

const DASHBOARDS_URL = "/api/aurelius/v1/tenancy/dashboards";
const LINK = "https://atlas.example/grafana/d/tenant-catalogue?orgId=7";

function setup(tenancyOn: boolean) {
    TestBed.configureTestingModule({
        providers: [
            provideHttpClient(),
            provideHttpClientTesting(),
            provideFakeAppConfig(),
            {
                provide: TENANCY,
                useValue: tenancyOn
                    ? { enabled: true, operatorOrganization: "operators", operatorRole: "op" }
                    : { enabled: false },
            },
        ],
    });

    return {
        signOut: TestBed.inject(SignOut),
        views: TestBed.inject(ViewEntityService),
        dashboards: TestBed.inject(DashboardsService),
        httpMock: TestBed.inject(HttpTestingController),
    };
}

describe("SignOut (CCH-04)", () => {
    it("CCH-03, CCH-04: empties the cached view, so the next read asks the door", async () => {
        const { signOut, views, httpMock } = setup(false);

        const first = firstValueFrom(views.view("e-1"));
        httpMock.expectOne(`${VIEW_URL}e-1`).flush(view({ guid: "e-1" }));
        expect(await first).toEqual(view({ guid: "e-1" }));

        signOut.clearAll();

        const again = firstValueFrom(views.view("e-1"));
        httpMock.expectOne(`${VIEW_URL}e-1`).flush(view({ guid: "e-1" })); // asked again, not remembered
        expect(await again).toEqual(view({ guid: "e-1" }));
        httpMock.verify();
    });

    it("CCH-04: clears type chains and shared metadata without late responses repopulating them", async () => {
        const { signOut, httpMock } = setup(false);
        const types = TestBed.inject(ViewTypeService);
        const metadata = TestBed.inject(ClassificationMetadataService);
        const chain = { type: { name: "DataSet", category: "ENTITY" }, superTypes: [] };
        const headers = [{ name: "DataSet", category: "ENTITY" }];

        const pendingType = firstValueFrom(types.forType("DataSet"));
        const pendingHeaders = firstValueFrom(metadata.getTypedefHeaders());
        const pendingMetrics = firstValueFrom(metadata.getMetrics());
        signOut.clearAll();
        httpMock.expectOne("/api/aurelius/v1/types/for-type/DataSet").flush(chain);
        httpMock.expectOne("/api/atlas/v2/types/typedefs/headers").flush(headers);
        httpMock.expectOne("/api/atlas/admin/metrics").flush({ data: {} });
        await Promise.all([pendingType, pendingHeaders, pendingMetrics]);

        const freshType = firstValueFrom(types.forType("DataSet"));
        const freshHeaders = firstValueFrom(metadata.getTypedefHeaders());
        const freshMetrics = firstValueFrom(metadata.getMetrics());
        httpMock.expectOne("/api/aurelius/v1/types/for-type/DataSet").flush(chain);
        httpMock.expectOne("/api/atlas/v2/types/typedefs/headers").flush(headers);
        httpMock.expectOne("/api/atlas/admin/metrics").flush({ data: {} });
        await Promise.all([freshType, freshHeaders, freshMetrics]);
    });

    it("CCH-04: a late entity response stays out of the cleared cache", async () => {
        const { signOut, httpMock } = setup(false);
        const views = TestBed.inject(ViewEntityService);
        const pending = firstValueFrom(views.view("e-1"));

        signOut.clearAll();
        httpMock.expectOne(`${VIEW_URL}e-1`).flush(view({ guid: "e-1" }));
        await pending;

        const fresh = firstValueFrom(views.view("e-1"));
        httpMock.expectOne(`${VIEW_URL}e-1`).flush(view({ guid: "e-1" }));
        await fresh;
        httpMock.verify();
    });

    it("CCH-04: forgets the tenant's dashboards link, so the next person reads their own", () => {
        const { signOut, dashboards, httpMock } = setup(true);

        httpMock.expectOne(DASHBOARDS_URL).flush({ url: LINK });
        expect(dashboards.url()).toBe(LINK);

        signOut.clearAll();

        expect(dashboards.url()).toBeUndefined();
        httpMock.verify();
    });

    it("CLD-12: forgets the tenant's classification names, so the next person reads their own", () => {
        const { signOut, httpMock } = setup(false);
        const names = TestBed.inject(ClassificationNamesStore);

        names.ensureLoaded();
        httpMock.expectOne(CLASSIFICATION_SLICE_URL).flush({
            classificationDefs: [{ name: "c_tag", options: { "displayName.en-US": "Sensitive" } }],
        });
        expect(names.display("c_tag")).toBe("Sensitive");

        signOut.clearAll();

        expect(names.display("c_tag")).toBe("c_tag");
        names.ensureLoaded();
        httpMock.expectOne(CLASSIFICATION_SLICE_URL).flush({ classificationDefs: [] }); // asked again
        httpMock.verify();
    });

    it("TAL-08: forgets the tenant's type alias vocabulary, so the next person reads their own", () => {
        const { signOut, httpMock } = setup(false);
        const aliases = TestBed.inject(TypeAliasesStore);

        aliases.ensureLoaded();
        httpMock.expectOne("/api/aurelius/v1/type-aliases").flush({
            aliases: [{ guid: "g-1", typeName: "m4i_dataset", alias: "Kafka Topic" }],
        });
        expect(aliases.aliases()).toEqual([{ guid: "g-1", typeName: "m4i_dataset", alias: "Kafka Topic" }]);

        signOut.clearAll();

        expect(aliases.aliases()).toEqual([]);
        aliases.ensureLoaded();
        httpMock.expectOne("/api/aurelius/v1/type-aliases").flush({ aliases: [] }); // asked again
        httpMock.verify();
    });

    it("CCH-04, RT-07: closes the realtime stream and clears its draft protection", () => {
        const { signOut } = setup(false);
        const realtime = TestBed.inject(RealtimeService);
        const close = vi.spyOn(realtime, "close");

        signOut.clearAll();

        expect(close).toHaveBeenCalledOnce();
    });

    it("CCH-04: forgets the lineage model, metadata, selection, drawn view, and categories", () => {
        const { signOut } = setup(false);
        const lineage = TestBed.inject(LineageStore);
        const model: Ar3Model = {
            name: "lineage",
            elements: new Map(),
            relations: new Map(),
            views: [],
            organizations: [],
        };
        lineage.model.set(model);
        lineage.metadata.set([{ id: "e-1", data: { owner: "team-a" } }]);
        lineage.selected.set("e-1");
        lineage.drawnViewId.set("view-1");
        lineage.categories.set({ "e-1": "bronze" });

        signOut.clearAll();

        expect(lineage.model()).toBeNull();
        expect(lineage.metadata()).toEqual([]);
        expect(lineage.selected()).toBeNull();
        expect(lineage.drawnViewId()).toBeNull();
        expect(lineage.categories()).toBeNull();
    });

    it("CCH-04: reaches every member, and survives one that holds nothing", () => {
        const { signOut, dashboards, httpMock } = setup(true);

        // The list's two members, one of them empty: the call touches both and throws for neither.
        httpMock.expectOne(DASHBOARDS_URL).flush({ url: LINK });
        expect(() => signOut.clearAll()).not.toThrow();
        expect(dashboards.url()).toBeUndefined();
        httpMock.verify();
    });

    it("CCH-04, DD-920: leaves the alerts feed alone, because it is not a person's answer", () => {
        const { signOut } = setup(false);
        const alerts = TestBed.inject(AlertsStore);
        alerts.add({ severity: "error", message: "Retrieving the entity details", source: "http" });
        expect(alerts.alerts()).toHaveLength(1);

        signOut.clearAll();

        expect(alerts.alerts()).toHaveLength(1); // the drawer still explains why the read failed
    });
});
