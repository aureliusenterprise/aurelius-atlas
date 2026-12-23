"""Atlas errors: the code, HTTP status and message of each failure (``AtlasErrorCode``, DD-023).

Every layer raises ``AtlasError``; the server answers it with Atlas's error body. Codes are copied from
``org.apache.atlas.AtlasErrorCode`` of Apache Atlas 2.4.0 as an increment first raises them.
"""

import math
import re
from collections.abc import Iterable, Mapping
from datetime import UTC, datetime
from decimal import Decimal
from enum import Enum
from uuid import UUID

_PLACEHOLDER = re.compile(r"\{(\d+)\}")


class AtlasErrorCode(Enum):
    """The Atlas error codes raised so far, with their HTTP status and message template (TRG-15)."""

    UNKNOWN_TYPE = (400, "ATLAS-400-00-001", "Unknown type {0} for {1}.{2}")
    CIRCULAR_REFERENCE = (400, "ATLAS-400-00-002", "{0}: invalid supertypes - circular reference back to self {1}")
    INCOMPATIBLE_SUPERTYPE = (400, "ATLAS-400-00-003", "{0}: incompatible supertype {1}")
    CONSTRAINT_MISSING_PARAMS = (
        400,
        "ATLAS-400-00-007",
        "{0}.{1} : invalid constraint. missing parameter {2} in {3}. params={4}",
    )
    CANNOT_ADD_MANDATORY_ATTRIBUTE = (400, "ATLAS-400-00-00C", "{0}.{1} : can not add mandatory attribute")
    ATTRIBUTE_DELETION_NOT_SUPPORTED = (400, "ATLAS-400-00-00D", "{0}.{1} : attribute delete not supported")
    SUPERTYPE_REMOVAL_NOT_SUPPORTED = (400, "ATLAS-400-00-00E", "superType remove not supported")
    TYPE_MATCH_FAILED = (400, "ATLAS-400-00-010", "Given type {0} doesn't match {1}")
    INVALID_ATTRIBUTE_TYPE_FOR_CARDINALITY = (
        400,
        "ATLAS-400-00-012",
        "Cardinality of attribute {0}.{1} requires a list or set type",
    )
    ATTRIBUTE_UNIQUE_INVALID = (400, "ATLAS-400-00-013", "Type {0} with unique attribute {1} does not exist")
    TYPE_NAME_INVALID = (400, "ATLAS-400-00-014", "Type {0} with name {1} does not exist")
    TYPE_CATEGORY_INVALID = (400, "ATLAS-400-00-015", "Type Category {0} is invalid")
    PATCH_NOT_APPLICABLE_FOR_TYPE = (400, "ATLAS-400-00-016", "{0} - invalid patch for type {1}")
    PATCH_FOR_UNKNOWN_TYPE = (400, "ATLAS-400-00-017", "{0} - patch references unknown type {1}")
    PATCH_INVALID_DATA = (400, "ATLAS-400-00-018", "{0} - patch data is invalid for type {1}")
    TYPE_NAME_INVALID_FORMAT = (
        400,
        "ATLAS-400-00-019",
        (
            "{0}: invalid name for {1}.  Names must consist of a letter followed by a sequence of letter, number, "
            "space, or '_' characters"
        ),
    )
    INVALID_PARAMETERS = (400, "ATLAS-400-00-01A", "invalid parameters: {0}")
    CONSTRAINT_INVERSE_REF_ATTRIBUTE_INVALID_TYPE = (
        400,
        "ATLAS-400-00-01C",
        "{0}.{1}: invalid {2} constraint. Attribute {3} is not an entity type",
    )
    CONSTRAINT_INVERSE_REF_INVERSE_ATTRIBUTE_NON_EXISTING = (
        400,
        "ATLAS-400-00-01D",
        "{0}.{1}: invalid {2} constraint. Inverse attribute {3}.{4} does not exist",
    )
    CONSTRAINT_INVERSE_REF_INVERSE_ATTRIBUTE_INVALID_TYPE = (
        400,
        "ATLAS-400-00-01E",
        "{0}.{1}: invalid {2} constraint. Inverse attribute {3}.{4} is not an entity type",
    )
    CONSTRAINT_OWNED_REF_ATTRIBUTE_INVALID_TYPE = (
        400,
        "ATLAS-400-00-01F",
        "{0}.{1}: invalid {2} constraint. Attribute {3} is not an entity type",
    )
    INVALID_OBJECT_ID = (400, "ATLAS-400-00-021", "ObjectId is not valid {0}")
    UNKNOWN_TYPENAME = (400, "ATLAS-400-00-00A", "{0}: Unknown/invalid typename")
    UNKNOWN_CLASSIFICATION = (400, "ATLAS-400-00-046", "{0}: Unknown/invalid classification")
    UNKNOWN_ATTRIBUTE = (400, "ATLAS-400-00-023", "Attribute {0} not found for type {1}")
    SYSTEM_TYPE = (400, "ATLAS-400-00-024", "{0} is a System-type")
    INVALID_STRUCT_VALUE = (400, "ATLAS-400-00-025", "not a valid struct value {0}")
    ATTRIBUTE_UPDATE_NOT_SUPPORTED = (400, "ATLAS-400-00-027", "{0}.{1} : attribute update not supported")
    INVALID_VALUE = (400, "ATLAS-400-00-028", "invalid value: {0}")
    BAD_REQUEST = (400, "ATLAS-400-00-029", "{0}")
    INVALID_SEARCH_PARAMS = (
        400,
        "ATLAS-400-00-047",
        (
            "No search parameter was found. One of the following MUST be specified in the request; typeName, "
            "classification, termName or queryText"
        ),
    )
    MISSING_MANDATORY_ATTRIBUTE = (400, "ATLAS-400-00-02B", "Mandatory field {0}.{1} has empty/null value")
    RELATIONSHIPDEF_DOUBLE_CONTAINERS = (
        400,
        "ATLAS-400-00-02D",
        "relationshipDef {0} creation attempted with both ends as containers",
    )
    RELATIONSHIPDEF_ASSOCIATION_AND_CONTAINER = (
        400,
        "ATLAS-400-00-030",
        "ASSOCIATION relationshipDef {0} creation attempted with an end specifying isContainer",
    )
    RELATIONSHIPDEF_COMPOSITION_NO_CONTAINER = (
        400,
        "ATLAS-400-00-031",
        "COMPOSITION relationshipDef {0} creation attempted without an end specifying isContainer",
    )
    RELATIONSHIPDEF_AGGREGATION_NO_CONTAINER = (
        400,
        "ATLAS-400-00-032",
        "AGGREGATION relationshipDef {0} creation attempted without an end specifying isContainer",
    )
    RELATIONSHIPDEF_COMPOSITION_MULTIPLE_PARENTS = (
        400,
        "ATLAS-400-00-033",
        "COMPOSITION relationshipDef {0} can only have one parent; so cannot have SET cardinality on children",
    )
    RELATIONSHIPDEF_LIST_ON_END = (
        400,
        "ATLAS-400-00-034",
        "relationshipDef {0} cannot have a LIST cardinality on an end",
    )
    RELATIONSHIPDEF_INVALID_END_TYPE = (400, "ATLAS-400-00-035", "relationshipDef {0} has invalid end type {1}")
    RELATIONSHIPDEF_INVALID = (400, "ATLAS-400-00-044", "Invalid relationshipDef: {0}")
    INVALID_RELATIONSHIP_END_TYPE = (
        400,
        "ATLAS-400-00-036",
        "invalid relationshipDef: {0}: end type 1: {1}, end type 2: {2}",
    )
    RELATIONSHIPDEF_INVALID_END1_UPDATE = (
        400,
        "ATLAS-400-00-037",
        "invalid update for relationshipDef {0}: new end1 {1}, existing end1 {2}",
    )
    RELATIONSHIPDEF_INVALID_END2_UPDATE = (
        400,
        "ATLAS-400-00-038",
        "invalid update for relationshipDef {0}: new end2 {1}, existing end2 {2}",
    )
    RELATIONSHIPDEF_INVALID_CATEGORY_UPDATE = (
        400,
        "ATLAS-400-00-039",
        "invalid  update for relationship {0}: new relationshipDef category {1}, existing relationshipDef category {2}",
    )
    RELATIONSHIPDEF_INVALID_NAME_UPDATE = (
        400,
        "ATLAS-400-00-040",
        "invalid relationshipDef rename for relationship guid {0}: new name {1}, existing name {2}",
    )
    ENTITYTYPE_REMOVAL_NOT_SUPPORTED = (
        400,
        "ATLAS-400-00-051",
        "EntityTypes cannot be removed from ClassificationDef \u2018{0}\u2018",
    )
    CLASSIFICATIONDEF_INVALID_ENTITYTYPES = (
        400,
        "ATLAS-400-00-052",
        "ClassificationDef \u2018{0}\u2018 has invalid \u2018{1}\u2018 in entityTypes",
    )
    CLASSIFICATIONDEF_PARENTS_ENTITYTYPES_DISJOINT = (
        400,
        "ATLAS-400-00-053",
        (
            "ClassificationDef \u2018{0}\u2018 has supertypes whose entityTypes are disjoint; e.g. 2 supertypes that "
            "are not related by inheritance specify different non empty entityType lists. This means the child cannot "
            "honour the restrictions specified in both parents."
        ),
    )
    CLASSIFICATIONDEF_ENTITYTYPES_NOT_PARENTS_SUBSET = (
        400,
        "ATLAS-400-00-054",
        (
            "ClassificationDef \u2018{0}\u2018 has entityTypes \u2018{1}\u2018 which are not subsets of it's "
            "supertypes entityTypes"
        ),
    )
    SAVED_SEARCH_CHANGE_USER = (400, "ATLAS-400-00-056", "saved-search {0} can not be moved from user {1} to {2}")
    INVALID_QUERY_PARAM_LENGTH = (400, "ATLAS-400-00-057", "Length of query param {0} exceeds the limit")
    INVALID_QUERY_LENGTH = (400, "ATLAS-400-00-058", "Invalid query length, update {0} to change the limit")
    INVALID_FILE_TYPE = (
        400,
        "ATLAS-400-00-098",
        "The provided file type: {0} is not supported. Expected file formats are .csv and .xls.",
    )
    NO_DATA_FOUND = (400, "ATLAS-400-00-09B", "No data found in the uploaded file")
    IMPORT_ATTEMPTING_EMPTY_ZIP = (400, "ATLAS-400-00-08A", "Attempting to import empty ZIP file.")
    INVALID_IMPORT_ATTRIBUTE_TYPE_CHANGED = (
        400,
        "ATLAS-400-00-050",
        "Attribute {0}.{1} is of type {2}. Import has this attribute type as {3}",
    )
    NOT_VALID_FILE = (400, "ATLAS-400-00-09C", "Invalid {0} file")
    LINEAGE_ON_DEMAND_NOT_ENABLED = (400, "ATLAS-400-00-100", "Lineage on demand config: {0} is not enabled")
    UNEXPECTED_TYPE = (400, "ATLAS-400-00-00F", "expected type {0}; found {1}")
    UNKNOWN_GLOSSARY_TERM = (400, "ATLAS-400-00-06E", "{0}: Unknown/invalid glossary term")
    MISSING_MANDATORY_ANCHOR = (400, "ATLAS-400-00-072", "Mandatory anchor attribute is missing")
    INVALID_PARTIAL_UPDATE_ATTR = (400, "ATLAS-400-00-074", "Invalid attribute {0} for partial update of {1}")
    MISSING_TERM_ID_FOR_CATEGORIZATION = (
        400,
        "ATLAS-400-00-076",
        "Term guid cannot be empty/null when adding to a category",
    )
    INVALID_NEW_ANCHOR_GUID = (400, "ATLAS-400-00-077", "New Anchor guid cannot be empty/null")
    TERM_DISSOCIATION_MISSING_RELATION_GUID = (
        400,
        "ATLAS-400-00-078",
        "Missing mandatory attribute, TermAssignment relationship guid",
    )
    GLOSSARY_QUALIFIED_NAME_CANT_BE_DERIVED = (
        400,
        "ATLAS-400-00-079",
        "Attributes qualifiedName and name are missing. Failed to derive a unique name for Glossary",
    )
    GLOSSARY_TERM_QUALIFIED_NAME_CANT_BE_DERIVED = (
        400,
        "ATLAS-400-00-07A",
        (
            "Attributes qualifiedName, name & glossary name are missing. Failed to derive a unique name for "
            "Glossary term"
        ),
    )
    GLOSSARY_CATEGORY_QUALIFIED_NAME_CANT_BE_DERIVED = (
        400,
        "ATLAS-400-00-07B",
        (
            "Attributes qualifiedName, name & glossary name are missing. Failed to derive a unique name for "
            "Glossary category"
        ),
    )
    INVALID_TERM_RELATION_TO_SELF = (
        400,
        "ATLAS-400-00-07E",
        "Invalid Term relationship: Term cannot have a relationship with self",
    )
    INVALID_CHILD_CATEGORY_DIFFERENT_GLOSSARY = (
        400,
        "ATLAS-400-00-07F",
        "Invalid child category relationship: Child category (guid = {0}) belongs to different glossary",
    )
    INVALID_TERM_DISSOCIATION = (
        400,
        "ATLAS-400-00-080",
        "Given relationshipGuid({0}) is invalid for term (guid={1}) and entity(guid={2})",
    )
    INVALID_DISPLAY_NAME = (400, "ATLAS-400-00-083", "name cannot contain following special chars ('@', '.', '<', '>')")
    TERM_HAS_ENTITY_ASSOCIATION = (
        400,
        "ATLAS-400-00-084",
        "Term (guid={0}) cannot be deleted as it has been assigned to {1} entities.",
    )
    INVALID_DSL_QUERY = (
        400,
        "ATLAS-400-00-059",
        "Invalid DSL query: {0} | Reason: {1}. Please refer to Atlas DSL grammar for more information",
    )
    INVALID_DSL_UNKNOWN_TYPE = (400, "ATLAS-400-00-05B", "DSL Semantic Error - {0} type not found")
    INVALID_DSL_UNKNOWN_CLASSIFICATION = (400, "ATLAS-400-00-05C", "DSL Semantic Error - {0} classification not found")
    INVALID_DSL_ORDERBY = (400, "ATLAS-400-00-05E", "DSL Semantic Error - OrderBy attribute {0} is non-primitive")
    INVALID_DSL_SELECT_REFERRED_ATTR = (
        400,
        "ATLAS-400-00-060",
        "DSL Semantic Error - Select clause has multiple referred attributes {0}",
    )
    INVALID_DSL_SELECT_INVALID_AGG = (
        400,
        "ATLAS-400-00-061",
        "DSL Semantic Error - Select clause has aggregation on referred attributes {0}",
    )
    INVALID_DSL_SELECT_ATTR_MIXING = (
        400,
        "ATLAS-400-00-062",
        "DSL Semantic Error - Select clause has simple and referred attributes",
    )
    INVALID_DSL_QUALIFIED_NAME = (400, "ATLAS-400-00-064", "DSL Semantic Error - Qualified name for {0} failed!")
    INVALID_DSL_DUPLICATE_ALIAS = (
        400,
        "ATLAS-400-00-066",
        "DSL Semantic Error - Duplicate alias found: '{0}' for type '{1}' already present.",
    )
    INVALID_DSL_INVALID_DATE = (400, "ATLAS-400-00-067", "DSL Semantic Error - Date format: {0}.")
    INVALID_DSL_HAS_PROPERTY = (
        400,
        "ATLAS-400-00-068",
        "DSL Semantic Error - Property needs to be a primitive type: {0}",
    )
    INVALID_ENTITY_FOR_CLASSIFICATION = (
        400,
        "ATLAS-400-00-055",
        (
            "Entity (guid=\u2018{0}\u2018,typename=\u2018{1}\u2018) cannot be classified by Classification "
            "\u2018{2}\u2018, because \u2018{1}\u2018 is not in the ClassificationDef's restrictions."
        ),
    )
    ATTRIBUTE_TYPE_INVALID = (
        400,
        "ATLAS-400-00-081",
        "{0}.{1}: invalid attribute type. Attribute cannot be of type classification",
    )
    INVALID_TIMEBOUNDRY_TIMEZONE = (400, "ATLAS-400-00-085", "Invalid timezone {0}")
    INVALID_TIMEBOUNDRY_START_TIME = (400, "ATLAS-400-00-086", "Invalid startTime {0}")
    INVALID_TIMEBOUNDRY_END_TIME = (400, "ATLAS-400-00-087", "Invalid endTime {0}")
    INVALID_TIMEBOUNDRY_DATERANGE = (
        400,
        "ATLAS-400-00-088",
        "Invalid dateRange: startTime {0} must be before endTime {1}",
    )
    RELATIONSHIP_UPDATE_END_CHANGE_NOT_ALLOWED = (
        404,
        "ATLAS-400-00-069",
        (
            "change of relationship end is not permitted. relationship-type={0}, relationship-guid={1}, "
            "end-guid={2}, updated-end-guid={3}"
        ),
    )
    RELATIONSHIP_UPDATE_TYPE_CHANGE_NOT_ALLOWED = (
        404,
        "ATLAS-400-00-06A",
        "change of relationship type is not permitted. relationship-guid={0}, current-type={1}, new-type={2}",
    )
    RELATIONSHIP_END_IS_NULL = (400, "ATLAS-400-00-07D", "Relationship end is invalid. Expected {0} but is NULL")
    CLASSIFICATION_UPDATE_FROM_PROPAGATED_ENTITY = (
        400,
        "ATLAS-400-00-06B",
        "Update to classification {0} is not allowed from propagated entity",
    )
    CLASSIFICATION_NOT_ASSOCIATED_WITH_ENTITY = (
        400,
        "ATLAS-400-00-06D",
        "Classification {0} is not associated with entity",
    )
    PROPAGATED_CLASSIFICATION_REMOVAL_NOT_SUPPORTED = (
        400,
        "ATLAS-400-00-089",
        "Removal of classification {0}, which is propagated from entity {1}, is not supported",
    )
    PROPAGATED_CLASSIFICATION_NOT_ASSOCIATED_WITH_ENTITY = (
        400,
        "ATLAS-400-00-070",
        "Propagated classification {0} is not associated with entity {2}, it is associated with entity {1}",
    )
    INVALID_CLASSIFICATION_PARAMS = (
        400,
        "ATLAS-400-00-06F",
        "Invalid classification parameters passed for {0} operation for entity: {1}",
    )
    PATCH_MISSING_RELATIONSHIP_LABEL = (
        400,
        "ATLAS-400-00-08B",
        "{0} - must include relationship label for type {1}",
    )
    INVALID_CUSTOM_ATTRIBUTE_KEY_LENGTH = (
        400,
        "ATLAS-400-00-08C",
        "Invalid key: {0} in custom attribute, key size should not be greater than 50",
    )
    INVALID_CUSTOM_ATTRIBUTE_KEY_CHARACTERS = (
        400,
        "ATLAS-400-00-08D",
        "Invalid key: {0} in custom attribute, key should only contain alphanumeric characters, '_' or '-'",
    )
    INVALID_LABEL_LENGTH = (400, "ATLAS-400-00-08F", "Invalid label: {0}, label size should not be greater than {1}")
    INVALID_LABEL_CHARACTERS = (
        400,
        "ATLAS-400-00-090",
        "Invalid label: {0}, label should contain alphanumeric characters, '_' or '-'",
    )
    INVALID_PROPAGATION_TYPE = (
        400,
        "ATLAS-400-00-091",
        "Invalid propagation {0} for relationship-type={1}. Default value is {2}",
    )
    APPLICABLE_ENTITY_TYPES_DELETION_NOT_SUPPORTED = (
        400,
        "ATLAS-400-00-093",
        "Cannot remove applicableEntityTypes in Attribute Def: {0}, defined in business-metadata: {1}",
    )
    BUSINESS_METADATA_DEF_ATTRIBUTE_TYPE_INVALID = (
        400,
        "ATLAS-400-00-094",
        (
            "{0}.{1}: invalid attribute type. Business-metadata attribute cannot be of type "
            "entity/classification/struct/business-metadata"
        ),
    )
    ATTRIBUTE_NAME_ALREADY_EXISTS_IN_ANOTHER_PARENT_TYPE = (
        400,
        "ATLAS-400-00-09E",
        "Invalid attribute name: {0}.{1}. Attribute already exists in another parent type: {2}",
    )
    ATTRIBUTE_NAME_INVALID_CHARS = (
        400,
        "ATLAS-400-00-09A",
        (
            "{0}: invalid name. Attribute names must begin with a letter followed by a sequence of letters, numbers, "
            "or '_' characters"
        ),
    )
    UNAUTHORIZED_ACCESS = (403, "ATLAS-403-00-001", "{0} is not authorized to perform {1}")
    TYPE_NAME_NOT_FOUND = (404, "ATLAS-404-00-001", "Given typename {0} was invalid")
    INSTANCE_GUID_DELETED = (404, "ATLAS-404-00-012", "Given instance guid {0} has been deleted")
    SAVED_SEARCH_ALREADY_EXISTS = (409, "ATLAS-409-00-006", "search named {0} already exists for user {1}")
    GLOSSARY_ALREADY_EXISTS = (409, "ATLAS-409-00-007", "Glossary with name {0} already exists")
    GLOSSARY_TERM_ALREADY_EXISTS = (409, "ATLAS-409-00-009", "Glossary term with qualifiedName {0} already exists")
    METRICSSTAT_ALREADY_EXISTS = (409, "ATLAS-409-00-012", "Metric Statistics already collected at {0}")
    PENDING_TASKS_ALREADY_IN_PROGRESS = (409, "ATLAS-409-00-013", "There are already {0} pending tasks in queue")
    GLOSSARY_CATEGORY_ALREADY_EXISTS = (
        409,
        "ATLAS-409-00-00A",
        "Glossary category with qualifiedName {0} already exists",
    )
    GLOSSARY_IMPORT_FAILED = (409, "ATLAS-409-00-011", "Glossary import failed")
    INVALID_LINEAGE_ENTITY_TYPE = (
        404,
        "ATLAS-404-00-011",
        "Given instance guid {0} with type {1} is not a valid lineage entity type.",
    )
    NO_LINEAGE_CONSTRAINTS_FOR_GUID = (
        404,
        "ATLAS-404-00-016",
        "No lineage constraints found for requested entity with guid : {0}",
    )
    TYPE_GUID_NOT_FOUND = (404, "ATLAS-404-00-002", "Given type guid {0} was invalid")
    NO_CLASSIFICATIONS_FOUND_FOR_ENTITY = (404, "ATLAS-404-00-003", "No classifications associated with entity: {0}")
    INSTANCE_GUID_NOT_FOUND = (404, "ATLAS-404-00-005", "Given instance guid {0} is invalid/not found")
    CLASSIFICATION_NOT_FOUND = (404, "ATLAS-404-00-008", "Given classification {0} was invalid")
    INSTANCE_BY_UNIQUE_ATTRIBUTE_NOT_FOUND = (
        404,
        "ATLAS-404-00-009",
        "Instance {0} with unique attribute {1} does not exist",
    )
    INSTANCE_CRUD_INVALID_PARAMS = (
        404,
        "ATLAS-404-00-007",
        "Invalid instance creation/updation parameters passed : {0}",
    )
    REFERENCED_ENTITY_NOT_FOUND = (404, "ATLAS-404-00-00A", "Referenced entity {0} is not found")
    RELATIONSHIP_GUID_NOT_FOUND = (404, "ATLAS-404-00-00C", "Given relationship guid {0} is invalid/not found")
    FILE_NAME_NOT_FOUND = (404, "ATLAS-404-00-014", "File name should not be blank")
    RELATIONSHIP_CRUD_INVALID_PARAMS = (
        404,
        "ATLAS-404-00-00D",
        "Invalid relationship creation/updation parameters passed : {0}",
    )
    RELATIONSHIP_ALREADY_DELETED = (
        404,
        "ATLAS-404-00-00F",
        "Attempting to delete a relationship which is already deleted : {0}",
    )
    DELETE_TAG_PROPAGATION_NOT_ALLOWED = (
        406,
        "ATLAS-406-00-001",
        (
            "Classification delete is not allowed; Add/Update classification propagation is in progress for "
            "classification: {0} and entity: {1}. Please try again"
        ),
    )
    TYPE_ALREADY_EXISTS = (409, "ATLAS-409-00-001", "Given type {0} already exists")
    TYPE_HAS_REFERENCES = (409, "ATLAS-409-00-002", "Given type {0} has references")
    RELATIONSHIP_ALREADY_EXISTS = (
        409,
        "ATLAS-409-00-004",
        "relationship {0} already exists between entities {1} and {2}",
    )
    TYPE_HAS_RELATIONSHIPS = (409, "ATLAS-409-00-005", "Given type {0} has associated relationshipDefs")
    INTERNAL_ERROR = (500, "ATLAS-500-00-001", "Internal server error {0}")
    # Aurelius's own, for its endpoints beside Atlas's: none of Atlas's answers them (SBM-05, SBM-06, DD-440).
    VIEW_REFUSED = (400, "AURELIUS-400-00-001", "The view door refuses the request: {0}")
    # Aurelius's own, for the tenant's search ranking factors (16.9a, RNK-04).
    RANKING_REFUSED = (400, "AURELIUS-400-00-002", "The search ranking refuses the factors: {0}")
    EMBEDDING_OFF = (404, "AURELIUS-404-00-001", "Search by meaning is off: no embedding service is configured")
    # Aurelius's own, for the tenant's dashboards link: Atlas has no Grafana (TDL-07).
    NO_DASHBOARDS = (404, "AURELIUS-404-00-002", "Tenant {0} has no dashboards to show")
    DASHBOARDS_FORBIDDEN = (403, "AURELIUS-403-00-006", "{0} is not authorized to see tenant {1}'s dashboards")
    NO_EMBEDDING = (409, "AURELIUS-409-00-001", "Entity {0} has no embedding yet")
    # Aurelius's own: Atlas lets a classification's entity types narrow under its tags (CLD-20, DV-214).
    CLASSIFICATION_ENTITY_TYPES_IN_USE = (
        409,
        "AURELIUS-409-00-002",
        "Classification {0} is attached to {1} entities of types its entity types leave out",
    )
    EMBEDDER_UNAVAILABLE = (503, "AURELIUS-503-00-001", "The embedding service could not embed the query: {0}")
    # Aurelius's own, for the tenant's curated type alias vocabulary (7.72, TAL-03, TAL-05).
    TYPE_ALIAS_ALREADY_EXISTS = (409, "AURELIUS-409-00-003", "The type alias {0} already exists")
    TYPE_ALIAS_NOT_FOUND = (404, "AURELIUS-404-00-003", "The type alias {0} does not exist")
    # Aurelius's own, for a tenant a token doesn't name or isn't provisioned: Atlas has no tenants (TEN-03, TEN-04).
    NO_TENANT = (403, "AURELIUS-403-00-001", "{0} acts in no tenant: the token names no organization")
    SEVERAL_TENANTS = (403, "AURELIUS-403-00-002", "{0} acts in no tenant: the token names {1} organizations")
    TENANT_NOT_PROVISIONED = (403, "AURELIUS-403-00-003", "Tenant {0} is not provisioned")
    # Aurelius's own, for a door of the view family whose caller may not read (AVR-01, AVR-10, DD-588).
    VIEW_FORBIDDEN = (403, "AURELIUS-403-00-004", "{0} is not authorized to read the catalogue")
    # Aurelius's own, for the mutation door's conflicts (AVW-04, AVW-06) and its caller who may not write (AVW-01).
    # The conflict codes are the names the spec pins, not Atlas's or Aurelius's numbered shape: the door answers
    # them itself, with the stored view beside the conflict (DD-591), where the handler's body has no place for one.
    ENTITY_VERSION_CONFLICT = (
        409,
        "ENTITY_VERSION_CONFLICT",
        "Entity {0} changed since the view of it was read: the answer carries the stored view",
    )
    ENTITY_NAME_TAKEN = (409, "ENTITY_NAME_TAKEN", "The qualified name {0} is held by entity {1}")
    VIEW_FORBIDDEN_WRITE = (403, "AURELIUS-403-00-005", "{0} is not authorized to write the catalogue")
    # Aurelius's own, for an upload past the server's limit: Java Atlas met these in its servlet container,
    # not in Atlas code, so it has no code for one (SRV-12, DD-708).
    PAYLOAD_TOO_LARGE = (413, "AURELIUS-413-00-001", "The uploaded {0} is larger than {1} bytes")
    FAILED_TO_OBTAIN_IMPORT_EXPORT_LOCK = (
        409,
        "ATLAS-500-00-006",
        "Another import or export is in progress. Please try again",
    )
    FAILED_TO_OBTAIN_TYPE_UPDATE_LOCK = (
        500,
        "ATLAS-500-00-005",
        "Failed to get the lock; another type update might be in progress. Please try again",
    )

    def __init__(self, http_status: int, code: str, template: str) -> None:
        self.http_status = http_status
        self.code = code
        self.template = template

    def message(self, *params: object) -> str:
        """Fill the template's ``{0}``, ``{1}``, ... with the parameters, as Java's ``MessageFormat`` does (THY-13).

        An apostrophe starts or ends quoted text, which is copied without the apostrophe; two apostrophes are
        one. Parameters are written as Java's ``String.valueOf`` writes them (TRG-15).
        """
        return message_format(self.template, *params)


def java_double_string(value: float) -> str:
    """``Double.toString``: plain from 10^-3 to 10^7, else ``d.dddE<n>``; ``NaN`` and ``Infinity`` (VAL-09).

    The digits are Python's shortest ones, which are Java's for all but a few subnormal values.
    """
    if math.isnan(value):
        return "NaN"
    if math.isinf(value):
        return "Infinity" if value > 0 else "-Infinity"
    if value == 0:
        return "-0.0" if math.copysign(1.0, value) < 0 else "0.0"
    if _PLAIN_DOUBLE_MIN <= abs(value) < _PLAIN_DOUBLE_MAX:
        text = repr(value)
        return text if "." in text else f"{text}.0"
    _, digits, exponent = Decimal(repr(abs(value))).normalize().as_tuple()
    text = "".join(map(str, digits))
    power = len(text) - 1 + int(exponent)
    sign = "-" if value < 0 else ""
    return f"{sign}{text[0]}.{text[1:] or '0'}E{power}"


_PLAIN_DOUBLE_MIN = 1e-3
_PLAIN_DOUBLE_MAX = 1e7


def java_date_string(value: datetime) -> str:
    """``Date.toString`` in UTC: ``Thu Jan 01 00:00:00 UTC 1970`` (VAL-09)."""
    return value.astimezone(UTC).strftime("%a %b %d %H:%M:%S UTC %Y")


def java_string(value: object) -> str:
    """``String.valueOf``: ``null``, ``true``, ``[a, b]`` for collections and ``{k=v}`` for maps (THY-13).

    A double is written as ``Double.toString``, a decimal as ``BigDecimal.toString`` and a date as
    ``Date.toString`` (VAL-09); a model with a ``java_string`` method as that method writes it (EWR-05).
    """
    scalar = _java_scalar(value)
    if scalar is not None:
        return scalar
    own = getattr(value, "java_string", None)
    if callable(own):
        return str(own())
    if isinstance(value, Mapping):
        return "{" + ", ".join(f"{java_string(key)}={java_string(item)}" for key, item in value.items()) + "}"
    if isinstance(value, Iterable):
        return "[" + ", ".join(java_string(item) for item in value) + "]"
    return str(value)


def _java_scalar(value: object) -> str | None:
    """Java's text of a null, boolean, string, double or date; None for anything else."""
    match value:
        case None:
            return "null"
        case bool():
            return "true" if value else "false"
        case str():
            return value
        case float():
            return java_double_string(value)
        case datetime():
            return java_date_string(value)
        case _:
            return None


def message_format(template: str, *params: object) -> str:
    """Java's ``MessageFormat.format`` for templates with plain ``{n}`` placeholders (THY-13)."""
    out: list[str] = []
    quoted = False
    i = 0
    while i < len(template):
        char = template[i]
        if char == "'":
            if template.startswith("''", i):
                out.append("'")
                i += 2
                continue
            quoted = not quoted
            i += 1
            continue
        if not quoted and (placeholder := _PLACEHOLDER.match(template, i)) is not None:
            index = int(placeholder[1])
            out.append(java_string(params[index]) if index < len(params) else placeholder[0])
            i = placeholder.end()
            continue
        out.append(char)
        i += 1
    return "".join(out)


class AtlasError(Exception):
    """An error the Atlas API answers with its own status and body (``AtlasBaseException``).

    ``messages`` holds one text per refusal where an endpoint refuses several problems at once (AVR-13); the
    handler answers it as ``messages`` beside the one ``errorMessage``, the Aurelius error shape.
    """

    def __init__(
        self,
        code: AtlasErrorCode,
        *params: object,
        cause: BaseException | None = None,
        messages: Iterable[str] | None = None,
    ) -> None:
        self.code = code
        self.params = params
        self.message = code.message(*params)
        self.cause = cause
        self.messages = list(messages) if messages else None
        super().__init__(self.message)

    @classmethod
    def of_message(cls, code: AtlasErrorCode, message: str) -> AtlasError:
        """``AtlasBaseException(String)``: an error whose message is the text itself, not the code's template."""
        error = cls(code)
        error.message = message
        error.args = (message,)
        return error


QUERY_PARAM_MAX_LENGTH = 4096
"""``Servlets.MAXIMUM_PARAM_LENGTH``: the most characters a request's name or text may hold."""

MAX_QUERY_LENGTH = 4096
"""``atlas.graph.fulltext-max-query-str-length``'s default: the most characters a free-text query may hold."""


def validate_param_length(name: str, value: str) -> None:
    """``Servlets.validateQueryParamLength``: at most ``QUERY_PARAM_MAX_LENGTH`` characters (TYR-04).

    Raises:
        AtlasError: ``INVALID_QUERY_PARAM_LENGTH`` naming the parameter.
    """
    if len(value) > QUERY_PARAM_MAX_LENGTH:
        raise AtlasError(AtlasErrorCode.INVALID_QUERY_PARAM_LENGTH, name)


def validate_guid(name: str, value: str) -> None:
    """A GUID as the endpoints read one: within the parameter limit, then UUID text (DV-161).

    The length is checked first, as ``Servlets.validateQueryParamLength`` runs before anything else.
    Every GUID Aurelius Atlas mints is a UUID and a REST create mints a fresh one, so a request naming
    an entity by GUID names one as UUID text; other text names no entity and is refused as invalid.

    Raises:
        AtlasError: ``INVALID_QUERY_PARAM_LENGTH`` naming the parameter, or ``INVALID_OBJECT_ID``
            for text that is no UUID.
    """
    validate_param_length(name, value)
    try:
        UUID(value)
    except ValueError as error:
        raise AtlasError(AtlasErrorCode.INVALID_OBJECT_ID, value) from error


ATLAS_REQUEST = "atlas_request"
"""The context key the server sets when it reads a request body; a model validates a GUID only then (DV-162)."""


def validate_body_guid(value: str | None) -> None:
    """A GUID a request body names, as the models read one: a placeholder, or UUID text (DV-162).

    A create names the entities of the same request by a placeholder GUID, which is text that is not
    empty and starts with ``-``: what ``AtlasTypeUtil.isAssignedGuid`` calls unassigned. Every other
    GUID names a stored object, and Aurelius Atlas mints every stored GUID as a UUID (DV-161). A null
    GUID is left to the endpoint's own rule, as Java reads a body's null GUID per field.

    Raises:
        AtlasError: ``INVALID_OBJECT_ID`` for text that is neither a placeholder nor a UUID.
    """
    if value is None or value.startswith("-"):
        return
    try:
        UUID(value)
    except ValueError as error:
        raise AtlasError(AtlasErrorCode.INVALID_OBJECT_ID, value) from error


def validate_query_length(query: str | None) -> None:
    """A free-text query of at most ``atlas.graph.fulltext-max-query-str-length`` characters (FTX-01).

    Raises:
        AtlasError: ``INVALID_QUERY_LENGTH``.
    """
    if query and len(query) > MAX_QUERY_LENGTH:
        raise AtlasError(AtlasErrorCode.INVALID_QUERY_LENGTH, "atlas.graph.fulltext-max-query-str-length")
