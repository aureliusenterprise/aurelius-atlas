# 18.9 A data entity uses other data entities

- **Status:** in review
- **Pull request:** #543
- **Records:** DD-997 to DD-1001 (here), DV-211 (deviations). Adds EUS-01 to EUS-10. Relies on
  [ADR 058](../../docs/architecture/adr/058-a-new-catalogue-starts-with-the-m4i-data-dictionary-types.md)
  (the m4i types ship and version with the server), MDL-02 (the loader creates a type the store lacks),
  REL-04 (`validateRelationship`), REL-09 (`deleteVertex` for relationship edges), LAS-05 (the derived
  relations), DET-16 (the layout table), DET-11 (the details blacklist), EDT-13 and EDT-14 (the relationship
  pickers), and SHL-08 (the catalogue guard).

## Scope

A data entity can sit under one parent data entity (`m4i_parent_entity_assignment`, 18.2), and that is the
only link two data entities can have. A catalogue also needs to say that one data entity uses another: an
order uses the customer it is placed by, a capacity plan uses the production orders it plans for. That link
is not a hierarchy. An entity uses many and is used by many, and the link says nothing about where either
entity sits.

This increment adds that link to the m4i data dictionary and to the webapp. Both directions are editable: a
person can record "Order uses Customer" from the order's editor or "Customer is used by Order" from the
customer's editor, and both pages show the result.

In scope:

1. The relationship type `m4i_data_entity_usage`: `uses` and `usedBy`, both `SET` ends on
   `m4i_data_entity`, an association that propagates no classification (EUS-01, DD-997).
2. Saving either end through the Atlas wire door or the view door makes one relationship, read back on both
   ends (EUS-02).
3. An entity never uses itself (EUS-03, DD-998). Two entities may use each other (EUS-04).
4. Deleting either entity ends the link, soft or hard (EUS-05, DD-999, DV-211).
5. A store loaded before this increment gains the type at its next start (EUS-06).
6. `sample_data.zip` ships eight usage links, and `small.zip` declares the type (EUS-07).
7. The data entity's details page draws **Uses** and **Used By** boxes, counts them in the stats bar and links
   them in the side navigation. The editor offers a **Uses** and a **Used By** picker, in English and Dutch
   (EUS-08).
8. The search derivation does not follow a usage link, so no search document changes (EUS-09, DD-1000).

Out of scope:

- Usage links for other types (datasets, fields, data attributes). Only data entities get the type.
- Search filters and facets on usage ("entities that use Customer"). They would add a relation field to the
  search document and take the derivation version to `5`.
- A graph view of usage links.
- Governance rules over usage, such as "uses a deprecated entity".
- A migration: the loader creates the new type in an existing store, so none is needed.

## Semantics

Each rule is enforced by a test that names its id (`@pytest.mark.covers(..., rules=[...])`, ADR 056).

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| ------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| EUS-01 | The dictionary declares `m4i_data_entity_usage` at type version `1.0`: end 1 `uses` and end 2 `usedBy`, both of type `m4i_data_entity`, cardinality `SET`, no constraint; category `ASSOCIATION`; `propagateTags` `NONE`; options `noSelfReference` and `deleteWithEitherEnd`, both `true`. `m4i_data_entity` declares no mirrored attribute.                                                                                                                                                                                             |
| EUS-02 | A save naming entities on `uses` of an entity, or on `usedBy` of an entity, creates one relationship per pair with the using entity on end 1. The using entity reads the used one on `uses`; the used entity reads the using one on `usedBy`.                                                                                                                                                                                                                                                                                             |
| EUS-03 | A relationship of a type whose option `noSelfReference` is `true` cannot have one entity on both ends. An entity save or a relationship create that would make one is refused with `RELATIONSHIP_CRUD_INVALID_PARAMS`, naming the type and the entity, and nothing is written. A type without the option is not affected.                                                                                                                                                                                                                 |
| EUS-04 | Two entities may use each other: Order uses Customer and Customer uses Order are two relationships, and neither save is refused.                                                                                                                                                                                                                                                                                                                                                                                                          |
| EUS-05 | A soft delete of an entity marks `DELETED` every active relationship of a type whose option `deleteWithEitherEnd` is `true`, whichever end the entity is on (DV-211). The other entity stays `ACTIVE` and no longer reads the deleted one on its usage end. A hard delete removes the relationships, as for every type.                                                                                                                                                                                                                   |
| EUS-06 | A store holding the dictionary without the usage type creates it at the next start, and `m4i_data_entity` then answers `uses` and `usedBy` beside its other relationship attributes.                                                                                                                                                                                                                                                                                                                                                      |
| EUS-07 | `sample_data.zip` and `small.zip` declare the type as the model does. `sample_data.zip` ships eight links, each held on both ends: Personnel uses Job, Job uses Organization, Organization uses Cost Centre, Company Contacts uses Company Information, Order Processing and Fulfillment uses Customer Order, Inventory and Capacity Planning uses Order Processing and Fulfillment, and Production Performance uses hourly data and downtime events.                                                                                     |
| EUS-08 | The data entity's layout draws a **Uses** box seeded from `uses` and a **Used By** box seeded from `usedBy`, after Child Entities, with the role facets and the score sorts of Child Entities. Each has a stat and a side-navigation entry. The details properties table leaves out both keys. The editor labels the pickers **Uses** and **Used By** (Dutch: **Gebruikt**, **Gebruikt door**). Neither picker is a parent side or a parent group.                                                                                        |
| EUS-09 | No search derivation walks a relationship of `m4i_data_entity_usage`: it joins no derived relation field, breadcrumb or role list, and `DERIVATION_VERSION` stays `4`.                                                                                                                                                                                                                                                                                                                                                                    |
| EUS-10 | One save may turn a link around, in both directions: a save of entity 1 that empties one usage end (naming entity 2 before) and names entity 2 on the other end ends the old relationship and creates the new one, on the wire door and the view door, in either order of the two sections. Afterwards entity 1 holds entity 2 on the new end only, and entity 2 holds entity 1 on the opposite end only. The view door tells the two edges of a pair apart by their direction, so it never takes the old edge for the new one (DD-1001). |

## Java origin

The type is Aurelius's own model (ADR 058), so it ports no Java class. Two Apache Atlas 2.4.0 rules bear on it:

- `AtlasRelationshipStoreV2.validateRelationship` checks the type, the ends, the end types and the
  propagation of a relationship. It does not refuse a relationship whose two ends are one entity. Aurelius
  keeps that for every type and refuses it only for a type that opts in with `noSelfReference` (EUS-03).
- `DeleteHandlerV1.deleteVertex` deletes, on a soft delete, only the relationship edges coming into the
  deleted vertex. Relationship attributes are not among `getAllAttributes`, so `deleteTypeVertex` leaves the
  outgoing relationship edges `ACTIVE`, and the other end reads the deleted entity with `entityStatus`
  `DELETED`. Aurelius ports that as is (REL-09) and adds the opt-in `deleteWithEitherEnd`, which also ends
  the outgoing edges of the type (EUS-05, DV-211).

## Deviations

- **DV-211 (Delete):** On a soft delete, Atlas keeps `ACTIVE` the relationships going out of the deleted
  entity, so the entity at their other end still lists it. For a type with the option `deleteWithEitherEnd`,
  Aurelius marks those relationships `DELETED` too, so a deleted data entity no longer shows under
  **Used By** of the entities it used. Every other type deletes as Atlas does.

## Acceptance

- Unit: `libs/python/aurelius-atlas-core/tests/test__data_entity_usage.py` (EUS-01 to EUS-07 and EUS-09: the
  type's shape, a save from either side, the self-reference refusal and its scope, a cycle, a soft and a hard
  delete of the middle of a chain, a store loaded without the type, the sample import, and the derivation).
  `libs/python/aurelius-atlas-core/tests/test__m4i_models.py` keeps every bundle's typedefs equal to the model.
- Turning a link around (EUS-10): `test__data_entity_usage.py` on the wire door,
  `apps/aurelius-atlas-server/tests/test__view_mutation_usage.py` on the view door in both section orders, and
  the e2e below through the editor.
- Webapp: `layouts.spec.ts` and `details.component.spec.ts` (EUS-08: the boxes, stats and navigation),
  `form-fields.spec.ts` (EUS-08: the two pickers, neither a parent side), `i18n-completeness.spec.ts` and
  `attribute-labels.spec.ts` (the four new dictionary keys in both catalogues).
- E2E: `apps/aurelius-atlas-webapp/e2e/test__aurelius_atlas_webapp_data_entity_usage.py` (EUS-02, EUS-05,
  EUS-08: the editor links two entities, both pages show the link, and a soft delete empties Used By).
- Parity: the type and both options are Aurelius's own model. The frozen `atlas-dev` oracle holds no usage
  link, so no scenario changes.
