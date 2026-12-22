"""Chart-contract suite for search by meaning on a cluster (CHT-175..CHT-179, 10.23).

The ``atlas-embedder`` chart on its own (the Deployment, its TLS leaf, its pod
posture and its ingress allow), the server chart's embedding leg, and the
umbrella that composes the two behind ``atlas-embedder.enabled`` and refuses
the server's leg without an embedder (DD-1033, DD-1034); and the webapp's
starting search mode, a deployment value (CHT-179, DD-1035).
"""

import json
from typing import Any

import pytest
import yaml
from conftest import (
    SERVER_CHART,
    UMBRELLA_CHART,
    WEBAPP_CHART,
    WORKSPACE,
    container,
    env_map,
    env_value,
    find,
    helm_render,
    helm_render_fails,
    names,
    peer_labels,
    pod_spec,
    policy_peers_by_port,
)

EMBEDDER_CHART = WORKSPACE / "apps/aurelius-atlas-embedder/helm"
EMBEDDER_VALUES = (EMBEDDER_CHART / "tests/values.test.yaml",)
SERVER_VALUES = (SERVER_CHART / "tests/values.test.yaml",)
UMBRELLA_VALUES = (UMBRELLA_CHART / "tests/values.test.yaml",)
TLS = "/etc/aurelius-atlas/tls"
EMBEDDING_ENV = ("AURELIUS_ATLAS_SERVER_EMBEDDING_URL", "AURELIUS_ATLAS_SERVER_EMBEDDING_CA_FILE")


@pytest.fixture(scope="module")
def embedder_docs() -> list[dict[str, Any]]:
    """The embedder chart at its defaults."""
    return helm_render(EMBEDDER_CHART, value_files=EMBEDDER_VALUES)


def _app(docs: list[dict[str, Any]]) -> dict[str, Any]:
    return container(find(docs, "Deployment", "atlas-embedder"), "embedder")


def _server_workloads(docs: list[dict[str, Any]]) -> list[tuple[str, dict[str, Any]]]:
    """Every container of the server chart's workloads, named ``<kind>/<name>/<container>``."""
    out = []
    for doc in docs:
        if doc["kind"] not in ("Deployment", "Job", "CronJob") or not doc["metadata"]["name"].startswith(
            "atlas-server"
        ):
            continue
        spec = doc["spec"]["jobTemplate"]["spec"] if doc["kind"] == "CronJob" else doc["spec"]
        pod = spec["template"]["spec"]
        out.extend(
            (f"{doc['kind']}/{doc['metadata']['name']}/{c['name']}", c)
            for c in pod.get("initContainers", []) + pod["containers"]
        )
    return out


@pytest.mark.covers(rules=["CHT-175"])
def test__the_embedder_serves_tls_on_its_port_with_its_readiness(embedder_docs: list[dict[str, Any]]) -> None:
    """Port 21004 over TLS from the leaf Secret; readiness is the model loaded, liveness the process."""
    app = _app(embedder_docs)
    envs = env_map(app)
    chart = yaml.safe_load((EMBEDDER_CHART / "Chart.yaml").read_text())
    assert app["image"] == f"ghcr.io/aureliusenterprise/aurelius-atlas-embedder:{chart['appVersion']}"
    assert app["ports"] == [{"name": "https", "containerPort": 21004, "protocol": "TCP"}]
    assert env_value(envs, "AURELIUS_ATLAS_EMBEDDER_HOST") == "0.0.0.0"  # noqa: S104 - the pod listens on its interface
    assert env_value(envs, "AURELIUS_ATLAS_EMBEDDER_PORT") == "21004"
    assert env_value(envs, "AURELIUS_ATLAS_EMBEDDER_TLS_CERT_FILE") == f"{TLS}/tls.crt"
    assert env_value(envs, "AURELIUS_ATLAS_EMBEDDER_TLS_KEY_FILE") == f"{TLS}/tls.key"
    assert env_value(envs, "AURELIUS_ATLAS_EMBEDDER_TLS_CA_FILE") == f"{TLS}/ca.crt"
    assert app["readinessProbe"]["httpGet"] == {"path": "/readiness", "port": 21004, "scheme": "HTTPS"}
    assert app["livenessProbe"]["httpGet"] == {"path": "/liveness", "port": 21004, "scheme": "HTTPS"}

    mounts = {m["name"]: m for m in app["volumeMounts"]}
    assert mounts["tls"] == {"name": "tls", "mountPath": TLS, "readOnly": True}
    volumes = {v["name"]: v for v in pod_spec(find(embedder_docs, "Deployment", "atlas-embedder"))["volumes"]}
    assert volumes["tls"]["secret"]["secretName"] == "atlas-embedder-tls"

    cert = find(embedder_docs, "Certificate", "atlas-embedder")
    assert cert["spec"]["secretName"] == "atlas-embedder-tls"
    assert cert["spec"]["dnsNames"][:2] == ["atlas-embedder", "atlas-embedder.atlas"]
    service = find(embedder_docs, "Service", "atlas-embedder")
    assert service["spec"]["ports"] == [{"name": "https", "port": 21004, "targetPort": 21004, "protocol": "TCP"}]


@pytest.mark.covers(rules=["CHT-175"])
def test__the_umbrella_runs_the_embedder_only_when_asked() -> None:
    """Off by default (no workload, no leaf); ``atlas-embedder.enabled`` brings the chart in."""
    default = helm_render(UMBRELLA_CHART, value_files=UMBRELLA_VALUES)
    assert "atlas-embedder" not in names(default, "Deployment")
    assert "atlas-embedder" not in names(default, "Certificate")

    on = helm_render(
        UMBRELLA_CHART,
        value_files=UMBRELLA_VALUES,
        sets=("atlas-embedder.enabled=true", "atlas-server.embedding.enabled=true"),
    )
    assert "atlas-embedder" in names(on, "Deployment")
    assert "atlas-embedder" in names(on, "Certificate")


@pytest.mark.covers(rules=["CHT-176"])
def test__the_embedder_pod_is_nonroot_read_only_and_sized_for_the_model(embedder_docs: list[dict[str, Any]]) -> None:
    """The image's nonroot uid, a read-only root with a small /tmp, memory sized, no CPU limit, two threads."""
    deployment = find(embedder_docs, "Deployment", "atlas-embedder")
    pod = pod_spec(deployment)
    assert pod["securityContext"]["runAsUser"] == 65532
    assert pod["securityContext"]["runAsNonRoot"] is True
    app = _app(embedder_docs)
    assert app["securityContext"]["readOnlyRootFilesystem"] is True
    assert app["securityContext"]["allowPrivilegeEscalation"] is False
    assert {m["name"]: m["mountPath"] for m in app["volumeMounts"]}["tmp"] == "/tmp"  # noqa: S108 - the pod's own emptyDir
    assert {v["name"]: v for v in pod["volumes"]}["tmp"] == {"name": "tmp", "emptyDir": {"sizeLimit": "64Mi"}}
    assert app["resources"] == {"requests": {"cpu": "500m", "memory": "2Gi"}, "limits": {"memory": "4Gi"}}
    assert env_value(env_map(app), "AURELIUS_ATLAS_EMBEDDER_THREADS") == "2"
    # Nothing in the pod talks to the API server (DD-432's internal service).
    assert find(embedder_docs, "ServiceAccount", "atlas-embedder")["automountServiceAccountToken"] is False


@pytest.mark.covers(rules=["CHT-177"])
def test__only_the_server_reaches_the_embedder(embedder_docs: list[dict[str, Any]]) -> None:
    """The ingress allow admits the server's pods alone on 21004, renamed by peers.server, dropped when off."""
    assert policy_peers_by_port(embedder_docs, "atlas-embedder-ingress") == {21004: {"atlas-server"}}
    policy = find(embedder_docs, "NetworkPolicy", "atlas-embedder-ingress")
    assert policy["spec"]["podSelector"]["matchLabels"] == peer_labels("atlas-embedder")
    assert policy["spec"]["ingress"][0]["from"][0]["podSelector"]["matchLabels"] == peer_labels("atlas-server")

    renamed = helm_render(EMBEDDER_CHART, value_files=EMBEDDER_VALUES, sets=("networkPolicy.peers.server=api",))
    assert policy_peers_by_port(renamed, "atlas-embedder-ingress") == {21004: {"api"}}
    off = helm_render(EMBEDDER_CHART, value_files=EMBEDDER_VALUES, sets=("networkPolicy.enabled=false",))
    assert "NetworkPolicy" not in {d["kind"] for d in off}


@pytest.mark.covers(rules=["CHT-178"])
def test__the_server_s_embedding_leg_joins_the_embedder_with_its_own_ca() -> None:
    """Every server workload carries the URL and CA when on, the service override names another, none when off."""
    tenancy = ("tenancy.enabled=true", "tenancy.tenants[0].alias=acme")
    on = _server_workloads(
        helm_render(SERVER_CHART, value_files=SERVER_VALUES, sets=("embedding.enabled=true", *tenancy))
    )
    assert {name for name, _ in on} >= {
        "Deployment/atlas-server/server",
        "Job/atlas-server-provision-tenants/provision-acme",
    }
    for name, c in on:
        envs = env_map(c)
        assert env_value(envs, EMBEDDING_ENV[0]) == "https://atlas-embedder:21004", name
        assert env_value(envs, EMBEDDING_ENV[1]) == f"{TLS}/ca.crt", name

    named = _server_workloads(
        helm_render(SERVER_CHART, value_files=SERVER_VALUES, sets=("embedding.enabled=true", "embedding.service=tei"))
    )
    assert {env_value(env_map(c), EMBEDDING_ENV[0]) for _, c in named} == {"https://tei:21004"}

    off = _server_workloads(helm_render(SERVER_CHART, value_files=SERVER_VALUES, sets=tenancy))
    for name, c in off:
        assert not set(EMBEDDING_ENV) & set(env_map(c)), name


@pytest.mark.covers(rules=["CHT-178"])
def test__the_umbrella_refuses_the_server_s_leg_without_an_embedder() -> None:
    """The leg on with no embedder fails the render; an embedder named by service passes."""
    refused = helm_render_fails(
        UMBRELLA_CHART, value_files=UMBRELLA_VALUES, sets=("atlas-server.embedding.enabled=true",)
    )
    assert "atlas-server.embedding.enabled needs an embedder" in refused

    external = helm_render(
        UMBRELLA_CHART,
        value_files=UMBRELLA_VALUES,
        sets=("atlas-server.embedding.enabled=true", "atlas-server.embedding.service=tei"),
    )
    assert "atlas-embedder" not in names(external, "Deployment")


def _config_json(docs: list[dict[str, Any]]) -> dict[str, Any]:
    return json.loads(find(docs, "ConfigMap", "atlas-webapp-config")["data"]["config.json"])


@pytest.mark.covers(rules=["CHT-179"])
def test__the_starting_search_mode_is_a_deployment_value() -> None:
    """Unset, /config.json carries no key (the SPA starts by Words); set, the mode; another word fails."""
    values = (WEBAPP_CHART / "tests/values.test.yaml",)
    assert "defaultSearchMode" not in _config_json(helm_render(WEBAPP_CHART, value_files=values))
    for mode in ("words", "semantic", "hybrid"):
        docs = helm_render(WEBAPP_CHART, value_files=values, sets=(f"config.defaultSearchMode={mode}",))
        assert _config_json(docs)["defaultSearchMode"] == mode

    refused = helm_render_fails(WEBAPP_CHART, value_files=values, sets=("config.defaultSearchMode=both",))
    assert "config.defaultSearchMode must be words, semantic or hybrid" in refused
