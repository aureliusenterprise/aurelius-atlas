"""LM-16, LM-17, LM-19, LM-20: the anonymous root metadata route and its mounting."""

from __future__ import annotations

import httpx2 as httpx
import pytest
from aurelius_atlas_auth import KeycloakAuth
from aurelius_atlas_data2model_client.client import Data2ModelClient
from aurelius_atlas_lineage_model.app import create_app
from aurelius_atlas_lineage_model.discovery import METADATA_PATH, RESOURCE_NAME
from aurelius_atlas_lineage_model.routes.discovery import build_discovery_router
from aurelius_atlas_lineage_model.settings import LineageModelSettings
from aurelius_atlas_server_client.client import AtlasClient
from fake_upstream import FakeUpstream
from fastapi import FastAPI
from fastapi.routing import APIRoute
from pydantic import HttpUrl

API = "https://lineage-model.example.com/lineage-model"
DEDICATED = "https://dashboard.example.com/lineage-model"
ISSUER = "http://issuer.test/realms/master"


def _document(resource: str) -> dict[str, object]:
    """The exact LM-16 document the route answers for a resource."""
    return {
        "resource": resource,
        "authorization_servers": [ISSUER],
        "scopes_supported": ["openid", "organization"],
        "bearer_methods_supported": ["header"],
        "resource_name": RESOURCE_NAME,
    }


def _configured(settings: LineageModelSettings, resources: list[str]) -> LineageModelSettings:
    """Settings with the fake issuer and upstreams and the given public resource URLs."""
    return settings.model_copy(update={"resource_urls": [HttpUrl(url) for url in resources]})


def _app(settings: LineageModelSettings, auth: KeycloakAuth, upstream: FakeUpstream) -> FastAPI:
    """The application with its recording upstream clients, as in the shared fixtures."""
    return create_app(
        settings,
        auth=auth,
        atlas=AtlasClient(
            httpx.AsyncClient(base_url="http://atlas.test", transport=upstream.transport()), "test-token"
        ),
        d2m=Data2ModelClient(
            httpx.AsyncClient(base_url="http://data2model.test", transport=upstream.transport()), "test-token"
        ),
    )


def _client(app: FastAPI) -> httpx.AsyncClient:
    """An in-process client, without a token, as the discovery caller has none."""
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://lineage-model")


@pytest.mark.covers("aurelius_atlas_lineage_model.routes.discovery.build_discovery_router", rules=["LM-16"])
def test__the_discovery_router_registers_only_the_anonymous_well_known_get(
    settings: LineageModelSettings,
) -> None:
    """One exact GET at the well-known path, no gate, and out of the OpenAPI document (LM-16)."""
    (route,) = [
        item for item in build_discovery_router(_configured(settings, [API])).routes if isinstance(item, APIRoute)
    ]

    assert route.path == METADATA_PATH
    assert sorted(route.methods or ()) == ["GET"]
    assert not route.dependant.dependencies  # anonymous: outside the lineage bearer gate
    assert route.include_in_schema is False


@pytest.mark.covers("aurelius_atlas_lineage_model.routes.discovery.build_discovery_router", rules=["LM-16", "LM-20"])
async def test__the_metadata_route_answers_anonymously_with_the_document_and_issuer(
    settings: LineageModelSettings,
    auth: KeycloakAuth,
    upstream: FakeUpstream,
) -> None:
    """No bearer token: 200 application/json with the exact document and configured issuer (LM-16, LM-20)."""
    app = _app(_configured(settings, [API]), auth, upstream)
    async with _client(app) as client:
        response = await client.get(METADATA_PATH)

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.json() == _document(API)


@pytest.mark.covers("aurelius_atlas_lineage_model.routes.discovery.build_discovery_router", rules=["LM-17"])
async def test__the_request_host_selects_the_resource_and_otherwise_the_first_is_the_fallback(
    settings: LineageModelSettings,
    auth: KeycloakAuth,
    upstream: FakeUpstream,
) -> None:
    """A matching Host (case and port ignored) selects its URL; an unknown Host gets the first (LM-17)."""
    app = _app(_configured(settings, [API, DEDICATED]), auth, upstream)
    async with _client(app) as client:
        matching = await client.get(METADATA_PATH, headers={"host": "DASHBOARD.example.com:21002"})
        api = await client.get(METADATA_PATH, headers={"host": "lineage-model.example.com"})
        fallback = await client.get(METADATA_PATH, headers={"host": "unknown.example.org"})

    assert matching.json() == _document(DEDICATED)
    assert api.json() == _document(API)
    assert fallback.json() == _document(API)


@pytest.mark.covers("aurelius_atlas_lineage_model.routes.discovery.build_discovery_router", rules=["LM-19"])
async def test__an_empty_resource_list_answers_404(
    settings: LineageModelSettings,
    auth: KeycloakAuth,
    upstream: FakeUpstream,
) -> None:
    """Discovery stays off with no configured public URL (LM-19)."""
    app = _app(_configured(settings, []), auth, upstream)
    async with _client(app) as client:
        response = await client.get(METADATA_PATH)

    assert response.status_code == 404
    assert response.content == b""


@pytest.mark.covers(
    "aurelius_atlas_lineage_model.app.create_app",
    "aurelius_atlas_lineage_model.routes.discovery.build_discovery_router",
    rules=["LM-16"],
)
async def test__the_mounted_metadata_route_is_absent_from_the_development_openapi(
    settings: LineageModelSettings,
    auth: KeycloakAuth,
    upstream: FakeUpstream,
) -> None:
    """The app mounts the route, but the development OpenAPI document does not list it (LM-16)."""
    development = _configured(settings, [API]).model_copy(update={"environment": "development"})
    documented = _app(development, auth, upstream)

    async with _client(documented) as client:
        assert (await client.get(METADATA_PATH)).status_code == 200
    assert METADATA_PATH not in documented.openapi()["paths"]
