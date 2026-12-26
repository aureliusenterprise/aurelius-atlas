"""DTM-15 and DTM-16: the bearer challenge names the configured resource metadata."""

from __future__ import annotations

from collections.abc import Callable

import httpx2 as httpx
import pytest
from aurelius_atlas_auth import KeycloakAuth
from aurelius_atlas_data2model.app import create_app
from aurelius_atlas_data2model.discovery import METADATA_PATH
from aurelius_atlas_data2model.settings import Data2ModelSettings
from fastapi import FastAPI, HTTPException
from pydantic import HttpUrl

API = "https://data2model.example.com/api"
DEDICATED = "https://dashboard.example.com/"
FALLBACK = 'Bearer resource_metadata="https://data2model.example.com/.well-known/oauth-protected-resource/api"'
DEDICATED_CHALLENGE = 'Bearer resource_metadata="https://dashboard.example.com/.well-known/oauth-protected-resource"'


def _configured(resources: list[str]) -> Data2ModelSettings:
    """Settings with the fake issuer and the given public resource URLs."""
    return Data2ModelSettings(
        auth_server_url=HttpUrl("http://issuer.test"),
        resource_urls=[HttpUrl(url) for url in resources],
    )


def _client(app: FastAPI) -> httpx.AsyncClient:
    """An in-process client, with the same host as the application fixture."""
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://data2model")


def _bearer(token: str) -> dict[str, str]:
    return {"authorization": f"Bearer {token}"}


@pytest.mark.covers("aurelius_atlas_data2model.app.create_app", rules=["DTM-15"])
async def test__missing_and_failed_tokens_both_name_the_resource_metadata(
    auth: KeycloakAuth, token: Callable[..., str]
) -> None:
    """Both HTTPBearer's missing credential and KeycloakAuth's failed verification carry DTM-15."""
    app = create_app(_configured([API]), auth=auth)
    async with _client(app) as client:
        missing = await client.post("/extract", json={})
        forged = token(audience="other", azp="other")
        invalid = await client.post("/extract", json={}, headers=_bearer(forged))

    assert missing.status_code == invalid.status_code == 401
    assert missing.headers["www-authenticate"] == FALLBACK
    assert invalid.headers["www-authenticate"] == FALLBACK
    assert "scope" not in missing.headers["www-authenticate"]
    assert "scope" not in invalid.headers["www-authenticate"]


@pytest.mark.covers("aurelius_atlas_data2model.app.create_app", rules=["DTM-15", "DTM-16"])
async def test__the_host_selects_the_same_resource_as_the_metadata_route(
    auth: KeycloakAuth, token: Callable[..., str]
) -> None:
    """The challenge and the anonymous document use the same configured Host selection and fallback (DTM-14/15)."""
    app = create_app(_configured([API, DEDICATED]), auth=auth)
    forged = token(audience="other", azp="other")
    async with _client(app) as client:
        matching = await client.post(
            "/extract",
            json={},
            headers={**_bearer(forged), "host": "DASHBOARD.example.com:21001"},
        )
        fallback = await client.post("/extract", json={}, headers={**_bearer(forged), "host": "unknown.example.org"})
        metadata = await client.get(METADATA_PATH, headers={"host": "dashboard.example.com:21001"})

    assert matching.status_code == fallback.status_code == 401
    assert matching.headers["www-authenticate"] == DEDICATED_CHALLENGE
    assert fallback.headers["www-authenticate"] == FALLBACK
    assert metadata.json()["resource"] == DEDICATED


@pytest.mark.covers("aurelius_atlas_data2model.app.create_app", rules=["DTM-15", "DTM-16"])
async def test__an_empty_configuration_preserves_each_original_challenge(
    auth: KeycloakAuth, token: Callable[..., str]
) -> None:
    """No resource means no synthesized challenge: missing stays bare Bearer, failed verification stays absent."""
    app = create_app(_configured([]), auth=auth)
    async with _client(app) as client:
        missing = await client.post("/extract", json={})
        forged = token(audience="other", azp="other")
        invalid = await client.post("/extract", json={}, headers=_bearer(forged))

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


@pytest.mark.covers("aurelius_atlas_data2model.app.create_app", rules=["DTM-15"])
async def test__a_non_gated_route_keeps_its_own_401(auth: KeycloakAuth) -> None:
    """A route outside the extraction gate keeps its original 401 and challenge (DTM-15)."""
    app = create_app(_configured([API]), auth=auth)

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


@pytest.mark.covers("aurelius_atlas_data2model.app.create_app", rules=["DTM-15"])
async def test__a_gated_401_preserves_unrelated_exception_headers(
    auth: KeycloakAuth, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The handler changes only WWW-Authenticate, not the exception's other response headers."""

    def fail_verification(token: str) -> dict:
        _ = token
        raise HTTPException(status_code=401, detail="invalid", headers={"X-Request-Id": "request-1"})

    monkeypatch.setattr(auth, "verify", fail_verification)
    app = create_app(_configured([API]), auth=auth)
    async with _client(app) as client:
        response = await client.post("/extract", json={}, headers=_bearer("token"))

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == FALLBACK
    assert response.headers["x-request-id"] == "request-1"
    assert response.json() == {"detail": "invalid"}


@pytest.mark.covers("aurelius_atlas_data2model.app.create_app", rules=["DTM-15"])
async def test__an_issuer_outage_stays_503_without_the_new_challenge(
    auth: KeycloakAuth, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The issuer-outage response is delegated unchanged, with no resource_metadata challenge."""

    def fail_verification(token: str) -> dict:
        _ = token
        raise HTTPException(status_code=503, detail="Authentication service unavailable")

    monkeypatch.setattr(auth, "verify", fail_verification)
    app = create_app(_configured([API]), auth=auth)
    async with _client(app) as client:
        response = await client.post("/extract", json={}, headers=_bearer("token"))

    assert response.status_code == 503
    assert "www-authenticate" not in response.headers
    assert response.json() == {"detail": "Authentication service unavailable"}
