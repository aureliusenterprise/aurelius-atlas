/**
 * The entity editor's type field (EDT-04, DD-330): create mode's picker over the
 * shipped entity typedefs (VDE-02, MMS-07) and edit mode's static badge (MMS-09,
 * DD-721). The field moved out of the drawer at 7.47 (DD-873); these specs still
 * drive the whole {@link EntityEditor} — the editor is what owns the route and the
 * pick, so a field-only render would prove less. The fixtures ride
 * `src/testing/editor-testing`; the test names are unchanged from the drawer spec, so the
 * trace stays put. The pick's navigation and the create seed it drives are the
 * editor's, and stay specced there.
 */
import { TestBed } from "@angular/core/testing";
import { Router } from "@angular/router";

import { normalize } from "../../../testing/dom";
import { TYPE_ALIASES_URL } from "../../../testing/api";
import { ANSWER, TYPEDEFS, arrive, arriveTypeDefs, chainFor, setup } from "../../../testing/editor-testing";

describe("EntityEditor type field (EDT-04, DD-330)", () => {
    it("edit mode renders the entity's type as a static badge, not a picker (EDT-04, DD-330)", () => {
        const { fixture, compiled, httpMock } = setup();
        arrive(fixture, httpMock);

        expect(compiled.querySelector(".aurelius-editor-picker")).toBeNull();
        expect(normalize(compiled.querySelector(".aurelius-editor-type")?.textContent)).toBe("DataSet");
    });

    it("the static badge shows the entity's alias with the base type (EDT-04, MMS-09, DD-721)", () => {
        const { fixture, compiled, httpMock } = setup();
        arrive(fixture, httpMock, {
            ...ANSWER,
            typeAlias: "Variant Set",
            attributes: { ...ANSWER.attributes, typeAlias: "00000000-0000-4000-8000-000000000001" },
        });
        fixture.detectChanges();
        httpMock
            .match((request) => request.url === TYPE_ALIASES_URL)
            .forEach((request) => {
                request.flush({
                    aliases: [
                        {
                            guid: "00000000-0000-4000-8000-000000000001",
                            typeName: "DataSet",
                            alias: "Variant Set",
                        },
                    ],
                });
            });
        fixture.detectChanges();

        // The resolved view label wins; the stored GUID remains the form value.
        expect(normalize(compiled.querySelector(".aurelius-editor-type")?.textContent)).toBe("Variant Set (DataSet)");
    });

    it("keeps an unknown UUID-shaped legacy alias readable in the badge (DD-1049)", async () => {
        const legacy = "00000000-0000-4000-8000-00000000000A";
        const { fixture, compiled, httpMock } = setup();
        const chain = chainFor(
            {
                ...TYPEDEFS,
                entityDefs: TYPEDEFS.entityDefs!.map((def) =>
                    def.name === "Asset"
                        ? {
                              ...def,
                              attributeDefs: [
                                  ...def.attributeDefs!,
                                  { name: "typeAlias", typeName: "string", isOptional: true },
                              ],
                          }
                        : def,
                ),
            },
            "DataSet",
        );
        arrive(
            fixture,
            httpMock,
            {
                ...ANSWER,
                attributes: { ...ANSWER.attributes, typeAlias: legacy },
            },
            chain,
        );
        httpMock
            .match((request) => request.url === TYPE_ALIASES_URL)
            .forEach((request) => request.flush({ aliases: [] }));
        fixture.detectChanges();
        await fixture.whenStable();
        fixture.detectChanges();

        expect(normalize(compiled.querySelector(".aurelius-editor-type")?.textContent)).toBe(`${legacy} (DataSet)`);
    });

    it("create mode: the picker lists only the metamodel types (EDT-04, VDE-02, MMS-07)", () => {
        const { fixture, compiled, httpMock } = setup({ create: true });
        arriveTypeDefs(fixture, httpMock);

        const select = compiled.querySelector<HTMLSelectElement>(".aurelius-editor-picker select");
        expect(select).toBeTruthy();
        const options = [...(select?.querySelectorAll("option") ?? [])].map((option) => option.textContent);
        // The placeholder row is the hidden option; the data rows are the
        // picker list, ordered by the label shown (DD-497). The rows ride the
        // entity typedef headers the icon map names (EDT-04 as scoped by
        // MMS-07), labelled by their dictionary display name (DD-379): the two
        // m4i types, not the base supertypes an author never creates.
        const dataRows = [...(select?.querySelectorAll("option") ?? [])]
            .filter((option) => !option.hasAttribute("hidden"))
            .map((option) => option.textContent);
        expect(dataRows).toEqual(["Collection", "Dataset"]);
        expect(options).not.toContain("AtlasGlossary");
        expect(options).not.toContain("DataSet");
        expect(options).not.toContain("Asset");
        expect(options).not.toContain("Referenceable");
        // The bare route (no type yet): the picker alone, no field sections
        // (DD-330). Since 7.65 the form element is mounted for the pane's
        // whole life — the type field rides inside it — so what proves the
        // bare route is that the general section carries no fields and the
        // other two sections are not rendered at all. The bare picker's
        // full-row class is pinned in the editor spec, where the grid lives.
        expect(compiled.querySelector("aurelius-atlas-webapp-entity-fields")).toBeNull();
        expect(compiled.querySelector('[data-section="classification"]')).toBeNull();
        expect(compiled.querySelector('[data-section="relationships"]')).toBeNull();
    });

    it("the type pick navigates the editor segment to the type (EDT-04, DD-330)", () => {
        const { fixture, compiled, httpMock } = setup({ create: true });
        arriveTypeDefs(fixture, httpMock);
        const navigate = vi.spyOn(TestBed.inject(Router), "navigate");

        const select = compiled.querySelector<HTMLSelectElement>(".aurelius-editor-picker select")!;
        const datasetIndex = [...select.querySelectorAll("option")].find(
            (option) => option.value !== "" && option.textContent === "Dataset",
        )!.value;
        select.value = datasetIndex;
        select.dispatchEvent(new Event("change"));
        fixture.detectChanges();

        // The type is part of the path: the pick is a navigation, and the
        // fields appear only when the route arrives with the type (DD-330).
        // The section bodies, not the form element, are what the guard
        // removes (7.65): the form stays mounted so the picker survives.
        expect(navigate).toHaveBeenCalledWith([{ outlets: { editor: ["create", "m4i_dataset"] } }]);
        expect(compiled.querySelector("aurelius-atlas-webapp-entity-fields")).toBeNull();
        expect(compiled.querySelector('[data-section="classification"]')).toBeNull();
        httpMock.verify(); // no entity read in create mode (EDT-02's edit-only)
    });

    it("the type field paints nothing before the read names a type (EDT-04, DD-330, DD-873)", () => {
        // The badge rides the stored entity's raw type; until the read answers
        // there is no entity to name, so neither a badge nor a picker shows.
        const { fixture, compiled } = setup();
        fixture.detectChanges();

        expect(compiled.querySelector(".aurelius-editor-type")).toBeNull();
        expect(compiled.querySelector(".aurelius-editor-picker")).toBeNull();
    });
});
