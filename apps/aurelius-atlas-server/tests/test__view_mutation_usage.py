"""The mutation door on a usage link, whose two ends sit on one type (18.9, EUS-02, EUS-10).

``m4i_data_entity_usage`` joins two entities of the same type through two ``SET`` ends, ``uses`` and
``usedBy``. The editor saves both ends of an entity in one request, so one save can turn a link around:
the entity that was used by the other now uses it.
"""

import shutil
from pathlib import Path
from typing import Any

import httpx2 as httpx
import pytest
from aurelius_atlas_core.model_loader import BUILTIN_MODELS_DIR

D = "aurelius_atlas_core.view_mutation.ViewMutationDoor.apply"
ENTITY = "/api/atlas/v2/entity"
DOOR = "/api/aurelius/v1/entity"
VIEW = f"{DOOR}/guid"

USAGE_TYPES: dict[str, Any] = {
    "entityDefs": [{"name": "u_entity", "superTypes": ["Asset"]}],
    "relationshipDefs": [
        {
            "name": "u_usage",
            "relationshipCategory": "ASSOCIATION",
            "propagateTags": "NONE",
            "options": {"noSelfReference": "true", "deleteWithEitherEnd": "true"},
            "endDef1": {"type": "u_entity", "name": "uses", "cardinality": "SET"},
            "endDef2": {"type": "u_entity", "name": "usedBy", "cardinality": "SET"},
        }
    ],
}
"""The dictionary's usage shape on a type of the test's own."""


@pytest.fixture
def models_dir(tmp_path: Path) -> Path:
    """Atlas's base model alone, for ``Asset`` (MDL-16)."""
    model = Path("0000-Area0") / "0010-base_model.json"
    directory = tmp_path / "core-models"
    (directory / model.parent).mkdir(parents=True)
    shutil.copy(BUILTIN_MODELS_DIR / model, directory / model)
    return directory


@pytest.fixture
async def typed(client: httpx.AsyncClient) -> httpx.AsyncClient:
    """The client of a server that knows the usage type."""
    created = await client.post("/api/atlas/v2/types/typedefs", json=USAGE_TYPES)
    assert created.status_code == 200, created.text
    return client


async def create(client: httpx.AsyncClient, name: str) -> str:
    """An entity created through the Atlas route; its GUID."""
    body = {"entity": {"typeName": "u_entity", "attributes": {"qualifiedName": f"{name}@usage", "name": name}}}
    created = await client.post(ENTITY, json=body)
    assert created.status_code == 200, created.text
    return created.json()["mutatedEntities"]["CREATE"][0]["guid"]


async def save(client: httpx.AsyncClient, guid: str, name: str, sections: list[dict[str, Any]]) -> httpx.Response:
    """One save of the entity's sections through the mutation door, at its live update time."""
    view = await client.get(f"{VIEW}/{guid}")
    assert view.status_code == 200, view.text
    body = {
        "guid": guid,
        "typeName": "u_entity",
        "updateTime": view.json()["updateTime"],
        "attributes": {"qualifiedName": f"{name}@usage", "name": name},
        "sections": sections,
    }
    return await client.post(DOOR, json=body)


async def active_ends(client: httpx.AsyncClient, guid: str, attribute: str) -> list[str]:
    """The GUIDs the entity's relationship attribute names with an active relationship, through the Atlas read."""
    found = await client.get(f"{ENTITY}/guid/{guid}")
    assert found.status_code == 200, found.text
    ends = found.json()["entity"].get("relationshipAttributes", {}).get(attribute) or []
    return sorted(end["guid"] for end in ends if end.get("relationshipStatus") == "ACTIVE")


@pytest.mark.covers(D, rules=["EUS-02", "EUS-10"])
@pytest.mark.parametrize("uses_first", [False, True], ids=["used-by-first", "uses-first"])
async def test__one_save_turns_used_by_into_uses(typed: httpx.AsyncClient, uses_first: bool) -> None:  # noqa: FBT001
    """Entity 1 is used by entity 2; one save of entity 1 drops ``usedBy`` 2 and names ``uses`` 2. The link is
    turned around: entity 1 uses entity 2, and nothing is left of the old direction (EUS-10).
    """  # noqa: D205 - one sentence
    one = await create(typed, "one")
    two = await create(typed, "two")
    linked = await save(typed, one, "one", [{"attribute": "usedBy", "entities": [two]}])
    assert linked.status_code == 200, linked.text
    assert await active_ends(typed, one, "usedBy") == [two]
    assert await active_ends(typed, two, "uses") == [one]

    sections = [{"attribute": "usedBy", "entities": []}, {"attribute": "uses", "entities": [two]}]
    turned = await save(
        typed,
        one,
        "one",
        sections[::-1] if uses_first else sections,
    )

    assert turned.status_code == 200, turned.text
    assert await active_ends(typed, one, "uses") == [two]
    assert await active_ends(typed, one, "usedBy") == []
    assert await active_ends(typed, two, "usedBy") == [one]
    assert await active_ends(typed, two, "uses") == []


@pytest.mark.covers(D, rules=["EUS-10"])
@pytest.mark.parametrize("uses_first", [False, True], ids=["used-by-first", "uses-first"])
async def test__one_save_turns_uses_into_used_by(typed: httpx.AsyncClient, uses_first: bool) -> None:  # noqa: FBT001
    """The mirror: entity 1 uses entity 2; one save of entity 1 drops ``uses`` 2 and names ``usedBy`` 2. The new
    edge runs into entity 1, so the door must not take the old outgoing edge for it and delete it twice (EUS-10).
    """  # noqa: D205 - one sentence
    one = await create(typed, "one")
    two = await create(typed, "two")
    linked = await save(typed, one, "one", [{"attribute": "uses", "entities": [two]}])
    assert linked.status_code == 200, linked.text
    assert await active_ends(typed, two, "usedBy") == [one]

    sections = [{"attribute": "usedBy", "entities": [two]}, {"attribute": "uses", "entities": []}]
    turned = await save(typed, one, "one", sections[::-1] if uses_first else sections)

    assert turned.status_code == 200, turned.text
    assert await active_ends(typed, one, "usedBy") == [two]
    assert await active_ends(typed, one, "uses") == []
    assert await active_ends(typed, two, "uses") == [one]
    assert await active_ends(typed, two, "usedBy") == []
