# aurelius-atlas-model

[![SonarQube Cloud](<https://sonarcloud.io/images/project_badges/sonarcloud-light.svg>)](<https://sonarcloud.io/summary/new_code?id=aureliusenterprise_aurelius-atlas-model>)

Atlas data shapes for Aurelius Atlas, without I/O (`DD-002` (the record: `specs/0-1-adopt-template/design.md`)). Since increment `1.1` (the spec: `libs/python/aurelius-atlas-model/specs/1-1-typedef-models/spec.md`), the Apache Atlas 2.4.0 type definitions (enum, struct, classification, entity, relationship, and business metadata), their header, and `AtlasTypesDef` are Pydantic models that read and write Atlas's REST JSON. Since `1.5` (the spec: `libs/python/aurelius-atlas-core/specs/1-5-builtin-models/spec.md`), the patch record is `AtlasPatch`. Since `2.1a` (the spec: `libs/python/aurelius-atlas-model/specs/2-1-entity-models/spec.md`), the entity models of `aurelius_atlas_model.instance` include one module per Atlas class (`AtlasEntity`, `AtlasEntityWithExtInfo`, `AtlasEntityHeader`, `AtlasClassification`, `AtlasObjectId`, `EntityMutationResponse`, and so on), and the JSON conventions all models share in `aurelius_atlas_model.base`. Since `2.1b` (the spec: `libs/python/aurelius-atlas-model/specs/2-1-value-types/spec.md`), Atlas's JSON codec, `aurelius_atlas_model.codec`, keeps the digits of decimals.

```
from aurelius_atlas_model.typedef import AtlasTypesDef

types = AtlasTypesDef.model_validate(request_body)  # Atlas's normalisations apply
response_body = types.to_json()  # Java names, nulls left out, epoch-millisecond dates

from aurelius_atlas_model.instance import AtlasEntitiesWithExtInfo

entities = AtlasEntitiesWithExtInfo.model_validate(request_body)  # entities without a GUID get "-<n>"
```

## Installation

```
dependencies = ["aurelius-atlas-model"]

[tool.uv.sources.aurelius-atlas-model]
workspace = true
```

## Documentation

## aurelius\_atlas\_model.typedef

Atlas type definitions as Pydantic models that read and write Atlas's REST JSON (DD-020).

Ported from `org.apache.atlas.model.typedef` of Apache Atlas 2.4.0. Field names are snake\_case in Python and the Java getter names in JSON (TDM-01). The normalisations the Java setters and constructors apply run as validators, so they hold for request bodies and for models built in code alike.

The TDM-nn rule each class and field ports is cited in the increment spec, not in class docstrings or field descriptions: those are public and end up in the OpenAPI schema, where decision ids mean nothing to a client.

Type Aliases:

- **`AttributeDefs`** –

  `attributeDefs`: never null, one definition per name (TDM-06, TDM-07).

Classes:

- **`AtlasAttributeDef`** –

  An attribute of a struct, classification, entity, relationship or business metadata type.
- **`AtlasBaseTypeDef`** –

  What every type definition has: identity, audit fields, name and options.
- **`AtlasBusinessMetadataDef`** –

  A business metadata type: attributes that apply to the entity types its options name.
- **`AtlasClassificationDef`** –

  A classification type: attributes, super types and the entity types it may be applied to.
- **`AtlasConstraintDef`** –

  A constraint on an attribute, such as `ownedRef` or `inverseRef`.
- **`AtlasEntityDef`** –

  An entity type.
- **`AtlasEnumDef`** –

  An enum type.
- **`AtlasEnumElementDef`** –

  One value of an enum type.
- **`AtlasRelationshipAttributeDef`** –

  An entity attribute that a relationship type adds; read-only, derived from the relationship types.
- **`AtlasRelationshipDef`** –

  A relationship type between two entity types.
- **`AtlasRelationshipEndDef`** –

  One end of a relationship type: the entity type there and the attribute it gets.
- **`AtlasStructDef`** –

  A struct type, and the base of the types that have attributes.
- **`AtlasTypeDefHeader`** –

  The identity of a type definition, as `/v2/types/typedefs/headers` lists it.
- **`AtlasTypesDef`** –

  Type definitions of every kind: the body of `/v2/types/typedefs`.
- **`Cardinality`** –

  How many values an attribute or relationship end holds.
- **`IndexType`** –

  How an attribute is indexed.
- **`PropagateTags`** –

  The direction in which classifications propagate over a relationship.
- **`RelationshipCategory`** –

  How the two ends of a relationship depend on each other.
- **`TypeCategory`** –

  The kinds of Atlas types (`org.apache.atlas.model.TypeCategory`).

Functions:

- **`array_type_name`** –

  The name of the array type of `element_type_name`: `array<T>` (TDM-19).
- **`find_attribute`** –

  The first attribute definition named `name`, compared without case, or None (TDM-16).
- **`map_type_name`** –

  The name of the map type from `key_type_name` to `value_type_name`: `map<K,V>` (TDM-19).

Attributes:

- **`ATLAS_BUILTIN_TYPES`** –

  Atlas's built-in type names (TDM-19).
- **`ATLAS_PRIMITIVE_TYPES`** –

  Atlas's primitive type names (TDM-19).
- **`ATLAS_RELATIONSHIP_ATTRIBUTE_TYPES`** –

  The type names a relationship attribute may have: the primitives and `date` (TDM-19).
- **`ATLAS_TYPE_ASSET`** –
- **`ATLAS_TYPE_BIGDECIMAL`** –
- **`ATLAS_TYPE_BIGINTEGER`** –
- **`ATLAS_TYPE_BOOLEAN`** –
- **`ATLAS_TYPE_BYTE`** –
- **`ATLAS_TYPE_DATASET`** –
- **`ATLAS_TYPE_DATE`** –
- **`ATLAS_TYPE_DOUBLE`** –
- **`ATLAS_TYPE_FLOAT`** –
- **`ATLAS_TYPE_INFRASTRUCTURE`** –
- **`ATLAS_TYPE_INT`** –
- **`ATLAS_TYPE_LONG`** –
- **`ATLAS_TYPE_OBJECT_ID`** –
- **`ATLAS_TYPE_PROCESS`** –
- **`ATLAS_TYPE_SHORT`** –
- **`ATLAS_TYPE_STRING`** –
- **`ATTRDEF_OPTION_APPEND_ON_PARTIAL_UPDATE`** –
- **`ATTRDEF_OPTION_SOFT_REFERENCE`** –
- **`ATTR_MAX_STRING_LENGTH`** –
- **`ATTR_OPTION_APPLICABLE_ENTITY_TYPES`** –
- **`ATTR_VALID_PATTERN`** –
- **`CONSTRAINT_PARAM_ATTRIBUTE`** –
- **`CONSTRAINT_PARAM_GROUP`** –

  The parameter of a `mutuallyExclusive` constraint naming its group (PME-03).
- **`CONSTRAINT_TYPE_INVERSE_REF`** –
- **`CONSTRAINT_TYPE_MUTUAL_EXCLUSION`** –

  The constraint type that names the parent group a relationship end belongs to (18.3, PME-01).
- **`CONSTRAINT_TYPE_OWNED_REF`** –
- **`COUNT_NOT_SET`** –
- **`DEFAULT_SEARCH_WEIGHT`** –
- **`OPTION_DISPLAY_TEXT_ATTRIBUTE`** –
- **`SERVICE_TYPE_ATLAS_CORE`** –
- **`TYPEDEF_OPTION_SUPPORTS_PROFILE`** –
- **`TYPEDEF_OPTION_SUPPORTS_SCHEMA`** –

### ATLAS\_BUILTIN\_TYPES

```
ATLAS_BUILTIN_TYPES = (*ATLAS_PRIMITIVE_TYPES, ATLAS_TYPE_DATE, ATLAS_TYPE_OBJECT_ID)
```

Atlas's built-in type names (TDM-19).

### ATLAS\_PRIMITIVE\_TYPES

```
ATLAS_PRIMITIVE_TYPES = (
    ATLAS_TYPE_BOOLEAN,
    ATLAS_TYPE_BYTE,
    ATLAS_TYPE_SHORT,
    ATLAS_TYPE_INT,
    ATLAS_TYPE_LONG,
    ATLAS_TYPE_FLOAT,
    ATLAS_TYPE_DOUBLE,
    ATLAS_TYPE_BIGINTEGER,
    ATLAS_TYPE_BIGDECIMAL,
    ATLAS_TYPE_STRING,
)
```

Atlas's primitive type names (TDM-19).

### ATLAS\_RELATIONSHIP\_ATTRIBUTE\_TYPES

```
ATLAS_RELATIONSHIP_ATTRIBUTE_TYPES = (*ATLAS_PRIMITIVE_TYPES, ATLAS_TYPE_DATE)
```

The type names a relationship attribute may have: the primitives and `date` (TDM-19).

### ATLAS\_TYPE\_ASSET

```
ATLAS_TYPE_ASSET = 'Asset'
```

### ATLAS\_TYPE\_BIGDECIMAL

```
ATLAS_TYPE_BIGDECIMAL = 'bigdecimal'
```

### ATLAS\_TYPE\_BIGINTEGER

```
ATLAS_TYPE_BIGINTEGER = 'biginteger'
```

### ATLAS\_TYPE\_BOOLEAN

```
ATLAS_TYPE_BOOLEAN = 'boolean'
```

### ATLAS\_TYPE\_BYTE

```
ATLAS_TYPE_BYTE = 'byte'
```

### ATLAS\_TYPE\_DATASET

```
ATLAS_TYPE_DATASET = 'DataSet'
```

### ATLAS\_TYPE\_DATE

```
ATLAS_TYPE_DATE = 'date'
```

### ATLAS\_TYPE\_DOUBLE

```
ATLAS_TYPE_DOUBLE = 'double'
```

### ATLAS\_TYPE\_FLOAT

```
ATLAS_TYPE_FLOAT = 'float'
```

### ATLAS\_TYPE\_INFRASTRUCTURE

```
ATLAS_TYPE_INFRASTRUCTURE = 'Infrastructure'
```

### ATLAS\_TYPE\_INT

```
ATLAS_TYPE_INT = 'int'
```

### ATLAS\_TYPE\_LONG

```
ATLAS_TYPE_LONG = 'long'
```

### ATLAS\_TYPE\_OBJECT\_ID

```
ATLAS_TYPE_OBJECT_ID = 'objectid'
```

### ATLAS\_TYPE\_PROCESS

```
ATLAS_TYPE_PROCESS = 'Process'
```

### ATLAS\_TYPE\_SHORT

```
ATLAS_TYPE_SHORT = 'short'
```

### ATLAS\_TYPE\_STRING

```
ATLAS_TYPE_STRING = 'string'
```

### ATTRDEF\_OPTION\_APPEND\_ON\_PARTIAL\_UPDATE

```
ATTRDEF_OPTION_APPEND_ON_PARTIAL_UPDATE = 'isAppendOnPartialUpdate'
```

### ATTRDEF\_OPTION\_SOFT\_REFERENCE

```
ATTRDEF_OPTION_SOFT_REFERENCE = 'isSoftReference'
```

### ATTR\_MAX\_STRING\_LENGTH

```
ATTR_MAX_STRING_LENGTH = 'maxStrLength'
```

### ATTR\_OPTION\_APPLICABLE\_ENTITY\_TYPES

```
ATTR_OPTION_APPLICABLE_ENTITY_TYPES = 'applicableEntityTypes'
```

### ATTR\_VALID\_PATTERN

```
ATTR_VALID_PATTERN = 'validPattern'
```

### CONSTRAINT\_PARAM\_ATTRIBUTE

```
CONSTRAINT_PARAM_ATTRIBUTE = 'attribute'
```

### CONSTRAINT\_PARAM\_GROUP

```
CONSTRAINT_PARAM_GROUP = 'group'
```

The parameter of a `mutuallyExclusive` constraint naming its group (PME-03).

### CONSTRAINT\_TYPE\_INVERSE\_REF

```
CONSTRAINT_TYPE_INVERSE_REF = 'inverseRef'
```

### CONSTRAINT\_TYPE\_MUTUAL\_EXCLUSION

```
CONSTRAINT_TYPE_MUTUAL_EXCLUSION = 'mutuallyExclusive'
```

The constraint type that names the parent group a relationship end belongs to (18.3, PME-01).

Apache Atlas has no such constraint (DV-183).

### CONSTRAINT\_TYPE\_OWNED\_REF

```
CONSTRAINT_TYPE_OWNED_REF = 'ownedRef'
```

### COUNT\_NOT\_SET

```
COUNT_NOT_SET = -1
```

### DEFAULT\_SEARCH\_WEIGHT

```
DEFAULT_SEARCH_WEIGHT = -1
```

### OPTION\_DISPLAY\_TEXT\_ATTRIBUTE

```
OPTION_DISPLAY_TEXT_ATTRIBUTE = 'displayTextAttribute'
```

### SERVICE\_TYPE\_ATLAS\_CORE

```
SERVICE_TYPE_ATLAS_CORE = 'atlas_core'
```

### TYPEDEF\_OPTION\_SUPPORTS\_PROFILE

```
TYPEDEF_OPTION_SUPPORTS_PROFILE = 'supportsProfile'
```

### TYPEDEF\_OPTION\_SUPPORTS\_SCHEMA

```
TYPEDEF_OPTION_SUPPORTS_SCHEMA = 'supportsSchema'
```

### AttributeDefs

```
AttributeDefs = list[AtlasAttributeDef]
```

`attributeDefs`: never null, one definition per name (TDM-06, TDM-07).

### AtlasAttributeDef

Bases: `AtlasModel`

An attribute of a struct, classification, entity, relationship or business metadata type.

A null cardinality, an explicit null boolean, and an empty constraint list are normalised on read, as the Java setters do.

**Show JSON schema:**

```
{
  "$defs": {
    "AtlasConstraintDef": {
      "description": "A constraint on an attribute, such as ``ownedRef`` or ``inverseRef``.",
      "properties": {
        "type": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The constraint type name, e.g. ``ownedRef``.",
          "title": "Type"
        },
        "params": {
          "anyOf": [
            {
              "additionalProperties": true,
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The constraint's parameters, e.g. ``attribute`` for a ref constraint.",
          "title": "Params"
        }
      },
      "title": "AtlasConstraintDef",
      "type": "object"
    },
    "Cardinality": {
      "description": "How many values an attribute or relationship end holds.",
      "enum": [
        "SINGLE",
        "LIST",
        "SET"
      ],
      "title": "Cardinality",
      "type": "string"
    },
    "IndexType": {
      "description": "How an attribute is indexed.",
      "enum": [
        "DEFAULT",
        "STRING"
      ],
      "title": "IndexType",
      "type": "string"
    },
    "JavaBool": {
      "type": "boolean"
    },
    "JavaInt": {
      "type": "integer"
    }
  },
  "description": "An attribute of a struct, classification, entity, relationship or business metadata type.\n\nA null cardinality, an explicit null boolean, and an empty constraint list are\nnormalised on read, as the Java setters do.",
  "properties": {
    "name": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The attribute name, unique within its type.",
      "title": "Name"
    },
    "typeName": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The attribute's type: a primitive or built-in name, an array/map type name, or the name of a defined type.",
      "title": "Typename"
    },
    "isOptional": {
      "$ref": "#/$defs/JavaBool",
      "default": false,
      "description": "Whether an entity may omit the attribute."
    },
    "cardinality": {
      "anyOf": [
        {
          "$ref": "#/$defs/Cardinality"
        },
        {
          "type": "null"
        }
      ],
      "default": "SINGLE",
      "description": "How many values the attribute holds: SINGLE, LIST, or SET. A null reads as SINGLE."
    },
    "valuesMinCount": {
      "$ref": "#/$defs/JavaInt",
      "default": -1,
      "description": "The least number of values a LIST/SET attribute must hold; -1 means unset."
    },
    "valuesMaxCount": {
      "$ref": "#/$defs/JavaInt",
      "default": -1,
      "description": "The most number of values a LIST/SET attribute may hold; -1 means unlimited."
    },
    "isUnique": {
      "$ref": "#/$defs/JavaBool",
      "default": false,
      "description": "Whether the attribute's value is unique across the entities of its type."
    },
    "isIndexable": {
      "$ref": "#/$defs/JavaBool",
      "default": false,
      "description": "Whether the attribute is searchable."
    },
    "includeInNotification": {
      "$ref": "#/$defs/JavaBool",
      "default": false,
      "description": "Whether the attribute's value is carried in change notifications."
    },
    "defaultValue": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The value an entity gets for the attribute when it omits one.",
      "title": "Defaultvalue"
    },
    "description": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "A description of the attribute.",
      "title": "Description"
    },
    "searchWeight": {
      "$ref": "#/$defs/JavaInt",
      "default": -1,
      "description": "The attribute's weight in search scoring, 1 to 10; -1 means unset."
    },
    "indexType": {
      "anyOf": [
        {
          "$ref": "#/$defs/IndexType"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "How a string attribute is indexed: DEFAULT or STRING."
    },
    "constraints": {
      "anyOf": [
        {
          "items": {
            "$ref": "#/$defs/AtlasConstraintDef"
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The constraints on the attribute, e.g. ``ownedRef``/``inverseRef`` pairs. An empty list is written back as null.",
      "title": "Constraints"
    },
    "options": {
      "anyOf": [
        {
          "additionalProperties": {
            "type": "string"
          },
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "Extension options of the attribute, e.g. ``maxStrLength``, ``validPattern``, ``isSoftReference``.",
      "title": "Options"
    },
    "displayName": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The name shown for the attribute in UIs; the name itself when unset.",
      "title": "Displayname"
    }
  },
  "title": "AtlasAttributeDef",
  "type": "object"
}
```

Fields:

- **`name`** ( `str | None` , default: `None` ) –

  The attribute name, unique within its type.
- **`type_name`** ( `str | None` , default: `None` ) –

  The attribute's type: a primitive or built-in name, an array/map type name, or the name of a defined type.
- **`is_optional`** ( `JavaBool` , default: `False` ) –

  Whether an entity may omit the attribute.
- **`cardinality`** ( `Cardinality | None` , default: `SINGLE` ) –

  How many values the attribute holds: SINGLE, LIST, or SET. A null reads as SINGLE.
- **`values_min_count`** ( `JavaInt` , default: `COUNT_NOT_SET` ) –

  The least number of values a LIST/SET attribute must hold; -1 means unset.
- **`values_max_count`** ( `JavaInt` , default: `COUNT_NOT_SET` ) –

  The most number of values a LIST/SET attribute may hold; -1 means unlimited.
- **`is_unique`** ( `JavaBool` , default: `False` ) –

  Whether the attribute's value is unique across the entities of its type.
- **`is_indexable`** ( `JavaBool` , default: `False` ) –

  Whether the attribute is searchable.
- **`include_in_notification`** ( `JavaBool` , default: `False` ) –

  Whether the attribute's value is carried in change notifications.
- **`default_value`** ( `str | None` , default: `None` ) –

  The value an entity gets for the attribute when it omits one.
- **`description`** ( `str | None` , default: `None` ) –

  A description of the attribute.
- **`search_weight`** ( `JavaInt` , default: `DEFAULT_SEARCH_WEIGHT` ) –

  The attribute's weight in search scoring, 1 to 10; -1 means unset.
- **`index_type`** ( `IndexType | None` , default: `None` ) –

  How a string attribute is indexed: DEFAULT or STRING.
- **`constraints`** ( `list[AtlasConstraintDef] | None` , default: `None` ) –

  The constraints on the attribute, e.g. `ownedRef`/`inverseRef` pairs. An empty list is written back as null.
- **`options`** ( `dict[str, str] | None` , default: `None` ) –

  Extension options of the attribute, e.g. `maxStrLength`, `validPattern`, `isSoftReference`.
- **`display_name`** ( `str | None` , default: `None` ) –

  The name shown for the attribute in UIs; the name itself when unset.

#### cardinality

```
cardinality: Cardinality | None = Cardinality.SINGLE
```

How many values the attribute holds: SINGLE, LIST, or SET. A null reads as SINGLE.

#### constraints

```
constraints: list[AtlasConstraintDef] | None = None
```

The constraints on the attribute, e.g. `ownedRef`/`inverseRef` pairs. An empty list is written back as null.

#### default\_value

```
default_value: str | None = None
```

The value an entity gets for the attribute when it omits one.

#### description

```
description: str | None = None
```

A description of the attribute.

#### display\_name

```
display_name: str | None = None
```

The name shown for the attribute in UIs; the name itself when unset.

#### include\_in\_notification

```
include_in_notification: JavaBool = False
```

Whether the attribute's value is carried in change notifications.

#### index\_type

```
index_type: IndexType | None = None
```

How a string attribute is indexed: DEFAULT or STRING.

#### is\_indexable

```
is_indexable: JavaBool = False
```

Whether the attribute is searchable.

#### is\_optional

```
is_optional: JavaBool = False
```

Whether an entity may omit the attribute.

#### is\_unique

```
is_unique: JavaBool = False
```

Whether the attribute's value is unique across the entities of its type.

#### model\_config

```
model_config = ConfigDict(
    alias_generator=to_camel,
    validate_by_alias=True,
    validate_by_name=True,
    validate_assignment=True,
    extra="ignore",
    coerce_numbers_to_str=True,
)
```

#### name

```
name: str | None = None
```

The attribute name, unique within its type.

#### options

```
options: dict[str, str] | None = None
```

Extension options of the attribute, e.g. `maxStrLength`, `validPattern`, `isSoftReference`.

#### search\_weight

```
search_weight: JavaInt = DEFAULT_SEARCH_WEIGHT
```

The attribute's weight in search scoring, 1 to 10; -1 means unset.

#### type\_name

```
type_name: str | None = None
```

The attribute's type: a primitive or built-in name, an array/map type name, or the name of a defined type.

#### values\_max\_count

```
values_max_count: JavaInt = COUNT_NOT_SET
```

The most number of values a LIST/SET attribute may hold; -1 means unlimited.

#### values\_min\_count

```
values_min_count: JavaInt = COUNT_NOT_SET
```

The least number of values a LIST/SET attribute must hold; -1 means unset.

#### add\_constraint

```
add_constraint(constraint: AtlasConstraintDef) -> None
```

Append a constraint.

#### get\_option

```
get_option(name: str) -> str | None
```

The value of option `name`, or None.

#### is\_append\_on\_partial\_update

```
is_append_on_partial_update() -> bool
```

Whether the `isAppendOnPartialUpdate` option is true.

#### is\_soft\_referenced

```
is_soft_referenced() -> bool
```

Whether the `isSoftReference` option is true.

#### set\_option

```
set_option(name: str, value: str) -> None
```

Set option `name` to `value`.

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

### AtlasBaseTypeDef

Bases: `AtlasModel`

What every type definition has: identity, audit fields, name and options.

**Show JSON schema:**

```
{
  "$defs": {
    "Timestamp": {
      "format": "date-time",
      "type": "string"
    }
  },
  "description": "What every type definition has: identity, audit fields, name and options.",
  "properties": {
    "guid": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The server-assigned guid of the type definition.",
      "title": "Guid"
    },
    "createdBy": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The user who created the type.",
      "title": "Createdby"
    },
    "updatedBy": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The user who last updated the type.",
      "title": "Updatedby"
    },
    "createTime": {
      "anyOf": [
        {
          "$ref": "#/$defs/Timestamp"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "When the type was created, in epoch milliseconds."
    },
    "updateTime": {
      "anyOf": [
        {
          "$ref": "#/$defs/Timestamp"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "When the type was last updated, in epoch milliseconds."
    },
    "version": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The version of the type definition.",
      "title": "Version"
    },
    "name": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The unique name of the type.",
      "title": "Name"
    },
    "description": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "A description of the type.",
      "title": "Description"
    },
    "typeVersion": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The version string of the type, used by typedef patches.",
      "title": "Typeversion"
    },
    "serviceType": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The service the type belongs to; built-in types use ``atlas_core``.",
      "title": "Servicetype"
    },
    "options": {
      "anyOf": [
        {
          "additionalProperties": {
            "type": "string"
          },
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "Extension options of the type, e.g. ``applicableEntityTypes``.",
      "title": "Options"
    }
  },
  "title": "AtlasBaseTypeDef",
  "type": "object"
}
```

Fields:

- **`guid`** ( `str | None` , default: `None` ) –

  The server-assigned guid of the type definition.
- **`created_by`** ( `str | None` , default: `None` ) –

  The user who created the type.
- **`updated_by`** ( `str | None` , default: `None` ) –

  The user who last updated the type.
- **`create_time`** ( `Timestamp | None` , default: `None` ) –

  When the type was created, in epoch milliseconds.
- **`update_time`** ( `Timestamp | None` , default: `None` ) –

  When the type was last updated, in epoch milliseconds.
- **`version`** ( `int | None` , default: `None` ) –

  The version of the type definition.
- **`name`** ( `str | None` , default: `None` ) –

  The unique name of the type.
- **`description`** ( `str | None` , default: `None` ) –

  A description of the type.
- **`type_version`** ( `str | None` , default: `None` ) –

  The version string of the type, used by typedef patches.
- **`service_type`** ( `str | None` , default: `None` ) –

  The service the type belongs to; built-in types use `atlas_core`.
- **`options`** ( `dict[str, str] | None` , default: `None` ) –

  Extension options of the type, e.g. `applicableEntityTypes`.

#### CATEGORY

```
CATEGORY: TypeCategory
```

#### category

```
category: TypeCategory
```

The kind of this type definition, fixed by its class; never read from input (TDM-04).

#### create\_time

```
create_time: Timestamp | None = None
```

When the type was created, in epoch milliseconds.

#### created\_by

```
created_by: str | None = None
```

The user who created the type.

#### description

```
description: str | None = None
```

A description of the type.

#### guid

```
guid: str | None = None
```

The server-assigned guid of the type definition.

#### model\_config

```
model_config = ConfigDict(
    alias_generator=to_camel,
    validate_by_alias=True,
    validate_by_name=True,
    validate_assignment=True,
    extra="ignore",
    coerce_numbers_to_str=True,
)
```

#### name

```
name: str | None = None
```

The unique name of the type.

#### options

```
options: dict[str, str] | None = None
```

Extension options of the type, e.g. `applicableEntityTypes`.

#### service\_type

```
service_type: str | None = None
```

The service the type belongs to; built-in types use `atlas_core`.

#### type\_version

```
type_version: str | None = None
```

The version string of the type, used by typedef patches.

#### update\_time

```
update_time: Timestamp | None = None
```

When the type was last updated, in epoch milliseconds.

#### updated\_by

```
updated_by: str | None = None
```

The user who last updated the type.

#### version

```
version: int | None = None
```

The version of the type definition.

#### get\_option

```
get_option(name: str) -> str | None
```

The value of option `name`, or None.

#### set\_option

```
set_option(name: str, value: str) -> None
```

Set option `name` to `value`.

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

### AtlasBusinessMetadataDef

Bases: `AtlasStructDef`

A business metadata type: attributes that apply to the entity types its options name.

**Show JSON schema:**

```
{
  "$defs": {
    "AtlasAttributeDef": {
      "description": "An attribute of a struct, classification, entity, relationship or business metadata type.\n\nA null cardinality, an explicit null boolean, and an empty constraint list are\nnormalised on read, as the Java setters do.",
      "properties": {
        "name": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The attribute name, unique within its type.",
          "title": "Name"
        },
        "typeName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The attribute's type: a primitive or built-in name, an array/map type name, or the name of a defined type.",
          "title": "Typename"
        },
        "isOptional": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether an entity may omit the attribute."
        },
        "cardinality": {
          "anyOf": [
            {
              "$ref": "#/$defs/Cardinality"
            },
            {
              "type": "null"
            }
          ],
          "default": "SINGLE",
          "description": "How many values the attribute holds: SINGLE, LIST, or SET. A null reads as SINGLE."
        },
        "valuesMinCount": {
          "$ref": "#/$defs/JavaInt",
          "default": -1,
          "description": "The least number of values a LIST/SET attribute must hold; -1 means unset."
        },
        "valuesMaxCount": {
          "$ref": "#/$defs/JavaInt",
          "default": -1,
          "description": "The most number of values a LIST/SET attribute may hold; -1 means unlimited."
        },
        "isUnique": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether the attribute's value is unique across the entities of its type."
        },
        "isIndexable": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether the attribute is searchable."
        },
        "includeInNotification": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether the attribute's value is carried in change notifications."
        },
        "defaultValue": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The value an entity gets for the attribute when it omits one.",
          "title": "Defaultvalue"
        },
        "description": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "A description of the attribute.",
          "title": "Description"
        },
        "searchWeight": {
          "$ref": "#/$defs/JavaInt",
          "default": -1,
          "description": "The attribute's weight in search scoring, 1 to 10; -1 means unset."
        },
        "indexType": {
          "anyOf": [
            {
              "$ref": "#/$defs/IndexType"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "How a string attribute is indexed: DEFAULT or STRING."
        },
        "constraints": {
          "anyOf": [
            {
              "items": {
                "$ref": "#/$defs/AtlasConstraintDef"
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The constraints on the attribute, e.g. ``ownedRef``/``inverseRef`` pairs. An empty list is written back as null.",
          "title": "Constraints"
        },
        "options": {
          "anyOf": [
            {
              "additionalProperties": {
                "type": "string"
              },
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "Extension options of the attribute, e.g. ``maxStrLength``, ``validPattern``, ``isSoftReference``.",
          "title": "Options"
        },
        "displayName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The name shown for the attribute in UIs; the name itself when unset.",
          "title": "Displayname"
        }
      },
      "title": "AtlasAttributeDef",
      "type": "object"
    },
    "AtlasConstraintDef": {
      "description": "A constraint on an attribute, such as ``ownedRef`` or ``inverseRef``.",
      "properties": {
        "type": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The constraint type name, e.g. ``ownedRef``.",
          "title": "Type"
        },
        "params": {
          "anyOf": [
            {
              "additionalProperties": true,
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The constraint's parameters, e.g. ``attribute`` for a ref constraint.",
          "title": "Params"
        }
      },
      "title": "AtlasConstraintDef",
      "type": "object"
    },
    "AttributeDefs": {
      "items": {
        "$ref": "#/$defs/AtlasAttributeDef"
      },
      "type": "array"
    },
    "Cardinality": {
      "description": "How many values an attribute or relationship end holds.",
      "enum": [
        "SINGLE",
        "LIST",
        "SET"
      ],
      "title": "Cardinality",
      "type": "string"
    },
    "IndexType": {
      "description": "How an attribute is indexed.",
      "enum": [
        "DEFAULT",
        "STRING"
      ],
      "title": "IndexType",
      "type": "string"
    },
    "JavaBool": {
      "type": "boolean"
    },
    "JavaInt": {
      "type": "integer"
    },
    "Timestamp": {
      "format": "date-time",
      "type": "string"
    }
  },
  "description": "A business metadata type: attributes that apply to the entity types its options name.",
  "properties": {
    "guid": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The server-assigned guid of the type definition.",
      "title": "Guid"
    },
    "createdBy": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The user who created the type.",
      "title": "Createdby"
    },
    "updatedBy": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The user who last updated the type.",
      "title": "Updatedby"
    },
    "createTime": {
      "anyOf": [
        {
          "$ref": "#/$defs/Timestamp"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "When the type was created, in epoch milliseconds."
    },
    "updateTime": {
      "anyOf": [
        {
          "$ref": "#/$defs/Timestamp"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "When the type was last updated, in epoch milliseconds."
    },
    "version": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The version of the type definition.",
      "title": "Version"
    },
    "name": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The unique name of the type.",
      "title": "Name"
    },
    "description": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "A description of the type.",
      "title": "Description"
    },
    "typeVersion": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The version string of the type, used by typedef patches.",
      "title": "Typeversion"
    },
    "serviceType": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The service the type belongs to; built-in types use ``atlas_core``.",
      "title": "Servicetype"
    },
    "options": {
      "anyOf": [
        {
          "additionalProperties": {
            "type": "string"
          },
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "Extension options of the type, e.g. ``applicableEntityTypes``.",
      "title": "Options"
    },
    "attributeDefs": {
      "$ref": "#/$defs/AttributeDefs",
      "description": "The attributes of the type; one definition per name, the last given for a name wins."
    }
  },
  "title": "AtlasBusinessMetadataDef",
  "type": "object"
}
```

Fields:

- **`guid`** ( `str | None` , default: `None` ) –

  The server-assigned guid of the type definition.
- **`created_by`** ( `str | None` , default: `None` ) –

  The user who created the type.
- **`updated_by`** ( `str | None` , default: `None` ) –

  The user who last updated the type.
- **`create_time`** ( `Timestamp | None` , default: `None` ) –

  When the type was created, in epoch milliseconds.
- **`update_time`** ( `Timestamp | None` , default: `None` ) –

  When the type was last updated, in epoch milliseconds.
- **`version`** ( `int | None` , default: `None` ) –

  The version of the type definition.
- **`name`** ( `str | None` , default: `None` ) –

  The unique name of the type.
- **`description`** ( `str | None` , default: `None` ) –

  A description of the type.
- **`type_version`** ( `str | None` , default: `None` ) –

  The version string of the type, used by typedef patches.
- **`service_type`** ( `str | None` , default: `None` ) –

  The service the type belongs to; built-in types use `atlas_core`.
- **`options`** ( `dict[str, str] | None` , default: `None` ) –

  Extension options of the type, e.g. `applicableEntityTypes`.
- **`attribute_defs`** ( `AttributeDefs` , default: *required* ) –

  The attributes of the type; one definition per name, the last given for a name wins.

#### CATEGORY

```
CATEGORY: TypeCategory = TypeCategory.BUSINESS_METADATA
```

#### attribute\_defs

```
attribute_defs: AttributeDefs
```

The attributes of the type; one definition per name, the last given for a name wins.

#### category

```
category: TypeCategory
```

The kind of this type definition, fixed by its class; never read from input (TDM-04).

#### create\_time

```
create_time: Timestamp | None = None
```

When the type was created, in epoch milliseconds.

#### created\_by

```
created_by: str | None = None
```

The user who created the type.

#### description

```
description: str | None = None
```

A description of the type.

#### guid

```
guid: str | None = None
```

The server-assigned guid of the type definition.

#### model\_config

```
model_config = ConfigDict(
    alias_generator=to_camel,
    validate_by_alias=True,
    validate_by_name=True,
    validate_assignment=True,
    extra="ignore",
    coerce_numbers_to_str=True,
)
```

#### name

```
name: str | None = None
```

The unique name of the type.

#### options

```
options: dict[str, str] | None = None
```

Extension options of the type, e.g. `applicableEntityTypes`.

#### service\_type

```
service_type: str | None = None
```

The service the type belongs to; built-in types use `atlas_core`.

#### type\_version

```
type_version: str | None = None
```

The version string of the type, used by typedef patches.

#### update\_time

```
update_time: Timestamp | None = None
```

When the type was last updated, in epoch milliseconds.

#### updated\_by

```
updated_by: str | None = None
```

The user who last updated the type.

#### version

```
version: int | None = None
```

The version of the type definition.

#### add\_attribute

```
add_attribute(attribute: AtlasAttributeDef) -> None
```

Add `attribute` at the end, replacing one with the same name (TDM-16).

#### get\_attribute

```
get_attribute(name: str | None) -> AtlasAttributeDef | None
```

The attribute definition named `name`, compared without case, or None (TDM-16).

#### get\_option

```
get_option(name: str) -> str | None
```

The value of option `name`, or None.

#### has\_attribute

```
has_attribute(name: str | None) -> bool
```

Whether an attribute definition is named `name`, compared without case (TDM-16).

#### remove\_attribute

```
remove_attribute(name: str | None) -> None
```

Remove the attribute definitions named `name`, compared without case (TDM-16).

#### set\_option

```
set_option(name: str, value: str) -> None
```

Set option `name` to `value`.

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

### AtlasClassificationDef

Bases: `AtlasStructDef`

A classification type: attributes, super types and the entity types it may be applied to.

**Show JSON schema:**

```
{
  "$defs": {
    "AtlasAttributeDef": {
      "description": "An attribute of a struct, classification, entity, relationship or business metadata type.\n\nA null cardinality, an explicit null boolean, and an empty constraint list are\nnormalised on read, as the Java setters do.",
      "properties": {
        "name": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The attribute name, unique within its type.",
          "title": "Name"
        },
        "typeName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The attribute's type: a primitive or built-in name, an array/map type name, or the name of a defined type.",
          "title": "Typename"
        },
        "isOptional": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether an entity may omit the attribute."
        },
        "cardinality": {
          "anyOf": [
            {
              "$ref": "#/$defs/Cardinality"
            },
            {
              "type": "null"
            }
          ],
          "default": "SINGLE",
          "description": "How many values the attribute holds: SINGLE, LIST, or SET. A null reads as SINGLE."
        },
        "valuesMinCount": {
          "$ref": "#/$defs/JavaInt",
          "default": -1,
          "description": "The least number of values a LIST/SET attribute must hold; -1 means unset."
        },
        "valuesMaxCount": {
          "$ref": "#/$defs/JavaInt",
          "default": -1,
          "description": "The most number of values a LIST/SET attribute may hold; -1 means unlimited."
        },
        "isUnique": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether the attribute's value is unique across the entities of its type."
        },
        "isIndexable": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether the attribute is searchable."
        },
        "includeInNotification": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether the attribute's value is carried in change notifications."
        },
        "defaultValue": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The value an entity gets for the attribute when it omits one.",
          "title": "Defaultvalue"
        },
        "description": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "A description of the attribute.",
          "title": "Description"
        },
        "searchWeight": {
          "$ref": "#/$defs/JavaInt",
          "default": -1,
          "description": "The attribute's weight in search scoring, 1 to 10; -1 means unset."
        },
        "indexType": {
          "anyOf": [
            {
              "$ref": "#/$defs/IndexType"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "How a string attribute is indexed: DEFAULT or STRING."
        },
        "constraints": {
          "anyOf": [
            {
              "items": {
                "$ref": "#/$defs/AtlasConstraintDef"
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The constraints on the attribute, e.g. ``ownedRef``/``inverseRef`` pairs. An empty list is written back as null.",
          "title": "Constraints"
        },
        "options": {
          "anyOf": [
            {
              "additionalProperties": {
                "type": "string"
              },
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "Extension options of the attribute, e.g. ``maxStrLength``, ``validPattern``, ``isSoftReference``.",
          "title": "Options"
        },
        "displayName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The name shown for the attribute in UIs; the name itself when unset.",
          "title": "Displayname"
        }
      },
      "title": "AtlasAttributeDef",
      "type": "object"
    },
    "AtlasConstraintDef": {
      "description": "A constraint on an attribute, such as ``ownedRef`` or ``inverseRef``.",
      "properties": {
        "type": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The constraint type name, e.g. ``ownedRef``.",
          "title": "Type"
        },
        "params": {
          "anyOf": [
            {
              "additionalProperties": true,
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The constraint's parameters, e.g. ``attribute`` for a ref constraint.",
          "title": "Params"
        }
      },
      "title": "AtlasConstraintDef",
      "type": "object"
    },
    "AttributeDefs": {
      "items": {
        "$ref": "#/$defs/AtlasAttributeDef"
      },
      "type": "array"
    },
    "Cardinality": {
      "description": "How many values an attribute or relationship end holds.",
      "enum": [
        "SINGLE",
        "LIST",
        "SET"
      ],
      "title": "Cardinality",
      "type": "string"
    },
    "IndexType": {
      "description": "How an attribute is indexed.",
      "enum": [
        "DEFAULT",
        "STRING"
      ],
      "title": "IndexType",
      "type": "string"
    },
    "JavaBool": {
      "type": "boolean"
    },
    "JavaInt": {
      "type": "integer"
    },
    "NameSet": {
      "items": {
        "type": "string"
      },
      "type": "array"
    },
    "OptionalNameSet": {
      "anyOf": [
        {
          "items": {
            "type": "string"
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ]
    },
    "Timestamp": {
      "format": "date-time",
      "type": "string"
    }
  },
  "description": "A classification type: attributes, super types and the entity types it may be applied to.",
  "properties": {
    "guid": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The server-assigned guid of the type definition.",
      "title": "Guid"
    },
    "createdBy": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The user who created the type.",
      "title": "Createdby"
    },
    "updatedBy": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The user who last updated the type.",
      "title": "Updatedby"
    },
    "createTime": {
      "anyOf": [
        {
          "$ref": "#/$defs/Timestamp"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "When the type was created, in epoch milliseconds."
    },
    "updateTime": {
      "anyOf": [
        {
          "$ref": "#/$defs/Timestamp"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "When the type was last updated, in epoch milliseconds."
    },
    "version": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The version of the type definition.",
      "title": "Version"
    },
    "name": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The unique name of the type.",
      "title": "Name"
    },
    "description": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "A description of the type.",
      "title": "Description"
    },
    "typeVersion": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The version string of the type, used by typedef patches.",
      "title": "Typeversion"
    },
    "serviceType": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The service the type belongs to; built-in types use ``atlas_core``.",
      "title": "Servicetype"
    },
    "options": {
      "anyOf": [
        {
          "additionalProperties": {
            "type": "string"
          },
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "Extension options of the type, e.g. ``applicableEntityTypes``.",
      "title": "Options"
    },
    "attributeDefs": {
      "$ref": "#/$defs/AttributeDefs",
      "description": "The attributes of the type; one definition per name, the last given for a name wins."
    },
    "superTypes": {
      "$ref": "#/$defs/NameSet",
      "description": "The classifications this one extends."
    },
    "entityTypes": {
      "$ref": "#/$defs/NameSet",
      "description": "The entity types the classification may be applied to."
    },
    "subTypes": {
      "$ref": "#/$defs/OptionalNameSet",
      "default": null,
      "description": "The classifications extending this one; derived by the server, ignored on create and update."
    }
  },
  "title": "AtlasClassificationDef",
  "type": "object"
}
```

Fields:

- **`guid`** ( `str | None` , default: `None` ) –

  The server-assigned guid of the type definition.
- **`created_by`** ( `str | None` , default: `None` ) –

  The user who created the type.
- **`updated_by`** ( `str | None` , default: `None` ) –

  The user who last updated the type.
- **`create_time`** ( `Timestamp | None` , default: `None` ) –

  When the type was created, in epoch milliseconds.
- **`update_time`** ( `Timestamp | None` , default: `None` ) –

  When the type was last updated, in epoch milliseconds.
- **`version`** ( `int | None` , default: `None` ) –

  The version of the type definition.
- **`name`** ( `str | None` , default: `None` ) –

  The unique name of the type.
- **`description`** ( `str | None` , default: `None` ) –

  A description of the type.
- **`type_version`** ( `str | None` , default: `None` ) –

  The version string of the type, used by typedef patches.
- **`service_type`** ( `str | None` , default: `None` ) –

  The service the type belongs to; built-in types use `atlas_core`.
- **`options`** ( `dict[str, str] | None` , default: `None` ) –

  Extension options of the type, e.g. `applicableEntityTypes`.
- **`attribute_defs`** ( `AttributeDefs` , default: *required* ) –

  The attributes of the type; one definition per name, the last given for a name wins.
- **`super_types`** ( `NameSet` , default: *required* ) –

  The classifications this one extends.
- **`entity_types`** ( `NameSet` , default: *required* ) –

  The entity types the classification may be applied to.
- **`sub_types`** ( `OptionalNameSet` , default: `None` ) –

  The classifications extending this one; derived by the server, ignored on create and update.

#### CATEGORY

```
CATEGORY: TypeCategory = TypeCategory.CLASSIFICATION
```

#### attribute\_defs

```
attribute_defs: AttributeDefs
```

The attributes of the type; one definition per name, the last given for a name wins.

#### category

```
category: TypeCategory
```

The kind of this type definition, fixed by its class; never read from input (TDM-04).

#### create\_time

```
create_time: Timestamp | None = None
```

When the type was created, in epoch milliseconds.

#### created\_by

```
created_by: str | None = None
```

The user who created the type.

#### description

```
description: str | None = None
```

A description of the type.

#### entity\_types

```
entity_types: NameSet
```

The entity types the classification may be applied to.

#### guid

```
guid: str | None = None
```

The server-assigned guid of the type definition.

#### model\_config

```
model_config = ConfigDict(
    alias_generator=to_camel,
    validate_by_alias=True,
    validate_by_name=True,
    validate_assignment=True,
    extra="ignore",
    coerce_numbers_to_str=True,
)
```

#### name

```
name: str | None = None
```

The unique name of the type.

#### options

```
options: dict[str, str] | None = None
```

Extension options of the type, e.g. `applicableEntityTypes`.

#### service\_type

```
service_type: str | None = None
```

The service the type belongs to; built-in types use `atlas_core`.

#### sub\_types

```
sub_types: OptionalNameSet = None
```

The classifications extending this one; derived by the server, ignored on create and update.

#### super\_types

```
super_types: NameSet
```

The classifications this one extends.

#### type\_version

```
type_version: str | None = None
```

The version string of the type, used by typedef patches.

#### update\_time

```
update_time: Timestamp | None = None
```

When the type was last updated, in epoch milliseconds.

#### updated\_by

```
updated_by: str | None = None
```

The user who last updated the type.

#### version

```
version: int | None = None
```

The version of the type definition.

#### add\_attribute

```
add_attribute(attribute: AtlasAttributeDef) -> None
```

Add `attribute` at the end, replacing one with the same name (TDM-16).

#### add\_entity\_type

```
add_entity_type(name: str) -> None
```

Allow the classification on entity type `name` (TDM-16).

#### add\_super\_type

```
add_super_type(name: str) -> None
```

Add the super type `name` (TDM-16).

#### get\_attribute

```
get_attribute(name: str | None) -> AtlasAttributeDef | None
```

The attribute definition named `name`, compared without case, or None (TDM-16).

#### get\_option

```
get_option(name: str) -> str | None
```

The value of option `name`, or None.

#### has\_attribute

```
has_attribute(name: str | None) -> bool
```

Whether an attribute definition is named `name`, compared without case (TDM-16).

#### has\_entity\_type

```
has_entity_type(name: str) -> bool
```

Whether the classification may be applied to entity type `name`, compared exactly (TDM-16).

#### has\_super\_type

```
has_super_type(name: str) -> bool
```

Whether `name` is a super type, compared exactly (TDM-16).

#### remove\_attribute

```
remove_attribute(name: str | None) -> None
```

Remove the attribute definitions named `name`, compared without case (TDM-16).

#### remove\_entity\_type

```
remove_entity_type(name: str) -> None
```

No longer allow the classification on entity type `name` (TDM-16).

#### remove\_super\_type

```
remove_super_type(name: str) -> None
```

Remove the super type `name` (TDM-16).

#### set\_option

```
set_option(name: str, value: str) -> None
```

Set option `name` to `value`.

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

### AtlasConstraintDef

Bases: `AtlasModel`

A constraint on an attribute, such as `ownedRef` or `inverseRef`.

**Show JSON schema:**

```
{
  "description": "A constraint on an attribute, such as ``ownedRef`` or ``inverseRef``.",
  "properties": {
    "type": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The constraint type name, e.g. ``ownedRef``.",
      "title": "Type"
    },
    "params": {
      "anyOf": [
        {
          "additionalProperties": true,
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The constraint's parameters, e.g. ``attribute`` for a ref constraint.",
      "title": "Params"
    }
  },
  "title": "AtlasConstraintDef",
  "type": "object"
}
```

Fields:

- **`type`** ( `str | None` , default: `None` ) –

  The constraint type name, e.g. `ownedRef`.
- **`params`** ( `dict[str, Any] | None` , default: `None` ) –

  The constraint's parameters, e.g. `attribute` for a ref constraint.

#### model\_config

```
model_config = ConfigDict(
    alias_generator=to_camel,
    validate_by_alias=True,
    validate_by_name=True,
    validate_assignment=True,
    extra="ignore",
    coerce_numbers_to_str=True,
)
```

#### params

```
params: dict[str, Any] | None = None
```

The constraint's parameters, e.g. `attribute` for a ref constraint.

#### type

```
type: str | None = None
```

The constraint type name, e.g. `ownedRef`.

#### get\_param

```
get_param(name: str) -> Any
```

The value of parameter `name`, or None.

#### is\_constraint\_type

```
is_constraint_type(name: str | None) -> bool
```

Whether this constraint is of type `name`, compared without case.

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

### AtlasEntityDef

Bases: `AtlasStructDef`

An entity type.

**Show JSON schema:**

```
{
  "$defs": {
    "AtlasAttributeDef": {
      "description": "An attribute of a struct, classification, entity, relationship or business metadata type.\n\nA null cardinality, an explicit null boolean, and an empty constraint list are\nnormalised on read, as the Java setters do.",
      "properties": {
        "name": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The attribute name, unique within its type.",
          "title": "Name"
        },
        "typeName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The attribute's type: a primitive or built-in name, an array/map type name, or the name of a defined type.",
          "title": "Typename"
        },
        "isOptional": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether an entity may omit the attribute."
        },
        "cardinality": {
          "anyOf": [
            {
              "$ref": "#/$defs/Cardinality"
            },
            {
              "type": "null"
            }
          ],
          "default": "SINGLE",
          "description": "How many values the attribute holds: SINGLE, LIST, or SET. A null reads as SINGLE."
        },
        "valuesMinCount": {
          "$ref": "#/$defs/JavaInt",
          "default": -1,
          "description": "The least number of values a LIST/SET attribute must hold; -1 means unset."
        },
        "valuesMaxCount": {
          "$ref": "#/$defs/JavaInt",
          "default": -1,
          "description": "The most number of values a LIST/SET attribute may hold; -1 means unlimited."
        },
        "isUnique": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether the attribute's value is unique across the entities of its type."
        },
        "isIndexable": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether the attribute is searchable."
        },
        "includeInNotification": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether the attribute's value is carried in change notifications."
        },
        "defaultValue": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The value an entity gets for the attribute when it omits one.",
          "title": "Defaultvalue"
        },
        "description": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "A description of the attribute.",
          "title": "Description"
        },
        "searchWeight": {
          "$ref": "#/$defs/JavaInt",
          "default": -1,
          "description": "The attribute's weight in search scoring, 1 to 10; -1 means unset."
        },
        "indexType": {
          "anyOf": [
            {
              "$ref": "#/$defs/IndexType"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "How a string attribute is indexed: DEFAULT or STRING."
        },
        "constraints": {
          "anyOf": [
            {
              "items": {
                "$ref": "#/$defs/AtlasConstraintDef"
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The constraints on the attribute, e.g. ``ownedRef``/``inverseRef`` pairs. An empty list is written back as null.",
          "title": "Constraints"
        },
        "options": {
          "anyOf": [
            {
              "additionalProperties": {
                "type": "string"
              },
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "Extension options of the attribute, e.g. ``maxStrLength``, ``validPattern``, ``isSoftReference``.",
          "title": "Options"
        },
        "displayName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The name shown for the attribute in UIs; the name itself when unset.",
          "title": "Displayname"
        }
      },
      "title": "AtlasAttributeDef",
      "type": "object"
    },
    "AtlasConstraintDef": {
      "description": "A constraint on an attribute, such as ``ownedRef`` or ``inverseRef``.",
      "properties": {
        "type": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The constraint type name, e.g. ``ownedRef``.",
          "title": "Type"
        },
        "params": {
          "anyOf": [
            {
              "additionalProperties": true,
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The constraint's parameters, e.g. ``attribute`` for a ref constraint.",
          "title": "Params"
        }
      },
      "title": "AtlasConstraintDef",
      "type": "object"
    },
    "AtlasRelationshipAttributeDef": {
      "description": "An entity attribute that a relationship type adds; read-only, derived from the relationship types.",
      "properties": {
        "name": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The attribute name, unique within its type.",
          "title": "Name"
        },
        "typeName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The attribute's type: a primitive or built-in name, an array/map type name, or the name of a defined type.",
          "title": "Typename"
        },
        "isOptional": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether an entity may omit the attribute."
        },
        "cardinality": {
          "anyOf": [
            {
              "$ref": "#/$defs/Cardinality"
            },
            {
              "type": "null"
            }
          ],
          "default": "SINGLE",
          "description": "How many values the attribute holds: SINGLE, LIST, or SET. A null reads as SINGLE."
        },
        "valuesMinCount": {
          "$ref": "#/$defs/JavaInt",
          "default": -1,
          "description": "The least number of values a LIST/SET attribute must hold; -1 means unset."
        },
        "valuesMaxCount": {
          "$ref": "#/$defs/JavaInt",
          "default": -1,
          "description": "The most number of values a LIST/SET attribute may hold; -1 means unlimited."
        },
        "isUnique": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether the attribute's value is unique across the entities of its type."
        },
        "isIndexable": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether the attribute is searchable."
        },
        "includeInNotification": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether the attribute's value is carried in change notifications."
        },
        "defaultValue": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The value an entity gets for the attribute when it omits one.",
          "title": "Defaultvalue"
        },
        "description": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "A description of the attribute.",
          "title": "Description"
        },
        "searchWeight": {
          "$ref": "#/$defs/JavaInt",
          "default": -1,
          "description": "The attribute's weight in search scoring, 1 to 10; -1 means unset."
        },
        "indexType": {
          "anyOf": [
            {
              "$ref": "#/$defs/IndexType"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "How a string attribute is indexed: DEFAULT or STRING."
        },
        "constraints": {
          "anyOf": [
            {
              "items": {
                "$ref": "#/$defs/AtlasConstraintDef"
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The constraints on the attribute, e.g. ``ownedRef``/``inverseRef`` pairs. An empty list is written back as null.",
          "title": "Constraints"
        },
        "options": {
          "anyOf": [
            {
              "additionalProperties": {
                "type": "string"
              },
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "Extension options of the attribute, e.g. ``maxStrLength``, ``validPattern``, ``isSoftReference``.",
          "title": "Options"
        },
        "displayName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The name shown for the attribute in UIs; the name itself when unset.",
          "title": "Displayname"
        },
        "relationshipTypeName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The name of the relationship type that adds this attribute.",
          "title": "Relationshiptypename"
        },
        "isLegacyAttribute": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether the attribute comes from a legacy relationship end definition."
        }
      },
      "title": "AtlasRelationshipAttributeDef",
      "type": "object"
    },
    "AttributeDefs": {
      "items": {
        "$ref": "#/$defs/AtlasAttributeDef"
      },
      "type": "array"
    },
    "Cardinality": {
      "description": "How many values an attribute or relationship end holds.",
      "enum": [
        "SINGLE",
        "LIST",
        "SET"
      ],
      "title": "Cardinality",
      "type": "string"
    },
    "IndexType": {
      "description": "How an attribute is indexed.",
      "enum": [
        "DEFAULT",
        "STRING"
      ],
      "title": "IndexType",
      "type": "string"
    },
    "JavaBool": {
      "type": "boolean"
    },
    "JavaInt": {
      "type": "integer"
    },
    "NameSet": {
      "items": {
        "type": "string"
      },
      "type": "array"
    },
    "OptionalNameSet": {
      "anyOf": [
        {
          "items": {
            "type": "string"
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ]
    },
    "Timestamp": {
      "format": "date-time",
      "type": "string"
    }
  },
  "description": "An entity type.",
  "properties": {
    "guid": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The server-assigned guid of the type definition.",
      "title": "Guid"
    },
    "createdBy": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The user who created the type.",
      "title": "Createdby"
    },
    "updatedBy": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The user who last updated the type.",
      "title": "Updatedby"
    },
    "createTime": {
      "anyOf": [
        {
          "$ref": "#/$defs/Timestamp"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "When the type was created, in epoch milliseconds."
    },
    "updateTime": {
      "anyOf": [
        {
          "$ref": "#/$defs/Timestamp"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "When the type was last updated, in epoch milliseconds."
    },
    "version": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The version of the type definition.",
      "title": "Version"
    },
    "name": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The unique name of the type.",
      "title": "Name"
    },
    "description": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "A description of the type.",
      "title": "Description"
    },
    "typeVersion": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The version string of the type, used by typedef patches.",
      "title": "Typeversion"
    },
    "serviceType": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The service the type belongs to; built-in types use ``atlas_core``.",
      "title": "Servicetype"
    },
    "options": {
      "anyOf": [
        {
          "additionalProperties": {
            "type": "string"
          },
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "Extension options of the type, e.g. ``applicableEntityTypes``.",
      "title": "Options"
    },
    "attributeDefs": {
      "$ref": "#/$defs/AttributeDefs",
      "description": "The attributes of the type; one definition per name, the last given for a name wins."
    },
    "superTypes": {
      "$ref": "#/$defs/NameSet",
      "description": "The entity types this one extends."
    },
    "subTypes": {
      "$ref": "#/$defs/OptionalNameSet",
      "default": null,
      "description": "The entity types extending this one; derived by the server, ignored on create and update."
    },
    "relationshipAttributeDefs": {
      "anyOf": [
        {
          "items": {
            "$ref": "#/$defs/AtlasRelationshipAttributeDef"
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The attributes added by relationship types; derived by the server, ignored on create and update.",
      "title": "Relationshipattributedefs"
    },
    "businessAttributeDefs": {
      "anyOf": [
        {
          "additionalProperties": {
            "items": {
              "$ref": "#/$defs/AtlasAttributeDef"
            },
            "type": "array"
          },
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The attributes of the business metadata types that apply to this one, keyed by business metadata type name; derived by the server, ignored on create and update.",
      "title": "Businessattributedefs"
    }
  },
  "title": "AtlasEntityDef",
  "type": "object"
}
```

Fields:

- **`guid`** ( `str | None` , default: `None` ) –

  The server-assigned guid of the type definition.
- **`created_by`** ( `str | None` , default: `None` ) –

  The user who created the type.
- **`updated_by`** ( `str | None` , default: `None` ) –

  The user who last updated the type.
- **`create_time`** ( `Timestamp | None` , default: `None` ) –

  When the type was created, in epoch milliseconds.
- **`update_time`** ( `Timestamp | None` , default: `None` ) –

  When the type was last updated, in epoch milliseconds.
- **`version`** ( `int | None` , default: `None` ) –

  The version of the type definition.
- **`name`** ( `str | None` , default: `None` ) –

  The unique name of the type.
- **`description`** ( `str | None` , default: `None` ) –

  A description of the type.
- **`type_version`** ( `str | None` , default: `None` ) –

  The version string of the type, used by typedef patches.
- **`service_type`** ( `str | None` , default: `None` ) –

  The service the type belongs to; built-in types use `atlas_core`.
- **`options`** ( `dict[str, str] | None` , default: `None` ) –

  Extension options of the type, e.g. `applicableEntityTypes`.
- **`attribute_defs`** ( `AttributeDefs` , default: *required* ) –

  The attributes of the type; one definition per name, the last given for a name wins.
- **`super_types`** ( `NameSet` , default: *required* ) –

  The entity types this one extends.
- **`sub_types`** ( `OptionalNameSet` , default: `None` ) –

  The entity types extending this one; derived by the server, ignored on create and update.
- **`relationship_attribute_defs`** ( `list[AtlasRelationshipAttributeDef] | None` , default: `None` ) –

  The attributes added by relationship types; derived by the server, ignored on create and update.
- **`business_attribute_defs`** ( `dict[str, list[AtlasAttributeDef]] | None` , default: `None` ) –

  The attributes of the business metadata types that apply to this one, keyed by business metadata type name; derived by the server, ignored on create and update.

#### CATEGORY

```
CATEGORY: TypeCategory = TypeCategory.ENTITY
```

#### attribute\_defs

```
attribute_defs: AttributeDefs
```

The attributes of the type; one definition per name, the last given for a name wins.

#### business\_attribute\_defs

```
business_attribute_defs: dict[str, list[AtlasAttributeDef]] | None = None
```

The attributes of the business metadata types that apply to this one, keyed by business metadata type name; derived by the server, ignored on create and update.

#### category

```
category: TypeCategory
```

The kind of this type definition, fixed by its class; never read from input (TDM-04).

#### create\_time

```
create_time: Timestamp | None = None
```

When the type was created, in epoch milliseconds.

#### created\_by

```
created_by: str | None = None
```

The user who created the type.

#### description

```
description: str | None = None
```

A description of the type.

#### guid

```
guid: str | None = None
```

The server-assigned guid of the type definition.

#### model\_config

```
model_config = ConfigDict(
    alias_generator=to_camel,
    validate_by_alias=True,
    validate_by_name=True,
    validate_assignment=True,
    extra="ignore",
    coerce_numbers_to_str=True,
)
```

#### name

```
name: str | None = None
```

The unique name of the type.

#### options

```
options: dict[str, str] | None = None
```

Extension options of the type, e.g. `applicableEntityTypes`.

#### relationship\_attribute\_defs

```
relationship_attribute_defs: list[AtlasRelationshipAttributeDef] | None = None
```

The attributes added by relationship types; derived by the server, ignored on create and update.

#### service\_type

```
service_type: str | None = None
```

The service the type belongs to; built-in types use `atlas_core`.

#### sub\_types

```
sub_types: OptionalNameSet = None
```

The entity types extending this one; derived by the server, ignored on create and update.

#### super\_types

```
super_types: NameSet
```

The entity types this one extends.

#### type\_version

```
type_version: str | None = None
```

The version string of the type, used by typedef patches.

#### update\_time

```
update_time: Timestamp | None = None
```

When the type was last updated, in epoch milliseconds.

#### updated\_by

```
updated_by: str | None = None
```

The user who last updated the type.

#### version

```
version: int | None = None
```

The version of the type definition.

#### add\_attribute

```
add_attribute(attribute: AtlasAttributeDef) -> None
```

Add `attribute` at the end, replacing one with the same name (TDM-16).

#### add\_super\_type

```
add_super_type(name: str) -> None
```

Add the super type `name` (TDM-16).

#### get\_attribute

```
get_attribute(name: str | None) -> AtlasAttributeDef | None
```

The attribute definition named `name`, compared without case, or None (TDM-16).

#### get\_option

```
get_option(name: str) -> str | None
```

The value of option `name`, or None.

#### has\_attribute

```
has_attribute(name: str | None) -> bool
```

Whether an attribute definition is named `name`, compared without case (TDM-16).

#### has\_super\_type

```
has_super_type(name: str) -> bool
```

Whether `name` is a super type, compared exactly (TDM-16).

#### remove\_attribute

```
remove_attribute(name: str | None) -> None
```

Remove the attribute definitions named `name`, compared without case (TDM-16).

#### remove\_super\_type

```
remove_super_type(name: str) -> None
```

Remove the super type `name` (TDM-16).

#### set\_option

```
set_option(name: str, value: str) -> None
```

Set option `name` to `value`.

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

### AtlasEnumDef

Bases: `AtlasBaseTypeDef`

An enum type.

**Show JSON schema:**

```
{
  "$defs": {
    "AtlasEnumElementDef": {
      "description": "One value of an enum type.",
      "properties": {
        "value": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The enum value, unique within its type.",
          "title": "Value"
        },
        "description": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "A description of the enum value.",
          "title": "Description"
        },
        "ordinal": {
          "anyOf": [
            {
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The position of the value in the enum.",
          "title": "Ordinal"
        }
      },
      "title": "AtlasEnumElementDef",
      "type": "object"
    },
    "Timestamp": {
      "format": "date-time",
      "type": "string"
    }
  },
  "description": "An enum type.",
  "properties": {
    "guid": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The server-assigned guid of the type definition.",
      "title": "Guid"
    },
    "createdBy": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The user who created the type.",
      "title": "Createdby"
    },
    "updatedBy": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The user who last updated the type.",
      "title": "Updatedby"
    },
    "createTime": {
      "anyOf": [
        {
          "$ref": "#/$defs/Timestamp"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "When the type was created, in epoch milliseconds."
    },
    "updateTime": {
      "anyOf": [
        {
          "$ref": "#/$defs/Timestamp"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "When the type was last updated, in epoch milliseconds."
    },
    "version": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The version of the type definition.",
      "title": "Version"
    },
    "name": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The unique name of the type.",
      "title": "Name"
    },
    "description": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "A description of the type.",
      "title": "Description"
    },
    "typeVersion": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The version string of the type, used by typedef patches.",
      "title": "Typeversion"
    },
    "serviceType": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The service the type belongs to; built-in types use ``atlas_core``.",
      "title": "Servicetype"
    },
    "options": {
      "anyOf": [
        {
          "additionalProperties": {
            "type": "string"
          },
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "Extension options of the type, e.g. ``applicableEntityTypes``.",
      "title": "Options"
    },
    "elementDefs": {
      "description": "The values of the enum; one element per value, the last given for a value wins.",
      "items": {
        "$ref": "#/$defs/AtlasEnumElementDef"
      },
      "title": "Elementdefs",
      "type": "array"
    },
    "defaultValue": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The value an entity gets for a missing attribute of this enum type.",
      "title": "Defaultvalue"
    }
  },
  "title": "AtlasEnumDef",
  "type": "object"
}
```

Fields:

- **`guid`** ( `str | None` , default: `None` ) –

  The server-assigned guid of the type definition.
- **`created_by`** ( `str | None` , default: `None` ) –

  The user who created the type.
- **`updated_by`** ( `str | None` , default: `None` ) –

  The user who last updated the type.
- **`create_time`** ( `Timestamp | None` , default: `None` ) –

  When the type was created, in epoch milliseconds.
- **`update_time`** ( `Timestamp | None` , default: `None` ) –

  When the type was last updated, in epoch milliseconds.
- **`version`** ( `int | None` , default: `None` ) –

  The version of the type definition.
- **`name`** ( `str | None` , default: `None` ) –

  The unique name of the type.
- **`description`** ( `str | None` , default: `None` ) –

  A description of the type.
- **`type_version`** ( `str | None` , default: `None` ) –

  The version string of the type, used by typedef patches.
- **`service_type`** ( `str | None` , default: `None` ) –

  The service the type belongs to; built-in types use `atlas_core`.
- **`options`** ( `dict[str, str] | None` , default: `None` ) –

  Extension options of the type, e.g. `applicableEntityTypes`.
- **`element_defs`** ( `list[AtlasEnumElementDef]` , default: *required* ) –

  The values of the enum; one element per value, the last given for a value wins.
- **`default_value`** ( `str | None` , default: `None` ) –

  The value an entity gets for a missing attribute of this enum type.

#### CATEGORY

```
CATEGORY: TypeCategory = TypeCategory.ENUM
```

#### category

```
category: TypeCategory
```

The kind of this type definition, fixed by its class; never read from input (TDM-04).

#### create\_time

```
create_time: Timestamp | None = None
```

When the type was created, in epoch milliseconds.

#### created\_by

```
created_by: str | None = None
```

The user who created the type.

#### default\_value

```
default_value: str | None = None
```

The value an entity gets for a missing attribute of this enum type.

#### description

```
description: str | None = None
```

A description of the type.

#### element\_defs

```
element_defs: list[AtlasEnumElementDef]
```

The values of the enum; one element per value, the last given for a value wins.

#### guid

```
guid: str | None = None
```

The server-assigned guid of the type definition.

#### model\_config

```
model_config = ConfigDict(
    alias_generator=to_camel,
    validate_by_alias=True,
    validate_by_name=True,
    validate_assignment=True,
    extra="ignore",
    coerce_numbers_to_str=True,
)
```

#### name

```
name: str | None = None
```

The unique name of the type.

#### options

```
options: dict[str, str] | None = None
```

Extension options of the type, e.g. `applicableEntityTypes`.

#### service\_type

```
service_type: str | None = None
```

The service the type belongs to; built-in types use `atlas_core`.

#### type\_version

```
type_version: str | None = None
```

The version string of the type, used by typedef patches.

#### update\_time

```
update_time: Timestamp | None = None
```

When the type was last updated, in epoch milliseconds.

#### updated\_by

```
updated_by: str | None = None
```

The user who last updated the type.

#### version

```
version: int | None = None
```

The version of the type definition.

#### add\_element

```
add_element(element: AtlasEnumElementDef) -> None
```

Add `element` at the end, replacing an element with the same value (TDM-16).

#### get\_element

```
get_element(value: str | None) -> AtlasEnumElementDef | None
```

The element with `value`, compared without case, or None (TDM-16).

#### get\_option

```
get_option(name: str) -> str | None
```

The value of option `name`, or None.

#### has\_element

```
has_element(value: str | None) -> bool
```

Whether an element has `value`, compared without case (TDM-16).

#### remove\_element

```
remove_element(value: str | None) -> None
```

Remove the elements with `value`, compared without case (TDM-16).

#### set\_option

```
set_option(name: str, value: str) -> None
```

Set option `name` to `value`.

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

### AtlasEnumElementDef

Bases: `AtlasModel`

One value of an enum type.

**Show JSON schema:**

```
{
  "description": "One value of an enum type.",
  "properties": {
    "value": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The enum value, unique within its type.",
      "title": "Value"
    },
    "description": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "A description of the enum value.",
      "title": "Description"
    },
    "ordinal": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The position of the value in the enum.",
      "title": "Ordinal"
    }
  },
  "title": "AtlasEnumElementDef",
  "type": "object"
}
```

Fields:

- **`value`** ( `str | None` , default: `None` ) –

  The enum value, unique within its type.
- **`description`** ( `str | None` , default: `None` ) –

  A description of the enum value.
- **`ordinal`** ( `int | None` , default: `None` ) –

  The position of the value in the enum.

#### description

```
description: str | None = None
```

A description of the enum value.

#### model\_config

```
model_config = ConfigDict(
    alias_generator=to_camel,
    validate_by_alias=True,
    validate_by_name=True,
    validate_assignment=True,
    extra="ignore",
    coerce_numbers_to_str=True,
)
```

#### ordinal

```
ordinal: int | None = None
```

The position of the value in the enum.

#### value

```
value: str | None = None
```

The enum value, unique within its type.

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

### AtlasRelationshipAttributeDef

Bases: `AtlasAttributeDef`

An entity attribute that a relationship type adds; read-only, derived from the relationship types.

**Show JSON schema:**

```
{
  "$defs": {
    "AtlasConstraintDef": {
      "description": "A constraint on an attribute, such as ``ownedRef`` or ``inverseRef``.",
      "properties": {
        "type": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The constraint type name, e.g. ``ownedRef``.",
          "title": "Type"
        },
        "params": {
          "anyOf": [
            {
              "additionalProperties": true,
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The constraint's parameters, e.g. ``attribute`` for a ref constraint.",
          "title": "Params"
        }
      },
      "title": "AtlasConstraintDef",
      "type": "object"
    },
    "Cardinality": {
      "description": "How many values an attribute or relationship end holds.",
      "enum": [
        "SINGLE",
        "LIST",
        "SET"
      ],
      "title": "Cardinality",
      "type": "string"
    },
    "IndexType": {
      "description": "How an attribute is indexed.",
      "enum": [
        "DEFAULT",
        "STRING"
      ],
      "title": "IndexType",
      "type": "string"
    },
    "JavaBool": {
      "type": "boolean"
    },
    "JavaInt": {
      "type": "integer"
    }
  },
  "description": "An entity attribute that a relationship type adds; read-only, derived from the relationship types.",
  "properties": {
    "name": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The attribute name, unique within its type.",
      "title": "Name"
    },
    "typeName": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The attribute's type: a primitive or built-in name, an array/map type name, or the name of a defined type.",
      "title": "Typename"
    },
    "isOptional": {
      "$ref": "#/$defs/JavaBool",
      "default": false,
      "description": "Whether an entity may omit the attribute."
    },
    "cardinality": {
      "anyOf": [
        {
          "$ref": "#/$defs/Cardinality"
        },
        {
          "type": "null"
        }
      ],
      "default": "SINGLE",
      "description": "How many values the attribute holds: SINGLE, LIST, or SET. A null reads as SINGLE."
    },
    "valuesMinCount": {
      "$ref": "#/$defs/JavaInt",
      "default": -1,
      "description": "The least number of values a LIST/SET attribute must hold; -1 means unset."
    },
    "valuesMaxCount": {
      "$ref": "#/$defs/JavaInt",
      "default": -1,
      "description": "The most number of values a LIST/SET attribute may hold; -1 means unlimited."
    },
    "isUnique": {
      "$ref": "#/$defs/JavaBool",
      "default": false,
      "description": "Whether the attribute's value is unique across the entities of its type."
    },
    "isIndexable": {
      "$ref": "#/$defs/JavaBool",
      "default": false,
      "description": "Whether the attribute is searchable."
    },
    "includeInNotification": {
      "$ref": "#/$defs/JavaBool",
      "default": false,
      "description": "Whether the attribute's value is carried in change notifications."
    },
    "defaultValue": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The value an entity gets for the attribute when it omits one.",
      "title": "Defaultvalue"
    },
    "description": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "A description of the attribute.",
      "title": "Description"
    },
    "searchWeight": {
      "$ref": "#/$defs/JavaInt",
      "default": -1,
      "description": "The attribute's weight in search scoring, 1 to 10; -1 means unset."
    },
    "indexType": {
      "anyOf": [
        {
          "$ref": "#/$defs/IndexType"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "How a string attribute is indexed: DEFAULT or STRING."
    },
    "constraints": {
      "anyOf": [
        {
          "items": {
            "$ref": "#/$defs/AtlasConstraintDef"
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The constraints on the attribute, e.g. ``ownedRef``/``inverseRef`` pairs. An empty list is written back as null.",
      "title": "Constraints"
    },
    "options": {
      "anyOf": [
        {
          "additionalProperties": {
            "type": "string"
          },
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "Extension options of the attribute, e.g. ``maxStrLength``, ``validPattern``, ``isSoftReference``.",
      "title": "Options"
    },
    "displayName": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The name shown for the attribute in UIs; the name itself when unset.",
      "title": "Displayname"
    },
    "relationshipTypeName": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The name of the relationship type that adds this attribute.",
      "title": "Relationshiptypename"
    },
    "isLegacyAttribute": {
      "$ref": "#/$defs/JavaBool",
      "default": false,
      "description": "Whether the attribute comes from a legacy relationship end definition."
    }
  },
  "title": "AtlasRelationshipAttributeDef",
  "type": "object"
}
```

Fields:

- **`name`** ( `str | None` , default: `None` ) –

  The attribute name, unique within its type.
- **`type_name`** ( `str | None` , default: `None` ) –

  The attribute's type: a primitive or built-in name, an array/map type name, or the name of a defined type.
- **`is_optional`** ( `JavaBool` , default: `False` ) –

  Whether an entity may omit the attribute.
- **`cardinality`** ( `Cardinality | None` , default: `SINGLE` ) –

  How many values the attribute holds: SINGLE, LIST, or SET. A null reads as SINGLE.
- **`values_min_count`** ( `JavaInt` , default: `COUNT_NOT_SET` ) –

  The least number of values a LIST/SET attribute must hold; -1 means unset.
- **`values_max_count`** ( `JavaInt` , default: `COUNT_NOT_SET` ) –

  The most number of values a LIST/SET attribute may hold; -1 means unlimited.
- **`is_unique`** ( `JavaBool` , default: `False` ) –

  Whether the attribute's value is unique across the entities of its type.
- **`is_indexable`** ( `JavaBool` , default: `False` ) –

  Whether the attribute is searchable.
- **`include_in_notification`** ( `JavaBool` , default: `False` ) –

  Whether the attribute's value is carried in change notifications.
- **`default_value`** ( `str | None` , default: `None` ) –

  The value an entity gets for the attribute when it omits one.
- **`description`** ( `str | None` , default: `None` ) –

  A description of the attribute.
- **`search_weight`** ( `JavaInt` , default: `DEFAULT_SEARCH_WEIGHT` ) –

  The attribute's weight in search scoring, 1 to 10; -1 means unset.
- **`index_type`** ( `IndexType | None` , default: `None` ) –

  How a string attribute is indexed: DEFAULT or STRING.
- **`constraints`** ( `list[AtlasConstraintDef] | None` , default: `None` ) –

  The constraints on the attribute, e.g. `ownedRef`/`inverseRef` pairs. An empty list is written back as null.
- **`options`** ( `dict[str, str] | None` , default: `None` ) –

  Extension options of the attribute, e.g. `maxStrLength`, `validPattern`, `isSoftReference`.
- **`display_name`** ( `str | None` , default: `None` ) –

  The name shown for the attribute in UIs; the name itself when unset.
- **`relationship_type_name`** ( `str | None` , default: `None` ) –

  The name of the relationship type that adds this attribute.
- **`is_legacy_attribute`** ( `JavaBool` , default: `False` ) –

  Whether the attribute comes from a legacy relationship end definition.

#### cardinality

```
cardinality: Cardinality | None = Cardinality.SINGLE
```

How many values the attribute holds: SINGLE, LIST, or SET. A null reads as SINGLE.

#### constraints

```
constraints: list[AtlasConstraintDef] | None = None
```

The constraints on the attribute, e.g. `ownedRef`/`inverseRef` pairs. An empty list is written back as null.

#### default\_value

```
default_value: str | None = None
```

The value an entity gets for the attribute when it omits one.

#### description

```
description: str | None = None
```

A description of the attribute.

#### display\_name

```
display_name: str | None = None
```

The name shown for the attribute in UIs; the name itself when unset.

#### include\_in\_notification

```
include_in_notification: JavaBool = False
```

Whether the attribute's value is carried in change notifications.

#### index\_type

```
index_type: IndexType | None = None
```

How a string attribute is indexed: DEFAULT or STRING.

#### is\_indexable

```
is_indexable: JavaBool = False
```

Whether the attribute is searchable.

#### is\_legacy\_attribute

```
is_legacy_attribute: JavaBool = False
```

Whether the attribute comes from a legacy relationship end definition.

#### is\_optional

```
is_optional: JavaBool = False
```

Whether an entity may omit the attribute.

#### is\_unique

```
is_unique: JavaBool = False
```

Whether the attribute's value is unique across the entities of its type.

#### model\_config

```
model_config = ConfigDict(
    alias_generator=to_camel,
    validate_by_alias=True,
    validate_by_name=True,
    validate_assignment=True,
    extra="ignore",
    coerce_numbers_to_str=True,
)
```

#### name

```
name: str | None = None
```

The attribute name, unique within its type.

#### options

```
options: dict[str, str] | None = None
```

Extension options of the attribute, e.g. `maxStrLength`, `validPattern`, `isSoftReference`.

#### relationship\_type\_name

```
relationship_type_name: str | None = None
```

The name of the relationship type that adds this attribute.

#### search\_weight

```
search_weight: JavaInt = DEFAULT_SEARCH_WEIGHT
```

The attribute's weight in search scoring, 1 to 10; -1 means unset.

#### type\_name

```
type_name: str | None = None
```

The attribute's type: a primitive or built-in name, an array/map type name, or the name of a defined type.

#### values\_max\_count

```
values_max_count: JavaInt = COUNT_NOT_SET
```

The most number of values a LIST/SET attribute may hold; -1 means unlimited.

#### values\_min\_count

```
values_min_count: JavaInt = COUNT_NOT_SET
```

The least number of values a LIST/SET attribute must hold; -1 means unset.

#### add\_constraint

```
add_constraint(constraint: AtlasConstraintDef) -> None
```

Append a constraint.

#### get\_option

```
get_option(name: str) -> str | None
```

The value of option `name`, or None.

#### is\_append\_on\_partial\_update

```
is_append_on_partial_update() -> bool
```

Whether the `isAppendOnPartialUpdate` option is true.

#### is\_soft\_referenced

```
is_soft_referenced() -> bool
```

Whether the `isSoftReference` option is true.

#### set\_option

```
set_option(name: str, value: str) -> None
```

Set option `name` to `value`.

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

### AtlasRelationshipDef

Bases: `AtlasStructDef`

A relationship type between two entity types.

**Show JSON schema:**

```
{
  "$defs": {
    "AtlasAttributeDef": {
      "description": "An attribute of a struct, classification, entity, relationship or business metadata type.\n\nA null cardinality, an explicit null boolean, and an empty constraint list are\nnormalised on read, as the Java setters do.",
      "properties": {
        "name": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The attribute name, unique within its type.",
          "title": "Name"
        },
        "typeName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The attribute's type: a primitive or built-in name, an array/map type name, or the name of a defined type.",
          "title": "Typename"
        },
        "isOptional": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether an entity may omit the attribute."
        },
        "cardinality": {
          "anyOf": [
            {
              "$ref": "#/$defs/Cardinality"
            },
            {
              "type": "null"
            }
          ],
          "default": "SINGLE",
          "description": "How many values the attribute holds: SINGLE, LIST, or SET. A null reads as SINGLE."
        },
        "valuesMinCount": {
          "$ref": "#/$defs/JavaInt",
          "default": -1,
          "description": "The least number of values a LIST/SET attribute must hold; -1 means unset."
        },
        "valuesMaxCount": {
          "$ref": "#/$defs/JavaInt",
          "default": -1,
          "description": "The most number of values a LIST/SET attribute may hold; -1 means unlimited."
        },
        "isUnique": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether the attribute's value is unique across the entities of its type."
        },
        "isIndexable": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether the attribute is searchable."
        },
        "includeInNotification": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether the attribute's value is carried in change notifications."
        },
        "defaultValue": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The value an entity gets for the attribute when it omits one.",
          "title": "Defaultvalue"
        },
        "description": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "A description of the attribute.",
          "title": "Description"
        },
        "searchWeight": {
          "$ref": "#/$defs/JavaInt",
          "default": -1,
          "description": "The attribute's weight in search scoring, 1 to 10; -1 means unset."
        },
        "indexType": {
          "anyOf": [
            {
              "$ref": "#/$defs/IndexType"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "How a string attribute is indexed: DEFAULT or STRING."
        },
        "constraints": {
          "anyOf": [
            {
              "items": {
                "$ref": "#/$defs/AtlasConstraintDef"
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The constraints on the attribute, e.g. ``ownedRef``/``inverseRef`` pairs. An empty list is written back as null.",
          "title": "Constraints"
        },
        "options": {
          "anyOf": [
            {
              "additionalProperties": {
                "type": "string"
              },
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "Extension options of the attribute, e.g. ``maxStrLength``, ``validPattern``, ``isSoftReference``.",
          "title": "Options"
        },
        "displayName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The name shown for the attribute in UIs; the name itself when unset.",
          "title": "Displayname"
        }
      },
      "title": "AtlasAttributeDef",
      "type": "object"
    },
    "AtlasConstraintDef": {
      "description": "A constraint on an attribute, such as ``ownedRef`` or ``inverseRef``.",
      "properties": {
        "type": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The constraint type name, e.g. ``ownedRef``.",
          "title": "Type"
        },
        "params": {
          "anyOf": [
            {
              "additionalProperties": true,
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The constraint's parameters, e.g. ``attribute`` for a ref constraint.",
          "title": "Params"
        }
      },
      "title": "AtlasConstraintDef",
      "type": "object"
    },
    "AtlasRelationshipEndDef": {
      "description": "One end of a relationship type: the entity type there and the attribute it gets.",
      "properties": {
        "type": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The name of the entity type at this end of the relationship.",
          "title": "Type"
        },
        "name": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The name of the attribute this end adds to the entity type.",
          "title": "Name"
        },
        "isContainer": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether the entity at this end owns the entities at the other end."
        },
        "cardinality": {
          "anyOf": [
            {
              "$ref": "#/$defs/Cardinality"
            },
            {
              "type": "null"
            }
          ],
          "default": "SINGLE",
          "description": "How many entities sit at this end: SINGLE, LIST, or SET."
        },
        "isLegacyAttribute": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether the attribute this end defines already exists on the entity type."
        },
        "description": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "A description of this end of the relationship.",
          "title": "Description"
        },
        "constraints": {
          "anyOf": [
            {
              "items": {
                "$ref": "#/$defs/AtlasConstraintDef"
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "Constraints on the attribute this end adds, in the shape an attribute definition uses. A ``mutuallyExclusive`` constraint names the parent group this end belongs to (PME-01, DV-183).",
          "title": "Constraints"
        }
      },
      "title": "AtlasRelationshipEndDef",
      "type": "object"
    },
    "AttributeDefs": {
      "items": {
        "$ref": "#/$defs/AtlasAttributeDef"
      },
      "type": "array"
    },
    "Cardinality": {
      "description": "How many values an attribute or relationship end holds.",
      "enum": [
        "SINGLE",
        "LIST",
        "SET"
      ],
      "title": "Cardinality",
      "type": "string"
    },
    "IndexType": {
      "description": "How an attribute is indexed.",
      "enum": [
        "DEFAULT",
        "STRING"
      ],
      "title": "IndexType",
      "type": "string"
    },
    "JavaBool": {
      "type": "boolean"
    },
    "JavaInt": {
      "type": "integer"
    },
    "PropagateTags": {
      "description": "The direction in which classifications propagate over a relationship.",
      "enum": [
        "NONE",
        "ONE_TO_TWO",
        "TWO_TO_ONE",
        "BOTH"
      ],
      "title": "PropagateTags",
      "type": "string"
    },
    "RelationshipCategory": {
      "description": "How the two ends of a relationship depend on each other.",
      "enum": [
        "ASSOCIATION",
        "AGGREGATION",
        "COMPOSITION"
      ],
      "title": "RelationshipCategory",
      "type": "string"
    },
    "Timestamp": {
      "format": "date-time",
      "type": "string"
    }
  },
  "description": "A relationship type between two entity types.",
  "properties": {
    "guid": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The server-assigned guid of the type definition.",
      "title": "Guid"
    },
    "createdBy": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The user who created the type.",
      "title": "Createdby"
    },
    "updatedBy": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The user who last updated the type.",
      "title": "Updatedby"
    },
    "createTime": {
      "anyOf": [
        {
          "$ref": "#/$defs/Timestamp"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "When the type was created, in epoch milliseconds."
    },
    "updateTime": {
      "anyOf": [
        {
          "$ref": "#/$defs/Timestamp"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "When the type was last updated, in epoch milliseconds."
    },
    "version": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The version of the type definition.",
      "title": "Version"
    },
    "name": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The unique name of the type.",
      "title": "Name"
    },
    "description": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "A description of the type.",
      "title": "Description"
    },
    "typeVersion": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The version string of the type, used by typedef patches.",
      "title": "Typeversion"
    },
    "serviceType": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The service the type belongs to; built-in types use ``atlas_core``.",
      "title": "Servicetype"
    },
    "options": {
      "anyOf": [
        {
          "additionalProperties": {
            "type": "string"
          },
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "Extension options of the type, e.g. ``applicableEntityTypes``.",
      "title": "Options"
    },
    "attributeDefs": {
      "$ref": "#/$defs/AttributeDefs",
      "description": "The attributes of the type; one definition per name, the last given for a name wins."
    },
    "relationshipCategory": {
      "anyOf": [
        {
          "$ref": "#/$defs/RelationshipCategory"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "How the two ends depend on each other: ASSOCIATION, AGGREGATION, or COMPOSITION."
    },
    "relationshipLabel": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The label of the relationship; the type name when unset.",
      "title": "Relationshiplabel"
    },
    "propagateTags": {
      "anyOf": [
        {
          "$ref": "#/$defs/PropagateTags"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The direction in which classifications propagate over the relationship."
    },
    "endDef1": {
      "anyOf": [
        {
          "$ref": "#/$defs/AtlasRelationshipEndDef"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The first end of the relationship."
    },
    "endDef2": {
      "anyOf": [
        {
          "$ref": "#/$defs/AtlasRelationshipEndDef"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The second end of the relationship."
    }
  },
  "title": "AtlasRelationshipDef",
  "type": "object"
}
```

Fields:

- **`guid`** ( `str | None` , default: `None` ) –

  The server-assigned guid of the type definition.
- **`created_by`** ( `str | None` , default: `None` ) –

  The user who created the type.
- **`updated_by`** ( `str | None` , default: `None` ) –

  The user who last updated the type.
- **`create_time`** ( `Timestamp | None` , default: `None` ) –

  When the type was created, in epoch milliseconds.
- **`update_time`** ( `Timestamp | None` , default: `None` ) –

  When the type was last updated, in epoch milliseconds.
- **`version`** ( `int | None` , default: `None` ) –

  The version of the type definition.
- **`name`** ( `str | None` , default: `None` ) –

  The unique name of the type.
- **`description`** ( `str | None` , default: `None` ) –

  A description of the type.
- **`type_version`** ( `str | None` , default: `None` ) –

  The version string of the type, used by typedef patches.
- **`service_type`** ( `str | None` , default: `None` ) –

  The service the type belongs to; built-in types use `atlas_core`.
- **`options`** ( `dict[str, str] | None` , default: `None` ) –

  Extension options of the type, e.g. `applicableEntityTypes`.
- **`attribute_defs`** ( `AttributeDefs` , default: *required* ) –

  The attributes of the type; one definition per name, the last given for a name wins.
- **`relationship_category`** ( `RelationshipCategory | None` , default: `None` ) –

  How the two ends depend on each other: ASSOCIATION, AGGREGATION, or COMPOSITION.
- **`relationship_label`** ( `str | None` , default: `None` ) –

  The label of the relationship; the type name when unset.
- **`propagate_tags`** ( `PropagateTags | None` , default: `None` ) –

  The direction in which classifications propagate over the relationship.
- **`end_def1`** ( `AtlasRelationshipEndDef | None` , default: `None` ) –

  The first end of the relationship.
- **`end_def2`** ( `AtlasRelationshipEndDef | None` , default: `None` ) –

  The second end of the relationship.

#### CATEGORY

```
CATEGORY: TypeCategory = TypeCategory.RELATIONSHIP
```

#### attribute\_defs

```
attribute_defs: AttributeDefs
```

The attributes of the type; one definition per name, the last given for a name wins.

#### category

```
category: TypeCategory
```

The kind of this type definition, fixed by its class; never read from input (TDM-04).

#### create\_time

```
create_time: Timestamp | None = None
```

When the type was created, in epoch milliseconds.

#### created\_by

```
created_by: str | None = None
```

The user who created the type.

#### description

```
description: str | None = None
```

A description of the type.

#### end\_def1

```
end_def1: AtlasRelationshipEndDef | None = None
```

The first end of the relationship.

#### end\_def2

```
end_def2: AtlasRelationshipEndDef | None = None
```

The second end of the relationship.

#### guid

```
guid: str | None = None
```

The server-assigned guid of the type definition.

#### model\_config

```
model_config = ConfigDict(
    alias_generator=to_camel,
    validate_by_alias=True,
    validate_by_name=True,
    validate_assignment=True,
    extra="ignore",
    coerce_numbers_to_str=True,
)
```

#### name

```
name: str | None = None
```

The unique name of the type.

#### options

```
options: dict[str, str] | None = None
```

Extension options of the type, e.g. `applicableEntityTypes`.

#### propagate\_tags

```
propagate_tags: PropagateTags | None = None
```

The direction in which classifications propagate over the relationship.

#### relationship\_category

```
relationship_category: RelationshipCategory | None = None
```

How the two ends depend on each other: ASSOCIATION, AGGREGATION, or COMPOSITION.

#### relationship\_label

```
relationship_label: str | None = None
```

The label of the relationship; the type name when unset.

#### service\_type

```
service_type: str | None = None
```

The service the type belongs to; built-in types use `atlas_core`.

#### type\_version

```
type_version: str | None = None
```

The version string of the type, used by typedef patches.

#### update\_time

```
update_time: Timestamp | None = None
```

When the type was last updated, in epoch milliseconds.

#### updated\_by

```
updated_by: str | None = None
```

The user who last updated the type.

#### version

```
version: int | None = None
```

The version of the type definition.

#### add\_attribute

```
add_attribute(attribute: AtlasAttributeDef) -> None
```

Add `attribute` at the end, replacing one with the same name (TDM-16).

#### get\_attribute

```
get_attribute(name: str | None) -> AtlasAttributeDef | None
```

The attribute definition named `name`, compared without case, or None (TDM-16).

#### get\_option

```
get_option(name: str) -> str | None
```

The value of option `name`, or None.

#### has\_attribute

```
has_attribute(name: str | None) -> bool
```

Whether an attribute definition is named `name`, compared without case (TDM-16).

#### remove\_attribute

```
remove_attribute(name: str | None) -> None
```

Remove the attribute definitions named `name`, compared without case (TDM-16).

#### set\_option

```
set_option(name: str, value: str) -> None
```

Set option `name` to `value`.

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

### AtlasRelationshipEndDef

Bases: `AtlasModel`

One end of a relationship type: the entity type there and the attribute it gets.

**Show JSON schema:**

```
{
  "$defs": {
    "AtlasConstraintDef": {
      "description": "A constraint on an attribute, such as ``ownedRef`` or ``inverseRef``.",
      "properties": {
        "type": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The constraint type name, e.g. ``ownedRef``.",
          "title": "Type"
        },
        "params": {
          "anyOf": [
            {
              "additionalProperties": true,
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The constraint's parameters, e.g. ``attribute`` for a ref constraint.",
          "title": "Params"
        }
      },
      "title": "AtlasConstraintDef",
      "type": "object"
    },
    "Cardinality": {
      "description": "How many values an attribute or relationship end holds.",
      "enum": [
        "SINGLE",
        "LIST",
        "SET"
      ],
      "title": "Cardinality",
      "type": "string"
    },
    "JavaBool": {
      "type": "boolean"
    }
  },
  "description": "One end of a relationship type: the entity type there and the attribute it gets.",
  "properties": {
    "type": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The name of the entity type at this end of the relationship.",
      "title": "Type"
    },
    "name": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The name of the attribute this end adds to the entity type.",
      "title": "Name"
    },
    "isContainer": {
      "$ref": "#/$defs/JavaBool",
      "default": false,
      "description": "Whether the entity at this end owns the entities at the other end."
    },
    "cardinality": {
      "anyOf": [
        {
          "$ref": "#/$defs/Cardinality"
        },
        {
          "type": "null"
        }
      ],
      "default": "SINGLE",
      "description": "How many entities sit at this end: SINGLE, LIST, or SET."
    },
    "isLegacyAttribute": {
      "$ref": "#/$defs/JavaBool",
      "default": false,
      "description": "Whether the attribute this end defines already exists on the entity type."
    },
    "description": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "A description of this end of the relationship.",
      "title": "Description"
    },
    "constraints": {
      "anyOf": [
        {
          "items": {
            "$ref": "#/$defs/AtlasConstraintDef"
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "Constraints on the attribute this end adds, in the shape an attribute definition uses. A ``mutuallyExclusive`` constraint names the parent group this end belongs to (PME-01, DV-183).",
      "title": "Constraints"
    }
  },
  "title": "AtlasRelationshipEndDef",
  "type": "object"
}
```

Fields:

- **`type`** ( `str | None` , default: `None` ) –

  The name of the entity type at this end of the relationship.
- **`name`** ( `str | None` , default: `None` ) –

  The name of the attribute this end adds to the entity type.
- **`is_container`** ( `JavaBool` , default: `False` ) –

  Whether the entity at this end owns the entities at the other end.
- **`cardinality`** ( `Cardinality | None` , default: `SINGLE` ) –

  How many entities sit at this end: SINGLE, LIST, or SET.
- **`is_legacy_attribute`** ( `JavaBool` , default: `False` ) –

  Whether the attribute this end defines already exists on the entity type.
- **`description`** ( `str | None` , default: `None` ) –

  A description of this end of the relationship.
- **`constraints`** ( `list[AtlasConstraintDef] | None` , default: `None` ) –

  Constraints on the attribute this end adds, in the shape an attribute definition uses. A `mutuallyExclusive` constraint names the parent group this end belongs to (PME-01, DV-183).

#### cardinality

```
cardinality: Cardinality | None = Cardinality.SINGLE
```

How many entities sit at this end: SINGLE, LIST, or SET.

#### constraints

```
constraints: list[AtlasConstraintDef] | None = None
```

Constraints on the attribute this end adds, in the shape an attribute definition uses. A `mutuallyExclusive` constraint names the parent group this end belongs to (PME-01, DV-183).

#### description

```
description: str | None = None
```

A description of this end of the relationship.

#### is\_container

```
is_container: JavaBool = False
```

Whether the entity at this end owns the entities at the other end.

#### is\_legacy\_attribute

```
is_legacy_attribute: JavaBool = False
```

Whether the attribute this end defines already exists on the entity type.

#### model\_config

```
model_config = ConfigDict(
    alias_generator=to_camel,
    validate_by_alias=True,
    validate_by_name=True,
    validate_assignment=True,
    extra="ignore",
    coerce_numbers_to_str=True,
)
```

#### name

```
name: str | None = None
```

The name of the attribute this end adds to the entity type.

#### type

```
type: str | None = None
```

The name of the entity type at this end of the relationship.

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

### AtlasStructDef

Bases: `AtlasBaseTypeDef`

A struct type, and the base of the types that have attributes.

**Show JSON schema:**

```
{
  "$defs": {
    "AtlasAttributeDef": {
      "description": "An attribute of a struct, classification, entity, relationship or business metadata type.\n\nA null cardinality, an explicit null boolean, and an empty constraint list are\nnormalised on read, as the Java setters do.",
      "properties": {
        "name": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The attribute name, unique within its type.",
          "title": "Name"
        },
        "typeName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The attribute's type: a primitive or built-in name, an array/map type name, or the name of a defined type.",
          "title": "Typename"
        },
        "isOptional": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether an entity may omit the attribute."
        },
        "cardinality": {
          "anyOf": [
            {
              "$ref": "#/$defs/Cardinality"
            },
            {
              "type": "null"
            }
          ],
          "default": "SINGLE",
          "description": "How many values the attribute holds: SINGLE, LIST, or SET. A null reads as SINGLE."
        },
        "valuesMinCount": {
          "$ref": "#/$defs/JavaInt",
          "default": -1,
          "description": "The least number of values a LIST/SET attribute must hold; -1 means unset."
        },
        "valuesMaxCount": {
          "$ref": "#/$defs/JavaInt",
          "default": -1,
          "description": "The most number of values a LIST/SET attribute may hold; -1 means unlimited."
        },
        "isUnique": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether the attribute's value is unique across the entities of its type."
        },
        "isIndexable": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether the attribute is searchable."
        },
        "includeInNotification": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether the attribute's value is carried in change notifications."
        },
        "defaultValue": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The value an entity gets for the attribute when it omits one.",
          "title": "Defaultvalue"
        },
        "description": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "A description of the attribute.",
          "title": "Description"
        },
        "searchWeight": {
          "$ref": "#/$defs/JavaInt",
          "default": -1,
          "description": "The attribute's weight in search scoring, 1 to 10; -1 means unset."
        },
        "indexType": {
          "anyOf": [
            {
              "$ref": "#/$defs/IndexType"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "How a string attribute is indexed: DEFAULT or STRING."
        },
        "constraints": {
          "anyOf": [
            {
              "items": {
                "$ref": "#/$defs/AtlasConstraintDef"
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The constraints on the attribute, e.g. ``ownedRef``/``inverseRef`` pairs. An empty list is written back as null.",
          "title": "Constraints"
        },
        "options": {
          "anyOf": [
            {
              "additionalProperties": {
                "type": "string"
              },
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "Extension options of the attribute, e.g. ``maxStrLength``, ``validPattern``, ``isSoftReference``.",
          "title": "Options"
        },
        "displayName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The name shown for the attribute in UIs; the name itself when unset.",
          "title": "Displayname"
        }
      },
      "title": "AtlasAttributeDef",
      "type": "object"
    },
    "AtlasConstraintDef": {
      "description": "A constraint on an attribute, such as ``ownedRef`` or ``inverseRef``.",
      "properties": {
        "type": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The constraint type name, e.g. ``ownedRef``.",
          "title": "Type"
        },
        "params": {
          "anyOf": [
            {
              "additionalProperties": true,
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The constraint's parameters, e.g. ``attribute`` for a ref constraint.",
          "title": "Params"
        }
      },
      "title": "AtlasConstraintDef",
      "type": "object"
    },
    "AttributeDefs": {
      "items": {
        "$ref": "#/$defs/AtlasAttributeDef"
      },
      "type": "array"
    },
    "Cardinality": {
      "description": "How many values an attribute or relationship end holds.",
      "enum": [
        "SINGLE",
        "LIST",
        "SET"
      ],
      "title": "Cardinality",
      "type": "string"
    },
    "IndexType": {
      "description": "How an attribute is indexed.",
      "enum": [
        "DEFAULT",
        "STRING"
      ],
      "title": "IndexType",
      "type": "string"
    },
    "JavaBool": {
      "type": "boolean"
    },
    "JavaInt": {
      "type": "integer"
    },
    "Timestamp": {
      "format": "date-time",
      "type": "string"
    }
  },
  "description": "A struct type, and the base of the types that have attributes.",
  "properties": {
    "guid": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The server-assigned guid of the type definition.",
      "title": "Guid"
    },
    "createdBy": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The user who created the type.",
      "title": "Createdby"
    },
    "updatedBy": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The user who last updated the type.",
      "title": "Updatedby"
    },
    "createTime": {
      "anyOf": [
        {
          "$ref": "#/$defs/Timestamp"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "When the type was created, in epoch milliseconds."
    },
    "updateTime": {
      "anyOf": [
        {
          "$ref": "#/$defs/Timestamp"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "When the type was last updated, in epoch milliseconds."
    },
    "version": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The version of the type definition.",
      "title": "Version"
    },
    "name": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The unique name of the type.",
      "title": "Name"
    },
    "description": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "A description of the type.",
      "title": "Description"
    },
    "typeVersion": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The version string of the type, used by typedef patches.",
      "title": "Typeversion"
    },
    "serviceType": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The service the type belongs to; built-in types use ``atlas_core``.",
      "title": "Servicetype"
    },
    "options": {
      "anyOf": [
        {
          "additionalProperties": {
            "type": "string"
          },
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "Extension options of the type, e.g. ``applicableEntityTypes``.",
      "title": "Options"
    },
    "attributeDefs": {
      "$ref": "#/$defs/AttributeDefs",
      "description": "The attributes of the type; one definition per name, the last given for a name wins."
    }
  },
  "title": "AtlasStructDef",
  "type": "object"
}
```

Fields:

- **`guid`** ( `str | None` , default: `None` ) –

  The server-assigned guid of the type definition.
- **`created_by`** ( `str | None` , default: `None` ) –

  The user who created the type.
- **`updated_by`** ( `str | None` , default: `None` ) –

  The user who last updated the type.
- **`create_time`** ( `Timestamp | None` , default: `None` ) –

  When the type was created, in epoch milliseconds.
- **`update_time`** ( `Timestamp | None` , default: `None` ) –

  When the type was last updated, in epoch milliseconds.
- **`version`** ( `int | None` , default: `None` ) –

  The version of the type definition.
- **`name`** ( `str | None` , default: `None` ) –

  The unique name of the type.
- **`description`** ( `str | None` , default: `None` ) –

  A description of the type.
- **`type_version`** ( `str | None` , default: `None` ) –

  The version string of the type, used by typedef patches.
- **`service_type`** ( `str | None` , default: `None` ) –

  The service the type belongs to; built-in types use `atlas_core`.
- **`options`** ( `dict[str, str] | None` , default: `None` ) –

  Extension options of the type, e.g. `applicableEntityTypes`.
- **`attribute_defs`** ( `AttributeDefs` , default: *required* ) –

  The attributes of the type; one definition per name, the last given for a name wins.

#### CATEGORY

```
CATEGORY: TypeCategory = TypeCategory.STRUCT
```

#### attribute\_defs

```
attribute_defs: AttributeDefs
```

The attributes of the type; one definition per name, the last given for a name wins.

#### category

```
category: TypeCategory
```

The kind of this type definition, fixed by its class; never read from input (TDM-04).

#### create\_time

```
create_time: Timestamp | None = None
```

When the type was created, in epoch milliseconds.

#### created\_by

```
created_by: str | None = None
```

The user who created the type.

#### description

```
description: str | None = None
```

A description of the type.

#### guid

```
guid: str | None = None
```

The server-assigned guid of the type definition.

#### model\_config

```
model_config = ConfigDict(
    alias_generator=to_camel,
    validate_by_alias=True,
    validate_by_name=True,
    validate_assignment=True,
    extra="ignore",
    coerce_numbers_to_str=True,
)
```

#### name

```
name: str | None = None
```

The unique name of the type.

#### options

```
options: dict[str, str] | None = None
```

Extension options of the type, e.g. `applicableEntityTypes`.

#### service\_type

```
service_type: str | None = None
```

The service the type belongs to; built-in types use `atlas_core`.

#### type\_version

```
type_version: str | None = None
```

The version string of the type, used by typedef patches.

#### update\_time

```
update_time: Timestamp | None = None
```

When the type was last updated, in epoch milliseconds.

#### updated\_by

```
updated_by: str | None = None
```

The user who last updated the type.

#### version

```
version: int | None = None
```

The version of the type definition.

#### add\_attribute

```
add_attribute(attribute: AtlasAttributeDef) -> None
```

Add `attribute` at the end, replacing one with the same name (TDM-16).

#### get\_attribute

```
get_attribute(name: str | None) -> AtlasAttributeDef | None
```

The attribute definition named `name`, compared without case, or None (TDM-16).

#### get\_option

```
get_option(name: str) -> str | None
```

The value of option `name`, or None.

#### has\_attribute

```
has_attribute(name: str | None) -> bool
```

Whether an attribute definition is named `name`, compared without case (TDM-16).

#### remove\_attribute

```
remove_attribute(name: str | None) -> None
```

Remove the attribute definitions named `name`, compared without case (TDM-16).

#### set\_option

```
set_option(name: str, value: str) -> None
```

Set option `name` to `value`.

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

### AtlasTypeDefHeader

Bases: `AtlasModel`

The identity of a type definition, as `/v2/types/typedefs/headers` lists it.

**Show JSON schema:**

```
{
  "$defs": {
    "TypeCategory": {
      "description": "The kinds of Atlas types (``org.apache.atlas.model.TypeCategory``).",
      "enum": [
        "PRIMITIVE",
        "OBJECT_ID_TYPE",
        "ENUM",
        "STRUCT",
        "CLASSIFICATION",
        "ENTITY",
        "ARRAY",
        "MAP",
        "RELATIONSHIP",
        "BUSINESS_METADATA"
      ],
      "title": "TypeCategory",
      "type": "string"
    }
  },
  "description": "The identity of a type definition, as ``/v2/types/typedefs/headers`` lists it.",
  "properties": {
    "guid": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The guid of the type definition.",
      "title": "Guid"
    },
    "name": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The name of the type.",
      "title": "Name"
    },
    "serviceType": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The service the type belongs to.",
      "title": "Servicetype"
    },
    "category": {
      "anyOf": [
        {
          "$ref": "#/$defs/TypeCategory"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The kind of the type."
    }
  },
  "title": "AtlasTypeDefHeader",
  "type": "object"
}
```

Fields:

- **`guid`** ( `str | None` , default: `None` ) –

  The guid of the type definition.
- **`name`** ( `str | None` , default: `None` ) –

  The name of the type.
- **`service_type`** ( `str | None` , default: `None` ) –

  The service the type belongs to.
- **`category`** ( `TypeCategory | None` , default: `None` ) –

  The kind of the type.

#### category

```
category: TypeCategory | None = None
```

The kind of the type.

#### guid

```
guid: str | None = None
```

The guid of the type definition.

#### model\_config

```
model_config = ConfigDict(
    alias_generator=to_camel,
    validate_by_alias=True,
    validate_by_name=True,
    validate_assignment=True,
    extra="ignore",
    coerce_numbers_to_str=True,
)
```

#### name

```
name: str | None = None
```

The name of the type.

#### service\_type

```
service_type: str | None = None
```

The service the type belongs to.

#### of

```
of(typedef: AtlasBaseTypeDef) -> Self
```

The header of `typedef` (TDM-18).

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

### AtlasTypesDef

Bases: `AtlasModel`

Type definitions of every kind: the body of `/v2/types/typedefs`.

**Show JSON schema:**

```
{
  "$defs": {
    "AtlasAttributeDef": {
      "description": "An attribute of a struct, classification, entity, relationship or business metadata type.\n\nA null cardinality, an explicit null boolean, and an empty constraint list are\nnormalised on read, as the Java setters do.",
      "properties": {
        "name": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The attribute name, unique within its type.",
          "title": "Name"
        },
        "typeName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The attribute's type: a primitive or built-in name, an array/map type name, or the name of a defined type.",
          "title": "Typename"
        },
        "isOptional": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether an entity may omit the attribute."
        },
        "cardinality": {
          "anyOf": [
            {
              "$ref": "#/$defs/Cardinality"
            },
            {
              "type": "null"
            }
          ],
          "default": "SINGLE",
          "description": "How many values the attribute holds: SINGLE, LIST, or SET. A null reads as SINGLE."
        },
        "valuesMinCount": {
          "$ref": "#/$defs/JavaInt",
          "default": -1,
          "description": "The least number of values a LIST/SET attribute must hold; -1 means unset."
        },
        "valuesMaxCount": {
          "$ref": "#/$defs/JavaInt",
          "default": -1,
          "description": "The most number of values a LIST/SET attribute may hold; -1 means unlimited."
        },
        "isUnique": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether the attribute's value is unique across the entities of its type."
        },
        "isIndexable": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether the attribute is searchable."
        },
        "includeInNotification": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether the attribute's value is carried in change notifications."
        },
        "defaultValue": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The value an entity gets for the attribute when it omits one.",
          "title": "Defaultvalue"
        },
        "description": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "A description of the attribute.",
          "title": "Description"
        },
        "searchWeight": {
          "$ref": "#/$defs/JavaInt",
          "default": -1,
          "description": "The attribute's weight in search scoring, 1 to 10; -1 means unset."
        },
        "indexType": {
          "anyOf": [
            {
              "$ref": "#/$defs/IndexType"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "How a string attribute is indexed: DEFAULT or STRING."
        },
        "constraints": {
          "anyOf": [
            {
              "items": {
                "$ref": "#/$defs/AtlasConstraintDef"
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The constraints on the attribute, e.g. ``ownedRef``/``inverseRef`` pairs. An empty list is written back as null.",
          "title": "Constraints"
        },
        "options": {
          "anyOf": [
            {
              "additionalProperties": {
                "type": "string"
              },
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "Extension options of the attribute, e.g. ``maxStrLength``, ``validPattern``, ``isSoftReference``.",
          "title": "Options"
        },
        "displayName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The name shown for the attribute in UIs; the name itself when unset.",
          "title": "Displayname"
        }
      },
      "title": "AtlasAttributeDef",
      "type": "object"
    },
    "AtlasBusinessMetadataDef": {
      "description": "A business metadata type: attributes that apply to the entity types its options name.",
      "properties": {
        "guid": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The server-assigned guid of the type definition.",
          "title": "Guid"
        },
        "createdBy": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The user who created the type.",
          "title": "Createdby"
        },
        "updatedBy": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The user who last updated the type.",
          "title": "Updatedby"
        },
        "createTime": {
          "anyOf": [
            {
              "$ref": "#/$defs/Timestamp"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "When the type was created, in epoch milliseconds."
        },
        "updateTime": {
          "anyOf": [
            {
              "$ref": "#/$defs/Timestamp"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "When the type was last updated, in epoch milliseconds."
        },
        "version": {
          "anyOf": [
            {
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The version of the type definition.",
          "title": "Version"
        },
        "name": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The unique name of the type.",
          "title": "Name"
        },
        "description": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "A description of the type.",
          "title": "Description"
        },
        "typeVersion": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The version string of the type, used by typedef patches.",
          "title": "Typeversion"
        },
        "serviceType": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The service the type belongs to; built-in types use ``atlas_core``.",
          "title": "Servicetype"
        },
        "options": {
          "anyOf": [
            {
              "additionalProperties": {
                "type": "string"
              },
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "Extension options of the type, e.g. ``applicableEntityTypes``.",
          "title": "Options"
        },
        "attributeDefs": {
          "$ref": "#/$defs/AttributeDefs",
          "description": "The attributes of the type; one definition per name, the last given for a name wins."
        }
      },
      "title": "AtlasBusinessMetadataDef",
      "type": "object"
    },
    "AtlasClassificationDef": {
      "description": "A classification type: attributes, super types and the entity types it may be applied to.",
      "properties": {
        "guid": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The server-assigned guid of the type definition.",
          "title": "Guid"
        },
        "createdBy": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The user who created the type.",
          "title": "Createdby"
        },
        "updatedBy": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The user who last updated the type.",
          "title": "Updatedby"
        },
        "createTime": {
          "anyOf": [
            {
              "$ref": "#/$defs/Timestamp"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "When the type was created, in epoch milliseconds."
        },
        "updateTime": {
          "anyOf": [
            {
              "$ref": "#/$defs/Timestamp"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "When the type was last updated, in epoch milliseconds."
        },
        "version": {
          "anyOf": [
            {
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The version of the type definition.",
          "title": "Version"
        },
        "name": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The unique name of the type.",
          "title": "Name"
        },
        "description": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "A description of the type.",
          "title": "Description"
        },
        "typeVersion": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The version string of the type, used by typedef patches.",
          "title": "Typeversion"
        },
        "serviceType": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The service the type belongs to; built-in types use ``atlas_core``.",
          "title": "Servicetype"
        },
        "options": {
          "anyOf": [
            {
              "additionalProperties": {
                "type": "string"
              },
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "Extension options of the type, e.g. ``applicableEntityTypes``.",
          "title": "Options"
        },
        "attributeDefs": {
          "$ref": "#/$defs/AttributeDefs",
          "description": "The attributes of the type; one definition per name, the last given for a name wins."
        },
        "superTypes": {
          "$ref": "#/$defs/NameSet",
          "description": "The classifications this one extends."
        },
        "entityTypes": {
          "$ref": "#/$defs/NameSet",
          "description": "The entity types the classification may be applied to."
        },
        "subTypes": {
          "$ref": "#/$defs/OptionalNameSet",
          "default": null,
          "description": "The classifications extending this one; derived by the server, ignored on create and update."
        }
      },
      "title": "AtlasClassificationDef",
      "type": "object"
    },
    "AtlasConstraintDef": {
      "description": "A constraint on an attribute, such as ``ownedRef`` or ``inverseRef``.",
      "properties": {
        "type": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The constraint type name, e.g. ``ownedRef``.",
          "title": "Type"
        },
        "params": {
          "anyOf": [
            {
              "additionalProperties": true,
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The constraint's parameters, e.g. ``attribute`` for a ref constraint.",
          "title": "Params"
        }
      },
      "title": "AtlasConstraintDef",
      "type": "object"
    },
    "AtlasEntityDef": {
      "description": "An entity type.",
      "properties": {
        "guid": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The server-assigned guid of the type definition.",
          "title": "Guid"
        },
        "createdBy": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The user who created the type.",
          "title": "Createdby"
        },
        "updatedBy": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The user who last updated the type.",
          "title": "Updatedby"
        },
        "createTime": {
          "anyOf": [
            {
              "$ref": "#/$defs/Timestamp"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "When the type was created, in epoch milliseconds."
        },
        "updateTime": {
          "anyOf": [
            {
              "$ref": "#/$defs/Timestamp"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "When the type was last updated, in epoch milliseconds."
        },
        "version": {
          "anyOf": [
            {
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The version of the type definition.",
          "title": "Version"
        },
        "name": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The unique name of the type.",
          "title": "Name"
        },
        "description": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "A description of the type.",
          "title": "Description"
        },
        "typeVersion": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The version string of the type, used by typedef patches.",
          "title": "Typeversion"
        },
        "serviceType": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The service the type belongs to; built-in types use ``atlas_core``.",
          "title": "Servicetype"
        },
        "options": {
          "anyOf": [
            {
              "additionalProperties": {
                "type": "string"
              },
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "Extension options of the type, e.g. ``applicableEntityTypes``.",
          "title": "Options"
        },
        "attributeDefs": {
          "$ref": "#/$defs/AttributeDefs",
          "description": "The attributes of the type; one definition per name, the last given for a name wins."
        },
        "superTypes": {
          "$ref": "#/$defs/NameSet",
          "description": "The entity types this one extends."
        },
        "subTypes": {
          "$ref": "#/$defs/OptionalNameSet",
          "default": null,
          "description": "The entity types extending this one; derived by the server, ignored on create and update."
        },
        "relationshipAttributeDefs": {
          "anyOf": [
            {
              "items": {
                "$ref": "#/$defs/AtlasRelationshipAttributeDef"
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The attributes added by relationship types; derived by the server, ignored on create and update.",
          "title": "Relationshipattributedefs"
        },
        "businessAttributeDefs": {
          "anyOf": [
            {
              "additionalProperties": {
                "items": {
                  "$ref": "#/$defs/AtlasAttributeDef"
                },
                "type": "array"
              },
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The attributes of the business metadata types that apply to this one, keyed by business metadata type name; derived by the server, ignored on create and update.",
          "title": "Businessattributedefs"
        }
      },
      "title": "AtlasEntityDef",
      "type": "object"
    },
    "AtlasEnumDef": {
      "description": "An enum type.",
      "properties": {
        "guid": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The server-assigned guid of the type definition.",
          "title": "Guid"
        },
        "createdBy": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The user who created the type.",
          "title": "Createdby"
        },
        "updatedBy": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The user who last updated the type.",
          "title": "Updatedby"
        },
        "createTime": {
          "anyOf": [
            {
              "$ref": "#/$defs/Timestamp"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "When the type was created, in epoch milliseconds."
        },
        "updateTime": {
          "anyOf": [
            {
              "$ref": "#/$defs/Timestamp"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "When the type was last updated, in epoch milliseconds."
        },
        "version": {
          "anyOf": [
            {
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The version of the type definition.",
          "title": "Version"
        },
        "name": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The unique name of the type.",
          "title": "Name"
        },
        "description": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "A description of the type.",
          "title": "Description"
        },
        "typeVersion": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The version string of the type, used by typedef patches.",
          "title": "Typeversion"
        },
        "serviceType": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The service the type belongs to; built-in types use ``atlas_core``.",
          "title": "Servicetype"
        },
        "options": {
          "anyOf": [
            {
              "additionalProperties": {
                "type": "string"
              },
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "Extension options of the type, e.g. ``applicableEntityTypes``.",
          "title": "Options"
        },
        "elementDefs": {
          "description": "The values of the enum; one element per value, the last given for a value wins.",
          "items": {
            "$ref": "#/$defs/AtlasEnumElementDef"
          },
          "title": "Elementdefs",
          "type": "array"
        },
        "defaultValue": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The value an entity gets for a missing attribute of this enum type.",
          "title": "Defaultvalue"
        }
      },
      "title": "AtlasEnumDef",
      "type": "object"
    },
    "AtlasEnumElementDef": {
      "description": "One value of an enum type.",
      "properties": {
        "value": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The enum value, unique within its type.",
          "title": "Value"
        },
        "description": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "A description of the enum value.",
          "title": "Description"
        },
        "ordinal": {
          "anyOf": [
            {
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The position of the value in the enum.",
          "title": "Ordinal"
        }
      },
      "title": "AtlasEnumElementDef",
      "type": "object"
    },
    "AtlasRelationshipAttributeDef": {
      "description": "An entity attribute that a relationship type adds; read-only, derived from the relationship types.",
      "properties": {
        "name": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The attribute name, unique within its type.",
          "title": "Name"
        },
        "typeName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The attribute's type: a primitive or built-in name, an array/map type name, or the name of a defined type.",
          "title": "Typename"
        },
        "isOptional": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether an entity may omit the attribute."
        },
        "cardinality": {
          "anyOf": [
            {
              "$ref": "#/$defs/Cardinality"
            },
            {
              "type": "null"
            }
          ],
          "default": "SINGLE",
          "description": "How many values the attribute holds: SINGLE, LIST, or SET. A null reads as SINGLE."
        },
        "valuesMinCount": {
          "$ref": "#/$defs/JavaInt",
          "default": -1,
          "description": "The least number of values a LIST/SET attribute must hold; -1 means unset."
        },
        "valuesMaxCount": {
          "$ref": "#/$defs/JavaInt",
          "default": -1,
          "description": "The most number of values a LIST/SET attribute may hold; -1 means unlimited."
        },
        "isUnique": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether the attribute's value is unique across the entities of its type."
        },
        "isIndexable": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether the attribute is searchable."
        },
        "includeInNotification": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether the attribute's value is carried in change notifications."
        },
        "defaultValue": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The value an entity gets for the attribute when it omits one.",
          "title": "Defaultvalue"
        },
        "description": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "A description of the attribute.",
          "title": "Description"
        },
        "searchWeight": {
          "$ref": "#/$defs/JavaInt",
          "default": -1,
          "description": "The attribute's weight in search scoring, 1 to 10; -1 means unset."
        },
        "indexType": {
          "anyOf": [
            {
              "$ref": "#/$defs/IndexType"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "How a string attribute is indexed: DEFAULT or STRING."
        },
        "constraints": {
          "anyOf": [
            {
              "items": {
                "$ref": "#/$defs/AtlasConstraintDef"
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The constraints on the attribute, e.g. ``ownedRef``/``inverseRef`` pairs. An empty list is written back as null.",
          "title": "Constraints"
        },
        "options": {
          "anyOf": [
            {
              "additionalProperties": {
                "type": "string"
              },
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "Extension options of the attribute, e.g. ``maxStrLength``, ``validPattern``, ``isSoftReference``.",
          "title": "Options"
        },
        "displayName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The name shown for the attribute in UIs; the name itself when unset.",
          "title": "Displayname"
        },
        "relationshipTypeName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The name of the relationship type that adds this attribute.",
          "title": "Relationshiptypename"
        },
        "isLegacyAttribute": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether the attribute comes from a legacy relationship end definition."
        }
      },
      "title": "AtlasRelationshipAttributeDef",
      "type": "object"
    },
    "AtlasRelationshipDef": {
      "description": "A relationship type between two entity types.",
      "properties": {
        "guid": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The server-assigned guid of the type definition.",
          "title": "Guid"
        },
        "createdBy": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The user who created the type.",
          "title": "Createdby"
        },
        "updatedBy": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The user who last updated the type.",
          "title": "Updatedby"
        },
        "createTime": {
          "anyOf": [
            {
              "$ref": "#/$defs/Timestamp"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "When the type was created, in epoch milliseconds."
        },
        "updateTime": {
          "anyOf": [
            {
              "$ref": "#/$defs/Timestamp"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "When the type was last updated, in epoch milliseconds."
        },
        "version": {
          "anyOf": [
            {
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The version of the type definition.",
          "title": "Version"
        },
        "name": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The unique name of the type.",
          "title": "Name"
        },
        "description": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "A description of the type.",
          "title": "Description"
        },
        "typeVersion": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The version string of the type, used by typedef patches.",
          "title": "Typeversion"
        },
        "serviceType": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The service the type belongs to; built-in types use ``atlas_core``.",
          "title": "Servicetype"
        },
        "options": {
          "anyOf": [
            {
              "additionalProperties": {
                "type": "string"
              },
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "Extension options of the type, e.g. ``applicableEntityTypes``.",
          "title": "Options"
        },
        "attributeDefs": {
          "$ref": "#/$defs/AttributeDefs",
          "description": "The attributes of the type; one definition per name, the last given for a name wins."
        },
        "relationshipCategory": {
          "anyOf": [
            {
              "$ref": "#/$defs/RelationshipCategory"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "How the two ends depend on each other: ASSOCIATION, AGGREGATION, or COMPOSITION."
        },
        "relationshipLabel": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The label of the relationship; the type name when unset.",
          "title": "Relationshiplabel"
        },
        "propagateTags": {
          "anyOf": [
            {
              "$ref": "#/$defs/PropagateTags"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The direction in which classifications propagate over the relationship."
        },
        "endDef1": {
          "anyOf": [
            {
              "$ref": "#/$defs/AtlasRelationshipEndDef"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The first end of the relationship."
        },
        "endDef2": {
          "anyOf": [
            {
              "$ref": "#/$defs/AtlasRelationshipEndDef"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The second end of the relationship."
        }
      },
      "title": "AtlasRelationshipDef",
      "type": "object"
    },
    "AtlasRelationshipEndDef": {
      "description": "One end of a relationship type: the entity type there and the attribute it gets.",
      "properties": {
        "type": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The name of the entity type at this end of the relationship.",
          "title": "Type"
        },
        "name": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The name of the attribute this end adds to the entity type.",
          "title": "Name"
        },
        "isContainer": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether the entity at this end owns the entities at the other end."
        },
        "cardinality": {
          "anyOf": [
            {
              "$ref": "#/$defs/Cardinality"
            },
            {
              "type": "null"
            }
          ],
          "default": "SINGLE",
          "description": "How many entities sit at this end: SINGLE, LIST, or SET."
        },
        "isLegacyAttribute": {
          "$ref": "#/$defs/JavaBool",
          "default": false,
          "description": "Whether the attribute this end defines already exists on the entity type."
        },
        "description": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "A description of this end of the relationship.",
          "title": "Description"
        },
        "constraints": {
          "anyOf": [
            {
              "items": {
                "$ref": "#/$defs/AtlasConstraintDef"
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "Constraints on the attribute this end adds, in the shape an attribute definition uses. A ``mutuallyExclusive`` constraint names the parent group this end belongs to (PME-01, DV-183).",
          "title": "Constraints"
        }
      },
      "title": "AtlasRelationshipEndDef",
      "type": "object"
    },
    "AtlasStructDef": {
      "description": "A struct type, and the base of the types that have attributes.",
      "properties": {
        "guid": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The server-assigned guid of the type definition.",
          "title": "Guid"
        },
        "createdBy": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The user who created the type.",
          "title": "Createdby"
        },
        "updatedBy": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The user who last updated the type.",
          "title": "Updatedby"
        },
        "createTime": {
          "anyOf": [
            {
              "$ref": "#/$defs/Timestamp"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "When the type was created, in epoch milliseconds."
        },
        "updateTime": {
          "anyOf": [
            {
              "$ref": "#/$defs/Timestamp"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "When the type was last updated, in epoch milliseconds."
        },
        "version": {
          "anyOf": [
            {
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The version of the type definition.",
          "title": "Version"
        },
        "name": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The unique name of the type.",
          "title": "Name"
        },
        "description": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "A description of the type.",
          "title": "Description"
        },
        "typeVersion": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The version string of the type, used by typedef patches.",
          "title": "Typeversion"
        },
        "serviceType": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The service the type belongs to; built-in types use ``atlas_core``.",
          "title": "Servicetype"
        },
        "options": {
          "anyOf": [
            {
              "additionalProperties": {
                "type": "string"
              },
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "Extension options of the type, e.g. ``applicableEntityTypes``.",
          "title": "Options"
        },
        "attributeDefs": {
          "$ref": "#/$defs/AttributeDefs",
          "description": "The attributes of the type; one definition per name, the last given for a name wins."
        }
      },
      "title": "AtlasStructDef",
      "type": "object"
    },
    "AttributeDefs": {
      "items": {
        "$ref": "#/$defs/AtlasAttributeDef"
      },
      "type": "array"
    },
    "Cardinality": {
      "description": "How many values an attribute or relationship end holds.",
      "enum": [
        "SINGLE",
        "LIST",
        "SET"
      ],
      "title": "Cardinality",
      "type": "string"
    },
    "IndexType": {
      "description": "How an attribute is indexed.",
      "enum": [
        "DEFAULT",
        "STRING"
      ],
      "title": "IndexType",
      "type": "string"
    },
    "JavaBool": {
      "type": "boolean"
    },
    "JavaInt": {
      "type": "integer"
    },
    "NameSet": {
      "items": {
        "type": "string"
      },
      "type": "array"
    },
    "OptionalNameSet": {
      "anyOf": [
        {
          "items": {
            "type": "string"
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ]
    },
    "PropagateTags": {
      "description": "The direction in which classifications propagate over a relationship.",
      "enum": [
        "NONE",
        "ONE_TO_TWO",
        "TWO_TO_ONE",
        "BOTH"
      ],
      "title": "PropagateTags",
      "type": "string"
    },
    "RelationshipCategory": {
      "description": "How the two ends of a relationship depend on each other.",
      "enum": [
        "ASSOCIATION",
        "AGGREGATION",
        "COMPOSITION"
      ],
      "title": "RelationshipCategory",
      "type": "string"
    },
    "Timestamp": {
      "format": "date-time",
      "type": "string"
    }
  },
  "description": "Type definitions of every kind: the body of ``/v2/types/typedefs``.",
  "properties": {
    "enumDefs": {
      "anyOf": [
        {
          "items": {
            "$ref": "#/$defs/AtlasEnumDef"
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ],
      "description": "The enum types.",
      "title": "Enumdefs"
    },
    "structDefs": {
      "anyOf": [
        {
          "items": {
            "$ref": "#/$defs/AtlasStructDef"
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ],
      "description": "The struct types.",
      "title": "Structdefs"
    },
    "classificationDefs": {
      "anyOf": [
        {
          "items": {
            "$ref": "#/$defs/AtlasClassificationDef"
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ],
      "description": "The classification types.",
      "title": "Classificationdefs"
    },
    "entityDefs": {
      "anyOf": [
        {
          "items": {
            "$ref": "#/$defs/AtlasEntityDef"
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ],
      "description": "The entity types.",
      "title": "Entitydefs"
    },
    "relationshipDefs": {
      "anyOf": [
        {
          "items": {
            "$ref": "#/$defs/AtlasRelationshipDef"
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ],
      "description": "The relationship types.",
      "title": "Relationshipdefs"
    },
    "businessMetadataDefs": {
      "anyOf": [
        {
          "items": {
            "$ref": "#/$defs/AtlasBusinessMetadataDef"
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ],
      "description": "The business metadata types.",
      "title": "Businessmetadatadefs"
    }
  },
  "title": "AtlasTypesDef",
  "type": "object"
}
```

Fields:

- **`enum_defs`** ( `list[AtlasEnumDef] | None` , default: *required* ) –

  The enum types.
- **`struct_defs`** ( `list[AtlasStructDef] | None` , default: *required* ) –

  The struct types.
- **`classification_defs`** ( `list[AtlasClassificationDef] | None` , default: *required* ) –

  The classification types.
- **`entity_defs`** ( `list[AtlasEntityDef] | None` , default: *required* ) –

  The entity types.
- **`relationship_defs`** ( `list[AtlasRelationshipDef] | None` , default: *required* ) –

  The relationship types.
- **`business_metadata_defs`** ( `list[AtlasBusinessMetadataDef] | None` , default: *required* ) –

  The business metadata types.

#### business\_metadata\_defs

```
business_metadata_defs: list[AtlasBusinessMetadataDef] | None
```

The business metadata types.

#### classification\_defs

```
classification_defs: list[AtlasClassificationDef] | None
```

The classification types.

#### entity\_defs

```
entity_defs: list[AtlasEntityDef] | None
```

The entity types.

#### enum\_defs

```
enum_defs: list[AtlasEnumDef] | None
```

The enum types.

#### model\_config

```
model_config = ConfigDict(
    alias_generator=to_camel,
    validate_by_alias=True,
    validate_by_name=True,
    validate_assignment=True,
    extra="ignore",
    coerce_numbers_to_str=True,
)
```

#### relationship\_defs

```
relationship_defs: list[AtlasRelationshipDef] | None
```

The relationship types.

#### struct\_defs

```
struct_defs: list[AtlasStructDef] | None
```

The struct types.

#### has\_business\_metadata\_def

```
has_business_metadata_def(name: str) -> bool
```

Whether a business metadata definition is named `name` (TDM-17).

#### has\_classification\_def

```
has_classification_def(name: str) -> bool
```

Whether a classification definition is named `name` (TDM-17).

#### has\_entity\_def

```
has_entity_def(name: str) -> bool
```

Whether an entity definition is named `name` (TDM-17).

#### has\_enum\_def

```
has_enum_def(name: str) -> bool
```

Whether an enum definition is named `name` (TDM-17).

#### has\_relationship\_def

```
has_relationship_def(name: str) -> bool
```

Whether a relationship definition is named `name` (TDM-17).

#### has\_struct\_def

```
has_struct_def(name: str) -> bool
```

Whether a struct definition is named `name` (TDM-17).

#### is\_empty

```
is_empty() -> bool
```

Whether every list is empty or null (TDM-17).

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

### Cardinality

Bases: `StrEnum`

How many values an attribute or relationship end holds.

Attributes:

- **`LIST`** –
- **`SET`** –
- **`SINGLE`** –

#### LIST

```
LIST = 'LIST'
```

#### SET

```
SET = 'SET'
```

#### SINGLE

```
SINGLE = 'SINGLE'
```

### IndexType

Bases: `StrEnum`

How an attribute is indexed.

Attributes:

- **`DEFAULT`** –
- **`STRING`** –

#### DEFAULT

```
DEFAULT = 'DEFAULT'
```

#### STRING

```
STRING = 'STRING'
```

### PropagateTags

Bases: `StrEnum`

The direction in which classifications propagate over a relationship.

Attributes:

- **`BOTH`** –
- **`NONE`** –
- **`ONE_TO_TWO`** –
- **`TWO_TO_ONE`** –

#### BOTH

```
BOTH = 'BOTH'
```

#### NONE

```
NONE = 'NONE'
```

#### ONE\_TO\_TWO

```
ONE_TO_TWO = 'ONE_TO_TWO'
```

#### TWO\_TO\_ONE

```
TWO_TO_ONE = 'TWO_TO_ONE'
```

### RelationshipCategory

Bases: `StrEnum`

How the two ends of a relationship depend on each other.

Attributes:

- **`AGGREGATION`** –
- **`ASSOCIATION`** –
- **`COMPOSITION`** –

#### AGGREGATION

```
AGGREGATION = 'AGGREGATION'
```

#### ASSOCIATION

```
ASSOCIATION = 'ASSOCIATION'
```

#### COMPOSITION

```
COMPOSITION = 'COMPOSITION'
```

### TypeCategory

Bases: `StrEnum`

The kinds of Atlas types (`org.apache.atlas.model.TypeCategory`).

Attributes:

- **`ARRAY`** –
- **`BUSINESS_METADATA`** –
- **`CLASSIFICATION`** –
- **`ENTITY`** –
- **`ENUM`** –
- **`MAP`** –
- **`OBJECT_ID_TYPE`** –
- **`PRIMITIVE`** –
- **`RELATIONSHIP`** –
- **`STRUCT`** –

#### ARRAY

```
ARRAY = 'ARRAY'
```

#### BUSINESS\_METADATA

```
BUSINESS_METADATA = 'BUSINESS_METADATA'
```

#### CLASSIFICATION

```
CLASSIFICATION = 'CLASSIFICATION'
```

#### ENTITY

```
ENTITY = 'ENTITY'
```

#### ENUM

```
ENUM = 'ENUM'
```

#### MAP

```
MAP = 'MAP'
```

#### OBJECT\_ID\_TYPE

```
OBJECT_ID_TYPE = 'OBJECT_ID_TYPE'
```

#### PRIMITIVE

```
PRIMITIVE = 'PRIMITIVE'
```

#### RELATIONSHIP

```
RELATIONSHIP = 'RELATIONSHIP'
```

#### STRUCT

```
STRUCT = 'STRUCT'
```

### array\_type\_name

```
array_type_name(element_type_name: str) -> str
```

The name of the array type of `element_type_name`: `array<T>` (TDM-19).

### find\_attribute

```
find_attribute(attributes: Iterable[AtlasAttributeDef], name: str | None) -> AtlasAttributeDef | None
```

The first attribute definition named `name`, compared without case, or None (TDM-16).

### map\_type\_name

```
map_type_name(key_type_name: str, value_type_name: str) -> str
```

The name of the map type from `key_type_name` to `value_type_name`: `map<K,V>` (TDM-19).

## aurelius\_atlas\_model.patches

Patch records: which patch was applied, and how it ended (`org.apache.atlas.model.patches`, MDL-06).

Classes:

- **`AtlasPatch`** –

  The record of one applied typedef patch; the times are epoch milliseconds.
- **`AtlasPatches`** –

  `AtlasPatch.AtlasPatches`: the list `admin/patches` answers (ENS-10, DV-14).
- **`PatchStatus`** –

  How a patch ended (`AtlasPatch.PatchStatus`).

Attributes:

- **`TYPEDEF_PATCH_TYPE`** –

  The `type` of a typedef patch's record (`AtlasTypeDefStoreInitializer.TYPEDEF_PATCH_TYPE`).

### TYPEDEF\_PATCH\_TYPE

```
TYPEDEF_PATCH_TYPE = 'TYPEDEF_PATCH'
```

The `type` of a typedef patch's record (`AtlasTypeDefStoreInitializer.TYPEDEF_PATCH_TYPE`).

### AtlasPatch

Bases: `AtlasModel`

The record of one applied typedef patch; the times are epoch milliseconds.

**Show JSON schema:**

```
{
  "$defs": {
    "PatchStatus": {
      "description": "How a patch ended (``AtlasPatch.PatchStatus``).",
      "enum": [
        "UNKNOWN",
        "APPLIED",
        "SKIPPED",
        "FAILED"
      ],
      "title": "PatchStatus",
      "type": "string"
    }
  },
  "description": "The record of one applied typedef patch; the times are epoch milliseconds.",
  "properties": {
    "id": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The unique id of the patch.",
      "title": "Id"
    },
    "description": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "A description of the patch.",
      "title": "Description"
    },
    "type": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The kind of patch; typedef patches use ``TYPEDEF_PATCH``.",
      "title": "Type"
    },
    "action": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The action the patch performs, e.g. ``ADD_ATTRIBUTE``.",
      "title": "Action"
    },
    "updatedBy": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The user who applied the patch.",
      "title": "Updatedby"
    },
    "createdBy": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The user who defined the patch.",
      "title": "Createdby"
    },
    "createdTime": {
      "default": 0,
      "description": "When the patch was defined, in epoch milliseconds.",
      "title": "Createdtime",
      "type": "integer"
    },
    "updatedTime": {
      "default": 0,
      "description": "When the patch was applied, in epoch milliseconds.",
      "title": "Updatedtime",
      "type": "integer"
    },
    "status": {
      "anyOf": [
        {
          "$ref": "#/$defs/PatchStatus"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "How the patch ended: UNKNOWN, APPLIED, SKIPPED, or FAILED."
    }
  },
  "title": "AtlasPatch",
  "type": "object"
}
```

Fields:

- **`id`** ( `str | None` , default: `None` ) –

  The unique id of the patch.
- **`description`** ( `str | None` , default: `None` ) –

  A description of the patch.
- **`type`** ( `str | None` , default: `None` ) –

  The kind of patch; typedef patches use `TYPEDEF_PATCH`.
- **`action`** ( `str | None` , default: `None` ) –

  The action the patch performs, e.g. `ADD_ATTRIBUTE`.
- **`updated_by`** ( `str | None` , default: `None` ) –

  The user who applied the patch.
- **`created_by`** ( `str | None` , default: `None` ) –

  The user who defined the patch.
- **`created_time`** ( `int` , default: `0` ) –

  When the patch was defined, in epoch milliseconds.
- **`updated_time`** ( `int` , default: `0` ) –

  When the patch was applied, in epoch milliseconds.
- **`status`** ( `PatchStatus | None` , default: `None` ) –

  How the patch ended: UNKNOWN, APPLIED, SKIPPED, or FAILED.

#### action

```
action: str | None = None
```

The action the patch performs, e.g. `ADD_ATTRIBUTE`.

#### created\_by

```
created_by: str | None = None
```

The user who defined the patch.

#### created\_time

```
created_time: int = 0
```

When the patch was defined, in epoch milliseconds.

#### description

```
description: str | None = None
```

A description of the patch.

#### id

```
id: str | None = None
```

The unique id of the patch.

#### model\_config

```
model_config = ConfigDict(
    alias_generator=to_camel,
    validate_by_alias=True,
    validate_by_name=True,
    validate_assignment=True,
    extra="ignore",
    coerce_numbers_to_str=True,
)
```

#### status

```
status: PatchStatus | None = None
```

How the patch ended: UNKNOWN, APPLIED, SKIPPED, or FAILED.

#### type

```
type: str | None = None
```

The kind of patch; typedef patches use `TYPEDEF_PATCH`.

#### updated\_by

```
updated_by: str | None = None
```

The user who applied the patch.

#### updated\_time

```
updated_time: int = 0
```

When the patch was applied, in epoch milliseconds.

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

### AtlasPatches

Bases: `AtlasModel`

`AtlasPatch.AtlasPatches`: the list `admin/patches` answers (ENS-10, DV-14).

`intg/src/main/java/org/apache/atlas/model/patches/AtlasPatch.java#AtlasPatches`; Aurelius Atlas lists the typedef patches only.

**Show JSON schema:**

```
{
  "$defs": {
    "AtlasPatch": {
      "description": "The record of one applied typedef patch; the times are epoch milliseconds.",
      "properties": {
        "id": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The unique id of the patch.",
          "title": "Id"
        },
        "description": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "A description of the patch.",
          "title": "Description"
        },
        "type": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The kind of patch; typedef patches use ``TYPEDEF_PATCH``.",
          "title": "Type"
        },
        "action": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The action the patch performs, e.g. ``ADD_ATTRIBUTE``.",
          "title": "Action"
        },
        "updatedBy": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The user who applied the patch.",
          "title": "Updatedby"
        },
        "createdBy": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "The user who defined the patch.",
          "title": "Createdby"
        },
        "createdTime": {
          "default": 0,
          "description": "When the patch was defined, in epoch milliseconds.",
          "title": "Createdtime",
          "type": "integer"
        },
        "updatedTime": {
          "default": 0,
          "description": "When the patch was applied, in epoch milliseconds.",
          "title": "Updatedtime",
          "type": "integer"
        },
        "status": {
          "anyOf": [
            {
              "$ref": "#/$defs/PatchStatus"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "How the patch ended: UNKNOWN, APPLIED, SKIPPED, or FAILED."
        }
      },
      "title": "AtlasPatch",
      "type": "object"
    },
    "PatchStatus": {
      "description": "How a patch ended (``AtlasPatch.PatchStatus``).",
      "enum": [
        "UNKNOWN",
        "APPLIED",
        "SKIPPED",
        "FAILED"
      ],
      "title": "PatchStatus",
      "type": "string"
    }
  },
  "description": "``AtlasPatch.AtlasPatches``: the list ``admin/patches`` answers (ENS-10, DV-14).\n\n``intg/src/main/java/org/apache/atlas/model/patches/AtlasPatch.java#AtlasPatches``; Aurelius Atlas\nlists the typedef patches only.",
  "properties": {
    "patches": {
      "items": {
        "$ref": "#/$defs/AtlasPatch"
      },
      "title": "Patches",
      "type": "array"
    }
  },
  "title": "AtlasPatches",
  "type": "object"
}
```

Fields:

- **`patches`** ( `list[AtlasPatch]` , default: *required* ) –

#### model\_config

```
model_config = ConfigDict(
    alias_generator=to_camel,
    validate_by_alias=True,
    validate_by_name=True,
    validate_assignment=True,
    extra="ignore",
    coerce_numbers_to_str=True,
)
```

#### patches

```
patches: list[AtlasPatch]
```

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

### PatchStatus

Bases: `StrEnum`

How a patch ended (`AtlasPatch.PatchStatus`).

Attributes:

- **`APPLIED`** –
- **`FAILED`** –
- **`SKIPPED`** –
- **`UNKNOWN`** –

#### APPLIED

```
APPLIED = 'APPLIED'
```

#### FAILED

```
FAILED = 'FAILED'
```

#### SKIPPED

```
SKIPPED = 'SKIPPED'
```

#### UNKNOWN

```
UNKNOWN = 'UNKNOWN'
```

## aurelius\_atlas\_model.base

The JSON conventions every Atlas model shares: names, nulls, timestamps and Java scalars (DD-020, DD-037).

Used by the typedef models (`typedef`) and the instance models (`instance`) alike.

Type Aliases:

- **`BodyGuid`** –

  A GUID a request body may name, or none: a placeholder or UUID text, checked only as a request (DV-162).
- **`BodyGuidText`** –

  A GUID a request body names where Java's field holds no null: a map key or a list element (DV-162).
- **`JavaBool`** –

  A Java `boolean`: an explicit null reads as false (TDM-10).
- **`JavaInt`** –

  A Java `int`: an explicit null reads as 0 (TDM-10).
- **`NameSet`** –

  A Java `Set<String>` that is never null (TDM-06, TDM-09).
- **`OptionalNameSet`** –

  A Java `Set<String>` that may be null (TDM-09).
- **`Timestamp`** –

  A `java.util.Date`: an aware datetime, written as epoch milliseconds (TDM-05).

Classes:

- **`AtlasModel`** –

  The base of every Atlas model.

Functions:

- **`empty_when_null`** –

  Read a null list as empty: a field Java never leaves null (TDM-06).
- **`is_atlas_request`** –

  Whether a validation reads a request body, so the body-only rules of the models apply (DV-162).
- **`new_model_guid`** –

  `AtlasBaseModelObject.init`: a new object's GUID, `-` and the next internal id (GLS-01, SVS-01).
- **`null_when_empty`** –

  Read an empty list as null: a field Java leaves null when empty (TDM-11).

### BodyGuid

```
BodyGuid = str | None
```

A GUID a request body may name, or none: a placeholder or UUID text, checked only as a request (DV-162).

The models of the create and update bodies read their GUIDs as this type, so a request may name an entity of the same request by a placeholder (`-1`) or a stored one by UUID text. Java takes any text; the rule is a deliberate move away from it (DV-161, DV-162).

### BodyGuidText

```
BodyGuidText = str
```

A GUID a request body names where Java's field holds no null: a map key or a list element (DV-162).

The rule is `BodyGuid`'s; only the null differs, as it does in the Java field.

### JavaBool

```
JavaBool = bool
```

A Java `boolean`: an explicit null reads as false (TDM-10).

### JavaInt

```
JavaInt = int
```

A Java `int`: an explicit null reads as 0 (TDM-10).

### NameSet

```
NameSet = list[str]
```

A Java `Set<String>` that is never null (TDM-06, TDM-09).

### OptionalNameSet

```
OptionalNameSet = list[str] | None
```

A Java `Set<String>` that may be null (TDM-09).

### Timestamp

```
Timestamp = datetime
```

A `java.util.Date`: an aware datetime, written as epoch milliseconds (TDM-05).

### AtlasModel

Bases: `BaseModel`

The base of every Atlas model.

Java camelCase aliases, lenient input (extra keys ignored, numbers coerce to strings), and validation on assignment — the Jackson conventions of the Java models (TDM-01 to TDM-03, TDM-15, DD-020).

**Show JSON schema:**

```
{
  "description": "The base of every Atlas model.\n\nJava camelCase aliases, lenient input (extra keys ignored, numbers coerce to strings),\nand validation on assignment \u2014 the Jackson conventions of the Java models (TDM-01 to TDM-03, TDM-15, DD-020).",
  "properties": {},
  "title": "AtlasModel",
  "type": "object"
}
```

#### model\_config

```
model_config = ConfigDict(
    alias_generator=to_camel,
    validate_by_alias=True,
    validate_by_name=True,
    validate_assignment=True,
    extra="ignore",
    coerce_numbers_to_str=True,
)
```

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

### empty\_when\_null

```
empty_when_null(value: object) -> object
```

Read a null list as empty: a field Java never leaves null (TDM-06).

### is\_atlas\_request

```
is_atlas_request(context: object) -> bool
```

Whether a validation reads a request body, so the body-only rules of the models apply (DV-162).

The server's body readers pass `{ATLAS_REQUEST: True}` as Pydantic's context. Internal code and response building validate without a context, where those rules stay silent and any GUID text passes.

### new\_model\_guid

```
new_model_guid() -> str
```

`AtlasBaseModelObject.init`: a new object's GUID, `-` and the next internal id (GLS-01, SVS-01).

### null\_when\_empty

```
null_when_empty(values: list[T] | None) -> list[T] | None
```

Read an empty list as null: a field Java leaves null when empty (TDM-11).

## aurelius\_atlas\_model.codec

Atlas's JSON: numbers with a fraction read as decimals, decimals and dates written as Jackson writes them.

Atlas's REST mapper reads floats as `BigDecimal` (`USE_BIG_DECIMAL_FOR_FLOATS`) and writes a `BigDecimal` with its digits and a `Date` as epoch milliseconds (VAL-01, DD-039).

Functions:

- **`dumps`** –

  Write `value` as Atlas's REST mapper does, compactly, in UTF-8 (VAL-01).
- **`loads`** –

  Read JSON as Jackson does with `USE_BIG_DECIMAL_FOR_FLOATS`: every float is a `Decimal` with its digits.

Attributes:

- **`NOT_JSON_ERROR`** –

### NOT\_JSON\_ERROR

```
NOT_JSON_ERROR = '{type} is not a JSON value'
```

### dumps

```
dumps(value: Any) -> bytes
```

Write `value` as Atlas's REST mapper does, compactly, in UTF-8 (VAL-01).

A `Decimal` keeps its digits, a `datetime` is epoch milliseconds, NaN and infinities are strings, a model is its `to_json`, and map keys are Java's text of the key.

### loads

```
loads(text: str | bytes) -> Any
```

Read JSON as Jackson does with `USE_BIG_DECIMAL_FOR_FLOATS`: every float is a `Decimal` with its digits.

Raises:

- `ValueError` –

  The text is not JSON.

## aurelius\_atlas\_model.instance.struct

`AtlasStruct`: a type name and attribute values, the base of entities, classifications and headers.

Classes:

- **`AtlasStruct`** –

  An instance of a struct type: its name and its attribute values (ENT-02, ENT-03).

### AtlasStruct

Bases: `AtlasModel`

An instance of a struct type: its name and its attribute values (ENT-02, ENT-03).

Attribute values are JSON values as read, null included, until their types normalise them (DD-038).

**Show JSON schema:**

```
{
  "description": "An instance of a struct type: its name and its attribute values (ENT-02, ENT-03).\n\nAttribute values are JSON values as read, null included, until their types normalise them (DD-038).",
  "properties": {
    "typeName": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Typename"
    },
    "attributes": {
      "anyOf": [
        {
          "additionalProperties": true,
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Attributes"
    }
  },
  "title": "AtlasStruct",
  "type": "object"
}
```

Fields:

- **`type_name`** ( `str | None` , default: `None` ) –
- **`attributes`** ( `dict[str, Any] | None` , default: `None` ) –

#### attributes

```
attributes: dict[str, Any] | None = None
```

#### model\_config

```
model_config = ConfigDict(
    alias_generator=to_camel,
    validate_by_alias=True,
    validate_by_name=True,
    validate_assignment=True,
    extra="ignore",
    coerce_numbers_to_str=True,
)
```

#### type\_name

```
type_name: str | None = None
```

#### from\_map

```
from_map(values: Mapping[str, Any]) -> Self
```

`AtlasStruct(Map)`: `typeName`, and `attributes` or, without an `attributes` map, the whole map.

Not how a body is read, which is Jackson's (ENT-02); Atlas's code makes structs from maps (VAL-14).

#### get\_attribute

```
get_attribute(name: str) -> Any
```

The value of attribute `name`, or None.

#### has\_attribute

```
has_attribute(name: str) -> bool
```

Whether attribute `name` is present, even with a null value.

#### remove\_attribute

```
remove_attribute(name: str) -> Any
```

Remove attribute `name` and return its value, or None.

#### set\_attribute

```
set_attribute(name: str, value: Any) -> None
```

Set attribute `name`, creating the attributes when there are none.

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

## aurelius\_atlas\_model.instance.entity

`AtlasEntity`: an instance of an entity type, with its system fields (ENT-04 to ENT-08).

Classes:

- **`AtlasEntity`** –

  An entity: a struct with a GUID, a status, audit fields, relationships, classifications and labels.

Functions:

- **`next_internal_id`** –

  A new temporary GUID: `-` and a number counted up from the clock (`AtlasEntity.nextInternalId`, ENT-04).

### AtlasEntity

Bases: `AtlasStruct`

An entity: a struct with a GUID, a status, audit fields, relationships, classifications and labels.

Read with the defaults of Java's no-argument constructor, whose `init()` assigns a temporary GUID and clears `status` (ENT-04). `isProxy` is read under that name and written as `proxy` (ENT-05).

**Show JSON schema:**

```
{
  "$defs": {
    "AtlasClassification": {
      "description": "An instance of a classification type attached to an entity.\n\n``propagate`` is written once: Java's ``getPropagate`` and ``isPropagate`` name the same property.",
      "properties": {
        "typeName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Typename"
        },
        "attributes": {
          "anyOf": [
            {
              "additionalProperties": true,
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Attributes"
        },
        "entityGuid": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Entityguid"
        },
        "entityStatus": {
          "anyOf": [
            {
              "$ref": "#/$defs/EntityStatus"
            },
            {
              "type": "null"
            }
          ],
          "default": "ACTIVE"
        },
        "propagate": {
          "anyOf": [
            {
              "type": "boolean"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Propagate"
        },
        "validityPeriods": {
          "anyOf": [
            {
              "items": {
                "anyOf": [
                  {
                    "$ref": "#/$defs/TimeBoundary"
                  },
                  {
                    "type": "null"
                  }
                ]
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Validityperiods"
        },
        "removePropagationsOnEntityDelete": {
          "anyOf": [
            {
              "type": "boolean"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Removepropagationsonentitydelete"
        }
      },
      "title": "AtlasClassification",
      "type": "object"
    },
    "AtlasTermAssignmentHeader": {
      "description": "The term, the assignment's relationship and how it was made (``glossary.relations``).\n\nAtlas writes it with ``@AtlasJSON``, ``NON_EMPTY``: null fields and empty strings are left out, but the\n``int`` ``confidence`` is always written.",
      "properties": {
        "termGuid": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Termguid"
        },
        "relationGuid": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Relationguid"
        },
        "description": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Description"
        },
        "displayText": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Displaytext"
        },
        "expression": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Expression"
        },
        "createdBy": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Createdby"
        },
        "steward": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Steward"
        },
        "source": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Source"
        },
        "confidence": {
          "$ref": "#/$defs/JavaInt",
          "default": 0
        },
        "status": {
          "anyOf": [
            {
              "$ref": "#/$defs/AtlasTermAssignmentStatus"
            },
            {
              "type": "null"
            }
          ],
          "default": null
        },
        "qualifiedName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Qualifiedname"
        }
      },
      "title": "AtlasTermAssignmentHeader",
      "type": "object"
    },
    "AtlasTermAssignmentStatus": {
      "description": "The status of a term assignment, written by its Java name (``glossary.enums.AtlasTermAssignmentStatus``).",
      "enum": [
        "DISCOVERED",
        "PROPOSED",
        "IMPORTED",
        "VALIDATED",
        "DEPRECATED",
        "OBSOLETE",
        "OTHER"
      ],
      "title": "AtlasTermAssignmentStatus",
      "type": "string"
    },
    "BodyGuid": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ]
    },
    "EntityStatus": {
      "description": "Whether an entity is active, soft-deleted or purged (``AtlasEntity.Status``).",
      "enum": [
        "ACTIVE",
        "DELETED",
        "PURGED"
      ],
      "title": "EntityStatus",
      "type": "string"
    },
    "JavaInt": {
      "type": "integer"
    },
    "OptionalNameSet": {
      "anyOf": [
        {
          "items": {
            "type": "string"
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ]
    },
    "TimeBoundary": {
      "description": "A period in which a classification applies; the times are strings in ``TIME_FORMAT``.\n\n``timeZone`` is a Java time zone id, or null for the server's local time.",
      "properties": {
        "startTime": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Starttime"
        },
        "endTime": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Endtime"
        },
        "timeZone": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Timezone"
        }
      },
      "title": "TimeBoundary",
      "type": "object"
    },
    "Timestamp": {
      "format": "date-time",
      "type": "string"
    }
  },
  "description": "An entity: a struct with a GUID, a status, audit fields, relationships, classifications and labels.\n\nRead with the defaults of Java's no-argument constructor, whose ``init()`` assigns a temporary GUID and\nclears ``status`` (ENT-04). ``isProxy`` is read under that name and written as ``proxy`` (ENT-05).",
  "properties": {
    "typeName": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Typename"
    },
    "attributes": {
      "anyOf": [
        {
          "additionalProperties": true,
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Attributes"
    },
    "guid": {
      "$ref": "#/$defs/BodyGuid"
    },
    "homeId": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Homeid"
    },
    "isProxy": {
      "anyOf": [
        {
          "type": "boolean"
        },
        {
          "type": "null"
        }
      ],
      "default": false,
      "title": "Isproxy"
    },
    "isIncomplete": {
      "anyOf": [
        {
          "type": "boolean"
        },
        {
          "type": "null"
        }
      ],
      "default": false,
      "title": "Isincomplete"
    },
    "provenanceType": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "default": 0,
      "title": "Provenancetype"
    },
    "status": {
      "anyOf": [
        {
          "$ref": "#/$defs/EntityStatus"
        },
        {
          "type": "null"
        }
      ],
      "default": null
    },
    "createdBy": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Createdby"
    },
    "updatedBy": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Updatedby"
    },
    "createTime": {
      "anyOf": [
        {
          "$ref": "#/$defs/Timestamp"
        },
        {
          "type": "null"
        }
      ],
      "default": null
    },
    "updateTime": {
      "anyOf": [
        {
          "$ref": "#/$defs/Timestamp"
        },
        {
          "type": "null"
        }
      ],
      "default": null
    },
    "version": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "default": 0,
      "title": "Version"
    },
    "relationshipAttributes": {
      "anyOf": [
        {
          "additionalProperties": true,
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Relationshipattributes"
    },
    "classifications": {
      "anyOf": [
        {
          "items": {
            "$ref": "#/$defs/AtlasClassification"
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Classifications"
    },
    "meanings": {
      "anyOf": [
        {
          "items": {
            "$ref": "#/$defs/AtlasTermAssignmentHeader"
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Meanings"
    },
    "customAttributes": {
      "anyOf": [
        {
          "additionalProperties": {
            "type": "string"
          },
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Customattributes"
    },
    "businessAttributes": {
      "anyOf": [
        {
          "additionalProperties": {
            "additionalProperties": true,
            "type": "object"
          },
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Businessattributes"
    },
    "labels": {
      "$ref": "#/$defs/OptionalNameSet",
      "default": null
    },
    "pendingTasks": {
      "$ref": "#/$defs/OptionalNameSet",
      "default": null
    }
  },
  "title": "AtlasEntity",
  "type": "object"
}
```

Fields:

- **`type_name`** ( `str | None` , default: `None` ) –
- **`attributes`** ( `dict[str, Any] | None` , default: `None` ) –
- **`guid`** ( `BodyGuid` , default: *required* ) –
- **`home_id`** ( `str | None` , default: `None` ) –
- **`is_proxy` ( serialization alias: `proxy` )** ( `bool | None` , default: `False` ) –
- **`is_incomplete`** ( `bool | None` , default: `False` ) –
- **`provenance_type`** ( `int | None` , default: `0` ) –
- **`status`** ( `EntityStatus | None` , default: `None` ) –
- **`created_by`** ( `str | None` , default: `None` ) –
- **`updated_by`** ( `str | None` , default: `None` ) –
- **`create_time`** ( `Timestamp | None` , default: `None` ) –
- **`update_time`** ( `Timestamp | None` , default: `None` ) –
- **`version`** ( `int | None` , default: `0` ) –
- **`relationship_attributes`** ( `dict[str, Any] | None` , default: `None` ) –
- **`classifications`** ( `list[AtlasClassification] | None` , default: `None` ) –
- **`meanings`** ( `list[AtlasTermAssignmentHeader] | None` , default: `None` ) –
- **`custom_attributes`** ( `dict[str, str] | None` , default: `None` ) –
- **`business_attributes`** ( `dict[str, dict[str, Any]] | None` , default: `None` ) –
- **`labels`** ( `OptionalNameSet` , default: `None` ) –
- **`pending_tasks`** ( `OptionalNameSet` , default: `None` ) –

#### attributes

```
attributes: dict[str, Any] | None = None
```

#### business\_attributes

```
business_attributes: dict[str, dict[str, Any]] | None = None
```

#### classifications

```
classifications: list[AtlasClassification] | None = None
```

#### create\_time

```
create_time: Timestamp | None = None
```

#### created\_by

```
created_by: str | None = None
```

#### custom\_attributes

```
custom_attributes: dict[str, str] | None = None
```

#### guid

```
guid: BodyGuid
```

#### home\_id

```
home_id: str | None = None
```

#### is\_incomplete

```
is_incomplete: bool | None = False
```

#### is\_proxy

```
is_proxy: bool | None = False
```

- Output / Serialization alias: `proxy`

#### labels

```
labels: OptionalNameSet = None
```

#### meanings

```
meanings: list[AtlasTermAssignmentHeader] | None = None
```

#### model\_config

```
model_config = ConfigDict(
    alias_generator=to_camel,
    validate_by_alias=True,
    validate_by_name=True,
    validate_assignment=True,
    extra="ignore",
    coerce_numbers_to_str=True,
)
```

#### pending\_tasks

```
pending_tasks: OptionalNameSet = None
```

#### provenance\_type

```
provenance_type: int | None = 0
```

#### relationship\_attributes

```
relationship_attributes: dict[str, Any] | None = None
```

#### status

```
status: EntityStatus | None = None
```

#### type\_name

```
type_name: str | None = None
```

#### update\_time

```
update_time: Timestamp | None = None
```

#### updated\_by

```
updated_by: str | None = None
```

#### version

```
version: int | None = 0
```

#### add\_classifications

```
add_classifications(classifications: list[AtlasClassification]) -> None
```

Append classifications, creating the list.

#### add\_meaning

```
add_meaning(meaning: AtlasTermAssignmentHeader) -> None
```

Append a meaning, creating the list.

#### from\_map

```
from_map(values: Mapping[str, Any]) -> Self
```

`AtlasStruct(Map)`: `typeName`, and `attributes` or, without an `attributes` map, the whole map.

Not how a body is read, which is Jackson's (ENT-02); Atlas's code makes structs from maps (VAL-14).

#### get\_attribute

```
get_attribute(name: str) -> Any
```

The value of attribute `name`, or None.

#### get\_business\_attribute

```
get_business_attribute(business_metadata: str, name: str) -> Any
```

The value of attribute `name` of business metadata `business_metadata`, or None.

#### get\_relationship\_attribute

```
get_relationship_attribute(name: str) -> Any
```

The value of relationship attribute `name`, or None.

#### has\_attribute

```
has_attribute(name: str) -> bool
```

Whether attribute `name` is present, even with a null value.

#### has\_relationship\_attribute

```
has_relationship_attribute(name: str) -> bool
```

Whether relationship attribute `name` is present, even with a null value.

#### remove\_attribute

```
remove_attribute(name: str) -> Any
```

Remove attribute `name` and return its value, or None.

#### set\_attribute

```
set_attribute(name: str, value: Any) -> None
```

Set attribute `name`, creating the attributes when there are none.

#### set\_business\_attribute

```
set_business_attribute(business_metadata: str, name: str, value: Any) -> None
```

Set attribute `name` of business metadata `business_metadata`, creating the maps it needs.

#### set\_relationship\_attribute

```
set_relationship_attribute(name: str, value: Any) -> None
```

Set relationship attribute `name`, creating the map when there is none.

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

### next\_internal\_id

```
next_internal_id() -> str
```

A new temporary GUID: `-` and a number counted up from the clock (`AtlasEntity.nextInternalId`, ENT-04).

A client names entities it has not created yet by such GUIDs; the store replaces them on creation.

## aurelius\_atlas\_model.instance.entity\_status

`AtlasEntity.Status`: the life-cycle state of an entity (ENT-09).

Classes:

- **`EntityStatus`** –

  Whether an entity is active, soft-deleted or purged (`AtlasEntity.Status`).

### EntityStatus

Bases: `StrEnum`

Whether an entity is active, soft-deleted or purged (`AtlasEntity.Status`).

Attributes:

- **`ACTIVE`** –
- **`DELETED`** –
- **`PURGED`** –

#### ACTIVE

```
ACTIVE = 'ACTIVE'
```

#### DELETED

```
DELETED = 'DELETED'
```

#### PURGED

```
PURGED = 'PURGED'
```

## aurelius\_atlas\_model.instance.entity\_ext\_info

`AtlasEntity.AtlasEntityExtInfo`: the entities a request or response refers to, by GUID (ENT-10).

Classes:

- **`AtlasEntityExtInfo`** –

  `referredEntities`: the entities that the main entity or entities refer to, by their GUIDs.

### AtlasEntityExtInfo

Bases: `AtlasModel`

`referredEntities`: the entities that the main entity or entities refer to, by their GUIDs.

**Show JSON schema:**

```
{
  "$defs": {
    "AtlasClassification": {
      "description": "An instance of a classification type attached to an entity.\n\n``propagate`` is written once: Java's ``getPropagate`` and ``isPropagate`` name the same property.",
      "properties": {
        "typeName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Typename"
        },
        "attributes": {
          "anyOf": [
            {
              "additionalProperties": true,
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Attributes"
        },
        "entityGuid": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Entityguid"
        },
        "entityStatus": {
          "anyOf": [
            {
              "$ref": "#/$defs/EntityStatus"
            },
            {
              "type": "null"
            }
          ],
          "default": "ACTIVE"
        },
        "propagate": {
          "anyOf": [
            {
              "type": "boolean"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Propagate"
        },
        "validityPeriods": {
          "anyOf": [
            {
              "items": {
                "anyOf": [
                  {
                    "$ref": "#/$defs/TimeBoundary"
                  },
                  {
                    "type": "null"
                  }
                ]
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Validityperiods"
        },
        "removePropagationsOnEntityDelete": {
          "anyOf": [
            {
              "type": "boolean"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Removepropagationsonentitydelete"
        }
      },
      "title": "AtlasClassification",
      "type": "object"
    },
    "AtlasEntity": {
      "description": "An entity: a struct with a GUID, a status, audit fields, relationships, classifications and labels.\n\nRead with the defaults of Java's no-argument constructor, whose ``init()`` assigns a temporary GUID and\nclears ``status`` (ENT-04). ``isProxy`` is read under that name and written as ``proxy`` (ENT-05).",
      "properties": {
        "typeName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Typename"
        },
        "attributes": {
          "anyOf": [
            {
              "additionalProperties": true,
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Attributes"
        },
        "guid": {
          "$ref": "#/$defs/BodyGuid"
        },
        "homeId": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Homeid"
        },
        "isProxy": {
          "anyOf": [
            {
              "type": "boolean"
            },
            {
              "type": "null"
            }
          ],
          "default": false,
          "title": "Isproxy"
        },
        "isIncomplete": {
          "anyOf": [
            {
              "type": "boolean"
            },
            {
              "type": "null"
            }
          ],
          "default": false,
          "title": "Isincomplete"
        },
        "provenanceType": {
          "anyOf": [
            {
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "default": 0,
          "title": "Provenancetype"
        },
        "status": {
          "anyOf": [
            {
              "$ref": "#/$defs/EntityStatus"
            },
            {
              "type": "null"
            }
          ],
          "default": null
        },
        "createdBy": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Createdby"
        },
        "updatedBy": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Updatedby"
        },
        "createTime": {
          "anyOf": [
            {
              "$ref": "#/$defs/Timestamp"
            },
            {
              "type": "null"
            }
          ],
          "default": null
        },
        "updateTime": {
          "anyOf": [
            {
              "$ref": "#/$defs/Timestamp"
            },
            {
              "type": "null"
            }
          ],
          "default": null
        },
        "version": {
          "anyOf": [
            {
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "default": 0,
          "title": "Version"
        },
        "relationshipAttributes": {
          "anyOf": [
            {
              "additionalProperties": true,
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Relationshipattributes"
        },
        "classifications": {
          "anyOf": [
            {
              "items": {
                "$ref": "#/$defs/AtlasClassification"
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Classifications"
        },
        "meanings": {
          "anyOf": [
            {
              "items": {
                "$ref": "#/$defs/AtlasTermAssignmentHeader"
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Meanings"
        },
        "customAttributes": {
          "anyOf": [
            {
              "additionalProperties": {
                "type": "string"
              },
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Customattributes"
        },
        "businessAttributes": {
          "anyOf": [
            {
              "additionalProperties": {
                "additionalProperties": true,
                "type": "object"
              },
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Businessattributes"
        },
        "labels": {
          "$ref": "#/$defs/OptionalNameSet",
          "default": null
        },
        "pendingTasks": {
          "$ref": "#/$defs/OptionalNameSet",
          "default": null
        }
      },
      "title": "AtlasEntity",
      "type": "object"
    },
    "AtlasTermAssignmentHeader": {
      "description": "The term, the assignment's relationship and how it was made (``glossary.relations``).\n\nAtlas writes it with ``@AtlasJSON``, ``NON_EMPTY``: null fields and empty strings are left out, but the\n``int`` ``confidence`` is always written.",
      "properties": {
        "termGuid": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Termguid"
        },
        "relationGuid": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Relationguid"
        },
        "description": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Description"
        },
        "displayText": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Displaytext"
        },
        "expression": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Expression"
        },
        "createdBy": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Createdby"
        },
        "steward": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Steward"
        },
        "source": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Source"
        },
        "confidence": {
          "$ref": "#/$defs/JavaInt",
          "default": 0
        },
        "status": {
          "anyOf": [
            {
              "$ref": "#/$defs/AtlasTermAssignmentStatus"
            },
            {
              "type": "null"
            }
          ],
          "default": null
        },
        "qualifiedName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Qualifiedname"
        }
      },
      "title": "AtlasTermAssignmentHeader",
      "type": "object"
    },
    "AtlasTermAssignmentStatus": {
      "description": "The status of a term assignment, written by its Java name (``glossary.enums.AtlasTermAssignmentStatus``).",
      "enum": [
        "DISCOVERED",
        "PROPOSED",
        "IMPORTED",
        "VALIDATED",
        "DEPRECATED",
        "OBSOLETE",
        "OTHER"
      ],
      "title": "AtlasTermAssignmentStatus",
      "type": "string"
    },
    "BodyGuid": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ]
    },
    "BodyGuidText": {
      "type": "string"
    },
    "EntityStatus": {
      "description": "Whether an entity is active, soft-deleted or purged (``AtlasEntity.Status``).",
      "enum": [
        "ACTIVE",
        "DELETED",
        "PURGED"
      ],
      "title": "EntityStatus",
      "type": "string"
    },
    "JavaInt": {
      "type": "integer"
    },
    "OptionalNameSet": {
      "anyOf": [
        {
          "items": {
            "type": "string"
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ]
    },
    "TimeBoundary": {
      "description": "A period in which a classification applies; the times are strings in ``TIME_FORMAT``.\n\n``timeZone`` is a Java time zone id, or null for the server's local time.",
      "properties": {
        "startTime": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Starttime"
        },
        "endTime": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Endtime"
        },
        "timeZone": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Timezone"
        }
      },
      "title": "TimeBoundary",
      "type": "object"
    },
    "Timestamp": {
      "format": "date-time",
      "type": "string"
    }
  },
  "description": "``referredEntities``: the entities that the main entity or entities refer to, by their GUIDs.",
  "properties": {
    "referredEntities": {
      "anyOf": [
        {
          "additionalProperties": {
            "$ref": "#/$defs/AtlasEntity"
          },
          "propertyNames": {
            "$ref": "#/$defs/BodyGuidText"
          },
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Referredentities"
    }
  },
  "title": "AtlasEntityExtInfo",
  "type": "object"
}
```

Fields:

- **`referred_entities`** ( `dict[BodyGuidText, AtlasEntity] | None` , default: `None` ) –

#### model\_config

```
model_config = ConfigDict(
    alias_generator=to_camel,
    validate_by_alias=True,
    validate_by_name=True,
    validate_assignment=True,
    extra="ignore",
    coerce_numbers_to_str=True,
)
```

#### referred\_entities

```
referred_entities: dict[BodyGuidText, AtlasEntity] | None = None
```

#### add\_referred\_entity

```
add_referred_entity(entity: AtlasEntity) -> None
```

Refer to `entity` under its own GUID (`addReferredEntity(AtlasEntity)`).

#### add\_referred\_entity\_as

```
add_referred_entity_as(guid: str | None, entity: AtlasEntity) -> None
```

Refer to `entity` under `guid`; without a GUID nothing is added, but the map is still created.

#### compact

```
compact() -> None
```

Remove referred entities that are also main entities; there are none here.

#### get\_entity

```
get_entity(guid: str | None) -> AtlasEntity | None
```

The entity with `guid` among those this holds; here, the referred ones.

#### get\_referred\_entity

```
get_referred_entity(guid: str | None) -> AtlasEntity | None
```

The referred entity with `guid`, or None.

#### has\_entity

```
has_entity(guid: str | None) -> bool
```

Whether this holds an entity with `guid`.

#### remove\_entity

```
remove_entity(guid: str | None) -> AtlasEntity | None
```

Remove and return the referred entity with `guid`, or None.

#### remove\_referred\_entity

```
remove_referred_entity(guid: str | None) -> AtlasEntity | None
```

Remove and return the referred entity with `guid`, or None.

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

#### update\_entity\_guid

```
update_entity_guid(old_guid: str, new_guid: str) -> None
```

Give the entity with `old_guid` the GUID `new_guid`; a referred one is moved to it in the map.

## aurelius\_atlas\_model.instance.entity\_with\_ext\_info

`AtlasEntity.AtlasEntityWithExtInfo`: one entity and the entities it refers to (ENT-10).

Classes:

- **`AtlasEntityWithExtInfo`** –

  The body of a single-entity read or write: `entity` and `referredEntities`.

### AtlasEntityWithExtInfo

Bases: `AtlasEntityExtInfo`

The body of a single-entity read or write: `entity` and `referredEntities`.

**Show JSON schema:**

```
{
  "$defs": {
    "AtlasClassification": {
      "description": "An instance of a classification type attached to an entity.\n\n``propagate`` is written once: Java's ``getPropagate`` and ``isPropagate`` name the same property.",
      "properties": {
        "typeName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Typename"
        },
        "attributes": {
          "anyOf": [
            {
              "additionalProperties": true,
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Attributes"
        },
        "entityGuid": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Entityguid"
        },
        "entityStatus": {
          "anyOf": [
            {
              "$ref": "#/$defs/EntityStatus"
            },
            {
              "type": "null"
            }
          ],
          "default": "ACTIVE"
        },
        "propagate": {
          "anyOf": [
            {
              "type": "boolean"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Propagate"
        },
        "validityPeriods": {
          "anyOf": [
            {
              "items": {
                "anyOf": [
                  {
                    "$ref": "#/$defs/TimeBoundary"
                  },
                  {
                    "type": "null"
                  }
                ]
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Validityperiods"
        },
        "removePropagationsOnEntityDelete": {
          "anyOf": [
            {
              "type": "boolean"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Removepropagationsonentitydelete"
        }
      },
      "title": "AtlasClassification",
      "type": "object"
    },
    "AtlasEntity": {
      "description": "An entity: a struct with a GUID, a status, audit fields, relationships, classifications and labels.\n\nRead with the defaults of Java's no-argument constructor, whose ``init()`` assigns a temporary GUID and\nclears ``status`` (ENT-04). ``isProxy`` is read under that name and written as ``proxy`` (ENT-05).",
      "properties": {
        "typeName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Typename"
        },
        "attributes": {
          "anyOf": [
            {
              "additionalProperties": true,
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Attributes"
        },
        "guid": {
          "$ref": "#/$defs/BodyGuid"
        },
        "homeId": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Homeid"
        },
        "isProxy": {
          "anyOf": [
            {
              "type": "boolean"
            },
            {
              "type": "null"
            }
          ],
          "default": false,
          "title": "Isproxy"
        },
        "isIncomplete": {
          "anyOf": [
            {
              "type": "boolean"
            },
            {
              "type": "null"
            }
          ],
          "default": false,
          "title": "Isincomplete"
        },
        "provenanceType": {
          "anyOf": [
            {
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "default": 0,
          "title": "Provenancetype"
        },
        "status": {
          "anyOf": [
            {
              "$ref": "#/$defs/EntityStatus"
            },
            {
              "type": "null"
            }
          ],
          "default": null
        },
        "createdBy": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Createdby"
        },
        "updatedBy": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Updatedby"
        },
        "createTime": {
          "anyOf": [
            {
              "$ref": "#/$defs/Timestamp"
            },
            {
              "type": "null"
            }
          ],
          "default": null
        },
        "updateTime": {
          "anyOf": [
            {
              "$ref": "#/$defs/Timestamp"
            },
            {
              "type": "null"
            }
          ],
          "default": null
        },
        "version": {
          "anyOf": [
            {
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "default": 0,
          "title": "Version"
        },
        "relationshipAttributes": {
          "anyOf": [
            {
              "additionalProperties": true,
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Relationshipattributes"
        },
        "classifications": {
          "anyOf": [
            {
              "items": {
                "$ref": "#/$defs/AtlasClassification"
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Classifications"
        },
        "meanings": {
          "anyOf": [
            {
              "items": {
                "$ref": "#/$defs/AtlasTermAssignmentHeader"
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Meanings"
        },
        "customAttributes": {
          "anyOf": [
            {
              "additionalProperties": {
                "type": "string"
              },
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Customattributes"
        },
        "businessAttributes": {
          "anyOf": [
            {
              "additionalProperties": {
                "additionalProperties": true,
                "type": "object"
              },
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Businessattributes"
        },
        "labels": {
          "$ref": "#/$defs/OptionalNameSet",
          "default": null
        },
        "pendingTasks": {
          "$ref": "#/$defs/OptionalNameSet",
          "default": null
        }
      },
      "title": "AtlasEntity",
      "type": "object"
    },
    "AtlasTermAssignmentHeader": {
      "description": "The term, the assignment's relationship and how it was made (``glossary.relations``).\n\nAtlas writes it with ``@AtlasJSON``, ``NON_EMPTY``: null fields and empty strings are left out, but the\n``int`` ``confidence`` is always written.",
      "properties": {
        "termGuid": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Termguid"
        },
        "relationGuid": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Relationguid"
        },
        "description": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Description"
        },
        "displayText": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Displaytext"
        },
        "expression": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Expression"
        },
        "createdBy": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Createdby"
        },
        "steward": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Steward"
        },
        "source": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Source"
        },
        "confidence": {
          "$ref": "#/$defs/JavaInt",
          "default": 0
        },
        "status": {
          "anyOf": [
            {
              "$ref": "#/$defs/AtlasTermAssignmentStatus"
            },
            {
              "type": "null"
            }
          ],
          "default": null
        },
        "qualifiedName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Qualifiedname"
        }
      },
      "title": "AtlasTermAssignmentHeader",
      "type": "object"
    },
    "AtlasTermAssignmentStatus": {
      "description": "The status of a term assignment, written by its Java name (``glossary.enums.AtlasTermAssignmentStatus``).",
      "enum": [
        "DISCOVERED",
        "PROPOSED",
        "IMPORTED",
        "VALIDATED",
        "DEPRECATED",
        "OBSOLETE",
        "OTHER"
      ],
      "title": "AtlasTermAssignmentStatus",
      "type": "string"
    },
    "BodyGuid": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ]
    },
    "BodyGuidText": {
      "type": "string"
    },
    "EntityStatus": {
      "description": "Whether an entity is active, soft-deleted or purged (``AtlasEntity.Status``).",
      "enum": [
        "ACTIVE",
        "DELETED",
        "PURGED"
      ],
      "title": "EntityStatus",
      "type": "string"
    },
    "JavaInt": {
      "type": "integer"
    },
    "OptionalNameSet": {
      "anyOf": [
        {
          "items": {
            "type": "string"
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ]
    },
    "TimeBoundary": {
      "description": "A period in which a classification applies; the times are strings in ``TIME_FORMAT``.\n\n``timeZone`` is a Java time zone id, or null for the server's local time.",
      "properties": {
        "startTime": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Starttime"
        },
        "endTime": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Endtime"
        },
        "timeZone": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Timezone"
        }
      },
      "title": "TimeBoundary",
      "type": "object"
    },
    "Timestamp": {
      "format": "date-time",
      "type": "string"
    }
  },
  "description": "The body of a single-entity read or write: ``entity`` and ``referredEntities``.",
  "properties": {
    "referredEntities": {
      "anyOf": [
        {
          "additionalProperties": {
            "$ref": "#/$defs/AtlasEntity"
          },
          "propertyNames": {
            "$ref": "#/$defs/BodyGuidText"
          },
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Referredentities"
    },
    "entity": {
      "anyOf": [
        {
          "$ref": "#/$defs/AtlasEntity"
        },
        {
          "type": "null"
        }
      ],
      "default": null
    }
  },
  "title": "AtlasEntityWithExtInfo",
  "type": "object"
}
```

Fields:

- **`referred_entities`** ( `dict[BodyGuidText, AtlasEntity] | None` , default: `None` ) –
- **`entity`** ( `AtlasEntity | None` , default: `None` ) –

#### entity

```
entity: AtlasEntity | None = None
```

#### model\_config

```
model_config = ConfigDict(
    alias_generator=to_camel,
    validate_by_alias=True,
    validate_by_name=True,
    validate_assignment=True,
    extra="ignore",
    coerce_numbers_to_str=True,
)
```

#### referred\_entities

```
referred_entities: dict[BodyGuidText, AtlasEntity] | None = None
```

#### add\_referred\_entity

```
add_referred_entity(entity: AtlasEntity) -> None
```

Refer to `entity` under its own GUID (`addReferredEntity(AtlasEntity)`).

#### add\_referred\_entity\_as

```
add_referred_entity_as(guid: str | None, entity: AtlasEntity) -> None
```

Refer to `entity` under `guid`; without a GUID nothing is added, but the map is still created.

#### compact

```
compact() -> None
```

Remove the main entity from the referred entities.

#### get\_entity

```
get_entity(guid: str | None) -> AtlasEntity | None
```

The referred entity with `guid`, else the main entity when it has that GUID.

#### get\_referred\_entity

```
get_referred_entity(guid: str | None) -> AtlasEntity | None
```

The referred entity with `guid`, or None.

#### has\_entity

```
has_entity(guid: str | None) -> bool
```

Whether this holds an entity with `guid`.

#### remove\_entity

```
remove_entity(guid: str | None) -> AtlasEntity | None
```

Remove and return the referred entity with `guid`, or None.

#### remove\_referred\_entity

```
remove_referred_entity(guid: str | None) -> AtlasEntity | None
```

Remove and return the referred entity with `guid`, or None.

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

#### update\_entity\_guid

```
update_entity_guid(old_guid: str, new_guid: str) -> None
```

Give the entity with `old_guid` the GUID `new_guid`; a referred one is moved to it in the map.

## aurelius\_atlas\_model.instance.entities\_with\_ext\_info

`AtlasEntity.AtlasEntitiesWithExtInfo`: several entities and the entities they refer to (ENT-10).

Classes:

- **`AtlasEntitiesWithExtInfo`** –

  The body of a bulk read or write: `entities` and `referredEntities`.

### AtlasEntitiesWithExtInfo

Bases: `AtlasEntityExtInfo`

The body of a bulk read or write: `entities` and `referredEntities`.

**Show JSON schema:**

```
{
  "$defs": {
    "AtlasClassification": {
      "description": "An instance of a classification type attached to an entity.\n\n``propagate`` is written once: Java's ``getPropagate`` and ``isPropagate`` name the same property.",
      "properties": {
        "typeName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Typename"
        },
        "attributes": {
          "anyOf": [
            {
              "additionalProperties": true,
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Attributes"
        },
        "entityGuid": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Entityguid"
        },
        "entityStatus": {
          "anyOf": [
            {
              "$ref": "#/$defs/EntityStatus"
            },
            {
              "type": "null"
            }
          ],
          "default": "ACTIVE"
        },
        "propagate": {
          "anyOf": [
            {
              "type": "boolean"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Propagate"
        },
        "validityPeriods": {
          "anyOf": [
            {
              "items": {
                "anyOf": [
                  {
                    "$ref": "#/$defs/TimeBoundary"
                  },
                  {
                    "type": "null"
                  }
                ]
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Validityperiods"
        },
        "removePropagationsOnEntityDelete": {
          "anyOf": [
            {
              "type": "boolean"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Removepropagationsonentitydelete"
        }
      },
      "title": "AtlasClassification",
      "type": "object"
    },
    "AtlasEntity": {
      "description": "An entity: a struct with a GUID, a status, audit fields, relationships, classifications and labels.\n\nRead with the defaults of Java's no-argument constructor, whose ``init()`` assigns a temporary GUID and\nclears ``status`` (ENT-04). ``isProxy`` is read under that name and written as ``proxy`` (ENT-05).",
      "properties": {
        "typeName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Typename"
        },
        "attributes": {
          "anyOf": [
            {
              "additionalProperties": true,
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Attributes"
        },
        "guid": {
          "$ref": "#/$defs/BodyGuid"
        },
        "homeId": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Homeid"
        },
        "isProxy": {
          "anyOf": [
            {
              "type": "boolean"
            },
            {
              "type": "null"
            }
          ],
          "default": false,
          "title": "Isproxy"
        },
        "isIncomplete": {
          "anyOf": [
            {
              "type": "boolean"
            },
            {
              "type": "null"
            }
          ],
          "default": false,
          "title": "Isincomplete"
        },
        "provenanceType": {
          "anyOf": [
            {
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "default": 0,
          "title": "Provenancetype"
        },
        "status": {
          "anyOf": [
            {
              "$ref": "#/$defs/EntityStatus"
            },
            {
              "type": "null"
            }
          ],
          "default": null
        },
        "createdBy": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Createdby"
        },
        "updatedBy": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Updatedby"
        },
        "createTime": {
          "anyOf": [
            {
              "$ref": "#/$defs/Timestamp"
            },
            {
              "type": "null"
            }
          ],
          "default": null
        },
        "updateTime": {
          "anyOf": [
            {
              "$ref": "#/$defs/Timestamp"
            },
            {
              "type": "null"
            }
          ],
          "default": null
        },
        "version": {
          "anyOf": [
            {
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "default": 0,
          "title": "Version"
        },
        "relationshipAttributes": {
          "anyOf": [
            {
              "additionalProperties": true,
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Relationshipattributes"
        },
        "classifications": {
          "anyOf": [
            {
              "items": {
                "$ref": "#/$defs/AtlasClassification"
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Classifications"
        },
        "meanings": {
          "anyOf": [
            {
              "items": {
                "$ref": "#/$defs/AtlasTermAssignmentHeader"
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Meanings"
        },
        "customAttributes": {
          "anyOf": [
            {
              "additionalProperties": {
                "type": "string"
              },
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Customattributes"
        },
        "businessAttributes": {
          "anyOf": [
            {
              "additionalProperties": {
                "additionalProperties": true,
                "type": "object"
              },
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Businessattributes"
        },
        "labels": {
          "$ref": "#/$defs/OptionalNameSet",
          "default": null
        },
        "pendingTasks": {
          "$ref": "#/$defs/OptionalNameSet",
          "default": null
        }
      },
      "title": "AtlasEntity",
      "type": "object"
    },
    "AtlasTermAssignmentHeader": {
      "description": "The term, the assignment's relationship and how it was made (``glossary.relations``).\n\nAtlas writes it with ``@AtlasJSON``, ``NON_EMPTY``: null fields and empty strings are left out, but the\n``int`` ``confidence`` is always written.",
      "properties": {
        "termGuid": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Termguid"
        },
        "relationGuid": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Relationguid"
        },
        "description": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Description"
        },
        "displayText": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Displaytext"
        },
        "expression": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Expression"
        },
        "createdBy": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Createdby"
        },
        "steward": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Steward"
        },
        "source": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Source"
        },
        "confidence": {
          "$ref": "#/$defs/JavaInt",
          "default": 0
        },
        "status": {
          "anyOf": [
            {
              "$ref": "#/$defs/AtlasTermAssignmentStatus"
            },
            {
              "type": "null"
            }
          ],
          "default": null
        },
        "qualifiedName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Qualifiedname"
        }
      },
      "title": "AtlasTermAssignmentHeader",
      "type": "object"
    },
    "AtlasTermAssignmentStatus": {
      "description": "The status of a term assignment, written by its Java name (``glossary.enums.AtlasTermAssignmentStatus``).",
      "enum": [
        "DISCOVERED",
        "PROPOSED",
        "IMPORTED",
        "VALIDATED",
        "DEPRECATED",
        "OBSOLETE",
        "OTHER"
      ],
      "title": "AtlasTermAssignmentStatus",
      "type": "string"
    },
    "BodyGuid": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ]
    },
    "BodyGuidText": {
      "type": "string"
    },
    "EntityStatus": {
      "description": "Whether an entity is active, soft-deleted or purged (``AtlasEntity.Status``).",
      "enum": [
        "ACTIVE",
        "DELETED",
        "PURGED"
      ],
      "title": "EntityStatus",
      "type": "string"
    },
    "JavaInt": {
      "type": "integer"
    },
    "OptionalNameSet": {
      "anyOf": [
        {
          "items": {
            "type": "string"
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ]
    },
    "TimeBoundary": {
      "description": "A period in which a classification applies; the times are strings in ``TIME_FORMAT``.\n\n``timeZone`` is a Java time zone id, or null for the server's local time.",
      "properties": {
        "startTime": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Starttime"
        },
        "endTime": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Endtime"
        },
        "timeZone": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Timezone"
        }
      },
      "title": "TimeBoundary",
      "type": "object"
    },
    "Timestamp": {
      "format": "date-time",
      "type": "string"
    }
  },
  "description": "The body of a bulk read or write: ``entities`` and ``referredEntities``.",
  "properties": {
    "referredEntities": {
      "anyOf": [
        {
          "additionalProperties": {
            "$ref": "#/$defs/AtlasEntity"
          },
          "propertyNames": {
            "$ref": "#/$defs/BodyGuidText"
          },
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Referredentities"
    },
    "entities": {
      "anyOf": [
        {
          "items": {
            "$ref": "#/$defs/AtlasEntity"
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Entities"
    }
  },
  "title": "AtlasEntitiesWithExtInfo",
  "type": "object"
}
```

Fields:

- **`referred_entities`** ( `dict[BodyGuidText, AtlasEntity] | None` , default: `None` ) –
- **`entities`** ( `list[AtlasEntity] | None` , default: `None` ) –

#### entities

```
entities: list[AtlasEntity] | None = None
```

#### model\_config

```
model_config = ConfigDict(
    alias_generator=to_camel,
    validate_by_alias=True,
    validate_by_name=True,
    validate_assignment=True,
    extra="ignore",
    coerce_numbers_to_str=True,
)
```

#### referred\_entities

```
referred_entities: dict[BodyGuidText, AtlasEntity] | None = None
```

#### add\_entity

```
add_entity(entity: AtlasEntity) -> None
```

Append a main entity, creating the list.

#### add\_referred\_entity

```
add_referred_entity(entity: AtlasEntity) -> None
```

Refer to `entity` under its own GUID (`addReferredEntity(AtlasEntity)`).

#### add\_referred\_entity\_as

```
add_referred_entity_as(guid: str | None, entity: AtlasEntity) -> None
```

Refer to `entity` under `guid`; without a GUID nothing is added, but the map is still created.

#### compact

```
compact() -> None
```

Remove the main entities from the referred entities.

#### get\_entity

```
get_entity(guid: str | None) -> AtlasEntity | None
```

The referred entity with `guid`, else the first main entity with that GUID.

#### get\_referred\_entity

```
get_referred_entity(guid: str | None) -> AtlasEntity | None
```

The referred entity with `guid`, or None.

#### has\_entity

```
has_entity(guid: str | None) -> bool
```

Whether this holds an entity with `guid`.

#### remove\_entity

```
remove_entity(guid: str | None) -> AtlasEntity | None
```

```
remove_entity(guid: AtlasEntity) -> None
```

```
remove_entity(guid: str | AtlasEntity | None) -> AtlasEntity | None
```

Remove a referred entity by GUID, or the first main entity equal to an entity (Java's two overloads).

#### remove\_referred\_entity

```
remove_referred_entity(guid: str | None) -> AtlasEntity | None
```

Remove and return the referred entity with `guid`, or None.

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

#### update\_entity\_guid

```
update_entity_guid(old_guid: str, new_guid: str) -> None
```

Give the entity with `old_guid` the GUID `new_guid`; a referred one is moved to it in the map.

## aurelius\_atlas\_model.instance.object\_id

`AtlasObjectId`: a reference to an entity, by GUID or by type and unique attributes (ENT-11).

Classes:

- **`AtlasObjectId`** –

  An entity reference: its GUID, or its type name and the unique attribute values that identify it.

### AtlasObjectId

Bases: `AtlasModel`

An entity reference: its GUID, or its type name and the unique attribute values that identify it.

**Show JSON schema:**

```
{
  "$defs": {
    "BodyGuid": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ]
    }
  },
  "description": "An entity reference: its GUID, or its type name and the unique attribute values that identify it.",
  "properties": {
    "guid": {
      "$ref": "#/$defs/BodyGuid",
      "default": null
    },
    "typeName": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Typename"
    },
    "uniqueAttributes": {
      "anyOf": [
        {
          "additionalProperties": true,
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Uniqueattributes"
    }
  },
  "title": "AtlasObjectId",
  "type": "object"
}
```

Fields:

- **`guid`** ( `BodyGuid` , default: `None` ) –
- **`type_name`** ( `str | None` , default: `None` ) –
- **`unique_attributes`** ( `dict[str, Any] | None` , default: `None` ) –

#### \_\_hash\_\_

```
__hash__ = None
```

#### guid

```
guid: BodyGuid = None
```

#### model\_config

```
model_config = ConfigDict(
    alias_generator=to_camel,
    validate_by_alias=True,
    validate_by_name=True,
    validate_assignment=True,
    extra="ignore",
    coerce_numbers_to_str=True,
)
```

#### type\_name

```
type_name: str | None = None
```

#### unique\_attributes

```
unique_attributes: dict[str, Any] | None = None
```

#### \_\_eq\_\_

```
__eq__(other: object) -> bool
```

`AtlasObjectId.equals`: by GUID when either has a non-empty one, else by type and unique attributes.

#### from\_map

```
from_map(values: Mapping[str, Any]) -> Self
```

`AtlasObjectId(Map)`: `guid` and `typeName` as text, `uniqueAttributes` when it is a map (VAL-14).

#### java\_string

```
java_string() -> str
```

`AtlasObjectId.toString`, as errors name an object id: `AtlasObjectId{guid='…', …}` (EWR-05).

#### read\_map

```
read_map(values: Mapping[str, Any]) -> None
```

Set the fields Java's map constructor reads from `values`.

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

## aurelius\_atlas\_model.instance.related\_object\_id

`AtlasRelatedObjectId`: a related entity as a relationship attribute shows it (ENT-12).

Classes:

- **`AtlasRelatedObjectId`** –

  The other end of a relationship: the entity, its status and display text, and the relationship.

### AtlasRelatedObjectId

Bases: `AtlasObjectId`

The other end of a relationship: the entity, its status and display text, and the relationship.

**Show JSON schema:**

```
{
  "$defs": {
    "AtlasStruct": {
      "description": "An instance of a struct type: its name and its attribute values (ENT-02, ENT-03).\n\nAttribute values are JSON values as read, null included, until their types normalise them (DD-038).",
      "properties": {
        "typeName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Typename"
        },
        "attributes": {
          "anyOf": [
            {
              "additionalProperties": true,
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Attributes"
        }
      },
      "title": "AtlasStruct",
      "type": "object"
    },
    "BodyGuid": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ]
    },
    "EntityStatus": {
      "description": "Whether an entity is active, soft-deleted or purged (``AtlasEntity.Status``).",
      "enum": [
        "ACTIVE",
        "DELETED",
        "PURGED"
      ],
      "title": "EntityStatus",
      "type": "string"
    },
    "RelationshipStatus": {
      "description": "Whether a relationship is active or soft-deleted (``AtlasRelationship.Status``).",
      "enum": [
        "ACTIVE",
        "DELETED"
      ],
      "title": "RelationshipStatus",
      "type": "string"
    }
  },
  "description": "The other end of a relationship: the entity, its status and display text, and the relationship.",
  "properties": {
    "guid": {
      "$ref": "#/$defs/BodyGuid",
      "default": null
    },
    "typeName": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Typename"
    },
    "uniqueAttributes": {
      "anyOf": [
        {
          "additionalProperties": true,
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Uniqueattributes"
    },
    "entityStatus": {
      "anyOf": [
        {
          "$ref": "#/$defs/EntityStatus"
        },
        {
          "type": "null"
        }
      ],
      "default": null
    },
    "displayText": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Displaytext"
    },
    "relationshipType": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Relationshiptype"
    },
    "relationshipGuid": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Relationshipguid"
    },
    "relationshipStatus": {
      "anyOf": [
        {
          "$ref": "#/$defs/RelationshipStatus"
        },
        {
          "type": "null"
        }
      ],
      "default": null
    },
    "relationshipAttributes": {
      "anyOf": [
        {
          "$ref": "#/$defs/AtlasStruct"
        },
        {
          "type": "null"
        }
      ],
      "default": null
    },
    "qualifiedName": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Qualifiedname"
    }
  },
  "title": "AtlasRelatedObjectId",
  "type": "object"
}
```

Fields:

- **`guid`** ( `BodyGuid` , default: `None` ) –
- **`type_name`** ( `str | None` , default: `None` ) –
- **`unique_attributes`** ( `dict[str, Any] | None` , default: `None` ) –
- **`entity_status`** ( `EntityStatus | None` , default: `None` ) –
- **`display_text`** ( `str | None` , default: `None` ) –
- **`relationship_type`** ( `str | None` , default: `None` ) –
- **`relationship_guid`** ( `str | None` , default: `None` ) –
- **`relationship_status`** ( `RelationshipStatus | None` , default: `None` ) –
- **`relationship_attributes`** ( `AtlasStruct | None` , default: `None` ) –
- **`qualified_name`** ( `str | None` , default: `None` ) –

Validators:

- `_relationship_type_in_order`

#### \_\_hash\_\_

```
__hash__ = None
```

#### display\_text

```
display_text: str | None = None
```

#### entity\_status

```
entity_status: EntityStatus | None = None
```

#### guid

```
guid: BodyGuid = None
```

#### model\_config

```
model_config = ConfigDict(
    alias_generator=to_camel,
    validate_by_alias=True,
    validate_by_name=True,
    validate_assignment=True,
    extra="ignore",
    coerce_numbers_to_str=True,
)
```

#### qualified\_name

```
qualified_name: str | None = None
```

#### relationship\_attributes

```
relationship_attributes: AtlasStruct | None = None
```

#### relationship\_guid

```
relationship_guid: str | None = None
```

#### relationship\_status

```
relationship_status: RelationshipStatus | None = None
```

#### relationship\_type

```
relationship_type: str | None = None
```

#### type\_name

```
type_name: str | None = None
```

#### unique\_attributes

```
unique_attributes: dict[str, Any] | None = None
```

#### \_\_eq\_\_

```
__eq__(other: object) -> bool
```

`AtlasRelatedObjectId.equals`: the object id's equality, then the relationship's fields.

#### from\_map

```
from_map(values: Mapping[str, Any]) -> Self
```

`AtlasObjectId(Map)`: `guid` and `typeName` as text, `uniqueAttributes` when it is a map (VAL-14).

#### java\_string

```
java_string() -> str
```

`AtlasObjectId.toString`, as errors name an object id: `AtlasObjectId{guid='…', …}` (EWR-05).

#### read\_map

```
read_map(values: Mapping[str, Any]) -> None
```

`AtlasRelatedObjectId(Map)`: the object id's fields, then the relationship's (VAL-14).

In Java's order: the GUID, the attributes as a struct (which set the type), the type and the status.

Raises:

- `ValueError` –

  `relationshipStatus` is not a relationship status, as Java's `valueOf` fails.

#### set\_relationship\_attributes

```
set_relationship_attributes(relationship_attributes: AtlasStruct | None) -> None
```

Set the relationship's attributes; their type name, when set, becomes the relationship type.

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

## aurelius\_atlas\_model.instance.relationship\_status

`AtlasRelationship.Status`: the life-cycle state of a relationship (ENT-09).

Classes:

- **`RelationshipStatus`** –

  Whether a relationship is active or soft-deleted (`AtlasRelationship.Status`).

### RelationshipStatus

Bases: `StrEnum`

Whether a relationship is active or soft-deleted (`AtlasRelationship.Status`).

Attributes:

- **`ACTIVE`** –
- **`DELETED`** –

#### ACTIVE

```
ACTIVE = 'ACTIVE'
```

#### DELETED

```
DELETED = 'DELETED'
```

## aurelius\_atlas\_model.instance.classification

`AtlasClassification`: a classification of an entity, with its propagation and validity (ENT-13).

Classes:

- **`AtlasClassification`** –

  An instance of a classification type attached to an entity.
- **`AtlasClassifications`** –

  `AtlasClassification.AtlasClassifications`: a `PList` of classifications (CLS-01).

### AtlasClassification

Bases: `AtlasStruct`

An instance of a classification type attached to an entity.

`propagate` is written once: Java's `getPropagate` and `isPropagate` name the same property.

**Show JSON schema:**

```
{
  "$defs": {
    "EntityStatus": {
      "description": "Whether an entity is active, soft-deleted or purged (``AtlasEntity.Status``).",
      "enum": [
        "ACTIVE",
        "DELETED",
        "PURGED"
      ],
      "title": "EntityStatus",
      "type": "string"
    },
    "TimeBoundary": {
      "description": "A period in which a classification applies; the times are strings in ``TIME_FORMAT``.\n\n``timeZone`` is a Java time zone id, or null for the server's local time.",
      "properties": {
        "startTime": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Starttime"
        },
        "endTime": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Endtime"
        },
        "timeZone": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Timezone"
        }
      },
      "title": "TimeBoundary",
      "type": "object"
    }
  },
  "description": "An instance of a classification type attached to an entity.\n\n``propagate`` is written once: Java's ``getPropagate`` and ``isPropagate`` name the same property.",
  "properties": {
    "typeName": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Typename"
    },
    "attributes": {
      "anyOf": [
        {
          "additionalProperties": true,
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Attributes"
    },
    "entityGuid": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Entityguid"
    },
    "entityStatus": {
      "anyOf": [
        {
          "$ref": "#/$defs/EntityStatus"
        },
        {
          "type": "null"
        }
      ],
      "default": "ACTIVE"
    },
    "propagate": {
      "anyOf": [
        {
          "type": "boolean"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Propagate"
    },
    "validityPeriods": {
      "anyOf": [
        {
          "items": {
            "anyOf": [
              {
                "$ref": "#/$defs/TimeBoundary"
              },
              {
                "type": "null"
              }
            ]
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Validityperiods"
    },
    "removePropagationsOnEntityDelete": {
      "anyOf": [
        {
          "type": "boolean"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Removepropagationsonentitydelete"
    }
  },
  "title": "AtlasClassification",
  "type": "object"
}
```

Fields:

- **`type_name`** ( `str | None` , default: `None` ) –
- **`attributes`** ( `dict[str, Any] | None` , default: `None` ) –
- **`entity_guid`** ( `str | None` , default: `None` ) –
- **`entity_status`** ( `EntityStatus | None` , default: `ACTIVE` ) –
- **`propagate`** ( `bool | None` , default: `None` ) –
- **`validity_periods`** ( `list[TimeBoundary | None] | None` , default: `None` ) –
- **`remove_propagations_on_entity_delete`** ( `bool | None` , default: `None` ) –

#### attributes

```
attributes: dict[str, Any] | None = None
```

#### entity\_guid

```
entity_guid: str | None = None
```

#### entity\_status

```
entity_status: EntityStatus | None = EntityStatus.ACTIVE
```

#### model\_config

```
model_config = ConfigDict(
    alias_generator=to_camel,
    validate_by_alias=True,
    validate_by_name=True,
    validate_assignment=True,
    extra="ignore",
    coerce_numbers_to_str=True,
)
```

#### propagate

```
propagate: bool | None = None
```

#### remove\_propagations\_on\_entity\_delete

```
remove_propagations_on_entity_delete: bool | None = None
```

#### type\_name

```
type_name: str | None = None
```

#### validity\_periods

```
validity_periods: list[TimeBoundary | None] | None = None
```

#### add\_validity\_period

```
add_validity_period(validity_period: TimeBoundary) -> None
```

Append a validity period, creating the list (`addValityPeriod`).

#### from\_map

```
from_map(values: Mapping[str, Any]) -> Self
```

`AtlasStruct(Map)`: `typeName`, and `attributes` or, without an `attributes` map, the whole map.

Not how a body is read, which is Jackson's (ENT-02); Atlas's code makes structs from maps (VAL-14).

#### get\_attribute

```
get_attribute(name: str) -> Any
```

The value of attribute `name`, or None.

#### has\_attribute

```
has_attribute(name: str) -> bool
```

Whether attribute `name` is present, even with a null value.

#### remove\_attribute

```
remove_attribute(name: str) -> Any
```

Remove attribute `name` and return its value, or None.

#### set\_attribute

```
set_attribute(name: str, value: Any) -> None
```

Set attribute `name`, creating the attributes when there are none.

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

### AtlasClassifications

Bases: `PList[AtlasClassification]`

`AtlasClassification.AtlasClassifications`: a `PList` of classifications (CLS-01).

**Show JSON schema:**

```
{
  "$defs": {
    "AtlasClassification": {
      "description": "An instance of a classification type attached to an entity.\n\n``propagate`` is written once: Java's ``getPropagate`` and ``isPropagate`` name the same property.",
      "properties": {
        "typeName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Typename"
        },
        "attributes": {
          "anyOf": [
            {
              "additionalProperties": true,
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Attributes"
        },
        "entityGuid": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Entityguid"
        },
        "entityStatus": {
          "anyOf": [
            {
              "$ref": "#/$defs/EntityStatus"
            },
            {
              "type": "null"
            }
          ],
          "default": "ACTIVE"
        },
        "propagate": {
          "anyOf": [
            {
              "type": "boolean"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Propagate"
        },
        "validityPeriods": {
          "anyOf": [
            {
              "items": {
                "anyOf": [
                  {
                    "$ref": "#/$defs/TimeBoundary"
                  },
                  {
                    "type": "null"
                  }
                ]
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Validityperiods"
        },
        "removePropagationsOnEntityDelete": {
          "anyOf": [
            {
              "type": "boolean"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Removepropagationsonentitydelete"
        }
      },
      "title": "AtlasClassification",
      "type": "object"
    },
    "Elements_AtlasClassification_": {
      "items": {
        "$ref": "#/$defs/AtlasClassification"
      },
      "type": "array"
    },
    "EntityStatus": {
      "description": "Whether an entity is active, soft-deleted or purged (``AtlasEntity.Status``).",
      "enum": [
        "ACTIVE",
        "DELETED",
        "PURGED"
      ],
      "title": "EntityStatus",
      "type": "string"
    },
    "JavaInt": {
      "type": "integer"
    },
    "SortType": {
      "description": "``SearchFilter.SortType``: the order of a list.",
      "enum": [
        "NONE",
        "ASC",
        "DESC"
      ],
      "title": "SortType",
      "type": "string"
    },
    "TimeBoundary": {
      "description": "A period in which a classification applies; the times are strings in ``TIME_FORMAT``.\n\n``timeZone`` is a Java time zone id, or null for the server's local time.",
      "properties": {
        "startTime": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Starttime"
        },
        "endTime": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Endtime"
        },
        "timeZone": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Timezone"
        }
      },
      "title": "TimeBoundary",
      "type": "object"
    }
  },
  "description": "``AtlasClassification.AtlasClassifications``: a ``PList`` of classifications (CLS-01).",
  "properties": {
    "list": {
      "anyOf": [
        {
          "$ref": "#/$defs/Elements_AtlasClassification_"
        },
        {
          "type": "null"
        }
      ],
      "default": null
    },
    "startIndex": {
      "$ref": "#/$defs/JavaInt",
      "default": 0
    },
    "pageSize": {
      "$ref": "#/$defs/JavaInt",
      "default": 0
    },
    "totalCount": {
      "$ref": "#/$defs/JavaInt",
      "default": 0
    },
    "sortBy": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Sortby"
    },
    "sortType": {
      "anyOf": [
        {
          "$ref": "#/$defs/SortType"
        },
        {
          "type": "null"
        }
      ],
      "default": null
    }
  },
  "title": "AtlasClassifications",
  "type": "object"
}
```

Fields:

- **`list`** ( `Elements[T] | None` , default: `None` ) –
- **`start_index`** ( `JavaInt` , default: `0` ) –
- **`page_size`** ( `JavaInt` , default: `0` ) –
- **`total_count`** ( `JavaInt` , default: `0` ) –
- **`sort_by`** ( `str | None` , default: `None` ) –
- **`sort_type`** ( `SortType | None` , default: `None` ) –

#### list

```
list: Elements[T] | None = None
```

#### model\_config

```
model_config = ConfigDict(
    alias_generator=to_camel,
    validate_by_alias=True,
    validate_by_name=True,
    validate_assignment=True,
    extra="ignore",
    coerce_numbers_to_str=True,
)
```

#### page\_size

```
page_size: JavaInt = 0
```

#### sort\_by

```
sort_by: str | None = None
```

#### sort\_type

```
sort_type: SortType | None = None
```

#### start\_index

```
start_index: JavaInt = 0
```

#### total\_count

```
total_count: JavaInt = 0
```

#### of

```
of(elements: Elements[T]) -> Self
```

`PList(List)`: the whole list as one page, not sorted.

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

## aurelius\_atlas\_model.instance.time\_boundary

`TimeBoundary`: one validity period of a classification (ENT-13).

Classes:

- **`TimeBoundary`** –

  A period in which a classification applies; the times are strings in `TIME_FORMAT`.

Attributes:

- **`TIME_FORMAT`** –

  The Java date format of `startTime` and `endTime` (`TimeBoundary.TIME_FORMAT`); checked in 2.1b.

### TIME\_FORMAT

```
TIME_FORMAT = 'yyyy/MM/dd HH:mm:ss'
```

The Java date format of `startTime` and `endTime` (`TimeBoundary.TIME_FORMAT`); checked in 2.1b.

### TimeBoundary

Bases: `AtlasModel`

A period in which a classification applies; the times are strings in `TIME_FORMAT`.

`timeZone` is a Java time zone id, or null for the server's local time.

**Show JSON schema:**

```
{
  "description": "A period in which a classification applies; the times are strings in ``TIME_FORMAT``.\n\n``timeZone`` is a Java time zone id, or null for the server's local time.",
  "properties": {
    "startTime": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Starttime"
    },
    "endTime": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Endtime"
    },
    "timeZone": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Timezone"
    }
  },
  "title": "TimeBoundary",
  "type": "object"
}
```

Fields:

- **`start_time`** ( `str | None` , default: `None` ) –
- **`end_time`** ( `str | None` , default: `None` ) –
- **`time_zone`** ( `str | None` , default: `None` ) –

#### end\_time

```
end_time: str | None = None
```

#### model\_config

```
model_config = ConfigDict(
    alias_generator=to_camel,
    validate_by_alias=True,
    validate_by_name=True,
    validate_assignment=True,
    extra="ignore",
    coerce_numbers_to_str=True,
)
```

#### start\_time

```
start_time: str | None = None
```

#### time\_zone

```
time_zone: str | None = None
```

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

## aurelius\_atlas\_model.instance.entity\_header

`AtlasEntityHeader`: an entity's identity and summary, as lists and mutation responses show it (ENT-14).

Classes:

- **`AtlasEntityHeader`** –

  An entity's type, GUID, status, display text, classifications, meanings and labels.

### AtlasEntityHeader

Bases: `AtlasStruct`

An entity's type, GUID, status, display text, classifications, meanings and labels.

**Show JSON schema:**

```
{
  "$defs": {
    "AtlasClassification": {
      "description": "An instance of a classification type attached to an entity.\n\n``propagate`` is written once: Java's ``getPropagate`` and ``isPropagate`` name the same property.",
      "properties": {
        "typeName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Typename"
        },
        "attributes": {
          "anyOf": [
            {
              "additionalProperties": true,
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Attributes"
        },
        "entityGuid": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Entityguid"
        },
        "entityStatus": {
          "anyOf": [
            {
              "$ref": "#/$defs/EntityStatus"
            },
            {
              "type": "null"
            }
          ],
          "default": "ACTIVE"
        },
        "propagate": {
          "anyOf": [
            {
              "type": "boolean"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Propagate"
        },
        "validityPeriods": {
          "anyOf": [
            {
              "items": {
                "anyOf": [
                  {
                    "$ref": "#/$defs/TimeBoundary"
                  },
                  {
                    "type": "null"
                  }
                ]
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Validityperiods"
        },
        "removePropagationsOnEntityDelete": {
          "anyOf": [
            {
              "type": "boolean"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Removepropagationsonentitydelete"
        }
      },
      "title": "AtlasClassification",
      "type": "object"
    },
    "AtlasTermAssignmentHeader": {
      "description": "The term, the assignment's relationship and how it was made (``glossary.relations``).\n\nAtlas writes it with ``@AtlasJSON``, ``NON_EMPTY``: null fields and empty strings are left out, but the\n``int`` ``confidence`` is always written.",
      "properties": {
        "termGuid": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Termguid"
        },
        "relationGuid": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Relationguid"
        },
        "description": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Description"
        },
        "displayText": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Displaytext"
        },
        "expression": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Expression"
        },
        "createdBy": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Createdby"
        },
        "steward": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Steward"
        },
        "source": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Source"
        },
        "confidence": {
          "$ref": "#/$defs/JavaInt",
          "default": 0
        },
        "status": {
          "anyOf": [
            {
              "$ref": "#/$defs/AtlasTermAssignmentStatus"
            },
            {
              "type": "null"
            }
          ],
          "default": null
        },
        "qualifiedName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Qualifiedname"
        }
      },
      "title": "AtlasTermAssignmentHeader",
      "type": "object"
    },
    "AtlasTermAssignmentStatus": {
      "description": "The status of a term assignment, written by its Java name (``glossary.enums.AtlasTermAssignmentStatus``).",
      "enum": [
        "DISCOVERED",
        "PROPOSED",
        "IMPORTED",
        "VALIDATED",
        "DEPRECATED",
        "OBSOLETE",
        "OTHER"
      ],
      "title": "AtlasTermAssignmentStatus",
      "type": "string"
    },
    "EntityStatus": {
      "description": "Whether an entity is active, soft-deleted or purged (``AtlasEntity.Status``).",
      "enum": [
        "ACTIVE",
        "DELETED",
        "PURGED"
      ],
      "title": "EntityStatus",
      "type": "string"
    },
    "JavaInt": {
      "type": "integer"
    },
    "OptionalNameSet": {
      "anyOf": [
        {
          "items": {
            "type": "string"
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ]
    },
    "TimeBoundary": {
      "description": "A period in which a classification applies; the times are strings in ``TIME_FORMAT``.\n\n``timeZone`` is a Java time zone id, or null for the server's local time.",
      "properties": {
        "startTime": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Starttime"
        },
        "endTime": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Endtime"
        },
        "timeZone": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Timezone"
        }
      },
      "title": "TimeBoundary",
      "type": "object"
    }
  },
  "description": "An entity's type, GUID, status, display text, classifications, meanings and labels.",
  "properties": {
    "typeName": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Typename"
    },
    "attributes": {
      "anyOf": [
        {
          "additionalProperties": true,
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Attributes"
    },
    "guid": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Guid"
    },
    "status": {
      "anyOf": [
        {
          "$ref": "#/$defs/EntityStatus"
        },
        {
          "type": "null"
        }
      ],
      "default": "ACTIVE"
    },
    "displayText": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Displaytext"
    },
    "classificationNames": {
      "anyOf": [
        {
          "items": {
            "type": "string"
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Classificationnames"
    },
    "classifications": {
      "anyOf": [
        {
          "items": {
            "$ref": "#/$defs/AtlasClassification"
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Classifications"
    },
    "meaningNames": {
      "anyOf": [
        {
          "items": {
            "type": "string"
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Meaningnames"
    },
    "meanings": {
      "anyOf": [
        {
          "items": {
            "$ref": "#/$defs/AtlasTermAssignmentHeader"
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Meanings"
    },
    "isIncomplete": {
      "anyOf": [
        {
          "type": "boolean"
        },
        {
          "type": "null"
        }
      ],
      "default": false,
      "title": "Isincomplete"
    },
    "labels": {
      "$ref": "#/$defs/OptionalNameSet",
      "default": null
    }
  },
  "title": "AtlasEntityHeader",
  "type": "object"
}
```

Fields:

- **`type_name`** ( `str | None` , default: `None` ) –
- **`attributes`** ( `dict[str, Any] | None` , default: `None` ) –
- **`guid`** ( `str | None` , default: `None` ) –
- **`status`** ( `EntityStatus | None` , default: `ACTIVE` ) –
- **`display_text`** ( `str | None` , default: `None` ) –
- **`classification_names`** ( `list[str] | None` , default: `None` ) –
- **`classifications`** ( `list[AtlasClassification] | None` , default: `None` ) –
- **`meaning_names`** ( `list[str] | None` , default: `None` ) –
- **`meanings`** ( `list[AtlasTermAssignmentHeader] | None` , default: `None` ) –
- **`is_incomplete`** ( `bool | None` , default: `False` ) –
- **`labels`** ( `OptionalNameSet` , default: `None` ) –

#### attributes

```
attributes: dict[str, Any] | None = None
```

#### classification\_names

```
classification_names: list[str] | None = None
```

#### classifications

```
classifications: list[AtlasClassification] | None = None
```

#### display\_text

```
display_text: str | None = None
```

#### guid

```
guid: str | None = None
```

#### is\_incomplete

```
is_incomplete: bool | None = False
```

#### labels

```
labels: OptionalNameSet = None
```

#### meaning\_names

```
meaning_names: list[str] | None = None
```

#### meanings

```
meanings: list[AtlasTermAssignmentHeader] | None = None
```

#### model\_config

```
model_config = ConfigDict(
    alias_generator=to_camel,
    validate_by_alias=True,
    validate_by_name=True,
    validate_assignment=True,
    extra="ignore",
    coerce_numbers_to_str=True,
)
```

#### status

```
status: EntityStatus | None = EntityStatus.ACTIVE
```

#### type\_name

```
type_name: str | None = None
```

#### from\_map

```
from_map(values: Mapping[str, Any]) -> Self
```

`AtlasStruct(Map)`: `typeName`, and `attributes` or, without an `attributes` map, the whole map.

Not how a body is read, which is Jackson's (ENT-02); Atlas's code makes structs from maps (VAL-14).

#### get\_attribute

```
get_attribute(name: str) -> Any
```

The value of attribute `name`, or None.

#### has\_attribute

```
has_attribute(name: str) -> bool
```

Whether attribute `name` is present, even with a null value.

#### of

```
of(entity: AtlasEntity) -> Self
```

The header of `entity` (`AtlasEntityHeader(AtlasEntity)`); its meanings are not carried over.

#### remove\_attribute

```
remove_attribute(name: str) -> Any
```

Remove attribute `name` and return its value, or None.

#### set\_attribute

```
set_attribute(name: str, value: Any) -> None
```

Set attribute `name`, creating the attributes when there are none.

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

## aurelius\_atlas\_model.instance.entity\_headers

`AtlasEntityHeaders`: entity headers by GUID, the body of `/v2/entity/bulk/headers` (ENT-16).

Classes:

- **`AtlasEntityHeaders`** –

  `guidHeaderMap`: the header of each entity, by GUID.

### AtlasEntityHeaders

Bases: `AtlasModel`

`guidHeaderMap`: the header of each entity, by GUID.

**Show JSON schema:**

```
{
  "$defs": {
    "AtlasClassification": {
      "description": "An instance of a classification type attached to an entity.\n\n``propagate`` is written once: Java's ``getPropagate`` and ``isPropagate`` name the same property.",
      "properties": {
        "typeName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Typename"
        },
        "attributes": {
          "anyOf": [
            {
              "additionalProperties": true,
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Attributes"
        },
        "entityGuid": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Entityguid"
        },
        "entityStatus": {
          "anyOf": [
            {
              "$ref": "#/$defs/EntityStatus"
            },
            {
              "type": "null"
            }
          ],
          "default": "ACTIVE"
        },
        "propagate": {
          "anyOf": [
            {
              "type": "boolean"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Propagate"
        },
        "validityPeriods": {
          "anyOf": [
            {
              "items": {
                "anyOf": [
                  {
                    "$ref": "#/$defs/TimeBoundary"
                  },
                  {
                    "type": "null"
                  }
                ]
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Validityperiods"
        },
        "removePropagationsOnEntityDelete": {
          "anyOf": [
            {
              "type": "boolean"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Removepropagationsonentitydelete"
        }
      },
      "title": "AtlasClassification",
      "type": "object"
    },
    "AtlasEntityHeader": {
      "description": "An entity's type, GUID, status, display text, classifications, meanings and labels.",
      "properties": {
        "typeName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Typename"
        },
        "attributes": {
          "anyOf": [
            {
              "additionalProperties": true,
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Attributes"
        },
        "guid": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Guid"
        },
        "status": {
          "anyOf": [
            {
              "$ref": "#/$defs/EntityStatus"
            },
            {
              "type": "null"
            }
          ],
          "default": "ACTIVE"
        },
        "displayText": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Displaytext"
        },
        "classificationNames": {
          "anyOf": [
            {
              "items": {
                "type": "string"
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Classificationnames"
        },
        "classifications": {
          "anyOf": [
            {
              "items": {
                "$ref": "#/$defs/AtlasClassification"
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Classifications"
        },
        "meaningNames": {
          "anyOf": [
            {
              "items": {
                "type": "string"
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Meaningnames"
        },
        "meanings": {
          "anyOf": [
            {
              "items": {
                "$ref": "#/$defs/AtlasTermAssignmentHeader"
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Meanings"
        },
        "isIncomplete": {
          "anyOf": [
            {
              "type": "boolean"
            },
            {
              "type": "null"
            }
          ],
          "default": false,
          "title": "Isincomplete"
        },
        "labels": {
          "$ref": "#/$defs/OptionalNameSet",
          "default": null
        }
      },
      "title": "AtlasEntityHeader",
      "type": "object"
    },
    "AtlasTermAssignmentHeader": {
      "description": "The term, the assignment's relationship and how it was made (``glossary.relations``).\n\nAtlas writes it with ``@AtlasJSON``, ``NON_EMPTY``: null fields and empty strings are left out, but the\n``int`` ``confidence`` is always written.",
      "properties": {
        "termGuid": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Termguid"
        },
        "relationGuid": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Relationguid"
        },
        "description": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Description"
        },
        "displayText": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Displaytext"
        },
        "expression": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Expression"
        },
        "createdBy": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Createdby"
        },
        "steward": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Steward"
        },
        "source": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Source"
        },
        "confidence": {
          "$ref": "#/$defs/JavaInt",
          "default": 0
        },
        "status": {
          "anyOf": [
            {
              "$ref": "#/$defs/AtlasTermAssignmentStatus"
            },
            {
              "type": "null"
            }
          ],
          "default": null
        },
        "qualifiedName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Qualifiedname"
        }
      },
      "title": "AtlasTermAssignmentHeader",
      "type": "object"
    },
    "AtlasTermAssignmentStatus": {
      "description": "The status of a term assignment, written by its Java name (``glossary.enums.AtlasTermAssignmentStatus``).",
      "enum": [
        "DISCOVERED",
        "PROPOSED",
        "IMPORTED",
        "VALIDATED",
        "DEPRECATED",
        "OBSOLETE",
        "OTHER"
      ],
      "title": "AtlasTermAssignmentStatus",
      "type": "string"
    },
    "EntityStatus": {
      "description": "Whether an entity is active, soft-deleted or purged (``AtlasEntity.Status``).",
      "enum": [
        "ACTIVE",
        "DELETED",
        "PURGED"
      ],
      "title": "EntityStatus",
      "type": "string"
    },
    "JavaInt": {
      "type": "integer"
    },
    "OptionalNameSet": {
      "anyOf": [
        {
          "items": {
            "type": "string"
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ]
    },
    "TimeBoundary": {
      "description": "A period in which a classification applies; the times are strings in ``TIME_FORMAT``.\n\n``timeZone`` is a Java time zone id, or null for the server's local time.",
      "properties": {
        "startTime": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Starttime"
        },
        "endTime": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Endtime"
        },
        "timeZone": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Timezone"
        }
      },
      "title": "TimeBoundary",
      "type": "object"
    }
  },
  "description": "``guidHeaderMap``: the header of each entity, by GUID.",
  "properties": {
    "guidHeaderMap": {
      "anyOf": [
        {
          "additionalProperties": {
            "$ref": "#/$defs/AtlasEntityHeader"
          },
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Guidheadermap"
    }
  },
  "title": "AtlasEntityHeaders",
  "type": "object"
}
```

Fields:

- **`guid_header_map`** ( `dict[str, AtlasEntityHeader] | None` , default: `None` ) –

#### guid\_header\_map

```
guid_header_map: dict[str, AtlasEntityHeader] | None = None
```

#### model\_config

```
model_config = ConfigDict(
    alias_generator=to_camel,
    validate_by_alias=True,
    validate_by_name=True,
    validate_assignment=True,
    extra="ignore",
    coerce_numbers_to_str=True,
)
```

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

## aurelius\_atlas\_model.instance.entity\_operation

`EntityMutations.EntityOperation`: what a write did to an entity (ENT-09).

Classes:

- **`EntityOperation`** –

  The kinds of entity mutation a response reports (`EntityMutations.EntityOperation`).

### EntityOperation

Bases: `StrEnum`

The kinds of entity mutation a response reports (`EntityMutations.EntityOperation`).

Attributes:

- **`CREATE`** –
- **`DELETE`** –
- **`PARTIAL_UPDATE`** –
- **`PURGE`** –
- **`UPDATE`** –

#### CREATE

```
CREATE = 'CREATE'
```

#### DELETE

```
DELETE = 'DELETE'
```

#### PARTIAL\_UPDATE

```
PARTIAL_UPDATE = 'PARTIAL_UPDATE'
```

#### PURGE

```
PURGE = 'PURGE'
```

#### UPDATE

```
UPDATE = 'UPDATE'
```

## aurelius\_atlas\_model.instance.entity\_mutation\_response

`EntityMutationResponse`: what an entity write did, by operation (ENT-17).

Classes:

- **`EntityMutationResponse`** –

  The headers of the created, updated, deleted and purged entities, and the GUIDs given to new ones.

### EntityMutationResponse

Bases: `AtlasModel`

The headers of the created, updated, deleted and purged entities, and the GUIDs given to new ones.

**Show JSON schema:**

```
{
  "$defs": {
    "AtlasClassification": {
      "description": "An instance of a classification type attached to an entity.\n\n``propagate`` is written once: Java's ``getPropagate`` and ``isPropagate`` name the same property.",
      "properties": {
        "typeName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Typename"
        },
        "attributes": {
          "anyOf": [
            {
              "additionalProperties": true,
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Attributes"
        },
        "entityGuid": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Entityguid"
        },
        "entityStatus": {
          "anyOf": [
            {
              "$ref": "#/$defs/EntityStatus"
            },
            {
              "type": "null"
            }
          ],
          "default": "ACTIVE"
        },
        "propagate": {
          "anyOf": [
            {
              "type": "boolean"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Propagate"
        },
        "validityPeriods": {
          "anyOf": [
            {
              "items": {
                "anyOf": [
                  {
                    "$ref": "#/$defs/TimeBoundary"
                  },
                  {
                    "type": "null"
                  }
                ]
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Validityperiods"
        },
        "removePropagationsOnEntityDelete": {
          "anyOf": [
            {
              "type": "boolean"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Removepropagationsonentitydelete"
        }
      },
      "title": "AtlasClassification",
      "type": "object"
    },
    "AtlasEntityHeader": {
      "description": "An entity's type, GUID, status, display text, classifications, meanings and labels.",
      "properties": {
        "typeName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Typename"
        },
        "attributes": {
          "anyOf": [
            {
              "additionalProperties": true,
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Attributes"
        },
        "guid": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Guid"
        },
        "status": {
          "anyOf": [
            {
              "$ref": "#/$defs/EntityStatus"
            },
            {
              "type": "null"
            }
          ],
          "default": "ACTIVE"
        },
        "displayText": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Displaytext"
        },
        "classificationNames": {
          "anyOf": [
            {
              "items": {
                "type": "string"
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Classificationnames"
        },
        "classifications": {
          "anyOf": [
            {
              "items": {
                "$ref": "#/$defs/AtlasClassification"
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Classifications"
        },
        "meaningNames": {
          "anyOf": [
            {
              "items": {
                "type": "string"
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Meaningnames"
        },
        "meanings": {
          "anyOf": [
            {
              "items": {
                "$ref": "#/$defs/AtlasTermAssignmentHeader"
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Meanings"
        },
        "isIncomplete": {
          "anyOf": [
            {
              "type": "boolean"
            },
            {
              "type": "null"
            }
          ],
          "default": false,
          "title": "Isincomplete"
        },
        "labels": {
          "$ref": "#/$defs/OptionalNameSet",
          "default": null
        }
      },
      "title": "AtlasEntityHeader",
      "type": "object"
    },
    "AtlasTermAssignmentHeader": {
      "description": "The term, the assignment's relationship and how it was made (``glossary.relations``).\n\nAtlas writes it with ``@AtlasJSON``, ``NON_EMPTY``: null fields and empty strings are left out, but the\n``int`` ``confidence`` is always written.",
      "properties": {
        "termGuid": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Termguid"
        },
        "relationGuid": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Relationguid"
        },
        "description": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Description"
        },
        "displayText": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Displaytext"
        },
        "expression": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Expression"
        },
        "createdBy": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Createdby"
        },
        "steward": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Steward"
        },
        "source": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Source"
        },
        "confidence": {
          "$ref": "#/$defs/JavaInt",
          "default": 0
        },
        "status": {
          "anyOf": [
            {
              "$ref": "#/$defs/AtlasTermAssignmentStatus"
            },
            {
              "type": "null"
            }
          ],
          "default": null
        },
        "qualifiedName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Qualifiedname"
        }
      },
      "title": "AtlasTermAssignmentHeader",
      "type": "object"
    },
    "AtlasTermAssignmentStatus": {
      "description": "The status of a term assignment, written by its Java name (``glossary.enums.AtlasTermAssignmentStatus``).",
      "enum": [
        "DISCOVERED",
        "PROPOSED",
        "IMPORTED",
        "VALIDATED",
        "DEPRECATED",
        "OBSOLETE",
        "OTHER"
      ],
      "title": "AtlasTermAssignmentStatus",
      "type": "string"
    },
    "EntityOperation": {
      "description": "The kinds of entity mutation a response reports (``EntityMutations.EntityOperation``).",
      "enum": [
        "CREATE",
        "UPDATE",
        "PARTIAL_UPDATE",
        "DELETE",
        "PURGE"
      ],
      "title": "EntityOperation",
      "type": "string"
    },
    "EntityStatus": {
      "description": "Whether an entity is active, soft-deleted or purged (``AtlasEntity.Status``).",
      "enum": [
        "ACTIVE",
        "DELETED",
        "PURGED"
      ],
      "title": "EntityStatus",
      "type": "string"
    },
    "JavaInt": {
      "type": "integer"
    },
    "OptionalNameSet": {
      "anyOf": [
        {
          "items": {
            "type": "string"
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ]
    },
    "TimeBoundary": {
      "description": "A period in which a classification applies; the times are strings in ``TIME_FORMAT``.\n\n``timeZone`` is a Java time zone id, or null for the server's local time.",
      "properties": {
        "startTime": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Starttime"
        },
        "endTime": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Endtime"
        },
        "timeZone": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Timezone"
        }
      },
      "title": "TimeBoundary",
      "type": "object"
    }
  },
  "description": "The headers of the created, updated, deleted and purged entities, and the GUIDs given to new ones.",
  "properties": {
    "mutatedEntities": {
      "anyOf": [
        {
          "additionalProperties": {
            "items": {
              "$ref": "#/$defs/AtlasEntityHeader"
            },
            "type": "array"
          },
          "propertyNames": {
            "$ref": "#/$defs/EntityOperation"
          },
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Mutatedentities"
    },
    "guidAssignments": {
      "anyOf": [
        {
          "additionalProperties": {
            "type": "string"
          },
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Guidassignments"
    }
  },
  "title": "EntityMutationResponse",
  "type": "object"
}
```

Fields:

- **`mutated_entities`** ( `dict[EntityOperation, list[AtlasEntityHeader]] | None` , default: `None` ) –
- **`guid_assignments`** ( `dict[str, str] | None` , default: `None` ) –

#### guid\_assignments

```
guid_assignments: dict[str, str] | None = None
```

#### model\_config

```
model_config = ConfigDict(
    alias_generator=to_camel,
    validate_by_alias=True,
    validate_by_name=True,
    validate_assignment=True,
    extra="ignore",
    coerce_numbers_to_str=True,
)
```

#### mutated\_entities

```
mutated_entities: dict[EntityOperation, list[AtlasEntityHeader]] | None = None
```

#### partial\_updated\_entities

```
partial_updated_entities: list[AtlasEntityHeader] | None
```

The partially updated entities, also written as `partialUpdatedEntities` (ENT-17).

Java's `getPartialUpdatedEntities` lacks the `@JsonIgnore` its other lookups have.

#### add\_entity

```
add_entity(operation: EntityOperation, header: AtlasEntityHeader) -> None
```

Record `operation` on an entity, once per GUID; an update of an entity created here counts as created.

#### get\_created\_entities

```
get_created_entities() -> list[AtlasEntityHeader] | None
```

The created entities, or None.

#### get\_deleted\_entities

```
get_deleted_entities() -> list[AtlasEntityHeader] | None
```

The deleted entities, or None.

#### get\_entities\_by\_operation

```
get_entities_by_operation(operation: EntityOperation) -> list[AtlasEntityHeader] | None
```

The headers of the entities `operation` was applied to, or None.

#### get\_entities\_by\_type\_name

```
get_entities_by_type_name(operation: EntityOperation, type_name: str) -> list[AtlasEntityHeader]
```

The entities of `type_name` that `operation` was applied to (`getCreatedEntitiesByTypeName`, …).

#### get\_entity\_by\_type\_name\_and\_attribute

```
get_entity_by_type_name_and_attribute(
    operation: EntityOperation, type_name: str, name: str, value: str | None
) -> AtlasEntityHeader | None
```

The first entity of `type_name` whose attribute `name` is `value`.

`getCreatedEntityByTypeNameAndAttribute` and `getUpdatedEntityByTypeNameAndAttribute`.

#### get\_first\_entity\_by\_operation

```
get_first_entity_by_operation(operation: EntityOperation) -> AtlasEntityHeader | None
```

The first entity `operation` was applied to (`getFirstEntityCreated`, …), or None.

#### get\_first\_entity\_by\_type\_name

```
get_first_entity_by_type_name(operation: EntityOperation, type_name: str) -> AtlasEntityHeader | None
```

The first entity of `type_name` `operation` was applied to (`getFirstCreatedEntityByTypeName`, …).

#### get\_purged\_entities

```
get_purged_entities() -> list[AtlasEntityHeader] | None
```

The purged entities, or None.

#### get\_purged\_entities\_ids

```
get_purged_entities_ids() -> str | None
```

The GUIDs of the purged entities joined by commas, or None when there are none.

#### get\_updated\_entities

```
get_updated_entities() -> list[AtlasEntityHeader] | None
```

The updated entities, or None.

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

## aurelius\_atlas\_model.instance.term\_assignment\_header

`AtlasTermAssignmentHeader`: a glossary term assigned to an entity, as the entity lists it (ENT-15).

Classes:

- **`AtlasTermAssignmentHeader`** –

  The term, the assignment's relationship and how it was made (`glossary.relations`).

### AtlasTermAssignmentHeader

Bases: `AtlasModel`

The term, the assignment's relationship and how it was made (`glossary.relations`).

Atlas writes it with `@AtlasJSON`, `NON_EMPTY`: null fields and empty strings are left out, but the `int` `confidence` is always written.

**Show JSON schema:**

```
{
  "$defs": {
    "AtlasTermAssignmentStatus": {
      "description": "The status of a term assignment, written by its Java name (``glossary.enums.AtlasTermAssignmentStatus``).",
      "enum": [
        "DISCOVERED",
        "PROPOSED",
        "IMPORTED",
        "VALIDATED",
        "DEPRECATED",
        "OBSOLETE",
        "OTHER"
      ],
      "title": "AtlasTermAssignmentStatus",
      "type": "string"
    },
    "JavaInt": {
      "type": "integer"
    }
  },
  "description": "The term, the assignment's relationship and how it was made (``glossary.relations``).\n\nAtlas writes it with ``@AtlasJSON``, ``NON_EMPTY``: null fields and empty strings are left out, but the\n``int`` ``confidence`` is always written.",
  "properties": {
    "termGuid": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Termguid"
    },
    "relationGuid": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Relationguid"
    },
    "description": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Description"
    },
    "displayText": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Displaytext"
    },
    "expression": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Expression"
    },
    "createdBy": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Createdby"
    },
    "steward": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Steward"
    },
    "source": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Source"
    },
    "confidence": {
      "$ref": "#/$defs/JavaInt",
      "default": 0
    },
    "status": {
      "anyOf": [
        {
          "$ref": "#/$defs/AtlasTermAssignmentStatus"
        },
        {
          "type": "null"
        }
      ],
      "default": null
    },
    "qualifiedName": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Qualifiedname"
    }
  },
  "title": "AtlasTermAssignmentHeader",
  "type": "object"
}
```

Fields:

- **`term_guid`** ( `str | None` , default: `None` ) –
- **`relation_guid`** ( `str | None` , default: `None` ) –
- **`description`** ( `str | None` , default: `None` ) –
- **`display_text`** ( `str | None` , default: `None` ) –
- **`expression`** ( `str | None` , default: `None` ) –
- **`created_by`** ( `str | None` , default: `None` ) –
- **`steward`** ( `str | None` , default: `None` ) –
- **`source`** ( `str | None` , default: `None` ) –
- **`confidence`** ( `JavaInt` , default: `0` ) –
- **`status`** ( `AtlasTermAssignmentStatus | None` , default: `None` ) –
- **`qualified_name`** ( `str | None` , default: `None` ) –

#### confidence

```
confidence: JavaInt = 0
```

#### created\_by

```
created_by: str | None = None
```

#### description

```
description: str | None = None
```

#### display\_text

```
display_text: str | None = None
```

#### expression

```
expression: str | None = None
```

#### model\_config

```
model_config = ConfigDict(
    alias_generator=to_camel,
    validate_by_alias=True,
    validate_by_name=True,
    validate_assignment=True,
    extra="ignore",
    coerce_numbers_to_str=True,
)
```

#### qualified\_name

```
qualified_name: str | None = None
```

#### relation\_guid

```
relation_guid: str | None = None
```

#### source

```
source: str | None = None
```

#### status

```
status: AtlasTermAssignmentStatus | None = None
```

#### steward

```
steward: str | None = None
```

#### term\_guid

```
term_guid: str | None = None
```

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

## aurelius\_atlas\_model.instance.term\_assignment\_status

`AtlasTermAssignmentStatus`: how far a glossary term's assignment to an entity got (ENT-09).

Classes:

- **`AtlasTermAssignmentStatus`** –

  The status of a term assignment, written by its Java name (`glossary.enums.AtlasTermAssignmentStatus`).

### AtlasTermAssignmentStatus

Bases: `StrEnum`

The status of a term assignment, written by its Java name (`glossary.enums.AtlasTermAssignmentStatus`).

Attributes:

- **`DEPRECATED`** –
- **`DISCOVERED`** –
- **`IMPORTED`** –
- **`OBSOLETE`** –
- **`OTHER`** –
- **`PROPOSED`** –
- **`VALIDATED`** –

#### DEPRECATED

```
DEPRECATED = 'DEPRECATED'
```

#### DISCOVERED

```
DISCOVERED = 'DISCOVERED'
```

#### IMPORTED

```
IMPORTED = 'IMPORTED'
```

#### OBSOLETE

```
OBSOLETE = 'OBSOLETE'
```

#### OTHER

```
OTHER = 'OTHER'
```

#### PROPOSED

```
PROPOSED = 'PROPOSED'
```

#### VALIDATED

```
VALIDATED = 'VALIDATED'
```
