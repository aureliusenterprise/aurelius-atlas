{{/*
atlas-redis helpers. Chart-local by design (DD-290): every chart carries the
helpers it uses; no shared library chart.
*/}}

{{- define "atlas-redis.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{- define "atlas-redis.fullname" -}}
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

{{- define "atlas-redis.secretName" -}}
{{- default (printf "%s-redis" .Release.Name) .Values.auth.secretName -}}
{{- end -}}

{{- define "atlas-redis.exporterName" -}}
{{- printf "%s-exporter" (include "atlas-redis.fullname" .) | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{- define "atlas-redis.pullerName" -}}
{{- printf "%s-metrics-puller" (include "atlas-redis.fullname" .) | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{- define "atlas-redis.siblingService" -}}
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

{{- define "atlas-redis.keycloakHost" -}}
{{- if .Values.global.issuer.url -}}
{{- $u := trimSuffix "/" (trimPrefix "https://" (trimPrefix "http://" .Values.global.issuer.url)) -}}
{{- $u | trimSuffix "/" | splitList "/" | first -}}
{{- else -}}
{{- printf "auth.%s" (required "global.domain or global.issuer.url is required" .Values.global.domain) -}}
{{- end -}}
{{- end -}}

{{- define "atlas-redis.issuerUrl" -}}
{{- $url := default (printf "https://%s" (include "atlas-redis.keycloakHost" .)) .Values.global.issuer.url -}}
{{- trimSuffix "/" $url -}}
{{- end -}}

{{- define "atlas-redis.realm" -}}
{{- default "aurelius-atlas" .Values.global.realm -}}
{{- end -}}

{{- define "atlas-redis.caSecretName" -}}
{{- default (printf "%s-ca" .Values.global.trust.issuerRef.name) .Values.global.trust.caSecretName -}}
{{- end -}}

{{- define "atlas-redis.exporterSelectorLabels" -}}
app.kubernetes.io/name: {{ include "atlas-redis.exporterName" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end -}}

{{- define "atlas-redis.exporterLabels" -}}
helm.sh/chart: {{ printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" }}
app.kubernetes.io/name: {{ include "atlas-redis.exporterName" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/version: {{ include "atlas-redis.versionLabel" . | quote }}
app.kubernetes.io/component: redis-exporter
app.kubernetes.io/part-of: aurelius-atlas
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- with .Values.global.labels }}
{{ toYaml . }}
{{- end -}}
{{- end -}}

{{- define "atlas-redis.pullerSelectorLabels" -}}
app.kubernetes.io/name: {{ include "atlas-redis.pullerName" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end -}}

{{- define "atlas-redis.pullerLabels" -}}
helm.sh/chart: {{ printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" }}
app.kubernetes.io/name: {{ include "atlas-redis.pullerName" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/version: {{ include "atlas-redis.versionLabel" . | quote }}
app.kubernetes.io/component: metrics-puller
app.kubernetes.io/part-of: aurelius-atlas
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- with .Values.global.labels }}
{{ toYaml . }}
{{- end -}}
{{- end -}}

{{- define "atlas-redis.componentImage" -}}
{{- if .digest -}}
{{- printf "%s@%s" .repository .digest -}}
{{- else -}}
{{- printf "%s:%s" .repository .tag -}}
{{- end -}}
{{- end -}}

{{- define "atlas-redis.versionLabel" -}}
{{- default "undefined" .Chart.AppVersion | toString | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{- define "atlas-redis.selectorLabels" -}}
app.kubernetes.io/name: {{ include "atlas-redis.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end -}}

{{- define "atlas-redis.labels" -}}
helm.sh/chart: {{ printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" }}
app.kubernetes.io/name: {{ include "atlas-redis.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/version: {{ include "atlas-redis.versionLabel" . | quote }}
app.kubernetes.io/component: {{ default .Chart.Name .Values.component }}
app.kubernetes.io/part-of: aurelius-atlas
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- with .Values.global.labels }}
{{ toYaml . }}
{{- end }}
{{- end -}}

{{/* Digest-pinned (CHT-92/93): a digest always wins over the tag. */}}
{{- define "atlas-redis.image" -}}
{{- $name := required "image.repository is required (the Redis image)" .Values.image.repository -}}
{{- $tag := required "image.tag is required (the Redis image tag travels with the chart)" .Values.image.tag -}}
{{- if .Values.image.digest -}}
{{- printf "%s@%s" $name .Values.image.digest -}}
{{- else -}}
{{- printf "%s:%s" $name $tag -}}
{{- end -}}
{{- end -}}

{{- define "atlas-redis.requireValues" -}}
{{- $missing := list -}}
{{- with .values.required }}
{{- range . }}
{{- $value := include "atlas-redis.getValueAt" (dict "root" $.values "path" .key) -}}
{{- if not $value -}}
{{- $missing = append $missing .message -}}
{{- end -}}
{{- end -}}
{{- end -}}
{{- with $missing -}}
{{- fail (printf "Invalid values:\n  - %s" (join "\n  - " .)) -}}
{{- end -}}
{{- end -}}

{{- define "atlas-redis.getValueAt" -}}
{{- $parts := splitList "." .path -}}
{{- $node := .root -}}
{{- range $parts -}}
{{- if kindIs "map" $node -}}
{{- $node = get $node . -}}
{{- else -}}
{{- $node = "" -}}
{{- end -}}
{{- end -}}
{{- if or (kindIs "string" $node) (kindIs "numeric" $node) (kindIs "bool" $node) -}}
{{- $node -}}
{{- end -}}
{{- end -}}
