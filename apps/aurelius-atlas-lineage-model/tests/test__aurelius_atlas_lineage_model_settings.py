"""Unit tests for the app's settings (LM-10, LM-19, LM-20, DD-197)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from aurelius_atlas_lineage_model.settings import DEFAULT_PORT, RESOURCE_URLS_ERROR, LineageModelSettings
from pydantic import ValidationError


@pytest.fixture
def environment(monkeypatch: pytest.MonkeyPatch) -> pytest.MonkeyPatch:
    """The required settings as environment variables."""
    monkeypatch.setenv("AURELIUS_ATLAS_LINEAGE_MODEL_AUTH_SERVER_URL", "http://keycloak.localhost:8080")
    monkeypatch.setenv("AURELIUS_ATLAS_LINEAGE_MODEL_ATLAS_BASE_URL", "https://localhost:21000")
    monkeypatch.setenv("AURELIUS_ATLAS_LINEAGE_MODEL_DATA2MODEL_URL", "https://localhost:21001")
    return monkeypatch


@pytest.mark.covers("aurelius_atlas_lineage_model.settings.LineageModelSettings.tls", rules=["LM-10"])
def test__the_settings_are_read_from_prefixed_variables(environment: pytest.MonkeyPatch) -> None:
    """Prefixed variables set the settings; the port defaults to 21002; the upstreams are settings."""
    environment.setenv("PORT", "8000")

    settings = LineageModelSettings()  # pyright: ignore[reportCallIssue] - read from the environment

    assert settings.port == DEFAULT_PORT == 21002
    assert str(settings.auth_server_url) == "http://keycloak.localhost:8080/"
    assert str(settings.atlas_base_url) == "https://localhost:21000/"
    assert str(settings.data2model_url) == "https://localhost:21001/"
    assert settings.auth_realm == "master"
    assert settings.auth_audience == "aurelius-atlas-lineage-model"
    assert settings.auth_extra_audiences == []  # unset: only the app's own client (DD-385)
    assert settings.otel_client_id == "otel-lineage-model"
    assert settings.otel_endpoint == "https://localhost:4319"
    # The browser client joins as a JSON list (DD-385, AUT-10).
    environment.setenv("AURELIUS_ATLAS_LINEAGE_MODEL_AUTH_EXTRA_AUDIENCES", '["aurelius"]')
    assert LineageModelSettings().auth_extra_audiences == ["aurelius"]  # pyright: ignore[reportCallIssue]
    # The ingest secret's value never appears in the repr (DD-196).
    environment.setenv("AURELIUS_ATLAS_LINEAGE_MODEL_OTEL_CLIENT_SECRET", "s3cr3t")
    assert "s3cr3t" not in repr(LineageModelSettings())  # pyright: ignore[reportCallIssue]


@pytest.mark.covers("aurelius_atlas_lineage_model.settings.LineageModelSettings.tls", rules=["LM-10"])
@pytest.mark.parametrize(
    "name",
    [
        "AURELIUS_ATLAS_LINEAGE_MODEL_AUTH_SERVER_URL",
        "AURELIUS_ATLAS_LINEAGE_MODEL_ATLAS_BASE_URL",
        "AURELIUS_ATLAS_LINEAGE_MODEL_DATA2MODEL_URL",
    ],
)
def test__a_missing_required_setting_names_itself(environment: pytest.MonkeyPatch, name: str) -> None:
    """Without the issuer or an upstream there is no app: the settings name the missing variable."""
    environment.delenv(name)
    field = name.removeprefix("AURELIUS_ATLAS_LINEAGE_MODEL_").lower()
    with pytest.raises(ValidationError, match=field):
        LineageModelSettings()  # pyright: ignore[reportCallIssue]


@pytest.mark.covers("aurelius_atlas_lineage_model.settings.LineageModelSettings.tls", rules=["LM-10"])
def test__tls_is_configured_by_a_pair(environment: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """One half of the certificate pair is a settings error; the pair yields the tuple."""
    certificate, key = tmp_path / "c.pem", tmp_path / "k.pem"
    certificate.write_text("c\n")
    key.write_text("k\n")
    environment.setenv("AURELIUS_ATLAS_LINEAGE_MODEL_TLS_CERT_FILE", str(certificate))
    with pytest.raises(ValidationError, match="TLS_CERT_FILE"):
        LineageModelSettings()  # pyright: ignore[reportCallIssue]
    environment.setenv("AURELIUS_ATLAS_LINEAGE_MODEL_TLS_KEY_FILE", str(key))
    assert LineageModelSettings().tls == (certificate, key)  # pyright: ignore[reportCallIssue]


@pytest.mark.covers("aurelius_atlas_lineage_model.settings.LineageModelSettings.tls", rules=["LM-10"])
def test__no_tls_means_plain_http(environment: pytest.MonkeyPatch) -> None:
    """With no certificate configured, tls is None."""
    _ = environment  # The issuer and upstream URLs it sets: the required settings.
    assert LineageModelSettings().tls is None  # pyright: ignore[reportCallIssue]


@pytest.mark.covers("aurelius_atlas_lineage_model.settings.LineageModelSettings.tls", rules=["LM-15"])
def test__the_breaker_settings_have_the_auth_shape(environment: pytest.MonkeyPatch) -> None:
    """The upstream breakers default to the auth library's issuer-breaker shape (LM-15, AUX-02)."""
    _ = environment  # The issuer and upstream URLs it sets: the required settings.
    settings = LineageModelSettings()  # pyright: ignore[reportCallIssue]
    assert settings.breaker_fail_max == 5  # the same fail_max as AuthConfig
    assert settings.breaker_reset_timeout == 60.0  # the same reset_timeout as AuthConfig

    environment.setenv("AURELIUS_ATLAS_LINEAGE_MODEL_BREAKER_FAIL_MAX", "2")
    environment.setenv("AURELIUS_ATLAS_LINEAGE_MODEL_BREAKER_RESET_TIMEOUT", "1")
    tuned = LineageModelSettings()  # pyright: ignore[reportCallIssue]
    assert (tuned.breaker_fail_max, tuned.breaker_reset_timeout) == (2, 1.0)

    environment.setenv("AURELIUS_ATLAS_LINEAGE_MODEL_BREAKER_FAIL_MAX", "0")
    with pytest.raises(ValidationError, match="breaker_fail_max"):
        LineageModelSettings()  # pyright: ignore[reportCallIssue]


@pytest.mark.covers("aurelius_atlas_lineage_model.settings.LineageModelSettings.resources", rules=["LM-19"])
def test__resource_urls_default_to_empty_and_preserve_the_fallback_order(
    environment: pytest.MonkeyPatch,
) -> None:
    """The default and an explicit empty list disable discovery; a valid list keeps its order (LM-19)."""
    assert LineageModelSettings().resources == ()  # pyright: ignore[reportCallIssue] - read from the environment
    environment.setenv("AURELIUS_ATLAS_LINEAGE_MODEL_RESOURCE_URLS", "[]")
    assert LineageModelSettings().resources == ()  # pyright: ignore[reportCallIssue] - read from the environment

    environment.setenv(
        "AURELIUS_ATLAS_LINEAGE_MODEL_RESOURCE_URLS",
        '["https://lineage-model.example.com/lineage-model", "https://localhost:21002/"]',
    )
    settings = LineageModelSettings()  # pyright: ignore[reportCallIssue] - read from the environment
    assert settings.resources == ("https://lineage-model.example.com/lineage-model", "https://localhost:21002/")
    assert settings.resources[0] == "https://lineage-model.example.com/lineage-model"
    assert settings.resources[1] == "https://localhost:21002/"


@pytest.mark.covers("aurelius_atlas_lineage_model.settings.LineageModelSettings.resources", rules=["LM-19"])
@pytest.mark.parametrize(
    "resource_urls",
    [
        '["http://lineage-model.example.com/lineage-model"]',
        '["ftp://lineage-model.example.com/lineage-model"]',
        '["file:///tmp/lineage-model"]',
        '["ws://lineage-model.example.com/lineage-model"]',
        '["https://user@lineage-model.example.com/lineage-model"]',
        '["https://user:secret@lineage-model.example.com/lineage-model"]',
        '["https://lineage-model.example.com/lineage-model?version=1"]',
        '["https://lineage-model.example.com/lineage-model#fragment"]',
        '["https://EXAMPLE.com/lineage-model", "https://example.com/other"]',
    ],
)
def test__resource_urls_reject_invalid_values(environment: pytest.MonkeyPatch, resource_urls: str) -> None:
    """Invalid schemes, userinfo, queries, fragments and duplicate hosts name the setting (LM-19)."""
    environment.setenv("AURELIUS_ATLAS_LINEAGE_MODEL_RESOURCE_URLS", resource_urls)
    with pytest.raises(ValidationError, match=re.escape(RESOURCE_URLS_ERROR)):
        LineageModelSettings()  # pyright: ignore[reportCallIssue] - read from the environment


@pytest.mark.covers("aurelius_atlas_lineage_model.settings.LineageModelSettings.issuer", rules=["LM-20"])
def test__the_issuer_is_the_realm_the_verifier_accepts(environment: pytest.MonkeyPatch) -> None:
    """The one authorization server is the issuer root joined with the realm (LM-20)."""
    environment.setenv("AURELIUS_ATLAS_LINEAGE_MODEL_AUTH_SERVER_URL", "https://keycloak.test/")
    environment.setenv("AURELIUS_ATLAS_LINEAGE_MODEL_AUTH_REALM", "aurelius-atlas")

    assert LineageModelSettings().issuer == "https://keycloak.test/realms/aurelius-atlas"  # pyright: ignore[reportCallIssue]
