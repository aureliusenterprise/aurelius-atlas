# aurelius-atlas-server-client

[![SonarQube Cloud](<https://sonarcloud.io/images/project_badges/sonarcloud-light.svg>)](<https://sonarcloud.io/summary/new_code?id=aureliusenterprise_aurelius-atlas-server-client>)

The contract and async client of the Atlas REST API (8.4, DD-203, DD-204): the admin, types, and lineage models every consumer of `aurelius-atlas-server` speaks, and the `httpx2`-based `AtlasClient` that calls it. The lineage-model app imports the lineage wire models from here. This is one source of truth for both sides of the wire.

## Installation

```
[project.dependencies]
aurelius-atlas-server-client = "*"

[tool.uv.sources.aurelius-atlas-server-client]
workspace = true
```

## Documentation

## aurelius\_atlas\_server\_client.models

The admin and error shapes of the Atlas metadata API (CL-10, 8.4).

The response bodies the server's `routes/admin.py` and its error handler answer, stated as models so a client can parse them and a test can name them. The typedef bodies are not restated here — they are `aurelius-atlas-model`'s (DD-002), reused whole (CL-10); this module covers only what that library never had: the admin answers, and the `{errorCode, errorMessage}` body of every Atlas error (SRV-04).

Classes:

- **`AtlasErrorInfo`** –

  The body every Atlas error is answered with.
- **`AtlasSessionInfo`** –

  The body of `GET /api/atlas/admin/session`.
- **`AtlasStatus`** –

  The body of `GET /api/atlas/admin/status`.
- **`AtlasVersion`** –

  The body of `GET /api/atlas/admin/version`.
- **`DeleteType`** –

  How a delete removes entities: `DEFAULT` defers to the server's setting.

### AtlasErrorInfo

Bases: `AtlasModel`

The body every Atlas error is answered with.

**Show JSON schema:**

```
{
  "description": "The body every Atlas error is answered with.",
  "properties": {
    "errorCode": {
      "description": "The Atlas error code, e.g. ``ATLAS-400-00-007``.",
      "title": "Errorcode",
      "type": "string"
    },
    "errorMessage": {
      "description": "The human-readable error message.",
      "title": "Errormessage",
      "type": "string"
    },
    "errorCause": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The cause of a server-side error, when there is one.",
      "title": "Errorcause"
    }
  },
  "required": [
    "errorCode",
    "errorMessage"
  ],
  "title": "AtlasErrorInfo",
  "type": "object"
}
```

Fields:

- **`error_code` ( alias: `errorCode` )** ( `str` , default: *required* ) –

  The Atlas error code, e.g. `ATLAS-400-00-007`.
- **`error_message` ( alias: `errorMessage` )** ( `str` , default: *required* ) –

  The human-readable error message.
- **`error_cause` ( alias: `errorCause` )** ( `str | None` , default: `None` ) –

  The cause of a server-side error, when there is one.

#### error\_cause

```
error_cause: str | None = None
```

- Alias: `errorCause`

The cause of a server-side error, when there is one.

#### error\_code

```
error_code: str
```

- Alias: `errorCode`

The Atlas error code, e.g. `ATLAS-400-00-007`.

#### error\_message

```
error_message: str
```

- Alias: `errorMessage`

The human-readable error message.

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

### AtlasSessionInfo

Bases: `AtlasModel`

The body of `GET /api/atlas/admin/session`.

**Show JSON schema:**

```
{
  "description": "The body of ``GET /api/atlas/admin/session``.",
  "properties": {
    "userName": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The signed-in user's name, when known.",
      "title": "Username"
    },
    "groups": {
      "description": "The groups of the signed-in user.",
      "items": {
        "type": "string"
      },
      "title": "Groups",
      "type": "array"
    },
    "timezones": {
      "description": "The timezones the UI offers.",
      "items": {
        "type": "string"
      },
      "title": "Timezones",
      "type": "array"
    },
    "atlas.entity.create.allowed": {
      "default": false,
      "description": "Whether the session's user may create entities (ADM-05, AUZ-06).",
      "title": "Atlas.Entity.Create.Allowed",
      "type": "boolean"
    },
    "atlas.entity.update.allowed": {
      "default": false,
      "description": "Whether the session's user may update entities (ADM-05, AUZ-06).",
      "title": "Atlas.Entity.Update.Allowed",
      "type": "boolean"
    },
    "_csrfToken": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "description": "The CSRF token mutating requests must carry.",
      "title": "Csrftoken"
    }
  },
  "title": "AtlasSessionInfo",
  "type": "object"
}
```

Fields:

- **`user_name`** ( `str | None` , default: `None` ) –

  The signed-in user's name, when known.
- **`groups`** ( `list[str]` , default: *required* ) –

  The groups of the signed-in user.
- **`timezones`** ( `list[str]` , default: *required* ) –

  The timezones the UI offers.
- **`entity_create_allowed` ( alias: `atlas.entity.create.allowed` )** ( `bool` , default: `False` ) –

  Whether the session's user may create entities (ADM-05, AUZ-06).
- **`entity_update_allowed` ( alias: `atlas.entity.update.allowed` )** ( `bool` , default: `False` ) –

  Whether the session's user may update entities (ADM-05, AUZ-06).
- **`csrf_token` ( alias: `_csrfToken` )** ( `str | None` , default: `None` ) –

  The CSRF token mutating requests must carry.

#### csrf\_token

```
csrf_token: str | None = None
```

- Alias: `_csrfToken`

The CSRF token mutating requests must carry.

#### entity\_create\_allowed

```
entity_create_allowed: bool = False
```

- Alias: `atlas.entity.create.allowed`

Whether the session's user may create entities (ADM-05, AUZ-06).

#### entity\_update\_allowed

```
entity_update_allowed: bool = False
```

- Alias: `atlas.entity.update.allowed`

Whether the session's user may update entities (ADM-05, AUZ-06).

#### groups

```
groups: list[str]
```

The groups of the signed-in user.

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

#### timezones

```
timezones: list[str]
```

The timezones the UI offers.

#### user\_name

```
user_name: str | None = None
```

The signed-in user's name, when known.

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

### AtlasStatus

Bases: `AtlasModel`

The body of `GET /api/atlas/admin/status`.

**Show JSON schema:**

```
{
  "description": "The body of ``GET /api/atlas/admin/status``.",
  "properties": {
    "Status": {
      "description": "The service state; the only state is ``ACTIVE``.",
      "title": "Status",
      "type": "string"
    }
  },
  "required": [
    "Status"
  ],
  "title": "AtlasStatus",
  "type": "object"
}
```

Fields:

- **`status` ( alias: `Status` )** ( `str` , default: *required* ) –

  The service state; the only state is `ACTIVE`.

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
status: str
```

- Alias: `Status`

The service state; the only state is `ACTIVE`.

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

### AtlasVersion

Bases: `AtlasModel`

The body of `GET /api/atlas/admin/version`.

**Show JSON schema:**

```
{
  "description": "The body of ``GET /api/atlas/admin/version``.",
  "properties": {
    "Version": {
      "description": "The software version.",
      "title": "Version",
      "type": "string"
    },
    "Revision": {
      "description": "The source revision the software was built from.",
      "title": "Revision",
      "type": "string"
    },
    "Name": {
      "description": "The software name.",
      "title": "Name",
      "type": "string"
    },
    "Description": {
      "description": "A description of the software.",
      "title": "Description",
      "type": "string"
    }
  },
  "required": [
    "Version",
    "Revision",
    "Name",
    "Description"
  ],
  "title": "AtlasVersion",
  "type": "object"
}
```

Fields:

- **`version` ( alias: `Version` )** ( `str` , default: *required* ) –

  The software version.
- **`revision` ( alias: `Revision` )** ( `str` , default: *required* ) –

  The source revision the software was built from.
- **`name` ( alias: `Name` )** ( `str` , default: *required* ) –

  The software name.
- **`description` ( alias: `Description` )** ( `str` , default: *required* ) –

  A description of the software.

#### description

```
description: str
```

- Alias: `Description`

A description of the software.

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
name: str
```

- Alias: `Name`

The software name.

#### revision

```
revision: str
```

- Alias: `Revision`

The source revision the software was built from.

#### version

```
version: str
```

- Alias: `Version`

The software version.

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

### DeleteType

Bases: `StrEnum`

How a delete removes entities: `DEFAULT` defers to the server's setting.

Attributes:

- **`DEFAULT`** –
- **`HARD`** –
- **`SOFT`** –

#### DEFAULT

```
DEFAULT = 'DEFAULT'
```

#### HARD

```
HARD = 'HARD'
```

#### SOFT

```
SOFT = 'SOFT'
```

## aurelius\_atlas\_server\_client.lineage

The Atlas `v2/lineage/{guid}` body, as the server client's contract (CL-12, LM-04).

Moved here from `aurelius_atlas_lineage_model.lineage` by increment 8.4 (DD-203): the body is the *server's* answer — the Aurelius `LineageInfo` wire shape of `libs/m4i-atlas-core` (ADR 055 R4), stated as pydantic (DD-198) so the serving side (5.1's lineage feed) and every calling side (8.2 today) validate one class.

The *flattening* is not here: `PROCESS_TYPES`, `LINEAGE_RULES` and `flatten_relations` are 8.2's app logic and stay in the app (8.4 spec, CL-12).

Type Aliases:

- **`Direction`** –

  The lineage directions Atlas accepts (the legacy's `LineageDirection` enum, LM-01).

Classes:

- **`EntityHeaderLite`** –

  The fields of an Atlas entity header the lineage body carries.
- **`LineageInfo`** –

  The body of Atlas's `v2/lineage/{guid}` answer.
- **`LineageRelation`** –

  One Atlas lineage relation: an edge between two entity guids.

### Direction

```
Direction = Literal['BOTH', 'INPUT', 'OUTPUT']
```

The lineage directions Atlas accepts (the legacy's `LineageDirection` enum, LM-01).

### EntityHeaderLite

Bases: `BaseModel`

The fields of an Atlas entity header the lineage body carries.

**Show JSON schema:**

```
{
  "description": "The fields of an Atlas entity header the lineage body carries.",
  "properties": {
    "guid": {
      "description": "The entity's guid.",
      "format": "uuid",
      "title": "Guid",
      "type": "string"
    },
    "typeName": {
      "default": "",
      "description": "The entity's type name.",
      "title": "Typename",
      "type": "string"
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
      "description": "The entity's display text, when it has one.",
      "title": "Displaytext"
    }
  },
  "required": [
    "guid"
  ],
  "title": "EntityHeaderLite",
  "type": "object"
}
```

Config:

- `populate_by_name`: `True`
- `extra`: `ignore`

Fields:

- **`guid`** ( `UUID` , default: *required* ) –

  The entity's guid.
- **`type_name` ( alias: `typeName` )** ( `str` , default: `''` ) –

  The entity's type name.
- **`display_text` ( alias: `displayText` )** ( `str | None` , default: `None` ) –

  The entity's display text, when it has one.

#### display\_text

```
display_text: str | None = None
```

- Alias: `displayText`

The entity's display text, when it has one.

#### guid

```
guid: UUID
```

The entity's guid.

#### model\_config

```
model_config = ConfigDict(populate_by_name=True, extra='ignore')
```

#### type\_name

```
type_name: str = ''
```

- Alias: `typeName`

The entity's type name.

### LineageInfo

Bases: `BaseModel`

The body of Atlas's `v2/lineage/{guid}` answer.

**Show JSON schema:**

```
{
  "$defs": {
    "EntityHeaderLite": {
      "description": "The fields of an Atlas entity header the lineage body carries.",
      "properties": {
        "guid": {
          "description": "The entity's guid.",
          "format": "uuid",
          "title": "Guid",
          "type": "string"
        },
        "typeName": {
          "default": "",
          "description": "The entity's type name.",
          "title": "Typename",
          "type": "string"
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
          "description": "The entity's display text, when it has one.",
          "title": "Displaytext"
        }
      },
      "required": [
        "guid"
      ],
      "title": "EntityHeaderLite",
      "type": "object"
    },
    "LineageRelation": {
      "description": "One Atlas lineage relation: an edge between two entity guids.",
      "properties": {
        "fromEntityId": {
          "description": "The guid of the source entity.",
          "format": "uuid",
          "title": "Fromentityid",
          "type": "string"
        },
        "relationshipId": {
          "description": "The id of the lineage relation.",
          "title": "Relationshipid",
          "type": "string"
        },
        "toEntityId": {
          "description": "The guid of the target entity.",
          "format": "uuid",
          "title": "Toentityid",
          "type": "string"
        }
      },
      "required": [
        "fromEntityId",
        "relationshipId",
        "toEntityId"
      ],
      "title": "LineageRelation",
      "type": "object"
    }
  },
  "description": "The body of Atlas's ``v2/lineage/{guid}`` answer.",
  "properties": {
    "guidEntityMap": {
      "additionalProperties": {
        "$ref": "#/$defs/EntityHeaderLite"
      },
      "description": "The entity headers of the lineage graph, keyed by guid.",
      "propertyNames": {
        "format": "uuid"
      },
      "title": "Guidentitymap",
      "type": "object"
    },
    "relations": {
      "description": "The lineage edges of the graph.",
      "items": {
        "$ref": "#/$defs/LineageRelation"
      },
      "title": "Relations",
      "type": "array"
    }
  },
  "title": "LineageInfo",
  "type": "object"
}
```

Config:

- `populate_by_name`: `True`
- `extra`: `ignore`

Fields:

- **`guid_entity_map` ( alias: `guidEntityMap` )** ( `dict[UUID, EntityHeaderLite]` , default: *required* ) –

  The entity headers of the lineage graph, keyed by guid.
- **`relations`** ( `list[LineageRelation]` , default: *required* ) –

  The lineage edges of the graph.

#### guid\_entity\_map

```
guid_entity_map: dict[UUID, EntityHeaderLite]
```

- Alias: `guidEntityMap`

The entity headers of the lineage graph, keyed by guid.

#### model\_config

```
model_config = ConfigDict(populate_by_name=True, extra='ignore')
```

#### relations

```
relations: list[LineageRelation]
```

The lineage edges of the graph.

### LineageRelation

Bases: `BaseModel`

One Atlas lineage relation: an edge between two entity guids.

**Show JSON schema:**

```
{
  "description": "One Atlas lineage relation: an edge between two entity guids.",
  "properties": {
    "fromEntityId": {
      "description": "The guid of the source entity.",
      "format": "uuid",
      "title": "Fromentityid",
      "type": "string"
    },
    "relationshipId": {
      "description": "The id of the lineage relation.",
      "title": "Relationshipid",
      "type": "string"
    },
    "toEntityId": {
      "description": "The guid of the target entity.",
      "format": "uuid",
      "title": "Toentityid",
      "type": "string"
    }
  },
  "required": [
    "fromEntityId",
    "relationshipId",
    "toEntityId"
  ],
  "title": "LineageRelation",
  "type": "object"
}
```

Config:

- `populate_by_name`: `True`
- `extra`: `ignore`

Fields:

- **`from_entity_id` ( alias: `fromEntityId` )** ( `UUID` , default: *required* ) –

  The guid of the source entity.
- **`relationship_id` ( alias: `relationshipId` )** ( `str` , default: *required* ) –

  The id of the lineage relation.
- **`to_entity_id` ( alias: `toEntityId` )** ( `UUID` , default: *required* ) –

  The guid of the target entity.

#### from\_entity\_id

```
from_entity_id: UUID
```

- Alias: `fromEntityId`

The guid of the source entity.

#### model\_config

```
model_config = ConfigDict(populate_by_name=True, extra='ignore')
```

#### relationship\_id

```
relationship_id: str
```

- Alias: `relationshipId`

The id of the lineage relation.

#### to\_entity\_id

```
to_entity_id: UUID
```

- Alias: `toEntityId`

The guid of the target entity.

## aurelius\_atlas\_server\_client.aurelius

The Aurelius-native shapes of `/api/aurelius/v1`, as the client's contract (CAV-01..CAV-04, DD-562).

The shapes of the Aurelius-only endpoints — the semantic search's body, the rule vocabulary, one check kind, the rule validation's verdict, the type alias vocabulary, and the view search door's request and answer — are the server app's (`aurelius_atlas_server/models.py`), never Apache Atlas's, so the client cannot import them (DD-562). This module repeats them the way `lineage.py` repeats the lineage body (CL-12): the client and the server state the same wire shape, each in its own library, and each answer still arrives as a model. The view search's cards are the model library's `EntityCard` models, reused whole (DD-309).

`SemanticSearchParameters` extends the model library's `QuickSearchParameters` exactly as the server's does: quick search's parameters plus the `mode`.

Classes:

- **`QualityKind`** –

  One check kind of the rule vocabulary (QRE-01, CAV-04): its dimension, parameters and reason line.
- **`QualityRuleCheck`** –

  The verdict of `POST /quality/rules/validate` (QRE-02/03, DD-476, CAV-04).
- **`QualityVocabulary`** –

  The vocabulary `GET /quality/kinds` answers (QRE-01, DD-475, CAV-04).
- **`SemanticSearchParameters`** –

  Quick search's parameters and the `mode` of a search by meaning (SBM-01, SBM-04, CAV-02).
- **`TypeAlias`** –

  One alias in the context of its base entity type (7.72, TAL-02).
- **`TypeAliasAnswer`** –

  The tenant's curated type alias vocabulary (7.72, TAL-02).
- **`TypeAliasRenameRequest`** –

  The body of a type alias rename (7.73, TAL-10).
- **`TypeAliasRequest`** –

  The body of a type alias create (7.72, TAL-03).
- **`ViewSearchAnswer`** –

  The answer of `POST /api/aurelius/v1/search` (AVR-08, CLV-04).
- **`ViewSearchRequest`** –

  The request of `POST /api/aurelius/v1/search` (AVR-02, DD-584, CLV-04).

### QualityKind

Bases: `AtlasModel`

One check kind of the rule vocabulary (QRE-01, CAV-04): its dimension, parameters and reason line.

**Show JSON schema:**

```
{
  "description": "One check kind of the rule vocabulary (QRE-01, CAV-04): its dimension, parameters and reason line.",
  "properties": {
    "name": {
      "title": "Name",
      "type": "string"
    },
    "dimension": {
      "title": "Dimension",
      "type": "string"
    },
    "required": {
      "items": {
        "type": "string"
      },
      "title": "Required",
      "type": "array"
    },
    "optional": {
      "items": {
        "type": "string"
      },
      "title": "Optional",
      "type": "array"
    },
    "reason": {
      "default": "",
      "title": "Reason",
      "type": "string"
    }
  },
  "required": [
    "name",
    "dimension"
  ],
  "title": "QualityKind",
  "type": "object"
}
```

Fields:

- **`name`** ( `str` , default: *required* ) –
- **`dimension`** ( `str` , default: *required* ) –
- **`required`** ( `list[str]` , default: *required* ) –
- **`optional`** ( `list[str]` , default: *required* ) –
- **`reason`** ( `str` , default: `''` ) –

#### dimension

```
dimension: str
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

#### name

```
name: str
```

#### optional

```
optional: list[str]
```

#### reason

```
reason: str = ''
```

#### required

```
required: list[str]
```

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

### QualityRuleCheck

Bases: `AtlasModel`

The verdict of `POST /quality/rules/validate` (QRE-02/03, DD-476, CAV-04).

A rule the vocabulary reads names its kind and dimension; one it cannot read carries the engine's own reason. Both answer 200 (CAV-04): an unreadable rule is the product of the endpoint, not a rejected request.

**Show JSON schema:**

```
{
  "description": "The verdict of ``POST /quality/rules/validate`` (QRE-02/03, DD-476, CAV-04).\n\nA rule the vocabulary reads names its kind and dimension; one it cannot read\ncarries the engine's own reason. Both answer 200 (CAV-04): an unreadable rule\nis the product of the endpoint, not a rejected request.",
  "properties": {
    "valid": {
      "default": false,
      "title": "Valid",
      "type": "boolean"
    },
    "kind": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Kind"
    },
    "dimension": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Dimension"
    },
    "reason": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Reason"
    }
  },
  "title": "QualityRuleCheck",
  "type": "object"
}
```

Fields:

- **`valid`** ( `bool` , default: `False` ) –
- **`kind`** ( `str | None` , default: `None` ) –
- **`dimension`** ( `str | None` , default: `None` ) –
- **`reason`** ( `str | None` , default: `None` ) –

#### dimension

```
dimension: str | None = None
```

#### kind

```
kind: str | None = None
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

#### reason

```
reason: str | None = None
```

#### valid

```
valid: bool = False
```

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

### QualityVocabulary

Bases: `AtlasModel`

The vocabulary `GET /quality/kinds` answers (QRE-01, DD-475, CAV-04).

**Show JSON schema:**

```
{
  "$defs": {
    "QualityKind": {
      "description": "One check kind of the rule vocabulary (QRE-01, CAV-04): its dimension, parameters and reason line.",
      "properties": {
        "name": {
          "title": "Name",
          "type": "string"
        },
        "dimension": {
          "title": "Dimension",
          "type": "string"
        },
        "required": {
          "items": {
            "type": "string"
          },
          "title": "Required",
          "type": "array"
        },
        "optional": {
          "items": {
            "type": "string"
          },
          "title": "Optional",
          "type": "array"
        },
        "reason": {
          "default": "",
          "title": "Reason",
          "type": "string"
        }
      },
      "required": [
        "name",
        "dimension"
      ],
      "title": "QualityKind",
      "type": "object"
    }
  },
  "description": "The vocabulary ``GET /quality/kinds`` answers (QRE-01, DD-475, CAV-04).",
  "properties": {
    "kinds": {
      "items": {
        "$ref": "#/$defs/QualityKind"
      },
      "title": "Kinds",
      "type": "array"
    },
    "castableTypes": {
      "items": {
        "type": "string"
      },
      "title": "Castabletypes",
      "type": "array"
    },
    "thresholdMin": {
      "default": 0.0,
      "title": "Thresholdmin",
      "type": "number"
    },
    "thresholdMax": {
      "default": 1.0,
      "title": "Thresholdmax",
      "type": "number"
    }
  },
  "title": "QualityVocabulary",
  "type": "object"
}
```

Fields:

- **`kinds`** ( `list[QualityKind]` , default: *required* ) –
- **`castable_types`** ( `list[str]` , default: *required* ) –
- **`threshold_min`** ( `float` , default: `0.0` ) –
- **`threshold_max`** ( `float` , default: `1.0` ) –

#### castable\_types

```
castable_types: list[str]
```

#### kinds

```
kinds: list[QualityKind]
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

#### threshold\_max

```
threshold_max: float = 1.0
```

#### threshold\_min

```
threshold_min: float = 0.0
```

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

### SemanticSearchParameters

Bases: `QuickSearchParameters`

Quick search's parameters and the `mode` of a search by meaning (SBM-01, SBM-04, CAV-02).

`mode` is `semantic` (default) or `hybrid`. The client sends what it was given: the mode and the empty query are the server's `BAD_REQUEST`s (CL-12), checked by no method of the client.

**Show JSON schema:**

```
{
  "$defs": {
    "Condition": {
      "description": "``FilterCriteria.Condition``.",
      "enum": [
        "AND",
        "OR"
      ],
      "title": "Condition",
      "type": "string"
    },
    "FilterCriteria": {
      "description": "``FilterCriteria``: a condition over criteria, or an attribute, an operator and a value.",
      "properties": {
        "attributeName": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Attributename"
        },
        "operator": {
          "$ref": "#/$defs/OperatorField",
          "default": null
        },
        "attributeValue": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Attributevalue"
        },
        "condition": {
          "anyOf": [
            {
              "$ref": "#/$defs/Condition"
            },
            {
              "type": "null"
            }
          ],
          "default": null
        },
        "criterion": {
          "anyOf": [
            {
              "items": {
                "$ref": "#/$defs/FilterCriteria"
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Criterion"
        }
      },
      "title": "FilterCriteria",
      "type": "object"
    },
    "JavaBool": {
      "type": "boolean"
    },
    "JavaInt": {
      "type": "integer"
    },
    "Operator": {
      "description": "``SearchParameters.Operator``: written as its first symbol, read by any (``fromString``).",
      "enum": [
        "LT",
        "GT",
        "LTE",
        "GTE",
        "EQ",
        "NEQ",
        "IN",
        "LIKE",
        "STARTS_WITH",
        "ENDS_WITH",
        "CONTAINS",
        "NOT_CONTAINS",
        "CONTAINS_ANY",
        "CONTAINS_ALL",
        "IS_NULL",
        "NOT_NULL",
        "TIME_RANGE",
        "NOT_EMPTY"
      ],
      "title": "Operator",
      "type": "string"
    },
    "OperatorField": {
      "anyOf": [
        {
          "$ref": "#/$defs/Operator"
        },
        {
          "type": "null"
        }
      ]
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
    "SortOrder": {
      "description": "``org.apache.atlas.SortOrder``.",
      "enum": [
        "ASCENDING",
        "DESCENDING"
      ],
      "title": "SortOrder",
      "type": "string"
    }
  },
  "description": "Quick search's parameters and the ``mode`` of a search by meaning (SBM-01, SBM-04, CAV-02).\n\n``mode`` is ``semantic`` (default) or ``hybrid``. The client sends what it\nwas given: the mode and the empty query are the server's ``BAD_REQUEST``s\n(CL-12), checked by no method of the client.",
  "properties": {
    "query": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Query"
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
    "entityFilters": {
      "anyOf": [
        {
          "$ref": "#/$defs/FilterCriteria"
        },
        {
          "type": "null"
        }
      ],
      "default": null
    },
    "includeSubTypes": {
      "$ref": "#/$defs/JavaBool",
      "default": false
    },
    "excludeDeletedEntities": {
      "$ref": "#/$defs/JavaBool",
      "default": false
    },
    "offset": {
      "$ref": "#/$defs/JavaInt",
      "default": 0
    },
    "limit": {
      "$ref": "#/$defs/JavaInt",
      "default": 0
    },
    "attributes": {
      "$ref": "#/$defs/OptionalNameSet",
      "default": null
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
    "sortOrder": {
      "anyOf": [
        {
          "$ref": "#/$defs/SortOrder"
        },
        {
          "type": "null"
        }
      ],
      "default": null
    },
    "excludeHeaderAttributes": {
      "$ref": "#/$defs/JavaBool",
      "default": false
    },
    "mode": {
      "default": "semantic",
      "title": "Mode",
      "type": "string"
    }
  },
  "title": "SemanticSearchParameters",
  "type": "object"
}
```

Config:

- `alias_generator`: `to_camel`
- `validate_by_alias`: `True`
- `validate_by_name`: `True`
- `validate_assignment`: `True`
- `extra`: `ignore`
- `coerce_numbers_to_str`: `True`

Fields:

- **`query`** ( `str | None` , default: `None` ) –
- **`type_name`** ( `str | None` , default: `None` ) –
- **`entity_filters`** ( `FilterCriteria | None` , default: `None` ) –
- **`include_sub_types`** ( `JavaBool` , default: `False` ) –
- **`exclude_deleted_entities`** ( `JavaBool` , default: `False` ) –
- **`offset`** ( `JavaInt` , default: `0` ) –
- **`limit`** ( `JavaInt` , default: `0` ) –
- **`attributes`** ( `OptionalNameSet` , default: `None` ) –
- **`sort_by`** ( `str | None` , default: `None` ) –
- **`sort_order`** ( `SortOrder | None` , default: `None` ) –
- **`exclude_header_attributes`** ( `JavaBool` , default: `False` ) –
- **`mode`** ( `str` , default: `'semantic'` ) –

#### attributes

```
attributes: OptionalNameSet = None
```

#### entity\_filters

```
entity_filters: FilterCriteria | None = None
```

#### exclude\_deleted\_entities

```
exclude_deleted_entities: JavaBool = False
```

#### exclude\_header\_attributes

```
exclude_header_attributes: JavaBool = False
```

#### include\_sub\_types

```
include_sub_types: JavaBool = False
```

#### limit

```
limit: JavaInt = 0
```

#### mode

```
mode: str = 'semantic'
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

#### offset

```
offset: JavaInt = 0
```

#### query

```
query: str | None = None
```

#### sort\_by

```
sort_by: str | None = None
```

#### sort\_order

```
sort_order: SortOrder | None = None
```

#### type\_name

```
type_name: str | None = None
```

#### search\_parameters

```
search_parameters() -> SearchParameters
```

`createSearchParameters`: the basic search a quick search is (QSR-02).

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

### TypeAlias

Bases: `AtlasModel`

One alias in the context of its base entity type (7.72, TAL-02).

**Show JSON schema:**

```
{
  "description": "One alias in the context of its base entity type (7.72, TAL-02).",
  "properties": {
    "guid": {
      "title": "Guid",
      "type": "string"
    },
    "typeName": {
      "title": "Typename",
      "type": "string"
    },
    "alias": {
      "title": "Alias",
      "type": "string"
    }
  },
  "required": [
    "guid",
    "typeName",
    "alias"
  ],
  "title": "TypeAlias",
  "type": "object"
}
```

Fields:

- **`guid`** ( `str` , default: *required* ) –
- **`type_name`** ( `str` , default: *required* ) –
- **`alias`** ( `str` , default: *required* ) –

#### alias

```
alias: str
```

#### guid

```
guid: str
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
type_name: str
```

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

### TypeAliasAnswer

Bases: `AtlasModel`

The tenant's curated type alias vocabulary (7.72, TAL-02).

**Show JSON schema:**

```
{
  "$defs": {
    "TypeAlias": {
      "description": "One alias in the context of its base entity type (7.72, TAL-02).",
      "properties": {
        "guid": {
          "title": "Guid",
          "type": "string"
        },
        "typeName": {
          "title": "Typename",
          "type": "string"
        },
        "alias": {
          "title": "Alias",
          "type": "string"
        }
      },
      "required": [
        "guid",
        "typeName",
        "alias"
      ],
      "title": "TypeAlias",
      "type": "object"
    }
  },
  "description": "The tenant's curated type alias vocabulary (7.72, TAL-02).",
  "properties": {
    "aliases": {
      "items": {
        "$ref": "#/$defs/TypeAlias"
      },
      "title": "Aliases",
      "type": "array"
    }
  },
  "title": "TypeAliasAnswer",
  "type": "object"
}
```

Fields:

- **`aliases`** ( `list[TypeAlias]` , default: *required* ) –

#### aliases

```
aliases: list[TypeAlias]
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

### TypeAliasRenameRequest

Bases: `AtlasModel`

The body of a type alias rename (7.73, TAL-10).

**Show JSON schema:**

```
{
  "description": "The body of a type alias rename (7.73, TAL-10).",
  "properties": {
    "alias": {
      "default": "",
      "title": "Alias",
      "type": "string"
    }
  },
  "title": "TypeAliasRenameRequest",
  "type": "object"
}
```

Fields:

- **`alias`** ( `str` , default: `''` ) –

#### alias

```
alias: str = ''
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

### TypeAliasRequest

Bases: `AtlasModel`

The body of a type alias create (7.72, TAL-03).

**Show JSON schema:**

```
{
  "description": "The body of a type alias create (7.72, TAL-03).",
  "properties": {
    "typeName": {
      "default": "",
      "title": "Typename",
      "type": "string"
    },
    "alias": {
      "default": "",
      "title": "Alias",
      "type": "string"
    }
  },
  "title": "TypeAliasRequest",
  "type": "object"
}
```

Fields:

- **`type_name`** ( `str` , default: `''` ) –
- **`alias`** ( `str` , default: `''` ) –

#### alias

```
alias: str = ''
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
type_name: str = ''
```

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

### ViewSearchAnswer

Bases: `AtlasModel`

The answer of `POST /api/aurelius/v1/search` (AVR-08, CLV-04).

`cards` holds the 16.1 cards of the page's hits, parsed into the model library's `EntityCard` models (DD-309); `facets` holds each asked field's `{value, count}` entries; `total` counts every hit.

**Show JSON schema:**

```
{
  "$defs": {
    "CardBreadcrumb": {
      "description": "One crumb of a card's trail: the entity named, by GUID, name and type, as its document names it (AVS-01).",
      "properties": {
        "guid": {
          "title": "Guid",
          "type": "string"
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
          "title": "Typename"
        }
      },
      "required": [
        "guid"
      ],
      "title": "CardBreadcrumb",
      "type": "object"
    },
    "CardQuality": {
      "description": "One quality dimension's roll-up on a card: its score, the scores counted, their total, and the rules (AVS-01).\n\n``dimension`` names the dimension or ``overall``; ``rule_guids`` lists the rules behind a field's totals\n(LAS-12). The refused per-rule verdicts ride the card itself, in ``verdicts`` (AVS-11, DD-838).",
      "properties": {
        "dimension": {
          "title": "Dimension",
          "type": "string"
        },
        "score": {
          "default": 0.0,
          "title": "Score",
          "type": "number"
        },
        "count": {
          "default": 0.0,
          "title": "Count",
          "type": "number"
        },
        "total": {
          "default": 0.0,
          "title": "Total",
          "type": "number"
        },
        "ruleGuids": {
          "items": {
            "type": "string"
          },
          "title": "Ruleguids",
          "type": "array"
        }
      },
      "required": [
        "dimension"
      ],
      "title": "CardQuality",
      "type": "object"
    },
    "CardVerdict": {
      "description": "One non-compliant governance verdict on a card: the rule it refuses, named, and the message (AVS-11, DD-838).\n\n``rule`` is the rule's GUID and ``name`` its name; ``message`` is the verdict's ``noncompliant_message``\n(ASG-03). These are the rows the card's governance mark counts and lists (VCF-19); the compliant verdicts\nstay in their index (ASG-03, DD-839).",
      "properties": {
        "rule": {
          "title": "Rule",
          "type": "string"
        },
        "name": {
          "title": "Name",
          "type": "string"
        },
        "message": {
          "title": "Message",
          "type": "string"
        }
      },
      "required": [
        "rule",
        "name",
        "message"
      ],
      "title": "CardVerdict",
      "type": "object"
    },
    "ClassificationSource": {
      "description": "One classification the entity carries by propagation, and the entities it came from (AVS-04).\n\n``typeName`` names the classification; ``entities`` holds the entities the instance is attached to, each with\nthe name the store answered. A source the store no longer has answers an empty list: the tag stays the\nentity's to show, only its origin is unknown.",
      "properties": {
        "typeName": {
          "title": "Typename",
          "type": "string"
        },
        "entities": {
          "items": {
            "$ref": "#/$defs/RelationEntity"
          },
          "title": "Entities",
          "type": "array"
        }
      },
      "required": [
        "typeName"
      ],
      "title": "ClassificationSource",
      "type": "object"
    },
    "EntityCard": {
      "description": "One catalogue entity as a search result, a chip and a badge need it (AVS-01, ADR 064).\n\nThe derived fields \u2014 ``breadcrumb``, ``relations``, ``quality``, ``governed``, ``stale`` \u2014 come from the\nentity's stored App Search document; an entity without one has them empty and ``governed`` absent (AVS-02).\n``displayText`` is the name, or the qualified name when there is no name (AVS-03, DD-582). ``typeAlias``\nis the entity's ``typeAlias`` attribute as a non-empty string, or none (AVS-01, MMS-09): the type name a\nbadge shows in place of ``typeName``. ``definition`` is the description text: the entity's ``description``\nattribute (DD-614, narrowed by 18.8/SPA-05 when the m4i dictionary retired its own ``definition``).\n``stale`` is the stored document's mark and\n``updateTime`` the entity's: the shape's whole freshness claim (AVS-06, DD-583).\n``propagatedClassifications`` names the classifications propagation brought with the entities each came\nfrom: every door that reads them fills it, and a door that answers none leaves it empty (VDR-12, DD-836).\n``verdicts`` holds the refused governance verdicts the door joined from the verdicts index, in rule-name\norder and capped (AVS-11, VDR-13, DD-838); ``governed`` stays the store's judged mark (ASG-06).",
      "properties": {
        "guid": {
          "title": "Guid",
          "type": "string"
        },
        "typeName": {
          "title": "Typename",
          "type": "string"
        },
        "superTypeNames": {
          "items": {
            "type": "string"
          },
          "title": "Supertypenames",
          "type": "array"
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
          "title": "Name"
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
        },
        "displayText": {
          "default": "",
          "title": "Displaytext",
          "type": "string"
        },
        "typeAlias": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Typealias"
        },
        "definition": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Definition"
        },
        "status": {
          "$ref": "#/$defs/EntityStatus",
          "default": "ACTIVE"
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
        "classificationNames": {
          "items": {
            "type": "string"
          },
          "title": "Classificationnames",
          "type": "array"
        },
        "labels": {
          "items": {
            "type": "string"
          },
          "title": "Labels",
          "type": "array"
        },
        "breadcrumb": {
          "items": {
            "$ref": "#/$defs/CardBreadcrumb"
          },
          "title": "Breadcrumb",
          "type": "array"
        },
        "relations": {
          "items": {
            "$ref": "#/$defs/EntityRelation"
          },
          "title": "Relations",
          "type": "array"
        },
        "quality": {
          "items": {
            "$ref": "#/$defs/CardQuality"
          },
          "title": "Quality",
          "type": "array"
        },
        "verdicts": {
          "items": {
            "$ref": "#/$defs/CardVerdict"
          },
          "title": "Verdicts",
          "type": "array"
        },
        "governed": {
          "anyOf": [
            {
              "type": "boolean"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Governed"
        },
        "stale": {
          "default": false,
          "title": "Stale",
          "type": "boolean"
        },
        "hasParent": {
          "default": false,
          "title": "Hasparent",
          "type": "boolean"
        },
        "propagatedClassifications": {
          "items": {
            "$ref": "#/$defs/ClassificationSource"
          },
          "title": "Propagatedclassifications",
          "type": "array"
        }
      },
      "required": [
        "guid",
        "typeName"
      ],
      "title": "EntityCard",
      "type": "object"
    },
    "EntityRelation": {
      "description": "The entities related under one attribute name: a stored pair or the entity's own end (AVS-02, AVS-04).",
      "properties": {
        "attribute": {
          "title": "Attribute",
          "type": "string"
        },
        "entities": {
          "items": {
            "$ref": "#/$defs/RelationEntity"
          },
          "title": "Entities",
          "type": "array"
        }
      },
      "required": [
        "attribute"
      ],
      "title": "EntityRelation",
      "type": "object"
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
    "RelationEntity": {
      "description": "One related entity: its GUID and name, and its type and state where the reader read them (AVS-02, AVS-04).\n\n``breadcrumb`` holds the trail its document stored, top down, so a propagation source's row can show where\nthe source sits, as a card's own trail does (VDR-12, DD-836). Only a related entity read with a document\nthat has parents carries it: a section's end or a source with no trail answers none, so no answer gains a\nkey it did not hold before (AVS-05).",
      "properties": {
        "guid": {
          "title": "Guid",
          "type": "string"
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
          "title": "Typename"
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
        "breadcrumb": {
          "anyOf": [
            {
              "items": {
                "$ref": "#/$defs/CardBreadcrumb"
              },
              "type": "array"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Breadcrumb"
        }
      },
      "required": [
        "guid"
      ],
      "title": "RelationEntity",
      "type": "object"
    },
    "Timestamp": {
      "format": "date-time",
      "type": "string"
    }
  },
  "description": "The answer of ``POST /api/aurelius/v1/search`` (AVR-08, CLV-04).\n\n``cards`` holds the 16.1 cards of the page's hits, parsed into the model\nlibrary's ``EntityCard`` models (DD-309); ``facets`` holds each asked field's\n``{value, count}`` entries; ``total`` counts every hit.",
  "properties": {
    "cards": {
      "items": {
        "$ref": "#/$defs/EntityCard"
      },
      "title": "Cards",
      "type": "array"
    },
    "facets": {
      "additionalProperties": true,
      "title": "Facets",
      "type": "object"
    },
    "total": {
      "default": 0,
      "title": "Total",
      "type": "integer"
    }
  },
  "title": "ViewSearchAnswer",
  "type": "object"
}
```

Fields:

- **`cards`** ( `list[EntityCard]` , default: *required* ) –
- **`facets`** ( `dict[str, Any]` , default: *required* ) –
- **`total`** ( `int` , default: `0` ) –

#### cards

```
cards: list[EntityCard]
```

#### facets

```
facets: dict[str, Any]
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

#### total

```
total: int = 0
```

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

### ViewSearchRequest

Bases: `AtlasModel`

The request of `POST /api/aurelius/v1/search` (AVR-02, DD-584, CLV-04).

The view search door's own shape, mirroring the server's model of it: flat `limit`/`offset` paging, `filters` by field name or `all`/`any`/`none`, `facets` a list of field names or an object of them with sizes, `sort` one field or a list of them. The door reads the raw body and answers any unknown key itself (AVR-13), so this model documents the shape rather than enforcing it — as the server's own model states, and as `SemanticSearchParameters` sends no mode check (CL-12), this client sends no filter or facet check either.

**Show JSON schema:**

```
{
  "description": "The request of ``POST /api/aurelius/v1/search`` (AVR-02, DD-584, CLV-04).\n\nThe view search door's own shape, mirroring the server's model of it: flat\n``limit``/``offset`` paging, ``filters`` by field name or ``all``/``any``/``none``,\n``facets`` a list of field names or an object of them with sizes, ``sort`` one\nfield or a list of them. The door reads the raw body and answers any unknown\nkey itself (AVR-13), so this model documents the shape rather than enforcing\nit \u2014 as the server's own model states, and as ``SemanticSearchParameters``\nsends no mode check (CL-12), this client sends no filter or facet check either.",
  "properties": {
    "query": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Query"
    },
    "mode": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Mode"
    },
    "filters": {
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
      "title": "Filters"
    },
    "facets": {
      "anyOf": [
        {
          "items": {
            "type": "string"
          },
          "type": "array"
        },
        {
          "additionalProperties": true,
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Facets"
    },
    "sort": {
      "default": null,
      "title": "Sort"
    },
    "limit": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Limit"
    },
    "offset": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Offset"
    }
  },
  "title": "ViewSearchRequest",
  "type": "object"
}
```

Fields:

- **`query`** ( `str | None` , default: `None` ) –
- **`mode`** ( `str | None` , default: `None` ) –

  `keyword` (default), `semantic` or `hybrid` (ASV-01).
- **`filters`** ( `dict[str, Any] | None` , default: `None` ) –
- **`facets`** ( `list[str] | dict[str, Any] | None` , default: `None` ) –
- **`sort`** ( `Any` , default: `None` ) –
- **`limit`** ( `int | None` , default: `None` ) –
- **`offset`** ( `int | None` , default: `None` ) –

#### facets

```
facets: list[str] | dict[str, Any] | None = None
```

#### filters

```
filters: dict[str, Any] | None = None
```

#### limit

```
limit: int | None = None
```

#### mode

```
mode: str | None = None
```

`keyword` (default), `semantic` or `hybrid` (ASV-01).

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

#### offset

```
offset: int | None = None
```

#### query

```
query: str | None = None
```

#### sort

```
sort: Any = None
```

#### to\_json

```
to_json() -> dict[str, Any]
```

The JSON Atlas writes for this model: Java names, null fields left out, empty ones kept (TDM-02).

Untyped values keep their Python types (`Decimal`, `datetime`) for `codec.dumps` (VAL-01, DD-039).

## aurelius\_atlas\_server\_client.client

The async client for the Atlas metadata API (CL-01..CL-05, CL-11; DD-203, DD-204, DD-205).

One client per server: constructed from an externally built `httpx.AsyncClient` and a token source, reading no environment variables (CL-01) — the app builds the httpx client from its own settings (TLS, timeout) and passes it in. The request paths are relative, appended to that client's base URL, so a URL with a trailing slash — the `str()` of a pydantic `HttpUrl` — works as given (CL-01); the builder closes the pool, the API client never touches its lifecycle. Because the client arrives from outside, tests hand over one built on a `MockTransport` and no socket opens (CL-02, the DD-200 seam made async). Every request carries `authorization: Bearer <token>` from the token source (CL-03); a non-2xx answer raises :class:`AtlasClientError` with the status and the server's `{errorCode, errorMessage}` when the body parses (CL-04); an unreachable upstream propagates as `httpx`'s own error — mapping it to an HTTP status is the app's job (LM-07's DV-80), not the client's (CL-05).

The paths mirror the server's routes verbatim: `routes/admin.py` under `/api/atlas/admin` (the 8.4 reads plus the 8.11 writes, CLW-01..CLW-07), `routes/types.py` under `/api/atlas/v2/types`, the entity routes of `routes/entity.py` under `/api/atlas/v2/entity` (CLE-01..CLE-12, 8.9), the glossary routes of `routes/glossary.py` under `/api/atlas/v2/glossary` (CLG-01..CLG-09, 8.10), the relationship routes of `routes/relationship.py` under `/api/atlas/v2/relationship` (CLR-01..CLR-04, 8.11), the discovery routes of `routes/discovery.py` under `/api/atlas/v2/search` (the seven 8.4 searches, CL-13, plus the DSL search and the saved searches, CSD-01..CSD-06, 8.12), the lineage feed of `routes/lineage.py` under `/api/atlas/v2/lineage` (CL-60..CL-63, 8.8), the Aurelius-native routes of `routes/quality.py` and `routes/search_by_meaning.py` under `/api/aurelius/v1` (CAV-01..CAV-04, 8.24), the type alias vocabulary of `routes/type_aliases.py` under `/api/aurelius/v1` (TAL-02..TAL-06, TAL-10, 7.72), the view doors of `routes/view_search.py` and `routes/view_entity.py` under `/api/aurelius/v1` (CLV-01..CLV-04, 20.1), and the ten admin routes of 6.3 and 6.4 that joined `routes/admin.py` after 8.11 (CLW-08..CLW-12, 8.24).

Type Aliases:

- **`GlossarySort`** –

  The glossary reads' `sort` parameter (CLG-02, GLS-05).
- **`TokenSource`** –

  Where the bearer token comes from: a fixed token, or a callable that yields one.

Classes:

- **`AdminApi`** –

  The admin resource of an :class:`AtlasClient` (CL-11): `client.admin`.
- **`AtlasClient`** –

  The client for one Atlas metadata server (CL-11, DD-203, DD-205).
- **`AtlasClientError`** –

  A non-2xx answer from the Atlas server, with the status and the error body (CL-04).
- **`AureliusApi`** –

  The Aurelius-native resource of an :class:`AtlasClient` (CAV-01..CAV-04): `client.aurelius`.
- **`EntityApi`** –

  The entity resource of an :class:`AtlasClient` (CLE-01..CLE-12): `client.entity`.
- **`GlossaryApi`** –

  The glossary resource of an :class:`AtlasClient` (CLG-01..CLG-09): `client.glossary`.
- **`LineageApi`** –

  The lineage resource of an :class:`AtlasClient` (CL-61..CL-63): `client.lineage`.
- **`RelationshipApi`** –

  The relationship resource of an :class:`AtlasClient` (CLR-01..CLR-04): `client.relationship`.
- **`SearchApi`** –

  The discovery resource of an :class:`AtlasClient` (CL-13): `client.search`.
- **`TypeAliasesApi`** –

  The tenant's curated type alias vocabulary (7.72, TAL-02..TAL-06, TAL-10): `client.type_aliases`.
- **`TypesApi`** –

  The typedef resource of an :class:`AtlasClient` (CL-11): `client.types`.
- **`ViewApi`** –

  The view family's doors of an :class:`AtlasClient` (CLV-01..CLV-04): `client.view`.
- **`ViewVersionConflictError`** –

  The mutation door's stale save: the conflict beside the stored view (CLV-03, AVW-04, DD-591).

Attributes:

- **`ADMIN_ROOT`** –
- **`AURELIUS_ROOT`** –

  The route prefixes of the server's resources (`routes/admin.py`, `routes/types.py`,
- **`CLIENT_ERROR`** –

  The status where an answer becomes an error: the client-error boundary (CL-04).
- **`CONFLICT`** –

  The status of the mutation door's stale save (AVW-04, CLV-03).
- **`DEFAULT_TIMEOUT_SECONDS`** –

  The suggested request timeout, seconds — for the httpx client an app builds for this one (CL-01).
- **`DISCOVERY_ROOT`** –
- **`ENTITY_ROOT`** –
- **`GLOSSARY_ROOT`** –
- **`KIND_PATHS`** (`dict[TypeCategory, str]`) –

  The path segment of each kind's lookups, mirroring `routes/types.py`'s `KIND_PATHS` (CL-11).
- **`LINEAGE_ROOT`** –
- **`NO_CONTENT`** –

  The status a saved-searches read answers when the user has no profile (CSD-03, SVS-04).
- **`RELATIONSHIP_ROOT`** –
- **`TYPES_ROOT`** –

### ADMIN\_ROOT

```
ADMIN_ROOT = 'api/atlas/admin'
```

### AURELIUS\_ROOT

```
AURELIUS_ROOT = 'api/aurelius/v1'
```

The route prefixes of the server's resources (`routes/admin.py`, `routes/types.py`, `routes/discovery.py`, `routes/entity.py`, `routes/glossary.py`, `routes/relationship.py`, `routes/lineage.py`, and the Aurelius-native `routes/quality.py` and `routes/search_by_meaning.py`, CAV-01).

Relative to the httpx client's base URL (CL-01): httpx appends them, so the base URL the app passes — trailing slash included, as a pydantic `HttpUrl` renders one — works as given. `LINEAGE_ROOT` carries the prefix too (CL-60): the server mounts its feed at `/api/atlas/v2/lineage`, as every other resource (DD-308).

### CLIENT\_ERROR

```
CLIENT_ERROR = 400
```

The status where an answer becomes an error: the client-error boundary (CL-04).

### CONFLICT

```
CONFLICT = 409
```

The status of the mutation door's stale save (AVW-04, CLV-03).

### DEFAULT\_TIMEOUT\_SECONDS

```
DEFAULT_TIMEOUT_SECONDS = 10.0
```

The suggested request timeout, seconds — for the httpx client an app builds for this one (CL-01).

### DISCOVERY\_ROOT

```
DISCOVERY_ROOT = 'api/atlas/v2/search'
```

### ENTITY\_ROOT

```
ENTITY_ROOT = 'api/atlas/v2/entity'
```

### GLOSSARY\_ROOT

```
GLOSSARY_ROOT = 'api/atlas/v2/glossary'
```

### KIND\_PATHS

```
KIND_PATHS: dict[TypeCategory, str] = {
    TypeCategory.ENUM: "enumdef",
    TypeCategory.STRUCT: "structdef",
    TypeCategory.CLASSIFICATION: "classificationdef",
    TypeCategory.ENTITY: "entitydef",
    TypeCategory.RELATIONSHIP: "relationshipdef",
    TypeCategory.BUSINESS_METADATA: "businessmetadatadef",
}
```

The path segment of each kind's lookups, mirroring `routes/types.py`'s `KIND_PATHS` (CL-11).

### LINEAGE\_ROOT

```
LINEAGE_ROOT = 'api/atlas/v2/lineage'
```

### NO\_CONTENT

```
NO_CONTENT = 204
```

The status a saved-searches read answers when the user has no profile (CSD-03, SVS-04).

### RELATIONSHIP\_ROOT

```
RELATIONSHIP_ROOT = 'api/atlas/v2/relationship'
```

### TYPES\_ROOT

```
TYPES_ROOT = 'api/atlas/v2/types'
```

### GlossarySort

```
GlossarySort = Literal['ASC', 'DESC']
```

The glossary reads' `sort` parameter (CLG-02, GLS-05).

The wire vocabulary is the server's own: `routes/glossary.py` reads anything but `DESC` as ascending, so `ASC` — the default — travels as absence. `aurelius-atlas-model`'s `SortOrder` is a different vocabulary (`ASCENDING`/`DESCENDING`, the search parameter) and is not this one.

### TokenSource

```
TokenSource = str | Callable[[], str]
```

Where the bearer token comes from: a fixed token, or a callable that yields one.

The callable shape is 8.2's forwarding (LM-04): a route passes a source that yields the caller's own token, so the client sends the browser's credential upstream.

### AdminApi

```
AdminApi(api: _Api)
```

The admin resource of an :class:`AtlasClient` (CL-11): `client.admin`.

Methods:

- **`ageout_audits`** –

  `POST /audits/ageout`: the agings the criteria ask for, queued as tasks (AGE-01..AGE-03, CLW-11).
- **`audit_details`** –

  `GET /audit/{auditGuid}/details`: the entity headers a purge's audit names (ADA-05, CLW-10).
- **`audits`** –

  `POST /audits`: the admin audits the search parameters find (ADA-04, CLW-11).
- **`delete_tasks`** –

  `DELETE /tasks`: the tasks of the guids given, removed (TSK-06, CLW-06). Answers 204.
- **`export`** –

  `POST /export`: the export ZIP, as bytes and content type (EXP-01..EXP-06, CLW-03, DD-310).
- **`export_import_audit`** –

  `GET /expimp/audit`: the audit entries of the values given (REP-05, CLW-10).
- **`import_data`** –

  `POST /import`: the export ZIP imported as the request asks (IMS-01..IMS-05, CLW-04, DD-310).
- **`import_file`** –

  `POST /importfile`: the ZIP named by the request's `fileName` option (IMS-06, DV-125, CLW-05).
- **`liveness`** –

  `GET /api/atlas/admin/liveness` — the plain-text answer (ADM-03).
- **`metrics`** –

  `GET /metrics`: the counts and the server's stats (MET-01..MET-04, CLW-08).
- **`metrics_charts`** –

  `GET /metricsstats/charts`: per type name, its counts in the range by state (MHS-04, CLW-09).
- **`metrics_in_range`** –

  `GET /metricsstats/range`: the metrics stored in the range (MHS-03, CLW-09).
- **`metrics_stat`** –

  `GET /metricsstat/{collectionTime}`: the metric stored at that time (MHS-02, CLW-09).
- **`metrics_stats`** –

  `GET /metricsstats`: every stored metric, the latest first (MHS-02, CLW-08).
- **`patches`** –

  `GET /patches`: the typedef patch records (ENS-10, CLW-01).
- **`purge`** –

  `PUT /purge`: the `DELETED` entities of the guid array, removed (EDL-01..EDL-03, CLW-02).
- **`readiness`** –

  `GET /api/atlas/admin/readiness` — the plain-text answer.
- **`server`** –

  `GET /server/{serverName}`: the catalogue of the full name, with its replication (REP-01, CLW-10).
- **`session`** –

  `GET /api/atlas/admin/session` (ADM-05).
- **`status`** –

  `GET /api/atlas/admin/status` (ADM-02).
- **`tasks`** –

  `GET /tasks`: the tasks of the guids given, or every task (TSK-06, CLW-06).
- **`version`** –

  `GET /api/atlas/admin/version` (ADM-01).

#### ageout\_audits

```
ageout_audits(
    criteria: AuditReductionCriteria | None = None, *, use_audit_config: bool = False
) -> list[AtlasTask] | None
```

`POST /audits/ageout`: the agings the criteria ask for, queued as tasks (AGE-01..AGE-03, CLW-11).

`use_audit_config` sends `useAuditConfig=true` — the configuration's aging, its criteria ignored — and travels only when set. The 204 of an aging that queued nothing returns `None`; `None` and `[]` stay apart (CSD-03's rule, taken up for the same reason, DD-561).

#### audit\_details

```
audit_details(audit_guid: str, *, limit: int = 10, offset: int = 0) -> list[AtlasEntityHeader]
```

`GET /audit/{auditGuid}/details`: the entity headers a purge's audit names (ADA-05, CLW-10).

The route reads no admin privilege, only the entity read of each entry; the client sends no more than the token it was given (DD-307).

#### audits

```
audits(parameters: AuditSearchParameters | None = None) -> list[AtlasAuditEntry]
```

`POST /audits`: the admin audits the search parameters find (ADA-04, CLW-11).

No parameter asks for every entry: the client sends no body then. It needs the `ADMIN_AUDITS` privilege, which the server checks.

#### delete\_tasks

```
delete_tasks(guids: Sequence[str]) -> None
```

`DELETE /tasks`: the tasks of the guids given, removed (TSK-06, CLW-06). Answers 204.

#### export

```
export(request: AtlasExportRequest | None = None) -> tuple[bytes, str]
```

`POST /export`: the export ZIP, as bytes and content type (EXP-01..EXP-06, CLW-03, DD-310).

No request is the empty one the server builds from a missing body (DV-120) — the client sends no options it was not given. The 204 the server answers for an empty export asked to omit its ZIP (EXP-05) returns `(b"", "")`.

#### export\_import\_audit

```
export_import_audit(
    *,
    server_name: str | None = None,
    user_name: str | None = None,
    operation: str | None = None,
    start_time: int | None = None,
    end_time: int | None = None,
    limit: int = 0,
    offset: int = 0,
) -> list[ExportImportAuditEntry]
```

`GET /expimp/audit`: the audit entries of the values given (REP-05, CLW-10).

The server matches the server name at either end; a value left out matches any entry on it.

#### import\_data

```
import_data(content: bytes, request: AtlasImportRequest | None = None) -> AtlasImportResult
```

`POST /import`: the export ZIP imported as the request asks (IMS-01..IMS-05, CLW-04, DD-310).

The `data` part carries the bytes; the `request` part, when given, is a plain text field holding the request as JSON (DD-313) — never a file path (CL-64).

#### import\_file

```
import_file(request: AtlasImportRequest) -> AtlasImportResult
```

`POST /importfile`: the ZIP named by the request's `fileName` option (IMS-06, DV-125, CLW-05).

The server opens the name from its import folder; the client reads no folder of its own (DD-310) — the name travels as the request's option.

#### liveness

```
liveness() -> str
```

`GET /api/atlas/admin/liveness` — the plain-text answer (ADM-03).

#### metrics

```
metrics() -> AtlasMetrics
```

`GET /metrics`: the counts and the server's stats (MET-01..MET-04, CLW-08).

#### metrics\_charts

```
metrics_charts(start_time: int, end_time: int, type_names: Sequence[str] = ()) -> AtlasMetricsCharts
```

`GET /metricsstats/charts`: per type name, its counts in the range by state (MHS-04, CLW-09).

#### metrics\_in\_range

```
metrics_in_range(start_time: int, end_time: int, *, type_names: Sequence[str] = ()) -> list[AtlasMetricsStat]
```

`GET /metricsstats/range`: the metrics stored in the range (MHS-03, CLW-09).

Each type name travels as a repeated `typeName`.

#### metrics\_stat

```
metrics_stat(collection_time: int) -> AtlasMetricsStat
```

`GET /metricsstat/{collectionTime}`: the metric stored at that time (MHS-02, CLW-09).

#### metrics\_stats

```
metrics_stats(*, min_info: bool = True) -> list[AtlasMetricsStat]
```

`GET /metricsstats`: every stored metric, the latest first (MHS-02, CLW-08).

`mininfo` travels on every call, true or false: the route's Java default is true, so an absent parameter would answer the full statistics when the caller asked without them (DD-561).

#### patches

```
patches() -> list[AtlasPatch]
```

`GET /patches`: the typedef patch records (ENS-10, CLW-01).

Unwrapped from the server's `{"patches": [...]}` envelope.

#### purge

```
purge(guids: Sequence[str]) -> EntityMutationResponse
```

`PUT /purge`: the `DELETED` entities of the guid array, removed (EDL-01..EDL-03, CLW-02).

An empty list still sends `[]`: the server reads a missing or non-array body as `BAD_REQUEST` (DV-10), never as "purge nothing".

#### readiness

```
readiness() -> str
```

`GET /api/atlas/admin/readiness` — the plain-text answer.

An `AtlasClientError` when the server is not ready (ADM-04).

#### server

```
server(server_name: str) -> AtlasServer
```

`GET /server/{serverName}`: the catalogue of the full name, with its replication (REP-01, CLW-10).

#### session

```
session() -> AtlasSessionInfo
```

`GET /api/atlas/admin/session` (ADM-05).

#### status

```
status() -> AtlasStatus
```

`GET /api/atlas/admin/status` (ADM-02).

#### tasks

```
tasks(guids: Sequence[str] | None = None) -> list[AtlasTask]
```

`GET /tasks`: the tasks of the guids given, or every task (TSK-06, CLW-06).

Each guid travels as a repeated `guids` parameter; none given sends no parameter, which the server reads as "every task".

#### version

```
version() -> AtlasVersion
```

`GET /api/atlas/admin/version` (ADM-01).

### AtlasClient

```
AtlasClient(http: AsyncClient, token: TokenSource)
```

The client for one Atlas metadata server (CL-11, DD-203, DD-205).

Parameters:

- #### **`http`**

  (`AsyncClient`) –

  The `httpx.AsyncClient` to speak through, built by the caller — its builder owns its lifecycle, this client only speaks through it. Its base URL carries the server root; the paths here are relative to it.
- #### **`token`**

  (`TokenSource`) –

  The bearer token source (CL-03).

Methods:

- **`get_lineage`** –

  The alias of `lineage.get` (CL-61, DD-308) — use `client.lineage.get`.
- **`with_token`** –

  The same client speaking with `token` — sharing the connection pool (CL-03, LM-04).

Attributes:

- **`admin`** –
- **`aurelius`** –
- **`entity`** –
- **`glossary`** –
- **`lineage`** –
- **`relationship`** –
- **`search`** –
- **`type_aliases`** –
- **`types`** –
- **`view`** –

#### admin

```
admin = AdminApi(api)
```

#### aurelius

```
aurelius = AureliusApi(api)
```

#### entity

```
entity = EntityApi(api)
```

#### glossary

```
glossary = GlossaryApi(api)
```

#### lineage

```
lineage = LineageApi(api)
```

#### relationship

```
relationship = RelationshipApi(api)
```

#### search

```
search = SearchApi(api)
```

#### type\_aliases

```
type_aliases = TypeAliasesApi(api)
```

#### types

```
types = TypesApi(api)
```

#### view

```
view = ViewApi(api)
```

#### get\_lineage

```
get_lineage(guid: UUID, depth: int = 3, direction: Direction = 'BOTH') -> LineageInfo
```

The alias of `lineage.get` (CL-61, DD-308) — use `client.lineage.get`.

Kept for one release-cycle for the 8.2 app, which calls it. It speaks the fixed path now (`api/atlas/v2/lineage`, the mounted route) — the old bare `v2/lineage` answered 404 against this workspace's server.

Raises:

- `AtlasClientError` –

  Any non-2xx answer, including the 404 of a guid with no lineage (LM-05) — the caller maps the statuses.

#### with\_token

```
with_token(token: TokenSource) -> AtlasClient
```

The same client speaking with `token` — sharing the connection pool (CL-03, LM-04).

A route that forwards the caller's token binds one per request; closing the pool is its builder's job, not the wrapper's.

### AtlasClientError

```
AtlasClientError(status_code: int, info: AtlasErrorInfo | None)
```

Bases: `RuntimeError`

A non-2xx answer from the Atlas server, with the status and the error body (CL-04).

Attributes:

- **`info`** –

  The server's `{errorCode, errorMessage}`, when the body parsed as one.
- **`status_code`** –

  The HTTP status the server answered with.

#### info

```
info = info
```

The server's `{errorCode, errorMessage}`, when the body parsed as one.

#### status\_code

```
status_code = status_code
```

The HTTP status the server answered with.

### AureliusApi

```
AureliusApi(api: _Api)
```

The Aurelius-native resource of an :class:`AtlasClient` (CAV-01..CAV-04): `client.aurelius`.

The paths mirror `routes/search_by_meaning.py` and `routes/quality.py`, the Aurelius-only endpoints beside the Atlas ones (SBM, QRE). The bodies the Atlas routes share are `aurelius-atlas-model`'s, reused whole (DD-309); the four Aurelius-only shapes are this library's (DD-562), the `lineage.py` precedent (CL-12).

Methods:

- **`quality_kinds`** –

  `GET /quality/kinds`: the closed rule vocabulary of the engine (QRE-01, DD-475, CAV-04).
- **`semantic_search`** –

  `POST /search/semantic`: the quick search by meaning (SBM-01..SBM-04, SBM-06, SBM-07, CAV-02).
- **`similar_entities`** –

  `GET /entity/guid/{guid}/similar`: the entities nearest to the entity's embedding (SBM-05, SBM-07, CAV-03).
- **`validate_quality_rule`** –

  `POST /quality/rules/validate`: a draft rule through the server's parser (QRE-02, QRE-03, DD-476, CAV-04).

#### quality\_kinds

```
quality_kinds() -> QualityVocabulary
```

`GET /quality/kinds`: the closed rule vocabulary of the engine (QRE-01, DD-475, CAV-04).

#### semantic\_search

```
semantic_search(parameters: SemanticSearchParameters) -> AtlasQuickSearchResult
```

`POST /search/semantic`: the quick search by meaning (SBM-01..SBM-04, SBM-06, SBM-07, CAV-02).

The `semantic`/`hybrid` mode rides the body. The client validates no mode and no query (CL-12): the server answers `BAD_REQUEST` for another mode, an empty query, or a `sortBy`.

#### similar\_entities

```
similar_entities(
    guid: str, *, type_name: str | None = None, exclude_deleted_entities: bool = False, limit: int = 0, offset: int = 0
) -> AtlasQuickSearchResult
```

`GET /entity/guid/{guid}/similar`: the entities nearest to the entity's embedding (SBM-05, SBM-07, CAV-03).

The entity itself is left out by the server.

#### validate\_quality\_rule

```
validate_quality_rule(attributes: Mapping[str, Any]) -> QualityRuleCheck
```

`POST /quality/rules/validate`: a draft rule through the server's parser (QRE-02, QRE-03, DD-476, CAV-04).

Both answers are 200s (CAV-04): the rule the vocabulary cannot read is the endpoint's product, and its `{valid: false, reason}` arrives as the check's `reason`, raised by no client method.

### EntityApi

```
EntityApi(api: _Api)
```

The entity resource of an :class:`AtlasClient` (CLE-01..CLE-12): `client.entity`.

The paths mirror `routes/entity.py` (37 routes); the bodies are `aurelius-atlas-model`'s, reused whole (DD-309). The client validates no request body the server validates — it sends the model's `to_json()` and lets the server answer (CLE-12). A unique-attribute read or delete renders each entry as an `attr:<name>` query parameter, the bulk read as `attr_<n>:<name>`, 1-based, in order (CLE-03).

Methods:

- **`add_classifications`** –

  `POST /guid/{g}/classifications`: attach the classifications (CLS-04, CLE-05). Answers 204.
- **`add_classifications_by_unique_attributes`** –

  `POST /uniqueAttribute/type/{t}/classifications`: attach the classifications (CLS-06, CLE-03, CLE-05).
- **`add_labels`** –

  `PUT /guid/{g}/labels`: these labels added to the entity's (LBL-01, LBL-03, CLE-06). Answers 204.
- **`add_labels_by_unique_attributes`** –

  `PUT /uniqueAttribute/type/{t}/labels`: added to that entity's labels (LBL-03, CLE-03, CLE-06).
- **`add_or_update_business_metadata`** –

  `POST /guid/{g}/businessmetadata`: the values set, all replaced with `is_overwrite` (BMD-01, CLE-07).
- **`add_or_update_business_metadata_of`** –

  `POST /guid/{g}/businessmetadata/{bm}`: one metadata's values set (BMD-03, CLE-07). Answers 204.
- **`associate_classification`** –

  `POST /bulk/classification`: attach one classification to many entities (CLS-07, CLE-01). Answers 204.
- **`audit_events`** –

  `GET /{guid}/audit`: the entity's audit events (AUD-06..AUD-09, CLE-10).
- **`business_metadata_template`** –

  `GET /businessmetadata/import/template`: the download as bytes and content type (BMI-01, CLE-09, CL-64).
- **`by_guid`** –

  `GET /guid/{guid}`: the entity and the entities it owns (ERD-02, CLE-02).
- **`by_guids`** –

  `GET /bulk`: the entities of every `guid`, in order (ERD-01, CLE-02).
- **`by_unique_attributes`** –

  `GET /uniqueAttribute/type/{t}`: the entity holding the `attr:` values (ERD-08, CLE-02, CLE-03).
- **`changed_classifications`** –

  `GET /bulk/headers`: the entities whose classifications changed since `since` (CAU-07, CLE-11).
- **`create_or_update`** –

  `POST ""`: create the entity, and the entities it names, or update them (EWR-02).
- **`create_or_update_bulk`** –

  `POST /bulk`: create or update every entity (EWR-02).
- **`delete_by_guid`** –

  `DELETE /guid/{guid}`: the entity and what it owns (EDL-01, CLE-04).
- **`delete_by_guids`** –

  `DELETE /bulk`: the entities of every `guid` and what they own (EDL-01, CLE-04).
- **`delete_by_unique_attributes`** –

  `DELETE /uniqueAttribute/type/{t}`: the entity holding the values (EDL-02, CLE-03, CLE-04).
- **`delete_classification`** –

  `DELETE /guid/{g}/classification/{c}`: remove it (CLS-09, CLE-05). Answers 204.
- **`delete_classification_by_unique_attributes`** –

  `DELETE /uniqueAttribute/type/{t}/classification/{c}`: remove it (CLS-06, CLE-03, CLE-05).
- **`entities_by_unique_attributes`** –

  `GET /bulk/uniqueAttribute/type/{t}`: the entity each `attr_<n>:` set finds (ERD-08, CLE-02, CLE-03).
- **`get_classification`** –

  `GET /guid/{g}/classification/{c}`: the entity's classification of the name (CLS-03).
- **`get_classifications`** –

  `GET /guid/{g}/classifications`: the entity's classifications, as a `PList` (CLS-03).
- **`header_by_guid`** –

  `GET /guid/{guid}/header`: the entity's header with its classifications (ERD-07).
- **`header_by_unique_attributes`** –

  `GET /uniqueAttribute/type/{t}/header`: the header of the entity holding the values (ERD-07, CLE-03).
- **`import_business_metadata`** –

  `POST /businessmetadata/import`: the file's rows applied (BMI-02..BMI-05, CLE-09, CL-64).
- **`partial_update_attribute`** –

  `PUT /guid/{guid}`: set the attribute `name` of the entity to `value` (EWR-15).
- **`partial_update_by_unique_attributes`** –

  `PUT /uniqueAttribute/type/{t}`: partially update the entity holding the values (EWR-14, CLE-03).
- **`remove_business_metadata`** –

  `DELETE /guid/{g}/businessmetadata`: the body's attributes removed (BMD-05, CLE-07). Answers 204.
- **`remove_business_metadata_of`** –

  `DELETE /guid/{g}/businessmetadata/{bm}`: one metadata's attributes, or all, removed (BMD-05, CLE-07).
- **`remove_labels`** –

  `DELETE /guid/{g}/labels`: these labels taken from the entity's (LBL-01, LBL-04, CLE-06). Answers 204.
- **`remove_labels_by_unique_attributes`** –

  `DELETE /uniqueAttribute/type/{t}/labels`: taken from that entity's labels (LBL-04, CLE-03, CLE-06).
- **`set_classifications`** –

  `POST /bulk/setClassifications`: each header's entity gets its classifications (CLA-04, CLE-08).
- **`set_labels`** –

  `POST /guid/{g}/labels`: the entity's labels become these (LBL-01, LBL-02, CLE-06). Answers 204.
- **`set_labels_by_unique_attributes`** –

  `POST /uniqueAttribute/type/{t}/labels`: the entity holding the values gets the labels (LBL-02, CLE-06).
- **`update_classifications`** –

  `PUT /guid/{g}/classifications`: change the entity's classifications (CLS-08, CLE-05). Answers 204.
- **`update_classifications_by_unique_attributes`** –

  `PUT /uniqueAttribute/type/{t}/classifications`: change them (CLS-06, CLE-03, CLE-05). Answers 204.

#### add\_classifications

```
add_classifications(guid: str, classifications: Sequence[AtlasClassification]) -> None
```

`POST /guid/{g}/classifications`: attach the classifications (CLS-04, CLE-05). Answers 204.

#### add\_classifications\_by\_unique\_attributes

```
add_classifications_by_unique_attributes(
    type_name: str, attributes: Mapping[str, Any], classifications: Sequence[AtlasClassification]
) -> None
```

`POST /uniqueAttribute/type/{t}/classifications`: attach the classifications (CLS-06, CLE-03, CLE-05).

#### add\_labels

```
add_labels(guid: str, labels: Sequence[str]) -> None
```

`PUT /guid/{g}/labels`: these labels added to the entity's (LBL-01, LBL-03, CLE-06). Answers 204.

#### add\_labels\_by\_unique\_attributes

```
add_labels_by_unique_attributes(type_name: str, attributes: Mapping[str, Any], labels: Sequence[str]) -> None
```

`PUT /uniqueAttribute/type/{t}/labels`: added to that entity's labels (LBL-03, CLE-03, CLE-06).

#### add\_or\_update\_business\_metadata

```
add_or_update_business_metadata(
    guid: str, attributes: Mapping[str, Mapping[str, Any] | None], *, is_overwrite: bool = False
) -> None
```

`POST /guid/{g}/businessmetadata`: the values set, all replaced with `is_overwrite` (BMD-01, CLE-07).

#### add\_or\_update\_business\_metadata\_of

```
add_or_update_business_metadata_of(guid: str, bm_name: str, attributes: Mapping[str, Any]) -> None
```

`POST /guid/{g}/businessmetadata/{bm}`: one metadata's values set (BMD-03, CLE-07). Answers 204.

#### associate\_classification

```
associate_classification(request_body: ClassificationAssociateRequest) -> None
```

`POST /bulk/classification`: attach one classification to many entities (CLS-07, CLE-01). Answers 204.

#### audit\_events

```
audit_events(
    guid: str,
    *,
    action: EntityAuditActionV2 | None = None,
    start_key: str | None = None,
    count: int | None = None,
    offset: int | None = None,
    sort_by: str | None = None,
    sort_order: str | None = None,
) -> list[EntityAuditEventV2]
```

`GET /{guid}/audit`: the entity's audit events (AUD-06..AUD-09, CLE-10).

Each parameter travels only when set; an absent `count` the server reads as 100 and an absent `offset` as -1 — so, unlike `_present`, this drops only the values left as `None`: a `count` of 0 is a choice, not a default.

#### business\_metadata\_template

```
business_metadata_template() -> tuple[bytes, str]
```

`GET /businessmetadata/import/template`: the download as bytes and content type (BMI-01, CLE-09, CL-64).

#### by\_guid

```
by_guid(guid: str, *, min_ext_info: bool = False, ignore_relationships: bool = False) -> AtlasEntityWithExtInfo
```

`GET /guid/{guid}`: the entity and the entities it owns (ERD-02, CLE-02).

#### by\_guids

```
by_guids(
    guids: Sequence[str], *, min_ext_info: bool = False, ignore_relationships: bool = False
) -> AtlasEntitiesWithExtInfo
```

`GET /bulk`: the entities of every `guid`, in order (ERD-01, CLE-02).

#### by\_unique\_attributes

```
by_unique_attributes(
    type_name: str, attributes: Mapping[str, Any], *, min_ext_info: bool = False, ignore_relationships: bool = False
) -> AtlasEntityWithExtInfo
```

`GET /uniqueAttribute/type/{t}`: the entity holding the `attr:` values (ERD-08, CLE-02, CLE-03).

#### changed\_classifications

```
changed_classifications(since: int) -> AtlasEntityHeaders
```

`GET /bulk/headers`: the entities whose classifications changed since `since` (CAU-07, CLE-11).

`since` is the `tagUpdateStartTime` epoch millis; the client sends no end time — the server uses its own clock.

#### create\_or\_update

```
create_or_update(entity: AtlasEntityWithExtInfo) -> EntityMutationResponse
```

`POST ""`: create the entity, and the entities it names, or update them (EWR-02).

#### create\_or\_update\_bulk

```
create_or_update_bulk(entities: AtlasEntitiesWithExtInfo) -> EntityMutationResponse
```

`POST /bulk`: create or update every entity (EWR-02).

#### delete\_by\_guid

```
delete_by_guid(guid: str, *, delete_type: DeleteType | None = None) -> EntityMutationResponse
```

`DELETE /guid/{guid}`: the entity and what it owns (EDL-01, CLE-04).

An absent `delete_type` sends no parameter: the server applies its own setting (EDL-04).

#### delete\_by\_guids

```
delete_by_guids(guids: Sequence[str], *, delete_type: DeleteType | None = None) -> EntityMutationResponse
```

`DELETE /bulk`: the entities of every `guid` and what they own (EDL-01, CLE-04).

#### delete\_by\_unique\_attributes

```
delete_by_unique_attributes(
    type_name: str, attributes: Mapping[str, Any], *, delete_type: DeleteType | None = None
) -> EntityMutationResponse
```

`DELETE /uniqueAttribute/type/{t}`: the entity holding the values (EDL-02, CLE-03, CLE-04).

#### delete\_classification

```
delete_classification(guid: str, classification_name: str, *, associated_entity_guid: str | None = None) -> None
```

`DELETE /guid/{g}/classification/{c}`: remove it (CLS-09, CLE-05). Answers 204.

#### delete\_classification\_by\_unique\_attributes

```
delete_classification_by_unique_attributes(
    type_name: str, attributes: Mapping[str, Any], classification_name: str
) -> None
```

`DELETE /uniqueAttribute/type/{t}/classification/{c}`: remove it (CLS-06, CLE-03, CLE-05).

#### entities\_by\_unique\_attributes

```
entities_by_unique_attributes(
    type_name: str,
    attribute_sets: Sequence[Mapping[str, Any]],
    *,
    min_ext_info: bool = False,
    ignore_relationships: bool = False,
) -> AtlasEntitiesWithExtInfo
```

`GET /bulk/uniqueAttribute/type/{t}`: the entity each `attr_<n>:` set finds (ERD-08, CLE-02, CLE-03).

The sets are 1-based in the query, in the order given (DV-19).

#### get\_classification

```
get_classification(guid: str, classification_name: str) -> AtlasClassification
```

`GET /guid/{g}/classification/{c}`: the entity's classification of the name (CLS-03).

#### get\_classifications

```
get_classifications(guid: str) -> AtlasClassifications
```

`GET /guid/{g}/classifications`: the entity's classifications, as a `PList` (CLS-03).

#### header\_by\_guid

```
header_by_guid(guid: str) -> AtlasEntityHeader
```

`GET /guid/{guid}/header`: the entity's header with its classifications (ERD-07).

#### header\_by\_unique\_attributes

```
header_by_unique_attributes(type_name: str, attributes: Mapping[str, Any]) -> AtlasEntityHeader
```

`GET /uniqueAttribute/type/{t}/header`: the header of the entity holding the values (ERD-07, CLE-03).

#### import\_business\_metadata

```
import_business_metadata(file_name: str, content: bytes) -> BulkImportResponse
```

`POST /businessmetadata/import`: the file's rows applied (BMI-02..BMI-05, CLE-09, CL-64).

The file is the bytes the caller holds — never a path read from disk.

#### partial\_update\_attribute

```
partial_update_attribute(guid: str, name: str | None, value: Any) -> EntityMutationResponse
```

`PUT /guid/{guid}`: set the attribute `name` of the entity to `value` (EWR-15).

The body is the bare JSON value; the server reads whatever it is.

#### partial\_update\_by\_unique\_attributes

```
partial_update_by_unique_attributes(
    type_name: str, attributes: Mapping[str, Any], entity: AtlasEntityWithExtInfo
) -> EntityMutationResponse
```

`PUT /uniqueAttribute/type/{t}`: partially update the entity holding the values (EWR-14, CLE-03).

#### remove\_business\_metadata

```
remove_business_metadata(guid: str, attributes: Mapping[str, Mapping[str, Any] | None]) -> None
```

`DELETE /guid/{g}/businessmetadata`: the body's attributes removed (BMD-05, CLE-07). Answers 204.

#### remove\_business\_metadata\_of

```
remove_business_metadata_of(guid: str, bm_name: str, attributes: Mapping[str, Any]) -> None
```

`DELETE /guid/{g}/businessmetadata/{bm}`: one metadata's attributes, or all, removed (BMD-05, CLE-07).

#### remove\_labels

```
remove_labels(guid: str, labels: Sequence[str]) -> None
```

`DELETE /guid/{g}/labels`: these labels taken from the entity's (LBL-01, LBL-04, CLE-06). Answers 204.

#### remove\_labels\_by\_unique\_attributes

```
remove_labels_by_unique_attributes(type_name: str, attributes: Mapping[str, Any], labels: Sequence[str]) -> None
```

`DELETE /uniqueAttribute/type/{t}/labels`: taken from that entity's labels (LBL-04, CLE-03, CLE-06).

#### set\_classifications

```
set_classifications(headers: AtlasEntityHeaders) -> Any
```

`POST /bulk/setClassifications`: each header's entity gets its classifications (CLA-04, CLE-08).

The answer is a JSON array of per-guid summaries, not a model (the server's DV-36 text); the client returns it parsed, never reordered.

#### set\_labels

```
set_labels(guid: str, labels: Sequence[str]) -> None
```

`POST /guid/{g}/labels`: the entity's labels become these (LBL-01, LBL-02, CLE-06). Answers 204.

#### set\_labels\_by\_unique\_attributes

```
set_labels_by_unique_attributes(type_name: str, attributes: Mapping[str, Any], labels: Sequence[str]) -> None
```

`POST /uniqueAttribute/type/{t}/labels`: the entity holding the values gets the labels (LBL-02, CLE-06).

#### update\_classifications

```
update_classifications(guid: str, classifications: Sequence[AtlasClassification]) -> None
```

`PUT /guid/{g}/classifications`: change the entity's classifications (CLS-08, CLE-05). Answers 204.

#### update\_classifications\_by\_unique\_attributes

```
update_classifications_by_unique_attributes(
    type_name: str, attributes: Mapping[str, Any], classifications: Sequence[AtlasClassification]
) -> None
```

`PUT /uniqueAttribute/type/{t}/classifications`: change them (CLS-06, CLE-03, CLE-05). Answers 204.

### GlossaryApi

```
GlossaryApi(api: _Api)
```

The glossary resource of an :class:`AtlasClient` (CLG-01..CLG-09): `client.glossary`.

The paths mirror `routes/glossary.py` (32 routes); the bodies are `aurelius-atlas-model`'s `glossary` module, reused whole (DD-309). The paged reads send the server's `limit`/`offset`/`sort` defaults as absence (CLG-02); the create methods do not check the anchor locally (CLG-05) and the updates send the body as given (CLG-08) — the server answers. The two file routes cross as bytes (CLG-06, CL-64).

Methods:

- **`assign_term`** –

  `POST /terms/{guid}/assignedEntities`: assign the term to the entities (GTA-02, CLG-04). 204.
- **`assigned_entities`** –

  `GET /terms/{guid}/assignedEntities`: the term's active assignments (GTA-01, CLG-02).
- **`category`** –

  `GET /category/{guid}`: the category (GCT-01).
- **`category_terms`** –

  `GET /category/{guid}/terms`: the category's terms, paged (GTM-06, CLG-02).
- **`create_categories`** –

  `POST /categories`: create every category; anchors are the server's check (GCT-02, CLG-05).
- **`create_category`** –

  `POST /category`: create the category; the anchor is the server's check (GCT-02, CLG-05).
- **`create_glossary`** –

  `POST ""`: create the glossary (GLS-02).
- **`create_term`** –

  `POST /term`: create the term; the anchor is the server's check (GTM-02, CLG-05).
- **`create_terms`** –

  `POST /terms`: create every term; the anchors are the server's check (GTM-02, CLG-05).
- **`delete_category`** –

  `DELETE /category/{guid}`: delete the category (GCT-06, CLG-09). Answers 204.
- **`delete_glossary`** –

  `DELETE /{guid}`: delete the glossary (GLS-04, CLG-09). Answers 204.
- **`delete_term`** –

  `DELETE /term/{guid}`: delete the term (GTM-05, CLG-09). Answers 204.
- **`detailed_glossary`** –

  `GET /{guid}/detailed`: the glossary with its terms and categories by GUID (GLS-06).
- **`disassociate_term_assignment`** –

  `PUT /terms/{guid}/assignedEntities`: as the `DELETE` (GTA-03, CLG-04).
- **`glossaries`** –

  `GET ""`: every glossary, paged and sorted (GLS-05, CLG-02).
- **`glossary`** –

  `GET /{guid}`: the glossary (GLS-01, GLS-06).
- **`glossary_categories`** –

  `GET /{guid}/categories`: the glossary's categories, paged (GLS-05, CLG-02).
- **`glossary_categories_headers`** –

  `GET /{guid}/categories/headers`: the category headers, paged (GLS-05, CLG-02).
- **`glossary_terms`** –

  `GET /{guid}/terms`: the glossary's terms, paged (GTM-06, CLG-02).
- **`glossary_terms_headers`** –

  `GET /{guid}/terms/headers`: the term headers, paged (GTM-06, CLG-02).
- **`import_data`** –

  `POST /import`: the file's terms created (GIM-01..GIM-05, CLG-06, CL-64).
- **`import_template`** –

  `GET /import/template`: the download as bytes and content type (GIM-06, CLG-06, CL-64).
- **`partial_update_category`** –

  `PUT /category/{guid}/partial`: set the given attributes (GCT-05, CLG-03).
- **`partial_update_glossary`** –

  `PUT /{guid}/partial`: set the given attributes of the glossary (GLS-03, CLG-03).
- **`partial_update_term`** –

  `PUT /term/{guid}/partial`: set the given attributes of the term (GTM-04, CLG-03).
- **`related_categories`** –

  `GET /category/{guid}/related`: its parent and children (GCT-07, CLG-07).
- **`related_terms`** –

  `GET /terms/{guid}/related`: the term's related terms by relation (GTM-06, CLG-07).
- **`remove_term_assignment`** –

  `DELETE /terms/{guid}/assignedEntities`: remove the assignments (GTA-03, CLG-04). 204.
- **`term`** –

  `GET /term/{guid}`: the term (GTM-01).
- **`update_category`** –

  `PUT /category/{guid}`: update the category of the path's GUID (GCT-04, CLG-08).
- **`update_glossary`** –

  `PUT /{guid}`: update the glossary of the path's GUID (GLS-03, CLG-08).
- **`update_term`** –

  `PUT /term/{guid}`: update the term of the path's GUID (GTM-04, CLG-08).

#### assign\_term

```
assign_term(term_guid: str, object_ids: Sequence[AtlasRelatedObjectId]) -> None
```

`POST /terms/{guid}/assignedEntities`: assign the term to the entities (GTA-02, CLG-04). 204.

#### assigned\_entities

```
assigned_entities(
    term_guid: str, *, limit: int | None = None, offset: int = 0, sort: GlossarySort | None = None
) -> list[AtlasRelatedObjectId]
```

`GET /terms/{guid}/assignedEntities`: the term's active assignments (GTA-01, CLG-02).

#### category

```
category(category_guid: str) -> AtlasGlossaryCategory
```

`GET /category/{guid}`: the category (GCT-01).

#### category\_terms

```
category_terms(
    category_guid: str, *, limit: int | None = None, offset: int = 0, sort: GlossarySort | None = None
) -> list[AtlasRelatedTermHeader]
```

`GET /category/{guid}/terms`: the category's terms, paged (GTM-06, CLG-02).

#### create\_categories

```
create_categories(categories: Sequence[AtlasGlossaryCategory]) -> list[AtlasGlossaryCategory]
```

`POST /categories`: create every category; anchors are the server's check (GCT-02, CLG-05).

#### create\_category

```
create_category(category: AtlasGlossaryCategory) -> AtlasGlossaryCategory
```

`POST /category`: create the category; the anchor is the server's check (GCT-02, CLG-05).

#### create\_glossary

```
create_glossary(glossary: AtlasGlossary) -> AtlasGlossary
```

`POST ""`: create the glossary (GLS-02).

#### create\_term

```
create_term(term: AtlasGlossaryTerm) -> AtlasGlossaryTerm
```

`POST /term`: create the term; the anchor is the server's check (GTM-02, CLG-05).

#### create\_terms

```
create_terms(terms: Sequence[AtlasGlossaryTerm]) -> list[AtlasGlossaryTerm]
```

`POST /terms`: create every term; the anchors are the server's check (GTM-02, CLG-05).

#### delete\_category

```
delete_category(category_guid: str) -> None
```

`DELETE /category/{guid}`: delete the category (GCT-06, CLG-09). Answers 204.

#### delete\_glossary

```
delete_glossary(glossary_guid: str) -> None
```

`DELETE /{guid}`: delete the glossary (GLS-04, CLG-09). Answers 204.

#### delete\_term

```
delete_term(term_guid: str) -> None
```

`DELETE /term/{guid}`: delete the term (GTM-05, CLG-09). Answers 204.

#### detailed\_glossary

```
detailed_glossary(glossary_guid: str) -> AtlasGlossaryExtInfo
```

`GET /{guid}/detailed`: the glossary with its terms and categories by GUID (GLS-06).

#### disassociate\_term\_assignment

```
disassociate_term_assignment(term_guid: str, object_ids: Sequence[AtlasRelatedObjectId]) -> None
```

`PUT /terms/{guid}/assignedEntities`: as the `DELETE` (GTA-03, CLG-04).

Kept so a caller states its intent. Answers 204.

#### glossaries

```
glossaries(*, limit: int | None = None, offset: int = 0, sort: GlossarySort | None = None) -> list[AtlasGlossary]
```

`GET ""`: every glossary, paged and sorted (GLS-05, CLG-02).

#### glossary

```
glossary(glossary_guid: str) -> AtlasGlossary
```

`GET /{guid}`: the glossary (GLS-01, GLS-06).

#### glossary\_categories

```
glossary_categories(
    glossary_guid: str, *, limit: int | None = None, offset: int = 0, sort: GlossarySort | None = None
) -> list[AtlasGlossaryCategory]
```

`GET /{guid}/categories`: the glossary's categories, paged (GLS-05, CLG-02).

#### glossary\_categories\_headers

```
glossary_categories_headers(
    glossary_guid: str, *, limit: int | None = None, offset: int = 0, sort: GlossarySort | None = None
) -> list[AtlasRelatedCategoryHeader]
```

`GET /{guid}/categories/headers`: the category headers, paged (GLS-05, CLG-02).

#### glossary\_terms

```
glossary_terms(
    glossary_guid: str, *, limit: int | None = None, offset: int = 0, sort: GlossarySort | None = None
) -> list[AtlasGlossaryTerm]
```

`GET /{guid}/terms`: the glossary's terms, paged (GTM-06, CLG-02).

#### glossary\_terms\_headers

```
glossary_terms_headers(
    glossary_guid: str, *, limit: int | None = None, offset: int = 0, sort: GlossarySort | None = None
) -> list[AtlasRelatedTermHeader]
```

`GET /{guid}/terms/headers`: the term headers, paged (GTM-06, CLG-02).

#### import\_data

```
import_data(file_name: str, content: bytes) -> BulkImportResponse
```

`POST /import`: the file's terms created (GIM-01..GIM-05, CLG-06, CL-64).

The file is the bytes the caller holds — never a path read from disk.

#### import\_template

```
import_template() -> tuple[bytes, str]
```

`GET /import/template`: the download as bytes and content type (GIM-06, CLG-06, CL-64).

#### partial\_update\_category

```
partial_update_category(category_guid: str, fields: Mapping[str, Any]) -> AtlasGlossaryCategory
```

`PUT /category/{guid}/partial`: set the given attributes (GCT-05, CLG-03).

Raises:

- `ValueError` –

  `fields` is empty (the server's NO\_PARTIAL\_UPDATES).

#### partial\_update\_glossary

```
partial_update_glossary(glossary_guid: str, fields: Mapping[str, Any]) -> AtlasGlossary
```

`PUT /{guid}/partial`: set the given attributes of the glossary (GLS-03, CLG-03).

Raises:

- `ValueError` –

  `fields` is empty (the server's NO\_PARTIAL\_UPDATES).

#### partial\_update\_term

```
partial_update_term(term_guid: str, fields: Mapping[str, Any]) -> AtlasGlossaryTerm
```

`PUT /term/{guid}/partial`: set the given attributes of the term (GTM-04, CLG-03).

The body is the plain JSON object of attribute values; no fields at all is a caller bug the client refuses rather than a wasted round trip — the server's own answer for it is `BAD_REQUEST` (NO\_PARTIAL\_UPDATES). A field the term does not have stays the server's answer too (`INVALID_PARTIAL_UPDATE_ATTR`).

Raises:

- `ValueError` –

  `fields` is empty.

#### related\_categories

```
related_categories(category_guid: str) -> dict[str, list[AtlasRelatedCategoryHeader]]
```

`GET /category/{guid}/related`: its parent and children (GCT-07, CLG-07).

The keys are `parent` and `children`; a missing relation is absent.

#### related\_terms

```
related_terms(term_guid: str) -> dict[str, list[AtlasRelatedTermHeader]]
```

`GET /terms/{guid}/related`: the term's related terms by relation (GTM-06, CLG-07).

The key is the relation's JSON name (`seeAlso`, `synonyms`, …); the page parameters the server reads and ignores, the client does not send.

#### remove\_term\_assignment

```
remove_term_assignment(term_guid: str, object_ids: Sequence[AtlasRelatedObjectId]) -> None
```

`DELETE /terms/{guid}/assignedEntities`: remove the assignments (GTA-03, CLG-04). 204.

#### term

```
term(term_guid: str) -> AtlasGlossaryTerm
```

`GET /term/{guid}`: the term (GTM-01).

#### update\_category

```
update_category(category_guid: str, category: AtlasGlossaryCategory) -> AtlasGlossaryCategory
```

`PUT /category/{guid}`: update the category of the path's GUID (GCT-04, CLG-08).

#### update\_glossary

```
update_glossary(glossary_guid: str, glossary: AtlasGlossary) -> AtlasGlossary
```

`PUT /{guid}`: update the glossary of the path's GUID (GLS-03, CLG-08).

#### update\_term

```
update_term(term_guid: str, term: AtlasGlossaryTerm) -> AtlasGlossaryTerm
```

`PUT /term/{guid}`: update the term of the path's GUID (GTM-04, CLG-08).

The server grafts the path GUID onto the body — a body without one is the caller's model, sent as given.

### LineageApi

```
LineageApi(api: _Api)
```

The lineage resource of an :class:`AtlasClient` (CL-61..CL-63): `client.lineage`.

The paths mirror `routes/lineage.py`; the answer body is this library's `LineageInfo` (CL-12) — the lenient, UUID-keyed shape 8.2 consumes, not `aurelius-atlas-model`'s strict `AtlasLineageInfo`.

Methods:

- **`get`** –

  `GET api/atlas/v2/lineage/{guid}` (CL-61, LM-01's upstream) — the entity's lineage graph.
- **`get_by_unique_attributes`** –

  `GET api/atlas/v2/lineage/uniqueAttribute/type/{type_name}` (CL-63): the lineage of the entity.
- **`get_on_demand`** –

  `POST api/atlas/v2/lineage/{guid}` (CL-62): lineage on demand, within the constraints per GUID.

#### get

```
get(guid: UUID, depth: int = 3, direction: Direction = 'BOTH') -> LineageInfo
```

`GET api/atlas/v2/lineage/{guid}` (CL-61, LM-01's upstream) — the entity's lineage graph.

Raises:

- `AtlasClientError` –

  Any non-2xx answer, including the 404 of a guid with no lineage (LM-05) — the caller maps the statuses.

#### get\_by\_unique\_attributes

```
get_by_unique_attributes(
    type_name: str, attributes: Mapping[str, Any], depth: int = 3, direction: Direction = "BOTH"
) -> LineageInfo
```

`GET api/atlas/v2/lineage/uniqueAttribute/type/{type_name}` (CL-63): the lineage of the entity.

The entity is the one holding the `attr:` values, as `routes/lineage.py` reads them.

#### get\_on\_demand

```
get_on_demand(guid: UUID, constraints: Mapping[str, LineageOnDemandConstraints] | None = None) -> LineageInfo
```

`POST api/atlas/v2/lineage/{guid}` (CL-62): lineage on demand, within the constraints per GUID.

The constraints are `aurelius-atlas-model`'s (DD-309). A server with the feature off answers `LINEAGE_ON_DEMAND_NOT_ENABLED`, raised as usual (CL-04).

### RelationshipApi

```
RelationshipApi(api: _Api)
```

The relationship resource of an :class:`AtlasClient` (CLR-01..CLR-04): `client.relationship`.

The paths mirror `routes/relationship.py` (4 routes); the bodies are `aurelius-atlas-model`'s, reused whole (DD-309). The ends of a relationship are never checked here — the server answers (REL-04..REL-07).

Methods:

- **`create`** –

  `` `POST "" ``: a new relationship between two entities (REL-04, REL-05, CLR-03).
- **`delete`** –

  `DELETE /guid/{guid}`: soft or hard, as asked (REL-08, EDL-04, CLR-04). Answers 204.
- **`get`** –

  `GET /guid/{guid}`: the relationship (REL-03, REL-06, CLR-02).
- **`update`** –

  `` `PUT "" ``: the relationship's tag propagation and attributes (REL-07, CLR-03).

#### create

```
create(relationship: AtlasRelationship) -> AtlasRelationship
```

`` `POST "" ``: a new relationship between two entities (REL-04, REL-05, CLR-03).

#### delete

```
delete(guid: str, *, delete_type: DeleteType | None = None) -> None
```

`DELETE /guid/{guid}`: soft or hard, as asked (REL-08, EDL-04, CLR-04). Answers 204.

An absent `delete_type` sends no parameter: the server applies its own `atlas.purge.entity.delete.strategy` (as CLE-04).

#### get

```
get(guid: str, *, extended_info: bool = False) -> AtlasRelationshipWithExtInfo
```

`GET /guid/{guid}`: the relationship (REL-03, REL-06, CLR-02).

`extended_info` sends `extendedInfo=true` and the answer carries the ends' headers in `referred_entities`; without it the server answers the same model holding only `relationship`, and the client sends no parameter at all (the Java default).

#### update

```
update(relationship: AtlasRelationship) -> AtlasRelationship
```

`` `PUT "" ``: the relationship's tag propagation and attributes (REL-07, CLR-03).

### SearchApi

```
SearchApi(api: _Api)
```

The discovery resource of an :class:`AtlasClient` (CL-13): `client.search`.

The paths mirror `routes/discovery.py`; the bodies are `aurelius-atlas-model`'s, reused whole (CL-10). The GET searches carry their parameters as query parameters, the POST searches as the model's JSON body — as the server's JAX-RS routes read them.

Methods:

- **`add_saved_search`** –

  `POST /api/atlas/v2/search/saved`: save the search for the acting user (SVS-02, CSD-02).
- **`delete_saved_search`** –

  `DELETE /api/atlas/v2/search/saved/{guid}`: remove it (SVS-05, CSD-04). Answers 204.
- **`execute_saved_search_by_guid`** –

  `GET /api/atlas/v2/search/saved/execute/guid/{guid}`: run it by GUID (SVS-06, CSD-05).
- **`execute_saved_search_by_name`** –

  `GET /api/atlas/v2/search/saved/execute/{name}`: run the saved search (SVS-06, CSD-05).
- **`get_suggestions`** –

  `GET /api/atlas/v2/search/suggestions`: terms beginning with the prefix (SUG-01, SUG-02).
- **`quick_search`** –

  `POST /api/atlas/v2/search/quick`: the quick search of the body, with its facets (QSR-01).
- **`quick_search_using_query`** –

  `GET /api/atlas/v2/search/quick`: a quick search of the query parameters (QSR-01, QSR-02).
- **`saved_search`** –

  `GET /api/atlas/v2/search/saved/{name}`: the saved search of the name (SVS-04, CSD-04).
- **`saved_searches`** –

  `GET /api/atlas/v2/search/saved`: the acting user's saved searches (SVS-04, CSD-03).
- **`search_using_attribute`** –

  `GET /api/atlas/v2/search/attribute`: entities whose attribute starts with the prefix (SRC-11).
- **`search_using_basic`** –

  `GET /api/atlas/v2/search/basic`: a search of the query parameters, not body-validated (SRC-11).
- **`search_using_dsl`** –

  `GET /api/atlas/v2/search/dsl`: the entities a DSL query finds (DSE-01, DSE-02, CSD-01).
- **`search_using_full_text`** –

  `GET /api/atlas/v2/search/fulltext`: the entities matching the query, best first, with scores (FTX-05).
- **`search_with_parameters`** –

  `POST /api/atlas/v2/search/basic`: the entities the body's search finds (SRC-02).
- **`update_saved_search`** –

  `PUT /api/atlas/v2/search/saved`: the acting user's search of the body's GUID (SVS-03, CSD-02).

#### add\_saved\_search

```
add_saved_search(saved_search: AtlasUserSavedSearch) -> AtlasUserSavedSearch
```

`POST /api/atlas/v2/search/saved`: save the search for the acting user (SVS-02, CSD-02).

#### delete\_saved\_search

```
delete_saved_search(guid: str) -> None
```

`DELETE /api/atlas/v2/search/saved/{guid}`: remove it (SVS-05, CSD-04). Answers 204.

Read by name, delete by GUID — the server's asymmetry, kept on purpose.

#### execute\_saved\_search\_by\_guid

```
execute_saved_search_by_guid(guid: str) -> AtlasSearchResult
```

`GET /api/atlas/v2/search/saved/execute/guid/{guid}`: run it by GUID (SVS-06, CSD-05).

#### execute\_saved\_search\_by\_name

```
execute_saved_search_by_name(name: str, user: str | None = None) -> AtlasSearchResult
```

`GET /api/atlas/v2/search/saved/execute/{name}`: run the saved search (SVS-06, CSD-05).

#### get\_suggestions

```
get_suggestions(prefix_string: str | None = None, field_name: str | None = None) -> AtlasSuggestionsResult
```

`GET /api/atlas/v2/search/suggestions`: terms beginning with the prefix (SUG-01, SUG-02).

#### quick\_search

```
quick_search(parameters: QuickSearchParameters) -> AtlasQuickSearchResult
```

`POST /api/atlas/v2/search/quick`: the quick search of the body, with its facets (QSR-01).

#### quick\_search\_using\_query

```
quick_search_using_query(
    *,
    query: str | None = None,
    type_name: str | None = None,
    exclude_deleted_entities: bool = False,
    limit: int = 0,
    offset: int = 0,
    sort_by: str | None = None,
    sort_order: SortOrder | None = None,
) -> AtlasQuickSearchResult
```

`GET /api/atlas/v2/search/quick`: a quick search of the query parameters (QSR-01, QSR-02).

#### saved\_search

```
saved_search(name: str, user: str | None = None) -> AtlasUserSavedSearch
```

`GET /api/atlas/v2/search/saved/{name}`: the saved search of the name (SVS-04, CSD-04).

#### saved\_searches

```
saved_searches(user: str | None = None) -> list[AtlasUserSavedSearch] | None
```

`GET /api/atlas/v2/search/saved`: the acting user's saved searches (SVS-04, CSD-03).

`None` means the server said 204 — the user has no profile at all — which is a different answer from the empty list of a profile with no saved searches; a caller that treats them alike loses the distinction.

#### search\_using\_attribute

```
search_using_attribute(
    *,
    type_name: str | None = None,
    attr_name: str | None = None,
    attr_value_prefix: str | None = None,
    limit: int = 0,
    offset: int = 0,
) -> AtlasSearchResult
```

`GET /api/atlas/v2/search/attribute`: entities whose attribute starts with the prefix (SRC-11).

#### search\_using\_basic

```
search_using_basic(
    *,
    query: str | None = None,
    type_name: str | None = None,
    classification: str | None = None,
    sort_by: str | None = None,
    sort_order: SortOrder | None = None,
    exclude_deleted_entities: bool = False,
    limit: int = 0,
    offset: int = 0,
    marker: str | None = None,
) -> AtlasSearchResult
```

`GET /api/atlas/v2/search/basic`: a search of the query parameters, not body-validated (SRC-11).

#### search\_using\_dsl

```
search_using_dsl(
    *,
    query: str | None = None,
    type_name: str | None = None,
    classification: str | None = None,
    limit: int = 0,
    offset: int = 0,
) -> AtlasSearchResult
```

`GET /api/atlas/v2/search/dsl`: the entities a DSL query finds (DSE-01, DSE-02, CSD-01).

The lengths the server checks (`INVALID_QUERY_LENGTH`, `INVALID_QUERY_PARAM_LENGTH`) it checks — the client sends and parses.

#### search\_using\_full\_text

```
search_using_full_text(
    query: str, *, exclude_deleted_entities: bool = False, limit: int = 0, offset: int = 0
) -> AtlasSearchResult
```

`GET /api/atlas/v2/search/fulltext`: the entities matching the query, best first, with scores (FTX-05).

#### search\_with\_parameters

```
search_with_parameters(parameters: SearchParameters) -> AtlasSearchResult
```

`POST /api/atlas/v2/search/basic`: the entities the body's search finds (SRC-02).

#### update\_saved\_search

```
update_saved_search(saved_search: AtlasUserSavedSearch) -> AtlasUserSavedSearch
```

`PUT /api/atlas/v2/search/saved`: the acting user's search of the body's GUID (SVS-03, CSD-02).

### TypeAliasesApi

```
TypeAliasesApi(api: _Api)
```

The tenant's curated type alias vocabulary (7.72, TAL-02..TAL-06, TAL-10): `client.type_aliases`.

The paths mirror `routes/type_aliases.py` under `/api/aurelius/v1/type-aliases`. The bodies are this library's own models (DD-562), the `lineage.py` precedent (CL-12); the server answers the same camelCase wire shapes.

Methods:

- **`create`** –

  `POST /type-aliases`: add one alias to the vocabulary (TAL-03, TAL-04).
- **`delete`** –

  `DELETE /type-aliases/{guid}`: remove one alias (TAL-05). Answers 204.
- **`find_or_create`** –

  Return the named alias's GUID, creating it when the vocabulary lacks it.
- **`list`** –

  `GET /type-aliases`: the tenant's aliases, sorted (TAL-02).
- **`rename`** –

  `PUT /type-aliases/{guid}`: rename one alias without changing its base type (TAL-10).

#### create

```
create(type_name: str, alias: str) -> TypeAliasAnswer
```

`POST /type-aliases`: add one alias to the vocabulary (TAL-03, TAL-04).

#### delete

```
delete(guid: str) -> None
```

`DELETE /type-aliases/{guid}`: remove one alias (TAL-05). Answers 204.

#### find\_or\_create

```
find_or_create(type_name: str, alias: str) -> TypeAlias
```

Return the named alias's GUID, creating it when the vocabulary lacks it.

#### list

```
list() -> TypeAliasAnswer
```

`GET /type-aliases`: the tenant's aliases, sorted (TAL-02).

#### rename

```
rename(guid: str, alias: str) -> TypeAliasAnswer
```

`PUT /type-aliases/{guid}`: rename one alias without changing its base type (TAL-10).

### TypesApi

```
TypesApi(api: _Api)
```

The typedef resource of an :class:`AtlasClient` (CL-11): `client.types`.

The paths mirror `routes/types.py`; the bodies are `aurelius-atlas-model`'s, reused whole (CL-10).

Methods:

- **`businessmetadatadef_by_guid`** –

  `GET /businessmetadatadef/guid/{guid}` (TYR-03).
- **`businessmetadatadef_by_name`** –

  `GET /businessmetadatadef/name/{name}` (TYR-03).
- **`classificationdef_by_guid`** –

  `GET /classificationdef/guid/{guid}` (TYR-03).
- **`classificationdef_by_name`** –

  `GET /classificationdef/name/{name}` (TYR-03).
- **`create_typedefs`** –

  `POST /typedefs`: create the definitions, all or none (TYR-09).
- **`delete_typedef_by_name`** –

  `DELETE /typedef/name/{type_name}`: delete the named definition (TYR-10); the answer is 204.
- **`delete_typedefs`** –

  `DELETE /typedefs`: delete the definitions, all or none (TYR-10); the answer is 204.
- **`entitydef_by_guid`** –

  `GET /entitydef/guid/{guid}` (TYR-03).
- **`entitydef_by_name`** –

  `GET /entitydef/name/{name}` (TYR-03).
- **`enumdef_by_guid`** –

  `GET /enumdef/guid/{guid}` (TYR-03).
- **`enumdef_by_name`** –

  `GET /enumdef/name/{name}` (TYR-03).
- **`relationshipdef_by_guid`** –

  `GET /relationshipdef/guid/{guid}` (TYR-03).
- **`relationshipdef_by_name`** –

  `GET /relationshipdef/name/{name}` (TYR-03).
- **`structdef_by_guid`** –

  `GET /structdef/guid/{guid}` (TYR-03).
- **`structdef_by_name`** –

  `GET /structdef/name/{name}` (TYR-03).
- **`typedef_by_guid`** –

  `GET /typedef/guid/{guid}`: the definition of any kind (TYR-02), parsed by its `category`.
- **`typedef_by_name`** –

  `GET /typedef/name/{name}`: the definition of any kind (TYR-01), parsed by its `category`.
- **`typedef_headers`** –

  `GET /typedefs/headers`: the headers the search filter keeps (TYR-08).
- **`typedefs`** –

  `GET /typedefs`: the definitions the search filter keeps (TYR-05..TYR-07).
- **`update_typedefs`** –

  `PUT /typedefs`: update the definitions, all or none (TYR-09).

#### businessmetadatadef\_by\_guid

```
businessmetadatadef_by_guid(guid: str) -> AtlasBusinessMetadataDef
```

`GET /businessmetadatadef/guid/{guid}` (TYR-03).

#### businessmetadatadef\_by\_name

```
businessmetadatadef_by_name(name: str) -> AtlasBusinessMetadataDef
```

`GET /businessmetadatadef/name/{name}` (TYR-03).

#### classificationdef\_by\_guid

```
classificationdef_by_guid(guid: str) -> AtlasClassificationDef
```

`GET /classificationdef/guid/{guid}` (TYR-03).

#### classificationdef\_by\_name

```
classificationdef_by_name(name: str) -> AtlasClassificationDef
```

`GET /classificationdef/name/{name}` (TYR-03).

#### create\_typedefs

```
create_typedefs(types_def: AtlasTypesDef) -> AtlasTypesDef
```

`POST /typedefs`: create the definitions, all or none (TYR-09).

#### delete\_typedef\_by\_name

```
delete_typedef_by_name(type_name: str) -> None
```

`DELETE /typedef/name/{type_name}`: delete the named definition (TYR-10); the answer is 204.

#### delete\_typedefs

```
delete_typedefs(types_def: AtlasTypesDef) -> None
```

`DELETE /typedefs`: delete the definitions, all or none (TYR-10); the answer is 204.

#### entitydef\_by\_guid

```
entitydef_by_guid(guid: str) -> AtlasEntityDef
```

`GET /entitydef/guid/{guid}` (TYR-03).

#### entitydef\_by\_name

```
entitydef_by_name(name: str) -> AtlasEntityDef
```

`GET /entitydef/name/{name}` (TYR-03).

#### enumdef\_by\_guid

```
enumdef_by_guid(guid: str) -> AtlasEnumDef
```

`GET /enumdef/guid/{guid}` (TYR-03).

#### enumdef\_by\_name

```
enumdef_by_name(name: str) -> AtlasEnumDef
```

`GET /enumdef/name/{name}` (TYR-03).

#### relationshipdef\_by\_guid

```
relationshipdef_by_guid(guid: str) -> AtlasRelationshipDef
```

`GET /relationshipdef/guid/{guid}` (TYR-03).

#### relationshipdef\_by\_name

```
relationshipdef_by_name(name: str) -> AtlasRelationshipDef
```

`GET /relationshipdef/name/{name}` (TYR-03).

#### structdef\_by\_guid

```
structdef_by_guid(guid: str) -> AtlasStructDef
```

`GET /structdef/guid/{guid}` (TYR-03).

#### structdef\_by\_name

```
structdef_by_name(name: str) -> AtlasStructDef
```

`GET /structdef/name/{name}` (TYR-03).

#### typedef\_by\_guid

```
typedef_by_guid(guid: str) -> AtlasBaseTypeDef
```

`GET /typedef/guid/{guid}`: the definition of any kind (TYR-02), parsed by its `category`.

#### typedef\_by\_name

```
typedef_by_name(name: str) -> AtlasBaseTypeDef
```

`GET /typedef/name/{name}`: the definition of any kind (TYR-01), parsed by its `category`.

#### typedef\_headers

```
typedef_headers(params: Mapping[str, Any] | None = None) -> list[AtlasTypeDefHeader]
```

`GET /typedefs/headers`: the headers the search filter keeps (TYR-08).

#### typedefs

```
typedefs(params: Mapping[str, Any] | None = None) -> AtlasTypesDef
```

`GET /typedefs`: the definitions the search filter keeps (TYR-05..TYR-07).

#### update\_typedefs

```
update_typedefs(types_def: AtlasTypesDef) -> AtlasTypesDef
```

`PUT /typedefs`: update the definitions, all or none (TYR-09).

### ViewApi

```
ViewApi(api: _Api)
```

The view family's doors of an :class:`AtlasClient` (CLV-01..CLV-04): `client.view`.

The paths mirror `routes/view_search.py` and `routes/view_entity.py`, the Aurelius-native doors of 16.2 and 16.3 beside the Atlas routes. The view and card shapes are `aurelius-atlas-model`'s (`EntityView`, `EntityCard`), reused whole (DD-309); the door's own search shapes are this library's `aurelius.py` (DD-562), the `lineage.py` precedent (CL-12).

Methods:

- **`read`** –

  `GET /entity/guid/{guid}`: the entity's live view, derived fresh (AVR-10, CLV-01).
- **`save`** –

  `POST /entity`: the view as desired state, the new live view out (AVW-07, CLV-02).
- **`search`** –

  `POST /search`: the door's cards, facet counts and total (AVR-08, CLV-04).

#### read

```
read(guid: str) -> EntityView
```

`GET /entity/guid/{guid}`: the entity's live view, derived fresh (AVR-10, CLV-01).

A GUID with no entity raises `AtlasClientError` with the Atlas 404 body (AVR-10), and a reader without `ENTITY_READ` the door's refusal (AVR-01).

#### save

```
save(view: Mapping[str, Any], *, unsafe_reparent: bool = False) -> EntityView
```

`POST /entity`: the view as desired state, the new live view out (AVW-07, CLV-02).

The body is the view dict the caller read through :meth:`read` and edited: the door reads the raw body (AVW-02) and acts on the fields it knows, so the client sends what it was given and validates no view (CL-12) — the same way :meth:`AureliusApi.validate_quality_rule` sends its body. `unsafe_reparent` moves a child that holds another parent (RPS-05), and travels as `unsafeReparent=true` only when set, as the route reads an absent flag as false.

Raises:

- `ViewVersionConflictError` –

  The save lost the update race — the door's 409 beside the stored view (AVW-04, CLV-03).

#### search

```
search(request: ViewSearchRequest | None = None) -> ViewSearchAnswer
```

`POST /search`: the door's cards, facet counts and total (AVR-08, CLV-04).

No request is the empty one the door reads as "everything" (ASE-04). The client checks no filter, facet or mode (CL-12): the door itself refuses an unreadable body (AVR-13) and answers `VIEW_FORBIDDEN` without the read privilege (AVR-01).

### ViewVersionConflictError

```
ViewVersionConflictError(status_code: int, view: EntityView)
```

Bases: `AtlasClientError`

The mutation door's stale save: the conflict beside the stored view (CLV-03, AVW-04, DD-591).

An :class:`AtlasClientError` like every other refusal (CL-04), with the door's one extra: the body carries the live view the editor merges from, parsed. The server raises its own twin of this name (`view_mutation`) for exactly this answer, and the door answers it with no `errorMessage` — so `info` stays None and the code lives in the type itself.

Attributes:

- **`info`** –

  The server's `{errorCode, errorMessage}`, when the body parsed as one.
- **`status_code`** –

  The HTTP status the server answered with.
- **`view`** –

  The stored view the door answered the conflict with.

#### info

```
info = info
```

The server's `{errorCode, errorMessage}`, when the body parsed as one.

#### status\_code

```
status_code = status_code
```

The HTTP status the server answered with.

#### view

```
view = view
```

The stored view the door answered the conflict with.
