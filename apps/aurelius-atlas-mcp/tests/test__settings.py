"""MCP-16: the settings arrive as ``AURELIUS_ATLAS_MCP_``-prefixed environment variables."""

from typing import Any

import pytest
from aurelius_atlas_auth import AuthConfig, KeycloakAuth
from aurelius_atlas_mcp import __main__
from aurelius_atlas_mcp.globals import (  # imports the package, so the module path resolves
    LIVENESS_PATH,
    PROTECTED_RESOURCE_METADATA_PATH,
)
from aurelius_atlas_mcp.settings import (
    DEFAULT_ALIAS_ROLE,
    DEFAULT_PORT,
    DEFAULT_SERVER_URL,
    DEFAULT_VALIDATE_ENTITY_URL,
    DEFAULT_WRITE_ROLE,
    DEFAULT_WRITE_ROLE_CLIENT,
    RESOURCE_URL_FRAGMENT_ERROR,
    RESOURCE_URL_HTTPS_ERROR,
    TLS_PAIR_ERROR,
    McpSettings,
)
from pydantic import HttpUrl


def _settings(**overrides: Any) -> McpSettings:  # noqa: ANN401 - the settings' own values
    """The settings with the fake issuer and any overrides (the env stays clean per conftest)."""
    values: dict[str, Any] = {"auth_server_url": "http://issuer.test", "resource_url": "https://mcp.test/"}
    values.update(overrides)
    return McpSettings(**values)


@pytest.mark.covers(
    "aurelius_atlas_mcp.settings.McpSettings._resource_is_an_https_identifier", rules=["MCP-16", "MCP-42"]
)
def test__settings_read_the_prefixed_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every setting is an environment variable under the app's own prefix, and only that prefix."""
    monkeypatch.setenv("AURELIUS_ATLAS_MCP_PORT", "23000")
    monkeypatch.setenv("AURELIUS_ATLAS_MCP_LOG_LEVEL", "debug")
    monkeypatch.setenv("AURELIUS_ATLAS_MCP_AUTH_SERVER_URL", "http://issuer.test")
    monkeypatch.setenv("AURELIUS_ATLAS_MCP_RESOURCE_URL", "https://mcp.test/")
    monkeypatch.setenv("AURELIUS_ATLAS_MCP_SERVER_BASE_URL", "http://catalogue.test")
    monkeypatch.setenv("AURELIUS_ATLAS_MCP_UNSHADOWED_KEY", "ignored")  # extra=ignore: other keys pass by
    # A value without the prefix must not set the setting (root AGENTS.md's shadowing rule).
    monkeypatch.setenv("PORT", "1")
    settings = McpSettings()  # pyright: ignore[reportCallIssue] - read from the environment
    assert settings.port == 23000
    assert settings.log_level == "debug"
    assert str(settings.server_base_url) == "http://catalogue.test/"
    assert isinstance(settings.resource_url, HttpUrl)
    assert str(settings.resource_url) == "https://mcp.test/"


@pytest.mark.covers(
    "aurelius_atlas_mcp.settings.McpSettings._resource_is_an_https_identifier", rules=["MCP-16", "MCP-42"]
)
def test__settings_require_the_resource_url_without_a_default(monkeypatch: pytest.MonkeyPatch) -> None:
    """The public resource is required: an unset variable fails instead of selecting a fallback (MCP-16)."""
    monkeypatch.setenv("AURELIUS_ATLAS_MCP_AUTH_SERVER_URL", "http://issuer.test")
    monkeypatch.delenv("AURELIUS_ATLAS_MCP_RESOURCE_URL", raising=False)
    with pytest.raises(ValueError, match="resource_url"):
        McpSettings(_env_file=None)  # pyright: ignore[reportCallIssue] - the missing-field probe reads the environment


@pytest.mark.covers(rules=["MCP-16"])
def test__settings_require_the_auth_issuer() -> None:
    """The auth block is required: the app cannot run without knowing who issues tokens (MCP-02)."""
    with pytest.raises(ValueError, match="auth_server_url"):
        McpSettings(_env_file=None)  # pyright: ignore[reportCallIssue] - the missing-field probe reads the environment


@pytest.mark.covers("aurelius_atlas_mcp.__main__.run", rules=["MCP-16", "MCP-41", "MCP-42"])
def test__startup_without_the_resource_url_fails_before_the_server_starts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The entry point cannot start without the required public resource URL (MCP-16)."""
    monkeypatch.setenv("AURELIUS_ATLAS_MCP_AUTH_SERVER_URL", "http://issuer.test")
    monkeypatch.delenv("AURELIUS_ATLAS_MCP_RESOURCE_URL", raising=False)
    monkeypatch.setattr(
        __main__,
        "McpSettings",
        lambda: McpSettings(_env_file=None),  # pyright: ignore[reportCallIssue]
    )
    with pytest.raises(ValueError, match="resource_url"):
        __main__.run()


@pytest.mark.covers(rules=["MCP-16"])
def test__settings_default_to_the_dev_services() -> None:
    """The defaults are the dev services: the port of the band, the dev server, the dev verdicts API."""
    settings = _settings()
    assert settings.port == DEFAULT_PORT
    assert str(settings.server_base_url) == f"{DEFAULT_SERVER_URL}/"
    assert str(settings.validate_entity_base_url) == f"{DEFAULT_VALIDATE_ENTITY_URL}/"
    assert settings.write_role == DEFAULT_WRITE_ROLE
    assert settings.write_role_client == DEFAULT_WRITE_ROLE_CLIENT
    assert settings.alias_role == DEFAULT_ALIAS_ROLE
    assert settings.auth_audience == "aurelius"


@pytest.mark.covers(
    "aurelius_atlas_mcp.settings.McpSettings._resource_is_an_https_identifier", rules=["MCP-16", "MCP-42"]
)
@pytest.mark.parametrize(
    "value",
    [
        "http://mcp.example.com/",
        "https:///mcp",
        "not a URL",
        "https://mcp.example.com/#fragment",
        "https://mcp.example.com/mcp#fragment",
    ],
)
def test__settings_reject_malformed_resource_urls(value: str) -> None:
    """Only an absolute HTTPS URL with a host and no fragment is a resource identifier (MCP-42)."""
    with pytest.raises(ValueError, match="resource_url"):
        _settings(resource_url=value)


@pytest.mark.covers(
    "aurelius_atlas_mcp.settings.McpSettings._resource_is_an_https_identifier",
    "aurelius_atlas_mcp.settings.McpSettings._resource_url_is_an_https_identifier",
    rules=["MCP-16", "MCP-42"],
)
@pytest.mark.parametrize(
    ("value", "error"),
    [
        (b"http://mcp.example.com/", RESOURCE_URL_HTTPS_ERROR),
        (bytearray(b"http://mcp.example.com/"), RESOURCE_URL_HTTPS_ERROR),
        (b"https://mcp.example.com/mcp#fragment", RESOURCE_URL_FRAGMENT_ERROR),
    ],
)
def test__settings_reject_bytes_resource_urls_violating_the_rfc_9728_rules(
    value: bytes | bytearray, error: str
) -> None:
    """Pydantic accepts bytes URLs, so every accepted form keeps the https and no-fragment rules (MCP-42)."""
    with pytest.raises(ValueError, match=error):
        _settings(resource_url=value)


@pytest.mark.covers(
    "aurelius_atlas_mcp.settings.McpSettings._resource_url_is_an_https_identifier", rules=["MCP-16", "MCP-42"]
)
def test__settings_accept_an_https_bytes_resource_url() -> None:
    """An https bytes value is a valid identifier and normalizes like the same text (MCP-42)."""
    settings = _settings(resource_url=b"https://mcp.example.com/")
    assert settings.canonical_resource == "https://mcp.example.com/"


@pytest.mark.covers("aurelius_atlas_mcp.settings.McpSettings.canonical_resource", rules=["MCP-42"])
def test__canonical_resource_preserves_the_normalized_root_slash() -> None:
    """Pydantic normalizes a root resource to a trailing slash and the advertised string keeps it (MCP-42)."""
    settings = _settings(resource_url="https://mcp.example.com")
    assert str(settings.resource_url) == "https://mcp.example.com/"
    assert settings.canonical_resource == "https://mcp.example.com/"


@pytest.mark.covers(
    "aurelius_atlas_mcp.settings.McpSettings.resource_metadata_url",
    "aurelius_atlas_mcp.settings.McpSettings.resource_metadata_path",
    rules=["MCP-41", "MCP-42"],
)
@pytest.mark.parametrize(
    ("resource", "metadata_url", "metadata_path"),
    [
        (
            "https://mcp.example.com/",
            "https://mcp.example.com/.well-known/oauth-protected-resource",
            "/.well-known/oauth-protected-resource",
        ),
        (
            "https://app.example.com/mcp",
            "https://app.example.com/.well-known/oauth-protected-resource/mcp",
            "/.well-known/oauth-protected-resource/mcp",
        ),
        (
            "https://app.example.com:8443/mcp/",
            "https://app.example.com:8443/.well-known/oauth-protected-resource/mcp/",
            "/.well-known/oauth-protected-resource/mcp/",
        ),
        (
            "https://app.example.com/mcp?tenant=one",
            "https://app.example.com/.well-known/oauth-protected-resource/mcp?tenant=one",
            "/.well-known/oauth-protected-resource/mcp",
        ),
    ],
)
def test__resource_metadata_derivation_preserves_path_port_and_query(
    resource: str, metadata_url: str, metadata_path: str
) -> None:
    """RFC 9728 inserts the well-known path before path/query without discarding a port or query (MCP-41, MCP-42)."""
    settings = _settings(resource_url=resource)
    assert settings.resource_metadata_url == metadata_url
    assert settings.resource_metadata_path == metadata_path
    assert PROTECTED_RESOURCE_METADATA_PATH == "/.well-known/oauth-protected-resource"


@pytest.mark.covers("aurelius_atlas_mcp.settings.McpSettings.authorization_servers", rules=["MCP-42"])
def test__authorization_servers_match_the_keycloak_issuer_derivation() -> None:
    """The metadata issuer is the same server root plus realm path as ``KeycloakAuth.base_url`` (MCP-42)."""
    settings = _settings(auth_server_url="https://issuer.example.com:8443/", auth_realm="atlas")
    verifier = KeycloakAuth(
        AuthConfig(server_url=str(settings.auth_server_url), realm=settings.auth_realm, audience="aurelius")
    )
    try:
        assert settings.authorization_servers == [verifier.base_url]
        assert settings.authorization_servers == ["https://issuer.example.com:8443/realms/atlas"]
    finally:
        verifier.close()


@pytest.mark.covers("aurelius_atlas_mcp.settings.McpSettings.tls", rules=["MCP-16"])
def test__tls_needs_the_pair(tmp_path: Any) -> None:  # noqa: ANN401 - pytest's tmp path
    """TLS is configured by a pair, never by one half of it."""
    certificate = tmp_path / "cert.pem"
    key = tmp_path / "key.pem"
    certificate.write_bytes(b"cert")
    key.write_bytes(b"key")
    with pytest.raises(ValueError, match=TLS_PAIR_ERROR):
        _settings(tls_cert_file=certificate)
    paired = _settings(tls_cert_file=certificate, tls_key_file=key)
    assert paired.tls == (certificate, key)
    assert _settings().tls is None


@pytest.mark.covers(rules=["MCP-15"])
def test__liveness_path_is_the_open_health_route() -> None:
    """The liveness path is the app's own, not FastMCP's internal one."""
    assert LIVENESS_PATH == "/liveness"
