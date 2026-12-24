"""DTM-13, DTM-14, DTM-16, DTM-17: the anonymous root metadata route and its mounting."""

from __future__ import annotations

import httpx2 as httpx
import pytest
from aurelius_atlas_auth import KeycloakAuth
from aurelius_atlas_data2model.app import create_app
from aurelius_atlas_data2model.discovery import METADATA_PATH, RESOURCE_NAME
from aurelius_atlas_data2model.routes.discovery import build_discovery_router
from aurelius_atlas_data2model.settings import Data2ModelSettings
from fastapi import FastAPI
from fastapi.routing import APIRoute
from pydantic import HttpUrl

API = "https://data2model.example.com/api"
DEDICATED = "https://dashboard.example.com/"
ISSUER = "http://issuer.test/realms/master"


def _document(resource: str) -> dict[str, object]:
    """The exact DTM-13 document the route answers for a resource."""
    return {
        "resource": resource,
        "authorization_servers": [ISSUER],
        "scopes_supported": ["openid"],
        "bearer_methods_supported": ["header"],
        "resource_name": RESOURCE_NAME,
    }


def _configured(resources: list[str]) -> Data2ModelSettings:
    """Settings with the fake issuer and the given public resource URLs."""
    return Data2ModelSettings(
        auth_server_url=HttpUrl("http://issuer.test"),
        resource_urls=[HttpUrl(url) for url in resources],
    )


def _client(app: FastAPI) -> httpx.AsyncClient:
    """An in-process client, without a token, as the discovery caller has none."""
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://data2model")


@pytest.mark.covers("aurelius_atlas_data2model.routes.discovery.build_discovery_router", rules=["DTM-13"])
def test__the_discovery_router_registers_only_the_anonymous_well_known_get() -> None:
    """One exact GET at the well-known path, no gate, and out of the OpenAPI document (DTM-13)."""
    (route,) = [item for item in build_discovery_router(_configured([API])).routes if isinstance(item, APIRoute)]

    assert route.path == METADATA_PATH
    assert sorted(route.methods or ()) == ["GET"]
    assert not route.dependant.dependencies  # anonymous: outside the extraction bearer gate
    assert route.include_in_schema is False


@pytest.mark.covers("aurelius_atlas_data2model.routes.discovery.build_discovery_router", rules=["DTM-13", "DTM-17"])
async def test__the_metadata_route_answers_anonymously_with_the_document_and_issuer(
    auth: KeycloakAuth,
) -> None:
    """No bearer token: 200 application/json with the exact document and the configured issuer."""
    app = create_app(_configured([API]), auth=auth)
    async with _client(app) as client:
        response = await client.get(METADATA_PATH)

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.json() == _document(API)
    assert "organization" not in response.json()


@pytest.mark.covers("aurelius_atlas_data2model.routes.discovery.build_discovery_router", rules=["DTM-14"])
async def test__the_request_host_selects_the_resource_and_otherwise_the_first_is_the_fallback(
    auth: KeycloakAuth,
) -> None:
    """A matching Host (case and port ignored) selects its URL; an unknown Host gets the first (DTM-14)."""
    app = create_app(_configured([API, DEDICATED]), auth=auth)
    async with _client(app) as client:
        matching = await client.get(METADATA_PATH, headers={"host": "DASHBOARD.example.com:21001"})
        api = await client.get(METADATA_PATH, headers={"host": "data2model.example.com"})
        fallback = await client.get(METADATA_PATH, headers={"host": "unknown.example.org"})

    assert matching.json() == _document(DEDICATED)
    assert api.json() == _document(API)
    assert fallback.json() == _document(API)


@pytest.mark.covers("aurelius_atlas_data2model.routes.discovery.build_discovery_router", rules=["DTM-16"])
async def test__an_empty_resource_list_answers_404(auth: KeycloakAuth) -> None:
    """Discovery stays off with no configured public URL (DTM-16, DD-1067)."""
    app = create_app(_configured([]), auth=auth)
    async with _client(app) as client:
        response = await client.get(METADATA_PATH)

    assert response.status_code == 404


@pytest.mark.covers(
    "aurelius_atlas_data2model.app.create_app",
    "aurelius_atlas_data2model.routes.discovery.build_discovery_router",
    rules=["DTM-13"],
)
async def test__the_mounted_metadata_route_is_absent_from_the_development_openapi(auth: KeycloakAuth) -> None:
    """The app mounts the route, but the development OpenAPI document does not list it (DTM-13)."""
    development = _configured([API]).model_copy(update={"environment": "development"})
    documented = create_app(development, auth=auth)

    async with _client(documented) as client:
        assert (await client.get(METADATA_PATH)).status_code == 200
    assert METADATA_PATH not in documented.openapi()["paths"]
