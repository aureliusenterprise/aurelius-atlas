"""The app's settings, read once at start-up from the environment (VE-05, DD-197)."""

from pathlib import Path
from typing import Any, Literal, Self
from urllib.parse import urlsplit, urlunsplit

from pydantic import Field, FilePath, HttpUrl, SecretStr, ValidationError, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_PREFIX = "AURELIUS_ATLAS_VALIDATE_ENTITY_"
"""Every setting is an environment variable with this prefix, so other projects' variables never set it."""

DEFAULT_PORT = 21003
"""The app's port: the third auxiliary API, above lineage-model's 21002."""

DEFAULT_SERVER_URL = "https://localhost:21000"
"""The dev Atlas server: what ``nx serve`` of the server publishes, where the rules read runs in dev."""

DEFAULT_MINT_URL = "https://keycloak.localhost:8443/realms/master/protocol/openid-connect/token"
"""The dev issuer's token endpoint: the TLS :8443 listener every producer mints at (DD-113)."""

DEFAULT_SERVER_CLIENT_ID = "aurelius-atlas-validate-entity"
"""The Keycloak client the app signs in as (VEV-04, DD-499): its own service identity."""

DEFAULT_RULES_CACHE_SECONDS = 60.0
"""How long the read rule set is held (VEV-05): the editor's draft rides live; the rules do not."""

DEFAULT_BREAKER_FAIL_MAX = 5
"""Outages that open the catalogue circuit; the auth library's issuer-breaker default (AUX-02)."""

DEFAULT_BREAKER_RESET_TIMEOUT_SECONDS = 60.0
"""Seconds an open circuit stays open before its half-open trial call (LM-14's shape)."""

type LogLevel = Literal["trace", "debug", "info", "warning", "error"]
"""Levels both uvicorn and the OTel console accept."""

TLS_PAIR_ERROR = (
    f"{ENV_PREFIX}TLS_CERT_FILE and {ENV_PREFIX}TLS_KEY_FILE must both be set, or both be unset, to configure TLS"
)

RESOURCE_URLS_ERROR = (
    f"{ENV_PREFIX}RESOURCE_URLS (resource_urls) must hold https URLs without userinfo, a query or fragment, "
    "at most one per host"
)
"""The public resource URLs' validation error, naming the environment setting (VE-09)."""


def _canonical_resource_url(value: str) -> str:
    """Validate one configured resource URL and return its canonical text (VE-09).

    The configured authority spelling, host case, default port, and internal path segments are
    kept; only trailing path slashes are removed, with a root resource retaining one slash.
    """
    try:
        parts = urlsplit(value)
    except ValueError as error:
        raise ValueError(RESOURCE_URLS_ERROR) from error
    authority = parts.netloc
    if (
        parts.scheme != "https"
        or not authority
        or parts.hostname is None
        or parts.username is not None
        or parts.password is not None
        or parts.query
        or parts.fragment
        or "?" in value
        or "#" in value
        or "\\" in authority
        or authority.endswith(":")
        or any(character.isspace() for character in value)
    ):
        raise ValueError(RESOURCE_URLS_ERROR)
    try:
        _ = parts.port
    except ValueError as error:
        raise ValueError(RESOURCE_URLS_ERROR) from error
    path = parts.path.rstrip("/") or "/"
    canonical = urlunsplit((parts.scheme, authority, path, "", ""))
    try:
        HttpUrl(canonical)
    except ValidationError as error:
        raise ValueError(RESOURCE_URLS_ERROR) from error
    return canonical


class _CanonicalHttpUrl(HttpUrl):
    """An ``HttpUrl`` whose text retains the configured spelling (VE-09).

    Pydantic's ``HttpUrl`` lowercases the host, drops a default port, and resolves dot segments
    when rendering the URL. The settings contract preserves the configured authority spelling and
    internal path segments and canonicalizes only trailing path slashes, so the canonical text is
    retained beside the parsed URL used for validation.
    """

    _canonical: str

    def __init__(self, canonical: str) -> None:
        super(_CanonicalHttpUrl, self).__init__(canonical)  # noqa: UP008 - explicit base call avoids Sonar's super() signature false positive
        self._canonical = canonical

    def __str__(self) -> str:
        return self._canonical

    def __repr__(self) -> str:
        return f"HttpUrl({self._canonical!r})"

    def __deepcopy__(self, memo: dict[int, Any]) -> Self:
        _ = memo
        return type(self)(self._canonical)


class ValidateEntitySettings(BaseSettings):
    """How the app runs, who issues its tokens, where its telemetry goes, and whom it asks for rules.

    Since 12.7 the app has one upstream — the catalogue server the governance
    rules are read from (VEV-03) — and one identity of its own to ask with
    (VEV-04, DD-499). The dev defaults point at what ``nx serve`` runs; every
    deployed environment sets its own values.
    """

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
    """The issuer root (Keycloak), which the app's tokens are verified against (VE-03)."""

    auth_realm: str = "master"
    """The realm the tokens are issued from."""

    auth_audience: str = "aurelius-atlas-validate-entity"
    """The accepted ``azp``/``aud`` value — this app's Keycloak client id (AUX-04, AUX-05);
    the dev deployment sets the webapp's ``aurelius``, whose tokens the browser sends."""

    auth_ca_file: FilePath | None = None
    """PEM CA verifying the issuer's TLS; unset uses the system trust store."""

    resource_urls: list[HttpUrl] = Field(default_factory=list)
    """The public validate-entity URLs, the fallback first (VE-09, DD-1071): a JSON list in the environment,
    ``https`` only, without userinfo, a query or fragment, and at most one URL per host. Empty disables discovery."""

    server_base_url: HttpUrl = DEFAULT_SERVER_URL  # pyright: ignore[reportAssignmentType] - pydantic validates the URL text
    """The catalogue server whose search answers the governance rules (VEV-03): the upstream
    this app grew at 12.7; a setting, never a hardcoded host (DV-69's sibling)."""

    token_url: HttpUrl = DEFAULT_MINT_URL  # pyright: ignore[reportAssignmentType] - pydantic validates the URL text
    """The issuer's token endpoint the app's own identity mints at (VEV-04, DD-499): the same
    :8443 listener every producer mints at (DD-113)."""

    server_client_id: str = DEFAULT_SERVER_CLIENT_ID
    """The Keycloak client the app signs in as (VEV-04, DD-499): its service account holds
    ``atlas-read``, and its token — never the caller's — rides every catalogue read."""

    server_client_secret: SecretStr | None = None
    """The secret of ``server_client_id``; never shown in logs. Unset keeps the leg closed:
    ``POST /`` answers 502, never a no-rules verdict (VEV-06)."""

    rules_cache_seconds: float = Field(default=DEFAULT_RULES_CACHE_SECONDS, ge=0)
    """How long the read rule set is cached in process (VEV-05): 0 reads on every call."""

    breaker_fail_max: int = Field(default=DEFAULT_BREAKER_FAIL_MAX, ge=1)
    """The catalogue outages that open the circuit (VEV-06): 5xx answers and transport failures
    count, 4xx answers are facts (the auth library's JWKS breaker shape, AUX-02)."""

    breaker_reset_timeout: float = Field(default=DEFAULT_BREAKER_RESET_TIMEOUT_SECONDS, gt=0)
    """Seconds an open circuit stays open before its half-open trial call (LM-14's shape)."""

    otel_token_url: HttpUrl | None = None
    """The issuer's token endpoint for the OTLP ingest credential (DD-196, DD-197): with
    ``otel_client_secret`` set, the app exports OTLP through its own pipeline; unset, it
    exports no OTLP (console only)."""

    otel_client_id: str = "otel-validate-entity"
    """The ingest realm client the app mints for (DD-197)."""

    otel_client_secret: SecretStr | None = None
    """The secret of ``otel_client_id``; never shown in logs."""

    otel_endpoint: str = "https://localhost:4319"
    """The collector's per-service-leg HTTP base for the OTLP export (DD-196)."""

    otel_ca_file: FilePath | None = None
    """PEM CA verifying the collector's TLS for the OTLP export; unset uses the system trust store."""

    @field_validator("resource_urls", mode="before")
    @classmethod
    def _resource_url_schemes_and_paths(cls, value: object) -> object:
        """Validate and canonicalize configured URLs before HttpUrl parses them (VE-09)."""
        if not isinstance(value, (list, tuple)):
            return value
        resources: list[object] = []
        for url in value:
            if isinstance(url, HttpUrl):
                text = str(url)
            elif isinstance(url, str):
                text = url
            else:
                resources.append(url)
                continue
            try:
                resources.append(_CanonicalHttpUrl(_canonical_resource_url(text)))
            except (ValidationError, ValueError) as error:
                raise ValueError(RESOURCE_URLS_ERROR) from error
        return resources

    @model_validator(mode="after")
    def _tls_pair(self) -> Self:
        """TLS is configured by a pair, never by one half of it."""
        if (self.tls_cert_file is None) != (self.tls_key_file is None):
            raise ValueError(TLS_PAIR_ERROR)
        return self

    @model_validator(mode="after")
    def _https_resources(self) -> Self:
        """Public URLs select by host without credentials or query/fragment ambiguity (VE-09)."""
        hosts: set[str] = set()
        for url in self.resource_urls:
            parts = urlsplit(str(url))
            host = (parts.hostname or "").lower()
            if (
                parts.scheme != "https"
                or not host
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
    def resources(self) -> tuple[str, ...]:
        """The canonical public URLs as the text a client compares, the fallback first (VE-09)."""
        return tuple(str(url) for url in self.resource_urls)

    @property
    def issuer(self) -> str:
        """The realm the verifier accepts tokens from: the one authorization server (VE-10)."""
        return f"{str(self.auth_server_url).rstrip('/')}/realms/{self.auth_realm}"

    @property
    def tls(self) -> tuple[Path, Path] | None:
        """The certificate and key to serve HTTPS with, or None for plain HTTP."""
        if self.tls_cert_file is None or self.tls_key_file is None:
            return None
        return Path(self.tls_cert_file), Path(self.tls_key_file)

    @property
    def is_development(self) -> bool:
        """Whether ``environment`` is set to development: the dev OpenAPI surface answers, production's does not."""
        return self.environment == "development"
