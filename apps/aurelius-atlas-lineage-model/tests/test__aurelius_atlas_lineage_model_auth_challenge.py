"""LM-18 and LM-19: the gated bearer challenge names the configured resource metadata."""

from __future__ import annotations

from collections.abc import Callable
from uuid import UUID

import httpx2 as httpx
import pytest
from aurelius_atlas_auth import KeycloakAuth
from aurelius_atlas_data2model_client.client import Data2ModelClient
from aurelius_atlas_lineage_model.app import create_app
from aurelius_atlas_lineage_model.discovery import METADATA_PATH
from aurelius_atlas_lineage_model.settings import LineageModelSettings
from aurelius_atlas_server_client.client import AtlasClient
from fake_upstream import FakeUpstream
from fastapi import FastAPI, HTTPException
from pydantic import HttpUrl

E_IN = UUID("00000000-0000-4000-8000-000000000001")
API = "https://lineage-model.example.com/lineage-model"
DEDICATED = "https://dashboard.example.com/"
FALLBACK = (
    'Bearer resource_metadata="https://lineage-model.example.com/.well-known/oauth-protected-resource/lineage-model"'
)
DEDICATED_CHALLENGE = 'Bearer resource_metadata="https://dashboard.example.com/.well-known/oauth-protected-resource"'


def _configured(settings: LineageModelSettings, resources: list[str]) -> LineageModelSettings:
    """Settings with the fake issuer, upstreams, and the given public resource URLs."""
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
    """An in-process client, with the same host as the application fixture."""
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://lineage-model")


def _bearer(token: str) -> dict[str, str]:
    return {"authorization": f"Bearer {token}"}


@pytest.mark.covers("aurelius_atlas_lineage_model.app.create_app", rules=["LM-18"])
async def test__missing_and_failed_tokens_both_name_the_resource_metadata(
    settings: LineageModelSettings,
    auth: KeycloakAuth,
    upstream: FakeUpstream,
    token: Callable[..., str],
) -> None:
    """Both HTTPBearer's missing credential and KeycloakAuth's failed verification carry LM-18."""
    app = _app(_configured(settings, [API]), auth, upstream)
    async with _client(app) as client:
        missing = await client.get("/", params={"guid": str(E_IN)})
        forged = token(audience="other", azp="other")
        invalid = await client.get("/", params={"guid": str(E_IN)}, headers=_bearer(forged))

    assert missing.status_code == invalid.status_code == 401
    assert missing.headers["www-authenticate"] == FALLBACK
    assert invalid.headers["www-authenticate"] == FALLBACK
    assert "scope" not in missing.headers["www-authenticate"]
    assert "scope" not in invalid.headers["www-authenticate"]


@pytest.mark.covers("aurelius_atlas_lineage_model.app.create_app", rules=["LM-18", "LM-19"])
async def test__the_host_selects_the_same_resource_as_the_metadata_route(
    settings: LineageModelSettings,
    auth: KeycloakAuth,
    upstream: FakeUpstream,
    token: Callable[..., str],
) -> None:
    """The challenge and anonymous document use the same Host selection and fallback."""
    app = _app(_configured(settings, [API, DEDICATED]), auth, upstream)
    forged = token(audience="other", azp="other")
    async with _client(app) as client:
        matching = await client.get(
            "/",
            params={"guid": str(E_IN)},
            headers={**_bearer(forged), "host": "DASHBOARD.example.com:21002"},
        )
        fallback = await client.get(
            "/",
            params={"guid": str(E_IN)},
            headers={**_bearer(forged), "host": "unknown.example.org"},
        )
        metadata = await client.get(METADATA_PATH, headers={"host": "dashboard.example.com:21002"})

    assert matching.status_code == fallback.status_code == 401
    assert matching.headers["www-authenticate"] == DEDICATED_CHALLENGE
    assert fallback.headers["www-authenticate"] == FALLBACK
    assert metadata.json()["resource"] == DEDICATED


@pytest.mark.covers("aurelius_atlas_lineage_model.app.create_app", rules=["LM-18", "LM-19"])
async def test__an_empty_configuration_preserves_each_original_challenge(
    settings: LineageModelSettings,
    auth: KeycloakAuth,
    upstream: FakeUpstream,
    token: Callable[..., str],
) -> None:
    """No resource preserves the bare Bearer and the invalid-token headers exactly (LM-19)."""
    app = _app(_configured(settings, []), auth, upstream)
    async with _client(app) as client:
        missing = await client.get("/", params={"guid": str(E_IN)})
        forged = token(audience="other", azp="other")
        invalid = await client.get("/", params={"guid": str(E_IN)}, headers=_bearer(forged))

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


@pytest.mark.covers("aurelius_atlas_lineage_model.app.create_app", rules=["LM-18"])
async def test__a_non_gated_route_keeps_its_own_401(
    settings: LineageModelSettings, auth: KeycloakAuth, upstream: FakeUpstream
) -> None:
    """A route outside the lineage gate keeps its original 401 and challenge (LM-18)."""
    app = _app(_configured(settings, [API]), auth, upstream)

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


@pytest.mark.covers("aurelius_atlas_lineage_model.app.create_app", rules=["LM-18"])
async def test__a_gated_401_preserves_unrelated_exception_headers(
    settings: LineageModelSettings,
    auth: KeycloakAuth,
    upstream: FakeUpstream,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The handler changes only WWW-Authenticate, not the exception's other response headers."""

    def fail_verification(token: str) -> dict:
        _ = token
        raise HTTPException(status_code=401, detail="invalid", headers={"X-Request-Id": "request-1"})

    monkeypatch.setattr(auth, "verify", fail_verification)
    app = _app(_configured(settings, [API]), auth, upstream)
    async with _client(app) as client:
        response = await client.get("/", params={"guid": str(E_IN)}, headers=_bearer("token"))

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == FALLBACK
    assert response.headers["x-request-id"] == "request-1"
    assert response.json() == {"detail": "invalid"}


@pytest.mark.covers("aurelius_atlas_lineage_model.app.create_app", rules=["LM-18"])
async def test__an_issuer_outage_stays_503_without_the_new_challenge(
    settings: LineageModelSettings,
    auth: KeycloakAuth,
    upstream: FakeUpstream,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The issuer-outage response is delegated unchanged, with no resource_metadata challenge."""

    def fail_verification(token: str) -> dict:
        _ = token
        raise HTTPException(status_code=503, detail="Authentication service unavailable")

    monkeypatch.setattr(auth, "verify", fail_verification)
    app = _app(_configured(settings, [API]), auth, upstream)
    async with _client(app) as client:
        response = await client.get("/", params={"guid": str(E_IN)}, headers=_bearer("token"))

    assert response.status_code == 503
    assert "www-authenticate" not in response.headers
    assert response.json() == {"detail": "Authentication service unavailable"}


@pytest.mark.covers("aurelius_atlas_lineage_model.app.create_app", rules=["LM-18"])
@pytest.mark.parametrize(
    ("upstream_status", "expected_status", "message"),
    [
        (400, 400, "the lineage service rejected the request"),
        (500, 502, "the lineage service failed"),
    ],
)
async def test__upstream_failures_keep_their_status_without_the_challenge(
    settings: LineageModelSettings,
    auth: KeycloakAuth,
    upstream: FakeUpstream,
    token: Callable[..., str],
    upstream_status: int,
    expected_status: int,
    message: str,
) -> None:
    """Configured discovery does not alter upstream 400 or 502 answers (LM-18)."""
    upstream.handler = lambda _request: httpx.Response(upstream_status)
    app = _app(_configured(settings, [API]), auth, upstream)
    async with _client(app) as client:
        response = await client.get("/", params={"guid": str(E_IN)}, headers=_bearer(token()))

    assert response.status_code == expected_status
    assert response.json()["errorMessage"] == message
    assert "www-authenticate" not in response.headers


@pytest.mark.covers("aurelius_atlas_lineage_model.app.create_app", rules=["LM-18"])
async def test__an_empty_lineage_answer_stays_204_without_the_challenge(
    settings: LineageModelSettings,
    auth: KeycloakAuth,
    upstream: FakeUpstream,
    token: Callable[..., str],
) -> None:
    """The empty-graph 204 stays unchanged when discovery is configured (LM-18)."""
    upstream.handler = lambda _request: httpx.Response(404)
    app = _app(_configured(settings, [API]), auth, upstream)
    async with _client(app) as client:
        response = await client.get("/", params={"guid": str(E_IN)}, headers=_bearer(token()))

    assert response.status_code == 204
    assert response.content == b""
    assert "www-authenticate" not in response.headers
