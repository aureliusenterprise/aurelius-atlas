"""The HTTP side of the entity writes of ``EntityREST`` (EWR-01 to EWR-16).

Read from ``EntityREST`` and ``AtlasEntityStoreV2`` of Apache Atlas 2.4.0 and its test ``EntityV2JerseyResourceIT``;
the write rules themselves are tested on ``EntityWriter`` in ``aurelius-atlas-core``.
"""

from typing import Any

import httpx2 as httpx
import pytest
from aurelius_atlas_core.testing.entity_samples import RELATIONSHIP_TYPES, SAMPLE_TYPES, WRITE_TYPES

E = "aurelius_atlas_server.routes.entity"
ENTITY = "/api/atlas/v2/entity"
JSON = "application/json; charset=UTF-8"


@pytest.fixture
async def typed(client: httpx.AsyncClient) -> httpx.AsyncClient:
    """The client of a server holding the sample and write types."""
    for types in (SAMPLE_TYPES, WRITE_TYPES):
        created = await client.post("/api/atlas/v2/types/typedefs", json=types)
        assert created.status_code == 200, created.text
    return client


async def send(client: httpx.AsyncClient, method: str, path: str, **kwargs: Any) -> tuple[int, Any]:  # noqa: ANN401
    """The status and JSON body of a request, which must be Atlas JSON."""
    response = await client.request(method, f"{ENTITY}{path}", **kwargs)
    assert response.headers["content-type"] == JSON
    return response.status_code, response.json()


def error(code: str, message: str) -> dict[str, str]:
    """Atlas's error body."""
    return {"errorCode": code, "errorMessage": message}


@pytest.mark.covers(
    f"{E}.partial_update_entity_by_unique_attrs", f"{E}.partial_update_entity_attr_by_guid", rules=["EWR-01"]
)
@pytest.mark.parametrize(
    ("path", "param"),
    [
        ("/uniqueAttribute/type/{}", "typeName"),
        ("/guid/{}", "guid"),
        (f"/guid/{'11111111-1111-4111-8111-111111111111'}?name={{}}", "name"),
    ],
)
async def test__a_type_name_guid_or_name_over_4096_characters_is_refused(
    client: httpx.AsyncClient, path: str, param: str
) -> None:
    """``Servlets.validateQueryParamLength`` runs before anything is read."""
    assert await send(client, "PUT", path.format("x" * 4097), json="v") == (
        400,
        error("ATLAS-400-00-057", f"Length of query param {param} exceeds the limit"),
    )


@pytest.mark.covers(
    f"{E}.create_or_update",
    "aurelius_atlas_server.bodies.json_body",
    "aurelius_atlas_server.bodies.model_body",
    rules=["EWR-02", "EWR-13"],
)
async def test__an_entity_is_created_then_read_back(typed: httpx.AsyncClient) -> None:
    """``POST /``: the mutation response names the new GUID; the entity reads back as stored."""
    body = {"entity": {"typeName": "s_table", "guid": "-1", "attributes": {"qualifiedName": "t@cl", "sizes": [1.50]}}}

    status, created = await send(typed, "POST", "", json=body)
    guid = created["guidAssignments"]["-1"]
    _, read = await send(typed, "GET", f"/guid/{guid}")

    assert status == 200
    assert created["mutatedEntities"]["CREATE"][0]["guid"] == guid
    assert read["entity"]["attributes"]["sizes"] == [1]


@pytest.mark.covers(
    f"{E}.create_or_update",
    f"{E}.create_or_update_bulk",
    "aurelius_atlas_server.bodies.json_body",
    "aurelius_atlas_server.bodies.model_body",
    rules=["EWR-02"],
)
async def test__a_request_without_entities_or_with_a_bad_body_fails(typed: httpx.AsyncClient) -> None:
    """No entity: ``INVALID_PARAMETERS``; a body that is not JSON or not the model: ``BAD_REQUEST`` (DV-10)."""
    assert await send(typed, "POST", "", content=b"") == (
        400,
        error("ATLAS-400-00-01A", "invalid parameters: found null entity"),
    )
    assert await send(typed, "POST", "/bulk", json={}) == (
        400,
        error("ATLAS-400-00-01A", "invalid parameters: no entities to create/update."),
    )
    status, bad = await send(typed, "POST", "/bulk", content=b"{")
    assert (status, bad["errorCode"]) == (400, "ATLAS-400-00-029")
    status, bad = await send(typed, "POST", "/bulk", json={"entities": 5})
    assert (status, bad["errorCode"]) == (400, "ATLAS-400-00-029")
    assert bad["errorMessage"].startswith("Invalid AtlasEntitiesWithExtInfo: ")


@pytest.mark.covers(f"{E}.create_or_update", "aurelius_atlas_server.bodies.json_model", rules=["DV-162"])
async def test__a_write_body_names_every_guid_as_placeholder_or_uuid_text(typed: httpx.AsyncClient) -> None:
    """A create names a stored entity by UUID text, or a request one by a placeholder; other text fails (DV-162)."""
    assert await send(
        typed, "POST", "", json={"entity": {"typeName": "s_table", "guid": "nope", "attributes": {"name": "n"}}}
    ) == (400, error("ATLAS-400-00-021", "ObjectId is not valid nope"))
    assert await send(
        typed,
        "POST",
        "",
        json={
            "entity": {"typeName": "s_table", "guid": "-1", "attributes": {"name": "n"}},
            "referredEntities": {"bad-key": {"typeName": "s_database", "guid": "-2"}},
        },
    ) == (400, error("ATLAS-400-00-021", "ObjectId is not valid bad-key"))


@pytest.mark.covers(
    f"{E}.create_or_update_bulk", f"{E}.partial_update_entity_by_unique_attrs", rules=["EWR-13", "EWR-14"]
)
async def test__entities_are_created_in_bulk_and_updated_by_unique_attributes(typed: httpx.AsyncClient) -> None:
    """``POST bulk`` creates both; ``PUT uniqueAttribute`` answers ``PARTIAL_UPDATE`` and checks its input."""
    entities = [
        {"typeName": "s_database", "guid": "-1", "attributes": {"qualifiedName": "db@cl"}},
        {"typeName": "s_table", "guid": "-2", "attributes": {"qualifiedName": "t@cl", "db": {"guid": "-1"}}},
    ]
    path = "/uniqueAttribute/type/s_table"

    _, created = await send(typed, "POST", "/bulk", json={"entities": entities})
    status, updated = await send(
        typed,
        "PUT",
        path,
        params={"attr:qualifiedName": "t@cl"},
        json={"entity": {"typeName": "s_table", "attributes": {"name": "n"}}},
    )

    assert list(created["guidAssignments"]) == ["-1", "-2"]
    assert len(created["mutatedEntities"]["CREATE"]) == 2
    assert status == 200
    assert updated["partialUpdatedEntities"][0]["attributes"]["name"] == "n"
    assert await send(typed, "PUT", path, params={"attr:qualifiedName": "t@cl"}, content=b"") == (
        400,
        error("ATLAS-400-00-01A", "invalid parameters: no entity to update."),
    )
    assert await send(
        typed, "PUT", path, params={"attr:qualifiedName": "x"}, json={"entity": {"typeName": "s_table"}}
    ) == (
        404,
        error("ATLAS-404-00-009", "Instance s_table with unique attribute {qualifiedName=x} does not exist"),
    )
    assert await send(typed, "PUT", path, params={"attr:name": "n"}, json={}) == (
        400,
        error("ATLAS-400-00-013", "Type s_table with unique attribute name does not exist"),
    )


@pytest.mark.covers(f"{E}.partial_update_entity_attr_by_guid", rules=["EWR-15"])
async def test__one_attribute_is_set_by_guid(typed: httpx.AsyncClient) -> None:
    """``PUT guid/{guid}?name=``: the body is the value; an unknown attribute fails."""
    _, created = await send(
        typed,
        "POST",
        "",
        json={"entity": {"typeName": "s_table", "guid": "-1", "attributes": {"qualifiedName": "t@cl"}}},
    )
    guid = created["guidAssignments"]["-1"]

    status, updated = await send(typed, "PUT", f"/guid/{guid}", params={"name": "name"}, json="orders")

    assert (status, updated["mutatedEntities"]["PARTIAL_UPDATE"][0]["displayText"]) == (200, "orders")
    assert await send(typed, "PUT", f"/guid/{guid}", params={"name": "nothing"}, json=1) == (
        400,
        error("ATLAS-400-00-023", "Attribute nothing not found for type s_table"),
    )


@pytest.mark.covers(f"{E}.create_or_update", rules=["RPS-04"])
async def test__unsafe_reparent_is_read_as_a_query_flag(client: httpx.AsyncClient) -> None:
    """``unsafeReparent`` on the write: true only for ``true`` in any case; absent or any other is false (RPS-04)."""
    for types in (SAMPLE_TYPES, WRITE_TYPES, RELATIONSHIP_TYPES):
        assert (await client.post("/api/atlas/v2/types/typedefs", json=types)).status_code == 200

    async def held_note(suffix: str) -> tuple[str, str, dict[str, Any]]:
        """A boxed choice and a note asking to list it, as one POST body (RPS-01's held save)."""
        made = (
            await client.post(
                f"{ENTITY}/bulk",
                json={
                    "entities": [
                        {"typeName": "s_box", "guid": "-1", "attributes": {"qualifiedName": f"b{suffix}"}},
                        {"typeName": "s_note", "guid": "-2", "attributes": {"qualifiedName": f"n{suffix}"}},
                        {
                            "typeName": "s_choice",
                            "guid": "-3",
                            "attributes": {"qualifiedName": f"c{suffix}"},
                            "relationshipAttributes": {"box": {"guid": "-1", "typeName": "s_box"}},
                        },
                    ]
                },
            )
        ).json()
        ids = made["guidAssignments"]
        body = {
            "entity": {
                "typeName": "s_note",
                "guid": ids["-2"],
                "attributes": {},
                "relationshipAttributes": {"noted": [{"guid": ids["-3"], "typeName": "s_choice"}]},
            }
        }
        return ids["-2"], ids["-3"], body

    # absent: false, refused (RPS-01)
    _, _, body = await held_note("@absent")
    refused = await client.post(ENTITY, json=body)
    assert (refused.status_code, refused.json()["errorCode"]) == (404, "ATLAS-404-00-007")

    # any other value is false too, refused
    _, _, body = await held_note("@other")
    other = await client.post(ENTITY, json=body, params={"unsafeReparent": "yes"})
    assert other.status_code == 404

    # ?unsafeReparent=TRUE is true: the move lands and the choice reads back under the note (RPS-05)
    note, choice, body = await held_note("@true")
    moved = await client.post(ENTITY, json=body, params={"unsafeReparent": "TRUE"})
    found = await client.get(f"{ENTITY}/guid/{choice}")

    assert moved.status_code == 200, moved.text
    assert found.json()["entity"]["relationshipAttributes"]["note"]["guid"] == note


@pytest.mark.covers(f"{E}.create_or_update", rules=["EWR-07"])
async def test__nan_and_infinity_are_refused_as_invalid_values_not_server_errors(typed: httpx.AsyncClient) -> None:
    """Python's JSON reads the ``NaN`` and ``Infinity`` literals; ``long`` and ``bigdecimal`` refuse them.

    The refusal is the normal invalid-value answer (``INSTANCE_CRUD_INVALID_PARAMS``), not a 500.
    """
    created = await typed.post(
        "/api/atlas/v2/types/typedefs",
        json={
            "entityDefs": [
                {
                    "name": "n",
                    "attributeDefs": [
                        {"name": "a", "typeName": "long", "isOptional": True},
                        {"name": "b", "typeName": "bigdecimal", "isOptional": True},
                    ],
                }
            ]
        },
    )
    assert created.status_code == 200, created.text

    for value, text in ((b"NaN", "NaN"), (b"Infinity", "Infinity"), (b"-Infinity", "-Infinity")):
        attributes = b'{"a": ' + value + b', "b": ' + value + b"}"
        body = b'{"entity": {"typeName": "n", "guid": "-1", "attributes": ' + attributes + b"}}"
        assert await send(typed, "POST", "", content=body) == (
            404,
            error(
                "ATLAS-404-00-007",
                "Invalid instance creation/updation parameters passed : "
                f"[n.a={text}: invalid value for type long, n.b={text}: invalid value for type bigdecimal]",
            ),
        )
