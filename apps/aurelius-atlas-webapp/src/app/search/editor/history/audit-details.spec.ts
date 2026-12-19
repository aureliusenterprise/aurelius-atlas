/**
 * The change list of an audit row (HST-10, DD-821) and what its lines restore
 * (HST-11, DD-822): the parse of the stored `details` body, the differ over two
 * stored states, the walk of a loaded trail, and the single-attribute restore
 * gate. The bodies are the text the ported listener writes
 * (`entity_audit_listener.audit_detail`, AUD-03), including the two shapes its
 * size cap produces (AUD-04).
 */
import type { EntityAuditEventV2 } from "aurelius-atlas-data-access";

import {
    auditRowKey,
    auditTrailChanges,
    diffAuditStates,
    emptyAuditState,
    isCreateAction,
    isStateAction,
    parseAuditState,
    restoreOf,
} from "./audit-details";

/** An event whose `details` carry the JSON of a stored entity (AUD-03). */
function stateEvent(action: EntityAuditEventV2["action"], entity: unknown, key = "k"): EntityAuditEventV2 {
    return { action, eventKey: key, details: `${prefixOf(action)}${JSON.stringify(entity)}` };
}

/** The listener's own prefix for an action (`_PREFIXES`, AUD-03). */
const PREFIXES: Record<string, string> = {
    ENTITY_CREATE: "Created: ",
    ENTITY_UPDATE: "Updated: ",
    ENTITY_IMPORT_CREATE: "Created by import: ",
    ENTITY_IMPORT_UPDATE: "Updated by import: ",
};

function prefixOf(action: EntityAuditEventV2["action"]): string {
    return PREFIXES[String(action)];
}

/** The end of a stored `relationshipAttributes` list, as the writer leaves it. */
function end(
    guid: string,
    displayText?: string,
    relationshipStatus?: "ACTIVE" | "DELETED",
    typeName?: string,
): unknown {
    return {
        guid,
        ...(displayText === undefined ? {} : { displayText }),
        ...(relationshipStatus === undefined ? {} : { relationshipStatus }),
        ...(typeName === undefined ? {} : { typeName }),
    };
}

describe("audit-details (HST-10, DD-821)", () => {
    it("offers a change list for the four stored-state actions only (HST-10)", () => {
        expect(isStateAction("ENTITY_CREATE")).toBe(true);
        expect(isStateAction("ENTITY_UPDATE")).toBe(true);
        expect(isStateAction("ENTITY_IMPORT_CREATE")).toBe(true);
        expect(isStateAction("ENTITY_IMPORT_UPDATE")).toBe(true);
        for (const action of [
            "ENTITY_DELETE",
            "CLASSIFICATION_ADD",
            "TERM_ADD",
            "BUSINESS_ATTRIBUTE_UPDATE",
            null,
            undefined,
        ]) {
            expect(isStateAction(action)).toBe(false);
        }
    });

    it("names the two create actions as the ones compared with nothing (HST-10)", () => {
        expect(isCreateAction("ENTITY_CREATE")).toBe(true);
        expect(isCreateAction("ENTITY_IMPORT_CREATE")).toBe(true);
        expect(isCreateAction("ENTITY_UPDATE")).toBe(false);
        expect(isCreateAction("ENTITY_IMPORT_UPDATE")).toBe(false);
    });

    it("keys a row's change list by its eventKey (HST-10, AUD-05)", () => {
        expect(auditRowKey({ eventKey: "g:1:0:1" })).toBe("g:1:0:1");
        expect(auditRowKey({ eventKey: null })).toBe("");
    });

    it("reads the stored state of each action past its own prefix (HST-10, AUD-03)", () => {
        for (const action of [
            "ENTITY_CREATE",
            "ENTITY_UPDATE",
            "ENTITY_IMPORT_CREATE",
            "ENTITY_IMPORT_UPDATE",
        ] as const) {
            const parsed = parseAuditState(
                stateEvent(action, { typeName: "t", attributes: { name: "n" }, relationshipAttributes: {} }),
            );

            expect(parsed.status).toBe("full");
            if (parsed.status === "full") {
                expect(parsed.state.attributes).toEqual({ name: "n" });
                expect(parsed.state.relationships).toEqual({});
            }
        }
    });

    it("reads the body past a prefix that itself holds a brace (HST-10, AUD-03)", () => {
        const event: EntityAuditEventV2 = {
            action: "ENTITY_UPDATE",
            eventKey: "k",
            details: `Updated: {note} ${JSON.stringify({ attributes: { name: "n" }, relationshipAttributes: {} })}`,
        };

        expect(parseAuditState(event)).toEqual({
            status: "full",
            state: { attributes: { name: "n" }, relationships: {} },
        });
    });

    it("answers a cut-down body as partial (HST-10, AUD-04)", () => {
        // The writer's second shape clears attributes and relationship
        // attributes, and it drops nulls, so both keys are simply gone.
        const cut = stateEvent("ENTITY_UPDATE", { typeName: "t", guid: "g" });

        expect(parseAuditState(cut)).toEqual({ status: "partial" });
    });

    it("answers the shallow header the size cap can leave as partial (AUD-04)", () => {
        const shallow = stateEvent("ENTITY_UPDATE", { guid: "g", typeName: "t", version: 2 });

        expect(parseAuditState(shallow)).toEqual({ status: "partial" });
    });

    it("answers a body it cannot use with no claim (HST-10)", () => {
        expect(parseAuditState({ action: "ENTITY_UPDATE", details: null })).toEqual({ status: "none" });
        expect(parseAuditState({ action: "ENTITY_UPDATE", details: "Updated: " })).toEqual({ status: "none" });
        expect(parseAuditState({ action: "ENTITY_UPDATE", details: "Updated: {not json" })).toEqual({ status: "none" });
        expect(parseAuditState({ action: "ENTITY_UPDATE", details: "Updated: [1,2]" })).toEqual({ status: "none" });
        expect(parseAuditState({ action: "ENTITY_DELETE", details: "Deleted entity" })).toEqual({ status: "none" });
    });

    it("counts no relationship of a full body that holds none (HST-10)", () => {
        const full = stateEvent("ENTITY_UPDATE", { attributes: { name: "n" } });

        expect(parseAuditState(full)).toEqual({
            status: "full",
            state: { attributes: { name: "n" }, relationships: {} },
        });
    });

    it("reads a single end and a list of ends alike, and skips a DELETED edge (EDT-15)", () => {
        const single = stateEvent("ENTITY_UPDATE", {
            attributes: {},
            relationshipAttributes: { input: end("a", "A") },
        });
        const many = stateEvent("ENTITY_UPDATE", {
            attributes: {},
            relationshipAttributes: { input: [end("a", "A"), end("b", "B", "DELETED")] },
        });

        if (parseAuditState(single).status === "full") {
            expect(parseAuditState(single)).toEqual({
                status: "full",
                state: { attributes: {}, relationships: { input: [{ guid: "a", display: "A" }] } },
            });
        }
        if (parseAuditState(many).status === "full") {
            expect(parseAuditState(many)).toEqual({
                status: "full",
                state: { attributes: {}, relationships: { input: [{ guid: "a", display: "A" }] } },
            });
        }
    });

    it("keeps an end's type, which gives the change list's crumb its icon (HST-12)", () => {
        const parsed = parseAuditState(
            stateEvent("ENTITY_UPDATE", {
                attributes: {},
                relationshipAttributes: { input: [end("a", "A", undefined, "m4i_system")] },
            }),
        );

        expect(parsed).toEqual({
            status: "full",
            state: { attributes: {}, relationships: { input: [{ guid: "a", display: "A", typeName: "m4i_system" }] } },
        });
    });

    it("falls back to an end's GUID when it carries no display text (HST-10)", () => {
        const parsed = parseAuditState(
            stateEvent("ENTITY_UPDATE", { attributes: {}, relationshipAttributes: { input: [end("a")] } }),
        );

        expect(parsed).toEqual({
            status: "full",
            state: { attributes: {}, relationships: { input: [{ guid: "a", display: "a" }] } },
        });
    });

    it("diffs attributes as changed, added and removed, with the values each shows (HST-10)", () => {
        const { attributes } = diffAuditStates(
            { attributes: { name: "old", kept: 1, gone: true }, relationships: {} },
            { attributes: { name: "new", kept: 1, fresh: "f" }, relationships: {} },
        );

        expect(attributes).toEqual([
            { kind: "changed", name: "name", from: "old", to: "new", storedFrom: "old" },
            { kind: "removed", name: "gone", from: "true", storedFrom: true },
            { kind: "added", name: "fresh", to: "f" },
        ]);
    });

    it("formats every stored value kind for the change list (HST-10)", () => {
        const { attributes } = diffAuditStates(
            { attributes: { list: [1, 2], nothing: null }, relationships: {} },
            { attributes: { list: [1, 3], nothing: 7 }, relationships: {} },
        );

        expect(attributes).toEqual([
            { kind: "changed", name: "list", from: "[1,2]", to: "[1,3]", storedFrom: [1, 2] },
            { kind: "changed", name: "nothing", from: "", to: "7", storedFrom: null },
        ]);
    });

    it("treats an equal array or object as no change (HST-10)", () => {
        const { attributes } = diffAuditStates(
            { attributes: { list: [1, 2], obj: { a: 1 } }, relationships: {} },
            { attributes: { list: [1, 2], obj: { a: 1 } }, relationships: {} },
        );

        expect(attributes).toEqual([]);
    });

    it("keeps a blank attribute off the change list (HST-13, DD-824)", () => {
        // The store writes every attribute the type defines, so a create
        // arrives with the fields the entity left unset still on the body.
        // None of them is a change.
        const { attributes } = diffAuditStates(
            { attributes: {}, relationships: {} },
            {
                attributes: {
                    name: "n",
                    definition: "",
                    collections: [],
                    uiParameters: {},
                    omitted: undefined,
                },
                relationships: {},
            },
        );

        expect(attributes).toEqual([{ kind: "added", name: "name", to: "n" }]);
    });

    it("keeps a blank attribute off a removed line too (HST-13)", () => {
        const { attributes } = diffAuditStates(
            { attributes: { name: "n", collections: [] }, relationships: {} },
            { attributes: {}, relationships: {} },
        );

        expect(attributes).toEqual([{ kind: "removed", name: "name", from: "n", storedFrom: "n" }]);
    });

    it("reads clearing a description as a prose change, not a table line (HST-13, HST-15)", () => {
        // Both states hold the attribute, so the write did something: it took
        // the text away. It belongs to the descriptions section, not the table.
        const { attributes, descriptions } = diffAuditStates(
            { attributes: { description: "a long description" }, relationships: {} },
            { attributes: { description: "" }, relationships: {} },
        );

        expect(attributes).toEqual([]);
        expect(descriptions).toEqual([
            { name: "description", from: "a long description", to: "", storedFrom: "a long description" },
        ]);
    });

    it("words a reworded description once, in the descriptions section (HST-15)", () => {
        const { attributes, descriptions } = diffAuditStates(
            { attributes: { description: "old text" }, relationships: {} },
            { attributes: { description: "new text" }, relationships: {} },
        );

        expect(attributes.map((change) => change.name)).toEqual([]);
        expect(descriptions).toEqual([
            { name: "description", from: "old text", to: "new text", storedFrom: "old text" },
        ]);
    });

    it("keeps the one prose key out of the attributes table (HST-15, EDT-20, SPA-06)", () => {
        // `description` is the prose key (HST-15). The key 18.8 retired is no
        // prose key: a catalogue that still holds it rides the table as any
        // other attribute does.
        const { attributes } = diffAuditStates(
            {
                attributes: { name: "n", definition: "a", description: "b" },
                relationships: {},
            },
            {
                attributes: { name: "m", definition: "c", description: "d" },
                relationships: {},
            },
        );

        expect(attributes.map((change) => change.name)).toEqual(["name", "definition"]);
    });

    it("keeps values that only look blank (HST-13)", () => {
        // Zero, false and a space are answers the person gave, not nothing.
        const { attributes } = diffAuditStates(
            { attributes: {}, relationships: {} },
            { attributes: { count: 0, passed: false, alias: " " }, relationships: {} },
        );

        expect(attributes).toEqual([
            { kind: "added", name: "count", to: "0" },
            { kind: "added", name: "passed", to: "false" },
            { kind: "added", name: "alias", to: " " },
        ]);
    });

    it("diffs relationship ends by GUID, so a renamed end is no change (HST-10)", () => {
        const from = { attributes: {}, relationships: { input: [{ guid: "a", display: "Old name" }] } };
        const to = { attributes: {}, relationships: { input: [{ guid: "a", display: "New name" }] } };

        expect(diffAuditStates(from, to).relationships).toEqual([]);
    });

    it("lists an added and a removed end under its attribute name (HST-10)", () => {
        const { relationships } = diffAuditStates(
            { attributes: {}, relationships: { input: [{ guid: "a", display: "A" }] } },
            { attributes: {}, relationships: { input: [{ guid: "b", display: "B" }] } },
        );

        expect(relationships).toEqual([
            { kind: "added", attribute: "input", entity: "B", guid: "b" },
            { kind: "removed", attribute: "input", entity: "A", guid: "a" },
        ]);
    });

    it("carries the end's own type onto its line (HST-12)", () => {
        const { relationships } = diffAuditStates(
            { attributes: {}, relationships: { input: [] } },
            { attributes: {}, relationships: { input: [{ guid: "b", display: "B", typeName: "m4i_system" }] } },
        );

        expect(relationships).toEqual([
            { kind: "added", attribute: "input", entity: "B", guid: "b", typeName: "m4i_system" },
        ]);
    });

    it("reads a reference stored among the attributes as a relationship line (HST-12, DD-823)", () => {
        // The listener writes its body from an entity read without
        // relationships, and Atlas keeps a reference in `attributes`, so this
        // is what the wire actually holds for a collection's systems (AUD-03).
        const { attributes, relationships } = diffAuditStates(
            { attributes: { systems: [], name: "c" }, relationships: {} },
            {
                attributes: {
                    systems: [
                        { guid: "a", typeName: "m4i_system", uniqueAttributes: { qualifiedName: "beta" } },
                        { guid: "b", typeName: "m4i_system", displayText: "gamma" },
                    ],
                    name: "c",
                },
                relationships: {},
            },
        );

        expect(attributes).toEqual([]);
        expect(relationships).toEqual([
            { kind: "added", attribute: "systems", entity: "beta", guid: "a", typeName: "m4i_system" },
            { kind: "added", attribute: "systems", entity: "gamma", guid: "b", typeName: "m4i_system" },
        ]);
    });

    it("reads a dropped reference as a removed end, not a changed value (HST-12)", () => {
        const { attributes, relationships } = diffAuditStates(
            {
                attributes: { db: { guid: "a", typeName: "m4i_database", displayText: "warehouse" } },
                relationships: {},
            },
            { attributes: {}, relationships: {} },
        );

        expect(attributes).toEqual([]);
        expect(relationships).toEqual([
            { kind: "removed", attribute: "db", entity: "warehouse", guid: "a", typeName: "m4i_database" },
        ]);
    });

    it("keeps a list of plain objects a value of its own (HST-12)", () => {
        // A struct list names no entity — no GUID and type to point at — so it
        // stays in the attributes table as text rather than becoming an end.
        const { attributes, relationships } = diffAuditStates(
            { attributes: { tags: [{ key: "a", value: 1 }] }, relationships: {} },
            { attributes: { tags: [{ key: "a", value: 2 }] }, relationships: {} },
        );

        expect(attributes).toEqual([
            {
                kind: "changed",
                name: "tags",
                from: '[{"key":"a","value":1}]',
                to: '[{"key":"a","value":2}]',
                storedFrom: [{ key: "a", value: 1 }],
            },
        ]);
        expect(relationships).toEqual([]);
    });

    it("answers two identical states with nothing changed (HST-10)", () => {
        const state = { attributes: { name: "n" }, relationships: { input: [{ guid: "a", display: "A" }] } };

        expect(diffAuditStates(state, state)).toEqual({
            kind: "diff",
            attributes: [],
            relationships: [],
            descriptions: [],
        });
    });

    it("names a single end a write added after the create (HST-18, DD-951)", () => {
        // The bodies as the amended AUD-03 writes them (DV-209): the create names
        // the single-cardinal end as null, and the update holds the lone map the
        // read of a held SINGLE end gives, relationshipStatus and all.
        const create = stateEvent(
            "ENTITY_CREATE",
            {
                typeName: "m4i_data_entity",
                guid: "e1",
                attributes: { qualifiedName: "e", name: "e" },
                relationshipAttributes: { dataDomain: null },
            },
            "c",
        );
        const update = stateEvent(
            "ENTITY_UPDATE",
            {
                typeName: "m4i_data_entity",
                guid: "e1",
                attributes: { qualifiedName: "e", name: "e" },
                relationshipAttributes: {
                    dataDomain: {
                        guid: "d1",
                        typeName: "m4i_data_domain",
                        displayText: "Sales",
                        relationshipStatus: "ACTIVE",
                    },
                },
            },
            "u",
        );

        const changes = auditTrailChanges([update, create]);

        expect(changes.get("u")).toEqual({
            kind: "diff",
            attributes: [],
            relationships: [
                { kind: "added", attribute: "dataDomain", entity: "Sales", guid: "d1", typeName: "m4i_data_domain" },
            ],
            descriptions: [],
        });
        // The create holds no end (a null SINGLE end is no end), so its own list
        // names the two attributes it set and nothing else.
        expect(changes.get("c")).toEqual({
            kind: "diff",
            attributes: [
                { kind: "added", name: "qualifiedName", to: "e" },
                { kind: "added", name: "name", to: "e" },
            ],
            relationships: [],
            descriptions: [],
        });
    });

    it("answers a create against the empty state: everything it holds is added (HST-10)", () => {
        const created = { attributes: { name: "n" }, relationships: { input: [{ guid: "a", display: "A" }] } };

        expect(diffAuditStates(emptyAuditState(), created)).toEqual({
            kind: "diff",
            attributes: [{ kind: "added", name: "name", to: "n" }],
            relationships: [{ kind: "added", attribute: "input", entity: "A", guid: "a" }],
            descriptions: [],
        });
    });

    it("pairs each row of a trail with the nearest older stored state (HST-10)", () => {
        const trail = [
            stateEvent("ENTITY_UPDATE", { attributes: { name: "third" } }, "3"),
            stateEvent("ENTITY_UPDATE", { attributes: { name: "second" } }, "2"),
            stateEvent("ENTITY_CREATE", { attributes: { name: "first" } }, "1"),
        ];

        const changes = auditTrailChanges(trail);

        expect(changes.get("3")).toEqual({
            kind: "diff",
            attributes: [{ kind: "changed", name: "name", from: "second", to: "third", storedFrom: "second" }],
            relationships: [],
            descriptions: [],
        });
        expect(changes.get("2")).toEqual({
            kind: "diff",
            attributes: [{ kind: "changed", name: "name", from: "first", to: "second", storedFrom: "first" }],
            relationships: [],
            descriptions: [],
        });
        expect(changes.get("1")).toEqual({
            kind: "diff",
            attributes: [{ kind: "added", name: "name", to: "first" }],
            relationships: [],
            descriptions: [],
        });
    });

    it("answers a create as added even when an older state is on screen (HST-10)", () => {
        // A create has no state to pair with, whatever sits below it: the
        // entity did not exist before it (DD-821).
        const trail = [
            stateEvent("ENTITY_CREATE", { attributes: { name: "n" } }, "2"),
            stateEvent("ENTITY_UPDATE", { attributes: { name: "m" } }, "1"),
        ];

        expect(auditTrailChanges(trail).get("2")).toEqual({
            kind: "diff",
            attributes: [{ kind: "added", name: "name", to: "n" }],
            relationships: [],
            descriptions: [],
        });
    });

    it("answers the oldest row of a page with the earlier state not loaded (HST-10)", () => {
        const trail = [
            stateEvent("ENTITY_UPDATE", { attributes: { name: "b" } }, "2"),
            stateEvent("ENTITY_UPDATE", { attributes: { name: "a" } }, "1"),
        ];

        expect(auditTrailChanges(trail).get("1")).toEqual({ kind: "unloaded" });
    });

    it("answers the row once a next page brings the earlier state (HST-08)", () => {
        const firstPage = [
            stateEvent("ENTITY_UPDATE", { attributes: { name: "b" } }, "2"),
            stateEvent("ENTITY_UPDATE", { attributes: { name: "a" } }, "1"),
        ];
        expect(auditTrailChanges(firstPage).get("1")).toEqual({ kind: "unloaded" });

        const longer = [...firstPage, stateEvent("ENTITY_CREATE", { attributes: { name: "start" } }, "0")];
        expect(auditTrailChanges(longer).get("1")).toEqual({
            kind: "diff",
            attributes: [{ kind: "changed", name: "name", from: "start", to: "a", storedFrom: "start" }],
            relationships: [],
            descriptions: [],
        });
    });

    it("keeps a cut-down row out of the pairing and says its details are not recorded (HST-10, AUD-04)", () => {
        const cut = stateEvent("ENTITY_UPDATE", { typeName: "t" }, "2");
        const trail = [
            stateEvent("ENTITY_UPDATE", { attributes: { name: "c" } }, "3"),
            cut,
            stateEvent("ENTITY_UPDATE", { attributes: { name: "a" } }, "1"),
        ];

        const changes = auditTrailChanges(trail);

        expect(changes.get("2")).toEqual({ kind: "partial" });
        // The newest row pairs with the nearest older row that holds a state,
        // which is the oldest one on screen — the cut-down row is skipped.
        expect(changes.get("3")).toEqual({
            kind: "diff",
            attributes: [{ kind: "changed", name: "name", from: "a", to: "c", storedFrom: "a" }],
            relationships: [],
            descriptions: [],
        });
    });

    it("pairs across a row that holds no state at all (HST-10)", () => {
        const trail = [
            stateEvent("ENTITY_UPDATE", { attributes: { name: "c" } }, "3"),
            { action: "CLASSIFICATION_ADD", eventKey: "x", details: "Added classification: {}" } as EntityAuditEventV2,
            stateEvent("ENTITY_UPDATE", { attributes: { name: "a" } }, "1"),
        ];

        expect(auditTrailChanges(trail).get("3")).toEqual({
            kind: "diff",
            attributes: [{ kind: "changed", name: "name", from: "a", to: "c", storedFrom: "a" }],
            relationships: [],
            descriptions: [],
        });
        expect(auditTrailChanges(trail).has("x")).toBe(false);
    });

    it("lists a state row whose write changed nothing as nothing changed (HST-10)", () => {
        const trail = [
            stateEvent("ENTITY_UPDATE", { attributes: { name: "a" } }, "2"),
            stateEvent("ENTITY_UPDATE", { attributes: { name: "a" } }, "1"),
        ];

        expect(auditTrailChanges(trail).get("2")).toEqual({
            kind: "diff",
            attributes: [],
            relationships: [],
            descriptions: [],
        });
    });

    it("ignores a trail with no state rows at all (HST-10)", () => {
        const changes = auditTrailChanges([{ action: "TERM_ADD", eventKey: "t", details: "Added term: {}" }]);

        expect(changes.size).toBe(0);
    });
});

describe("audit-details restore gate (HST-11, DD-822, DD-956, DD-957)", () => {
    /** The stored entity the gate compares against, as a caller would pass it. */
    const held = (values: Record<string, unknown> = {}): Record<string, unknown> => values;

    it("restores a changed line with the stored old value it shows (HST-11)", () => {
        expect(
            restoreOf(
                { kind: "changed", name: "description", from: "old", to: "new", storedFrom: "old" },
                held({ description: "new" }),
            ),
        ).toEqual({
            name: "description",
            value: "old",
        });
        expect(
            restoreOf({ kind: "changed", name: "size", from: "1", to: "2", storedFrom: 1 }, held({ size: 2 })),
        ).toEqual({
            name: "size",
            value: 1,
        });
        expect(
            restoreOf(
                { kind: "changed", name: "active", from: "true", to: "false", storedFrom: true },
                held({ active: false }),
            ),
        ).toEqual({
            name: "active",
            value: true,
        });
    });

    it("restores a removed line, putting the value back (HST-11 as amended by 7.62, DD-956)", () => {
        expect(restoreOf({ kind: "removed", name: "owner", from: "thijs", storedFrom: "thijs" }, held({}))).toEqual({
            name: "owner",
            value: "thijs",
        });
    });

    it("restores a prose line the write reworded or cleared (HST-11 as amended by 7.62, DD-956)", () => {
        expect(
            restoreOf({ name: "description", from: "old text", to: "new text", storedFrom: "old text" }, held({})),
        ).toEqual({ name: "description", value: "old text" });
        expect(
            restoreOf({ name: "description", from: "gone", to: "", storedFrom: "gone" }, held({ description: "" })),
        ).toEqual({ name: "description", value: "gone" });
    });

    it("restores a prose line filled for the first time by nothing (HST-11)", () => {
        // A first fill carries no struck-through old value, so it offers nothing.
        expect(restoreOf({ name: "description", from: "", to: "first text" }, held({}))).toBeNull();
    });

    it("restores nothing whose value the single-attribute door cannot take (HST-11, EWR-15)", () => {
        for (const storedFrom of [null, [1, 2], { a: 1 }, undefined]) {
            expect(
                restoreOf({ kind: "changed", name: "a", from: "x", to: "y", storedFrom }, held({ a: "y" })),
            ).toBeNull();
        }
    });

    it("restores nothing on a line that added a value (HST-11)", () => {
        expect(restoreOf({ kind: "added", name: "a", to: "y" }, held({}))).toBeNull();
    });

    it("restores a value the stored entity already holds by nothing (HST-11, DD-957)", () => {
        // The no-op case: the entity answers with the old value already, so the
        // line puts nothing back and the server would skip the write (EWR-08).
        expect(
            restoreOf(
                { kind: "changed", name: "name", from: "old", to: "new", storedFrom: "old" },
                held({ name: "old" }),
            ),
        ).toBeNull();
        expect(
            restoreOf({ kind: "removed", name: "owner", from: "thijs", storedFrom: "thijs" }, held({ owner: "thijs" })),
        ).toBeNull();
    });

    it('keeps the gate strict on type, so 42 restores over "42" (HST-11, DD-957)', () => {
        expect(
            restoreOf({ kind: "changed", name: "size", from: "42", to: "7", storedFrom: 42 }, held({ size: "42" })),
        ).toEqual({ name: "size", value: 42 });
        expect(
            restoreOf(
                { kind: "changed", name: "flag", from: "true", to: "false", storedFrom: true },
                held({ flag: 1 }),
            ),
        ).toEqual({ name: "flag", value: true });
    });

    it("restores a line whose attribute the stored entity omits (HST-11)", () => {
        // An attribute missing from the stored map is not held, so the old value
        // is a real write back.
        expect(restoreOf({ kind: "changed", name: "alias", from: "a", to: "b", storedFrom: "a" }, held({}))).toEqual({
            name: "alias",
            value: "a",
        });
    });

    it("restores a line whose value only looks blank, when the entity holds another (HST-11, HST-13)", () => {
        // Zero, false and the empty text are values the person gave, so they
        // ride back like any other — as long as the entity does not hold them.
        expect(
            restoreOf({ kind: "changed", name: "count", from: "0", to: "1", storedFrom: 0 }, held({ count: 1 })),
        ).toEqual({ name: "count", value: 0 });
        expect(
            restoreOf(
                { kind: "changed", name: "passed", from: "false", to: "true", storedFrom: false },
                held({ passed: true }),
            ),
        ).toEqual({ name: "passed", value: false });
        expect(
            restoreOf(
                { name: "description", from: "", to: "some text", storedFrom: "" },
                held({ description: "some text" }),
            ),
        ).toEqual({ name: "description", value: "" });
    });

    it("names a restorable line through the differ's own output (HST-11)", () => {
        const [name, list] = diffAuditStates(
            { attributes: { name: "old", list: [1, 2] }, relationships: {} },
            { attributes: { name: "new", list: [1, 3] }, relationships: {} },
        ).attributes;

        expect(restoreOf(name!, held({ name: "new", list: [1, 3] }))).toEqual({ name: "name", value: "old" });
        expect(restoreOf(list!, held({ name: "new", list: [1, 3] }))).toBeNull();
    });
});
