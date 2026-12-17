"""The upload of a form, read within the server's size limit (SRV-12, DD-708).

Atlas's Java answers an oversized body in its servlet container, before any Atlas code runs; nothing here
mirrors that layer. Ours refuses the upload itself, so the answer is Atlas's error body rather than the edge's
or the server framework's.
"""

from __future__ import annotations

from collections.abc import Sequence
from contextlib import aclosing
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

import python_multipart as multipart
from fastapi import HTTPException, Request
from python_multipart.exceptions import FormParserError
from python_multipart.multipart import parse_options_header

if TYPE_CHECKING:
    from python_multipart.multipart import MultipartCallbacks

from aurelius_atlas_server.errors import AtlasError, AtlasErrorCode
from aurelius_atlas_server.settings import ServerSettings

CHUNK_SIZE = 64 * 1024
"""Bytes of an upload read at a time."""

MULTIPART = "multipart/form-data"


@dataclass(frozen=True)
class Upload:
    """The file part of a form, with the text parts the caller asked for (DV-119, DV-104)."""

    content: bytes = b""
    """The file's bytes; empty when the form holds no file under the field's name."""

    file_name: str | None = None
    """The file's name as the sender gave it; None when there is no file part."""

    fields: dict[str, str] = field(default_factory=dict)
    """The form's text parts, by field name, for the names the caller named."""


async def read_upload(
    request: Request,
    settings: ServerSettings,
    field: str,
    what: str,
    *,
    text_fields: Sequence[str] = (),
) -> Upload:
    """The form's file of ``field`` and its ``text_fields``; no file or a non-file part is empty (DV-119, DV-104).

    The body is read from the socket in chunks and fed to the multipart parser part at a time, so a refusal
    holds no more than the limit plus one chunk of the upload, and the rest of the body is never read
    (SRV-12). A declared ``Content-Length`` past that bound is refused without reading any of the body at all.

    The bound is the whole request body, not only the file: the framing around one file part -- its boundary
    delimiters and its ``Content-Disposition`` headers -- is far smaller than a chunk, so a body within the
    bound cannot hide a file past the limit.

    The caller must not have read the body any other way: it can be read only once.

    Args:
        request: The request whose form holds the file.
        settings: The server's settings, for the size limit (SVC-02).
        field: The form field that names the file.
        what: What the file is, for the refusal's message: ``"data"``, ``"file"``.
        text_fields: Names of further form fields to return as text.

    Raises:
        AtlasError: ``PAYLOAD_TOO_LARGE`` when the body passes the bound.
        HTTPException: 400 when a multipart body is too malformed to parse.
    """
    limit = settings.upload_max_bytes
    bound = limit + CHUNK_SIZE
    declared = _declared_length(request)
    if declared is not None and declared > bound:
        raise AtlasError(AtlasErrorCode.PAYLOAD_TOO_LARGE, what, limit)
    parts = _Parts(field, text_fields, limit, bound, what)
    await _feed(request, parts)
    return Upload(content=parts.content, file_name=parts.file_name, fields=parts.fields)


def _declared_length(request: Request) -> int | None:
    """The body's declared ``Content-Length``, or None when the sender streamed it without saying."""
    declared = request.headers.get("content-length")
    if declared is None:
        return None
    try:
        return int(declared)
    except ValueError:
        return None


async def _feed(request: Request, parts: _Parts) -> None:
    """Parses the request's body into ``parts``, stopping as soon as ``parts`` refuses it."""
    boundary = _boundary(request)
    if boundary is None:
        return
    parser = multipart.MultipartParser(boundary, parts.callbacks())
    try:
        async with aclosing(request.stream()) as body:
            async for chunk in body:
                parts.read += len(chunk)
                if parts.read > parts.bound:
                    parts.refuse()
                parser.write(chunk)
                if parts.refused:
                    break
    except FormParserError as error:
        raise HTTPException(status_code=400, detail=str(error)) from None
    if parts.refused:
        parts.raise_refusal()


def _boundary(request: Request) -> bytes | None:
    """The multipart boundary of the request's content type; None when the body is no multipart form."""
    content_type = request.headers.get("content-type")
    if content_type is None:
        return None
    main_type, options = parse_options_header(content_type)
    if main_type.decode("ascii", "replace").lower() != MULTIPART:
        return None
    boundary = options.get(b"boundary")
    if boundary is None:
        raise HTTPException(status_code=400, detail="Missing boundary in multipart.")
    return boundary


class _Parts:
    """The multipart callbacks that gather one file and the named text parts, refusing an oversized body."""

    def __init__(self, field: str, text_fields: Sequence[str], limit: int, bound: int, what: str) -> None:
        self._field = field
        self._text_fields = frozenset(text_fields)
        self._limit = limit
        self.bound = bound
        self._what = what
        self.read = 0
        self.content = b""
        self.file_name: str | None = None
        self.fields: dict[str, str] = {}
        self.refused = False
        self._name = ""
        self._is_file = False
        self._chunks: list[bytes] = []
        self._size = 0
        self._text = bytearray()
        self._header_field = b""
        self._header_value = b""
        self._headers: list[tuple[bytes, bytes]] = []

    def callbacks(self) -> MultipartCallbacks:
        """The parser's callbacks, bound to this collector."""
        return {
            "on_part_begin": self._part_begin,
            "on_header_field": self._header_field_written,
            "on_header_value": self._header_value_written,
            "on_header_end": self._header_end,
            "on_headers_finished": self._headers_finished,
            "on_part_data": self._part_data,
            "on_part_end": self._part_end,
        }

    def refuse(self) -> None:
        """Marks the body as past the bound; the reader stops and answers once the parser settles."""
        self.refused = True

    def raise_refusal(self) -> None:
        """Raises the refusal this collector was told of."""
        raise AtlasError(AtlasErrorCode.PAYLOAD_TOO_LARGE, self._what, self._limit)

    def _part_begin(self) -> None:
        self._name = ""
        self._is_file = False
        self._chunks = []
        self._size = 0
        self._text = bytearray()
        self._header_field = b""
        self._header_value = b""
        self._headers = []

    def _header_field_written(self, data: bytes, start: int, end: int) -> None:
        self._header_field += data[start:end]

    def _header_value_written(self, data: bytes, start: int, end: int) -> None:
        self._header_value += data[start:end]

    def _header_end(self) -> None:
        self._headers.append((self._header_field.lower(), self._header_value))
        self._header_field = b""
        self._header_value = b""

    def _headers_finished(self) -> None:
        options = dict(self._headers).get(b"content-disposition", b"")
        _, disposition = parse_options_header(options)
        self._name = _decode(disposition.get(b"name", b""))
        given = disposition.get(b"filename")
        self._is_file = given is not None
        if given is not None and self._name == self._field:
            self.file_name = _decode(given)

    def _part_data(self, data: bytes, start: int, end: int) -> None:
        if self._is_file and self._name == self._field:
            self._size += end - start
            if self._size > self._limit:
                self.refuse()
            self._chunks.append(data[start:end])
        elif not self._is_file and self._name in self._text_fields:
            self._text += data[start:end]

    def _part_end(self) -> None:
        if self._is_file and self._name == self._field:
            self.content = b"".join(self._chunks)
        elif not self._is_file and self._name in self._text_fields:
            self.fields[self._name] = _decode(bytes(self._text))


def _decode(raw: bytes) -> str:
    """The part's text, as UTF-8 when it is, and as the sender's bytes when it is not."""
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("latin-1")
