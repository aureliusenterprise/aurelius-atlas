"""The app's settings, read once at start-up from the environment (MCP-16, DD-197, DD-887)."""

from pathlib import Path
from typing import Literal, Self
from urllib.parse import urlsplit, urlunsplit

from pydantic import Field, FilePath, HttpUrl, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from aurelius_atlas_mcp.globals import PROTECTED_RESOURCE_METADATA_PATH

ENV_PREFIX = "AURELIUS_ATLAS_MCP_"
"""Every setting is an environment variable with this prefix, so other projects' variables never set it."""

DEFAULT_PORT = 21005
"""The app's port: above the embedder's 21004, in the auxiliary band (DD-887)."""

DEFAULT_SERVER_URL = "https://localhost:21000"
"""The dev Atlas server: what ``nx serve`` of the server publishes, where every tool's read runs."""

DEFAULT_VALIDATE_ENTITY_URL = "https://localhost:21003"
"""The dev validate-entity API: where the verdicts tool's call runs (MCP-12)."""

DEFAULT_WRITE_ROLE = "atlas-write"
"""The role a write tool requires (MCP-11): the webapp's own write role, kept as one name (ADR 017)."""

DEFAULT_WRITE_ROLE_CLIENT = "aurelius-atlas-server"
"""The client whose ``resource_access`` entry carries the write role (MCP-28, DD-898):
the catalogue's client, because Keycloak namespaces client roles per client and
``atlas-write`` is the catalogue client's role — the same client the webapp's editor
gate reads and the server enforces (AUZ-01, DD-300)."""

DEFAULT_ALIAS_ROLE = "atlas-aliases"
"""The role a type alias write tool requires (7.72, TAL-06): the catalogue client's
dedicated alias role, not ``atlas-write``."""

type LogLevel = Literal["trace", "debug", "info", "warning", "error"]
"""Levels both uvicorn and the console accept."""

TLS_PAIR_ERROR = (
    f"{ENV_PREFIX}TLS_CERT_FILE and {ENV_PREFIX}TLS_KEY_FILE must both be set, or both be unset, to configure TLS"
)
RESOURCE_URL_HTTPS_ERROR = f"{ENV_PREFIX}RESOURCE_URL must use https"
RESOURCE_URL_HOST_ERROR = f"{ENV_PREFIX}RESOURCE_URL must include a host"
RESOURCE_URL_FRAGMENT_ERROR = f"{ENV_PREFIX}RESOURCE_URL must not include a fragment"


class McpSettings(BaseSettings):
    """How the app runs, who issues its tokens, the resource it advertises, and where the two upstreams are.

    The app is a protocol adapter (DD-887): it holds no catalogue of its own, so its
    settings are only the listen surface, the issuer the caller's token verifies
    against, the public resource URL advertised for RFC 9728 discovery (MCP-41, MCP-42),
    and the two catalogue services the tools forward to. There is no
    service identity here — the caller's token is the only credential that ever
    travels upstream (MCP-03, DD-890).
    """

    model_config = SettingsConfigDict(env_prefix=ENV_PREFIX, frozen=True, extra="ignore")

    host: str = "localhost"
    """The interface to listen on; the container image sets ``0.0.0.0``."""

    port: int = Field(default=DEFAULT_PORT, ge=1, le=65535)
    """The port to listen on."""

    log_level: LogLevel = "info"
    """The lowest level of log record the app emits."""

    tls_cert_file: FilePath | None = None
    """PEM certificate to serve HTTPS with; requires ``tls_key_file``."""

    tls_key_file: FilePath | None = None
    """PEM private key of ``tls_cert_file``."""

    auth_server_url: HttpUrl
    """The issuer root (Keycloak), which the caller's token verifies against (MCP-02)."""

    resource_url: HttpUrl
    """The one public MCP resource (MCP-41, MCP-42): required, with no default or request-derived fallback."""

    auth_realm: str = "master"
    """The realm the tokens are issued from."""

    auth_audience: str = "aurelius"
    """The accepted ``azp``/``aud`` value (AUX-04): in dev the webapp's client, whose tokens the
    agent's minted token carries; a deployed cluster names this app's own client."""

    auth_ca_file: FilePath | None = None
    """PEM CA verifying the issuer's TLS; unset uses the system trust store."""

    write_role: str = DEFAULT_WRITE_ROLE
    """The role a write tool requires (MCP-11); empty disables the gate, the development-only posture
    the shared auth library keeps (its ``write_role`` rule, ADR 017)."""

    write_role_client: str = DEFAULT_WRITE_ROLE_CLIENT
    """The client entry of ``resource_access`` the write role is read from (MCP-28, DD-898). It is
    the catalogue's client, not this app's audience: a browser token of the public ``aurelius``
    client carries ``atlas-write`` under ``aurelius-atlas-server``, the same claim the server's
    own gate enforces on the forwarded token."""

    alias_role: str = DEFAULT_ALIAS_ROLE
    """The role a type alias write tool requires (7.72, TAL-06); empty disables the gate, the
    development-only posture the shared auth library keeps (ADR 017)."""

    server_base_url: HttpUrl = DEFAULT_SERVER_URL  # pyright: ignore[reportAssignmentType] - pydantic validates the URL text
    """The catalogue server every discovery, read, write and typedef tool forwards to (MCP-03)."""

    validate_entity_base_url: HttpUrl = (  # pyright: ignore[reportAssignmentType] - pydantic validates the URL text
        DEFAULT_VALIDATE_ENTITY_URL
    )
    """The validate-entity API the verdicts tool forwards to (MCP-12)."""

    upstream_timeout_seconds: float = Field(default=10.0, gt=0)
    """How long a catalogue call may take before the relay gives up on it."""

    @field_validator("resource_url", mode="before")
    @classmethod
    def _resource_is_an_https_identifier(cls, value: object) -> object:
        """Check the configured text before Pydantic can repair a missing host (RFC 9728)."""
        if isinstance(value, (bytes, bytearray)):
            try:
                value = value.decode()
            except UnicodeDecodeError:
                return value  # Pydantic reports the malformed URL
        if not isinstance(value, (str, HttpUrl)):
            return value
        text = str(value)
        try:
            parsed = urlsplit(text)
            hostname = parsed.hostname
        except ValueError:
            return value  # Pydantic reports the malformed URL
        if parsed.scheme != "https":
            raise ValueError(RESOURCE_URL_HTTPS_ERROR)
        if not hostname:
            raise ValueError(RESOURCE_URL_HOST_ERROR)
        if parsed.fragment or "#" in text:
            raise ValueError(RESOURCE_URL_FRAGMENT_ERROR)
        return value

    @field_validator("resource_url", mode="after")
    @classmethod
    def _resource_url_is_an_https_identifier(cls, value: HttpUrl) -> HttpUrl:
        """Re-check the parsed URL so every input form Pydantic accepts keeps the RFC 9728 rules (MCP-42)."""
        if value.scheme != "https":
            raise ValueError(RESOURCE_URL_HTTPS_ERROR)
        if not value.host:
            raise ValueError(RESOURCE_URL_HOST_ERROR)
        if value.fragment is not None:
            raise ValueError(RESOURCE_URL_FRAGMENT_ERROR)
        return value

    @model_validator(mode="after")
    def _tls_pair(self) -> Self:
        """TLS is configured by a pair, never by one half of it."""
        if (self.tls_cert_file is None) != (self.tls_key_file is None):
            raise ValueError(TLS_PAIR_ERROR)
        return self

    @property
    def canonical_resource(self) -> str:
        """The advertised resource string, preserving Pydantic's normalized root trailing slash (MCP-42)."""
        return str(self.resource_url)

    @property
    def resource_metadata_url(self) -> str:
        """The RFC 9728 metadata URL, with the well-known path inserted before path/query (MCP-41)."""
        parsed = urlsplit(self.canonical_resource)
        path = "" if parsed.path == "/" else parsed.path
        return urlunsplit((parsed.scheme, parsed.netloc, f"{PROTECTED_RESOURCE_METADATA_PATH}{path}", parsed.query, ""))

    @property
    def resource_metadata_path(self) -> str:
        """The metadata route path, including the configured resource path but excluding its query (MCP-42)."""
        return urlsplit(self.resource_metadata_url).path

    @property
    def authorization_servers(self) -> list[str]:
        """The issuer identifier, derived exactly as ``KeycloakAuth.base_url`` derives it (MCP-42)."""
        return [f"{str(self.auth_server_url).rstrip('/')}/realms/{self.auth_realm}"]

    @property
    def tls(self) -> tuple[Path, Path] | None:
        """The certificate and key to serve HTTPS with, or None for plain HTTP."""
        if self.tls_cert_file is None or self.tls_key_file is None:
            return None
        return Path(self.tls_cert_file), Path(self.tls_key_file)
