"""Unit tests for the app's settings (VE-05, DD-197)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from aurelius_atlas_validate_entity.settings import (
    DEFAULT_BREAKER_FAIL_MAX,
    DEFAULT_BREAKER_RESET_TIMEOUT_SECONDS,
    DEFAULT_MINT_URL,
    DEFAULT_PORT,
    DEFAULT_RULES_CACHE_SECONDS,
    RESOURCE_URLS_ERROR,
    ValidateEntitySettings,
)
from pydantic import HttpUrl, ValidationError


@pytest.fixture
def environment(monkeypatch: pytest.MonkeyPatch) -> pytest.MonkeyPatch:
    """The required settings as environment variables."""
    monkeypatch.setenv("AURELIUS_ATLAS_VALIDATE_ENTITY_AUTH_SERVER_URL", "http://keycloak.localhost:8080")
    return monkeypatch


@pytest.mark.covers("aurelius_atlas_validate_entity.settings.ValidateEntitySettings.tls", rules=["VE-05"])
def test__the_settings_are_read_from_prefixed_variables(environment: pytest.MonkeyPatch) -> None:
    """Prefixed variables set the settings; the port defaults to 21003 (VE-05)."""
    environment.setenv("PORT", "8000")

    settings = ValidateEntitySettings()  # pyright: ignore[reportCallIssue] - read from the environment

    assert settings.port == DEFAULT_PORT == 21003
    assert str(settings.auth_server_url) == "http://keycloak.localhost:8080/"
    assert settings.auth_realm == "master"
    assert settings.auth_audience == "aurelius-atlas-validate-entity"
    assert settings.otel_client_id == "otel-validate-entity"
    assert settings.otel_endpoint == "https://localhost:4319"
    # The ingest secret's value never appears in the repr (DD-196).
    environment.setenv("AURELIUS_ATLAS_VALIDATE_ENTITY_OTEL_CLIENT_SECRET", "s3cr3t")
    assert "s3cr3t" not in repr(ValidateEntitySettings())  # pyright: ignore[reportCallIssue]


@pytest.mark.covers("aurelius_atlas_validate_entity.settings.ValidateEntitySettings.tls", rules=["VE-05"])
def test__the_catalogue_leg_settings_default_to_the_dev_cluster(environment: pytest.MonkeyPatch) -> None:
    """The 12.7 leg's settings carry dev defaults; the secret stays unset until a deployment sets it (VE-05)."""
    settings = ValidateEntitySettings()  # pyright: ignore[reportCallIssue] - read from the environment

    assert str(settings.server_base_url) == "https://localhost:21000/"
    assert str(settings.token_url) == DEFAULT_MINT_URL
    assert settings.server_client_id == "aurelius-atlas-validate-entity"
    assert settings.server_client_secret is None  # the join absent: VEV-06 answers 502, never a start-up failure
    assert settings.rules_cache_seconds == DEFAULT_RULES_CACHE_SECONDS == 60.0
    assert settings.breaker_fail_max == DEFAULT_BREAKER_FAIL_MAX == 5
    assert settings.breaker_reset_timeout == DEFAULT_BREAKER_RESET_TIMEOUT_SECONDS == 60.0

    environment.setenv("AURELIUS_ATLAS_VALIDATE_ENTITY_SERVER_CLIENT_SECRET", "s3cr3t")
    environment.setenv("AURELIUS_ATLAS_VALIDATE_ENTITY_RULES_CACHE_SECONDS", "0")
    with_secret = ValidateEntitySettings()  # pyright: ignore[reportCallIssue]
    assert with_secret.server_client_secret is not None
    assert with_secret.server_client_secret.get_secret_value() == "s3cr3t"
    assert "s3cr3t" not in repr(with_secret)  # the catalogue secret never appears in the repr either
    assert with_secret.rules_cache_seconds == 0.0  # 0 is legal: the cache off (VEV-05)


@pytest.mark.covers("aurelius_atlas_validate_entity.settings.ValidateEntitySettings.tls", rules=["VE-05"])
def test__the_cache_window_and_the_breaker_are_bounded(environment: pytest.MonkeyPatch) -> None:
    """A negative window, a zero failure bound or a zero reset is a settings error, not a weird runtime."""
    environment.setenv("AURELIUS_ATLAS_VALIDATE_ENTITY_RULES_CACHE_SECONDS", "-1")
    with pytest.raises(ValidationError, match="rules_cache_seconds"):
        ValidateEntitySettings()  # pyright: ignore[reportCallIssue]
    environment.setenv("AURELIUS_ATLAS_VALIDATE_ENTITY_RULES_CACHE_SECONDS", "60")
    environment.setenv("AURELIUS_ATLAS_VALIDATE_ENTITY_BREAKER_FAIL_MAX", "0")
    with pytest.raises(ValidationError, match="breaker_fail_max"):
        ValidateEntitySettings()  # pyright: ignore[reportCallIssue]


@pytest.mark.covers("aurelius_atlas_validate_entity.settings.ValidateEntitySettings.tls", rules=["VE-05"])
def test__a_missing_required_setting_names_itself(environment: pytest.MonkeyPatch) -> None:
    """Without the issuer there is no app: the settings name the missing variable."""
    environment.delenv("AURELIUS_ATLAS_VALIDATE_ENTITY_AUTH_SERVER_URL")
    with pytest.raises(ValidationError, match="auth_server_url"):
        ValidateEntitySettings()  # pyright: ignore[reportCallIssue]


@pytest.mark.covers("aurelius_atlas_validate_entity.settings.ValidateEntitySettings.tls", rules=["VE-05"])
def test__tls_is_configured_by_a_pair(environment: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """One half of the certificate pair is a settings error; the pair yields the tuple."""
    certificate, key = tmp_path / "c.pem", tmp_path / "k.pem"
    certificate.write_text("c\n")
    key.write_text("k\n")
    environment.setenv("AURELIUS_ATLAS_VALIDATE_ENTITY_TLS_CERT_FILE", str(certificate))
    with pytest.raises(ValidationError, match="TLS_CERT_FILE"):
        ValidateEntitySettings()  # pyright: ignore[reportCallIssue]
    environment.setenv("AURELIUS_ATLAS_VALIDATE_ENTITY_TLS_KEY_FILE", str(key))
    assert ValidateEntitySettings().tls == (certificate, key)  # pyright: ignore[reportCallIssue]


@pytest.mark.covers("aurelius_atlas_validate_entity.settings.ValidateEntitySettings.tls", rules=["VE-05"])
def test__no_tls_means_plain_http(environment: pytest.MonkeyPatch) -> None:
    """With no certificate configured, tls is None."""
    _ = environment  # The issuer URL it sets: the required setting.
    assert ValidateEntitySettings().tls is None  # pyright: ignore[reportCallIssue]


@pytest.mark.covers("aurelius_atlas_validate_entity.settings.ValidateEntitySettings.resources", rules=["VE-09"])
def test__resource_urls_default_to_empty_and_preserve_the_fallback_order(
    environment: pytest.MonkeyPatch,
) -> None:
    """The default and an explicit empty list disable discovery; a valid list keeps its order (VE-09)."""
    assert ValidateEntitySettings().resources == ()  # pyright: ignore[reportCallIssue] - read from the environment
    environment.setenv("AURELIUS_ATLAS_VALIDATE_ENTITY_RESOURCE_URLS", "[]")
    assert ValidateEntitySettings().resources == ()  # pyright: ignore[reportCallIssue]

    environment.setenv(
        "AURELIUS_ATLAS_VALIDATE_ENTITY_RESOURCE_URLS",
        '["https://validate.example.com/validate-entity", "https://localhost:21003/"]',
    )
    settings = ValidateEntitySettings()  # pyright: ignore[reportCallIssue]
    assert settings.resources == (
        "https://validate.example.com/validate-entity",
        "https://localhost:21003/",
    )


@pytest.mark.covers("aurelius_atlas_validate_entity.settings.ValidateEntitySettings.resources", rules=["VE-09"])
@pytest.mark.parametrize(
    ("resource_url", "canonical"),
    [
        ("https://validate.example.com/validate-entity/", "https://validate.example.com/validate-entity"),
        ("https://validate.example.com/validate-entity////", "https://validate.example.com/validate-entity"),
        ("https://validate.example.com", "https://validate.example.com/"),
        ("https://validate.example.com/", "https://validate.example.com/"),
        ("https://validate.example.com//", "https://validate.example.com/"),
        ("https://validate.example.com///", "https://validate.example.com/"),
    ],
)
def test__resource_urls_canonicalize_only_trailing_path_slashes(
    environment: pytest.MonkeyPatch, resource_url: str, canonical: str
) -> None:
    """Trailing path slashes are removed once, while a root resource keeps one slash (VE-09)."""
    environment.setenv("AURELIUS_ATLAS_VALIDATE_ENTITY_RESOURCE_URLS", f'["{resource_url}"]')
    assert ValidateEntitySettings().resources == (canonical,)  # pyright: ignore[reportCallIssue]


@pytest.mark.covers("aurelius_atlas_validate_entity.settings.ValidateEntitySettings.resources", rules=["VE-09"])
@pytest.mark.parametrize(
    "resource_urls",
    [
        '["http://validate.example.com/validate-entity"]',
        '["ftp://validate.example.com/validate-entity"]',
        '["https://user@validate.example.com/validate-entity"]',
        '["https://:secret@validate.example.com/validate-entity"]',
        '["https://user:secret@validate.example.com/validate-entity"]',
        '["https://validate.example.com/validate-entity?version=1"]',
        '["https://validate.example.com/validate-entity?"]',
        '["https://validate.example.com/validate-entity#fragment"]',
        '["https://validate.example.com/validate-entity#"]',
        '["https://EXAMPLE.com/validate-entity", "https://example.com/other"]',
        '["https://Example.COM:443/a", "https://example.com:443/b"]',
        '["https:///validate-entity"]',
        '["https:///a"]',
        '["https://"]',
        '["https://:443/a"]',
        '["https://host:/a"]',
        '["https://host:bad/a"]',
        '["https://host\\\\evil/a"]',
    ],
)
def test__resource_urls_reject_invalid_values(environment: pytest.MonkeyPatch, resource_urls: str) -> None:
    """Invalid schemes, authorities, userinfo, queries, fragments and duplicates name the setting (VE-09)."""
    environment.setenv("AURELIUS_ATLAS_VALIDATE_ENTITY_RESOURCE_URLS", resource_urls)
    with pytest.raises(ValidationError, match=re.escape(RESOURCE_URLS_ERROR)):
        ValidateEntitySettings()  # pyright: ignore[reportCallIssue]


@pytest.mark.covers("aurelius_atlas_validate_entity.settings.ValidateEntitySettings.resources", rules=["VE-09"])
@pytest.mark.parametrize(
    ("resource_url", "canonical"),
    [
        ("https://Example.COM:443/validate-entity/", "https://Example.COM:443/validate-entity"),
        ("https://Example.COM:443/a/../b/", "https://Example.COM:443/a/../b"),
        ("https://validate.example.com/a/../b/", "https://validate.example.com/a/../b"),
        ("https://host/a//b/", "https://host/a//b"),
        ("https://Example.COM:443/", "https://Example.COM:443/"),
    ],
)
def test__resource_urls_preserve_the_configured_authority_and_internal_path(
    environment: pytest.MonkeyPatch, resource_url: str, canonical: str
) -> None:
    """Configured authority spelling, host case, default port, and internal path segments are kept (VE-09)."""
    environment.setenv("AURELIUS_ATLAS_VALIDATE_ENTITY_RESOURCE_URLS", f'["{resource_url}"]')
    assert ValidateEntitySettings().resources == (canonical,)  # pyright: ignore[reportCallIssue]


@pytest.mark.covers("aurelius_atlas_validate_entity.settings.ValidateEntitySettings.resources", rules=["VE-09"])
def test__resource_urls_canonicalize_existing_http_url_inputs(environment: pytest.MonkeyPatch) -> None:
    """An already-parsed HttpUrl input is canonicalized too, not left with a trailing slash (VE-09)."""
    _ = environment
    settings = ValidateEntitySettings(  # pyright: ignore[reportCallIssue]
        resource_urls=[HttpUrl("https://host/validate-entity/"), HttpUrl("https://other.example.com/a/")]
    )
    assert settings.resources == ("https://host/validate-entity", "https://other.example.com/a")


@pytest.mark.covers("aurelius_atlas_validate_entity.settings.ValidateEntitySettings.issuer", rules=["VE-10"])
def test__the_issuer_is_the_realm_the_verifier_accepts(environment: pytest.MonkeyPatch) -> None:
    """The one authorization server is the issuer root joined with the configured realm (VE-10)."""
    environment.setenv("AURELIUS_ATLAS_VALIDATE_ENTITY_AUTH_SERVER_URL", "https://keycloak.test/")
    environment.setenv("AURELIUS_ATLAS_VALIDATE_ENTITY_AUTH_REALM", "aurelius-atlas")

    assert ValidateEntitySettings().issuer == "https://keycloak.test/realms/aurelius-atlas"  # pyright: ignore[reportCallIssue]
