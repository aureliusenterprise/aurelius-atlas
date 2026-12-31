"""The view family's two doors over HTTP (AVR-01, AVR-02, AVR-08, AVR-10, AVR-13, VDR-13).

The search door of ``POST /api/aurelius/v1/search`` and the read door of ``GET /api/aurelius/v1/entity/guid/{guid}``,
on entities written through the store until 2.4 creates them over REST (DD-051). Both answer the same view
shape (ADR 064): the last test reads one entity through both doors and compares the card fields.
"""

import contextlib
from collections.abc import AsyncIterator
from pathlib import Path

import httpx2 as httpx
import pytest
from aurelius_atlas_core.app_search_document import StoredVerdict
from aurelius_atlas_core.authorization import AtlasPrivilege, Granted
from aurelius_atlas_core.entity_store import EntityChange, EntityStore
from aurelius_atlas_core.relationship_store import RelationshipStore
from aurelius_atlas_core.stored_entity import StoredEntity, StoredQualityResult
from aurelius_atlas_core.testing.entity_samples import (
    CLASSIFICATION_TYPES,
    SAMPLE_TYPES,
    catalogue_typed,
    sample_entity,
)
from aurelius_atlas_core.type_alias_store import StoredTypeAlias, TypeAliasStore
from aurelius_atlas_model.instance import AtlasObjectId, AtlasRelationship
from aurelius_atlas_server import ServerSettings, create_app
from aurelius_atlas_server.authorization import authorizer
from aurelius_atlas_server.routes import view_entity
from aurelius_atlas_server.tenant_stores import INDEX_PREFIX
from aurelius_atlas_store_es.testing.fake import FakeClient
from base_models import base_models
from fake_issuer import FakeIssuer
from fastapi import FastAPI

S = "aurelius_atlas_server.routes.view_search"
R = "aurelius_atlas_server.routes.view_entity"
SEARCH = "/api/aurelius/v1/search"
VIEW = "/api/aurelius/v1/entity/guid"
DOOR = "/api/aurelius/v1/entity"

DB, TABLE = (
    "11111111-1111-4111-8111-111111111111",
    "44444444-4444-4444-8444-444444444444",
)
NIL = "00000000-0000-0000-0000-000000000000"
"""The GUIDs of the seeded database and table, and the nil UUID no entity holds (DV-161)."""


def as_roles(issuer: FakeIssuer, user: str, *roles: str) -> dict[str, str]:
    """The ``Authorization`` header of a token of the user holding these roles of the server's client."""
    return {"Authorization": f"Bearer {issuer.token(user, atlas_roles=roles)}"}


@pytest.fixture
async def seeded(client: httpx.AsyncClient, app: FastAPI) -> httpx.AsyncClient:
    """The client of a server holding a table, a database, and an entity of no name."""
    created = await client.post("/api/atlas/v2/types/typedefs", json=catalogue_typed(SAMPLE_TYPES))
    assert created.status_code == 200, created.text
    store: EntityStore = app.state.entity_store
    registry = store.registry
    await store.write(
        [
            EntityChange(sample_entity(registry, "m4i_s_database", DB, {"qualifiedName": "db@cl"})),
            EntityChange(
                sample_entity(
                    registry,
                    "m4i_s_table",
                    TABLE,
                    {"qualifiedName": "t@cl", "name": "orders"},
                    labels=["reporting"],
                )
            ),
        ]
    )
    return client


@pytest.fixture
async def anonymous(settings: ServerSettings, fake_es: FakeClient) -> AsyncIterator[httpx.AsyncClient]:
    """A client of the started application without credentials (AUT-04)."""
    _ = fake_es
    app = create_app(settings)
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="https://aurelius-atlas") as client:
            yield client


@pytest.mark.covers(f"{S}.search", rules=["AVR-01"])
async def test__the_search_door_needs_the_read_role(
    seeded: httpx.AsyncClient, anonymous: httpx.AsyncClient, issuer: FakeIssuer
) -> None:
    """Anonymous 401; without the role 403 in the Aurelius shape; with it the cards (AVR-01, AUT-04)."""
    assert (await seeded.post(SEARCH, json={})).status_code == 200

    anonymous_answer = await anonymous.post(SEARCH, json={})
    assert anonymous_answer.status_code == 401

    watcher = as_roles(issuer, "watcher")
    refused = await seeded.post(SEARCH, json={}, headers=watcher)
    assert refused.status_code == 403
    assert refused.json() == {
        "errorCode": "AURELIUS-403-00-004",
        "errorMessage": "watcher is not authorized to read the catalogue",
    }


@pytest.mark.covers(f"{S}.search", rules=["AVR-08", "MMS-09"])
async def test__the_search_door_answers_cards_facets_and_a_total(seeded: httpx.AsyncClient) -> None:
    """Both entities of an empty query, one of a word; the answer's shape and a facet over the types (AVR-08)."""
    answer = (await seeded.post(SEARCH, json={"query": "orders"})).json()
    assert answer["total"] == 1
    (card,) = answer["cards"]
    assert card["guid"] == TABLE
    assert card["name"] == card["displayText"] == "orders"
    assert card["typeName"] == "m4i_s_table"
    assert "typeAlias" not in card  # no attribute: the key is left out, as every null field (AVS-01, MMS-09)
    assert card["labels"] == ["reporting"]
    assert card["status"] == "ACTIVE"
    assert card["breadcrumb"] == []
    assert card["relations"] == []
    assert card["quality"] == []
    assert card["stale"] is True  # a catalogue entity the indexer has not derived yet awaits its document (ASD-04)
    assert "governed" not in card

    everything = await seeded.post(SEARCH, json={"facets": ["typeName"]})
    assert everything.json()["total"] == 2
    assert everything.json()["facets"]["typeName"] == [
        {"value": "m4i_s_database", "count": 1},
        {"value": "m4i_s_table", "count": 1},
    ]


@pytest.mark.covers(f"{S}.search", rules=["RLF-01", "RLF-02", "RLF-04", "RLF-07"])
async def test__the_search_door_takes_the_source_and_relation_names(seeded: httpx.AsyncClient) -> None:
    """The route accepts ``sourceType`` and the ``related.`` names as facets and filters (RLF-01, RLF-02).

    The seeded entities have no document yet, so they list no relation and count in no entry; a relation
    filter of a GUID no entity lists matches nothing (RLF-04), and the type facet answers as before (RLF-07).
    """
    names = ["sourceType", "related.dataEntity", "related.system", "typeName"]
    answer = await seeded.post(SEARCH, json={"facets": names})
    assert answer.status_code == 200, answer.text
    facets = answer.json()["facets"]
    assert list(facets) == names
    assert facets["related.dataEntity"] == facets["related.system"] == facets["sourceType"] == []
    assert facets["typeName"] == [{"value": "m4i_s_database", "count": 1}, {"value": "m4i_s_table", "count": 1}]

    narrowed = await seeded.post(SEARCH, json={"filters": {"related.system": NIL}})
    assert narrowed.status_code == 200
    assert narrowed.json()["total"] == 0


@pytest.mark.covers(f"{S}.search", f"{R}.read", rules=["TGA-04"])
async def test__the_view_doors_resolve_a_vocabulary_guid(
    seeded: httpx.AsyncClient,
    app: FastAPI,
) -> None:
    """A known GUID answers its label while the stored attribute keeps the GUID."""
    store: EntityStore = app.state.entity_store
    created_type = await seeded.post(
        "/api/atlas/v2/types/typedefs",
        json={
            "entityDefs": [
                {
                    "name": "m4i_alias_table",
                    "attributeDefs": [
                        {"name": "qualifiedName", "typeName": "string", "isUnique": True},
                        {"name": "name", "typeName": "string"},
                        {"name": "typeAlias", "typeName": "string"},
                    ],
                }
            ]
        },
    )
    assert created_type.status_code == 200, created_type.text
    aliases = app.state.tenant_stores[INDEX_PREFIX].type_aliases
    created = await aliases.create("m4i_alias_table", "Order table")
    guid = created.guid
    entity_guid = "55555555-5555-4555-8555-555555555555"
    entity = sample_entity(
        store.registry,
        "m4i_alias_table",
        entity_guid,
        {"qualifiedName": "alias@cl", "name": "aliased-order", "typeAlias": guid},
    )
    await store.write([EntityChange(entity)])

    view = (await seeded.get(f"{VIEW}/{entity_guid}")).json()
    assert view["typeAlias"] == "Order table"
    assert view["attributes"]["typeAlias"] == guid
    cards = (await seeded.post(SEARCH, json={"query": "aliased-order"})).json()["cards"]
    aliased = next(card for card in cards if card["guid"] == entity_guid)
    assert aliased["typeAlias"] == "Order table"


@pytest.mark.covers(f"{S}.search", f"{R}.read", rules=["TGA-04"])
async def test__the_view_doors_keep_unknown_uuid_shaped_legacy_alias(
    seeded: httpx.AsyncClient,
    app: FastAPI,
) -> None:
    """An unknown UUID-shaped value remains readable as legacy display text (DD-1049)."""
    store: EntityStore = app.state.entity_store
    created_type = await seeded.post(
        "/api/atlas/v2/types/typedefs",
        json={
            "entityDefs": [
                {
                    "name": "m4i_alias_table",
                    "attributeDefs": [
                        {"name": "qualifiedName", "typeName": "string", "isUnique": True},
                        {"name": "name", "typeName": "string"},
                        {"name": "typeAlias", "typeName": "string"},
                    ],
                }
            ]
        },
    )
    assert created_type.status_code == 200, created_type.text
    legacy = "00000000-0000-4000-8000-00000000000A"
    entity_guid = "55555555-5555-4555-8555-555555555556"
    entity = sample_entity(
        store.registry,
        "m4i_alias_table",
        entity_guid,
        {"qualifiedName": "legacy-alias@cl", "name": "legacy-alias", "typeAlias": legacy},
    )
    await store.write([EntityChange(entity)])

    view = (await seeded.get(f"{VIEW}/{entity_guid}")).json()
    assert view["typeAlias"] == legacy
    assert view["attributes"]["typeAlias"] == legacy
    cards = (await seeded.post(SEARCH, json={"query": "legacy-alias", "facets": ["typeAlias"]})).json()
    card = next(card for card in cards["cards"] if card["guid"] == entity_guid)
    assert card["typeAlias"] == legacy
    assert cards["facets"]["typeAlias"] == [{"value": legacy, "count": 1, "typeName": "m4i_alias_table"}]


@pytest.mark.covers(f"{S}.search", f"{R}.read", f"{R}.write", rules=["TAL-06"])
async def test__view_doors_without_type_alias_read_pass_no_vocabulary(
    seeded: httpx.AsyncClient,
    app: FastAPI,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Entity access without ``TYPE_ALIAS_READ`` never reads the vocabulary and passes none (TAL-06)."""
    granted = Granted(
        "entity-writer",
        frozenset({AtlasPrivilege.ENTITY_READ, AtlasPrivilege.ENTITY_CREATE, AtlasPrivilege.ENTITY_UPDATE}),
    )
    monkeypatch.setitem(app.dependency_overrides, authorizer, lambda: granted)

    async def forbidden_cached_read(self: TypeAliasStore) -> list[StoredTypeAlias]:
        del self
        msg = "the vocabulary cache must not be read without TYPE_ALIAS_READ"
        raise AssertionError(msg)

    monkeypatch.setattr(TypeAliasStore, "cached", forbidden_cached_read)

    view = await seeded.get(f"{VIEW}/{TABLE}")
    assert view.status_code == 200, view.text
    assert "typeAlias" not in view.json()

    cards = await seeded.post(SEARCH, json={"query": "orders"})
    assert cards.status_code == 200, cards.text
    assert all("typeAlias" not in card for card in cards.json()["cards"])

    created = await seeded.post(
        DOOR,
        json={"typeName": "m4i_s_database", "attributes": {"qualifiedName": "db@without-alias-read"}},
    )
    assert created.status_code == 200, created.text


@pytest.mark.covers(f"{S}.search", f"{R}.read", rules=["TGA-04", "TAL-06"])
async def test__view_doors_without_type_alias_read_do_not_show_raw_uuid_shaped_alias(
    seeded: httpx.AsyncClient, app: FastAPI, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Without ``TYPE_ALIAS_READ`` a UUID-shaped stored alias is not shown as raw legacy text (DD-1049, TAL-06)."""
    store: EntityStore = app.state.entity_store
    created_type = await seeded.post(
        "/api/atlas/v2/types/typedefs",
        json={
            "entityDefs": [
                {
                    "name": "m4i_alias_table",
                    "attributeDefs": [
                        {"name": "qualifiedName", "typeName": "string", "isUnique": True},
                        {"name": "name", "typeName": "string"},
                        {"name": "typeAlias", "typeName": "string"},
                    ],
                }
            ]
        },
    )
    assert created_type.status_code == 200, created_type.text
    legacy = "00000000-0000-4000-8000-00000000000A"
    entity_guid = "55555555-5555-4555-8555-555555555557"
    entity = sample_entity(
        store.registry,
        "m4i_alias_table",
        entity_guid,
        {"qualifiedName": "uuid-alias@cl", "name": "uuid-alias", "typeAlias": legacy},
    )
    await store.write([EntityChange(entity)])

    granted = Granted("entity-reader", frozenset({AtlasPrivilege.ENTITY_READ}))
    monkeypatch.setitem(app.dependency_overrides, authorizer, lambda: granted)

    async def forbidden_cached_read(self: TypeAliasStore) -> list[StoredTypeAlias]:
        del self
        msg = "the vocabulary cache must not be read without TYPE_ALIAS_READ"
        raise AssertionError(msg)

    monkeypatch.setattr(TypeAliasStore, "cached", forbidden_cached_read)

    view = await seeded.get(f"{VIEW}/{entity_guid}")
    assert view.status_code == 200, view.text
    assert "typeAlias" not in view.json()
    assert view.json()["attributes"]["typeAlias"] == legacy

    cards = await seeded.post(SEARCH, json={"query": "uuid-alias", "facets": ["typeAlias"]})
    assert cards.status_code == 200, cards.text
    card = next(card for card in cards.json()["cards"] if card["guid"] == entity_guid)
    assert "typeAlias" not in card
    assert cards.json()["facets"]["typeAlias"] == []


@pytest.mark.covers(f"{S}.search", rules=["AVR-02", "AVR-13"])
async def test__a_refused_search_answers_400_with_one_message_per_problem(seeded: httpx.AsyncClient) -> None:
    """The door's own shape: the Aurelius code, the joined message, and one message each (AVR-02, AVR-13)."""
    refused = await seeded.post(SEARCH, json={"bogus": 1, "limit": 0})
    assert refused.status_code == 400
    assert refused.json() == {
        "errorCode": "AURELIUS-400-00-001",
        "errorMessage": "The view door refuses the request: The request holds an unknown option: bogus; "
        "Limit must be between 1 and 100",
        "messages": ["The request holds an unknown option: bogus", "Limit must be between 1 and 100"],
    }

    bodyless = await seeded.post(SEARCH, json=[], headers={"Content-Type": "application/json"})
    assert (bodyless.status_code, bodyless.json()["errorCode"]) == (400, "AURELIUS-400-00-001")


@pytest.mark.covers(f"{R}.read", rules=["AVR-10"])
async def test__the_read_door_answers_the_view_with_the_read_role(
    seeded: httpx.AsyncClient, issuer: FakeIssuer
) -> None:
    """The read door answers the live view, with the role.

    Without it 403 before anything is read; with it the fields, empty derived, and no mark (AVR-10, AVS-02).
    """
    refused = await seeded.get(f"{VIEW}/{TABLE}", headers=as_roles(issuer, "watcher"))
    assert (refused.status_code, refused.json()["errorCode"]) == (403, "AURELIUS-403-00-004")

    view = (await seeded.get(f"{VIEW}/{TABLE}")).json()
    assert view["guid"] == TABLE
    assert view["typeName"] == "m4i_s_table"
    assert view["name"] == view["displayText"] == "orders"
    assert view["qualifiedName"] == "t@cl"
    assert view["status"] == "ACTIVE"
    assert view["labels"] == ["reporting"]
    assert view["attributes"] == {"qualifiedName": "t@cl", "name": "orders"}
    assert view["breadcrumb"] == []
    assert view["relations"] == []
    assert view["quality"] == []
    assert view["sections"] == []
    assert view["stale"] is True  # a catalogue entity the indexer has not derived yet awaits its document (ASD-04)
    assert "governed" not in view


@pytest.mark.covers(f"{R}.read", rules=["AVR-10"])
async def test__a_guid_without_an_entity_is_the_atlas_404(seeded: httpx.AsyncClient) -> None:
    """A missing GUID answers the Atlas 404, not the door's refusal.

    Text that is no UUID is refused as an invalid object id (AVR-10, DV-161).
    """
    missing = await seeded.get(f"{VIEW}/{NIL}")
    assert (missing.status_code, missing.json()["errorCode"]) == (404, "ATLAS-404-00-005")
    assert missing.json()["errorMessage"] == f"Given instance guid {NIL} is invalid/not found"

    invalid = await seeded.get(f"{VIEW}/not-a-guid")
    assert (invalid.status_code, invalid.json()["errorCode"]) == (400, "ATLAS-400-00-021")


@pytest.mark.covers(f"{R}.read", rules=["VDR-02"])
async def test__the_read_door_answers_the_ends_of_its_entity_own_relationships(
    seeded: httpx.AsyncClient, app: FastAPI
) -> None:
    """Each end answers under its relationship attribute, with its type and state; both ends see each other.

    The table's ``home`` answers the database and the database's ``tables`` the table (VDR-02, DD-604); the
    ends ride the entity's own edges, which the store lists, in one batched read.
    """
    store: EntityStore = app.state.entity_store
    created = await RelationshipStore(store, user="u").create(
        AtlasRelationship(
            type_name="s_table_home",
            end1=AtlasObjectId(guid=TABLE, type_name="m4i_s_table"),
            end2=AtlasObjectId(guid=DB, type_name="m4i_s_database"),
        )
    )
    assert created.guid is not None

    view = (await seeded.get(f"{VIEW}/{TABLE}")).json()
    assert view["sections"] == [
        {"attribute": "home", "entities": [{"guid": DB, "typeName": "m4i_s_database", "status": "ACTIVE"}]}
    ]
    other = (await seeded.get(f"{VIEW}/{DB}")).json()
    assert [(r["attribute"], [e["guid"] for e in r["entities"]]) for r in other["sections"]] == [("tables", [TABLE])]

    await RelationshipStore(store, user="u").delete_by_id(created.guid)
    after = (await seeded.get(f"{VIEW}/{TABLE}")).json()
    assert after["sections"] == []  # a deleted edge answers nothing (DD-604)


@pytest.mark.covers(f"{R}.read", rules=["VDR-05"])
async def test__the_read_door_answers_a_propagated_tag_with_the_entity_it_came_from(
    seeded: httpx.AsyncClient, app: FastAPI
) -> None:
    """The view names a tag propagated onto the entity, and the source it rode in from (VDR-05, DD-835).

    ``a`` carries ``c_pii``; the process reads it and writes ``b``, so the tag propagates downstream (PRO-01).
    ``b``'s view answers the name with ``a`` as its source, and never moves it into the entity's own names.
    """
    created = await seeded.post("/api/atlas/v2/types/typedefs", json=catalogue_typed(CLASSIFICATION_TYPES))
    assert created.status_code == 200, created.text
    store: EntityStore = app.state.entity_store
    registry = store.registry
    a = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    b = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
    p1 = "cccccccc-cccc-4ccc-8ccc-cccccccccccc"
    await store.write(
        [
            EntityChange(sample_entity(registry, "m4i_p_data", a, {"qualifiedName": "a", "name": "A"})),
            EntityChange(sample_entity(registry, "m4i_p_data", b, {"qualifiedName": "b", "name": "B"})),
            EntityChange(sample_entity(registry, "m4i_p_process", p1, {"qualifiedName": "p1", "name": "P1"})),
        ]
    )
    await RelationshipStore(store, user="u").create(
        AtlasRelationship(
            type_name="p_input",
            end1=AtlasObjectId(guid=a, type_name="m4i_p_data"),
            end2=AtlasObjectId(guid=p1, type_name="m4i_p_process"),
        )
    )
    await RelationshipStore(store, user="u").create(
        AtlasRelationship(
            type_name="p_output",
            end1=AtlasObjectId(guid=p1, type_name="m4i_p_process"),
            end2=AtlasObjectId(guid=b, type_name="m4i_p_data"),
        )
    )
    attached = await seeded.post(f"/api/atlas/v2/entity/guid/{a}/classifications", json=[{"typeName": "c_pii"}])
    assert attached.status_code == 204, attached.text

    view = (await seeded.get(f"{VIEW}/{b}")).json()
    assert view["classificationNames"] == []  # the tag is a's, not b's (AVS-01)
    assert view["propagatedClassifications"] == [
        {"typeName": "c_pii", "entities": [{"guid": a, "name": "A", "typeName": "m4i_p_data", "status": "ACTIVE"}]}
    ]

    own = (await seeded.get(f"{VIEW}/{a}")).json()
    assert own["classificationNames"] == ["c_pii"]  # attached here, so a's own (VDR-05)
    assert own["propagatedClassifications"] == []

    card = (await seeded.post(SEARCH, json={"query": "b"})).json()["cards"][0]
    # a result line names the propagated tag and its source too (VDR-12, DD-836)
    assert card["propagatedClassifications"] == [
        {"typeName": "c_pii", "entities": [{"guid": a, "name": "A", "typeName": "m4i_p_data", "status": "ACTIVE"}]}
    ]


@pytest.mark.covers(f"{S}.search", f"{R}.read", rules=["VDR-13", "AVS-11"])
async def test__both_doors_answer_the_joined_governance_verdicts(seeded: httpx.AsyncClient, app: FastAPI) -> None:
    """The refused verdicts ride both doors' answers, read from the verdicts index (VDR-13, AVS-11, DD-838).

    The worker's write of the verdict documents stands in for the round here: the doors join whatever the index
    holds, sorted by rule name with the compliant verdict left out. The webapp's mark (16.5h's card) reads it
    from the same field.
    """
    store: EntityStore = app.state.entity_store
    await store.documents.replace_verdicts(
        {
            TABLE: [
                StoredVerdict(
                    id=f"{TABLE}--r-z",
                    entity_guid=TABLE,
                    guid="r-z",
                    name="Zeta",
                    compliant="0",
                    noncompliant_message="the attribute holds no value to show",
                ),
                StoredVerdict(
                    id=f"{TABLE}--r-a",
                    entity_guid=TABLE,
                    guid="r-a",
                    name="Alpha",
                    compliant="0",
                    noncompliant_message="the record does not carry the attribute",
                ),
                StoredVerdict(id=f"{TABLE}--r-p", entity_guid=TABLE, guid="r-p", name="Passes", compliant="1"),
            ]
        }
    )
    rows = [
        {"rule": "r-a", "name": "Alpha", "message": "the record does not carry the attribute"},
        {"rule": "r-z", "name": "Zeta", "message": "the attribute holds no value to show"},
    ]

    view = (await seeded.get(f"{VIEW}/{TABLE}")).json()
    card = (await seeded.post(SEARCH, json={"query": "orders"})).json()["cards"][0]

    assert view["verdicts"] == rows
    assert card["verdicts"] == rows  # the same join on both doors (VDR-13)
    other = (await seeded.get(f"{VIEW}/{DB}")).json()
    assert other["verdicts"] == []  # an unjudged entity answers the field empty (AVS-05)


FIELD, DATASET = (
    "66666666-6666-4666-8666-666666666666",
    "88888888-8888-4888-8888-888888888888",
)
SCORES = ("55555555-5555-4555-8555-555555555555-a", "55555555-5555-4555-8555-555555555555-b")
RULES = ("99999999-9999-4999-8999-999999999999", "33333333-3333-4333-8333-333333333333")
"""A field, a dataset, the GUIDs of two scores naming the field, and of their rules (VDR-16)."""


def _score(guid: str, rule: str, dimension: str, value: float) -> StoredEntity:
    """A stored score entity (ASQ-02) whose result names :data:`FIELD`."""
    return StoredEntity(
        guid=guid,
        type_name="m4i_dq_score",
        quality_result=StoredQualityResult(
            qualityguid=rule,
            name=f"Rule {rule[:4]}",
            dataqualityruledimension=dimension,
            fieldguid=[FIELD],
            dqscore=value,
        ),
    )


@contextlib.asynccontextmanager
async def m4i_app(
    settings: ServerSettings, headers: dict[str, str], tmp_path: Path, fake_es: FakeClient
) -> AsyncIterator[tuple[httpx.AsyncClient, FastAPI]]:
    """A started server that knows the m4i types (VDR-16's field and score), on the fake store."""
    _ = fake_es
    app = create_app(settings.model_copy(update={"models_dir": base_models(tmp_path), "m4i_models_enabled": True}))
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="https://aurelius-atlas", headers=headers) as client:
            yield client, app


@pytest.mark.covers(f"{R}.read", f"{R}.write", rules=["VDR-16", "AVS-13"])
async def test__the_read_door_joins_a_field_s_rule_scores_and_no_other_type_pays_the_read(
    settings: ServerSettings,
    auth_headers: dict[str, str],
    issuer: FakeIssuer,
    fake_es: FakeClient,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The field view carries its rows, the dataset view answers none without a documents read (VDR-16, DD-864).

    The scores stand in for the quality worker's round: the door joins whatever the store holds, in score GUID
    order (ASQ-09). The mutation door's answer carries them only through its re-read, and never echoes what the
    request sent (VDR-13's posture).
    """
    async with m4i_app(settings, auth_headers, tmp_path, fake_es) as (client, app):
        store: EntityStore = app.state.entity_store
        registry = store.registry
        await store.write(
            [
                EntityChange(sample_entity(registry, "m4i_field", FIELD, {"qualifiedName": "f@x", "name": "F"})),
                EntityChange(sample_entity(registry, "m4i_dataset", DATASET, {"qualifiedName": "s@x", "name": "S"})),
            ]
        )
        await store.documents.write([(_score(guid, rule, dimension, value), None) for guid, rule, dimension, value in [
            (SCORES[0], RULES[0], "Accuracy", 0.9),
            (SCORES[1], RULES[1], "Completeness", 0.4),
        ]])  # fmt: skip
        refused = await client.get(f"{VIEW}/{FIELD}", headers=as_roles(issuer, "watcher"))
        assert (refused.status_code, refused.json()["errorCode"]) == (403, "AURELIUS-403-00-004")

        view = (await client.get(f"{VIEW}/{FIELD}")).json()

        assert view["ruleScores"] == [
            {"rule": RULES[0], "name": f"Rule {RULES[0][:4]}", "dimension": "Accuracy", "score": 0.9},
            {"rule": RULES[1], "name": f"Rule {RULES[1][:4]}", "dimension": "Completeness", "score": 0.4},
        ]  # ASQ-09's score GUID order, unchanged (AVS-13)

        calls: list[str] = []
        answer = store.documents.results_by_field

        async def counted(field_guid: str) -> list[StoredQualityResult]:
            calls.append(field_guid)
            return await answer(field_guid)

        monkeypatch.setattr(store.documents, "results_by_field", counted)
        dataset = (await client.get(f"{VIEW}/{DATASET}")).json()
        assert dataset["ruleScores"] == []
        assert calls == []  # the door's type gate: no documents read for a dataset (VDR-16, DD-864)
        again = (await client.get(f"{VIEW}/{FIELD}")).json()
        assert [row["rule"] for row in again["ruleScores"]] == [RULES[0], RULES[1]]
        assert calls == [FIELD]  # the field pays it, once

        async def rounds_owed(timeout_seconds: float) -> bool:  # noqa: ARG001 - as ASU-08's test stands in for the rounds
            return True

        monkeypatch.setattr(view_entity, "derive_written", rounds_owed)
        saved = await client.post(DOOR, json={**view, "ruleScores": [{"rule": "r-lie", "score": 1.0}]})

        assert saved.status_code == 200, saved.text
        assert [row["rule"] for row in saved.json()["ruleScores"]] == [RULES[0], RULES[1]]
        # the mutation answer is the re-read's join, not the request's rows (VDR-13's posture)


RULE_VERDICTS = "/api/aurelius/v1/rule/verdicts"
RULE = "77777777-7777-4777-8777-777777777777"
"""The verdicts door's URL and the GUID of a rule nothing on the store seeds (VDR-14)."""


@pytest.mark.covers("aurelius_atlas_server.routes.view_rule.rule_verdicts", rules=["VDR-14", "AVS-12"])
async def test__the_verdicts_door_needs_the_read_role(
    seeded: httpx.AsyncClient, anonymous: httpx.AsyncClient, issuer: FakeIssuer
) -> None:
    """Anonymous 401; without the role the family's 403; with it the rows (VDR-14, AVR-01's posture)."""
    assert (await seeded.post(RULE_VERDICTS, json={"rule": RULE})).status_code == 200

    anonymous_answer = await anonymous.post(RULE_VERDICTS, json={"rule": RULE})
    assert anonymous_answer.status_code == 401

    refused = await seeded.post(RULE_VERDICTS, json={"rule": RULE}, headers=as_roles(issuer, "watcher"))
    assert refused.status_code == 403
    assert refused.json()["errorCode"] == "AURELIUS-403-00-004"


@pytest.mark.covers("aurelius_atlas_server.routes.view_rule.rule_verdicts", rules=["VDR-14"])
async def test__the_verdicts_door_refuses_every_body_it_cannot_answer(seeded: httpx.AsyncClient) -> None:
    """The door's refusals in its shape, one message each — no verdict read for a refused body (VDR-14, AVR-13)."""
    for body, message in [
        ({}, "The body must name a rule GUID"),
        ({"rule": "not-a-guid"}, "rule must be a GUID"),
    ]:
        refused = await seeded.post(RULE_VERDICTS, json=body)
        assert refused.status_code == 400, refused.text
        assert refused.json()["messages"] == [message]

    bodyless = await seeded.post(RULE_VERDICTS, json=[], headers={"Content-Type": "application/json"})
    assert (bodyless.status_code, bodyless.json()["errorCode"]) == (400, "AURELIUS-400-00-001")


@pytest.mark.covers("aurelius_atlas_server.routes.view_rule.rule_verdicts", rules=["VDR-14", "AVS-12", "ASG-09"])
async def test__the_verdicts_door_answers_a_rule_s_rows_and_nothing_else(
    seeded: httpx.AsyncClient, app: FastAPI
) -> None:
    """One call answers both verdict sets the legacy asked in two (DV-201): rows in id order, null verdict, empty.

    The worker's write of the verdict documents stands in for the round here (ASG-06), as the verdicts join of
    the other doors does; the door never reads the rule's entity (VDR-14, ADR 071 R2), so an unheld GUID and a
    GUID of anything at all answer the empty list.
    """
    store: EntityStore = app.state.entity_store
    await store.documents.replace_verdicts(
        {
            TABLE: [
                StoredVerdict(
                    id=f"{TABLE}--{RULE}",
                    entity_guid=TABLE,
                    guid=RULE,
                    name="Name present",
                    compliant="0",
                    noncompliant_message="the record does not carry the attribute",
                ),
            ],
            DB: [
                StoredVerdict(id=f"{DB}--{RULE}", entity_guid=DB, guid=RULE, name="Name present", compliant="1"),
                StoredVerdict(id="nil-hold", entity_guid=NIL, guid=RULE, name="Name present", compliant=""),
            ],
        }
    )

    answer = await seeded.post(RULE_VERDICTS, json={"rule": RULE})
    assert answer.status_code == 200, answer.text
    assert answer.json() == {
        "verdicts": [
            {"entity": DB, "compliant": True, "name": "Name present", "message": ""},
            {
                "entity": TABLE,
                "compliant": False,
                "name": "Name present",
                "message": "the record does not carry the attribute",
            },
            {"entity": NIL, "compliant": None, "name": "Name present", "message": ""},
        ]
    }  # document id order (ASG-09); the verdict holding neither "1" nor "0" answers null (AVS-12)

    absent = await seeded.post(RULE_VERDICTS, json={"rule": "88888888-8888-4888-8888-888888888888"})
    assert absent.json() == {"verdicts": []}  # the door names no rule and reads no entity (VDR-14)


@pytest.mark.covers(f"{S}.search", f"{R}.read", rules=["AVR-08", "AVR-10", "MMS-09"])
async def test__both_doors_answer_the_same_card_fields(seeded: httpx.AsyncClient) -> None:
    """The card from the search door and the view from the read door hold the same shared fields (AVR-08, AVR-10)."""
    answer = (await seeded.post(SEARCH, json={"query": "orders"})).json()
    (card,) = answer["cards"]
    view = (await seeded.get(f"{VIEW}/{TABLE}")).json()

    shared = ("guid", "typeName", "superTypeNames", "name", "qualifiedName", "displayText", "status", "labels")
    assert {field: card[field] for field in shared} == {field: view[field] for field in shared}
