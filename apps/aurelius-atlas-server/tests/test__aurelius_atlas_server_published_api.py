"""The REST API the docs site publishes: the OpenAPI document and its endpoint tables (OAS-01 to OAS-04)."""

import json
import re
from pathlib import Path
from typing import Any

import pytest
from aurelius_atlas_server.authentication import is_open
from aurelius_atlas_server.published_api import (
    BEARER,
    ENDPOINTS_FILE,
    METHODS,
    SERVERS,
    SPEC_FILE,
    document,
    endpoints,
    main,
    write,
)
from fastapi import FastAPI

DOCS = Path(__file__).resolve().parents[3] / "docs" / "api-reference" / "apps"
"""Where the docs site keeps the published files."""

ROW = re.compile(r"^\|\s*(?P<method>[A-Z]+)\s*\|\s*`(?P<path>[^`]+)`\s*\|(?P<purpose>.*)\|\s*$")


def _operations(spec: dict[str, Any]) -> set[tuple[str, str]]:
    return {(method.upper(), path) for path, item in spec["paths"].items() for method in item if method in METHODS}


def _rows(markdown: str) -> list[tuple[str, str, str]]:
    """The table rows of the endpoint tables, cells stripped, whatever their alignment."""
    return [
        (found["method"], found["path"], " ".join(found["purpose"].split()))
        for found in (ROW.match(line) for line in markdown.splitlines())
        if found is not None
    ]


@pytest.fixture(scope="module")
def spec() -> dict[str, Any]:
    """The published document, built once for the module."""
    return document()


@pytest.mark.covers("aurelius_atlas_server.published_api.document", rules=["OAS-01"])
def test__the_published_document_names_every_route_the_server_serves(app: FastAPI, spec: dict[str, Any]) -> None:
    """The routes of the published document are the routes of a built server, with the same shapes."""
    served = app.openapi()
    assert _operations(spec) == _operations(served)
    assert spec["components"]["schemas"] == served["components"]["schemas"]
    assert spec["info"]["version"] == "2.4.0"


@pytest.mark.covers("aurelius_atlas_server.published_api.document", rules=["OAS-02"])
def test__the_published_document_says_where_and_how_to_sign_in(spec: dict[str, Any]) -> None:
    """It names the servers and the bearer scheme; only the open paths need no token."""
    assert spec["servers"] == [dict(server) for server in SERVERS]
    assert spec["components"]["securitySchemes"][BEARER]["scheme"] == "bearer"
    assert spec["security"] == [{BEARER: []}]
    unsigned = {path for path, item in spec["paths"].items() for method, op in item.items() if op.get("security") == []}
    assert unsigned == {path for path in spec["paths"] if is_open(path)}
    assert "/api/atlas/admin/liveness" in unsigned
    assert "/api/atlas/v2/entity/guid/{guid}" not in unsigned


@pytest.mark.covers("aurelius_atlas_server.published_api.endpoints", rules=["OAS-03"])
def test__the_endpoint_tables_list_every_operation_once(spec: dict[str, Any]) -> None:
    """One row per operation, under its tag; an open one says it needs no sign-in."""
    markdown = endpoints(spec)
    rows = _rows(markdown)
    assert len(rows) == len(_operations(spec))
    assert {(method, path) for method, path, _ in rows} == _operations(spec)
    purposes = {(method, path): purpose for method, path, purpose in rows}
    assert purposes["GET", "/api/atlas/admin/liveness"].endswith("No sign-in.")
    assert not purposes["GET", "/api/atlas/v2/entity/guid/{guid}"].endswith("No sign-in.")
    assert "### Entity" in markdown
    assert "``" not in markdown


@pytest.mark.covers("aurelius_atlas_server.published_api.endpoints", rules=["OAS-03"])
def test__a_description_keeps_its_first_paragraph_and_escapes_its_pipes() -> None:
    """A wrapped first paragraph joins into one cell; a pipe cannot end the cell early."""
    spec = {
        "paths": {
            "/x": {"get": {"tags": ["T"], "description": "One line\nwrapped a|b.\n\nSecond paragraph."}},
            "/y": {"post": {"summary": "Only a summary", "security": []}},
            "/z": {"put": {"security": []}},
        }
    }
    rows = _rows(endpoints(spec))
    assert rows == [
        ("GET", "/x", "One line wrapped a\\|b."),
        ("POST", "/y", "Only a summary No sign-in."),
        ("PUT", "/z", "No sign-in."),
    ]
    assert "### Other" in endpoints(spec)


@pytest.mark.covers("aurelius_atlas_server.published_api.write", rules=["OAS-04"])
def test__the_committed_files_are_the_routes_as_they_are(spec: dict[str, Any]) -> None:
    """The docs site's copy differs from the routes in neither shape nor table: else run the ``openapi`` target."""
    hint = "stale published REST API: run `npx nx run aurelius-atlas-server:openapi`"
    assert json.loads((DOCS / SPEC_FILE).read_text(encoding="utf-8")) == spec, hint
    assert _rows((DOCS / ENDPOINTS_FILE).read_text(encoding="utf-8")) == _rows(endpoints(spec)), hint


@pytest.mark.covers(
    "aurelius_atlas_server.published_api.write", "aurelius_atlas_server.published_api.main", rules=["OAS-04"]
)
def test__the_command_writes_both_files(tmp_path: Path, spec: dict[str, Any], capsys: pytest.CaptureFixture) -> None:
    """``python -m aurelius_atlas_server.published_api <dir>`` writes the document and the tables there."""
    main([str(tmp_path)])
    assert json.loads((tmp_path / SPEC_FILE).read_text(encoding="utf-8")) == spec
    assert (tmp_path / ENDPOINTS_FILE).read_text(encoding="utf-8") == endpoints(spec)
    assert capsys.readouterr().out.split() == [str(tmp_path / SPEC_FILE), str(tmp_path / ENDPOINTS_FILE)]
    assert write(tmp_path) == (tmp_path / SPEC_FILE, tmp_path / ENDPOINTS_FILE)


@pytest.mark.covers("aurelius_atlas_server.published_api.main", rules=["OAS-04"])
def test__the_command_needs_one_directory() -> None:
    """Without exactly one directory the command stops with its usage."""
    with pytest.raises(SystemExit, match="usage"):
        main([])
