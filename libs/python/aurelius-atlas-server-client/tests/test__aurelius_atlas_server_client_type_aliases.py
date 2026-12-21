"""``TypeAliasesApi`` against the recording transport (CLT-01..CLT-04).

The tenant's curated type alias vocabulary of ``routes/type_aliases.py`` (7.72,
TAL-02..TAL-06, TAL-10): list, create, rename and delete under
``/api/aurelius/v1/type-aliases``. The recorder pins method, path and body for
every route (CL-02); the answers are the client library's own models (DD-562).
"""

import json
from typing import Any

import httpx2 as httpx
import pytest
from aurelius_atlas_server_client.client import AtlasClient, AtlasClientError
from server_recorder import Recorder

G_ONE = "00000000-0000-4000-8000-00000000000f"
ROOT = "/api/aurelius/v1/type-aliases"
ENTRY: dict[str, Any] = {"guid": G_ONE, "typeName": "m4i_dataset", "alias": "Kafka Topic"}


def _client(recorder: Recorder) -> AtlasClient:
    """The client under test on the recording transport (CL-02)."""
    return AtlasClient(httpx.AsyncClient(base_url="https://atlas.test", transport=recorder.transport()), "tok")


def _body(request: httpx.Request) -> Any:  # noqa: ANN401 - the JSON body of the request
    """The request's JSON body."""
    return json.loads(request.content)


@pytest.mark.covers("aurelius_atlas_server_client.client.TypeAliasesApi.list", rules=["CLT-01"])
async def test__list_answers_the_tenant_vocabulary(recorder: Recorder) -> None:
    """``GET /type-aliases``: the aliases, parsed into the client's answer model (TAL-02)."""
    recorder.answer(200, {"aliases": [ENTRY]})

    answer = await _client(recorder).type_aliases.list()

    sent = recorder.sent()
    assert sent.method == "GET"
    assert sent.url.path == ROOT
    assert answer.aliases[0].guid == G_ONE
    assert answer.aliases[0].type_name == "m4i_dataset"
    assert answer.aliases[0].alias == "Kafka Topic"


@pytest.mark.covers("aurelius_atlas_server_client.client.TypeAliasesApi.create", rules=["CLT-02"])
async def test__create_sends_the_base_type_and_alias(recorder: Recorder) -> None:
    """``POST /type-aliases``: the camelCase body and the added alias answer (TAL-03, TAL-04)."""
    recorder.answer(200, {"aliases": [ENTRY]})

    answer = await _client(recorder).type_aliases.create("m4i_dataset", "Kafka Topic")

    sent = recorder.sent()
    assert sent.method == "POST"
    assert sent.url.path == ROOT
    assert _body(sent) == {"typeName": "m4i_dataset", "alias": "Kafka Topic"}
    assert answer.aliases[0].guid == G_ONE


@pytest.mark.covers("aurelius_atlas_server_client.client.TypeAliasesApi.rename", rules=["CLT-03"])
async def test__rename_sends_the_new_alias_by_guid(recorder: Recorder) -> None:
    """``PUT /type-aliases/{guid}``: the new alias text and the renamed answer (TAL-10)."""
    recorder.answer(200, {"aliases": [{**ENTRY, "alias": "Kafka Stream"}]})

    answer = await _client(recorder).type_aliases.rename(G_ONE, "Kafka Stream")

    sent = recorder.sent()
    assert sent.method == "PUT"
    assert sent.url.path == f"{ROOT}/{G_ONE}"
    assert _body(sent) == {"alias": "Kafka Stream"}
    assert answer.aliases[0].alias == "Kafka Stream"


@pytest.mark.covers("aurelius_atlas_server_client.client.TypeAliasesApi.delete", rules=["CLT-04"])
async def test__delete_removes_the_alias_by_guid(recorder: Recorder) -> None:
    """``DELETE /type-aliases/{guid}``: the 204 answers ``None`` (TAL-05)."""
    recorder.answer(204)

    result = await _client(recorder).type_aliases.delete(G_ONE)

    sent = recorder.sent()
    assert sent.method == "DELETE"
    assert sent.url.path == f"{ROOT}/{G_ONE}"
    assert result is None


@pytest.mark.covers("aurelius_atlas_server_client.client.TypeAliasesApi.find_or_create", rules=["TGA-02"])
async def test__find_or_create_reuses_an_alias_and_relists_after_a_create_conflict(recorder: Recorder) -> None:
    """The scanner finds case-insensitive entries and resolves a duplicate-create race by listing again."""
    recorder.answer(200, {"aliases": [ENTRY]})
    existing = await _client(recorder).type_aliases.find_or_create("m4i_dataset", " kafka topic ")
    assert existing.guid == G_ONE
    assert [request.method for request in recorder.requests] == ["GET"]

    recorder.answer(200, {"aliases": []})
    recorder.answer(409, {"errorCode": "AURELIUS-409-00-003", "errorMessage": "duplicate"})
    recorder.answer(200, {"aliases": [ENTRY]})
    raced = await _client(recorder).type_aliases.find_or_create("m4i_dataset", "Kafka Topic")
    assert raced.guid == G_ONE
    assert [request.method for request in recorder.requests[1:]] == ["GET", "POST", "GET"]


@pytest.mark.covers("aurelius_atlas_server_client.client.TypeAliasesApi.create", rules=["CLT-02", "CL-04"])
async def test__a_duplicate_alias_raises_the_server_error(recorder: Recorder) -> None:
    """A 409 duplicate is the client's ``AtlasClientError`` with the server's error body (CL-04)."""
    recorder.answer(
        409,
        {"errorCode": "AURELIUS-409-00-003", "errorMessage": "The type alias Kafka Topic already exists"},
    )

    client = _client(recorder)
    with pytest.raises(AtlasClientError) as raised:
        await client.type_aliases.create("m4i_dataset", "Kafka Topic")

    assert raised.value.status_code == 409
    assert raised.value.info is not None
    assert raised.value.info.error_code == "AURELIUS-409-00-003"


@pytest.mark.covers("aurelius_atlas_server_client.client.TypeAliasesApi.find_or_create", rules=["TGA-02"])
async def test__find_or_create_trims_type_name_and_alias_before_matching(recorder: Recorder) -> None:
    """Surrounding whitespace does not hide an existing vocabulary entry (TGA-02)."""
    recorder.answer(200, {"aliases": [ENTRY]})

    existing = await _client(recorder).type_aliases.find_or_create(" m4i_dataset ", " kafka topic ")

    assert existing.guid == G_ONE
    assert [request.method for request in recorder.requests] == ["GET"]


@pytest.mark.covers(
    "aurelius_atlas_server_client.client.TypeAliasesApi.rename",
    "aurelius_atlas_server_client.client.TypeAliasesApi.delete",
    rules=["CLT-03", "CLT-04"],
)
async def test__rename_and_delete_encode_the_guid_path_segment(recorder: Recorder) -> None:
    """A GUID is one encoded path segment, including reserved characters (TAL-10, TAL-05)."""
    guid = "a/b c?d#e"
    encoded_guid = "a%2Fb%20c%3Fd%23e"
    recorder.answer(200, {"aliases": [{**ENTRY, "alias": "Kafka Stream"}]})
    recorder.answer(204)

    client = _client(recorder)
    await client.type_aliases.rename(guid, "Kafka Stream")
    await client.type_aliases.delete(guid)

    renamed = recorder.sent(0)
    deleted = recorder.sent(1)
    assert renamed.method == "PUT"
    assert renamed.url.raw_path == f"{ROOT}/{encoded_guid}".encode()
    assert deleted.method == "DELETE"
    assert deleted.url.raw_path == f"{ROOT}/{encoded_guid}".encode()
