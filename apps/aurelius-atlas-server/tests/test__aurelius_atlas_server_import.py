"""``POST /api/atlas/admin/import`` and ``importfile`` (IMS-01, IMS-06), as Apache Atlas 2.4.0's ``AdminResource``."""

import io
import zipfile
from collections.abc import AsyncIterator
from pathlib import Path

import httpx2 as httpx
import pytest
from aurelius_atlas_server.deps import read_settings
from base_models import base_models
from fake_issuer import FakeIssuer
from fastapi import FastAPI

ADMIN = "/api/atlas/admin"
TYPES = {
    "entityDefs": [
        {
            "name": "t_imp",
            "superTypes": [],
            "attributeDefs": [{"name": "qualifiedName", "typeName": "string", "isUnique": True, "isOptional": False}],
        }
    ]
}


@pytest.fixture
def models_dir(tmp_path: Path) -> Path:
    """Atlas's base model: an export or import records its servers and audit entry (REP-02)."""
    return base_models(tmp_path)


async def exported(client: httpx.AsyncClient) -> bytes:
    """The ZIP of an export of a new ``t_imp``."""
    assert (await client.post("/api/atlas/v2/types/typedefs", json=TYPES)).status_code == 200
    body = {"entity": {"typeName": "t_imp", "attributes": {"qualifiedName": "q"}}}
    guid = (await client.post("/api/atlas/v2/entity", json=body)).json()["mutatedEntities"]["CREATE"][0]["guid"]
    return (await client.post(f"{ADMIN}/export", json={"itemsToExport": [{"guid": guid}]})).content


def empty_zip() -> bytes:
    """A ZIP whose export order is empty."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("atlas-export-order.json", "[]")
    return buffer.getvalue()


@pytest.mark.covers(
    "aurelius_atlas_server.routes.admin.import_data",
    "aurelius_atlas_server.routes.admin._import_request",
    rules=["IMS-01"],
)
async def test__an_upload_is_imported(client: httpx.AsyncClient, issuer: FakeIssuer) -> None:
    """The result of the import; an empty ZIP answers an empty result; ``importData`` needs ``ADMIN_IMPORT``."""
    content = await exported(client)

    found = await client.post(f"{ADMIN}/import", files={"data": ("e.zip", content)}, data={"request": "{}"})
    empty = await client.post(f"{ADMIN}/import", files={"data": ("e.zip", empty_zip())})
    reader = {"Authorization": f"Bearer {issuer.token('reader', atlas_roles=('atlas-read',))}"}
    refused = await client.post(f"{ADMIN}/import", files={"data": ("e.zip", content)}, headers=reader)

    assert found.status_code == 200
    assert (found.json()["operationStatus"], found.json()["userName"]) == ("SUCCESS", "admin")
    assert (empty.status_code, empty.json()["operationStatus"], empty.json()["processedEntities"]) == (200, "FAIL", [])
    assert refused.json()["errorMessage"] == "reader is not authorized to perform importData"


@pytest.mark.covers(
    "aurelius_atlas_server.routes.admin.import_file",
    "aurelius_atlas_server.routes.admin._exclusively",
    rules=["IMS-06", "SVC-06"],
)
async def test__a_file_is_imported_from_the_import_folder(
    app: FastAPI, client: httpx.AsyncClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Only with an import folder; another import running refuses an upload."""
    (tmp_path / "e.zip").write_bytes(await exported(client))

    refused = await client.post(f"{ADMIN}/importfile", json={"options": {"fileName": "e.zip"}})
    monkeypatch.setitem(
        app.dependency_overrides,
        read_settings,
        lambda: app.state.settings.model_copy(update={"import_folder": tmp_path}),
    )
    found = await client.post(f"{ADMIN}/importfile", json={"options": {"fileName": "e.zip"}})
    lock = app.state.import_export_lock
    await lock.acquire()
    try:
        busy = await client.post(f"{ADMIN}/import", files={"data": ("e.zip", empty_zip())})
    finally:
        lock.release()

    assert (refused.status_code, refused.json()["errorMessage"]) == (400, "invalid parameters: e.zip: file not found")
    assert found.json()["operationStatus"] == "SUCCESS"
    assert (busy.status_code, busy.json()["errorCode"]) == (409, "ATLAS-500-00-006")


@pytest.mark.covers(
    "aurelius_atlas_server.routes.admin.import_data",
    "aurelius_atlas_server.uploads.read_upload",
    rules=["SRV-12"],
)
async def test__an_upload_past_the_limit_is_refused(
    app: FastAPI, client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The refusal names the field and the limit, before the ZIP is read or the import lock taken (SRV-12)."""
    monkeypatch.setitem(
        app.dependency_overrides,
        read_settings,
        lambda: app.state.settings.model_copy(update={"upload_max_bytes": 1024}),
    )
    padding = "0" * 4096
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_STORED) as archive:
        archive.writestr("atlas-export-order.json", "[]")
        archive.writestr("padding.json", padding)

    refused = await client.post(f"{ADMIN}/import", files={"data": ("big.zip", buffer.getvalue())})
    empty = await client.post(f"{ADMIN}/import", files={"data": ("e.zip", empty_zip())})

    assert refused.status_code == 413
    assert refused.json()["errorCode"] == "AURELIUS-413-00-001"
    assert refused.json()["errorMessage"] == "The uploaded data is larger than 1024 bytes"
    assert empty.status_code == 200


BOUNDARY = "wp05boundary"
"""The boundary the counted uploads below frame their parts with."""


class CountedStream(httpx.AsyncByteStream):
    """The body of an upload, counting the bytes the server actually asked for."""

    def __init__(self, chunks: list[bytes]) -> None:
        self._chunks = chunks
        self.pulled = 0
        """Bytes handed to the server so far."""

    async def __aiter__(self) -> AsyncIterator[bytes]:
        for chunk in self._chunks:
            self.pulled += len(chunk)
            yield chunk


def multipart_body(field: str, file_name: str, content: bytes) -> bytes:
    """A multipart form body whose only part is ``field``/``file_name`` holding ``content``."""
    head = (
        f"--{BOUNDARY}\r\n"
        f'Content-Disposition: form-data; name="{field}"; filename="{file_name}"\r\n'
        "Content-Type: application/octet-stream\r\n\r\n"
    ).encode()
    return head + content + f"\r\n--{BOUNDARY}--\r\n".encode()


def chunked(body: bytes, size: int = 256) -> list[bytes]:
    """``body`` cut into pieces of at most ``size`` bytes."""
    return [body[start : start + size] for start in range(0, len(body), size)]


@pytest.mark.covers(
    "aurelius_atlas_server.uploads.read_upload",
    "aurelius_atlas_server.uploads._feed",
    rules=["SRV-12"],
)
async def test__an_oversized_upload_is_refused_before_its_whole_body_is_read(
    app: FastAPI, client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The server stops reading the socket once the file passes the limit, so it never holds the whole upload."""
    monkeypatch.setitem(
        app.dependency_overrides,
        read_settings,
        lambda: app.state.settings.model_copy(update={"upload_max_bytes": 1024}),
    )
    body = multipart_body("data", "big.zip", b"0" * (200 * 1024))
    stream = CountedStream(chunked(body))
    request = client.build_request(
        "POST",
        f"{ADMIN}/import",
        content=stream,
        headers={"content-type": f"multipart/form-data; boundary={BOUNDARY}", "transfer-encoding": "chunked"},
    )

    refused = await client.send(request)

    assert refused.status_code == 413
    assert refused.json()["errorCode"] == "AURELIUS-413-00-001"
    assert stream.pulled < 8 * 1024, f"the server read {stream.pulled} of {len(body)} bytes"


@pytest.mark.covers(
    "aurelius_atlas_server.uploads.read_upload",
    "aurelius_atlas_server.uploads._declared_length",
    rules=["SRV-12"],
)
async def test__an_oversized_declared_length_is_refused_without_reading_the_body(
    app: FastAPI, client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A body that declares itself past the bound is refused before a single byte of it is read."""
    monkeypatch.setitem(
        app.dependency_overrides,
        read_settings,
        lambda: app.state.settings.model_copy(update={"upload_max_bytes": 1024}),
    )
    body = multipart_body("data", "big.zip", b"0" * 64)
    stream = CountedStream(chunked(body))
    request = client.build_request(
        "POST",
        f"{ADMIN}/import",
        content=stream,
        headers={
            "content-type": f"multipart/form-data; boundary={BOUNDARY}",
            "content-length": str(10 * 1024 * 1024),
        },
    )

    refused = await client.send(request)

    assert refused.status_code == 413
    assert refused.json()["errorCode"] == "AURELIUS-413-00-001"
    assert stream.pulled == 0
