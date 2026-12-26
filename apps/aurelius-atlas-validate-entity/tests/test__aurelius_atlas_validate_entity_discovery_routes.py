"""The anonymous validate-entity discovery route (VE-06, VE-07, VE-09, VE-10)."""

from __future__ import annotations

import httpx2 as httpx
import pytest
from aurelius_atlas_auth import KeycloakAuth
from aurelius_atlas_server_client.client import AtlasClient
from aurelius_atlas_validate_entity.app import create_app
from aurelius_atlas_validate_entity.discovery import METADATA_PATH
from aurelius_atlas_validate_entity.routes.discovery import build_discovery_router
from aurelius_atlas_validate_entity.settings import ValidateEntitySettings
from fake_catalogue import FakeCatalogue
from fastapi import FastAPI
from pydantic import HttpUrl

API = "https://validate.example.com/validate-entity"
DEDICATED = "https://dashboard.example.com/validate-entity"
ISSUER = "http://issuer.test/realms/master"


def _settings(settings: ValidateEntitySettings, *resources: str, development: bool = False) -> ValidateEntitySettings:
    """Settings with canonical public resources and, when asked, the development OpenAPI surface."""
    return settings.model_copy(
        update={
            "resource_urls": [HttpUrl(resource) for resource in resources],
            "environment": "development" if development else "production",
        }
    )


def _app(
    settings: ValidateEntitySettings,
    auth: KeycloakAuth,
    catalogue: FakeCatalogue,
) -> FastAPI:
    """Build the real composition root with the test's fake verifier and catalogue."""
    atlas = AtlasClient(
        httpx.AsyncClient(base_url="http://catalogue.test", transport=catalogue.transport()), "app-identity"
    )
    return create_app(settings, auth=auth, atlas=atlas)


async def _get(app: FastAPI, host: str) -> httpx.Response:
    """GET the metadata route without a token, with the requested Host."""
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="https://validate.example.com") as client:
        return await client.get(METADATA_PATH, headers={"Host": host})


@pytest.mark.covers("aurelius_atlas_validate_entity.routes.discovery.build_discovery_router", rules=["VE-06", "VE-10"])
async def test__the_anonymous_route_returns_the_exact_document_without_an_issuer_call(
    settings: ValidateEntitySettings,
) -> None:
    """No token and no issuer request are needed; the document has exactly the VE-06 fields and issuer (VE-10)."""
    app = FastAPI()
    app.include_router(build_discovery_router(_settings(settings, API)))

    response = await _get(app, "validate.example.com")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    assert response.json() == {
        "resource": API,
        "authorization_servers": [ISSUER],
        "scopes_supported": ["openid", "organization"],
        "bearer_methods_supported": ["header"],
        "resource_name": "Aurelius Atlas validate-entity API",
    }


@pytest.mark.covers("aurelius_atlas_validate_entity.routes.discovery.build_discovery_router", rules=["VE-07"])
@pytest.mark.parametrize(
    ("host", "resource"),
    [
        ("dashboard.example.com", DEDICATED),
        ("DASHBOARD.example.com:21003", DEDICATED),
        ("unknown.example.org", API),
        ("?", API),
        ("#", API),
        ("?#", API),
        ("dashboard.example.com?", API),
        ("dashboard.example.com#", API),
        ("dashboard.example.com?#", API),
    ],
)
async def test__the_request_host_selects_only_a_configured_resource(
    settings: ValidateEntitySettings, host: str, resource: str
) -> None:
    """A matching Host selects its configured URL; an unknown Host gets the first fallback (VE-07)."""
    app = FastAPI()
    app.include_router(build_discovery_router(_settings(settings, API, DEDICATED)))

    response = await _get(app, host)

    assert response.status_code == 200
    assert response.json()["resource"] == resource


@pytest.mark.covers("aurelius_atlas_validate_entity.routes.discovery.build_discovery_router", rules=["VE-09"])
async def test__an_empty_resource_list_answers_404(settings: ValidateEntitySettings) -> None:
    """An empty configuration disables the metadata route (VE-09)."""
    app = FastAPI()
    app.include_router(build_discovery_router(_settings(settings)))

    response = await _get(app, "validate.example.com")

    assert response.status_code == 404


@pytest.mark.covers("aurelius_atlas_validate_entity.app.create_app", rules=["VE-06"])
@pytest.mark.covers("aurelius_atlas_validate_entity.routes.discovery.build_discovery_router", rules=["VE-06"])
async def test__the_composed_development_openapi_excludes_the_anonymous_route(
    settings: ValidateEntitySettings,
    auth: KeycloakAuth,
    catalogue: FakeCatalogue,
) -> None:
    """The real app mounts the route outside its auth router but keeps it out of OpenAPI (VE-06)."""
    app = _app(_settings(settings, API, development=True), auth, catalogue)

    response = await _get(app, "validate.example.com")

    assert response.status_code == 200
    assert METADATA_PATH not in app.openapi()["paths"]
