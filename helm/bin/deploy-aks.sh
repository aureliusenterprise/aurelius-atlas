#!/usr/bin/env bash
# Deploy Aurelius Atlas on AKS, one checked step at a time.
#
#   helm/bin/deploy-aks.sh [check|apply] [settings-file]
#
# Every step first reads the cluster. `check` (the default) changes nothing
# and reports each step as ok, "would change" (with the reason), or blocked.
# `apply` makes the changes `check` reports, step by step, and stops at the
# first step it cannot finish. Running it again is safe: steps already in
# place are left alone.
#
# The settings come from one file, by default helm/environments/aks.env
# (copy aks.env.example).
#
# Steps:
#   preflight      tools, kubectl context, az login
#   render         the chart renders with the overlay built from the settings;
#                  the edge host names and the Keycloak Service come from it
#   namespace      the install namespace exists
#   envoy-gateway  the Envoy Gateway controller (the Gateway API implementation)
#   public-ip      a static public IP in the node resource group
#   gatewayclass   GatewayClass envoy-gateway, with an EnvoyProxy that merges
#                  every Gateway of the class onto that one IP
#   trust-manager  installed, its trust namespace the install namespace
#   cert-manager   Gateway API support on; the edge hosts resolve to the public
#                  IP inside the controller pod (its HTTP-01 self-check would
#                  otherwise follow the in-cluster rewrite to Keycloak)
#   pull-secrets   dhi-pull (dhi.io) and ghcr-pull (ghcr.io)
#   coredns        auth.<domain> resolves to the Keycloak Service in-cluster
#   http-edge      a cluster-wide port-80 Gateway (ACME challenges, and the
#                  redirect to https), and a NetworkPolicy that lets the
#                  solver pods in the namespace be reached
#   issuer         the Let's Encrypt ClusterIssuer solves HTTP-01 through
#                  that Gateway, and only through it
#   dns            every edge host name resolves publicly to the public IP
#   release        the chart is installed with the overlay; a chart in this
#                  checkout is also compared by what it would deploy
#   realm-theme    the live realm names the Aurelius theme and its languages;
#                  Keycloak imports the realm file only at first boot, so an
#                  install made before 10.18 needs them set (DD-964)
#   verify         the certificates are issued and the edge answers
set -euo pipefail

MODE=${1:-check}
case "$MODE" in check | apply) ;; *)
    echo "usage: $0 [check|apply] [settings-file]" >&2
    exit 2
    ;;
esac
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
SETTINGS=${2:-$ROOT/helm/environments/aks.env}
[[ -f $SETTINGS ]] || {
    echo "no settings file $SETTINGS (copy helm/environments/aks.env.example)" >&2
    exit 2
}
# shellcheck disable=SC1090
source "$SETTINGS"

: "${KUBE_CONTEXT:?} ${AKS_RESOURCE_GROUP:?} ${AKS_CLUSTER:?} ${NAMESPACE:?} ${RELEASE:?}"
: "${CHART:?} ${CHART_VERSION:?} ${DOMAIN:?} ${STORAGE_CLASS:?} ${PUBLIC_IP_NAME:?}"
: "${CLUSTER_ISSUER:?} ${ENVOY_GATEWAY_VERSION:?} ${TRUST_MANAGER_VERSION:?} ${CERT_MANAGER_VERSION:?}"
HELM=${HELM:-helm}
# A chart in this checkout names its own version: CHART_VERSION would go stale
# with every release of main.
if [[ -f $CHART/Chart.yaml ]]; then
    CHART_VERSION=$(sed -n 's/^version: *//p' "$CHART/Chart.yaml")
fi
MCP_HOST_ENABLED=${MCP_HOST_ENABLED:-false}
TENANCY_ENABLED=${TENANCY_ENABLED:-false}
EMBEDDER_ENABLED=${EMBEDDER_ENABLED:-false}
# The search mode a browser starts with: words, semantic or hybrid. Unset, it
# follows the embedder: Both (hybrid) when it runs, Words when it does not.
if [[ $EMBEDDER_ENABLED == true ]]; then
    DEFAULT_SEARCH_MODE=${DEFAULT_SEARCH_MODE:-hybrid}
else
    DEFAULT_SEARCH_MODE=${DEFAULT_SEARCH_MODE:-words}
fi
SERVER_IMAGE_TAG=${SERVER_IMAGE_TAG:-}
WEBAPP_IMAGE_TAG=${WEBAPP_IMAGE_TAG:-}
EMBEDDER_IMAGE_TAG=${EMBEDDER_IMAGE_TAG:-}
MCP_IMAGE_TAG=${MCP_IMAGE_TAG:-}
# Keycloak's memory: empty keeps the chart's defaults (heap 384m from 128m,
# MALLOC_ARENA_MAX 2, request 768Mi, limit 1Gi). Raise the heap and the limit
# together; the limit needs about 450Mi beside the heap (metaspace, code
# caches, thread stacks, native buffers).
KEYCLOAK_HEAP=${KEYCLOAK_HEAP:-}
KEYCLOAK_HEAP_INITIAL=${KEYCLOAK_HEAP_INITIAL:-}
KEYCLOAK_MALLOC_ARENA_MAX=${KEYCLOAK_MALLOC_ARENA_MAX:-}
KEYCLOAK_MEMORY_REQUEST=${KEYCLOAK_MEMORY_REQUEST:-}
KEYCLOAK_MEMORY_LIMIT=${KEYCLOAK_MEMORY_LIMIT:-}

EG_NS=envoy-gateway-system
GATEWAY_CLASS=envoy-gateway
ENVOY_PROXY=aurelius-atlas-merged
HTTP_GATEWAY=http-edge
COREDNS_KEY=${NAMESPACE}-${RELEASE}.override
REALM=${REALM:-aurelius-atlas}
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

k() { kubectl --context "$KUBE_CONTEXT" "$@"; }
h() { "$HELM" --kube-context "$KUBE_CONTEXT" "$@"; }

# ── Reporting ────────────────────────────────────────────────────────────
REASON=""
CHANGES=0
BLOCKED=0
say() { printf '%-14s %s\n' "$1" "$2"; }

# step NAME: run check_NAME; in apply mode, apply_NAME and check again.
step() {
    local name=$1 fn=${1//-/_}
    REASON=""
    if "check_$fn"; then
        say "$name" "ok${REASON:+ ($REASON)}"
        return 0
    fi
    if [[ $MODE == check ]]; then
        if declare -F "apply_$fn" > /dev/null; then
            say "$name" "WOULD CHANGE: $REASON"
            CHANGES=$((CHANGES + 1))
        else
            say "$name" "BLOCKED: $REASON"
            BLOCKED=$((BLOCKED + 1))
        fi
        return 0
    fi
    if ! declare -F "apply_$fn" > /dev/null; then
        say "$name" "BLOCKED: $REASON"
        exit 3
    fi
    say "$name" "changing: $REASON"
    "apply_$fn"
    REASON=""
    if "check_$fn"; then
        say "$name" "ok${REASON:+ ($REASON)}"
    else
        say "$name" "FAILED after change: $REASON"
        exit 3
    fi
}

# ── Facts read once ──────────────────────────────────────────────────────
NODE_RG=""
PUBLIC_IP=""
HOSTS=()
KEYCLOAK_SVC=""

public_ip() {
    az network public-ip show -g "$NODE_RG" -n "$PUBLIC_IP_NAME" --query ipAddress -o tsv 2> /dev/null || true
}

# ── preflight ────────────────────────────────────────────────────────────
check_preflight() {
    local t missing=()
    for t in kubectl "$HELM" az dig curl python3; do
        command -v "$t" > /dev/null || missing+=("$t")
    done
    if ((${#missing[@]})); then
        REASON="missing tools: ${missing[*]}"
        return 1
    fi
    # The release step compares with a server dry run (`--dry-run=server`), which
    # Helm reads only from 3.13: an older one fails that dry run, so every check
    # reports the release as changed and every apply upgrades it again.
    local helm_version major minor
    helm_version=$("$HELM" version --template '{{.Version}}' 2> /dev/null)
    IFS=. read -r major minor _ <<< "${helm_version#v}"
    if [[ ! $major =~ ^[0-9]+$ || ! $minor =~ ^[0-9]+$ ]]; then
        REASON="cannot read the version of $HELM (${helm_version:-no answer}): Helm 3.13 or newer is needed"
        return 1
    fi
    if ((major < 3 || (major == 3 && minor < 13))); then
        REASON="Helm $helm_version is too old: install Helm 3.13 or newer (--dry-run=server)"
        return 1
    fi
    python3 -c 'import yaml' 2> /dev/null || {
        REASON="python3 has no PyYAML"
        return 1
    }
    kubectl config get-contexts "$KUBE_CONTEXT" > /dev/null 2>&1 || {
        REASON="no kubectl context $KUBE_CONTEXT"
        return 1
    }
    k get --raw /readyz > /dev/null 2>&1 || {
        REASON="cluster $KUBE_CONTEXT does not answer"
        return 1
    }
    NODE_RG=$(az aks show -g "$AKS_RESOURCE_GROUP" -n "$AKS_CLUSTER" --query nodeResourceGroup -o tsv 2> /dev/null) || {
        REASON="az cannot read AKS $AKS_CLUSTER (az login?)"
        return 1
    }
    [[ -n $DNS_RESOLVER ]] || DNS_RESOLVER=$(k -n kube-system get svc kube-dns -o jsonpath='{.spec.clusterIP}')
    [[ -n $POD_CIDR ]] || POD_CIDR=$(az aks show -g "$AKS_RESOURCE_GROUP" -n "$AKS_CLUSTER" --query networkProfile.podCidr -o tsv)
    [[ -n $POD_CIDR && $POD_CIDR != None ]] || {
        REASON="no pod CIDR on the cluster (classic Azure CNI?): set POD_CIDR to the pod subnet"
        return 1
    }
    PUBLIC_IP=$(public_ip)
    local client server
    client=$(kubectl version --client -o json | python3 -c 'import json,sys; print(json.load(sys.stdin)["clientVersion"]["minor"])')
    server=$(k version -o json 2> /dev/null | python3 -c 'import json,sys; print(json.load(sys.stdin)["serverVersion"]["minor"])')
    REASON="node RG $NODE_RG, resolver $DNS_RESOLVER, pod CIDR $POD_CIDR"
    if ((${server%%[!0-9]*} - ${client%%[!0-9]*} > 1)); then
        REASON+="; WARNING kubectl 1.$client is more than one minor behind the cluster 1.$server"
    fi
}

# ── render ───────────────────────────────────────────────────────────────
write_overlay() {
    local tenants="" t kc_tuning=""
    for t in ${TENANTS:-}; do tenants+="            - alias: $t"$'\n'; done
    # Only the Keycloak memory settings that are set, so an empty one keeps the chart's default.
    [[ -n $KEYCLOAK_HEAP ]] && kc_tuning+="    heap: \"$KEYCLOAK_HEAP\""$'\n'
    [[ -n $KEYCLOAK_HEAP_INITIAL ]] && kc_tuning+="    heapInitial: \"$KEYCLOAK_HEAP_INITIAL\""$'\n'
    [[ -n $KEYCLOAK_MALLOC_ARENA_MAX ]] && kc_tuning+="    mallocArenaMax: $KEYCLOAK_MALLOC_ARENA_MAX"$'\n'
    if [[ -n $KEYCLOAK_MEMORY_REQUEST || -n $KEYCLOAK_MEMORY_LIMIT ]]; then
        kc_tuning+="    resources:"$'\n'
        [[ -n $KEYCLOAK_MEMORY_REQUEST ]] && kc_tuning+="        requests: { cpu: 250m, memory: \"$KEYCLOAK_MEMORY_REQUEST\" }"$'\n'
        [[ -n $KEYCLOAK_MEMORY_LIMIT ]] && kc_tuning+="        limits: { memory: \"$KEYCLOAK_MEMORY_LIMIT\" }"$'\n'
    fi
    cat > "$WORK/values.yaml" << EOF
global:
    namespace: $NAMESPACE
    domain: $DOMAIN
    storageClass: $STORAGE_CLASS
    dnsResolver: $DNS_RESOLVER
    image:
        pullSecrets: [{ name: dhi-pull }, { name: ghcr-pull }]
    gateway:
        className: $GATEWAY_CLASS
        edge:
            issuerRef:
                name: $CLUSTER_ISSUER
                kind: ClusterIssuer
            certificate:
                privateKey:
                    algorithm: ECDSA
                    size: 256
    hosts:
        mcp:
            enabled: $MCP_HOST_ENABLED
atlas-webapp:
    image:
        tag: "$WEBAPP_IMAGE_TAG"
    config:
        defaultSearchMode: $DEFAULT_SEARCH_MODE
    nginx:
        trustedProxyCIDRs: ["$POD_CIDR"]
atlas-server:
    image:
        tag: "$SERVER_IMAGE_TAG"
    forwardedAllowIps: "$POD_CIDR"
    tenancy:
        enabled: $TENANCY_ENABLED
        tenants:${tenants:+$'\n'}${tenants:- []}
    embedding:
        enabled: $EMBEDDER_ENABLED
atlas-embedder:
    enabled: $EMBEDDER_ENABLED
    image:
        tag: "$EMBEDDER_IMAGE_TAG"
atlas-mcp:
    image:
        tag: "$MCP_IMAGE_TAG"
atlas-keycloak:
${kc_tuning}    networkPolicy:
        egress:
            identityProviders:
                enabled: ${KEYCLOAK_IDP_EGRESS:-false}
EOF
}

check_render() {
    write_overlay
    if ! "$HELM" template "$RELEASE" "$CHART" --version "$CHART_VERSION" -n "$NAMESPACE" \
        -f "$WORK/values.yaml" > "$WORK/render.yaml" 2> "$WORK/render.err"; then
        REASON="helm template failed: $(tail -1 "$WORK/render.err")"
        return 1
    fi
    local facts
    facts=$(python3 - "$WORK/render.yaml" << 'EOF'
import sys, yaml
hosts, kc = [], ""
for d in yaml.safe_load_all(open(sys.argv[1])):
    if not d:
        continue
    if d["kind"] == "Gateway":
        hosts += [l["hostname"] for l in d["spec"]["listeners"] if l.get("hostname")]
    if d["kind"] == "Service" and any(p.get("name") == "https-issuer" for p in d["spec"]["ports"]):
        kc = d["metadata"]["name"]
print(kc, *sorted(set(hosts)))
EOF
    )
    read -r KEYCLOAK_SVC HOSTS_LINE <<< "$facts"
    read -r -a HOSTS <<< "$HOSTS_LINE"
    [[ -n $KEYCLOAK_SVC && ${#HOSTS[@]} -gt 0 ]] || {
        REASON="the render has no Gateway hosts or Keycloak issuer Service"
        return 1
    }
    REASON="hosts ${HOSTS[*]}; Keycloak Service $KEYCLOAK_SVC"
}

# ── namespace ────────────────────────────────────────────────────────────
check_namespace() {
    k get namespace "$NAMESPACE" > /dev/null 2>&1 || {
        REASON="namespace $NAMESPACE missing"
        return 1
    }
    local other
    other=$(h list -n "$NAMESPACE" -q | grep -vx "$RELEASE" || true)
    [[ -z $other ]] || REASON="WARNING other releases in $NAMESPACE: $other"
}
apply_namespace() { k create namespace "$NAMESPACE"; }

# ── envoy-gateway ────────────────────────────────────────────────────────
check_envoy_gateway() {
    local v
    v=$(h list -n "$EG_NS" -f '^eg$' -o json | python3 -c 'import json,sys; r=json.load(sys.stdin); print(r[0]["chart"]+" "+r[0]["status"] if r else "")')
    [[ $v == "gateway-helm-$ENVOY_GATEWAY_VERSION deployed" ]] || {
        REASON="release eg is '${v:-absent}', want gateway-helm-$ENVOY_GATEWAY_VERSION deployed"
        return 1
    }
    k -n "$EG_NS" rollout status deploy/envoy-gateway --timeout=5s > /dev/null 2>&1 || {
        REASON="the envoy-gateway controller is not ready"
        return 1
    }
}
apply_envoy_gateway() {
    h upgrade --install eg oci://docker.io/envoyproxy/gateway-helm --version "$ENVOY_GATEWAY_VERSION" \
        -n "$EG_NS" --create-namespace --wait
}

# ── public-ip ────────────────────────────────────────────────────────────
check_public_ip() {
    PUBLIC_IP=$(public_ip)
    [[ -n $PUBLIC_IP ]] || {
        REASON="no public IP $PUBLIC_IP_NAME in $NODE_RG"
        return 1
    }
    REASON=$PUBLIC_IP
}
apply_public_ip() {
    local loc
    loc=$(az aks show -g "$AKS_RESOURCE_GROUP" -n "$AKS_CLUSTER" --query location -o tsv)
    az network public-ip create -g "$NODE_RG" -n "$PUBLIC_IP_NAME" -l "$loc" \
        --sku Standard --allocation-method Static --version IPv4 -o none
}

# ── gatewayclass ─────────────────────────────────────────────────────────
gatewayclass_yaml() {
    cat << EOF
apiVersion: gateway.envoyproxy.io/v1alpha1
kind: EnvoyProxy
metadata:
    name: $ENVOY_PROXY
    namespace: $EG_NS
spec:
    mergeGateways: true
    provider:
        type: Kubernetes
        kubernetes:
            envoyService:
                annotations:
                    service.beta.kubernetes.io/azure-pip-name: $PUBLIC_IP_NAME
                    service.beta.kubernetes.io/azure-load-balancer-resource-group: $NODE_RG
---
apiVersion: gateway.networking.k8s.io/v1
kind: GatewayClass
metadata:
    name: $GATEWAY_CLASS
spec:
    controllerName: gateway.envoyproxy.io/gatewayclass-controller
    parametersRef:
        group: gateway.envoyproxy.io
        kind: EnvoyProxy
        name: $ENVOY_PROXY
        namespace: $EG_NS
EOF
}
check_gatewayclass() {
    local merge pip ref
    merge=$(k -n "$EG_NS" get envoyproxy "$ENVOY_PROXY" -o jsonpath='{.spec.mergeGateways}' 2> /dev/null || true)
    pip=$(k -n "$EG_NS" get envoyproxy "$ENVOY_PROXY" -o jsonpath='{.spec.provider.kubernetes.envoyService.annotations.service\.beta\.kubernetes\.io/azure-pip-name}' 2> /dev/null || true)
    ref=$(k get gatewayclass "$GATEWAY_CLASS" -o jsonpath='{.spec.parametersRef.name}' 2> /dev/null || true)
    [[ $merge == true && $pip == "$PUBLIC_IP_NAME" && $ref == "$ENVOY_PROXY" ]] || {
        REASON="EnvoyProxy merge=${merge:-none} ip=${pip:-none}, GatewayClass parameters=${ref:-none}"
        return 1
    }
    [[ $(k get gatewayclass "$GATEWAY_CLASS" -o jsonpath='{.status.conditions[?(@.type=="Accepted")].status}') == True ]] || {
        REASON="GatewayClass $GATEWAY_CLASS not accepted"
        return 1
    }
}
apply_gatewayclass() { gatewayclass_yaml | k apply -f -; }

# ── trust-manager ────────────────────────────────────────────────────────
check_trust_manager() {
    local ns
    if ! h status trust-manager -n cert-manager > /dev/null 2>&1; then
        REASON="trust-manager not installed"
        return 1
    fi
    ns=$(h get values trust-manager -n cert-manager -o json | python3 -c 'import json,sys; print(((json.load(sys.stdin) or {}).get("app") or {}).get("trust",{}).get("namespace",""))')
    if [[ $ns != "$NAMESPACE" ]]; then
        # Not an apply: trust-manager reads from ONE namespace per cluster,
        # and moving it would break whatever uses the current one.
        unset -f apply_trust_manager
        REASON="trust-manager's trust namespace is '${ns:-cert-manager}', not $NAMESPACE; it serves one namespace per cluster"
        return 1
    fi
    # Its chart grants it Secrets in the trust namespace through a Role there,
    # which goes when the namespace is deleted. Without it the Bundle never
    # fills the backend-CA ConfigMap and Envoy answers 500 for every TLS backend.
    if [[ $(k auth can-i list secrets -n "$NAMESPACE" --as=system:serviceaccount:cert-manager:trust-manager 2> /dev/null) != yes ]]; then
        REASON="trust-manager may not read Secrets in $NAMESPACE (its Role went with the namespace)"
        return 1
    fi
}
apply_trust_manager() {
    h upgrade --install trust-manager oci://quay.io/jetstack/charts/trust-manager \
        --version "$TRUST_MANAGER_VERSION" -n cert-manager --set app.trust.namespace="$NAMESPACE" --wait
}

# ── cert-manager ─────────────────────────────────────────────────────────
check_cert_manager() {
    local spec
    [[ -n $PUBLIC_IP ]] || {
        REASON="waits for the public IP"
        return 1
    }
    spec=$(k -n cert-manager get deploy cert-manager -o json)
    python3 -c '
import json, sys
s = json.load(sys.stdin)["spec"]["template"]["spec"]
args = s["containers"][0].get("args", [])
want = {sys.argv[1]: sorted(sys.argv[2:])}
have = {a["ip"]: sorted(a["hostnames"]) for a in s.get("hostAliases") or []}
sys.exit(0 if "--enable-gateway-api" in args and have == want else 1)
' "$PUBLIC_IP" "${HOSTS[@]}" <<< "$spec" || {
        REASON="Gateway API support or the edge host aliases (${HOSTS[*]} -> $PUBLIC_IP) missing"
        return 1
    }
    k -n cert-manager rollout status deploy/cert-manager --timeout=5s > /dev/null 2>&1 || {
        REASON="cert-manager is not ready"
        return 1
    }
}
apply_cert_manager() {
    local installed hosts_json
    installed=$(h list -n cert-manager -f '^cert-manager$' -o json | python3 -c 'import json,sys; print(json.load(sys.stdin)[0]["chart"])')
    [[ $installed == "cert-manager-$CERT_MANAGER_VERSION" ]] || {
        echo "cert-manager is $installed, settings say $CERT_MANAGER_VERSION: refusing to change its version" >&2
        exit 3
    }
    hosts_json=$(printf '"%s",' "${HOSTS[@]}")
    h upgrade cert-manager cert-manager --repo https://charts.jetstack.io --version "$CERT_MANAGER_VERSION" \
        -n cert-manager --reuse-values \
        --set-json 'extraArgs=["--enable-gateway-api"]' \
        --set-json "hostAliases=[{\"ip\":\"$PUBLIC_IP\",\"hostnames\":[${hosts_json%,}]}]" \
        --wait
}

# ── pull-secrets ─────────────────────────────────────────────────────────
secret_registry() {
    k -n "$NAMESPACE" get secret "$1" -o jsonpath='{.data.\.dockerconfigjson}' 2> /dev/null |
        base64 -d 2> /dev/null | python3 -c 'import json,sys; print(" ".join(json.load(sys.stdin)["auths"]))' 2> /dev/null || true
}
check_pull_secrets() {
    local d g
    d=$(secret_registry dhi-pull)
    g=$(secret_registry ghcr-pull)
    [[ $d == dhi.io && $g == ghcr.io ]] || {
        REASON="dhi-pull=${d:-missing} ghcr-pull=${g:-missing}"
        return 1
    }
}
apply_pull_secrets() {
    if [[ -z $(secret_registry dhi-pull) ]]; then
        : "${DHI_USER:?set DHI_USER} ${DHI_TOKEN:?set DHI_TOKEN}"
        k -n "$NAMESPACE" create secret docker-registry dhi-pull \
            --docker-server=dhi.io --docker-username="$DHI_USER" --docker-password="$DHI_TOKEN"
    fi
    if [[ -z $(secret_registry ghcr-pull) ]]; then
        : "${GHCR_USER:?set GHCR_USER} ${GHCR_TOKEN:?set GHCR_TOKEN}"
        k -n "$NAMESPACE" create secret docker-registry ghcr-pull \
            --docker-server=ghcr.io --docker-username="$GHCR_USER" --docker-password="$GHCR_TOKEN"
    fi
}

# ── coredns ──────────────────────────────────────────────────────────────
coredns_rule() {
    echo "rewrite stop name auth.$DOMAIN $KEYCLOAK_SVC.$NAMESPACE.svc.cluster.local"
}
check_coredns() {
    local have
    have=$(k -n kube-system get configmap coredns-custom -o json 2> /dev/null |
        python3 -c 'import json,sys; print(json.load(sys.stdin).get("data",{}).get(sys.argv[1],"").strip())' "$COREDNS_KEY" || true)
    [[ $have == "$(coredns_rule)" ]] || {
        REASON="coredns-custom key $COREDNS_KEY is '${have:-absent}'"
        return 1
    }
}
apply_coredns() {
    local patch
    patch=$(python3 -c 'import json,sys; print(json.dumps({"data": {sys.argv[1]: sys.argv[2] + "\n"}}))' "$COREDNS_KEY" "$(coredns_rule)")
    if k -n kube-system get configmap coredns-custom > /dev/null 2>&1; then
        k -n kube-system patch configmap coredns-custom --type merge -p "$patch"
    else
        k -n kube-system create configmap coredns-custom --from-literal="$COREDNS_KEY=$(coredns_rule)"
    fi
    k -n kube-system rollout restart deployment coredns
    k -n kube-system rollout status deployment coredns --timeout=120s
}

# ── http-edge ────────────────────────────────────────────────────────────
# One port-80 Gateway for the whole cluster, beside the release's own 443
# Gateway on the same IP (the EnvoyProxy merges them). Any namespace may
# attach to it: cert-manager puts its challenge routes in the namespace of the
# Certificate.
http_edge_yaml() {
    local hostnames="" x
    for x in "${HOSTS[@]}"; do hostnames+="        - $x"$'\n'; done
    cat << EOF
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
    name: $HTTP_GATEWAY
    namespace: $EG_NS
spec:
    gatewayClassName: $GATEWAY_CLASS
    listeners:
        - name: http
          port: 80
          protocol: HTTP
          allowedRoutes:
              namespaces:
                  from: All
---
# Browsers that come in on http go to https. cert-manager's challenge routes
# match an exact path and so take precedence over this prefix match.
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
    name: $RELEASE-https-redirect
    namespace: $NAMESPACE
spec:
    parentRefs:
        - name: $HTTP_GATEWAY
          namespace: $EG_NS
          sectionName: http
    hostnames:
$hostnames    rules:
        - matches:
              - path: { type: PathPrefix, value: / }
          filters:
              - type: RequestRedirect
                requestRedirect: { scheme: https, statusCode: 301 }
---
# The chart denies all ingress in the namespace; the ACME solver pods
# cert-manager starts here must still be reachable from the Envoy proxies.
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
    name: $RELEASE-acme-solver
    namespace: $NAMESPACE
spec:
    podSelector:
        matchLabels:
            acme.cert-manager.io/http01-solver: "true"
    policyTypes: [Ingress]
    ingress:
        - from:
              - namespaceSelector:
                    matchLabels:
                        kubernetes.io/metadata.name: $EG_NS
          ports:
              - { port: 8089, protocol: TCP }
EOF
}
gateway_address() {
    k -n "$EG_NS" get gateway "$HTTP_GATEWAY" -o jsonpath='{.status.addresses[0].value}' 2> /dev/null || true
}
check_http_edge() {
    if ! k diff -f - <<< "$(http_edge_yaml)" > /dev/null 2>&1; then
        REASON="the port-80 Gateway, the redirect route or the solver policy is missing or differs"
        return 1
    fi
    local addr
    addr=$(gateway_address)
    [[ $addr == "$PUBLIC_IP" ]] || {
        REASON="Gateway $HTTP_GATEWAY has address '${addr:-none}', want $PUBLIC_IP"
        return 1
    }
}
apply_http_edge() {
    http_edge_yaml | k apply -f -
    local _
    for _ in $(seq 1 30); do
        [[ $(gateway_address) == "$PUBLIC_IP" ]] && return 0
        sleep 10
    done
}

# ── issuer ───────────────────────────────────────────────────────────────
# The one solver the Let's Encrypt issuer keeps: HTTP-01 through the port-80
# Gateway, for every name.
issuer_solvers() {
    cat << EOF
[{"http01": {"gatewayHTTPRoute": {"parentRefs": [{"group": "gateway.networking.k8s.io", "kind": "Gateway", "name": "$HTTP_GATEWAY", "namespace": "$EG_NS", "sectionName": "http"}]}}}]
EOF
}
check_issuer() {
    k get clusterissuer "$CLUSTER_ISSUER" > /dev/null 2>&1 || {
        unset -f apply_issuer
        REASON="ClusterIssuer $CLUSTER_ISSUER not found"
        return 1
    }
    local have want
    have=$(k get clusterissuer "$CLUSTER_ISSUER" -o json | python3 -c 'import json,sys; print(json.dumps(json.load(sys.stdin)["spec"]["acme"]["solvers"], sort_keys=True))')
    want=$(issuer_solvers | python3 -c 'import json,sys; print(json.dumps(json.load(sys.stdin), sort_keys=True))')
    [[ $have == "$want" ]] || {
        REASON="its solvers are $have; want only HTTP-01 via Gateway $EG_NS/$HTTP_GATEWAY"
        return 1
    }
}
apply_issuer() {
    k patch clusterissuer "$CLUSTER_ISSUER" --type merge \
        -p "{\"spec\":{\"acme\":{\"solvers\":$(issuer_solvers | tr -d '\n')}}}"
}

# ── dns ──────────────────────────────────────────────────────────────────
# Asks a public resolver, so the answer is what Let's Encrypt will see.
check_dns() {
    local x got wrong=()
    [[ -n $PUBLIC_IP ]] || {
        REASON="waits for the public IP"
        return 1
    }
    for x in "${HOSTS[@]}"; do
        got=$(dig +short A "$x" @1.1.1.1 | tail -1)
        [[ $got == "$PUBLIC_IP" ]] || wrong+=("$x -> ${got:-nothing}")
    done
    ((${#wrong[@]} == 0)) || {
        REASON="create A records to $PUBLIC_IP at your DNS provider, then run again: ${wrong[*]}"
        return 1
    }
}

# ── release ──────────────────────────────────────────────────────────────
check_release() {
    local status
    status=$(h list -n "$NAMESPACE" -f "^$RELEASE\$" -o json | python3 -c 'import json,sys; r=json.load(sys.stdin); print(r[0]["chart"]+" "+r[0]["status"] if r else "")')
    [[ -n $status ]] || {
        REASON="release $RELEASE not installed"
        return 1
    }
    [[ $status == "aurelius-atlas-$CHART_VERSION deployed" ]] || {
        REASON="release is '$status', want aurelius-atlas-$CHART_VERSION deployed"
        return 1
    }
    h get values "$RELEASE" -n "$NAMESPACE" -o json > "$WORK/live.json"
    python3 - "$WORK/live.json" "$WORK/values.yaml" << 'EOF' || {
import json, sys, yaml
sys.exit(0 if json.load(open(sys.argv[1])) == yaml.safe_load(open(sys.argv[2])) else 1)
EOF
        REASON="the release's values differ from the settings"
        return 1
    }
    # A published version is fixed, but a chart in this checkout changes under
    # the same version number: compare what an upgrade would deploy (a server
    # dry run, so generated secrets keep their live values) with the release.
    [[ -f $CHART/Chart.yaml ]] || return 0
    h get manifest "$RELEASE" -n "$NAMESPACE" | grep -v '^[[:space:]]*$' > "$WORK/live-manifest.yaml"
    h upgrade "$RELEASE" "$CHART" -n "$NAMESPACE" -f "$WORK/values.yaml" --dry-run=server \
        > "$WORK/dry-run.txt" 2> "$WORK/dry-run.err" || {
        REASON="the upgrade's dry run fails: $(tail -1 "$WORK/dry-run.err")"
        return 1
    }
    sed -n '/^MANIFEST:$/,/^NOTES:$/p' "$WORK/dry-run.txt" | sed '1d;$d' |
        grep -v '^[[:space:]]*$' > "$WORK/new-manifest.yaml" || true
    cmp -s "$WORK/live-manifest.yaml" "$WORK/new-manifest.yaml" || {
        REASON="the chart in $CHART renders differently from the release (changed templates)"
        return 1
    }
}
apply_release() {
    # No --wait: a pod that never gets ready would leave the release stuck in
    # pending-install; `verify` watches instead.
    h upgrade --install "$RELEASE" "$CHART" --version "$CHART_VERSION" \
        -n "$NAMESPACE" -f "$WORK/values.yaml"
}

# ── realm-theme ──────────────────────────────────────────────────────────
# The five realm settings 10.18's realm file carries (CHT-150), as kcadm -s args.
REALM_THEME=(-s loginTheme=aurelius -s accountTheme=aurelius -s internationalizationEnabled=true
    -s 'supportedLocales=["en","nl"]' -s defaultLocale=en)

# kcadm SCRIPT: runs SCRIPT in the Keycloak pod after signing kcadm in as the
# bootstrap admin. The admin's name and password travel on stdin, never on a
# command line, and the session and its truststore (the chart's CA) live in a
# temporary folder that is removed afterwards. $K and $C in SCRIPT call kcadm.
kcadm() {
    local secret user pass
    secret=${RELEASE}-keycloak-admin
    user=$(k -n "$NAMESPACE" get secret "$secret" -o jsonpath='{.data.user}' | base64 -d)
    pass=$(k -n "$NAMESPACE" get secret "$secret" -o jsonpath='{.data.password}' | base64 -d)
    printf '%s\n%s\n' "$user" "$pass" | k -n "$NAMESPACE" exec -i "$KEYCLOAK_SVC-0" -c keycloak -- sh -c "
set -e
read -r U; read -r P
T=\$(mktemp -d); trap 'rm -rf \$T' EXIT
keytool -importcert -noprompt -alias ca -file /etc/aurelius-atlas/tls/ca.crt \
    -keystore \$T/trust.p12 -storetype PKCS12 -storepass truststore > /dev/null 2>&1
K=/opt/keycloak/bin/kcadm.sh; C=\"--config \$T/kcadm.config\"
\$K config truststore \$C --trustpass truststore \$T/trust.p12 > /dev/null
\$K config credentials \$C --server https://$KEYCLOAK_SVC:8443 --realm master --user \"\$U\" --password \"\$P\" > /dev/null 2>&1
$1"
}
check_realm_theme() {
    local have
    # Naming a theme Keycloak cannot find breaks the sign-in page: the chart
    # that ships it (10.18) must be installed first.
    if ! k -n "$NAMESPACE" exec "$KEYCLOAK_SVC-0" -c keycloak -- test -f /opt/keycloak/themes/aurelius/login/theme.properties 2> /dev/null; then
        unset -f apply_realm_theme
        REASON="$KEYCLOAK_SVC-0 has no theme aurelius: install a chart version with 10.18 first"
        return 1
    fi
    have=$(kcadm "\$K get realms/$REALM \$C --fields loginTheme,accountTheme,internationalizationEnabled,supportedLocales,defaultLocale" 2> /dev/null) || {
        REASON="cannot read realm $REALM through kcadm in $KEYCLOAK_SVC-0"
        return 1
    }
    python3 -c '
import json, sys
have = json.loads(sys.stdin.read())
want = {"loginTheme": "aurelius", "accountTheme": "aurelius", "internationalizationEnabled": True,
        "supportedLocales": ["en", "nl"], "defaultLocale": "en"}
diff = {k: have.get(k) for k in want if have.get(k) != want[k]}
print(json.dumps(diff))
sys.exit(1 if diff else 0)
' <<< "$have" > "$WORK/theme-diff" || {
        REASON="realm $REALM differs: $(cat "$WORK/theme-diff")"
        return 1
    }
}
apply_realm_theme() {
    kcadm "\$K update realms/$REALM \$C ${REALM_THEME[*]@Q}"
}

# ── verify ───────────────────────────────────────────────────────────────
check_verify() {
    local c
    for c in "$RELEASE-edge-tls" "$RELEASE-keycloak-edge-tls"; do
        k -n "$NAMESPACE" wait --for=condition=Ready "certificate/$c" --timeout=1s > /dev/null 2>&1 || {
            REASON="certificate $c not ready (kubectl -n $NAMESPACE get challenges)"
            return 1
        }
    done
    for c in "https://$DOMAIN/api/atlas/admin/liveness" "https://auth.$DOMAIN/realms/aurelius-atlas"; do
        curl -sf -o /dev/null --max-time 10 "$c" || {
            REASON="$c does not answer with a trusted certificate yet"
            return 1
        }
    done
    REASON="the edge answers with trusted certificates"
}
apply_verify() {
    local _
    for _ in $(seq 1 60); do
        REASON=""
        check_verify && return 0
        echo "  waiting: $REASON"
        sleep 20
    done
}

# ── Run ──────────────────────────────────────────────────────────────────
echo "== $MODE: $RELEASE in $NAMESPACE on $KUBE_CONTEXT, domain $DOMAIN, chart $CHART_VERSION"
step preflight
step render
step namespace
step envoy-gateway
step public-ip
step gatewayclass
step trust-manager
step cert-manager
step pull-secrets
step coredns
step http-edge
step issuer
step dns
step release
step realm-theme
step verify
if [[ $MODE == check ]]; then
    echo "== check: $CHANGES step(s) would change, $BLOCKED blocked"
else
    echo "== done"
fi
