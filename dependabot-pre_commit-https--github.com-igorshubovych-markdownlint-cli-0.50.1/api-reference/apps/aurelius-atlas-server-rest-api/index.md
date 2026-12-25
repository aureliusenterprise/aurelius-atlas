# aurelius-atlas-server REST API

This page lists every endpoint the Aurelius Atlas server answers in this version of the docs. It covers the Apache Atlas 2.4.0 REST API under `/api/atlas`, the Aurelius additions under `/api/aurelius/v1`, and the App Search engines under `/api/as/v1`.

## The OpenAPI document

Download [aurelius-atlas-server-openapi.json](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/api-reference/apps/aurelius-atlas-server-openapi.json>). It is an OpenAPI 3.1 document of every operation, with the shapes of its request bodies and responses. Open it in any OpenAPI viewer, such as Swagger Editor (File, Import file). To call an installation from it, pick a server and give the viewer an access token.

The document names two servers:

| Server | What it is |
| --- | --- |
| `https://azure.aurelius-atlas.com` | The AKS installation |
| `https://localhost:21000` | The dev server, started with `npx nx serve aurelius-atlas-server` |

The document's version is 2.4.0, the Apache Atlas REST API version the server keeps. The server release is the version of these docs.

> [!NOTE]
>
> **An installation does not serve this document**
>
> A running server serves its own spec only in development, at `/api/atlas/docs` and `/api/atlas/openapi.json`. In production both answer 404 (SRV-08). This page and the file are the published copy, built from the same routes.

## Signing in

Every operation requires a Keycloak access token of the installation's realm for the server's client, sent as `Authorization: Bearer <token>`. Without one the API answers 401. The exceptions, marked *No sign-in* below, are the probes (`admin/status`, `admin/liveness`, `admin/readiness`), the sign-in and sign-out pages, and the tenancy question the webapp asks before it signs in.

On an installation with tenants, the token's organization picks the tenant whose catalogue the request reads and writes.

## Endpoints

Each operation description starts with its first paragraph. The rule ids point to the increment specs that define the behaviour, and the Java method names point to the Apache Atlas 2.4.0 resource it ports.

### Admin

| Method | Path | What it does |
| --- | --- | --- |
| GET | `/api/atlas/admin/version` | The server's name, release and revision (ADM-01, DV-03). |
| GET | `/api/atlas/admin/status` | The service state, which is always `ACTIVE` while the server runs (ADM-02). No sign-in. |
| GET | `/api/atlas/admin/session` | The user interface settings and the user of this session (ADM-05, AUT-09). |
| GET | `/api/atlas/admin/patches` | `getAtlasPatches`: the typedef patch records, sorted by id (ENS-10, DV-14). |
| GET | `/api/atlas/admin/liveness` | Whether the server runs (ADM-03). No sign-in. |
| GET | `/api/atlas/admin/readiness` | Whether the server can serve requests: its store must be healthy (ADM-04). No sign-in. |
| GET | `/api/atlas/admin/metrics` | `getMetrics`: the counts of the types, entities and classifications the user may read, the server's stats and its system details; a store that is not healthy is `not-connected` (MET-01 to MET-04). |
| GET | `/api/atlas/admin/metricsstats` | `getAllMetrics`: every stored metric, the latest first; with `mininfo`, the default, without the metrics (MHS-02). |
| GET | `/api/atlas/admin/metricsstat/{collection_time}` | `getMetricsByCollectionTime`: the metric stored at that time (MHS-02). |
| GET | `/api/atlas/admin/metricsstats/range` | `getMetricsInTimeRange`: the metrics stored in the range, with the type data of the type names (MHS-03). |
| GET | `/api/atlas/admin/metricsstats/charts` | `getMetricsForChartByTypeNames`: per type name, its counts in the range by state (MHS-04). |
| PUT | `/api/atlas/admin/purge` | `purgeByIds`: remove the `DELETED` entities of a JSON array of GUIDs (EDL-01 to EDL-03). |
| POST | `/api/atlas/admin/export` | `export`: the entities the request reaches, with their types and the result, as a ZIP (EXP-01 to EXP-06). |
| POST | `/api/atlas/admin/import` | `importData`: the form's `data`, an export ZIP, imported as its `request` asks (IMS-01 to IMS-05). |
| POST | `/api/atlas/admin/importfile` | `importFile`: the export ZIP its `fileName` option names, from the server's import folder (IMS-06, DV-125). |
| POST | `/api/atlas/admin/audits` | `getAtlasAudits`: the admin audits the search parameters find (ADA-04); it needs `ADMIN_AUDITS`. |
| POST | `/api/atlas/admin/audits/ageout` | `ageoutAuditData`: the agings the criteria ask for, or with `useAuditConfig` the configuration's, queued as tasks and answered; none queued is 204 (AGE-01 to AGE-03). It needs `ADMIN_AUDITS`. |
| GET | `/api/atlas/admin/audit/{audit_guid}/details` | `getAuditDetails`: the entity headers a purge's audit names, `limit` (10) from `offset` (ADA-05). |
| GET | `/api/atlas/admin/server/{server_name}` | `getCluster`: the server of the full name, with the replication it recorded (REP-01). |
| GET | `/api/atlas/admin/expimp/audit` | `getExportImportAudit`: the audit entries of the values given, the server either end (REP-05). |
| GET | `/api/atlas/admin/tasks` | `getTaskStatus`: the tasks of the `guids` given that exist, in their order, else every task (TSK-06). |
| DELETE | `/api/atlas/admin/tasks` | `deleteTask`: remove the tasks of the `guids` given (TSK-06). |

### Types

| Method | Path | What it does |
| --- | --- | --- |
| GET | `/api/atlas/v2/types/typedef/name/{name}` | `getTypeDefByName`: the definition of any kind with that name, if the user may read it (TYR-01, AUZ-04). |
| GET | `/api/atlas/v2/types/typedef/guid/{guid}` | `getTypeDefByGuid`: the definition of any kind with that GUID, if the user may read it (TYR-02, AUZ-04). |
| GET | `/api/atlas/v2/types/typedefs/headers` | `getTypeDefHeaders`: the headers of the definitions the filter keeps and the user may read (TYR-08, AUZ-14). |
| GET | `/api/atlas/v2/types/typedefs` | `getAllTypeDefs`: the definitions the filter keeps and the user may read, each kind sorted by name. |
| PUT | `/api/atlas/v2/types/typedefs` | `updateAtlasTypeDefs`: update the definitions, all or none, as the request's user (TYR-09, USR-02, AUZ-04). |
| POST | `/api/atlas/v2/types/typedefs` | `createAtlasTypeDefs`: create the definitions, all or none, as the request's user (TYR-09, USR-02, AUZ-04). |
| DELETE | `/api/atlas/v2/types/typedefs` | `deleteAtlasTypeDefs`: delete the definitions, all or none (TYR-10, AUZ-04). |
| DELETE | `/api/atlas/v2/types/typedef/name/{type_name}` | `deleteAtlasTypeByName`: delete the named definition (TYR-10, AUZ-04, CLD-14). |
| GET | `/api/atlas/v2/types/enumdef/name/{name}` | Enumdef By Name |
| GET | `/api/atlas/v2/types/enumdef/guid/{guid}` | Enumdef By Guid |
| GET | `/api/atlas/v2/types/structdef/name/{name}` | Structdef By Name |
| GET | `/api/atlas/v2/types/structdef/guid/{guid}` | Structdef By Guid |
| GET | `/api/atlas/v2/types/classificationdef/name/{name}` | Classificationdef By Name |
| GET | `/api/atlas/v2/types/classificationdef/guid/{guid}` | Classificationdef By Guid |
| GET | `/api/atlas/v2/types/entitydef/name/{name}` | Entitydef By Name |
| GET | `/api/atlas/v2/types/entitydef/guid/{guid}` | Entitydef By Guid |
| GET | `/api/atlas/v2/types/relationshipdef/name/{name}` | Relationshipdef By Name |
| GET | `/api/atlas/v2/types/relationshipdef/guid/{guid}` | Relationshipdef By Guid |
| GET | `/api/atlas/v2/types/businessmetadatadef/name/{name}` | Businessmetadatadef By Name |
| GET | `/api/atlas/v2/types/businessmetadatadef/guid/{guid}` | Businessmetadatadef By Guid |

### Entity

| Method | Path | What it does |
| --- | --- | --- |
| GET | `/api/atlas/v2/entity/guid/{guid}` | `getById`: the entity and the entities it owns (ERD-02, AUZ-11). |
| PUT | `/api/atlas/v2/entity/guid/{guid}` | `partialUpdateEntityAttrByGuid`: set the attribute `name` of the entity to the body (EWR-15). |
| DELETE | `/api/atlas/v2/entity/guid/{guid}` | `deleteByGuid`: the entity and what it owns (EDL-01, EDL-03). |
| GET | `/api/atlas/v2/entity/guid/{guid}/header` | `getHeaderById`: the entity's header with its classifications (ERD-07, AUZ-11). |
| GET | `/api/atlas/v2/entity/uniqueAttribute/type/{type_name}` | `getByUniqueAttributes`: the entity holding the `attr:` values (ERD-08, ERD-09, AUZ-11). |
| PUT | `/api/atlas/v2/entity/uniqueAttribute/type/{type_name}` | `partialUpdateEntityByUniqueAttrs`: partially update the entity holding the `attr:` values (EWR-14). |
| DELETE | `/api/atlas/v2/entity/uniqueAttribute/type/{type_name}` | `deleteByUniqueAttribute`: the entity holding the `attr:` values; they are not checked (EDL-02). |
| GET | `/api/atlas/v2/entity/uniqueAttribute/type/{type_name}/header` | `getEntityHeaderByUniqueAttributes`: the header of the entity holding the `attr:` values (ERD-07, AUZ-11). |
| GET | `/api/atlas/v2/entity/bulk/uniqueAttribute/type/{type_name}` | `getEntitiesByUniqueAttributes`: the entity each `attr_<n>:` set finds (ERD-08, ERD-09). |
| GET | `/api/atlas/v2/entity/bulk` | `getByGuids`: the entities of every `guid`, in order (ERD-01, ERD-02). |
| POST | `/api/atlas/v2/entity/bulk` | `createOrUpdate` of a bulk request: create or update every entity (EWR-02). |
| DELETE | `/api/atlas/v2/entity/bulk` | `deleteByGuids`: the entities of every `guid` and what they own (EDL-01, EDL-02). |
| POST | `/api/atlas/v2/entity` | `createOrUpdate`: create the entity, and the entities it names, or update them (EWR-02). |
| GET | `/api/atlas/v2/entity/guid/{guid}/classification/{classification_name}` | `getClassification`: the entity's classification of the name (CLS-03). |
| DELETE | `/api/atlas/v2/entity/guid/{guid}/classification/{classification_name}` | `deleteClassification`: remove the entity's classification of the name (CLS-09). |
| GET | `/api/atlas/v2/entity/guid/{guid}/classifications` | `getClassifications`: the entity's classifications as a `PList` (CLS-03, AUZ-08). |
| PUT | `/api/atlas/v2/entity/guid/{guid}/classifications` | `updateClassifications`: change the entity's classifications (CLS-08). |
| POST | `/api/atlas/v2/entity/guid/{guid}/classifications` | `addClassifications`: attach the classifications to the entity (CLS-04, CLS-05). |
| PUT | `/api/atlas/v2/entity/uniqueAttribute/type/{type_name}/classifications` | `updateClassificationsByUniqueAttribute` (CLS-06, CLS-08). |
| POST | `/api/atlas/v2/entity/uniqueAttribute/type/{type_name}/classifications` | `addClassificationsByUniqueAttribute` (CLS-04 to CLS-06). |
| DELETE | `/api/atlas/v2/entity/uniqueAttribute/type/{type_name}/classification/{classification_name}` | `deleteClassificationByUniqueAttribute` (CLS-06, CLS-09). |
| POST | `/api/atlas/v2/entity/bulk/classification` | `addClassification`: attach one classification to entities by GUID or by unique attributes (CLS-07). |
| POST | `/api/atlas/v2/entity/bulk/setClassifications` | `setClassifications`: each header's entity gets its classifications; a JSON array of summaries (CLA-04). |
| POST | `/api/atlas/v2/entity/guid/{guid}/businessmetadata` | `addOrUpdateBusinessAttributes`: the body's values set, or with `isOverwrite` all replaced (BMD-01). |
| DELETE | `/api/atlas/v2/entity/guid/{guid}/businessmetadata` | `removeBusinessAttributes`: the body's attributes removed (BMD-01, BMD-05). |
| POST | `/api/atlas/v2/entity/guid/{guid}/businessmetadata/{bm_name}` | `addOrUpdateBusinessAttributes` of one business metadata: the body's values set (BMD-01, BMD-03). |
| DELETE | `/api/atlas/v2/entity/guid/{guid}/businessmetadata/{bm_name}` | `removeBusinessAttributes` of one business metadata: the body's attributes, or all, removed (BMD-05). |
| GET | `/api/atlas/v2/entity/businessmetadata/import/template` | `produceTemplate`: the business metadata import template's header line, as a download (BMI-01). |
| POST | `/api/atlas/v2/entity/businessmetadata/import` | `importBMAttributes`: the form's `file`, a CSV or Excel file of business attribute values (BMI-02 to BMI-05); no file is a blank file name (DV-119). |
| PUT | `/api/atlas/v2/entity/guid/{guid}/labels` | `addLabels`: the body's labels added to the entity's (LBL-01, LBL-03). |
| POST | `/api/atlas/v2/entity/guid/{guid}/labels` | `setLabels`: the entity's labels become those of the body (LBL-01, LBL-02). |
| DELETE | `/api/atlas/v2/entity/guid/{guid}/labels` | `removeLabels`: the body's labels taken from the entity's (LBL-01, LBL-04). |
| PUT | `/api/atlas/v2/entity/uniqueAttribute/type/{type_name}/labels` | `addLabels` to the entity holding the `attr:` values (LBL-01, LBL-03). |
| POST | `/api/atlas/v2/entity/uniqueAttribute/type/{type_name}/labels` | `setLabels` of the entity holding the `attr:` values (LBL-01, LBL-02). |
| DELETE | `/api/atlas/v2/entity/uniqueAttribute/type/{type_name}/labels` | `removeLabels` from the entity holding the `attr:` values (LBL-01, LBL-04). |
| GET | `/api/atlas/v2/entity/{guid}/audit` | `getAuditEvents`: the entity's audit events, sorted and paged, or newest first from a key (AUD-06 to AUD-09). |
| GET | `/api/atlas/v2/entity/bulk/headers` | `getEntityHeaders`: the entities whose classifications changed since `tagUpdateStartTime` (CAU-07). |

### Relationship

| Method | Path | What it does |
| --- | --- | --- |
| PUT | `/api/atlas/v2/relationship` | `update`: the relationship's tag propagation and attributes (REL-07). |
| POST | `/api/atlas/v2/relationship` | `create`: a new relationship between two entities (REL-04, REL-05). |
| GET | `/api/atlas/v2/relationship/guid/{guid}` | `getById`: the relationship, with its ends' headers when `extendedInfo` is true (REL-03, REL-06). |
| DELETE | `/api/atlas/v2/relationship/guid/{guid}` | `deleteById`: soft or hard, as the request may choose (REL-03, REL-08, EDL-04). |

### Discovery

| Method | Path | What it does |
| --- | --- | --- |
| GET | `/api/atlas/v2/search/basic` | `searchUsingBasic`: a search of the query parameters, not validated as the body's is (SRC-11). |
| POST | `/api/atlas/v2/search/basic` | `searchWithParameters`: the entities the body's search finds, validated first (SRC-02, SRC-09). |
| GET | `/api/atlas/v2/search/fulltext` | `searchUsingFullText`: the entities matching `query`, best first, with their scores (FTX-05). |
| GET | `/api/atlas/v2/search/dsl` | `searchUsingDSL`: the entities a DSL query finds, of `typeName` and `classification` (DSE-01, DSE-02). |
| GET | `/api/atlas/v2/search/quick` | `quickSearch` of query parameters: without sub types, only the query's length checked (QSR-01, QSR-02). |
| POST | `/api/atlas/v2/search/quick` | `quickSearch` of `QuickSearchParameters`, validated first (QSR-01 to QSR-04). |
| GET | `/api/atlas/v2/search/suggestions` | `getSuggestions`: terms beginning with `prefixString`, of `fieldName` or the heaviest fields (SUG-01). |
| GET | `/api/atlas/v2/search/attribute` | `searchUsingAttribute`: entities whose attribute starts with the prefix (SRC-11). |
| GET | `/api/atlas/v2/search/saved` | `getSavedSearches`: the acting user's searches, nothing (204) without a profile (SVS-04). |
| PUT | `/api/atlas/v2/search/saved` | `updateSavedSearch`: the acting user's search of the body's GUID (SVS-03). |
| POST | `/api/atlas/v2/search/saved` | `addSavedSearch`: the body's search, saved for the acting user (SVS-02). |
| GET | `/api/atlas/v2/search/saved/execute/guid/{guid}` | `executeSavedSearchByGuid`: the acting user's search of the GUID, run (SVS-06). |
| GET | `/api/atlas/v2/search/saved/execute/{name}` | `executeSavedSearchByName`: the acting user's search of the name, run (SVS-06). |
| GET | `/api/atlas/v2/search/saved/{name}` | `getSavedSearch`: the acting user's search of the name (SVS-04). |
| DELETE | `/api/atlas/v2/search/saved/{guid}` | `deleteSavedSearch`: the acting user's search of the GUID (SVS-05). |

### Lineage

| Method | Path | What it does |
| --- | --- | --- |
| GET | `/api/atlas/v2/lineage/{guid}` | `getLineageGraph`: the entity's lineage in `direction`, `depth` deep (LIN-01 to LIN-05). |
| POST | `/api/atlas/v2/lineage/{guid}` | `getLineageGraph` on demand: within the constraints per GUID of the body (LIN-06, LIN-07). |
| GET | `/api/atlas/v2/lineage/uniqueAttribute/type/{type_name}` | `getLineageByUniqueAttribute`: the lineage of the entity holding the `attr:` values (LIN-01). |

### Glossary

| Method | Path | What it does |
| --- | --- | --- |
| GET | `/api/atlas/v2/glossary` | `getGlossaries`: every glossary, paged and sorted (GLS-05). |
| POST | `/api/atlas/v2/glossary` | `createGlossary` (GLS-02). |
| GET | `/api/atlas/v2/glossary/import/template` | `produceTemplate`: the import template's header line, as a download (GIM-06). |
| POST | `/api/atlas/v2/glossary/import` | `importGlossaryData`: the form's `file`, a CSV or Excel file of terms; no file is no file type (DV-104). |
| GET | `/api/atlas/v2/glossary/term/{term_guid}` | `getGlossaryTerm` (GTM-01). |
| PUT | `/api/atlas/v2/glossary/term/{term_guid}` | `updateGlossaryTerm`: the term of the path's GUID (GTM-04). |
| DELETE | `/api/atlas/v2/glossary/term/{term_guid}` | `deleteGlossaryTerm` (GTM-05). |
| POST | `/api/atlas/v2/glossary/term` | `createGlossaryTerm`: the anchor checked first (GTM-02). |
| POST | `/api/atlas/v2/glossary/terms` | `createGlossaryTerms`: every anchor checked first (GTM-02). |
| PUT | `/api/atlas/v2/glossary/term/{term_guid}/partial` | `partialUpdateGlossaryTerm`: name, descriptions, abbreviation and usage; arguments swapped (GTM-04). |
| GET | `/api/atlas/v2/glossary/terms/{term_guid}/related` | `getRelatedTerms`: by relation; the page parameters read and unused, as in Atlas (GTM-06). |
| GET | `/api/atlas/v2/glossary/terms/{term_guid}/assignedEntities` | `getEntitiesAssignedWithTerm` (GTA-01). |
| PUT | `/api/atlas/v2/glossary/terms/{term_guid}/assignedEntities` | `disassociateTermAssignmentFromEntities`: as the `DELETE` (GTA-03). |
| POST | `/api/atlas/v2/glossary/terms/{term_guid}/assignedEntities` | `assignTermToEntities` (GTA-02). |
| DELETE | `/api/atlas/v2/glossary/terms/{term_guid}/assignedEntities` | `removeTermAssignmentFromEntities` (GTA-03). |
| GET | `/api/atlas/v2/glossary/category/{category_guid}/terms` | `getCategoryTerms` (GTM-06). |
| GET | `/api/atlas/v2/glossary/category/{category_guid}` | `getGlossaryCategory` (GCT-01). |
| PUT | `/api/atlas/v2/glossary/category/{category_guid}` | `updateGlossaryCategory`: the category of the path's GUID (GCT-04). |
| DELETE | `/api/atlas/v2/glossary/category/{category_guid}` | `deleteGlossaryCategory` (GCT-06). |
| GET | `/api/atlas/v2/glossary/category/{category_guid}/related` | `getRelatedCategories`: its parent and children (GCT-07). |
| POST | `/api/atlas/v2/glossary/category` | `createGlossaryCategory`: the anchor checked first (GCT-02). |
| POST | `/api/atlas/v2/glossary/categories` | `createGlossaryCategories`: every anchor checked first (GCT-02). |
| PUT | `/api/atlas/v2/glossary/category/{category_guid}/partial` | `partialUpdateGlossaryCategory`: name and descriptions; Atlas's arguments swapped in its message (GCT-05). |
| GET | `/api/atlas/v2/glossary/{glossary_guid}` | `getGlossary` (GLS-01, GLS-06). |
| PUT | `/api/atlas/v2/glossary/{glossary_guid}` | `updateGlossary`: the glossary of the path's GUID (GLS-03). |
| DELETE | `/api/atlas/v2/glossary/{glossary_guid}` | `deleteGlossary` (GLS-04). |
| GET | `/api/atlas/v2/glossary/{glossary_guid}/detailed` | `getDetailedGlossary` (GLS-06). |
| GET | `/api/atlas/v2/glossary/{glossary_guid}/categories` | `getGlossaryCategories` (GLS-05). |
| GET | `/api/atlas/v2/glossary/{glossary_guid}/categories/headers` | `getGlossaryCategoriesHeaders` (GLS-05). |
| GET | `/api/atlas/v2/glossary/{glossary_guid}/terms` | `getGlossaryTerms` (GTM-06). |
| GET | `/api/atlas/v2/glossary/{glossary_guid}/terms/headers` | `getGlossaryTermHeaders` (GTM-06). |
| PUT | `/api/atlas/v2/glossary/{glossary_guid}/partial` | `partialUpdateGlossary`: name, descriptions, language and usage (GLS-03). |

### Login

| Method | Path | What it does |
| --- | --- | --- |
| GET | `/login.jsp` | Start a sign-in at the provider, or finish one on its return to the page first asked (AUT-05); a token that names no tenant to act in signs nobody in (TEN-07). No sign-in. |
| GET | `/logout.html` | End the session and sign out at the provider, back to the dashboards; the next sign-in asks for credentials (AUT-07, DD-640). No sign-in. |

### Search by meaning

| Method | Path | What it does |
| --- | --- | --- |
| POST | `/api/aurelius/v1/search/semantic` | Quick search by meaning, `semantic` or `hybrid` (SBM-01 to SBM-04, SBM-06, SBM-07). |
| GET | `/api/aurelius/v1/entity/guid/{guid}/similar` | The entities nearest to one entity's embedding, itself left out (SBM-05 to SBM-07). |

### Quality

| Method | Path | What it does |
| --- | --- | --- |
| GET | `/api/aurelius/v1/quality/kinds` | The closed rule vocabulary of the deployed engine (QRE-01, DD-475). |
| POST | `/api/aurelius/v1/quality/rules/validate` | A stored-rule shape through the engine's parser (QRE-02/03, DD-476). |
| GET | `/api/aurelius/v1/quality/gov/kinds` | The closed governance vocabulary of the deployed engine (QRE-06, DD-475/DD-1020). |
| POST | `/api/aurelius/v1/quality/gov/rules/validate` | A stored governance-rule shape through the engine's parser (QRE-07/08, DD-476/DD-1020). |

### App Search

| Method | Path | What it does |
| --- | --- | --- |
| POST | `/api/as/v1/engines/{engine}/search.json` | App Search's search of `engine`: `atlas-dev` or `atlas-dev-quality`, until 14.6 adds the third. |
| POST | `/api/as/v1/engines/{engine}/search` | App Search's search of `engine`: `atlas-dev` or `atlas-dev-quality`, until 14.6 adds the third. |

### View family

| Method | Path | What it does |
| --- | --- | --- |
| POST | `/api/aurelius/v1/search` | The view door's search: cards, facet counts and a total over every active entity (AVR-08). |
| GET | `/api/aurelius/v1/entity/guid/{guid}` | The live view of one entity: one read, derived fresh (AVR-10). |
| POST | `/api/aurelius/v1/entity` | `POST /entity`: the view as desired state, applied in one request, the new live view out (AVW-01 to AVW-10). |
| POST | `/api/aurelius/v1/rule/verdicts` | The verdicts door: one rule's stored verdicts, read from the verdicts index (VDR-14). |
| GET | `/api/aurelius/v1/types/for-type/{name}` | `for-type/{name}`: the named entity type and its supertypes, each typedef whole (AVW-11). |

### Tenancy

| Method | Path | What it does |
| --- | --- | --- |
| GET | `/api/aurelius/v1/tenancy` | Whether tenancy is on, with the operator organization and role when it is (TNW-01). No sign-in. |
| GET | `/api/aurelius/v1/tenancy/dashboards` | The signed-in user's link to their tenant's catalogue dashboard, for its stewards, administrators and the operators its trust made members (TDL-06, TDL-07). |

### Search ranking

| Method | Path | What it does |
| --- | --- | --- |
| GET | `/api/aurelius/v1/search/ranking` | The tenant's ranking factors, read fresh from its index (RNK-03, RNK-06). |
| PUT | `/api/aurelius/v1/search/ranking` | Store the tenant's whole set of factors (RNK-04, RNK-06). |
| DELETE | `/api/aurelius/v1/search/ranking` | Remove the tenant's factors, so it ranks with the defaults again (RNK-05, RNK-06). |

### Type aliases

| Method | Path | What it does |
| --- | --- | --- |
| GET | `/api/aurelius/v1/type-aliases` | The tenant's curated type aliases, sorted (TAL-02, TAL-06). |
| POST | `/api/aurelius/v1/type-aliases` | Add one alias to the tenant's vocabulary (TAL-03, TAL-04, TAL-06). |
| PUT | `/api/aurelius/v1/type-aliases/{guid}` | Rename one alias in the tenant's vocabulary (7.73, TAL-10, TAL-06). |
| DELETE | `/api/aurelius/v1/type-aliases/{guid}` | Remove one alias from the tenant's vocabulary (TAL-05, TAL-06). |

## Keeping it current

The document and tables are generated. Do not edit them. After changing a route, run:

```
npx nx run aurelius-atlas-server:openapi
```

A unit test fails while the committed files differ from the routes (OAS-04).
