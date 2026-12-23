"""AUT-11 to AUT-15: the REST API's anonymous RFC 9728 metadata routes."""

from collections.abc import AsyncIterator

import httpx2 as httpx
import pytest
from aurelius_atlas_server import ServerSettings, create_app
from aurelius_atlas_server.authentication import is_open
from aurelius_atlas_server.discovery import METADATA_PATH
from aurelius_atlas_server.published_api import document
from aurelius_atlas_store_es.testing.fake import FakeClient
from fastapi import FastAPI

API = "https://atlas.example.com/api"
DEDICATED = "https://dashboard.example.com/api"
ROOT = "/atlas2"
APP = "aurelius_atlas_server.app"
AUTH = "aurelius_atlas_server.authentication"
PUBLISHED = "aurelius_atlas_server.published_api"
PATH_FORM = f"{METADATA_PATH}/api"


def _settings(settings: ServerSettings, **update: object) -> ServerSettings:
    """Settings with configured public resources, without changing the test environment."""
    return ServerSettings.model_validate({**settings.model_dump(), **update})


@pytest.fixture
async def discovering(
    settings: ServerSettings, fake_es: FakeClient
) -> AsyncIterator[tuple[FastAPI, httpx.AsyncClient]]:
    """The started server with two public API hosts and an anonymous client."""
    _ = fake_es
    app = create_app(_settings(settings, resource_urls=[API, DEDICATED]))
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="https://atlas.example.com") as client:
            yield app, client


@pytest.mark.covers(f"{APP}.create_app", f"{AUTH}.AuthenticationMiddleware.dispatch", rules=["AUT-11", "AUT-15"])
async def test__the_root_metadata_route_answers_anonymous_json(discovering: tuple[FastAPI, httpx.AsyncClient]) -> None:
    """The root route selects the configured resource by Host and names the configured issuer."""
    app, client = discovering
    answer = await client.get(METADATA_PATH)

    assert answer.status_code == 200
    assert answer.headers["content-type"] == "application/json"
    assert answer.json() == {
        "resource": API,
        "authorization_servers": [app.state.settings.issuer],
        "scopes_supported": ["openid"],
        "bearer_methods_supported": ["header"],
        "resource_name": "Aurelius Atlas REST API",
    }


@pytest.mark.covers(f"{APP}.create_app", rules=["AUT-12"])
async def test__the_root_metadata_route_uses_the_other_configured_host(
    discovering: tuple[FastAPI, httpx.AsyncClient],
) -> None:
    """The configured Host selects its resource; an unknown Host uses the first, never a built URL."""
    _, client = discovering
    dedicated = await client.get(METADATA_PATH, headers={"Host": "dashboard.example.com"})
    unknown = await client.get(METADATA_PATH, headers={"Host": "unknown.example.org"})

    assert dedicated.json()["resource"] == DEDICATED
    assert unknown.json()["resource"] == API


@pytest.mark.covers(f"{APP}.create_app", rules=["AUT-11", "AUT-12"])
async def test__the_exact_path_form_answers_only_its_configured_host_and_path(
    discovering: tuple[FastAPI, httpx.AsyncClient],
) -> None:
    """A path-form request answers only for the exact configured host and derived path."""
    _, client = discovering
    found = await client.get(PATH_FORM)
    wrong_host = await client.get(PATH_FORM, headers={"Host": "unknown.example.org"})
    wrong_path = await client.get(f"{METADATA_PATH}/other", headers={"Host": "atlas.example.com"})

    dedicated = await client.get(PATH_FORM, headers={"Host": "dashboard.example.com"})
    wrong_method = await client.post(PATH_FORM, headers={"X-Requested-With": "XMLHttpRequest"})

    assert found.status_code == 200
    assert found.json()["resource"] == API
    assert dedicated.json()["resource"] == DEDICATED
    assert wrong_host.status_code == 404
    assert wrong_path.status_code == 404
    assert wrong_method.status_code == 401


@pytest.mark.covers(f"{APP}.create_app", rules=["AUT-14"])
async def test__the_root_metadata_route_is_404_without_configured_resources(
    settings: ServerSettings, fake_es: FakeClient
) -> None:
    """An empty resource list disables discovery rather than inventing a resource from Host."""
    _ = fake_es
    app = create_app(settings)
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="https://atlas.example.com") as client:
            answer = await client.get(METADATA_PATH)

    assert answer.status_code == 404


@pytest.mark.covers(f"{AUTH}.AuthenticationMiddleware.dispatch", rules=["AUT-11"])
async def test__other_well_known_paths_do_not_bypass_the_user_check(
    discovering: tuple[FastAPI, httpx.AsyncClient],
) -> None:
    """There is no blanket well-known bypass: an unrelated path still requires a user."""
    _, client = discovering
    answer = await client.get("/.well-known/other")

    assert answer.status_code == 302
    assert answer.headers["location"] == "/login.jsp"


@pytest.mark.covers(f"{APP}.create_app", rules=["AUT-11", "AUT-15"])
async def test__the_metadata_scopes_follow_tenancy(settings: ServerSettings, fake_es: FakeClient) -> None:
    """Tenancy adds the organization scope to the document without adding a network call."""
    _ = fake_es
    app = create_app(_settings(settings, resource_urls=[API], tenancy_enabled=True))
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="https://atlas.example.com") as client:
            answer = await client.get(METADATA_PATH)

    assert answer.json()["scopes_supported"] == ["openid", "organization"]
    assert answer.json()["authorization_servers"] == [app.state.settings.issuer]


@pytest.mark.covers(f"{APP}.create_app", f"{AUTH}.AuthenticationMiddleware.dispatch", rules=["AUT-11", "AUT-12"])
async def test__the_metadata_routes_follow_root_path_without_weakening_matching(
    settings: ServerSettings, fake_es: FakeClient
) -> None:
    """The proxy prefix is removed before the exact path-form comparison."""
    _ = fake_es
    app = create_app(_settings(settings, resource_urls=[API], root_path=ROOT))
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app, root_path=ROOT)
        async with httpx.AsyncClient(transport=transport, base_url="https://atlas.example.com") as client:
            root = await client.get(f"{ROOT}{METADATA_PATH}")
            found = await client.get(f"{ROOT}{PATH_FORM}")
            wrong = await client.get(f"{ROOT}{METADATA_PATH}/other")

    assert root.status_code == 200
    assert found.status_code == 200
    assert found.json()["resource"] == API
    assert wrong.status_code == 404


@pytest.mark.covers(
    f"{APP}.create_app",
    PUBLISHED + ".document",
    rules=["AUT-11", "OAS-01", "OAS-02", "OAS-03", "OAS-04"],
)
async def test__the_metadata_routes_are_outside_the_development_and_published_openapi(
    discovering: tuple[FastAPI, httpx.AsyncClient],
) -> None:
    """The directly mounted routes stay out of both OpenAPI documents and the REST routers."""
    app, _ = discovering
    served = app.openapi()
    published = document()

    assert METADATA_PATH not in served["paths"]
    assert PATH_FORM not in served["paths"]
    assert METADATA_PATH not in published["paths"]
    assert PATH_FORM not in published["paths"]
    metadata_routes = [
        route for route in app.router.routes if getattr(route, "path", None) in {METADATA_PATH, PATH_FORM}
    ]
    assert metadata_routes
    assert all(not getattr(route, "include_in_schema", True) for route in metadata_routes)
    assert is_open(METADATA_PATH)
    assert not is_open(f"{METADATA_PATH}/other")
    assert not is_open("/.well-known/other")
