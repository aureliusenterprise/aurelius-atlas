# aurelius-atlas-server

[![SonarQube Cloud](<https://sonarcloud.io/images/project_badges/sonarcloud-light.svg>)](<https://sonarcloud.io/summary/new_code?id=aureliusenterprise_aurelius-atlas-server>)

The Aurelius Atlas server provides the Apache Atlas 2.4.0 REST API on Elasticsearch.

## Usage

```
npx nx serve aurelius-atlas-server
```

This starts the dev Elasticsearch store and the observability stack, then the server at [https://localhost:21000](<https://localhost:21000>), the port Apache Atlas uses.

## Deployment

Deploy the image built from the provided Dockerfile. It listens on port 21000 and needs the Elasticsearch settings. It does not start without its store.

## Configuration

> [!NOTE]
>
> **Settings**
>
> ## aurelius\_atlas\_server.settings.ServerSettings
>
> Bases: `StoreAccessSettings`
>
> How the server runs and where its store is.
>
> **Show JSON schema:**
>
> ```
> {
>   "$defs": {
>     "LogLevel": {
>       "enum": [
>         "trace",
>         "debug",
>         "info",
>         "warning",
>         "error"
>       ],
>       "type": "string"
>     }
>   },
>   "description": "How the server runs and where its store is.",
>   "properties": {
>     "elasticsearch_hosts": {
>       "items": {
>         "format": "uri",
>         "maxLength": 2083,
>         "minLength": 1,
>         "type": "string"
>       },
>       "minItems": 1,
>       "title": "Elasticsearch Hosts",
>       "type": "array"
>     },
>     "elasticsearch_username": {
>       "default": "elastic",
>       "title": "Elasticsearch Username",
>       "type": "string"
>     },
>     "elasticsearch_password": {
>       "format": "password",
>       "title": "Elasticsearch Password",
>       "type": "string",
>       "writeOnly": true
>     },
>     "elasticsearch_ca_certs": {
>       "format": "file-path",
>       "title": "Elasticsearch Ca Certs",
>       "type": "string"
>     },
>     "snapshot_location": {
>       "default": "aurelius-atlas",
>       "title": "Snapshot Location",
>       "type": "string"
>     },
>     "host": {
>       "default": "localhost",
>       "title": "Host",
>       "type": "string"
>     },
>     "port": {
>       "default": 21000,
>       "maximum": 65535,
>       "minimum": 1,
>       "title": "Port",
>       "type": "integer"
>     },
>     "log_level": {
>       "$ref": "#/$defs/LogLevel",
>       "default": "info"
>     },
>     "environment": {
>       "default": "production",
>       "enum": [
>         "production",
>         "development"
>       ],
>       "title": "Environment",
>       "type": "string"
>     },
>     "tls_cert_file": {
>       "format": "file-path",
>       "title": "Tls Cert File",
>       "type": "string"
>     },
>     "tls_key_file": {
>       "format": "file-path",
>       "title": "Tls Key File",
>       "type": "string"
>     },
>     "hsts_enabled": {
>       "default": true,
>       "title": "Hsts Enabled",
>       "type": "boolean"
>     },
>     "root_path": {
>       "default": "",
>       "pattern": "^(/[^/\\s]+)*$",
>       "title": "Root Path",
>       "type": "string"
>     },
>     "forwarded_allow_ips": {
>       "default": "127.0.0.1",
>       "title": "Forwarded Allow Ips",
>       "type": "string"
>     },
>     "public_url": {
>       "anyOf": [
>         {
>           "type": "string"
>         },
>         {
>           "type": "null"
>         }
>       ],
>       "default": null,
>       "title": "Public Url"
>     },
>     "dashboard_dir": {
>       "anyOf": [
>         {
>           "format": "directory-path",
>           "type": "string"
>         },
>         {
>           "type": "null"
>         }
>       ],
>       "default": null,
>       "title": "Dashboard Dir"
>     },
>     "models_dir": {
>       "default": "/home/runner/work/aurelius-atlas/aurelius-atlas/libs/python/aurelius-atlas-core/aurelius_atlas_core/models",
>       "format": "path",
>       "title": "Models Dir",
>       "type": "string"
>     },
>     "m4i_models_enabled": {
>       "default": true,
>       "title": "M4I Models Enabled",
>       "type": "boolean"
>     },
>     "typedef_refresh_seconds": {
>       "default": 5.0,
>       "minimum": 0,
>       "title": "Typedef Refresh Seconds",
>       "type": "number"
>     },
>     "delete_type": {
>       "default": "soft",
>       "enum": [
>         "soft",
>         "hard"
>       ],
>       "title": "Delete Type",
>       "type": "string"
>     },
>     "delete_type_override": {
>       "default": false,
>       "title": "Delete Type Override",
>       "type": "boolean"
>     },
>     "tasks_enabled": {
>       "default": true,
>       "title": "Tasks Enabled",
>       "type": "boolean"
>     },
>     "task_poll_seconds": {
>       "default": 10.0,
>       "exclusiveMinimum": 0,
>       "title": "Task Poll Seconds",
>       "type": "number"
>     },
>     "embedding_url": {
>       "anyOf": [
>         {
>           "format": "uri",
>           "maxLength": 2083,
>           "minLength": 1,
>           "type": "string"
>         },
>         {
>           "type": "null"
>         }
>       ],
>       "default": null,
>       "title": "Embedding Url"
>     },
>     "embedding_model": {
>       "default": "intfloat/multilingual-e5-small",
>       "title": "Embedding Model",
>       "type": "string"
>     },
>     "embedding_dimensions": {
>       "default": 384,
>       "exclusiveMinimum": 0,
>       "title": "Embedding Dimensions",
>       "type": "integer"
>     },
>     "embedding_ca_file": {
>       "anyOf": [
>         {
>           "format": "file-path",
>           "type": "string"
>         },
>         {
>           "type": "null"
>         }
>       ],
>       "default": null,
>       "title": "Embedding Ca File"
>     },
>     "embedding_batch_size": {
>       "default": 32,
>       "exclusiveMinimum": 0,
>       "maximum": 256,
>       "title": "Embedding Batch Size",
>       "type": "integer"
>     },
>     "embedding_poll_seconds": {
>       "default": 10.0,
>       "exclusiveMinimum": 0,
>       "title": "Embedding Poll Seconds",
>       "type": "number"
>     },
>     "app_search_enabled": {
>       "default": true,
>       "title": "App Search Enabled",
>       "type": "boolean"
>     },
>     "app_search_batch_size": {
>       "default": 100,
>       "exclusiveMinimum": 0,
>       "maximum": 1000,
>       "title": "App Search Batch Size",
>       "type": "integer"
>     },
>     "app_search_poll_seconds": {
>       "default": 10.0,
>       "exclusiveMinimum": 0,
>       "title": "App Search Poll Seconds",
>       "type": "number"
>     },
>     "app_search_answer_seconds": {
>       "default": 5.0,
>       "minimum": 0,
>       "title": "App Search Answer Seconds",
>       "type": "number"
>     },
>     "app_search_settle_seconds": {
>       "default": 0.5,
>       "minimum": 0,
>       "title": "App Search Settle Seconds",
>       "type": "number"
>     },
>     "hybrid_vector_weight": {
>       "default": 10.0,
>       "minimum": 0,
>       "title": "Hybrid Vector Weight",
>       "type": "number"
>     },
>     "import_folder": {
>       "anyOf": [
>         {
>           "format": "path",
>           "type": "string"
>         },
>         {
>           "type": "null"
>         }
>       ],
>       "default": null,
>       "title": "Import Folder"
>     },
>     "upload_max_bytes": {
>       "default": 268435456,
>       "exclusiveMinimum": 0,
>       "title": "Upload Max Bytes",
>       "type": "integer"
>     },
>     "cluster_name": {
>       "default": "default",
>       "title": "Cluster Name",
>       "type": "string"
>     },
>     "lineage_on_demand_enabled": {
>       "default": false,
>       "title": "Lineage On Demand Enabled",
>       "type": "boolean"
>     },
>     "lineage_on_demand_default_node_count": {
>       "default": 3,
>       "minimum": 1,
>       "title": "Lineage On Demand Default Node Count",
>       "type": "integer"
>     },
>     "lineage_max_node_count": {
>       "default": 9000,
>       "minimum": 1,
>       "title": "Lineage Max Node Count",
>       "type": "integer"
>     },
>     "metrics_persist_interval_minutes": {
>       "default": 60,
>       "minimum": 0,
>       "title": "Metrics Persist Interval Minutes",
>       "type": "integer"
>     },
>     "metrics_ttl_hours": {
>       "default": 336,
>       "minimum": 1,
>       "title": "Metrics Ttl Hours",
>       "type": "integer"
>     },
>     "audit_aging_enabled": {
>       "default": false,
>       "title": "Audit Aging Enabled",
>       "type": "boolean"
>     },
>     "audit_default_ageout_enabled": {
>       "default": true,
>       "title": "Audit Default Ageout Enabled",
>       "type": "boolean"
>     },
>     "audit_default_ageout_ttl_in_days": {
>       "default": 90,
>       "title": "Audit Default Ageout Ttl In Days",
>       "type": "integer"
>     },
>     "audit_default_ageout_count": {
>       "default": 0,
>       "title": "Audit Default Ageout Count",
>       "type": "integer"
>     },
>     "audit_default_ageout_ignore_ttl": {
>       "default": false,
>       "title": "Audit Default Ageout Ignore Ttl",
>       "type": "boolean"
>     },
>     "audit_custom_ageout_ttl_in_days": {
>       "default": 0,
>       "title": "Audit Custom Ageout Ttl In Days",
>       "type": "integer"
>     },
>     "audit_custom_ageout_count": {
>       "default": 0,
>       "title": "Audit Custom Ageout Count",
>       "type": "integer"
>     },
>     "audit_custom_ageout_entity_types": {
>       "anyOf": [
>         {
>           "type": "string"
>         },
>         {
>           "type": "null"
>         }
>       ],
>       "default": null,
>       "title": "Audit Custom Ageout Entity Types"
>     },
>     "audit_custom_ageout_action_types": {
>       "anyOf": [
>         {
>           "type": "string"
>         },
>         {
>           "type": "null"
>         }
>       ],
>       "default": null,
>       "title": "Audit Custom Ageout Action Types"
>     },
>     "audit_sweep_out_enabled": {
>       "default": false,
>       "title": "Audit Sweep Out Enabled",
>       "type": "boolean"
>     },
>     "audit_sweep_out_entity_types": {
>       "anyOf": [
>         {
>           "type": "string"
>         },
>         {
>           "type": "null"
>         }
>       ],
>       "default": null,
>       "title": "Audit Sweep Out Entity Types"
>     },
>     "audit_sweep_out_action_types": {
>       "anyOf": [
>         {
>           "type": "string"
>         },
>         {
>           "type": "null"
>         }
>       ],
>       "default": null,
>       "title": "Audit Sweep Out Action Types"
>     },
>     "audit_create_events_ageout_allowed": {
>       "default": false,
>       "title": "Audit Create Events Ageout Allowed",
>       "type": "boolean"
>     },
>     "audit_aging_subtypes_included": {
>       "default": true,
>       "title": "Audit Aging Subtypes Included",
>       "type": "boolean"
>     },
>     "audit_min_ttl_to_maintain": {
>       "default": 7,
>       "title": "Audit Min Ttl To Maintain",
>       "type": "integer"
>     },
>     "audit_min_count_to_maintain": {
>       "default": 50,
>       "title": "Audit Min Count To Maintain",
>       "type": "integer"
>     },
>     "audit_reduction_max_pending_tasks": {
>       "default": 50,
>       "title": "Audit Reduction Max Pending Tasks",
>       "type": "integer"
>     },
>     "audit_aging_scheduler_frequency_in_days": {
>       "default": 30,
>       "title": "Audit Aging Scheduler Frequency In Days",
>       "type": "integer"
>     },
>     "audit_aging_scheduler_initial_delay_in_min": {
>       "default": 1,
>       "title": "Audit Aging Scheduler Initial Delay In Min",
>       "type": "integer"
>     },
>     "snapshot_enabled": {
>       "default": false,
>       "title": "Snapshot Enabled",
>       "type": "boolean"
>     },
>     "snapshot_schedule": {
>       "default": "0 0 * * * ?",
>       "title": "Snapshot Schedule",
>       "type": "string"
>     },
>     "snapshot_retention": {
>       "default": "7d",
>       "title": "Snapshot Retention",
>       "type": "string"
>     },
>     "snapshot_check_minutes": {
>       "default": 15,
>       "minimum": 1,
>       "title": "Snapshot Check Minutes",
>       "type": "integer"
>     },
>     "revision": {
>       "default": "UNKNOWN",
>       "title": "Revision",
>       "type": "string"
>     },
>     "otel_token_url": {
>       "anyOf": [
>         {
>           "format": "uri",
>           "maxLength": 2083,
>           "minLength": 1,
>           "type": "string"
>         },
>         {
>           "type": "null"
>         }
>       ],
>       "default": null,
>       "title": "Otel Token Url"
>     },
>     "otel_client_id": {
>       "default": "otel-atlas-server",
>       "title": "Otel Client Id",
>       "type": "string"
>     },
>     "otel_client_secret": {
>       "anyOf": [
>         {
>           "format": "password",
>           "type": "string",
>           "writeOnly": true
>         },
>         {
>           "type": "null"
>         }
>       ],
>       "default": null,
>       "title": "Otel Client Secret"
>     },
>     "otel_endpoint": {
>       "default": "https://localhost:4319",
>       "title": "Otel Endpoint",
>       "type": "string"
>     },
>     "otel_ca_file": {
>       "anyOf": [
>         {
>           "format": "file-path",
>           "type": "string"
>         },
>         {
>           "type": "null"
>         }
>       ],
>       "default": null,
>       "title": "Otel Ca File"
>     },
>     "auth_server_url": {
>       "format": "uri",
>       "maxLength": 2083,
>       "minLength": 1,
>       "title": "Auth Server Url",
>       "type": "string"
>     },
>     "auth_realm": {
>       "default": "master",
>       "title": "Auth Realm",
>       "type": "string"
>     },
>     "auth_client_id": {
>       "default": "aurelius-atlas-server",
>       "title": "Auth Client Id",
>       "type": "string"
>     },
>     "auth_client_secret": {
>       "format": "password",
>       "title": "Auth Client Secret",
>       "type": "string",
>       "writeOnly": true
>     },
>     "auth_audiences": {
>       "items": {
>         "type": "string"
>       },
>       "title": "Auth Audiences",
>       "type": "array"
>     },
>     "auth_principal_claim": {
>       "default": "preferred_username",
>       "title": "Auth Principal Claim",
>       "type": "string"
>     },
>     "auth_groups_claim": {
>       "default": "groups",
>       "title": "Auth Groups Claim",
>       "type": "string"
>     },
>     "auth_ca_file": {
>       "anyOf": [
>         {
>           "format": "file-path",
>           "type": "string"
>         },
>         {
>           "type": "null"
>         }
>       ],
>       "default": null,
>       "title": "Auth Ca File"
>     },
>     "session_timeout_seconds": {
>       "default": 3600,
>       "exclusiveMinimum": 0,
>       "title": "Session Timeout Seconds",
>       "type": "integer"
>     },
>     "auth_organization_claim": {
>       "default": "organization",
>       "title": "Auth Organization Claim",
>       "type": "string"
>     },
>     "tenancy_enabled": {
>       "default": false,
>       "title": "Tenancy Enabled",
>       "type": "boolean"
>     },
>     "tenancy_operator_organization": {
>       "default": "operators",
>       "title": "Tenancy Operator Organization",
>       "type": "string"
>     },
>     "tenancy_operator_role": {
>       "default": "atlas-operator",
>       "title": "Tenancy Operator Role",
>       "type": "string"
>     },
>     "tenancy_refresh_seconds": {
>       "default": 30,
>       "minimum": 0,
>       "title": "Tenancy Refresh Seconds",
>       "type": "number"
>     },
>     "tenancy_admin_client_id": {
>       "default": "aurelius-atlas-provisioning",
>       "title": "Tenancy Admin Client Id",
>       "type": "string"
>     },
>     "tenancy_admin_client_secret": {
>       "anyOf": [
>         {
>           "format": "password",
>           "type": "string",
>           "writeOnly": true
>         },
>         {
>           "type": "null"
>         }
>       ],
>       "default": null,
>       "title": "Tenancy Admin Client Secret"
>     },
>     "grafana_url": {
>       "anyOf": [
>         {
>           "type": "string"
>         },
>         {
>           "type": "null"
>         }
>       ],
>       "default": null,
>       "title": "Grafana Url"
>     },
>     "grafana_public_url": {
>       "anyOf": [
>         {
>           "type": "string"
>         },
>         {
>           "type": "null"
>         }
>       ],
>       "default": null,
>       "title": "Grafana Public Url"
>     },
>     "grafana_admin_user": {
>       "default": "admin",
>       "title": "Grafana Admin User",
>       "type": "string"
>     },
>     "grafana_admin_password": {
>       "anyOf": [
>         {
>           "format": "password",
>           "type": "string",
>           "writeOnly": true
>         },
>         {
>           "type": "null"
>         }
>       ],
>       "default": null,
>       "title": "Grafana Admin Password"
>     },
>     "sample_dir": {
>       "anyOf": [
>         {
>           "format": "path",
>           "type": "string"
>         },
>         {
>           "type": "null"
>         }
>       ],
>       "default": null,
>       "title": "Sample Dir"
>     },
>     "resource_urls": {
>       "items": {
>         "format": "uri",
>         "maxLength": 2083,
>         "minLength": 1,
>         "type": "string"
>       },
>       "title": "Resource Urls",
>       "type": "array"
>     }
>   },
>   "required": [
>     "elasticsearch_hosts",
>     "elasticsearch_password",
>     "elasticsearch_ca_certs",
>     "tls_cert_file",
>     "tls_key_file",
>     "auth_server_url",
>     "auth_client_secret"
>   ],
>   "title": "ServerSettings",
>   "type": "object"
> }
> ```
>
> Fields:
>
> - **`elasticsearch_hosts`** ( `list[HttpUrl]` , default: *required* ) –
>
>   Base URLs of the Elasticsearch nodes, as a JSON list: `["https://localhost:9200"]`.
> - **`elasticsearch_username`** ( `str` , default: `'elastic'` ) –
>
>   User for the store.
> - **`elasticsearch_password`** ( `SecretStr` , default: *required* ) –
>
>   Password for the store; never shown in logs.
> - **`elasticsearch_ca_certs`** ( `FilePath` , default: *required* ) –
>
>   PEM file with the certificate authority of the Elasticsearch server certificate.
> - **`snapshot_location`** ( `str` , default: `'aurelius-atlas'` ) –
>
>   The repository's directory, below the store's `path.repo` (SNP-01).
> - **`host`** ( `str` , default: `'localhost'` ) –
>
>   The interface to listen on; the container image sets `0.0.0.0`.
> - **`port`** ( `int` , default: `DEFAULT_PORT` ) –
>
>   The port to listen on (SRV-03).
> - **`log_level`** ( `LogLevel` , default: `'info'` ) –
>
>   The lowest level of log record the server and uvicorn emit.
> - **`environment`** ( `Literal['production', 'development']` , default: `'production'` ) –
>
>   What the server runs in: the image ships production; the dev arrangement sets development in `.env`, which turns on the dev-only surfaces (`is_development`).
> - **`tls_cert_file`** ( `FilePath` , default: *required* ) –
>
>   PEM certificate to serve HTTPS with (SRV-06, DD-234): required — the server never serves plaintext, the way the store's password is required (SRV-01, SRV-02).
> - **`tls_key_file`** ( `FilePath` , default: *required* ) –
>
>   PEM private key of `tls_cert_file` (SRV-06).
> - **`hsts_enabled`** ( `bool` , default: `True` ) –
>
>   Whether responses carry `Strict-Transport-Security` (SRV-08, DD-236). The image ships True; the dev arrangement turns it off so a browser that visited the mkcert server is not pinned to HTTPS on the plaintext dev surfaces (ADR 039's named relaxations).
> - **`root_path`** ( `str` , default: `''` ) –
>
>   The path a proxy serves the server under, such as `/atlas2`, passed to uvicorn: the server's redirects and its sign-in's return lead there; empty serves it at the root (PFX-01, DD-363).
> - **`forwarded_allow_ips`** ( `str` , default: `'127.0.0.1'` ) –
>
>   Which peers may rewrite the client address through `X-Forwarded-For` (SRV-10, DD-238), passed to uvicorn. The default trusts only the loopback; behind a proxy the arrangement names the proxy network, so the access log and OTel peer attributes key on the browser's address, not the proxy's. The rate limit itself lives at the webapp's nginx edge, not here (SRV-09, DD-238).
> - **`public_url`** ( `str | None` , default: `None` ) –
>
>   The public base URL of the server, such as `https://atlas.example:9000`; when set, the OIDC redirect URIs are built from it instead of the request's `Host` header, preventing Host header injection. When unset, the request's base URL is used (the default, which trusts the proxy to set `Host` correctly).
> - **`dashboard_dir`** ( `DirectoryPath | None` , default: `None` ) –
>
>   The built dashboards: `dashboardv2` at its root and `dashboardv3` in `n/`; None serves the API only (DSH-04).
> - **`models_dir`** ( `Path` , default: `BUILTIN_MODELS_DIR` ) –
>
>   The models loaded at start-up: by default `addons/models` of Apache Atlas 2.4.0; a missing directory loads none (MDL-01, MDL-16, DD-032).
> - **`m4i_models_enabled`** ( `bool` , default: `True` ) –
>
>   Whether the m4i data dictionary types are loaded at start-up too, after `models_dir`; off loads none and leaves those stored as they are (MDD-01, MDD-03, ADR 058).
> - **`typedef_refresh_seconds`** ( `float` , default: `5.0` ) –
>
>   How long the server answers from its type registry before it checks for another process's type change (TDS-13, DD-029).
> - **`delete_type`** ( `Literal['soft', 'hard']` , default: `'soft'` ) –
>
>   How entities are deleted unless a request chooses: `atlas.DeleteHandlerV1.impl` (EDL-04, DD-059).
> - **`delete_type_override`** ( `bool` , default: `False` ) –
>
>   Whether a request's `deleteType` chooses: `atlas.rest.enable.delete.type.override` (EDL-04, DD-059).
> - **`tasks_enabled`** ( `bool` , default: `True` ) –
>
>   Whether propagation is deferred to tasks a worker runs after the request: `atlas.tasks.enabled` (TSK-02, DD-081).
> - **`task_poll_seconds`** ( `float` , default: `10.0` ) –
>
>   How often the worker looks for tasks other processes recorded or left behind (DD-080).
> - **`embedding_url`** ( `HttpUrl | None` , default: `None` ) –
>
>   The base of an OpenAI-compatible embeddings API, as the embedder of 11.2 serves one; unset, embedding is off: no vectors are mapped or computed (VEC-08, ADR 059).
> - **`embedding_model`** ( `str` , default: `'intfloat/multilingual-e5-small'` ) –
>
>   The model the embeddings are computed with, sent with every request and recorded with each embedding.
> - **`embedding_dimensions`** ( `int` , default: `384` ) –
>
>   The model's vectors' dimensions, as the entity index maps them (VEC-03, DD-438).
> - **`embedding_ca_file`** ( `FilePath | None` , default: `None` ) –
>
>   PEM CA verifying the embedder's TLS; unset uses the system trust store.
> - **`embedding_batch_size`** ( `int` , default: `32` ) –
>
>   Entities per page of the indexer and per request to the embedder, which takes 256 at most (EMB-01).
> - **`embedding_poll_seconds`** ( `float` , default: `10.0` ) –
>
>   How often the indexer looks for entities without a current embedding (VEC-07, DD-436).
> - **`app_search_enabled`** ( `bool` , default: `True` ) –
>
>   Whether the server keeps the original webapp's App Search documents up to date in the background (ASU-06, LAS-10, DD-521).
> - **`app_search_batch_size`** ( `int` , default: `100` ) –
>
>   Entities, and relationships, per page of the App Search indexer (ASD-04).
> - **`app_search_poll_seconds`** ( `float` , default: `10.0` ) –
>
>   How often, at the latest, the App Search indexer looks for missing and stale documents (ASU-02, ASU-06): a write wakes it sooner (ASU-07).
> - **`app_search_answer_seconds`** ( `float` , default: `5.0` ) –
>
>   How long a writing request waits for its App Search documents before it answers; 0 doesn't wait (ASU-08, DD-679).
> - **`app_search_settle_seconds`** ( `float` , default: `0.5` ) –
>
>   How long the App Search indexer waits after a write wakes it, so a burst of writes lands in one round (ASU-07, DD-678).
> - **`hybrid_vector_weight`** ( `float` , default: `10.0` ) –
>
>   What 11.4's hybrid search multiplies an entity's vector score by before adding its text score (SBM-03, DD-442). The search door's hybrid mode ranks by the tenant's factors instead (HYB-09, DD-1066).
> - **`import_folder`** ( `Path | None` , default: `None` ) –
>
>   The one folder `admin/importfile` reads export ZIPs from; none refuses every file (IMS-06, DV-125).
> - **`upload_max_bytes`** ( `int` , default: `256 * 1024 * 1024` ) –
>
>   The most bytes an upload's file may hold before `PAYLOAD_TOO_LARGE` refuses it: the import ZIP and the bulk import CSV or Excel alike (SRV-12, DD-708). The webapp's nginx edge lets a request of up to 1 GiB through, so an operator who raises this past 256 MiB raises `client_max_body_size` there too.
> - **`cluster_name`** ( `str` , default: `'default'` ) –
>
>   The cluster an export says it comes from: `atlas.metadata.namespace`, else `atlas.cluster.name` (EXP-06).
> - **`lineage_on_demand_enabled`** ( `bool` , default: `False` ) –
>
>   Whether `POST v2/lineage/{guid}` answers lineage on demand: `atlas.lineage.on.demand.enabled` (LIN-06).
> - **`lineage_on_demand_default_node_count`** ( `int` , default: `3` ) –
>
>   The relations each way lineage on demand takes by default: `atlas.lineage.on.demand.default.node.count` (LIN-06).
> - **`lineage_max_node_count`** ( `int` , default: `9000` ) –
>
>   The relations past which lineage adds none (at most 9,000): `atlas.lineage.max.node.count` (LIN-04).
> - **`metrics_persist_interval_minutes`** ( `int` , default: `60` ) –
>
>   How often the metrics are stored, in minutes on their multiples since the epoch; 0 stores none: `atlas.metrics.persist.schedule` (MHS-05, DV-137).
> - **`metrics_ttl_hours`** ( `int` , default: `336` ) –
>
>   How long a stored metric is kept: `atlas.metrics.ttl.hours` (MHS-01, MHS-05).
> - **`audit_aging_enabled`** ( `bool` , default: `False` ) –
>
>   Whether the entity audits age out on a schedule, and `admin/audits/ageout?useAuditConfig` ages them: `atlas.audit.aging.enabled` (AGE-02, AGE-05).
> - **`audit_default_ageout_enabled`** ( `bool` , default: `True` ) –
>
>   `atlas.audit.default.ageout.enabled`: the default aging, of the types no other aging names (AGE-02).
> - **`audit_default_ageout_ttl_in_days`** ( `int` , default: `90` ) –
>
>   `atlas.audit.default.ageout.ttl.in.days`: at least `audit_min_ttl_to_maintain` (AGE-02).
> - **`audit_default_ageout_count`** ( `int` , default: `0` ) –
>
>   `atlas.audit.default.ageout.count`: the newest audits each entity keeps; 0 for no count (AGE-02).
> - **`audit_default_ageout_ignore_ttl`** ( `bool` , default: `False` ) –
>
>   `atlas.audit.default.ageout.ignore.ttl`: the default aging by count alone (AGE-02).
> - **`audit_custom_ageout_ttl_in_days`** ( `int` , default: `0` ) –
>
>   `atlas.audit.custom.ageout.ttl.in.days` (AGE-02).
> - **`audit_custom_ageout_count`** ( `int` , default: `0` ) –
>
>   `atlas.audit.custom.ageout.count` (AGE-02).
> - **`audit_custom_ageout_entity_types`** ( `str | None` , default: `None` ) –
>
>   `atlas.audit.custom.ageout.entity.types`: comma-separated, `<prefix>*` for all that start so (AGE-02).
> - **`audit_custom_ageout_action_types`** ( `str | None` , default: `None` ) –
>
>   `atlas.audit.custom.ageout.action.types`: comma-separated action names or prefixes (AGE-02).
> - **`audit_sweep_out_enabled`** ( `bool` , default: `False` ) –
>
>   `atlas.audit.sweep.out.enabled`: every audit of the sweep's types and actions removed (AGE-02).
> - **`audit_sweep_out_entity_types`** ( `str | None` , default: `None` ) –
>
>   `atlas.audit.sweep.out.entity.types` (AGE-02).
> - **`audit_sweep_out_action_types`** ( `str | None` , default: `None` ) –
>
>   `atlas.audit.sweep.out.action.types` (AGE-02).
> - **`audit_create_events_ageout_allowed`** ( `bool` , default: `False` ) –
>
>   `atlas.audit.create.events.ageout.allowed`: creations may age out too (AGE-04).
> - **`audit_aging_subtypes_included`** ( `bool` , default: `True` ) –
>
>   `atlas.audit.aging.subtypes.included`: an aging's types take their sub types (AGE-04).
> - **`audit_min_ttl_to_maintain`** ( `int` , default: `7` ) –
>
>   `atlas.audit.min.ttl.to.maintain`: the least TTL, in days, an aging may have (AGE-02).
> - **`audit_min_count_to_maintain`** ( `int` , default: `50` ) –
>
>   `atlas.audit.min.count.to.maintain`: the least count an aging may keep (AGE-02).
> - **`audit_reduction_max_pending_tasks`** ( `int` , default: `50` ) –
>
>   `atlas.audit.reduction.max.pending.tasks`: past it no aging is queued (AGE-03).
> - **`audit_aging_scheduler_frequency_in_days`** ( `int` , default: `30` ) –
>
>   `atlas.audit.aging.scheduler.frequency.in.days`: at least 1 (AGE-05).
> - **`audit_aging_scheduler_initial_delay_in_min`** ( `int` , default: `1` ) –
>
>   `atlas.audit.aging.scheduler.initial.delay.in.min`: at least 1 (AGE-05).
> - **`snapshot_enabled`** ( `bool` , default: `False` ) –
>
>   Whether the server puts the store's snapshot policy at start and watches its runs (SNP-01 to SNP-03). The chart turns it on; the dev store's data is disposable.
> - **`snapshot_schedule`** ( `str` , default: `'0 0 * * * ?'` ) –
>
>   When a snapshot is taken, as an Elasticsearch cron expression in UTC: every hour on the hour (SNP-02).
> - **`snapshot_retention`** ( `str` , default: `'7d'` ) –
>
>   How long a snapshot is kept, as an Elasticsearch time unit (SNP-02).
> - **`snapshot_check_minutes`** ( `int` , default: `15` ) –
>
>   How often the server reads how the policy's last runs went (SNP-03).
> - **`revision`** ( `str` , default: `'UNKNOWN'` ) –
>
>   The source revision the server was built from, reported by `admin/version` (ADM-01).
> - **`otel_token_url`** ( `HttpUrl | None` , default: `None` ) –
>
>   The issuer's token endpoint for the OTLP ingest credential (7.18, DD-196): with `otel_client_secret` set, the server exports OTLP through the app-owned pipeline (the collector's per-service leg accepts only client-credentials JWTs); unset, the server exports no OTLP (console only). The OTel env vars (`OTEL_EXPORTER_OTLP_*`) are deliberately not read: the 60s dev token cannot ride a static header (DD-196).
> - **`otel_client_id`** ( `str` , default: `'otel-atlas-server'` ) –
>
>   The ingest realm client the server mints for (7.18, DD-196).
> - **`otel_client_secret`** ( `SecretStr | None` , default: `None` ) –
>
>   The secret of `otel_client_id`; never shown in logs.
> - **`otel_endpoint`** ( `str` , default: `'https://localhost:4319'` ) –
>
>   The collector's per-service-leg HTTP base for the OTLP export (7.18, DD-196); the dev compose overrides with the service DNS name.
> - **`otel_ca_file`** ( `FilePath | None` , default: `None` ) –
>
>   PEM CA verifying the collector's TLS for the OTLP export; unset uses the system trust store (the dev stack's mkcert CA is not system-wide).
> - **`auth_server_url`** ( `HttpUrl` , default: *required* ) –
>
>   The identity provider's root (Keycloak), which tokens are verified against and browsers sign in at (AUT-02, AUT-05; ADR 007).
> - **`auth_realm`** ( `str` , default: `'master'` ) –
>
>   The realm the tokens are issued from.
> - **`auth_client_id`** ( `str` , default: `'aurelius-atlas-server'` ) –
>
>   The server's confidential client: browsers sign in with it, and its tokens are accepted (AUT-05).
> - **`auth_client_secret`** ( `SecretStr` , default: *required* ) –
>
>   The secret of `auth_client_id`; never shown in logs.
> - **`auth_audiences`** ( `list[str]` , default: *required* ) –
>
>   Further clients whose tokens the server accepts: the webapp's, which the auxiliary APIs forward (AUT-02, AUT-10).
> - **`auth_principal_claim`** ( `str` , default: `'preferred_username'` ) –
>
>   The claim a user's name is read from: Atlas's Keycloak `principal-attribute` (AUT-03, DD-250).
> - **`auth_groups_claim`** ( `str` , default: `'groups'` ) –
>
>   The claim a user's groups are read from, else the realm roles: `atlas.authentication.method.keycloak .groups_claim` (AUT-03).
> - **`auth_ca_file`** ( `FilePath | None` , default: `None` ) –
>
>   PEM CA verifying the provider's TLS; unset uses the system trust store.
> - **`session_timeout_seconds`** ( `int` , default: `3600` ) –
>
>   How long a browser session lasts unused: Atlas's `web.xml` session timeout, 60 minutes (AUT-06).
> - **`auth_organization_claim`** ( `str` , default: `'organization'` ) –
>
>   The claim a token names its organizations in, as Keycloak's `organization` scope writes it (TEN-02).
> - **`tenancy_enabled`** ( `bool` , default: `False` ) –
>
>   Whether a request acts in the one organization its token names (TEN-01, TEN-03). Off by default, and not to be turned on before each tenant has its own stores (DD-566).
> - **`tenancy_operator_organization`** ( `str` , default: `'operators'` ) –
>
>   The organization whose members run the platform; always provisioned (TEN-04, DD-567).
> - **`tenancy_operator_role`** ( `str` , default: `'atlas-operator'` ) –
>
>   The realm role that marks an operator, who holds at most `atlas-read` in other tenants (TEN-06).
> - **`tenancy_refresh_seconds`** ( `float` , default: `30` ) –
>
>   How long the server serves its last read of the tenants index before it reads it again, and how long `provisioning remove` waits before it deletes a tenant's indices (TPR-05, TPR-07, DD-575).
> - **`tenancy_admin_client_id`** ( `str` , default: `'aurelius-atlas-provisioning'` ) –
>
>   The client the provisioning command reaches the realm's admin API as (TRM-01, DD-600).
> - **`tenancy_admin_client_secret`** ( `SecretStr | None` , default: `None` ) –
>
>   Its secret; unset, the command leaves the realm as it is (TRM-01, DD-603).
> - **`grafana_url`** ( `str | None` , default: `None` ) –
>
>   Grafana's API, which the tenant command keeps each tenant's organization in; none leaves Grafana alone (TGF-11, TGF-12).
> - **`grafana_public_url`** ( `str | None` , default: `None` ) –
>
>   Grafana's address as the browser reaches it, for the tenant's dashboards link; none, no link (TDL-05).
> - **`grafana_admin_user`** ( `str` , default: `'admin'` ) –
>
>   Grafana's local administrator, as whom the command calls its API (TGF-12).
> - **`grafana_admin_password`** ( `SecretStr | None` , default: `None` ) –
>
>   Its password; unset, the command leaves Grafana alone (TGF-11).
> - **`sample_dir`** ( `Path | None` , default: `None` ) –
>
>   The folder of the samples `provisioning add --sample <name>` imports, `<name>.zip` each; none offers no sample (TAD-02, TAD-10).
> - **`resource_urls`** ( `list[HttpUrl]` , default: *required* ) –
>
>   The public REST API URLs, the fallback first (AUT-14, DD-1065): a JSON list in the environment, `https` only, without userinfo, a query or fragment, and at most one URL per host. Empty disables discovery.
>
> Validators:
>
> - `_https_resources`
>
> ### app\_search\_answer\_seconds
>
> ```
> app_search_answer_seconds: float = 5.0
> ```
>
> How long a writing request waits for its App Search documents before it answers; 0 doesn't wait (ASU-08, DD-679).
>
> ### app\_search\_batch\_size
>
> ```
> app_search_batch_size: int = 100
> ```
>
> Entities, and relationships, per page of the App Search indexer (ASD-04).
>
> ### app\_search\_enabled
>
> ```
> app_search_enabled: bool = True
> ```
>
> Whether the server keeps the original webapp's App Search documents up to date in the background (ASU-06, LAS-10, DD-521).
>
> ### app\_search\_poll\_seconds
>
> ```
> app_search_poll_seconds: float = 10.0
> ```
>
> How often, at the latest, the App Search indexer looks for missing and stale documents (ASU-02, ASU-06): a write wakes it sooner (ASU-07).
>
> ### app\_search\_settle\_seconds
>
> ```
> app_search_settle_seconds: float = 0.5
> ```
>
> How long the App Search indexer waits after a write wakes it, so a burst of writes lands in one round (ASU-07, DD-678).
>
> ### audit\_aging\_enabled
>
> ```
> audit_aging_enabled: bool = False
> ```
>
> Whether the entity audits age out on a schedule, and `admin/audits/ageout?useAuditConfig` ages them: `atlas.audit.aging.enabled` (AGE-02, AGE-05).
>
> ### audit\_aging\_scheduler\_frequency\_in\_days
>
> ```
> audit_aging_scheduler_frequency_in_days: int = 30
> ```
>
> `atlas.audit.aging.scheduler.frequency.in.days`: at least 1 (AGE-05).
>
> ### audit\_aging\_scheduler\_initial\_delay\_in\_min
>
> ```
> audit_aging_scheduler_initial_delay_in_min: int = 1
> ```
>
> `atlas.audit.aging.scheduler.initial.delay.in.min`: at least 1 (AGE-05).
>
> ### audit\_aging\_subtypes\_included
>
> ```
> audit_aging_subtypes_included: bool = True
> ```
>
> `atlas.audit.aging.subtypes.included`: an aging's types take their sub types (AGE-04).
>
> ### audit\_create\_events\_ageout\_allowed
>
> ```
> audit_create_events_ageout_allowed: bool = False
> ```
>
> `atlas.audit.create.events.ageout.allowed`: creations may age out too (AGE-04).
>
> ### audit\_custom\_ageout\_action\_types
>
> ```
> audit_custom_ageout_action_types: str | None = None
> ```
>
> `atlas.audit.custom.ageout.action.types`: comma-separated action names or prefixes (AGE-02).
>
> ### audit\_custom\_ageout\_count
>
> ```
> audit_custom_ageout_count: int = 0
> ```
>
> `atlas.audit.custom.ageout.count` (AGE-02).
>
> ### audit\_custom\_ageout\_entity\_types
>
> ```
> audit_custom_ageout_entity_types: str | None = None
> ```
>
> `atlas.audit.custom.ageout.entity.types`: comma-separated, `<prefix>*` for all that start so (AGE-02).
>
> ### audit\_custom\_ageout\_ttl\_in\_days
>
> ```
> audit_custom_ageout_ttl_in_days: int = 0
> ```
>
> `atlas.audit.custom.ageout.ttl.in.days` (AGE-02).
>
> ### audit\_default\_ageout\_count
>
> ```
> audit_default_ageout_count: int = 0
> ```
>
> `atlas.audit.default.ageout.count`: the newest audits each entity keeps; 0 for no count (AGE-02).
>
> ### audit\_default\_ageout\_enabled
>
> ```
> audit_default_ageout_enabled: bool = True
> ```
>
> `atlas.audit.default.ageout.enabled`: the default aging, of the types no other aging names (AGE-02).
>
> ### audit\_default\_ageout\_ignore\_ttl
>
> ```
> audit_default_ageout_ignore_ttl: bool = False
> ```
>
> `atlas.audit.default.ageout.ignore.ttl`: the default aging by count alone (AGE-02).
>
> ### audit\_default\_ageout\_ttl\_in\_days
>
> ```
> audit_default_ageout_ttl_in_days: int = 90
> ```
>
> `atlas.audit.default.ageout.ttl.in.days`: at least `audit_min_ttl_to_maintain` (AGE-02).
>
> ### audit\_min\_count\_to\_maintain
>
> ```
> audit_min_count_to_maintain: int = 50
> ```
>
> `atlas.audit.min.count.to.maintain`: the least count an aging may keep (AGE-02).
>
> ### audit\_min\_ttl\_to\_maintain
>
> ```
> audit_min_ttl_to_maintain: int = 7
> ```
>
> `atlas.audit.min.ttl.to.maintain`: the least TTL, in days, an aging may have (AGE-02).
>
> ### audit\_reduction\_max\_pending\_tasks
>
> ```
> audit_reduction_max_pending_tasks: int = 50
> ```
>
> `atlas.audit.reduction.max.pending.tasks`: past it no aging is queued (AGE-03).
>
> ### audit\_sweep\_out\_action\_types
>
> ```
> audit_sweep_out_action_types: str | None = None
> ```
>
> `atlas.audit.sweep.out.action.types` (AGE-02).
>
> ### audit\_sweep\_out\_enabled
>
> ```
> audit_sweep_out_enabled: bool = False
> ```
>
> `atlas.audit.sweep.out.enabled`: every audit of the sweep's types and actions removed (AGE-02).
>
> ### audit\_sweep\_out\_entity\_types
>
> ```
> audit_sweep_out_entity_types: str | None = None
> ```
>
> `atlas.audit.sweep.out.entity.types` (AGE-02).
>
> ### auth\_audiences
>
> ```
> auth_audiences: list[str]
> ```
>
> Further clients whose tokens the server accepts: the webapp's, which the auxiliary APIs forward (AUT-02, AUT-10).
>
> ### auth\_ca\_file
>
> ```
> auth_ca_file: FilePath | None = None
> ```
>
> PEM CA verifying the provider's TLS; unset uses the system trust store.
>
> ### auth\_client\_id
>
> ```
> auth_client_id: str = 'aurelius-atlas-server'
> ```
>
> The server's confidential client: browsers sign in with it, and its tokens are accepted (AUT-05).
>
> ### auth\_client\_secret
>
> ```
> auth_client_secret: SecretStr
> ```
>
> The secret of `auth_client_id`; never shown in logs.
>
> ### auth\_groups\_claim
>
> ```
> auth_groups_claim: str = 'groups'
> ```
>
> The claim a user's groups are read from, else the realm roles: `atlas.authentication.method.keycloak .groups_claim` (AUT-03).
>
> ### auth\_organization\_claim
>
> ```
> auth_organization_claim: str = 'organization'
> ```
>
> The claim a token names its organizations in, as Keycloak's `organization` scope writes it (TEN-02).
>
> ### auth\_principal\_claim
>
> ```
> auth_principal_claim: str = 'preferred_username'
> ```
>
> The claim a user's name is read from: Atlas's Keycloak `principal-attribute` (AUT-03, DD-250).
>
> ### auth\_realm
>
> ```
> auth_realm: str = 'master'
> ```
>
> The realm the tokens are issued from.
>
> ### auth\_server\_url
>
> ```
> auth_server_url: HttpUrl
> ```
>
> The identity provider's root (Keycloak), which tokens are verified against and browsers sign in at (AUT-02, AUT-05; ADR 007).
>
> ### cluster\_name
>
> ```
> cluster_name: str = 'default'
> ```
>
> The cluster an export says it comes from: `atlas.metadata.namespace`, else `atlas.cluster.name` (EXP-06).
>
> ### dashboard\_dir
>
> ```
> dashboard_dir: DirectoryPath | None = None
> ```
>
> The built dashboards: `dashboardv2` at its root and `dashboardv3` in `n/`; None serves the API only (DSH-04).
>
> ### delete\_type
>
> ```
> delete_type: Literal['soft', 'hard'] = 'soft'
> ```
>
> How entities are deleted unless a request chooses: `atlas.DeleteHandlerV1.impl` (EDL-04, DD-059).
>
> ### delete\_type\_override
>
> ```
> delete_type_override: bool = False
> ```
>
> Whether a request's `deleteType` chooses: `atlas.rest.enable.delete.type.override` (EDL-04, DD-059).
>
> ### elasticsearch\_ca\_certs
>
> ```
> elasticsearch_ca_certs: FilePath
> ```
>
> PEM file with the certificate authority of the Elasticsearch server certificate.
>
> ### elasticsearch\_hosts
>
> ```
> elasticsearch_hosts: list[HttpUrl]
> ```
>
> Base URLs of the Elasticsearch nodes, as a JSON list: `["https://localhost:9200"]`.
>
> ### elasticsearch\_password
>
> ```
> elasticsearch_password: SecretStr
> ```
>
> Password for the store; never shown in logs.
>
> ### elasticsearch\_username
>
> ```
> elasticsearch_username: str = 'elastic'
> ```
>
> User for the store.
>
> ### embedding\_batch\_size
>
> ```
> embedding_batch_size: int = 32
> ```
>
> Entities per page of the indexer and per request to the embedder, which takes 256 at most (EMB-01).
>
> ### embedding\_ca\_file
>
> ```
> embedding_ca_file: FilePath | None = None
> ```
>
> PEM CA verifying the embedder's TLS; unset uses the system trust store.
>
> ### embedding\_dimensions
>
> ```
> embedding_dimensions: int = 384
> ```
>
> The model's vectors' dimensions, as the entity index maps them (VEC-03, DD-438).
>
> ### embedding\_model
>
> ```
> embedding_model: str = 'intfloat/multilingual-e5-small'
> ```
>
> The model the embeddings are computed with, sent with every request and recorded with each embedding.
>
> ### embedding\_poll\_seconds
>
> ```
> embedding_poll_seconds: float = 10.0
> ```
>
> How often the indexer looks for entities without a current embedding (VEC-07, DD-436).
>
> ### embedding\_url
>
> ```
> embedding_url: HttpUrl | None = None
> ```
>
> The base of an OpenAI-compatible embeddings API, as the embedder of 11.2 serves one; unset, embedding is off: no vectors are mapped or computed (VEC-08, ADR 059).
>
> ### environment
>
> ```
> environment: Literal['production', 'development'] = 'production'
> ```
>
> What the server runs in: the image ships production; the dev arrangement sets development in `.env`, which turns on the dev-only surfaces (`is_development`).
>
> ### forwarded\_allow\_ips
>
> ```
> forwarded_allow_ips: str = '127.0.0.1'
> ```
>
> Which peers may rewrite the client address through `X-Forwarded-For` (SRV-10, DD-238), passed to uvicorn. The default trusts only the loopback; behind a proxy the arrangement names the proxy network, so the access log and OTel peer attributes key on the browser's address, not the proxy's. The rate limit itself lives at the webapp's nginx edge, not here (SRV-09, DD-238).
>
> ### grafana\_admin\_password
>
> ```
> grafana_admin_password: SecretStr | None = None
> ```
>
> Its password; unset, the command leaves Grafana alone (TGF-11).
>
> ### grafana\_admin\_user
>
> ```
> grafana_admin_user: str = 'admin'
> ```
>
> Grafana's local administrator, as whom the command calls its API (TGF-12).
>
> ### grafana\_public\_url
>
> ```
> grafana_public_url: str | None = None
> ```
>
> Grafana's address as the browser reaches it, for the tenant's dashboards link; none, no link (TDL-05).
>
> ### grafana\_url
>
> ```
> grafana_url: str | None = None
> ```
>
> Grafana's API, which the tenant command keeps each tenant's organization in; none leaves Grafana alone (TGF-11, TGF-12).
>
> ### host
>
> ```
> host: str = 'localhost'
> ```
>
> The interface to listen on; the container image sets `0.0.0.0`.
>
> ### hsts\_enabled
>
> ```
> hsts_enabled: bool = True
> ```
>
> Whether responses carry `Strict-Transport-Security` (SRV-08, DD-236). The image ships True; the dev arrangement turns it off so a browser that visited the mkcert server is not pinned to HTTPS on the plaintext dev surfaces (ADR 039's named relaxations).
>
> ### hybrid\_vector\_weight
>
> ```
> hybrid_vector_weight: float = 10.0
> ```
>
> What 11.4's hybrid search multiplies an entity's vector score by before adding its text score (SBM-03, DD-442). The search door's hybrid mode ranks by the tenant's factors instead (HYB-09, DD-1066).
>
> ### import\_folder
>
> ```
> import_folder: Path | None = None
> ```
>
> The one folder `admin/importfile` reads export ZIPs from; none refuses every file (IMS-06, DV-125).
>
> ### is\_development
>
> ```
> is_development: bool
> ```
>
> Whether `environment` is set to development: the dev-only surfaces answer, production's do not.
>
> ### issuer
>
> ```
> issuer: str
> ```
>
> The realm the verifier accepts tokens from: the one authorization server (AUT-15).
>
> ### lineage\_max\_node\_count
>
> ```
> lineage_max_node_count: int = 9000
> ```
>
> The relations past which lineage adds none (at most 9,000): `atlas.lineage.max.node.count` (LIN-04).
>
> ### lineage\_on\_demand\_default\_node\_count
>
> ```
> lineage_on_demand_default_node_count: int = 3
> ```
>
> The relations each way lineage on demand takes by default: `atlas.lineage.on.demand.default.node.count` (LIN-06).
>
> ### lineage\_on\_demand\_enabled
>
> ```
> lineage_on_demand_enabled: bool = False
> ```
>
> Whether `POST v2/lineage/{guid}` answers lineage on demand: `atlas.lineage.on.demand.enabled` (LIN-06).
>
> ### log\_level
>
> ```
> log_level: LogLevel = 'info'
> ```
>
> The lowest level of log record the server and uvicorn emit.
>
> ### m4i\_models\_enabled
>
> ```
> m4i_models_enabled: bool = True
> ```
>
> Whether the m4i data dictionary types are loaded at start-up too, after `models_dir`; off loads none and leaves those stored as they are (MDD-01, MDD-03, ADR 058).
>
> ### metrics\_persist\_interval\_minutes
>
> ```
> metrics_persist_interval_minutes: int = 60
> ```
>
> How often the metrics are stored, in minutes on their multiples since the epoch; 0 stores none: `atlas.metrics.persist.schedule` (MHS-05, DV-137).
>
> ### metrics\_ttl\_hours
>
> ```
> metrics_ttl_hours: int = 336
> ```
>
> How long a stored metric is kept: `atlas.metrics.ttl.hours` (MHS-01, MHS-05).
>
> ### model\_config
>
> ```
> model_config = SettingsConfigDict(env_prefix=ENV_PREFIX, frozen=True, extra='ignore')
> ```
>
> ### model\_dirs
>
> ```
> model_dirs: list[Path]
> ```
>
> The models directories loaded at start-up, in order (MDD-01).
>
> ### models\_dir
>
> ```
> models_dir: Path = BUILTIN_MODELS_DIR
> ```
>
> The models loaded at start-up: by default `addons/models` of Apache Atlas 2.4.0; a missing directory loads none (MDL-01, MDL-16, DD-032).
>
> ### otel\_ca\_file
>
> ```
> otel_ca_file: FilePath | None = None
> ```
>
> PEM CA verifying the collector's TLS for the OTLP export; unset uses the system trust store (the dev stack's mkcert CA is not system-wide).
>
> ### otel\_client\_id
>
> ```
> otel_client_id: str = 'otel-atlas-server'
> ```
>
> The ingest realm client the server mints for (7.18, DD-196).
>
> ### otel\_client\_secret
>
> ```
> otel_client_secret: SecretStr | None = None
> ```
>
> The secret of `otel_client_id`; never shown in logs.
>
> ### otel\_endpoint
>
> ```
> otel_endpoint: str = 'https://localhost:4319'
> ```
>
> The collector's per-service-leg HTTP base for the OTLP export (7.18, DD-196); the dev compose overrides with the service DNS name.
>
> ### otel\_token\_url
>
> ```
> otel_token_url: HttpUrl | None = None
> ```
>
> The issuer's token endpoint for the OTLP ingest credential (7.18, DD-196): with `otel_client_secret` set, the server exports OTLP through the app-owned pipeline (the collector's per-service leg accepts only client-credentials JWTs); unset, the server exports no OTLP (console only). The OTel env vars (`OTEL_EXPORTER_OTLP_*`) are deliberately not read: the 60s dev token cannot ride a static header (DD-196).
>
> ### port
>
> ```
> port: int = DEFAULT_PORT
> ```
>
> The port to listen on (SRV-03).
>
> ### public\_url
>
> ```
> public_url: str | None = None
> ```
>
> The public base URL of the server, such as `https://atlas.example:9000`; when set, the OIDC redirect URIs are built from it instead of the request's `Host` header, preventing Host header injection. When unset, the request's base URL is used (the default, which trusts the proxy to set `Host` correctly).
>
> ### resource\_urls
>
> ```
> resource_urls: list[HttpUrl]
> ```
>
> The public REST API URLs, the fallback first (AUT-14, DD-1065): a JSON list in the environment, `https` only, without userinfo, a query or fragment, and at most one URL per host. Empty disables discovery.
>
> ### resources
>
> ```
> resources: tuple[str, ...]
> ```
>
> The public URLs as the text a client compares, the fallback first (AUT-14).
>
> ### revision
>
> ```
> revision: str = 'UNKNOWN'
> ```
>
> The source revision the server was built from, reported by `admin/version` (ADM-01).
>
> ### root\_path
>
> ```
> root_path: str = ''
> ```
>
> The path a proxy serves the server under, such as `/atlas2`, passed to uvicorn: the server's redirects and its sign-in's return lead there; empty serves it at the root (PFX-01, DD-363).
>
> ### sample\_dir
>
> ```
> sample_dir: Path | None = None
> ```
>
> The folder of the samples `provisioning add --sample <name>` imports, `<name>.zip` each; none offers no sample (TAD-02, TAD-10).
>
> ### session\_timeout\_seconds
>
> ```
> session_timeout_seconds: int = 3600
> ```
>
> How long a browser session lasts unused: Atlas's `web.xml` session timeout, 60 minutes (AUT-06).
>
> ### snapshot\_check\_minutes
>
> ```
> snapshot_check_minutes: int = 15
> ```
>
> How often the server reads how the policy's last runs went (SNP-03).
>
> ### snapshot\_enabled
>
> ```
> snapshot_enabled: bool = False
> ```
>
> Whether the server puts the store's snapshot policy at start and watches its runs (SNP-01 to SNP-03). The chart turns it on; the dev store's data is disposable.
>
> ### snapshot\_location
>
> ```
> snapshot_location: str = 'aurelius-atlas'
> ```
>
> The repository's directory, below the store's `path.repo` (SNP-01).
>
> ### snapshot\_retention
>
> ```
> snapshot_retention: str = '7d'
> ```
>
> How long a snapshot is kept, as an Elasticsearch time unit (SNP-02).
>
> ### snapshot\_schedule
>
> ```
> snapshot_schedule: str = '0 0 * * * ?'
> ```
>
> When a snapshot is taken, as an Elasticsearch cron expression in UTC: every hour on the hour (SNP-02).
>
> ### task\_poll\_seconds
>
> ```
> task_poll_seconds: float = 10.0
> ```
>
> How often the worker looks for tasks other processes recorded or left behind (DD-080).
>
> ### tasks\_enabled
>
> ```
> tasks_enabled: bool = True
> ```
>
> Whether propagation is deferred to tasks a worker runs after the request: `atlas.tasks.enabled` (TSK-02, DD-081).
>
> ### tenancy\_admin\_client\_id
>
> ```
> tenancy_admin_client_id: str = 'aurelius-atlas-provisioning'
> ```
>
> The client the provisioning command reaches the realm's admin API as (TRM-01, DD-600).
>
> ### tenancy\_admin\_client\_secret
>
> ```
> tenancy_admin_client_secret: SecretStr | None = None
> ```
>
> Its secret; unset, the command leaves the realm as it is (TRM-01, DD-603).
>
> ### tenancy\_enabled
>
> ```
> tenancy_enabled: bool = False
> ```
>
> Whether a request acts in the one organization its token names (TEN-01, TEN-03). Off by default, and not to be turned on before each tenant has its own stores (DD-566).
>
> ### tenancy\_operator\_organization
>
> ```
> tenancy_operator_organization: str = 'operators'
> ```
>
> The organization whose members run the platform; always provisioned (TEN-04, DD-567).
>
> ### tenancy\_operator\_role
>
> ```
> tenancy_operator_role: str = 'atlas-operator'
> ```
>
> The realm role that marks an operator, who holds at most `atlas-read` in other tenants (TEN-06).
>
> ### tenancy\_refresh\_seconds
>
> ```
> tenancy_refresh_seconds: float = 30
> ```
>
> How long the server serves its last read of the tenants index before it reads it again, and how long `provisioning remove` waits before it deletes a tenant's indices (TPR-05, TPR-07, DD-575).
>
> ### tls
>
> ```
> tls: tuple[Path, Path]
> ```
>
> The certificate and key to serve HTTPS with (SRV-03, SRV-06, DD-234).
>
> ### tls\_cert\_file
>
> ```
> tls_cert_file: FilePath
> ```
>
> PEM certificate to serve HTTPS with (SRV-06, DD-234): required — the server never serves plaintext, the way the store's password is required (SRV-01, SRV-02).
>
> ### tls\_key\_file
>
> ```
> tls_key_file: FilePath
> ```
>
> PEM private key of `tls_cert_file` (SRV-06).
>
> ### typedef\_refresh\_seconds
>
> ```
> typedef_refresh_seconds: float = 5.0
> ```
>
> How long the server answers from its type registry before it checks for another process's type change (TDS-13, DD-029).
>
> ### upload\_max\_bytes
>
> ```
> upload_max_bytes: int = 256 * 1024 * 1024
> ```
>
> The most bytes an upload's file may hold before `PAYLOAD_TOO_LARGE` refuses it: the import ZIP and the bulk import CSV or Excel alike (SRV-12, DD-708). The webapp's nginx edge lets a request of up to 1 GiB through, so an operator who raises this past 256 MiB raises `client_max_body_size` there too.
>
> ### audit\_aging\_config
>
> ```
> audit_aging_config() -> AuditAgingConfig
> ```
>
> The `atlas.audit.*` aging settings of the core's aging (AGE-02).
>
> ### snapshot\_policy
>
> ```
> snapshot_policy() -> SnapshotPolicy
> ```
>
> The snapshot policy of the server's indices, every index of `INDEX_PREFIX` (SNP-01, SNP-02).
>
> ### store\_settings
>
> ```
> store_settings() -> StoreSettings
> ```
>
> The settings of the Elasticsearch store.
>
> ### tenancy
>
> ```
> tenancy() -> Tenancy | None
> ```
>
> How tenancy reads a token while `tenancy_enabled`, else None: no request has a tenant (TEN-01). The provisioned tenants come from the tenants index (TPR-07), so none are listed here.

## Design

This section describes the technology-specific details of how the server runs. The properties it must keep are in the architecture: [Configuration Management](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-uv-all-83c917243e/architecture/platform/delivery/configuration-management/index.md>) (ADR 018) and [Components & Interfaces](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-uv-all-83c917243e/architecture/platform/components-and-interfaces/index.md>).

**Settings.** The server reads settings once at start-up into a frozen `ServerSettings`. A validation failure, such as a missing key, bad scheme, or missing TLS material, stops start-up with a message naming the variable (SRV-01, SRV-02, SRV-06). All names carry the `AURELIUS_ATLAS_SERVER_` prefix. A deployment must supply the following values, with no defaults:

| Variable | Purpose |
| --- | --- |
| `..._ELASTICSEARCH_HOSTS` | JSON list of store node URLs, e.g. `["https://es-0:9200"]` — `https` only |
| `..._ELASTICSEARCH_PASSWORD` | Store password — a `SecretStr`, never shown in logs |
| `..._ELASTICSEARCH_CA_CERTS` | PEM CA of the store certificate; the store link is https-only (ADR 039) |
| `..._TLS_CERT_FILE` + `..._TLS_KEY_FILE` | PEM pair for serving HTTPS: both required — the server never serves plaintext (SRV-06, DD-234) |

The following settings have defaults: `HOST` (`0.0.0.0` in the image), `PORT` (21000, Atlas's port, kept so existing clients find the catalogue where Atlas was, ADR 046), `LOG_LEVEL`, `REVISION` (reported by `admin/version`, ADM-01), `HSTS_ENABLED` (true; the dev arrangement sets it false, SRV-08/DD-236), `DASHBOARD_DIR` (None serves the API only, DSH-04), `MODELS_DIR` (default: the vendored Atlas 2.4.0 `addons/models`, MDL-16/DD-032), and `TYPEDEF_REFRESH_SECONDS` (5.0, how long the server answers from its type registry before checking for another process's type change, TDS-13/DD-029).

> [!WARNING]
>
> **The server does not start without TLS material**
>
> `TLS_CERT_FILE` and `TLS_KEY_FILE` are required settings. There is no plaintext mode (SRV-06, DD-234, superseding the both-or-neither rule of SRV-03). A container that mounts no material exits with a message naming the missing variable. This is the design working, not a broken image. The image's `ENV` names where the pair lives (`/certs/server.pem` and `/certs/server-key.pem`, DD-216's stack-owned mount).

**The image** (`apps/aurelius-atlas-server/Dockerfile`: hardened base, runs as `nonroot`) bakes in the production defaults: listen on `0.0.0.0:21000` and serve dashboards from `/application/dashboard`. It also has a liveness healthcheck against `/api/atlas/admin/liveness` over HTTPS, verifying the served certificate (SRV-06). Liveness is the probe a restart decision uses. Readiness also fails while the store is away (DD-016).

**Security headers.** Every answer carries them (SRV-08, DD-236). `security_headers.py` stamps the JSON API with no-store, nosniff, and framing-closed headers and a documents-free CSP. It stamps dashboards with a same-origin CSP (DV-86) and immutable caching on bust-versioned assets, and HSTS when `HSTS_ENABLED`.

**Parity scenarios.** `scenarios/<resource>/*.scenario.yaml` state each expectation as Atlas's own answer. For example, `scenarios/admin/version.scenario.yaml` expects `Version: "2.4.0"`, `Name: apache-atlas`, and the exact content type. Each expectation is cited to the Java source that produces it. Build-varying fields are marked volatile. The two places Aurelius Atlas must answer differently (name and description) carry a `deviations: DV-03` entry. Anything else that differs fails the scenario (ADR 052).

## Documentation

## aurelius\_atlas\_server.app

The FastAPI application: settings, the store's lifetime, error handling and routers (DD-015, DD-016).

Functions:

- **`build_auth`** –

  The token verifier: the provider's tokens for the server's client and the further audiences (AUT-02).
- **`build_oidc`** –

  The server's client at the provider, which browsers sign in with (AUT-05); `tenancy` answers the latest
- **`create_app`** –

  Build the application.
- **`mount_dashboards`** –

  Serve `dashboardv3` at `/n/` and `dashboardv2` at `/` (DSH-01, DSH-02; DD-018).

Attributes:

- **`BRIDGED_LOGGERS`** –

  The loggers whose records the collector receives (OBS-01): the server's, its libraries' and uvicorn's errors.
- **`DASHBOARD_V3_DIR`** –

  Where `dashboardv3` sits in the dashboard directory, and below which path it is served.
- **`LOGGER`** –
- **`NAME`** –
- **`ROUTERS`** –

  Every router the server mounts, in mounting order: the routes it serves and its published spec names (OAS-01).

### BRIDGED\_LOGGERS

```
BRIDGED_LOGGERS = (NAME, 'aurelius_atlas_core', 'aurelius_atlas_store_es', 'uvicorn.error')
```

The loggers whose records the collector receives (OBS-01): the server's, its libraries' and uvicorn's errors.

### DASHBOARD\_V3\_DIR

```
DASHBOARD_V3_DIR = 'n'
```

Where `dashboardv3` sits in the dashboard directory, and below which path it is served.

### LOGGER

```
LOGGER = logging.getLogger(NAME)
```

### NAME

```
NAME = 'aurelius-atlas-server'
```

### ROUTERS

```
ROUTERS = (
    ADMIN,
    TYPES,
    ENTITY,
    RELATIONSHIP,
    DISCOVERY,
    LINEAGE,
    GLOSSARY,
    LOGIN,
    SEARCH_BY_MEANING,
    QUALITY,
    APP_SEARCH,
    VIEW_SEARCH,
    VIEW_ENTITY,
    VIEW_RULE,
    VIEW_TYPES,
    TENANCY,
    SEARCH_RANKING,
    TYPE_ALIASES,
)
```

Every router the server mounts, in mounting order: the routes it serves and its published spec names (OAS-01).

### build\_auth

```
build_auth(settings: ServerSettings, http: Client | None = None) -> KeycloakAuth
```

The token verifier: the provider's tokens for the server's client and the further audiences (AUT-02).

### build\_oidc

```
build_oidc(
    settings: ServerSettings,
    auth: KeycloakAuth,
    http: AsyncClient | None = None,
    *,
    tenancy: Callable[[], Tenancy | None] | None = None,
) -> OidcClient
```

The server's client at the provider, which browsers sign in with (AUT-05); `tenancy` answers the latest provisioned tenants while tenancy is on (TPR-07).

### create\_app

```
create_app(
    settings: ServerSettings,
    store: ElasticsearchStore | None = None,
    *,
    auth: KeycloakAuth | None = None,
    oidc_http: AsyncClient | None = None,
) -> FastAPI
```

Build the application.

Parameters:

- #### **`settings`**

  (`ServerSettings`) –

  The server's settings.
- #### **`store`**

  (`ElasticsearchStore | None`, default: `None` ) –

  The store to use; by default one built from the settings. It is opened when the application starts, which fails when the store cannot be opened (SRV-02), and closed when it stops.
- #### **`auth`**

  (`KeycloakAuth | None`, default: `None` ) –

  The token verifier; by default one for the settings' provider (AUT-02).
- #### **`oidc_http`**

  (`AsyncClient | None`, default: `None` ) –

  The HTTP client the sign-in calls the provider with; by default one of its own (AUT-05).

The type registry is loaded from the stored type definitions when the application starts (TDS-12), then the models are loaded and patched (MDL-16); the entity store's indices are created and interrupted writes recovered (ENS-01, ENS-07), and the audit index (DD-082). With tasks enabled, a worker runs the tasks requests record (TSK-04, DD-080). With snapshots enabled, the store's snapshot policy is put and its runs watched (SNP-01 to SNP-03).

### mount\_dashboards

```
mount_dashboards(app: FastAPI, directory: Path) -> None
```

Serve `dashboardv3` at `/n/` and `dashboardv2` at `/` (DSH-01, DSH-02; DD-018).

Mounted after the API routes, so the API takes precedence (DSH-03).

## aurelius\_atlas\_server.errors

The body Atlas errors are answered with (SRV-04, SRV-05, SRV-07), as `AtlasBaseExceptionMapper` does.

The errors themselves live in `aurelius_atlas_model.errors` (DD-023) and are re-exported here. 5xx bodies are opaque: the cause is logged, and the trace id rides along for correlation (DD-235, DV-85).

Classes:

- **`AtlasJSONResponse`** –

  A JSON response with the Atlas media type (SRV-05), written by Atlas's JSON codec (VAL-01, DD-039).

Functions:

- **`atlas_error_handler`** –

  Answer an `AtlasError` with its status and `{"errorCode", "errorMessage"[, "errorCause"]}` (SRV-04).

Attributes:

- **`ATLAS_JSON_MEDIA_TYPE`** –

  The media type of Atlas JSON responses (`Servlets.JSON_MEDIA_TYPE`).

### ATLAS\_JSON\_MEDIA\_TYPE

```
ATLAS_JSON_MEDIA_TYPE = 'application/json; charset=UTF-8'
```

The media type of Atlas JSON responses (`Servlets.JSON_MEDIA_TYPE`).

### LOGGER

```
LOGGER = logging.getLogger(__name__)
```

### \_\_all\_\_

```
__all__ = ['ATLAS_JSON_MEDIA_TYPE', 'AtlasError', 'AtlasErrorCode', 'AtlasJSONResponse', 'atlas_error_handler']
```

### AtlasJSONResponse

Bases: `JSONResponse`

A JSON response with the Atlas media type (SRV-05), written by Atlas's JSON codec (VAL-01, DD-039).

Methods:

- **`render`** –

  Decimals keep their digits and dates are epoch milliseconds, as Jackson writes them.

Attributes:

- **`media_type`** –

#### media\_type

```
media_type = ATLAS_JSON_MEDIA_TYPE
```

#### render

```
render(content: Any) -> bytes
```

Decimals keep their digits and dates are epoch milliseconds, as Jackson writes them.

### atlas\_error\_handler

```
atlas_error_handler(_request: Request, error: Exception) -> AtlasJSONResponse
```

Answer an `AtlasError` with its status and `{"errorCode", "errorMessage"[, "errorCause"]}` (SRV-04).

A server error (5xx) keeps Atlas's two-field shape and adds the trace id of the request as `requestId` (SRV-07, DD-235): the cause's text goes to the log, never to the wire, so a wrapped store or transport failure cannot leak internals; the id ties the response to the logged stack and the trace. A client error (4xx) echoes the cause as Atlas does (SRV-04) — there the cause is the request's own defect, not server internals.

An error that refuses several problems at once adds `messages`, one text each (AVR-13, DD-588): the Aurelius error shape beside the one `errorMessage` a single refusal has.

## aurelius\_atlas\_server.routes.admin

The admin endpoints of `AdminResource`: version, status, session, liveness, readiness, patches, metrics, purge, tasks, export, import, servers and their audit trail.

ADM-01 to ADM-05, ENS-10, EDL-01 to EDL-08, TSK-06, EXP-01, IMS-01 to IMS-06, REP-01 to REP-05, MET-01 to MET-04, MHS-01 to MHS-04.

Type Aliases:

- **`PurgeBody`** –

Functions:

- **`ageout_audit_data`** –

  `ageoutAuditData`: the agings the criteria ask for, or with `useAuditConfig` the configuration's, queued
- **`delete_task`** –

  `deleteTask`: remove the tasks of the `guids` given (TSK-06).
- **`export`** –

  `export`: the entities the request reaches, with their types and the result, as a ZIP (EXP-01 to EXP-06).
- **`get_all_metrics`** –

  `getAllMetrics`: every stored metric, the latest first; with `mininfo`, the default, without the metrics
- **`get_atlas_audits`** –

  `getAtlasAudits`: the admin audits the search parameters find (ADA-04); it needs `ADMIN_AUDITS`.
- **`get_audit_details`** –

  `getAuditDetails`: the entity headers a purge's audit names, `limit` (10) from `offset` (ADA-05).
- **`get_cluster`** –

  `getCluster`: the server of the full name, with the replication it recorded (REP-01).
- **`get_export_import_audit`** –

  `getExportImportAudit`: the audit entries of the values given, the server either end (REP-05).
- **`get_liveness`** –

  Whether the server runs (ADM-03).
- **`get_metrics`** –

  `getMetrics`: the counts of the types, entities and classifications the user may read, the server's stats
- **`get_metrics_by_collection_time`** –

  `getMetricsByCollectionTime`: the metric stored at that time (MHS-02).
- **`get_metrics_for_chart_by_type_names`** –

  `getMetricsForChartByTypeNames`: per type name, its counts in the range by state (MHS-04).
- **`get_metrics_in_time_range`** –

  `getMetricsInTimeRange`: the metrics stored in the range, with the type data of the type names (MHS-03).
- **`get_patches`** –

  `getAtlasPatches`: the typedef patch records, sorted by id (ENS-10, DV-14).
- **`get_readiness`** –

  Whether the server can serve requests: its store must be healthy (ADM-04).
- **`get_session`** –

  The user interface settings and the user of this session (ADM-05, AUT-09).
- **`get_status`** –

  The service state, which is always `ACTIVE` while the server runs (ADM-02).
- **`get_task_status`** –

  `getTaskStatus`: the tasks of the `guids` given that exist, in their order, else every task (TSK-06).
- **`get_version`** –

  The server's name, release and revision (ADM-01, DV-03).
- **`import_data`** –

  `importData`: the form's `data`, an export ZIP, imported as its `request` asks (IMS-01 to IMS-05).
- **`import_file`** –

  `importFile`: the export ZIP its `fileName` option names, from the server's import folder (IMS-06, DV-125).
- **`purge_by_ids`** –

  `purgeByIds`: remove the `DELETED` entities of a JSON array of GUIDs (EDL-01 to EDL-03).
- **`time_zones`** –

  The IANA time zone ids, sorted (DV-05).

Attributes:

- **`ADMIN`** –
- **`DESCRIPTION`** –

  What `admin/version` reports instead of Apache Atlas's name and description (DV-03).
- **`JAVA_LONG`** –
- **`LIVE`** –
- **`LONG_RANGE`** –
- **`NAME`** –
- **`NOT_READY`** –
- **`NO_CONTENT`** –
- **`OPERATION_STATUS`** –

  The option an export's or import's admin audit adds its status as (ADA-02).
- **`PURGE_BODY`** –

  `purgeByIds`: the GUIDs to purge, a JSON array of them (EDL-01, DV-10).
- **`READY`** –

### ADMIN

```
ADMIN = APIRouter(prefix='/api/atlas/admin', tags=['Admin'])
```

### DESCRIPTION

```
DESCRIPTION = 'Apache Atlas 2.4.0 REST API on Elasticsearch'
```

What `admin/version` reports instead of Apache Atlas's name and description (DV-03).

### JAVA\_LONG

```
JAVA_LONG = re.compile('[+-]?\\d+')
```

### LIVE

```
LIVE = 'Service is live'
```

### LONG\_RANGE

```
LONG_RANGE = (-2 ** 63, 2 ** 63 - 1)
```

### NAME

```
NAME = 'aurelius-atlas'
```

### NOT\_READY

```
NOT_READY = 'Service not ready to accept client requests'
```

### NO\_CONTENT

```
NO_CONTENT = 204
```

### OPERATION\_STATUS

```
OPERATION_STATUS = 'operationStatus'
```

The option an export's or import's admin audit adds its status as (ADA-02).

### PURGE\_BODY

```
PURGE_BODY = json_root(Guids)
```

`purgeByIds`: the GUIDs to purge, a JSON array of them (EDL-01, DV-10).

### READY

```
READY = 'Service is ready to accept requests'
```

### PurgeBody

```
PurgeBody = list[str] | None
```

### ageout\_audit\_data

```
ageout_audit_data(request: Request, store: Store, body: Body, settings: Settings, authorized: Authorizer) -> Response
```

`ageoutAuditData`: the agings the criteria ask for, or with `useAuditConfig` the configuration's, queued as tasks and answered; none queued is 204 (AGE-01 to AGE-03). It needs `ADMIN_AUDITS`.

Raises:

- `AtlasError` –

  `UNAUTHORIZED_ACCESS`; `BAD_REQUEST` for a body that is no criteria (DV-10); `INTERNAL_ERROR` for action types of which none names an action.

### delete\_task

```
delete_task(request: Request, found: StoreSet, authorized: Authorizer) -> Response
```

`deleteTask`: remove the tasks of the `guids` given (TSK-06).

Raises:

- `AtlasError` –

  `UNAUTHORIZED_ACCESS` without `ADMIN_AUDITS`.

### export

```
export(
    request: Request, store: Store, body: Body, found: StoreSet, settings: Settings, authorized: Authorizer
) -> Response
```

`export`: the entities the request reaches, with their types and the result, as a ZIP (EXP-01 to EXP-06).

One export or import runs at a time in the request's store set (WPT-06) unless the request's options name `skipLineage` or `replicatedTo`.

Raises:

- `AtlasError` –

  `UNAUTHORIZED_ACCESS`; `FAILED_TO_OBTAIN_IMPORT_EXPORT_LOCK` while another runs; `BAD_REQUEST` for a body that is no export request (DV-10).

### get\_all\_metrics

```
get_all_metrics(request: Request, store: Store, settings: Settings, authorized: Authorizer) -> list[dict[str, Any]]
```

`getAllMetrics`: every stored metric, the latest first; with `mininfo`, the default, without the metrics (MHS-02).

### get\_atlas\_audits

```
get_atlas_audits(store: Store, body: Body, authorized: Authorizer) -> AtlasJSONResponse
```

`getAtlasAudits`: the admin audits the search parameters find (ADA-04); it needs `ADMIN_AUDITS`.

Raises:

- `AtlasError` –

  `UNAUTHORIZED_ACCESS`; `INVALID_PARAMETERS` for no body; `UNKNOWN_ATTRIBUTE`; `BAD_REQUEST` for a body that is no search (DV-10).

### get\_audit\_details

```
get_audit_details(
    audit_guid: str, request: Request, store: Store, found: StoreSet, authorized: Authorizer
) -> AtlasJSONResponse
```

`getAuditDetails`: the entity headers a purge's audit names, `limit` (10) from `offset` (ADA-05).

Atlas checks no admin privilege here, only the entity read of the entry.

Raises:

- `AtlasError` –

  `INSTANCE_GUID_NOT_FOUND`; `UNAUTHORIZED_ACCESS`; `INTERNAL_ERROR` for an audit other than a purge.

### get\_cluster

```
get_cluster(server_name: str, request: Request, store: Store, authorized: Authorizer) -> AtlasJSONResponse
```

`getCluster`: the server of the full name, with the replication it recorded (REP-01).

Atlas checks no admin privilege here, only the entity reads of its store (DD-307).

Raises:

- `AtlasError` –

  `INSTANCE_BY_UNIQUE_ATTRIBUTE_NOT_FOUND` for none.

### get\_export\_import\_audit

```
get_export_import_audit(request: Request, store: Store, authorized: Authorizer) -> AtlasJSONResponse
```

`getExportImportAudit`: the audit entries of the values given, the server either end (REP-05).

Query parameters `serverName`, `userName`, `operation`, `startTime`, `endTime`, `limit` and `offset`. Atlas checks no admin privilege here, only the entity reads of its search (DD-307).

### get\_liveness

```
get_liveness() -> str
```

Whether the server runs (ADM-03).

### get\_metrics

```
get_metrics(request: Request, store: Store, settings: Settings, authorized: Authorizer) -> dict[str, Any]
```

`getMetrics`: the counts of the types, entities and classifications the user may read, the server's stats and its system details; a store that is not healthy is `not-connected` (MET-01 to MET-04).

### get\_metrics\_by\_collection\_time

```
get_metrics_by_collection_time(
    request: Request, store: Store, collection_time: str, settings: Settings, authorized: Authorizer
) -> dict[str, Any]
```

`getMetricsByCollectionTime`: the metric stored at that time (MHS-02).

### get\_metrics\_for\_chart\_by\_type\_names

```
get_metrics_for_chart_by_type_names(
    request: Request, store: Store, settings: Settings, authorized: Authorizer
) -> dict[str, list[dict[str, Any]]]
```

`getMetricsForChartByTypeNames`: per type name, its counts in the range by state (MHS-04).

### get\_metrics\_in\_time\_range

```
get_metrics_in_time_range(
    request: Request, store: Store, settings: Settings, authorized: Authorizer
) -> list[dict[str, Any]]
```

`getMetricsInTimeRange`: the metrics stored in the range, with the type data of the type names (MHS-03).

### get\_patches

```
get_patches(found: StoreSet) -> dict[str, Any]
```

`getAtlasPatches`: the typedef patch records, sorted by id (ENS-10, DV-14).

### get\_readiness

```
get_readiness(request: Request) -> str
```

Whether the server can serve requests: its store must be healthy (ADM-04).

Raises:

- `AtlasError` –

  `INTERNAL_ERROR` when the store is not healthy.

### get\_session

```
get_session(request: Request, settings: Settings) -> dict[str, Any]
```

The user interface settings and the user of this session (ADM-05, AUT-09).

The CSRF token is the session's, made on first ask; a request without a session gets a new one. The entity permissions are the user's (AUZ-06). `atlas.tasks.enabled` is the server's `tasks_enabled` setting (DD-081).

### get\_status

```
get_status() -> dict[str, Any]
```

The service state, which is always `ACTIVE` while the server runs (ADM-02).

### get\_task\_status

```
get_task_status(request: Request, found: StoreSet, authorized: Authorizer) -> AtlasJSONResponse
```

`getTaskStatus`: the tasks of the `guids` given that exist, in their order, else every task (TSK-06).

Raises:

- `AtlasError` –

  `UNAUTHORIZED_ACCESS` without `ADMIN_AUDITS`.

### get\_version

```
get_version(settings: Settings) -> dict[str, Any]
```

The server's name, release and revision (ADM-01, DV-03).

### import\_data

```
import_data(
    request: Request, store: Store, found: StoreSet, settings: Settings, authorized: Authorizer
) -> AtlasJSONResponse
```

`importData`: the form's `data`, an export ZIP, imported as its `request` asks (IMS-01 to IMS-05).

One export or import runs at a time unless the request names `replicatedFrom`; an empty ZIP answers an empty result.

Raises:

- `AtlasError` –

  `UNAUTHORIZED_ACCESS`; `FAILED_TO_OBTAIN_IMPORT_EXPORT_LOCK`; what the import fails with.

### import\_file

```
import_file(
    request: Request, store: Store, body: Body, found: StoreSet, settings: Settings, authorized: Authorizer
) -> AtlasJSONResponse
```

`importFile`: the export ZIP its `fileName` option names, from the server's import folder (IMS-06, DV-125).

It locks other exports and imports out only when the request names `replicatedFrom`, as Atlas does.

Raises:

- `AtlasError` –

  `UNAUTHORIZED_ACCESS`; `FAILED_TO_OBTAIN_IMPORT_EXPORT_LOCK`; `INVALID_PARAMETERS`; what the import fails with.

### purge\_by\_ids

```
purge_by_ids(store: Store, guids_body: PurgeBody, entity_writer: Writer, authorized: Authorizer) -> AtlasJSONResponse
```

`purgeByIds`: remove the `DELETED` entities of a JSON array of GUIDs (EDL-01 to EDL-03).

Raises:

- `AtlasError` –

  `BAD_REQUEST` for a body that is not an array of strings (DV-10).

### time\_zones

```
time_zones() -> list[str]
```

The IANA time zone ids, sorted (DV-05).
