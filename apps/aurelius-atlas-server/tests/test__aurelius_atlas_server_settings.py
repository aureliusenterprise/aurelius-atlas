import re
from pathlib import Path

import pytest
from aurelius_atlas_core.model_loader import BUILTIN_MODELS_DIR
from aurelius_atlas_server.settings import DEFAULT_PORT, RESOURCE_URLS_ERROR, ServerSettings
from pydantic import ValidationError


@pytest.fixture
def environment(monkeypatch: pytest.MonkeyPatch, ca_file: Path, tls_pair: tuple[Path, Path]) -> pytest.MonkeyPatch:
    """The required settings as environment variables."""
    certificate, key = tls_pair
    monkeypatch.setenv("AURELIUS_ATLAS_SERVER_ELASTICSEARCH_HOSTS", '["https://es:9200"]')
    monkeypatch.setenv("AURELIUS_ATLAS_SERVER_ELASTICSEARCH_PASSWORD", "secret")
    monkeypatch.setenv("AURELIUS_ATLAS_SERVER_ELASTICSEARCH_CA_CERTS", str(ca_file))
    monkeypatch.setenv("AURELIUS_ATLAS_SERVER_TLS_CERT_FILE", str(certificate))
    monkeypatch.setenv("AURELIUS_ATLAS_SERVER_TLS_KEY_FILE", str(key))
    monkeypatch.setenv("AURELIUS_ATLAS_SERVER_AUTH_SERVER_URL", "https://keycloak.test")
    monkeypatch.setenv("AURELIUS_ATLAS_SERVER_AUTH_CLIENT_SECRET", "client-secret")
    return monkeypatch


@pytest.mark.covers(
    "aurelius_atlas_server.settings.ServerSettings.store_settings", rules=["SRV-01", "SRV-03", "MDL-16"]
)
def test__settings_are_read_from_prefixed_variables(environment: pytest.MonkeyPatch, ca_file: Path) -> None:
    """Prefixed variables set the settings; unprefixed ones of other projects do not; the port defaults to 21000."""
    environment.setenv("PORT", "8000")

    settings = ServerSettings()  # pyright: ignore[reportCallIssue] - read from the environment
    store = settings.store_settings()

    assert settings.port == DEFAULT_PORT == 21000
    assert settings.models_dir == BUILTIN_MODELS_DIR
    assert store.host_urls == ["https://es:9200"]
    assert store.password.get_secret_value() == "secret"
    assert store.ca_certs_path == ca_file
    # The password's value never appears in the repr (SecretStr masks; the
    # quoted form is what a leaked value would look like — the bare token
    # would also match field names like otel_client_secret, DD-196).
    assert "'secret'" not in repr(settings)


@pytest.mark.covers("aurelius_atlas_server.settings.ServerSettings.store_settings", rules=["SRV-01"])
@pytest.mark.parametrize(
    ("name", "value", "problem"),
    [
        ("AURELIUS_ATLAS_SERVER_ELASTICSEARCH_PASSWORD", None, "elasticsearch_password"),
        ("AURELIUS_ATLAS_SERVER_PORT", "70000", "port"),
        ("AURELIUS_ATLAS_SERVER_ELASTICSEARCH_CA_CERTS", "/does/not/exist.pem", "elasticsearch_ca_certs"),
        ("AURELIUS_ATLAS_SERVER_TLS_CERT_FILE", None, "tls_cert_file"),
    ],
)
def test__a_missing_or_invalid_setting_names_itself(
    environment: pytest.MonkeyPatch, name: str, value: str | None, problem: str
) -> None:
    """Start-up stops with an error that names the setting."""
    if value is None:
        environment.delenv(name)
    else:
        environment.setenv(name, value)

    with pytest.raises(ValidationError, match=problem):
        ServerSettings()  # pyright: ignore[reportCallIssue] - read from the environment


@pytest.mark.covers("aurelius_atlas_server.settings.ServerSettings.tls", rules=["SRV-03", "SRV-06"])
def test__tls_material_is_required(environment: pytest.MonkeyPatch, tls_pair: tuple[Path, Path]) -> None:
    """The server serves HTTPS only: certificate and key are required settings (SRV-06, DD-234).

    The pair from the environment fixture is the settings' ``tls``; dropping either names the
    missing setting at start-up — the same failure shape as the store password (SRV-01).
    """
    certificate, key = tls_pair

    assert ServerSettings().tls == (certificate, key)  # pyright: ignore[reportCallIssue]

    environment.delenv("AURELIUS_ATLAS_SERVER_TLS_CERT_FILE")
    with pytest.raises(ValidationError, match="tls_cert_file"):
        ServerSettings()  # pyright: ignore[reportCallIssue]

    environment.setenv("AURELIUS_ATLAS_SERVER_TLS_CERT_FILE", str(certificate))
    environment.delenv("AURELIUS_ATLAS_SERVER_TLS_KEY_FILE")
    with pytest.raises(ValidationError, match="tls_key_file"):
        ServerSettings()  # pyright: ignore[reportCallIssue]


@pytest.mark.covers("aurelius_atlas_server.settings.ServerSettings.is_development", rules=["SRV-01"])
def test__the_environment_defaults_to_production(environment: pytest.MonkeyPatch) -> None:
    """Unset, the server runs in production: no dev-only surfaces. A bad value names itself."""
    settings = ServerSettings()  # pyright: ignore[reportCallIssue] - read from the environment

    assert settings.environment == "production"
    assert settings.is_development is False

    environment.setenv("AURELIUS_ATLAS_SERVER_ENVIRONMENT", "development")
    assert ServerSettings().is_development is True  # pyright: ignore[reportCallIssue]

    environment.setenv("AURELIUS_ATLAS_SERVER_ENVIRONMENT", "staging")
    with pytest.raises(ValidationError, match="environment"):
        ServerSettings()  # pyright: ignore[reportCallIssue]


@pytest.mark.covers("aurelius_atlas_server.uploads.read_upload", rules=["SRV-12"])
def test__the_upload_limit_defaults_to_256_mebibytes_and_is_settable(environment: pytest.MonkeyPatch) -> None:
    """Unset, an upload of at most 256 MiB is read (SRV-12); the prefixed variable sets another limit (DD-708)."""
    assert ServerSettings().upload_max_bytes == 256 * 1024 * 1024  # pyright: ignore[reportCallIssue]

    environment.setenv("AURELIUS_ATLAS_SERVER_UPLOAD_MAX_BYTES", "1048576")
    assert ServerSettings().upload_max_bytes == 1024 * 1024  # pyright: ignore[reportCallIssue]

    environment.setenv("AURELIUS_ATLAS_SERVER_UPLOAD_MAX_BYTES", "0")
    with pytest.raises(ValidationError, match="upload_max_bytes"):
        ServerSettings()  # pyright: ignore[reportCallIssue]


@pytest.mark.covers("aurelius_atlas_server.settings.ServerSettings.events_enabled", rules=["RT-11"])
def test__entity_change_events_are_disabled_without_redis(
    environment: pytest.MonkeyPatch,  # noqa: ARG001 - sets the required settings
) -> None:
    """Without Redis configuration the settings parse and entity change events stay disabled (RT-11)."""
    settings = ServerSettings()  # pyright: ignore[reportCallIssue] - read from the environment

    assert settings.redis_url is None
    assert settings.redis_password is None
    assert settings.redis_ca_file is None
    assert settings.events_heartbeat_seconds == 15
    assert settings.events_queue_size == 100
    assert settings.events_coalesce_ms == 100
    assert settings.events_enabled is False


@pytest.mark.covers("aurelius_atlas_server.settings.ServerSettings.events_enabled", rules=["RT-11"])
def test__redis_and_event_settings_are_read_from_prefixed_variables(
    environment: pytest.MonkeyPatch, ca_file: Path
) -> None:  # ca_file: the fixture's CA file is a valid redis_ca_file
    """The prefixed Redis and event settings configure entity change events (RT-11)."""
    environment.setenv("AURELIUS_ATLAS_SERVER_REDIS_URL", "redis://redis:6379/0")
    environment.setenv("AURELIUS_ATLAS_SERVER_REDIS_PASSWORD", "redis-secret")
    environment.setenv("AURELIUS_ATLAS_SERVER_REDIS_CA_FILE", str(ca_file))
    environment.setenv("AURELIUS_ATLAS_SERVER_EVENTS_HEARTBEAT_SECONDS", "5")
    environment.setenv("AURELIUS_ATLAS_SERVER_EVENTS_QUEUE_SIZE", "25")
    environment.setenv("AURELIUS_ATLAS_SERVER_EVENTS_COALESCE_MS", "0")

    settings = ServerSettings()  # pyright: ignore[reportCallIssue] - read from the environment

    assert settings.redis_url == "redis://redis:6379/0"
    assert settings.redis_password is not None
    assert settings.redis_password.get_secret_value() == "redis-secret"
    assert settings.redis_ca_file == ca_file
    assert settings.events_heartbeat_seconds == 5
    assert settings.events_queue_size == 25
    assert settings.events_coalesce_ms == 0
    assert settings.events_enabled is True
    assert "redis-secret" not in repr(settings)


@pytest.mark.covers("aurelius_atlas_server.settings.ServerSettings.events_enabled", rules=["RT-11"])
def test__an_empty_redis_url_leaves_events_disabled(environment: pytest.MonkeyPatch) -> None:
    """An explicitly empty URL is the standalone stack's disabled-events switch (RT-11)."""
    environment.setenv("AURELIUS_ATLAS_SERVER_REDIS_URL", "")
    settings = ServerSettings()  # pyright: ignore[reportCallIssue]
    assert settings.redis_url == ""
    assert settings.events_enabled is False


@pytest.mark.covers("aurelius_atlas_server.settings.ServerSettings.events_enabled", rules=["RT-11"])
@pytest.mark.parametrize(
    ("name", "value", "problem"),
    [
        ("AURELIUS_ATLAS_SERVER_REDIS_URL", "not-a-redis-url", "redis_url"),
        ("AURELIUS_ATLAS_SERVER_REDIS_URL", "http://redis:6379/0", "redis_url"),
        ("AURELIUS_ATLAS_SERVER_REDIS_URL", "redis://", "redis_url"),
        ("AURELIUS_ATLAS_SERVER_REDIS_URL", "redis://redis:bad/0", "redis_url"),
        ("AURELIUS_ATLAS_SERVER_REDIS_URL", "redis://redis:6379/not-a-db", "redis_url"),
        ("AURELIUS_ATLAS_SERVER_REDIS_URL", "redis://redis:6379/0?db=bad", "redis_url"),
        ("AURELIUS_ATLAS_SERVER_REDIS_CA_FILE", "/does/not/exist.pem", "redis_ca_file"),
        ("AURELIUS_ATLAS_SERVER_EVENTS_HEARTBEAT_SECONDS", "invalid", "events_heartbeat_seconds"),
        ("AURELIUS_ATLAS_SERVER_EVENTS_QUEUE_SIZE", "invalid", "events_queue_size"),
    ],
)
def test__invalid_event_settings_name_themselves(
    environment: pytest.MonkeyPatch, name: str, value: str, problem: str
) -> None:
    """Invalid Redis and event settings stop start-up with an error naming the setting (RT-11)."""
    environment.setenv(name, value)

    with pytest.raises(ValidationError, match=problem):
        ServerSettings()  # pyright: ignore[reportCallIssue] - read from the environment


@pytest.mark.covers("aurelius_atlas_server.settings.ServerSettings.tenancy", rules=["TEN-01", "TPR-07"])
def test__tenancy_is_off_until_set_and_lists_no_tenants(environment: pytest.MonkeyPatch) -> None:
    """Off by default, no tenancy read; on, the claim and operators as set, the tenants left to the index."""
    assert ServerSettings().tenancy() is None  # pyright: ignore[reportCallIssue] - read from the environment
    environment.setenv("AURELIUS_ATLAS_SERVER_TENANCY_ENABLED", "true")
    environment.setenv("AURELIUS_ATLAS_SERVER_AUTH_ORGANIZATION_CLAIM", "org")
    settings = ServerSettings()  # pyright: ignore[reportCallIssue] - read from the environment
    tenancy = settings.tenancy()
    assert tenancy is not None
    assert (tenancy.organization_claim, tenancy.operator_organization, tenancy.operator_role, tenancy.tenants) == (
        "org",
        "operators",
        "atlas-operator",
        frozenset(),
    )
    assert settings.tenancy_refresh_seconds == 30
    environment.setenv("AURELIUS_ATLAS_SERVER_TENANCY_REFRESH_SECONDS", "-1")
    with pytest.raises(ValidationError, match="tenancy_refresh_seconds"):
        ServerSettings()  # pyright: ignore[reportCallIssue] - read from the environment


@pytest.mark.covers("aurelius_atlas_server.settings.ServerSettings.resources", rules=["AUT-14"])
@pytest.mark.parametrize(
    "resource_urls",
    [
        '["http://atlas.example.com/api"]',
        '["https://user:password@atlas.example.com/api"]',
        '["https://atlas.example.com/api?version=1"]',
        '["https://atlas.example.com/api#fragment"]',
        '["https://EXAMPLE.com/api", "https://example.com/other"]',
    ],
)
def test__resource_urls_are_an_https_json_list_without_queries_fragments_or_duplicate_hosts(
    environment: pytest.MonkeyPatch, resource_urls: str
) -> None:
    """The public URLs are HTTPS URLs without userinfo, queries, fragments, or duplicate hosts (AUT-14)."""
    assert ServerSettings().resources == ()  # pyright: ignore[reportCallIssue] - read from the environment

    environment.setenv(
        "AURELIUS_ATLAS_SERVER_RESOURCE_URLS",
        '["https://atlas.example.com/api", "https://dashboard.example.com/"]',
    )
    settings = ServerSettings()  # pyright: ignore[reportCallIssue] - read from the environment
    assert settings.resources == ("https://atlas.example.com/api", "https://dashboard.example.com/")
    assert settings.resources[0] == "https://atlas.example.com/api"

    environment.setenv("AURELIUS_ATLAS_SERVER_RESOURCE_URLS", resource_urls)
    with pytest.raises(ValidationError, match=re.escape(RESOURCE_URLS_ERROR)):
        ServerSettings()  # pyright: ignore[reportCallIssue] - read from the environment


@pytest.mark.covers("aurelius_atlas_server.settings.ServerSettings.issuer", rules=["AUT-15"])
def test__the_issuer_is_the_realm_the_verifier_accepts(environment: pytest.MonkeyPatch) -> None:
    """The one authorization server is the issuer root joined with the realm (AUT-15)."""
    environment.setenv("AURELIUS_ATLAS_SERVER_AUTH_SERVER_URL", "https://keycloak.test/")
    environment.setenv("AURELIUS_ATLAS_SERVER_AUTH_REALM", "aurelius-atlas")

    assert ServerSettings().issuer == "https://keycloak.test/realms/aurelius-atlas"  # pyright: ignore[reportCallIssue]
