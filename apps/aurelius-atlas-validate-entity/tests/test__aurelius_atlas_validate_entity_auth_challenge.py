"""VE-08 and VE-09: the bearer challenge names only the configured resource metadata."""

from __future__ import annotations

from collections.abc import Callable

import httpx2 as httpx
import pytest
from aurelius_atlas_auth import KeycloakAuth
from aurelius_atlas_server_client.client import AtlasClient
from aurelius_atlas_validate_entity.app import create_app
from aurelius_atlas_validate_entity.discovery import METADATA_PATH
from aurelius_atlas_validate_entity.settings import ValidateEntitySettings
from fake_catalogue import FakeCatalogue, rule_entity, search_result
from fastapi import FastAPI, HTTPException
from pydantic import HttpUrl

API = "https://validate.example.com/validate-entity"
DEDICATED = "https://dashboard.example.com/"
FALLBACK = (
    'Bearer resource_metadata="https://validate.example.com/.well-known/oauth-protected-resource/validate-entity"'
)
DEDICATED_CHALLENGE = 'Bearer resource_metadata="https://dashboard.example.com/.well-known/oauth-protected-resource"'
DRAFT = {"guid": "e-in", "typeName": "m4i_dataset", "attributes": {"name": "Sales Orders"}}
NAME_RULE = rule_entity(
    "rule-dataset-name",
    "Dataset has a name",
    {
        "name": "Dataset has a name",
        "qualifiedName": "m4i_dataset--name",
        "active": True,
        "dqcheckkind": "ATTRIBUTE_PRESENT",
        "dqattribute": "name",
    },
)


def _configured(settings: ValidateEntitySettings, resources: list[str]) -> ValidateEntitySettings:
    """Settings with the given public resource URLs."""
    return settings.model_copy(update={"resource_urls": [HttpUrl(url) for url in resources]})


def _client(app: FastAPI) -> httpx.AsyncClient:
    """An in-process client, with the same host as the application fixture."""
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://validate-entity")


def _bearer(token: str) -> dict[str, str]:
    return {"authorization": f"Bearer {token}"}


def _app(
    settings: ValidateEntitySettings,
    auth: KeycloakAuth,
    catalogue: FakeCatalogue,
    resources: list[str],
) -> FastAPI:
    """Build the app with its fake catalogue and the configured public resources."""
    atlas = AtlasClient(
        httpx.AsyncClient(base_url="http://catalogue.test", transport=catalogue.transport()),
        "app-identity",
    )
    return create_app(_configured(settings, resources), auth=auth, atlas=atlas)


@pytest.mark.covers("aurelius_atlas_validate_entity.app.create_app", rules=["VE-08"])
async def test__missing_and_failed_tokens_both_name_the_resource_metadata(
    settings: ValidateEntitySettings,
    auth: KeycloakAuth,
    catalogue: FakeCatalogue,
    token: Callable[..., str],
) -> None:
    """Both missing credentials and failed verification carry VE-08's challenge, with no scope."""
    app = _app(settings, auth, catalogue, [API])
    async with _client(app) as client:
        missing = await client.post("/", json=DRAFT)
        forged = token(audience="other", azp="other")
        invalid = await client.post("/", json=DRAFT, headers=_bearer(forged))

    assert missing.status_code == invalid.status_code == 401
    assert missing.headers["www-authenticate"] == FALLBACK
    assert invalid.headers["www-authenticate"] == FALLBACK
    assert "scope" not in missing.headers["www-authenticate"]
    assert "scope" not in invalid.headers["www-authenticate"]


@pytest.mark.covers("aurelius_atlas_validate_entity.app.create_app", rules=["VE-08", "VE-09"])
async def test__the_host_selects_the_same_resource_as_the_metadata_route(
    settings: ValidateEntitySettings,
    auth: KeycloakAuth,
    catalogue: FakeCatalogue,
    token: Callable[..., str],
) -> None:
    """The challenge and anonymous document use the same configured Host selection and fallback."""
    app = _app(settings, auth, catalogue, [API, DEDICATED])
    forged = token(audience="other", azp="other")
    async with _client(app) as client:
        matching = await client.post(
            "/",
            json=DRAFT,
            headers={**_bearer(forged), "host": "DASHBOARD.example.com:21003"},
        )
        fallback = await client.post("/", json=DRAFT, headers={**_bearer(forged), "host": "unknown.example.org"})
        metadata = await client.get(METADATA_PATH, headers={"host": "dashboard.example.com:21003"})

    assert matching.status_code == fallback.status_code == 401
    assert matching.headers["www-authenticate"] == DEDICATED_CHALLENGE
    assert fallback.headers["www-authenticate"] == FALLBACK
    assert metadata.json()["resource"] == DEDICATED


@pytest.mark.covers("aurelius_atlas_validate_entity.app.create_app", rules=["VE-08", "VE-09"])
async def test__an_empty_configuration_preserves_each_original_challenge(
    settings: ValidateEntitySettings,
    auth: KeycloakAuth,
    catalogue: FakeCatalogue,
    token: Callable[..., str],
) -> None:
    """No resource means no synthesized challenge: missing stays bare Bearer, failed verification stays absent."""
    app = _app(settings, auth, catalogue, [])
    async with _client(app) as client:
        missing = await client.post("/", json=DRAFT)
        forged = token(audience="other", azp="other")
        invalid = await client.post("/", json=DRAFT, headers=_bearer(forged))

    assert missing.status_code == invalid.status_code == 401
    assert missing.json() == {"detail": "Not authenticated"}
    assert dict(missing.headers) == {
        "www-authenticate": "Bearer",
        "content-length": str(len(missing.content)),
        "content-type": "application/json",
    }
    assert invalid.json() == {"detail": "Invalid token audience"}
    assert dict(invalid.headers) == {
        "content-length": str(len(invalid.content)),
        "content-type": "application/json",
    }


@pytest.mark.covers("aurelius_atlas_validate_entity.app.create_app", rules=["VE-08"])
async def test__a_non_gated_route_keeps_its_own_401(
    settings: ValidateEntitySettings, auth: KeycloakAuth, catalogue: FakeCatalogue
) -> None:
    """A route outside the validation gate keeps its original 401 and unrelated headers."""
    app = _app(settings, auth, catalogue, [API])

    @app.get("/not-gated")
    def not_gated() -> None:
        raise HTTPException(
            status_code=401,
            detail="not gated",
            headers={"WWW-Authenticate": "Bearer other", "X-Request-Id": "request-2"},
        )

    async with _client(app) as client:
        response = await client.get("/not-gated")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer other"
    assert response.headers["x-request-id"] == "request-2"
    assert response.json() == {"detail": "not gated"}


@pytest.mark.covers("aurelius_atlas_validate_entity.app.create_app", rules=["VE-08"])
async def test__a_gated_401_preserves_unrelated_exception_headers(
    settings: ValidateEntitySettings,
    auth: KeycloakAuth,
    catalogue: FakeCatalogue,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The handler changes only WWW-Authenticate, not the exception's other response headers."""

    def fail_verification(token: str) -> dict:
        _ = token
        raise HTTPException(status_code=401, detail="invalid", headers={"X-Request-Id": "request-1"})

    monkeypatch.setattr(auth, "verify", fail_verification)
    app = _app(settings, auth, catalogue, [API])
    async with _client(app) as client:
        response = await client.post("/", json=DRAFT, headers=_bearer("token"))

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == FALLBACK
    assert response.headers["x-request-id"] == "request-1"
    assert response.json() == {"detail": "invalid"}


@pytest.mark.covers("aurelius_atlas_validate_entity.app.create_app", rules=["VE-08"])
async def test__an_issuer_outage_stays_503_without_the_new_challenge(
    settings: ValidateEntitySettings,
    auth: KeycloakAuth,
    catalogue: FakeCatalogue,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The issuer-outage response is delegated unchanged, with no resource_metadata challenge."""

    def fail_verification(token: str) -> dict:
        _ = token
        raise HTTPException(status_code=503, detail="Authentication service unavailable")

    monkeypatch.setattr(auth, "verify", fail_verification)
    app = _app(settings, auth, catalogue, [API])
    async with _client(app) as client:
        response = await client.post("/", json=DRAFT, headers=_bearer("token"))

    assert response.status_code == 503
    assert "www-authenticate" not in response.headers
    assert response.json() == {"detail": "Authentication service unavailable"}


@pytest.mark.covers("aurelius_atlas_validate_entity.app.create_app", rules=["VE-08"])
async def test__configured_resources_leave_draft_catalogue_and_verdict_answers_unchanged(
    settings: ValidateEntitySettings,
    auth: KeycloakAuth,
    catalogue: FakeCatalogue,
    token: Callable[..., str],
) -> None:
    """Configured discovery does not alter the 400, 502, or successful 200 contracts (VE-08)."""
    app = _app(settings, auth, catalogue, [API])
    catalogue.handler = lambda _request: FakeCatalogue.json(500, {"errorMessage": "store down"})
    async with _client(app) as client:
        invalid_draft = await client.post("/", json={}, headers=_bearer(token()))
        catalogue_failure = await client.post("/", json=DRAFT, headers=_bearer(token()))
        catalogue.handler = lambda _request: FakeCatalogue.json(200, search_result([NAME_RULE], "-1"))
        verdict = await client.post("/", json=DRAFT, headers=_bearer(token()))

    assert invalid_draft.status_code == 400
    assert "www-authenticate" not in invalid_draft.headers
    assert catalogue_failure.status_code == 502
    assert "www-authenticate" not in catalogue_failure.headers
    assert verdict.status_code == 200
    assert "www-authenticate" not in verdict.headers


@pytest.mark.covers("aurelius_atlas_validate_entity.app.create_app", rules=["VE-08", "VET-02"])
async def test__configured_resources_leave_tenant_verdict_behavior_unchanged(
    settings: ValidateEntitySettings,
    auth: KeycloakAuth,
    catalogue: FakeCatalogue,
    token: Callable[..., str],
) -> None:
    """A tenant caller still reads with its own token and receives the usual verdict (VE-08, VET-02)."""
    app = _app(settings, auth, catalogue, [API])
    catalogue.handler = lambda _request: FakeCatalogue.json(200, search_result([NAME_RULE], "-1"))
    caller = token(organization={"demo": {"groups": ["/atlas-read"]}})
    async with _client(app) as client:
        response = await client.post("/", json=DRAFT, headers=_bearer(caller))

    assert response.status_code == 200
    assert response.json()["verdicts"][0]["ruleGuid"] == "rule-dataset-name"
    assert "www-authenticate" not in response.headers
    (search,) = catalogue.searches()
    assert search.headers["authorization"] == f"Bearer {caller}"
