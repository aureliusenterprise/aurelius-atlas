"""The app's settings, read once at start-up from the environment (DTM-10, DD-197)."""

from pathlib import Path
from typing import Literal, Self
from urllib.parse import urlsplit

from pydantic import Field, FilePath, HttpUrl, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_PREFIX = "AURELIUS_ATLAS_DATA2MODEL_"
"""Every setting is an environment variable with this prefix, so other projects' variables never set it."""

DEFAULT_PORT = 21001
"""The app's port: the first auxiliary API, above the server's 21000."""

type LogLevel = Literal["trace", "debug", "info", "warning", "error"]
"""Levels both uvicorn and the OTel console accept."""

TLS_PAIR_ERROR = (
    f"{ENV_PREFIX}TLS_CERT_FILE and {ENV_PREFIX}TLS_KEY_FILE must both be set, or both be unset, to configure TLS"
)

RESOURCE_URLS_ERROR = (
    f"{ENV_PREFIX}RESOURCE_URLS (resource_urls) must hold https URLs without a query or fragment, at most one per host"
)
"""The public resource URLs' validation error, naming the environment setting (DTM-16)."""


class Data2ModelSettings(BaseSettings):
    """How the app runs, who issues its tokens, and where its telemetry goes."""

    model_config = SettingsConfigDict(env_prefix=ENV_PREFIX, frozen=True, extra="ignore")

    host: str = "localhost"
    """The interface to listen on; the container image sets ``0.0.0.0``."""

    port: int = Field(default=DEFAULT_PORT, ge=1, le=65535)
    """The port to listen on."""

    log_level: LogLevel = "info"
    """The lowest level of log record the app and uvicorn emit."""

    environment: Literal["production", "development"] = "production"
    """What the app runs in: the image ships production; the dev arrangement sets development in
    ``.env``, which turns on the dev-only OpenAPI surface (AUX-07, DD-557)."""

    tls_cert_file: FilePath | None = None
    """PEM certificate to serve HTTPS with; requires ``tls_key_file``."""

    tls_key_file: FilePath | None = None
    """PEM private key of ``tls_cert_file``."""

    auth_server_url: HttpUrl
    """The issuer root (Keycloak), which the app's tokens are verified against (DTM-10)."""

    auth_realm: str = "master"
    """The realm the tokens are issued from."""

    auth_audience: str = "aurelius-atlas-data2model"
    """The accepted ``azp``/``aud`` value — this app's Keycloak client id (AUX-04, AUX-05)."""

    auth_ca_file: FilePath | None = None
    """PEM CA verifying the issuer's TLS; unset uses the system trust store."""

    resource_urls: list[HttpUrl] = Field(default_factory=list)
    """The public data2model URLs, the fallback first (DTM-16, DD-1067): a JSON list in the environment,
    ``https`` only, without userinfo, a query or fragment, and at most one URL per host. Empty disables discovery."""

    otel_token_url: HttpUrl | None = None
    """The issuer's token endpoint for the OTLP ingest credential (DD-196, DD-197): with
    ``otel_client_secret`` set, the app exports OTLP through its own pipeline; unset, it
    exports no OTLP (console only)."""

    otel_client_id: str = "otel-data2model"
    """The ingest realm client the app mints for (DD-197)."""

    otel_client_secret: SecretStr | None = None
    """The secret of ``otel_client_id``; never shown in logs."""

    otel_endpoint: str = "https://localhost:4319"
    """The collector's per-service-leg HTTP base for the OTLP export (DD-196)."""

    otel_ca_file: FilePath | None = None
    """PEM CA verifying the collector's TLS for the OTLP export; unset uses the system trust store."""

    @model_validator(mode="after")
    def _tls_pair(self) -> Self:
        """TLS is configured by a pair, never by one half of it."""
        if (self.tls_cert_file is None) != (self.tls_key_file is None):
            raise ValueError(TLS_PAIR_ERROR)
        return self

    @model_validator(mode="after")
    def _https_resources(self) -> Self:
        """Public URLs select by host without credentials or query/fragment ambiguity (DTM-16)."""
        hosts: set[str] = set()
        for url in self.resource_urls:
            parts = urlsplit(str(url))
            host = (parts.hostname or "").lower()
            if (
                parts.scheme != "https"
                or parts.username is not None
                or parts.password is not None
                or parts.query
                or parts.fragment
                or "?" in str(url)
                or "#" in str(url)
                or host in hosts
            ):
                raise ValueError(RESOURCE_URLS_ERROR)
            hosts.add(host)
        return self

    @property
    def tls(self) -> tuple[Path, Path] | None:
        """The certificate and key to serve HTTPS with, or None for plain HTTP."""
        if self.tls_cert_file is None or self.tls_key_file is None:
            return None
        return Path(self.tls_cert_file), Path(self.tls_key_file)

    @property
    def resources(self) -> tuple[str, ...]:
        """The public URLs as the text a client compares, the fallback first (DTM-16)."""
        return tuple(str(url) for url in self.resource_urls)

    @property
    def issuer(self) -> str:
        """The realm the verifier accepts tokens from: the one authorization server (DTM-17)."""
        return f"{str(self.auth_server_url).rstrip('/')}/realms/{self.auth_realm}"

    @property
    def is_development(self) -> bool:
        """Whether ``environment`` is set to development: the dev OpenAPI surface answers, production's does not."""
        return self.environment == "development"
