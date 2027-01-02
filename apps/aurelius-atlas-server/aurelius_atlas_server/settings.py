"""The server's settings, read once at start-up from the environment (SRV-01, SRV-03, SRV-06)."""

from pathlib import Path
from typing import Literal, Self
from urllib.parse import urlsplit

from aurelius_atlas_core.audit_reduction_service import AuditAgingConfig
from aurelius_atlas_core.index_setup import INDEX_PREFIX
from aurelius_atlas_core.model_loader import BUILTIN_MODELS_DIR, M4I_MODELS_DIR
from aurelius_atlas_store_es import StoreSettings
from aurelius_atlas_store_es.snapshots import SnapshotPolicy
from pydantic import DirectoryPath, Field, FilePath, HttpUrl, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from redis.asyncio.connection import parse_url

from aurelius_atlas_server.tenancy import Tenancy

ENV_PREFIX = "AURELIUS_ATLAS_SERVER_"
"""Every setting is an environment variable with this prefix, so other projects' variables never set it."""

DEFAULT_PORT = 21000
"""The port Apache Atlas listens on."""

SNAPSHOT_INDICES = (f"{INDEX_PREFIX}-*",)
"""The indices a snapshot holds and a restore brings back: all the server's (SNP-01, SNP-05)."""

RESOURCE_URLS_ERROR = (
    f"{ENV_PREFIX}RESOURCE_URLS (resource_urls) must hold https URLs without userinfo, a query or fragment, "
    "at most one per host"
)
"""The public resource URLs' validation error, naming the environment setting (AUT-14)."""

type LogLevel = Literal["trace", "debug", "info", "warning", "error"]
"""Levels both uvicorn and the OTel console accept."""


class StoreAccessSettings(BaseSettings):
    """Where the store is and where its snapshots are: all the snapshot command needs (SNP-04, SNP-05)."""

    model_config = SettingsConfigDict(env_prefix=ENV_PREFIX, frozen=True, extra="ignore")

    elasticsearch_hosts: list[HttpUrl] = Field(min_length=1)
    """Base URLs of the Elasticsearch nodes, as a JSON list: ``["https://localhost:9200"]``."""

    elasticsearch_username: str = "elastic"
    """User for the store."""

    elasticsearch_password: SecretStr
    """Password for the store; never shown in logs."""

    elasticsearch_ca_certs: FilePath
    """PEM file with the certificate authority of the Elasticsearch server certificate."""

    snapshot_location: str = "aurelius-atlas"
    """The repository's directory, below the store's ``path.repo`` (SNP-01)."""

    def store_settings(self) -> StoreSettings:
        """The settings of the Elasticsearch store."""
        return StoreSettings(
            hosts=self.elasticsearch_hosts,
            username=self.elasticsearch_username,
            password=self.elasticsearch_password,
            ca_certs=self.elasticsearch_ca_certs,
        )


class ServerSettings(StoreAccessSettings):
    """How the server runs and where its store is."""

    host: str = "localhost"
    """The interface to listen on; the container image sets ``0.0.0.0``."""

    port: int = Field(default=DEFAULT_PORT, ge=1, le=65535)
    """The port to listen on (SRV-03)."""

    log_level: LogLevel = "info"
    """The lowest level of log record the server and uvicorn emit."""

    environment: Literal["production", "development"] = "production"
    """What the server runs in: the image ships production; the dev arrangement sets development in ``.env``,
    which turns on the dev-only surfaces (``is_development``)."""

    tls_cert_file: FilePath
    """PEM certificate to serve HTTPS with (SRV-06, DD-234): required — the server never serves plaintext,
    the way the store's password is required (SRV-01, SRV-02)."""

    tls_key_file: FilePath
    """PEM private key of ``tls_cert_file`` (SRV-06)."""

    hsts_enabled: bool = True
    """Whether responses carry ``Strict-Transport-Security`` (SRV-08, DD-236). The image ships True; the dev
    arrangement turns it off so a browser that visited the mkcert server is not pinned to HTTPS on the
    plaintext dev surfaces (ADR 039's named relaxations)."""

    root_path: str = Field(default="", pattern=r"^(/[^/\s]+)*$")
    """The path a proxy serves the server under, such as ``/atlas2``, passed to uvicorn: the server's redirects
    and its sign-in's return lead there; empty serves it at the root (PFX-01, DD-363)."""

    forwarded_allow_ips: str = "127.0.0.1"
    """Which peers may rewrite the client address through ``X-Forwarded-For`` (SRV-10, DD-238), passed to
    uvicorn. The default trusts only the loopback; behind a proxy the arrangement names the proxy network,
    so the access log and OTel peer attributes key on the browser's address, not the proxy's. The rate
    limit itself lives at the webapp's nginx edge, not here (SRV-09, DD-238)."""

    public_url: str | None = None
    """The public base URL of the server, such as ``https://atlas.example:9000``; when set, the OIDC redirect
    URIs are built from it instead of the request's ``Host`` header, preventing Host header injection. When
    unset, the request's base URL is used (the default, which trusts the proxy to set ``Host`` correctly)."""

    dashboard_dir: DirectoryPath | None = None
    """The built dashboards: ``dashboardv2`` at its root and ``dashboardv3`` in ``n/``; None serves the API only
    (DSH-04)."""

    models_dir: Path = BUILTIN_MODELS_DIR
    """The models loaded at start-up: by default ``addons/models`` of Apache Atlas 2.4.0; a missing directory loads
    none (MDL-01, MDL-16, DD-032)."""

    m4i_models_enabled: bool = True
    """Whether the m4i data dictionary types are loaded at start-up too, after ``models_dir``; off loads none and
    leaves those stored as they are (MDD-01, MDD-03, ADR 058)."""

    @property
    def model_dirs(self) -> list[Path]:
        """The models directories loaded at start-up, in order (MDD-01)."""
        return [self.models_dir, *([M4I_MODELS_DIR] if self.m4i_models_enabled else [])]

    typedef_refresh_seconds: float = Field(default=5.0, ge=0)
    """How long the server answers from its type registry before it checks for another process's type change
    (TDS-13, DD-029)."""

    delete_type: Literal["soft", "hard"] = "soft"
    """How entities are deleted unless a request chooses: ``atlas.DeleteHandlerV1.impl`` (EDL-04, DD-059)."""

    delete_type_override: bool = False
    """Whether a request's ``deleteType`` chooses: ``atlas.rest.enable.delete.type.override`` (EDL-04, DD-059)."""

    tasks_enabled: bool = True
    """Whether propagation is deferred to tasks a worker runs after the request: ``atlas.tasks.enabled`` (TSK-02,
    DD-081)."""

    task_poll_seconds: float = Field(default=10.0, gt=0)
    """How often the worker looks for tasks other processes recorded or left behind (DD-080)."""

    redis_url: str | None = None
    """The Redis pub/sub connection URL; unset or empty disables entity change events (RT-11, DD-1090)."""

    @field_validator("redis_url")
    @classmethod
    def _valid_redis_url(cls, value: str | None) -> str | None:
        """Reject a malformed Redis URL at start-up and name ``redis_url`` (RT-11)."""
        if value:
            try:
                parsed = parse_url(value)
            except (TypeError, ValueError) as error:
                raise ValueError(str(error)) from error
            if "path" not in parsed and not parsed.get("host"):
                msg = "Redis URL must name a host or a unix socket path"
                raise ValueError(msg)
            parts = urlsplit(value)
            path = parts.path.strip("/")
            if parts.scheme != "unix" and path and not path.isdigit():
                msg = "Redis URL database must be an integer"
                raise ValueError(msg)
        return value

    redis_password: SecretStr | None = None
    """The Redis password; never shown in logs."""

    redis_ca_file: FilePath | None = None
    """PEM CA verifying Redis TLS; unset uses the system trust store."""

    events_heartbeat_seconds: float = Field(default=15, gt=0)
    """How often an event stream sends a heartbeat comment (RT-05, DD-1091)."""

    events_queue_size: int = Field(default=100, gt=0)
    """The maximum events buffered for one event stream (RT-05, DD-1091)."""

    events_coalesce_ms: int = Field(default=100, ge=0)
    """Milliseconds to coalesce entity changes per tenant; zero publishes immediately."""

    @property
    def events_enabled(self) -> bool:
        """Whether entity change events are on: a non-empty Redis URL is configured (RT-11, DD-1090)."""
        return bool(self.redis_url)

    embedding_url: HttpUrl | None = None
    """The base of an OpenAI-compatible embeddings API, as the embedder of 11.2 serves one; unset, embedding is
    off: no vectors are mapped or computed (VEC-08, ADR 059)."""

    embedding_model: str = "intfloat/multilingual-e5-small"
    """The model the embeddings are computed with, sent with every request and recorded with each embedding."""

    embedding_dimensions: int = Field(default=384, gt=0)
    """The model's vectors' dimensions, as the entity index maps them (VEC-03, DD-438)."""

    embedding_ca_file: FilePath | None = None
    """PEM CA verifying the embedder's TLS; unset uses the system trust store."""

    embedding_batch_size: int = Field(default=32, gt=0, le=256)
    """Entities per page of the indexer and per request to the embedder, which takes 256 at most (EMB-01)."""

    embedding_poll_seconds: float = Field(default=10.0, gt=0)
    """How often the indexer looks for entities without a current embedding (VEC-07, DD-436)."""

    app_search_enabled: bool = True
    """Whether the server keeps the original webapp's App Search documents up to date in the background (ASU-06,
    LAS-10, DD-521)."""

    app_search_batch_size: int = Field(default=100, gt=0, le=1000)
    """Entities, and relationships, per page of the App Search indexer (ASD-04)."""

    app_search_poll_seconds: float = Field(default=10.0, gt=0)
    """How often, at the latest, the App Search indexer looks for missing and stale documents (ASU-02, ASU-06):
    a write wakes it sooner (ASU-07)."""

    app_search_answer_seconds: float = Field(default=5.0, ge=0)
    """How long a writing request waits for its App Search documents before it answers; 0 doesn't wait (ASU-08,
    DD-679)."""

    app_search_settle_seconds: float = Field(default=0.5, ge=0)
    """How long the App Search indexer waits after a write wakes it, so a burst of writes lands in one round
    (ASU-07, DD-678)."""

    hybrid_vector_weight: float = Field(default=10.0, ge=0)
    """What 11.4's hybrid search multiplies an entity's vector score by before adding its text score (SBM-03,
    DD-442). The search door's hybrid mode ranks by the tenant's factors instead (HYB-09, DD-1066)."""

    import_folder: Path | None = None
    """The one folder ``admin/importfile`` reads export ZIPs from; none refuses every file (IMS-06, DV-125)."""

    upload_max_bytes: int = Field(default=256 * 1024 * 1024, gt=0)
    """The most bytes an upload's file may hold before ``PAYLOAD_TOO_LARGE`` refuses it: the import ZIP and the
    bulk import CSV or Excel alike (SRV-12, DD-708). The webapp's nginx edge lets a request of up to 1 GiB
    through, so an operator who raises this past 256 MiB raises ``client_max_body_size`` there too."""

    cluster_name: str = "default"
    """The cluster an export says it comes from: ``atlas.metadata.namespace``, else ``atlas.cluster.name`` (EXP-06)."""

    lineage_on_demand_enabled: bool = False
    """Whether ``POST v2/lineage/{guid}`` answers lineage on demand: ``atlas.lineage.on.demand.enabled`` (LIN-06)."""

    lineage_on_demand_default_node_count: int = Field(default=3, ge=1)
    """The relations each way lineage on demand takes by default: ``atlas.lineage.on.demand.default.node.count``
    (LIN-06)."""

    lineage_max_node_count: int = Field(default=9000, ge=1)
    """The relations past which lineage adds none (at most 9,000): ``atlas.lineage.max.node.count`` (LIN-04)."""

    metrics_persist_interval_minutes: int = Field(default=60, ge=0)
    """How often the metrics are stored, in minutes on their multiples since the epoch; 0 stores none:
    ``atlas.metrics.persist.schedule`` (MHS-05, DV-137)."""

    metrics_ttl_hours: int = Field(default=336, ge=1)
    """How long a stored metric is kept: ``atlas.metrics.ttl.hours`` (MHS-01, MHS-05)."""

    audit_aging_enabled: bool = False
    """Whether the entity audits age out on a schedule, and ``admin/audits/ageout?useAuditConfig`` ages them:
    ``atlas.audit.aging.enabled`` (AGE-02, AGE-05)."""

    audit_default_ageout_enabled: bool = True
    """``atlas.audit.default.ageout.enabled``: the default aging, of the types no other aging names (AGE-02)."""

    audit_default_ageout_ttl_in_days: int = 90
    """``atlas.audit.default.ageout.ttl.in.days``: at least ``audit_min_ttl_to_maintain`` (AGE-02)."""

    audit_default_ageout_count: int = 0
    """``atlas.audit.default.ageout.count``: the newest audits each entity keeps; 0 for no count (AGE-02)."""

    audit_default_ageout_ignore_ttl: bool = False
    """``atlas.audit.default.ageout.ignore.ttl``: the default aging by count alone (AGE-02)."""

    audit_custom_ageout_ttl_in_days: int = 0
    """``atlas.audit.custom.ageout.ttl.in.days`` (AGE-02)."""

    audit_custom_ageout_count: int = 0
    """``atlas.audit.custom.ageout.count`` (AGE-02)."""

    audit_custom_ageout_entity_types: str | None = None
    """``atlas.audit.custom.ageout.entity.types``: comma-separated, ``<prefix>*`` for all that start so (AGE-02)."""

    audit_custom_ageout_action_types: str | None = None
    """``atlas.audit.custom.ageout.action.types``: comma-separated action names or prefixes (AGE-02)."""

    audit_sweep_out_enabled: bool = False
    """``atlas.audit.sweep.out.enabled``: every audit of the sweep's types and actions removed (AGE-02)."""

    audit_sweep_out_entity_types: str | None = None
    """``atlas.audit.sweep.out.entity.types`` (AGE-02)."""

    audit_sweep_out_action_types: str | None = None
    """``atlas.audit.sweep.out.action.types`` (AGE-02)."""

    audit_create_events_ageout_allowed: bool = False
    """``atlas.audit.create.events.ageout.allowed``: creations may age out too (AGE-04)."""

    audit_aging_subtypes_included: bool = True
    """``atlas.audit.aging.subtypes.included``: an aging's types take their sub types (AGE-04)."""

    audit_min_ttl_to_maintain: int = 7
    """``atlas.audit.min.ttl.to.maintain``: the least TTL, in days, an aging may have (AGE-02)."""

    audit_min_count_to_maintain: int = 50
    """``atlas.audit.min.count.to.maintain``: the least count an aging may keep (AGE-02)."""

    audit_reduction_max_pending_tasks: int = 50
    """``atlas.audit.reduction.max.pending.tasks``: past it no aging is queued (AGE-03)."""

    audit_aging_scheduler_frequency_in_days: int = 30
    """``atlas.audit.aging.scheduler.frequency.in.days``: at least 1 (AGE-05)."""

    audit_aging_scheduler_initial_delay_in_min: int = 1
    """``atlas.audit.aging.scheduler.initial.delay.in.min``: at least 1 (AGE-05)."""

    snapshot_enabled: bool = False
    """Whether the server puts the store's snapshot policy at start and watches its runs (SNP-01 to SNP-03). The
    chart turns it on; the dev store's data is disposable."""

    snapshot_schedule: str = "0 0 * * * ?"
    """When a snapshot is taken, as an Elasticsearch cron expression in UTC: every hour on the hour (SNP-02)."""

    snapshot_retention: str = "7d"
    """How long a snapshot is kept, as an Elasticsearch time unit (SNP-02)."""

    snapshot_check_minutes: int = Field(default=15, ge=1)
    """How often the server reads how the policy's last runs went (SNP-03)."""

    revision: str = "UNKNOWN"
    """The source revision the server was built from, reported by ``admin/version`` (ADM-01)."""

    otel_token_url: HttpUrl | None = None
    """The issuer's token endpoint for the OTLP ingest credential (7.18,
    DD-196): with ``otel_client_secret`` set, the server exports OTLP through
    the app-owned pipeline (the collector's per-service leg accepts only
    client-credentials JWTs); unset, the server exports no OTLP (console
    only). The OTel env vars (``OTEL_EXPORTER_OTLP_*``) are deliberately not
    read: the 60s dev token cannot ride a static header (DD-196)."""

    otel_client_id: str = "otel-atlas-server"
    """The ingest realm client the server mints for (7.18, DD-196)."""

    otel_client_secret: SecretStr | None = None
    """The secret of ``otel_client_id``; never shown in logs."""

    otel_endpoint: str = "https://localhost:4319"
    """The collector's per-service-leg HTTP base for the OTLP export
    (7.18, DD-196); the dev compose overrides with the service DNS name."""

    otel_ca_file: FilePath | None = None
    """PEM CA verifying the collector's TLS for the OTLP export; unset uses
    the system trust store (the dev stack's mkcert CA is not system-wide)."""

    auth_server_url: HttpUrl
    """The identity provider's root (Keycloak), which tokens are verified against and browsers sign in at
    (AUT-02, AUT-05; ADR 007)."""

    auth_realm: str = "master"
    """The realm the tokens are issued from."""

    auth_client_id: str = "aurelius-atlas-server"
    """The server's confidential client: browsers sign in with it, and its tokens are accepted (AUT-05)."""

    auth_client_secret: SecretStr
    """The secret of ``auth_client_id``; never shown in logs."""

    auth_audiences: list[str] = Field(default_factory=list)
    """Further clients whose tokens the server accepts: the webapp's, which the auxiliary APIs forward
    (AUT-02, AUT-10)."""

    auth_principal_claim: str = "preferred_username"
    """The claim a user's name is read from: Atlas's Keycloak ``principal-attribute`` (AUT-03, DD-250)."""

    auth_groups_claim: str = "groups"
    """The claim a user's groups are read from, else the realm roles: ``atlas.authentication.method.keycloak
    .groups_claim`` (AUT-03)."""

    auth_ca_file: FilePath | None = None
    """PEM CA verifying the provider's TLS; unset uses the system trust store."""

    session_timeout_seconds: int = Field(default=3600, gt=0)
    """How long a browser session lasts unused: Atlas's ``web.xml`` session timeout, 60 minutes (AUT-06)."""

    auth_organization_claim: str = "organization"
    """The claim a token names its organizations in, as Keycloak's ``organization`` scope writes it (TEN-02)."""

    tenancy_enabled: bool = False
    """Whether a request acts in the one organization its token names (TEN-01, TEN-03). Off by default, and not
    to be turned on before each tenant has its own stores (DD-566)."""

    tenancy_operator_organization: str = "operators"
    """The organization whose members run the platform; always provisioned (TEN-04, DD-567)."""

    tenancy_operator_role: str = "atlas-operator"
    """The realm role that marks an operator, who holds at most ``atlas-read`` in other tenants (TEN-06)."""

    tenancy_refresh_seconds: float = Field(default=30, ge=0)
    """How long the server serves its last read of the tenants index before it reads it again, and how long
    ``provisioning remove`` waits before it deletes a tenant's indices (TPR-05, TPR-07, DD-575)."""

    tenancy_admin_client_id: str = "aurelius-atlas-provisioning"
    """The client the provisioning command reaches the realm's admin API as (TRM-01, DD-600)."""

    tenancy_admin_client_secret: SecretStr | None = None
    """Its secret; unset, the command leaves the realm as it is (TRM-01, DD-603)."""

    grafana_url: str | None = None
    """Grafana's API, which the tenant command keeps each tenant's organization in; none leaves Grafana alone
    (TGF-11, TGF-12)."""

    grafana_public_url: str | None = None
    """Grafana's address as the browser reaches it, for the tenant's dashboards link; none, no link (TDL-05)."""

    grafana_admin_user: str = "admin"
    """Grafana's local administrator, as whom the command calls its API (TGF-12)."""

    grafana_admin_password: SecretStr | None = None
    """Its password; unset, the command leaves Grafana alone (TGF-11)."""

    sample_dir: Path | None = None
    """The folder of the samples ``provisioning add --sample <name>`` imports, ``<name>.zip`` each; none offers no
    sample (TAD-02, TAD-10)."""

    resource_urls: list[HttpUrl] = Field(default_factory=list)
    """The public REST API URLs, the fallback first (AUT-14, DD-1065): a JSON list in the environment,
    ``https`` only, without userinfo, a query or fragment, and at most one URL per host. Empty disables discovery."""

    @model_validator(mode="after")
    def _https_resources(self) -> Self:
        """The public resource URLs select by host, so they must be HTTPS, unambiguous and query-free (AUT-14)."""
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
    def resources(self) -> tuple[str, ...]:
        """The public URLs as the text a client compares, the fallback first (AUT-14)."""
        return tuple(str(url) for url in self.resource_urls)

    @property
    def issuer(self) -> str:
        """The realm the verifier accepts tokens from: the one authorization server (AUT-15)."""
        return f"{str(self.auth_server_url).rstrip('/')}/realms/{self.auth_realm}"

    def tenancy(self) -> Tenancy | None:
        """How tenancy reads a token while ``tenancy_enabled``, else None: no request has a tenant (TEN-01). The
        provisioned tenants come from the tenants index (TPR-07), so none are listed here.
        """  # noqa: D205 - one sentence
        if not self.tenancy_enabled:
            return None
        return Tenancy(
            organization_claim=self.auth_organization_claim,
            operator_organization=self.tenancy_operator_organization,
            operator_role=self.tenancy_operator_role,
        )

    @property
    def is_development(self) -> bool:
        """Whether ``environment`` is set to development: the dev-only surfaces answer, production's do not."""
        return self.environment == "development"

    @property
    def tls(self) -> tuple[Path, Path]:
        """The certificate and key to serve HTTPS with (SRV-03, SRV-06, DD-234)."""
        return Path(self.tls_cert_file), Path(self.tls_key_file)

    def snapshot_policy(self) -> SnapshotPolicy:
        """The snapshot policy of the server's indices, every index of ``INDEX_PREFIX`` (SNP-01, SNP-02)."""
        return SnapshotPolicy(
            indices=SNAPSHOT_INDICES,
            location=self.snapshot_location,
            schedule=self.snapshot_schedule,
            expire_after=self.snapshot_retention,
        )

    def audit_aging_config(self) -> AuditAgingConfig:
        """The ``atlas.audit.*`` aging settings of the core's aging (AGE-02)."""
        return AuditAgingConfig(
            aging_enabled=self.audit_aging_enabled,
            default_ageout_enabled=self.audit_default_ageout_enabled,
            default_ageout_ttl_in_days=self.audit_default_ageout_ttl_in_days,
            default_ageout_count=self.audit_default_ageout_count,
            default_ageout_ignore_ttl=self.audit_default_ageout_ignore_ttl,
            custom_ageout_ttl_in_days=self.audit_custom_ageout_ttl_in_days,
            custom_ageout_count=self.audit_custom_ageout_count,
            custom_ageout_entity_types=self.audit_custom_ageout_entity_types,
            custom_ageout_action_types=self.audit_custom_ageout_action_types,
            sweep_out_enabled=self.audit_sweep_out_enabled,
            sweep_out_entity_types=self.audit_sweep_out_entity_types,
            sweep_out_action_types=self.audit_sweep_out_action_types,
            create_events_ageout_allowed=self.audit_create_events_ageout_allowed,
            subtypes_included=self.audit_aging_subtypes_included,
            min_ttl_to_maintain=self.audit_min_ttl_to_maintain,
            min_count_to_maintain=self.audit_min_count_to_maintain,
            max_pending_tasks=self.audit_reduction_max_pending_tasks,
        )
