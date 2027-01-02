{{/*
atlas-server helpers. Chart-local by design (DD-290): every chart carries the
helpers it uses, the way the Helm ecosystem's own scaffolding does — no shared
library chart to version, publish, or keep in sync. The shared shape these
encode (the global.* contract, the label set, the ADR 018 guard) is a
convention the charts follow, not code they share.
*/}}

{{- define "atlas-server.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{- define "atlas-server.fullname" -}}
{{- if .Values.fullnameOverride -}}
{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" -}}
{{- else -}}
{{- $name := default .Chart.Name .Values.nameOverride -}}
{{- if hasPrefix (lower .Release.Name) (lower $name) -}}
{{- printf "%s" (lower $name) | trunc 63 | trimSuffix "-" -}}
{{- else -}}
{{- printf "%s-%s" .Release.Name $name | trunc 63 | trimSuffix "-" -}}
{{- end -}}
{{- end -}}
{{- end -}}

{{- define "atlas-server.versionLabel" -}}
{{- default "undefined" .Chart.AppVersion | toString | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{/* The image reference (CHT-21): <registry>/<namespace>/<name>:<tag>; the tag
defaults to the chart's appVersion, which the release sets to the image tag
(DD-288). */}}
{{- define "atlas-server.image" -}}
{{- $registry := default "ghcr.io" .Values.global.image.registry -}}
{{- $namespace := default "aureliusenterprise" .Values.global.image.namespace -}}
{{- $name := required "image.name is required (the published image name, e.g. aurelius-atlas-server)" .Values.image.name -}}
{{- $base := printf "%s/%s/%s" $registry $namespace $name -}}
{{- with .Values.image.digest -}}
{{- printf "%s@%s" $base . -}}
{{- else -}}
{{- printf "%s:%s" $base (default .Chart.AppVersion $.Values.image.tag) -}}
{{- end -}}
{{- end -}}

{{/* The browser host Keycloak answers on; mirrors the umbrella's helper so a
standalone render derives the same name (CHT-03). */}}
{{- define "atlas-server.keycloakHost" -}}
{{- if .Values.global.issuer.url -}}
{{- $u := trimSuffix "/" (trimPrefix "https://" (trimPrefix "http://" .Values.global.issuer.url)) -}}
{{- $u | trimSuffix "/" | splitList "/" | first -}}
{{- else -}}
{{- printf "auth.%s" (required "global.domain or global.issuer.url is required (the issuer the server verifies tokens against)" .Values.global.domain) -}}
{{- end -}}
{{- end -}}

{{/* The Keycloak issuer root (CHT-03): an explicit URL wins, else the derived
keycloak host. */}}
{{- define "atlas-server.issuerUrl" -}}
{{- $url := default (printf "https://%s" (include "atlas-server.keycloakHost" .)) .Values.global.issuer.url -}}
{{- trimSuffix "/" $url -}}
{{- end -}}

{{/* The Keycloak realm the OTLP mint URL names (CHT-74): global.realm, whose
chart default is the production realm. */}}
{{/* This chart's otel ingest client (CHT-90): the <release>-otel-clients key
this producer joins on a non-master realm; master's asset shares one
placeholder and the charts join OTEL_INGEST_CLIENT_SECRET (CHT-88). */}}
{{- define "atlas-server.otelClientId" -}}
otel-atlas-server
{{- end -}}

{{- define "atlas-server.realm" -}}
{{- default "aurelius-atlas" .Values.global.realm -}}
{{- end -}}

{{/*
The Elasticsearch Service this server dials (CHT-21). "" derives the sibling
chart's name in this release — the store chart's fullname rule (its
atlas-elasticsearch.fullname), duplicated per DD-290 (chart-local helpers):
a release name that prefixes the chart name yields the bare chart name.
*/}}
{{- define "atlas-server.storeService" -}}
{{- if .Values.store.service -}}
{{- .Values.store.service -}}
{{- else -}}
{{- $name := "atlas-elasticsearch" -}}
{{- if hasPrefix (lower .Release.Name) (lower $name) -}}
{{- lower $name -}}
{{- else -}}
{{- printf "%s-%s" .Release.Name $name -}}
{{- end -}}
{{- end -}}
{{- end -}}

{{/* A sibling chart's Service by chart name (the collector, 10.3b) — the same
fullname rule as storeService. */}}
{{- define "atlas-server.siblingService" -}}
{{- if .override -}}
{{- .override -}}
{{- else -}}
{{- $name := .name -}}
{{- if hasPrefix (lower .release) (lower $name) -}}
{{- lower $name -}}
{{- else -}}
{{- printf "%s-%s" .release $name -}}
{{- end -}}
{{- end -}}
{{- end -}}

{{/* The TLS Secret this server mounts (CHT-21/22): its own Certificate's
output; tls.secretName brings your own. */}}
{{- define "atlas-server.tlsSecretName" -}}
{{- default (printf "%s-tls" (include "atlas-server.fullname" .)) .Values.tls.secretName -}}
{{- end -}}

{{- define "atlas-server.selectorLabels" -}}
app.kubernetes.io/name: {{ include "atlas-server.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end -}}

{{- define "atlas-server.labels" -}}
helm.sh/chart: {{ printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" }}
app.kubernetes.io/name: {{ include "atlas-server.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/version: {{ include "atlas-server.versionLabel" . | quote }}
app.kubernetes.io/component: {{ default .Chart.Name .Values.component }}
app.kubernetes.io/part-of: aurelius-atlas
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- with .Values.global.labels }}
{{ toYaml . }}
{{- end }}
{{- end -}}

{{- define "atlas-server.requireValues" -}}
{{- $missing := list -}}
{{- with .values.required }}
{{- range . }}
{{- $value := include "atlas-server.getValueAt" (dict "root" $.values "path" .key) -}}
{{- if not $value -}}
{{- $missing = append $missing .message -}}
{{- end -}}
{{- end -}}
{{- end -}}
{{- with $missing -}}
{{- fail (printf "Invalid values:\n  - %s" (join "\n  - " .)) -}}
{{- end -}}
{{- end -}}

{{- define "atlas-server.getValueAt" -}}
{{- $parts := splitList "." .path -}}
{{- $node := .root -}}
{{- range $parts -}}
{{- if kindIs "map" $node -}}
{{- $node = get $node . -}}
{{- else -}}
{{- /* The Go template parser has no nil literal (helm 4): "" marks absent. */ -}}
{{- $node = "" -}}
{{- end -}}
{{- end -}}
{{- if or (kindIs "string" $node) (kindIs "numeric" $node) (kindIs "bool" $node) -}}
{{- $node -}}
{{- end -}}
{{- end -}}

{{/*
The public REST API URLs an OAuth client connects to (AUT-16, DD-1061): the
apex proxy's https://<app host>/api first — the fallback, and what nginx's
forwarded Host matches — then https://<dashboard host>/api while the
dedicated host is on. An explicit resourceUrls list wins; no domain and no
list renders nothing, and the server then serves no OAuth metadata (AUT-14).
Each host renders once if the app and dashboard names coincide. The host
defaults mirror the umbrella's atlasHost/dashboardHost helpers (ADR 069);
global.hosts is read with dig so a standalone render that declares no hosts
map still renders.
*/}}
{{- define "atlas-server.resourceUrls" -}}
{{- $urls := .Values.resourceUrls | default list -}}
{{- if not $urls -}}
{{- $domain := trimSuffix "/" (default "" .Values.global.domain) -}}
{{- if $domain -}}
{{- $hosts := .Values.global.hosts | default dict -}}
{{- $app := default $domain (dig "app" "host" "" $hosts) -}}
{{- $urls = list (printf "https://%s/api" $app) -}}
{{- if dig "dashboard" "enabled" false $hosts -}}
{{- $dashboard := default (printf "dashboard.%s" $domain) (dig "dashboard" "host" "" $hosts) -}}
{{- if ne $app $dashboard -}}
{{- $urls = append $urls (printf "https://%s/api" $dashboard) -}}
{{- end -}}
{{- end -}}
{{- end -}}
{{- end -}}
{{- if $urls -}}{{- toJson $urls -}}{{- end -}}
{{- end -}}

{{/*
The tenancy settings (WPT-08): rendered only with tenancy.enabled, so a
release without it sets nothing and the server answers as before (WPT-11).
*/}}
{{- define "atlas-server.tenancyEnv" -}}
{{- if .Values.tenancy.enabled }}
- name: AURELIUS_ATLAS_SERVER_TENANCY_ENABLED
  value: "true"
- name: AURELIUS_ATLAS_SERVER_TENANCY_OPERATOR_ORGANIZATION
  value: {{ .Values.tenancy.operatorOrganization | quote }}
- name: AURELIUS_ATLAS_SERVER_TENANCY_REFRESH_SECONDS
  value: {{ .Values.tenancy.refreshSeconds | quote }}
{{- end }}
{{- end -}}


{{/*
The embedding settings (10.23, CHT-178, VEC-08): rendered only with
embedding.enabled, so a release without it sets nothing and embedding stays
off (VEC-08's no-URL rule). The URL joins the co-deployed embedder's Service
(the siblingService name rule); its CA is the server's own mounted ca.crt.
*/}}
{{- define "atlas-server.embeddingEnv" -}}
{{- if .Values.embedding.enabled }}
{{- $embedder := include "atlas-server.siblingService" (dict "name" "atlas-embedder" "release" .Release.Name "override" .Values.embedding.service) }}
- name: AURELIUS_ATLAS_SERVER_EMBEDDING_URL
  value: {{ printf "https://%s:%d" $embedder (int .Values.embedding.port) | quote }}
- name: AURELIUS_ATLAS_SERVER_EMBEDDING_CA_FILE
  value: "/etc/aurelius-atlas/tls/ca.crt"
{{- end }}
{{- end -}}


{{/*
The entity-change event bus (24.5, RT-04/RT-11): rendered only when enabled,
so an unconfigured server keeps its disabled behavior. Every replica gets the
same Redis Service URL and subscribes to the tenant channels.
*/}}
{{- define "atlas-server.redisEnv" -}}
{{- if .Values.events.enabled }}
{{- $redis := include "atlas-server.siblingService" (dict "name" "atlas-redis" "release" .Release.Name "override" .Values.events.service) }}
{{- $passwordSecret := default (printf "%s-redis" .Release.Name) .Values.events.passwordSecretName }}
- name: AURELIUS_ATLAS_SERVER_REDIS_URL
  value: {{ printf "redis://%s:%d/0" $redis (int .Values.events.port) | quote }}
- name: AURELIUS_ATLAS_SERVER_REDIS_PASSWORD
  valueFrom:
      secretKeyRef:
          name: {{ $passwordSecret }}
          key: password
{{- end }}
{{- end -}}

{{/*
The provisioning command's settings (WPT-08): the store join and password,
the issuer and the server client, the provisioning client's secret (TRM-11),
the server's config, its secret references and extra env, and the tenancy
and embedding settings, so the command opens a tenant as the server opens one
(a tenant's entity index maps the vector field when embedding is on, VEC-03). Every
setting the server can't start without is here, or the command fails.
*/}}
{{- define "atlas-server.provisioningEnv" -}}
{{- $root := .root -}}
{{- $authSecret := default (printf "%s-server-client" $root.Release.Name) $root.Values.credentialSecrets.serverClient -}}
{{- $provisioningSecret := default (printf "%s-provisioning-client" $root.Release.Name) $root.Values.credentialSecrets.provisioningClient -}}
- name: AURELIUS_ATLAS_SERVER_ELASTICSEARCH_HOSTS
  value: {{ printf "[\"https://%s:%d\"]" .store (int $root.Values.store.port) | quote }}
- name: AURELIUS_ATLAS_SERVER_ELASTICSEARCH_PASSWORD
  valueFrom:
      secretKeyRef:
          name: {{ .esSecret }}
          key: elastic-password
- name: AURELIUS_ATLAS_SERVER_AUTH_SERVER_URL
  value: {{ include "atlas-server.issuerUrl" $root | quote }}
- name: AURELIUS_ATLAS_SERVER_AUTH_REALM
  value: {{ include "atlas-server.realm" $root | quote }}
- name: AURELIUS_ATLAS_SERVER_AUTH_CLIENT_SECRET
  valueFrom:
      secretKeyRef:
          name: {{ $authSecret }}
          key: client-secret
- name: AURELIUS_ATLAS_SERVER_TENANCY_ADMIN_CLIENT_SECRET
  valueFrom:
      secretKeyRef:
          name: {{ $provisioningSecret }}
          key: client-secret
{{- range $key, $value := $root.Values.config }}
- name: {{ $key }}
  value: {{ $value | quote }}
{{- end }}
{{- range $root.Values.secretRefs }}
- name: {{ .name }}
  valueFrom:
      secretKeyRef:
          name: {{ .secret }}
          key: {{ .key }}
{{- end }}
{{- with $root.Values.extraEnv }}
{{ toYaml . }}
{{- end }}
{{- include "atlas-server.tenancyEnv" $root }}
{{- include "atlas-server.embeddingEnv" $root }}
{{- include "atlas-server.redisEnv" $root }}
{{- end -}}
