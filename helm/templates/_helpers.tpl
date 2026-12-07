{{/*
Umbrella helpers: the derived names every template and subchart reads.
The subcharts default these identically for a standalone render; the umbrella
is the source of truth (CHT-03).
*/}}

{{/* Shared labels every umbrella-owned resource carries. */}}
{{- define "aurelius-atlas.labels" -}}
helm.sh/chart: {{ printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" }}
app.kubernetes.io/name: {{ .Chart.Name }}
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/version: {{ default "undefined" .Chart.AppVersion | toString | trunc 63 | trimSuffix "-" | quote }}
app.kubernetes.io/part-of: aurelius-atlas
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- with .Values.global.labels }}
{{ toYaml . }}
{{- end }}
{{- end -}}

{{/* The namespace the system installs into. */}}
{{- define "aurelius-atlas.namespace" -}}
{{- required "global.namespace is required (the values file ships a default)" .Values.global.namespace -}}
{{- end -}}

{{/* Browser base domain (one value retargets a cluster). */}}
{{- define "aurelius-atlas.domain" -}}
{{- required "global.domain is required (the base domain the hosts derive from)" .Values.global.domain -}}
{{- end -}}

{{/* The Keycloak issuer root the components verify tokens against. */}}
{{- define "aurelius-atlas.issuerUrl" -}}
{{- $url := default (printf "https://%s" (include "aurelius-atlas.keycloakHost" .)) .Values.global.issuer.url -}}
{{- trimSuffix "/" $url -}}
{{- end -}}

{{/* Browser hosts (CHT-03, CHT-135, ADR 069). A host set in values wins; the
default derives from the domain. The product answers at the zone apex (the
domain itself, no role prefix), and every other surface answers at its role
label joined to the domain: auth (the sign-in door), dashboard (the Atlas
dashboards), observability (Grafana), mcp (the agent front door, 21.4 — an
agent host, not a browser one, but it rides the same edge derivation). The
values keys stay app/dashboard/o11y/mcp (their listener, route, and
realm-token names ride the keys, not the labels).
The helper function names stay atlasHost/keycloakHost/grafanaHost/mcpHost
(their fully-qualified names are cross-referenced by the component charts). */}}
{{- define "aurelius-atlas.atlasHost" -}}
{{- default (include "aurelius-atlas.domain" .) .Values.global.hosts.app.host -}}
{{- end -}}

{{- define "aurelius-atlas.keycloakHost" -}}
{{- default (printf "auth.%s" (include "aurelius-atlas.domain" .)) .Values.global.hosts.auth.host -}}
{{- end -}}

{{- define "aurelius-atlas.dashboardHost" -}}
{{- default (printf "dashboard.%s" (include "aurelius-atlas.domain" .)) .Values.global.hosts.dashboard.host -}}
{{- end -}}

{{- define "aurelius-atlas.grafanaHost" -}}
{{- default (printf "observability.%s" (include "aurelius-atlas.domain" .)) .Values.global.hosts.o11y.host -}}
{{- end -}}

{{- define "aurelius-atlas.mcpHost" -}}
{{- default (printf "mcp.%s" (include "aurelius-atlas.domain" .)) .Values.global.hosts.mcp.host -}}
{{- end -}}

{{- define "aurelius-atlas.adminHost" -}}
{{- default (printf "admin.%s" (include "aurelius-atlas.domain" .)) .Values.global.hosts.admin.host -}}
{{- end -}}

{{/*
The operator door's Service name (10.21, CHT-161). The door is umbrella-owned
like the edge itself, so it takes the release prefix directly (the CHT-13
join's other half: `<release>-operator-door`, same rule the component charts
follow for their own names).
*/}}
{{- define "aurelius-atlas.doorService" -}}
{{- printf "%s-operator-door" .Release.Name -}}
{{- end -}}

{{/*
The operator door's one gate (10.21): the admin host asked for, the identity
it guards (Keycloak) installed, and an edge to answer on. Every consumer —
the workload and its Secret, the listener entry and its SAN, the auth path
split, the edge retargets, the door's own policies and health check — reads
this, so a half-door render cannot exist.
*/}}
{{- define "aurelius-atlas.doorEnabled" -}}
{{- $kc := index .Values "atlas-keycloak" | default dict -}}
{{- and .Values.global.hosts.admin.enabled $kc.enabled .Values.global.gateway.enabled -}}
{{- end -}}

{{/*
The Secret carrying the trust root (key: ca.crt) the components pin by file
(DD-286). Explicit value wins; cert-manager's self-signed issuer names its CA
secret "<issuer>-ca".
*/}}
{{- define "aurelius-atlas.caSecretName" -}}
{{- default (printf "%s-ca" .Values.global.trust.issuerRef.name) .Values.global.trust.caSecretName -}}
{{- end -}}

{{/* Shared credential Secret names (DD-287); component charts consume by name. */}}
{{- define "aurelius-atlas.secretName" -}}
{{- printf "%s-%s" .Release.Name .purpose -}}
{{- end -}}

{{/*
A co-deployed component's Service name, from the release-prefix rule the
component charts use for their own names (CHT-13): release `atlas` +
component `atlas-server` → `atlas-server`; release `atlas-prod` + the same
component → `atlas-prod-atlas-server`. The umbrella owns the edge and joins
routes to services by this name; each chart names itself identically, so the
two sides of the join cannot drift while the rule is the same. `override`
(a values knob) short-circuits.
*/}}
{{- define "aurelius-atlas.componentService" -}}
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

{{/*
The Secret a listener terminates TLS from. Every listener uses the browser
leaf the umbrella issues (<release>-edge-tls) except while
`global.gateway.edge.issuerRef` is unset: then the keycloak listener keeps
reusing the keycloak chart's own leaf, which serves the browser SNI and
Keycloak's issuer pin from one private-CA certificate (CHT-16/CHT-29).
With a separate edge issuer (DD-643), an ACME issuer cannot mint the
Service-name SANs that leaf carries, so a public-SAN-only companion
certificate (<release>-keycloak-edge-tls, certificate-edge.yaml) serves the
browser leg and the private-CA leaf stays behind the BackendTLSPolicy pin.

The edge listener set (CHT-29/30) as JSON, so gateway.yaml, httproutes.yaml,
and certificate-edge.yaml share one derivation. One entry per enabled browser
host whose component is also enabled — a route to a disabled backend is a
404-generating corpse. secret = the listener's termination Secret;
backend/port = the single coarse backend (DD-285: routing is host-level, the
webapp's /api and /otel proxy is the tested data path); tlsBackend = the
backend speaks TLS and gets the BackendTLSPolicy trust pin (CHT-30).
*/}}
{{- define "aurelius-atlas.keycloakEdgeSecret" -}}
{{- $kc := include "aurelius-atlas.componentService" (dict "name" "atlas-keycloak" "release" .Release.Name "override" .Values.global.hosts.auth.service) -}}
{{- if .Values.global.gateway.edge.issuerRef.name -}}
{{- printf "%s-keycloak-edge-tls" .Release.Name -}}
{{- else -}}
{{- printf "%s-tls" $kc -}}
{{- end -}}
{{- end -}}
{{- define "aurelius-atlas.edge.listeners" -}}
{{- $l := list -}}
{{- $door := eq (include "aurelius-atlas.doorEnabled" .) "true" -}}
{{- $webapp := index .Values "atlas-webapp" | default dict -}}
{{- $keycloak := index .Values "atlas-keycloak" | default dict -}}
{{- $server := index .Values "atlas-server" | default dict -}}
{{- $obs := index .Values "atlas-observability" | default dict -}}
{{- $mcp := index .Values "atlas-mcp" | default dict -}}
{{- if and .Values.global.hosts.app.enabled $webapp.enabled -}}
{{- $l = append $l (dict "name" "app" "host" (include "aurelius-atlas.atlasHost" .) "secret" (printf "%s-edge-tls" .Release.Name) "backend" (include "aurelius-atlas.componentService" (dict "name" "atlas-webapp" "release" .Release.Name "override" .Values.global.hosts.app.service)) "port" (int .Values.global.hosts.app.port) "tlsBackend" true) -}}
{{- end -}}
{{- if and .Values.global.hosts.auth.enabled $keycloak.enabled -}}
{{- $kc := include "aurelius-atlas.componentService" (dict "name" "atlas-keycloak" "release" .Release.Name "override" .Values.global.hosts.auth.service) -}}
{{- $l = append $l (dict "name" "auth" "host" (include "aurelius-atlas.keycloakHost" .) "secret" (include "aurelius-atlas.keycloakEdgeSecret" .) "backend" $kc "port" (int .Values.global.hosts.auth.port) "tlsBackend" true) -}}
{{- end -}}
{{- if and .Values.global.hosts.dashboard.enabled $server.enabled -}}
{{- $srv := include "aurelius-atlas.componentService" (dict "name" "atlas-server" "release" .Release.Name "override" .Values.global.hosts.dashboard.service) -}}
{{- $l = append $l (dict "name" "dashboard" "host" (include "aurelius-atlas.dashboardHost" .) "secret" (printf "%s-edge-tls" .Release.Name) "backend" $srv "port" (int .Values.global.hosts.dashboard.port) "tlsBackend" true) -}}
{{- end -}}
{{- if and .Values.global.hosts.o11y.enabled $obs.enabled -}}
{{- if $door -}}
{{/* The door fronts Grafana (10.21, CHT-164): the listener answers from the
observability door's port, and the door's own /ping is the readiness answer
(DD-978 — the HealthCheckPolicy for the door Service rides the door
template, not this loop). */}}
{{- $l = append $l (dict "name" "o11y" "host" (include "aurelius-atlas.grafanaHost" .) "secret" (printf "%s-edge-tls" .Release.Name) "backend" (include "aurelius-atlas.doorService" .) "port" (int .Values.operatorDoor.ports.observability) "tlsBackend" false) -}}
{{- else -}}
{{- $l = append $l (dict "name" "o11y" "host" (include "aurelius-atlas.grafanaHost" .) "secret" (printf "%s-edge-tls" .Release.Name) "backend" (include "aurelius-atlas.componentService" (dict "name" "atlas-observability-grafana" "release" .Release.Name "override" .Values.global.hosts.o11y.service)) "port" (int .Values.global.hosts.o11y.port) "tlsBackend" false) -}}
{{- end -}}
{{- end -}}
{{- if and .Values.global.hosts.mcp.enabled $mcp.enabled -}}
{{- $l = append $l (dict "name" "mcp" "host" (include "aurelius-atlas.mcpHost" .) "secret" (printf "%s-edge-tls" .Release.Name) "backend" (include "aurelius-atlas.componentService" (dict "name" "atlas-mcp" "release" .Release.Name "override" .Values.global.hosts.mcp.service)) "port" (int .Values.global.hosts.mcp.port) "tlsBackend" true) -}}
{{- end -}}
{{- if and $door $keycloak.enabled -}}
{{/* The operator console host (10.21, CHT-162, ADR 075's R10): the console
door answers it over plaintext HTTP — no BackendTLSPolicy hop — and the
shared browser leaf carries its SAN (DD-976). */}}
{{- $l = append $l (dict "name" "admin" "host" (include "aurelius-atlas.adminHost" .) "secret" (printf "%s-edge-tls" .Release.Name) "backend" (include "aurelius-atlas.doorService" .) "port" (int .Values.operatorDoor.ports.console) "tlsBackend" false) -}}
{{- end -}}
{{- toJson $l -}}
{{- end -}}

{{/*
Render-time value validation (ADR 018's spirit: a bad deployment fails at
install, loudly, not at first request). Renders nothing; fails the render.
*/}}
{{- define "aurelius-atlas.validate" -}}
{{- $e := list -}}
{{- if not .Values.global.domain -}}
{{- $e = append $e "global.domain is required (the base domain the browser hosts derive from)" -}}
{{- end -}}
{{- if not .Values.global.namespace -}}
{{- $e = append $e "global.namespace is required" -}}
{{- end -}}
{{- if not .Values.global.trust.issuerRef.name -}}
{{- $e = append $e "global.trust.issuerRef.name is required (the issuer signing every certificate, DD-286)" -}}
{{- end -}}
{{- if and .Values.global.hosts.app.enabled (not (include "aurelius-atlas.atlasHost" .)) -}}
{{- $e = append $e "global.hosts.app.host resolves empty — set global.domain or the host" -}}
{{- end -}}
{{- if $e -}}
{{- fail (printf "Invalid values:\n  - %s" (join "\n  - " $e)) -}}
{{- end -}}
{{- end -}}
