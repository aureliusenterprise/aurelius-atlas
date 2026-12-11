"""Chart-contract suite for the umbrella's Gateway-API edge (CHT-29..32, 10.3a).

The edge is one Gateway with one HTTPS listener per enabled browser host, one
coarse HTTPRoute per listener, and a BackendTLSPolicy only where the backend
speaks TLS (DD-285, DD-270 — webapp/server/keycloak TLS, Grafana the lone
plaintext backend). The listener set, the SAN list on the shared edge leaf,
and the legacy collector token all follow from the same enabled flags, so the
matrix renders are the interesting part — each render here is a scenario.
"""

import base64
from typing import Any
from unittest.mock import ANY

import pytest
from conftest import (
    UMBRELLA_CHART,
    WORKSPACE,
    container,
    env_map,
    env_value,
    find,
    find_all,
    helm_render,
    helm_render_fails,
    names,
    peer_labels,
    pinned_ref,
    pod_spec,
)

TEST_VALUES = (UMBRELLA_CHART / "tests/values.test.yaml",)


@pytest.mark.covers(rules=["CHT-29", "CHT-135"])
def test__gateway_listeners_per_enabled_host(umbrella_docs: list[dict[str, Any]]) -> None:
    """One HTTPS listener per browser host; keycloak reuses its own cert."""
    gateway = find(umbrella_docs, "Gateway", "atlas")
    assert gateway["spec"]["gatewayClassName"] == "envoy-gateway"
    listeners = {lst["name"]: lst for lst in gateway["spec"]["listeners"]}
    # Grafana rides the edge by default (CHT-132, DD-653): its login is the
    # realm's, and root_url needs the host (DD-654) — port-forward-only is
    # the opt-out now. The names read by product role (CHT-135, DD-658).
    assert set(listeners) == {"app", "auth", "o11y"}
    for listener in listeners.values():
        assert listener["port"] == 443
        assert listener["protocol"] == "HTTPS"
        assert listener["allowedRoutes"]["namespaces"]["from"] == "Same"
        assert listener["tls"]["mode"] == "Terminate"
    assert listeners["app"]["hostname"] == "atlas.example"
    assert listeners["app"]["tls"]["certificateRefs"] == [{"name": "atlas-edge-tls", "kind": "Secret"}]
    # Keycloak's listener reuses the cert its own chart issues (CHT-29).
    assert listeners["auth"]["hostname"] == "auth.atlas.example"
    assert listeners["auth"]["tls"]["certificateRefs"] == [{"name": "atlas-keycloak-tls", "kind": "Secret"}]
    # The chart never renders a GatewayClass — it is a runbook prerequisite.
    assert "GatewayClass" not in {d["kind"] for d in umbrella_docs}


@pytest.mark.covers(rules=["CHT-29"])
def test__edge_leaf_covers_the_browser_hosts(umbrella_docs: list[dict[str, Any]]) -> None:
    """The shared edge cert's SANs: app + o11y (default-on, CHT-132); auth is not (its chart owns it)."""
    cert = find(umbrella_docs, "Certificate", "atlas-edge-tls")
    assert cert["spec"]["dnsNames"] == ["atlas.example", "observability.atlas.example"]
    assert cert["spec"]["secretName"] == "atlas-edge-tls"
    assert cert["spec"]["issuerRef"]["name"] == "aurelius-atlas-selfsigned"


@pytest.mark.covers(rules=["CHT-29"])
def test__all_hosts_widen_listeners_and_sans() -> None:
    """Dashboard + grafana on: four listeners, three SANs on the shared leaf."""
    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("global.hosts.dashboard.enabled=true", "global.hosts.o11y.enabled=true"),
    )
    gateway = find(docs, "Gateway", "atlas")
    assert {lst["name"] for lst in gateway["spec"]["listeners"]} == {"app", "auth", "dashboard", "o11y"}
    cert = find(docs, "Certificate", "atlas-edge-tls")
    assert cert["spec"]["dnsNames"] == ["atlas.example", "dashboard.atlas.example", "observability.atlas.example"]
    # The shared leaf serves the non-auth listeners; auth keeps its own.
    for listener in gateway["spec"]["listeners"]:
        expected = "atlas-keycloak-tls" if listener["name"] == "auth" else "atlas-edge-tls"
        assert listener["tls"]["certificateRefs"][0]["name"] == expected, listener["name"]


@pytest.mark.covers(rules=["CHT-29"])
def test__disabled_component_loses_its_listener() -> None:
    """Webapp off drops the app listener — the auth-only render survives."""
    docs = helm_render(UMBRELLA_CHART, value_files=TEST_VALUES, sets=("atlas-webapp.enabled=false",))
    gateway = find(docs, "Gateway", "atlas")
    assert {lst["name"] for lst in gateway["spec"]["listeners"]} == {"auth", "o11y"}
    assert names(docs, "HTTPRoute") == {"atlas-auth", "atlas-o11y"}


@pytest.mark.covers(rules=["CHT-29"])
def test__gateway_off_renders_no_edge_at_all() -> None:
    """global.gateway.enabled=false: no Gateway, routes, policies, or edge cert."""
    docs = helm_render(UMBRELLA_CHART, value_files=TEST_VALUES, sets=("global.gateway.enabled=false",))
    kinds = {d["kind"] for d in docs}
    assert not {"Gateway", "HTTPRoute", "BackendTLSPolicy"} & kinds
    assert "atlas-edge-tls" not in names(docs, "Certificate")


@pytest.mark.covers(rules=["CHT-29"])
def test__gateway_without_hosts_fails_loudly() -> None:
    """An enabled Gateway with no resolvable host is a misconfiguration."""
    stderr = helm_render_fails(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=(
            "global.hosts.app.enabled=false",
            "global.hosts.auth.enabled=false",
            "global.hosts.o11y.enabled=false",  # default-on since DD-653: switch it off too
        ),
    )
    assert "no browser host resolves" in stderr


@pytest.mark.covers(rules=["CHT-30"])
def test__one_route_per_listener_with_one_backend(umbrella_docs: list[dict[str, Any]]) -> None:
    """Each listener gets its own pinned-hostname HTTPRoute, one backend each."""
    routes = find_all(umbrella_docs, "HTTPRoute")
    assert {r["metadata"]["name"] for r in routes} == {"atlas-app", "atlas-auth", "atlas-o11y"}
    for route in routes:
        (parent,) = route["spec"]["parentRefs"]
        assert parent["name"] == "atlas"
        assert parent["sectionName"] == route["metadata"]["name"].removeprefix("atlas-")
        (rule,) = route["spec"]["rules"]
        assert len(rule["backendRefs"]) == 1
    route = find(umbrella_docs, "HTTPRoute", "atlas-app")
    assert route["spec"]["hostnames"] == ["atlas.example"]
    assert route["spec"]["rules"][0]["backendRefs"] == [{"name": "atlas-webapp", "port": 8080}]


@pytest.mark.covers(rules=["CHT-30", "CHT-127"])
def test__backend_tls_policies_pin_the_trusted_ca(umbrella_docs: list[dict[str, Any]]) -> None:
    """Every TLS backend (webapp, DD-270; keycloak) gets a CA-pinned BackendTLSPolicy.

    The pin names the backend-CA ConfigMap, not the CA Secret: a managed
    Gateway (GKE) rejects a Secret caCertificateRefs outright while the API
    allows both kinds, so a trust-manager Bundle carries the PEM across (DD-652).
    """
    policies = {p["metadata"]["name"]: p for p in find_all(umbrella_docs, "BackendTLSPolicy")}
    assert set(policies) == {"atlas-atlas-keycloak", "atlas-atlas-webapp"}
    webapp_policy = policies["atlas-atlas-webapp"]
    assert webapp_policy["spec"]["targetRefs"][0]["name"] == "atlas-webapp"
    assert webapp_policy["spec"]["validation"]["hostname"] == "atlas-webapp"
    policy = policies["atlas-atlas-keycloak"]
    (target,) = policy["spec"]["targetRefs"]
    assert target == {"group": "", "kind": "Service", "name": "atlas-keycloak"}
    assert policy["apiVersion"] == "gateway.networking.k8s.io/v1"
    assert policy["spec"]["validation"]["hostname"] == "atlas-keycloak"
    assert policy["spec"]["validation"]["caCertificateRefs"] == [
        {"group": "", "kind": "ConfigMap", "name": "atlas-backend-ca"}
    ]


@pytest.mark.covers(rules=["CHT-127"])
def test__backend_ca_bundle_replaces_the_sync_job(umbrella_docs: list[dict[str, Any]]) -> None:
    """The trust-root sync is one trust-manager Bundle — no Job, no RBAC (DD-652).

    The Bundle names the CA Secret as its source and the release namespace as
    its only target. Sources must live in trust-manager's trust namespace, so
    the runbook installs that controller with app.trust.namespace pointed at
    the release namespace.
    """
    (bundle,) = find_all(umbrella_docs, "Bundle")
    assert bundle["apiVersion"] == "trust.cert-manager.io/v1alpha1"
    assert bundle["metadata"] == {"name": "atlas-backend-ca", "labels": ANY}
    # Cluster-scoped: no namespace of its own — the selector below is what
    # keeps the target out of every other namespace.
    assert "namespace" not in bundle["metadata"]
    (source,) = bundle["spec"]["sources"]
    assert source["secret"] == {"name": "aurelius-atlas-selfsigned-ca", "key": "ca.crt"}
    assert bundle["spec"]["target"]["configMap"] == {"key": "ca.crt"}
    assert bundle["spec"]["target"]["namespaceSelector"] == {"matchLabels": {"kubernetes.io/metadata.name": "atlas"}}
    # The controller owns the target ConfigMap (DD-652). The chart must not
    # render one of its own, or it fights the owned copy on every install.
    assert "atlas-backend-ca" not in names(umbrella_docs, "ConfigMap")
    # The whole hook-Job machinery is gone: no Job, no sync RBAC (DD-644/648).
    assert not find_all(umbrella_docs, "Job")
    assert "atlas-ca-sync" not in names(umbrella_docs, "Role")
    assert "atlas-ca-sync" not in names(umbrella_docs, "ServiceAccount")
    # BYO trust root: the Bundle follows the caBundle Secret's name (the
    # umbrella renders that Secret itself, so it exists for the source).
    byo = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=(
            "global.trust.createIssuer=false",
            "global.trust.caBundle=placeholder-pem",
            "global.trust.caSecretName=brought-by-operators",
        ),
    )
    (byo_bundle,) = find_all(byo, "Bundle")
    assert byo_bundle["spec"]["sources"][0]["secret"]["name"] == "brought-by-operators"
    assert find(byo, "Secret", "brought-by-operators")
    # gateway off takes the whole edge machinery with it (CHT-29 pattern).
    docs = helm_render(UMBRELLA_CHART, value_files=TEST_VALUES, sets=("global.gateway.enabled=false",))
    assert not find_all(docs, "Bundle")


@pytest.mark.covers(rules=["CHT-30"])
def test__dashboard_route_joins_server_with_a_tls_policy() -> None:
    """The dashboard host: server backend on 21000 + a second BackendTLSPolicy."""
    docs = helm_render(UMBRELLA_CHART, value_files=TEST_VALUES, sets=("global.hosts.dashboard.enabled=true",))
    route = find(docs, "HTTPRoute", "atlas-dashboard")
    assert route["spec"]["rules"][0]["backendRefs"] == [{"name": "atlas-server", "port": 21000}]
    policies = {p["metadata"]["name"]: p for p in find_all(docs, "BackendTLSPolicy")}
    assert set(policies) == {"atlas-atlas-keycloak", "atlas-atlas-server", "atlas-atlas-webapp"}
    assert policies["atlas-atlas-server"]["spec"]["targetRefs"][0]["name"] == "atlas-server"
    # grafana's route (when on) is the plaintext one — no policy.
    docs_g = helm_render(UMBRELLA_CHART, value_files=TEST_VALUES, sets=("global.hosts.o11y.enabled=true",))
    assert find(docs_g, "HTTPRoute", "atlas-o11y")["spec"]["rules"][0]["backendRefs"] == [
        {"name": "atlas-observability-grafana", "port": 3000}
    ]
    assert {p["metadata"]["name"] for p in find_all(docs_g, "BackendTLSPolicy")} == {
        "atlas-atlas-keycloak",
        "atlas-atlas-webapp",
    }


@pytest.mark.covers(rules=["MCP-33", "MCP-34", "MCP-35", "MCP-36", "MCP-37"])
def test__mcp_host_joins_the_edge_as_a_tls_backend() -> None:
    """The agent front door on its own host (21.4, DD-960/DD-961).

    One enable flag earns the full edge set: listener, route pinned to
    mcp.<domain>, BackendTLSPolicy (the app serves TLS, DD-895), HTTPS
    health check on /liveness (MCP-15's path), cert SAN, and the
    atlas-edge-mcp allow. Off by default: the stock render has none of it,
    and the apex /mcp proxy on the webapp stays (MCP-37 — this increment
    touches no webapp file).
    """
    docs = helm_render(UMBRELLA_CHART, value_files=TEST_VALUES, sets=("global.hosts.mcp.enabled=true",))
    gateway = find(docs, "Gateway", "atlas")
    listeners = {lst["name"]: lst for lst in gateway["spec"]["listeners"]}
    assert set(listeners) == {"app", "auth", "o11y", "mcp"}
    mcp = listeners["mcp"]
    assert mcp["hostname"] == "mcp.atlas.example"
    assert mcp["tls"]["certificateRefs"] == [{"name": "atlas-edge-tls", "kind": "Secret"}]
    route = find(docs, "HTTPRoute", "atlas-mcp")
    assert route["spec"]["hostnames"] == ["mcp.atlas.example"]
    assert route["spec"]["rules"][0]["backendRefs"] == [{"name": "atlas-mcp", "port": 21005}]
    policies = {p["metadata"]["name"]: p for p in find_all(docs, "BackendTLSPolicy")}
    assert "atlas-atlas-mcp" in policies
    assert policies["atlas-atlas-mcp"]["spec"]["targetRefs"][0]["name"] == "atlas-mcp"
    assert policies["atlas-atlas-mcp"]["spec"]["validation"]["hostname"] == "atlas-mcp"
    cert = find(docs, "Certificate", "atlas-edge-tls")
    assert cert["spec"]["dnsNames"] == ["atlas.example", "observability.atlas.example", "mcp.atlas.example"]
    netpol = find(docs, "NetworkPolicy", "atlas-edge-mcp")
    assert netpol["spec"]["podSelector"]["matchLabels"] == {
        "app.kubernetes.io/name": "atlas-mcp",
        "app.kubernetes.io/instance": "atlas",
    }
    assert netpol["spec"]["ingress"][0]["ports"] == [{"port": 21005, "protocol": "TCP"}]
    # Stock render: no mcp edge at all (the host is off by default, DD-960).
    stock = helm_render(UMBRELLA_CHART, value_files=TEST_VALUES)
    stock_listeners = {lst["name"] for lst in find(stock, "Gateway", "atlas")["spec"]["listeners"]}
    assert "mcp" not in stock_listeners
    assert "atlas-mcp" not in names(stock, "HTTPRoute")
    assert "atlas-edge-mcp" not in names(stock, "NetworkPolicy")


@pytest.mark.covers(rules=["MCP-33", "MCP-35"])
def test__mcp_health_check_probes_liveness_over_https() -> None:
    """The mcp HealthCheckPolicy rides /liveness, the pod's own readiness answer."""
    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("global.hosts.mcp.enabled=true", "global.gateway.healthCheck.enabled=true"),
    )
    policies = {p["metadata"]["name"]: p for p in find_all(docs, "HealthCheckPolicy")}
    assert set(policies) == {"atlas-app", "atlas-auth", "atlas-o11y", "atlas-mcp"}
    mcp = policies["atlas-mcp"]
    assert mcp["spec"]["targetRef"]["name"] == "atlas-mcp"
    assert mcp["spec"]["default"]["config"]["type"] == "HTTPS"
    assert mcp["spec"]["default"]["config"]["httpsHealthCheck"]["requestPath"] == "/liveness"


@pytest.mark.covers(rules=["MCP-33", "MCP-36"])
def test__mcp_host_off_when_the_component_is_disabled() -> None:
    """The route-to-a-disabled-backend rule applies to mcp too (CHT-29)."""
    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("global.hosts.mcp.enabled=true", "atlas-mcp.enabled=false"),
    )
    listeners = {lst["name"] for lst in find(docs, "Gateway", "atlas")["spec"]["listeners"]}
    assert "mcp" not in listeners
    assert "atlas-mcp" not in names(docs, "HTTPRoute")
    assert "atlas-edge-mcp" not in names(docs, "NetworkPolicy")


@pytest.mark.covers(rules=["CHT-126"])
def test__edge_issuer_splits_browser_trust_from_internal(umbrella_docs: list[dict[str, Any]]) -> None:
    """gateway.edge.issuerRef (DD-643): browser leaves move, internal leaves stay.

    The GKE overlay's posture: Let's Encrypt signs the browser hosts, the
    private CA keeps signing every Service leaf — and the keycloak listener
    switches to a public-SAN-only companion, because the ACME issuer cannot
    mint the .svc.cluster.local SANs the chart-issued keycloak leaf carries.
    """
    docs = helm_render(
        UMBRELLA_CHART,
        value_files=(WORKSPACE / "helm/environments/gke.yaml", *TEST_VALUES),
    )
    edge = find(docs, "Certificate", "atlas-edge-tls")
    assert edge["spec"]["issuerRef"] == {"name": "atlas-public", "kind": "ClusterIssuer"}
    assert edge["spec"]["privateKey"] == {"algorithm": "ECDSA", "size": 256}
    companion = find(docs, "Certificate", "atlas-keycloak-edge-tls")
    assert companion["spec"]["dnsNames"] == ["auth.atlas.example"]
    assert companion["spec"]["issuerRef"]["name"] == "atlas-public"
    gateway = find(docs, "Gateway", "atlas")
    listeners = {lst["name"]: lst for lst in gateway["spec"]["listeners"]}
    assert listeners["auth"]["tls"]["certificateRefs"][0]["name"] == "atlas-keycloak-edge-tls"
    # Internal leaves stay on the private CA (ACME cannot mint svc names).
    for name in ("atlas-webapp", "atlas-keycloak", "atlas-server"):
        cert = find(docs, "Certificate", name)
        assert cert["spec"]["secretName"].endswith("-tls"), name
        assert cert["spec"]["issuerRef"]["name"] == "aurelius-atlas-selfsigned", name
    # And the private CA chain itself still renders (createIssuer stays on).
    assert find(docs, "Issuer", "aurelius-atlas-selfsigned")
    # Stock (no edge issuer): no companion, keycloak listener reuses its own leaf.
    assert "atlas-keycloak-edge-tls" not in names(umbrella_docs, "Certificate")


@pytest.mark.covers(rules=["CHT-128", "CHT-132", "CHT-135"])
def test__health_check_policies_cover_every_backend(umbrella_docs: list[dict[str, Any]]) -> None:
    """healthCheck.enabled (DD-645, DD-653): an HTTPS probe per TLS backend, an HTTP one for grafana.

    The default probe (HTTP on /) fails everywhere: the TLS backends
    reject it, and Grafana's UI answers 404 on /. Without the policy the
    load balancer routes nothing (DD-645) — proven live for grafana on
    atlas-dev, where every edge route 503'd until the HTTP policy existed.
    """
    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("global.gateway.healthCheck.enabled=true",),
    )
    policies = {p["metadata"]["name"]: p for p in find_all(docs, "HealthCheckPolicy")}
    assert set(policies) == {"atlas-app", "atlas-auth", "atlas-o11y"}
    atlas = policies["atlas-app"]
    assert atlas["apiVersion"] == "networking.gke.io/v1"
    assert atlas["spec"]["targetRef"]["name"] == "atlas-webapp"
    assert atlas["spec"]["default"]["config"]["type"] == "HTTPS"
    assert atlas["spec"]["default"]["config"]["httpsHealthCheck"]["requestPath"] == "/config.json"
    assert policies["atlas-auth"]["spec"]["default"]["config"]["httpsHealthCheck"]["requestPath"] == ("/realms/master")
    grafana = policies["atlas-o11y"]
    assert grafana["spec"]["targetRef"]["name"] == "atlas-observability-grafana"
    assert grafana["spec"]["default"]["config"]["type"] == "HTTP"  # plaintext backend (DD-653)
    assert grafana["spec"]["default"]["config"]["httpHealthCheck"]["requestPath"] == "/api/health"
    # Stock renders none — the CRD is implementation-specific (GKE only).
    assert not find_all(umbrella_docs, "HealthCheckPolicy")


@pytest.mark.covers(rules=["CHT-31"])
def test__collector_legacy_secret_keys_compose(umbrella_docs: list[dict[str, Any]]) -> None:
    """Token + otel-header = "Authorization=Bearer <token>", from one token."""
    secret = find(umbrella_docs, "Secret", "atlas-collector-legacy")
    assert set(secret["data"]) == {"token", "otel-header"}
    token = base64.b64decode(secret["data"]["token"]).decode()
    header = base64.b64decode(secret["data"]["otel-header"]).decode()
    assert len(token) == 32
    assert header == "Authorization=Bearer " + token


@pytest.mark.covers(rules=["CHT-31"])
def test__collector_legacy_gates_on_its_consumers() -> None:
    """Keycloak alone still gets the secret (CHT-31/42).

    The consumer set is webapp OR keycloak OR the collector itself.
    """
    docs = helm_render(UMBRELLA_CHART, value_files=TEST_VALUES, sets=("atlas-webapp.enabled=false",))
    assert "atlas-collector-legacy" in names(docs, "Secret")
    # The gateway host guard would fail the render with nothing left to
    # publish, so the edge goes off too — the secret is what's under test.
    docs_all_off = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=(
            "atlas-webapp.enabled=false",
            "atlas-keycloak.enabled=false",
            "atlas-observability.enabled=false",
            "global.gateway.enabled=false",
        ),
    )
    assert "atlas-collector-legacy" not in names(docs_all_off, "Secret")


@pytest.mark.covers(rules=["CHT-31"])
def test__supplied_legacy_token_wins() -> None:
    """secrets.collectorLegacy.token rides both keys verbatim."""
    docs = helm_render(UMBRELLA_CHART, value_files=TEST_VALUES, sets=("secrets.collectorLegacy.token=supplied-token",))
    secret = find(docs, "Secret", "atlas-collector-legacy")
    assert base64.b64decode(secret["data"]["token"]).decode() == "supplied-token"
    assert base64.b64decode(secret["data"]["otel-header"]).decode() == "Authorization=Bearer supplied-token"


@pytest.mark.covers(rules=["CHT-61"])
def test__gateway_admits_browsers_to_every_listener(umbrella_docs: list[dict[str, Any]]) -> None:
    """One gateway ingress policy per listener, pinning the backend's pod labels (CHT-61).

    The peer is the owning component's pods by labels (name = chart name,
    instance = release, CHT-70), and with gatewayNamespaces unset the
    namespaceSelector is {} — all namespaces, the honest default for a
    public browser edge (DD-272); the component charts' allows segment the
    pod network, so [] exposes only the browser-facing listeners.
    """
    edge_atlas = find(umbrella_docs, "NetworkPolicy", "atlas-edge-app")
    assert edge_atlas["spec"]["podSelector"]["matchLabels"] == peer_labels("atlas-webapp")
    assert edge_atlas["spec"]["policyTypes"] == ["Ingress"]
    rule = edge_atlas["spec"]["ingress"][0]
    assert rule["from"] == [{"namespaceSelector": {}}]
    assert rule["ports"] == [{"port": 8080, "protocol": "TCP"}]

    edge_kc = find(umbrella_docs, "NetworkPolicy", "atlas-edge-auth")
    assert edge_kc["spec"]["podSelector"]["matchLabels"] == peer_labels("atlas-keycloak")
    assert edge_kc["spec"]["ingress"][0]["ports"] == [{"port": 8443, "protocol": "TCP"}]


@pytest.mark.covers(rules=["CHT-61", "CHT-65", "CHT-69"])
def test__edge_policies_follow_the_httproute_gates() -> None:
    """Dashboard/grafana policies render exactly when their host is enabled (CHT-65/69).

    Who the edge exposes is one fact: the HTTPRoute and its NetworkPolicy
    share a gate, so no allow exists for an unrouted backend. Grafana's
    host is on by default now (DD-653); this render turns the dashboard
    host on and grafana renders its allow without being set (CHT-69's
    pairing, not a grafana-specific posture).
    """
    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("global.hosts.dashboard.enabled=true",),
    )
    policies = names(docs, "NetworkPolicy")
    assert {"atlas-edge-app", "atlas-edge-auth", "atlas-edge-dashboard", "atlas-edge-o11y"} <= policies
    dashboard = find(docs, "NetworkPolicy", "atlas-edge-dashboard")
    assert dashboard["spec"]["podSelector"]["matchLabels"] == peer_labels("atlas-server")
    assert dashboard["spec"]["ingress"][0]["ports"] == [{"port": 21000, "protocol": "TCP"}]
    grafana = find(docs, "NetworkPolicy", "atlas-edge-o11y")
    assert grafana["spec"]["podSelector"]["matchLabels"] == peer_labels("atlas-observability", component="grafana")
    assert grafana["spec"]["ingress"][0]["ports"] == [{"port": 3000, "protocol": "TCP"}]

    # Gateway off: the umbrella's deny-all survives, every edge allow goes
    # with the routes (the component charts' own allows are not the
    # gateway's scope — they stay, tested per chart).
    docs_off = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("global.gateway.enabled=false",),
    )
    policies_off = names(docs_off, "NetworkPolicy")
    assert "atlas-deny-all-ingress" in policies_off
    assert {n for n in policies_off if n.startswith("atlas-edge-")} == set()


@pytest.mark.covers(rules=["CHT-61"])
def test__gateway_source_ranges_admit_a_podless_managed_gateway() -> None:
    """networkPolicy.gatewaySourceRanges adds ipBlock peers to every edge allow.

    A GKE managed Gateway (gke-l7-*) runs no data-plane pods: health checks and
    browser traffic arrive from Google's ranges, which no pod/namespace selector
    matches, so under a policy-enforcing CNI the NEG backends go unhealthy and
    the edge answers 503. The ranges are additive to the namespace peer (the
    default [] render stays byte-identical — see the test above), which is what
    environments/gke.yaml sets.
    """
    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=(
            "networkPolicy.gatewaySourceRanges[0]=130.211.0.0/22",
            "networkPolicy.gatewaySourceRanges[1]=35.191.0.0/16",
        ),
    )
    for policy, port in (("atlas-edge-app", 8080), ("atlas-edge-auth", 8443)):
        edge = find(docs, "NetworkPolicy", policy)
        assert edge["spec"]["ingress"][0]["from"] == [
            {"namespaceSelector": {}},
            {"ipBlock": {"cidr": "130.211.0.0/22"}},
            {"ipBlock": {"cidr": "35.191.0.0/16"}},
        ], policy
        assert edge["spec"]["ingress"][0]["ports"] == [{"port": port, "protocol": "TCP"}]


@pytest.mark.covers(rules=["CHT-61"])
def test__gateway_namespaces_pin_admits_only_them() -> None:
    """networkPolicy.gatewayNamespaces replaces the all-namespaces default (DD-272)."""
    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("networkPolicy.gatewayNamespaces[0]=envoy-gateway",),
    )
    edge_atlas = find(docs, "NetworkPolicy", "atlas-edge-app")
    assert edge_atlas["spec"]["ingress"][0]["from"] == [
        {"namespaceSelector": {"matchLabels": {"kubernetes.io/metadata.name": "envoy-gateway"}}}
    ]


@pytest.mark.covers(rules=["CHT-32"])
def test__environment_overlays_name_the_pod_cidrs() -> None:
    """minikube/gke overlays feed both hops: server FORWARDED_ALLOW_IPS + nginx realip."""
    for values, cidr in (
        ("helm/environments/minikube.yaml", "10.244.0.0/16"),
        ("helm/environments/gke.yaml", "10.4.0.0/14"),
    ):
        docs = helm_render(UMBRELLA_CHART, value_files=(WORKSPACE / values,))
        server_envs = env_map(container(find(docs, "Deployment", "atlas-server"), "server"))
        assert env_value(server_envs, "AURELIUS_ATLAS_SERVER_FORWARDED_ALLOW_IPS") == cidr, values
        init = next(
            c
            for c in pod_spec(find(docs, "Deployment", "atlas-webapp"))["initContainers"]
            if c["name"] == "resolve-nginx-config"
        )
        realip = env_value(env_map(init), "AURELIUS_ATLAS_WEBAPP_REALIP_BLOCK")
        assert realip == f"real_ip_header X-Forwarded-For; real_ip_recursive on; set_real_ip_from {cidr};", values


# --- The operator door (10.21, CHT-161..169) ----------------------------------

DOOR_SETS = (
    "global.hosts.admin.enabled=true",
    "operatorDoor.issuerUrl=https://idp.example/tenant/v2.0",
    "operatorDoor.clientId=door-client",
    "operatorDoor.allowedGroups[0]=operators-group",
    "secrets.operatorDoor.clientSecret=idp-client-secret",
)


def _door_render(extra: tuple[str, ...] = ()) -> list[dict[str, Any]]:
    return helm_render(UMBRELLA_CHART, value_files=TEST_VALUES, sets=DOOR_SETS + extra)


@pytest.mark.covers(rules=["CHT-161"])
def test__admin_host_off_by_default_renders_no_door(umbrella_docs: list[dict[str, Any]]) -> None:
    """A stock install has no door (DD-984): every door artifact is gated.

    The admin host ships disabled, and one gate (the doorEnabled helper)
    feeds the workload, its Secret, the listener, the SAN, the route split,
    the retargeted allows, and the door policies — so no half-door render
    exists. The stock edge keeps the coarse auth route, the direct o11y
    backend, and no admin listener.
    """
    assert "atlas-operator-door" not in names(umbrella_docs, "Deployment")
    assert "atlas-operator-door" not in names(umbrella_docs, "Service")
    assert "atlas-operator-door" not in names(umbrella_docs, "Secret")
    listeners = {lst["name"] for lst in find(umbrella_docs, "Gateway", "atlas")["spec"]["listeners"]}
    assert "admin" not in listeners
    cert = find(umbrella_docs, "Certificate", "atlas-edge-tls")
    assert "admin.atlas.example" not in cert["spec"]["dnsNames"]
    auth = find(umbrella_docs, "HTTPRoute", "atlas-auth")
    (rule,) = auth["spec"]["rules"]
    assert rule["backendRefs"] == [{"name": "atlas-keycloak", "port": 8443}]
    o11y = find(umbrella_docs, "HTTPRoute", "atlas-o11y")
    assert o11y["spec"]["rules"][0]["backendRefs"] == [{"name": "atlas-observability-grafana", "port": 3000}]
    assert not [n for n in names(umbrella_docs, "NetworkPolicy") if "door" in n]


@pytest.mark.covers(rules=["CHT-162", "CHT-164", "CHT-165", "CHT-167"])
def test__admin_host_joins_the_edge_and_retargets_the_operator_listeners() -> None:
    """Door on: the admin and o11y listeners answer from their door containers.

    CHT-162/164: the admin listener rides the console door on 4181 and the
    o11y listener the observability door on 4180, both plaintext on the
    shared leaf (CHT-162), with the SAN and the edge allows following
    (CHT-165/167). The edge never dials Grafana directly while the door is
    on — the o11y allow retargets to the door pods on 4180 and the admin
    allow admits the gateway peers to the door pods on 4181. No
    BackendTLSPolicy joins: both door hops are plaintext (DD-976's shared
    leaf terminates at the gateway).
    """
    docs = _door_render()
    listeners = {lst["name"]: lst for lst in find(docs, "Gateway", "atlas")["spec"]["listeners"]}
    assert set(listeners) == {"app", "auth", "o11y", "admin"}
    admin = listeners["admin"]
    assert admin["hostname"] == "admin.atlas.example"
    assert admin["tls"]["certificateRefs"] == [{"name": "atlas-edge-tls", "kind": "Secret"}]
    cert = find(docs, "Certificate", "atlas-edge-tls")
    assert cert["spec"]["dnsNames"] == [
        "atlas.example",
        "observability.atlas.example",
        "admin.atlas.example",
    ]
    o11y = find(docs, "HTTPRoute", "atlas-o11y")
    assert o11y["spec"]["rules"][0]["backendRefs"] == [{"name": "atlas-operator-door", "port": 4180}]
    assert {p["metadata"]["name"] for p in find_all(docs, "BackendTLSPolicy")} == {
        "atlas-atlas-keycloak",
        "atlas-atlas-webapp",
    }
    door_pods = {
        "app.kubernetes.io/name": "aurelius-atlas",
        "app.kubernetes.io/instance": "atlas",
        "app.kubernetes.io/component": "operator-door",
    }
    edge_admin = find(docs, "NetworkPolicy", "atlas-edge-admin")
    assert edge_admin["spec"]["podSelector"]["matchLabels"] == door_pods
    assert edge_admin["spec"]["ingress"][0]["ports"] == [{"port": 4181, "protocol": "TCP"}]
    edge_o11y = find(docs, "NetworkPolicy", "atlas-edge-o11y")
    assert edge_o11y["spec"]["podSelector"]["matchLabels"] == door_pods
    assert edge_o11y["spec"]["ingress"][0]["ports"] == [{"port": 4180, "protocol": "TCP"}]


@pytest.mark.covers(rules=["CHT-163"])
def test__auth_route_splits_the_admin_paths_to_the_door() -> None:
    """Three ordered rules on the sign-in host (CHT-163, DD-977).

    /admin and /oauth2 ride the door, everything else stays Keycloak's. The
    order is the contract — Envoy evaluates rules in list order, so the
    door prefixes must precede the catch-all. The keycloak BackendTLSPolicy
    stands: the coarse leg still dials 8443 over TLS.
    """
    auth = find(_door_render(), "HTTPRoute", "atlas-auth")
    rules = auth["spec"]["rules"]
    assert [(r.get("matches") or [{}])[0].get("path", {}).get("value") for r in rules] == [
        "/admin",
        "/oauth2",
        None,
    ]
    assert rules[0]["backendRefs"] == [{"name": "atlas-operator-door", "port": 4181}]
    assert rules[1]["backendRefs"] == [{"name": "atlas-operator-door", "port": 4181}]
    assert rules[2]["backendRefs"] == [{"name": "atlas-keycloak", "port": 8443}]
    policies = {p["metadata"]["name"] for p in find_all(_door_render(), "BackendTLSPolicy")}
    assert "atlas-atlas-keycloak" in policies


@pytest.mark.covers(rules=["CHT-161", "CHT-166", "CHT-168"])
def test__door_workload_serves_both_operator_surfaces() -> None:
    """One pod, two doors (CHT-161): Grafana on 4180, the console on 4181.

    The flag set is the atlas-dev prototype's (CHT-166, DD-984): entra-id
    pinned to the tenant, the group gate, S256 PKCE, --reverse-proxy behind
    the Gateway, --pass-basic-auth=false. Both containers trust the private
    serving CA and the public IdP at once (CHT-168, DD-979) and mount the
    credentials by file, never env. The image is the digest-pinned chart
    triple (CHT-92).
    """
    docs = _door_render(
        (
            "operatorDoor.tenant=tenant-guid",
            "operatorDoor.emailDomains[0]=aurelius.example",
        )
    )
    deployment = find(docs, "Deployment", "atlas-operator-door")
    pod = pod_spec(deployment)
    assert pod["automountServiceAccountToken"] is False
    assert [(c["name"], c["ports"][0]["containerPort"]) for c in pod["containers"]] == [
        ("observability-door", 4180),
        ("console-door", 4181),
    ]
    for c in pod["containers"]:
        assert c["image"] == pinned_ref("dhi.io/oauth2-proxy")
        assert c["readinessProbe"]["httpGet"]["path"] == "/ping"
        assert c["livenessProbe"]["httpGet"]["path"] == "/ping"
        assert c["securityContext"] == {
            "allowPrivilegeEscalation": False,
            "capabilities": {"drop": ["ALL"]},
            "readOnlyRootFilesystem": True,
        }
        assert not env_map(c)  # consumed by file, never env (CHT-169)
    (observability, console) = pod["containers"]
    assert "--upstream=http://atlas-observability-grafana:3000" in observability["args"]
    assert "--upstream=https://atlas-keycloak:8443" in console["args"]
    flags = {
        "--provider=entra-id",
        "--oidc-issuer-url=https://idp.example/tenant/v2.0",
        "--client-id=door-client",
        "--client-secret-file=/etc/oauth2/client-secret",
        "--cookie-secret-file=/etc/oauth2/cookie-secret",
        "--entra-id-allowed-tenant=tenant-guid",
        "--allowed-group=operators-group",
        "--email-domain=aurelius.example",
        "--code-challenge-method=S256",
        "--provider-ca-file=/etc/oauth2-ca/ca.crt",
        "--use-system-trust-store=true",
        "--reverse-proxy=true",
        "--skip-provider-button=true",
        "--pass-basic-auth=false",
    }
    assert flags <= set(observability["args"])
    assert {v["name"] for v in pod["volumes"]} == {"credentials", "backend-ca"}
    service = find(docs, "Service", "atlas-operator-door")
    assert [(p["name"], p["port"]) for p in service["spec"]["ports"]] == [
        ("observability", 4180),
        ("console", 4181),
    ]


@pytest.mark.covers(rules=["CHT-169"])
def test__door_secret_supplies_the_client_and_generates_the_cookie() -> None:
    """client-secret verbatim from values; cookie-secret fresh 32 or supplied (DD-980)."""
    secret = find(_door_render(), "Secret", "atlas-operator-door")
    assert set(secret["data"]) == {"client-secret", "cookie-secret"}
    assert base64.b64decode(secret["data"]["client-secret"]).decode() == "idp-client-secret"
    cookie = base64.b64decode(secret["data"]["cookie-secret"]).decode()
    assert len(cookie) == 32
    supplied = find(
        _door_render(("secrets.operatorDoor.cookieSecret=fixed-cookie",)),
        "Secret",
        "atlas-operator-door",
    )
    assert base64.b64decode(supplied["data"]["cookie-secret"]).decode() == "fixed-cookie"


@pytest.mark.covers(rules=["CHT-167", "DD-981"])
def test__door_network_legs_are_additive() -> None:
    """The door's own two policies (CHT-167): Grafana admits it, and it egresses to public 443.

    The edge allows cover the ingress side (tested above); the door dials
    Grafana itself now, and its token exchange dials the identity provider
    over public space — the namespace egress deny (CHT-153) needs the
    CHT-159 ipBlock shape for it (DD-981). Door pods carry the umbrella's
    own name label with the operator-door component.
    """
    docs = _door_render()
    door_pods = {
        "app.kubernetes.io/name": "aurelius-atlas",
        "app.kubernetes.io/instance": "atlas",
        "app.kubernetes.io/component": "operator-door",
    }
    to_grafana = find(docs, "NetworkPolicy", "atlas-door-to-grafana")
    assert to_grafana["spec"]["podSelector"]["matchLabels"] == peer_labels("atlas-observability", component="grafana")
    assert to_grafana["spec"]["ingress"][0]["from"] == [{"podSelector": {"matchLabels": door_pods}}]
    assert to_grafana["spec"]["ingress"][0]["ports"] == [{"port": 3000, "protocol": "TCP"}]
    egress = find(docs, "NetworkPolicy", "atlas-door-egress-external")
    assert egress["spec"]["podSelector"]["matchLabels"] == door_pods
    assert egress["spec"]["policyTypes"] == ["Egress"]
    assert egress["spec"]["egress"][0]["ports"] == [{"port": 443, "protocol": "TCP"}]
    assert egress["spec"]["egress"][0]["to"] == [
        {
            "ipBlock": {
                "cidr": "0.0.0.0/0",
                "except": ["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "169.254.0.0/16"],
            }
        }
    ]


@pytest.mark.covers(rules=["CHT-164"])
def test__door_backend_gets_one_health_check_and_the_loop_skips_it() -> None:
    """One /ping check for the door Service; no per-listener admin/o11y checks (DD-978).

    Both door containers answer /ping on their own address, so the check
    names no port; the per-listener loop skips any listener whose backend is
    the door, so one backend never carries two policies.
    """
    docs = _door_render(("global.gateway.healthCheck.enabled=true",))
    policies = {p["metadata"]["name"]: p for p in find_all(docs, "HealthCheckPolicy")}
    assert set(policies) == {"atlas-app", "atlas-auth", "atlas-operator-door"}
    door = policies["atlas-operator-door"]
    assert door["spec"]["targetRef"] == {"group": "", "kind": "Service", "name": "atlas-operator-door"}
    assert door["spec"]["default"]["config"] == {
        "type": "HTTP",
        "httpHealthCheck": {"requestPath": "/ping"},
    }
    # Stock renders none (the CRD is GKE-only) even with the door on.
    assert not find_all(_door_render(), "HealthCheckPolicy")


@pytest.mark.covers(rules=["CHT-166"])
def test__door_without_its_identity_or_edge_fails_loudly() -> None:
    """Every prerequisite is a render failure, not a door that 502s (CHT-166)."""
    for missing, needle in (
        ("operatorDoor.issuerUrl=", "operatorDoor.issuerUrl is required"),
        ("operatorDoor.clientId=", "operatorDoor.clientId is required"),
        ("operatorDoor.allowedGroups=", "operatorDoor.allowedGroups is required"),
        ("secrets.operatorDoor.clientSecret=", "secrets.operatorDoor.clientSecret is required"),
        ("global.trust.createIssuer=false", "backend-CA ConfigMap"),
        ("global.gateway.enabled=false", "answers only through the edge"),
    ):
        error = helm_render_fails(UMBRELLA_CHART, value_files=TEST_VALUES, sets=(*DOOR_SETS, missing))
        assert needle in error, missing
    # With the identity provider gone there is no console to guard, so the
    # host asks for nothing and the render stays stock (CHT-161's gate).
    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=(*DOOR_SETS, "atlas-keycloak.enabled=false"),
    )
    assert "atlas-operator-door" not in names(docs, "Deployment")
    assert not [n for n in names(docs, "Gateway") if "admin" in n]
    listeners = {lst["name"] for lst in find(docs, "Gateway", "atlas")["spec"]["listeners"]}
    assert "admin" not in listeners
