"""Chart-contract suite for the Redis event bus (24.5, RT-04/RT-11)."""

import base64
from typing import Any

import pytest
import yaml
from conftest import (
    UMBRELLA_CHART,
    WORKSPACE,
    compose_config,
    compose_load,
    container,
    env_map,
    env_value,
    find,
    helm_render,
    names,
    policy_peers_by_port,
)

REDIS_CHART = WORKSPACE / "infra/redis/helm"
SERVER_CHART = WORKSPACE / "apps/aurelius-atlas-server/helm"
TEST_VALUES = (REDIS_CHART / "tests/values.test.yaml",)
SERVER_VALUES = (SERVER_CHART / "tests/values.test.yaml",)


@pytest.fixture(scope="module")
def redis_docs() -> list[dict[str, Any]]:
    """The Redis chart at its standalone test values."""
    return helm_render(REDIS_CHART, value_files=TEST_VALUES)


@pytest.mark.covers(rules=["RT-04"])
def test__every_server_replica_reaches_the_shared_redis_service(redis_docs: list[dict[str, Any]]) -> None:
    """Redis has one ClusterIP Service, and only server pods may dial it (RT-04)."""
    service = find(redis_docs, "Service", "atlas-redis")
    assert service["spec"]["type"] == "ClusterIP"
    assert service["spec"]["ports"][0]["port"] == 6379
    deployment = find(redis_docs, "Deployment", "atlas-redis")
    assert deployment["spec"]["replicas"] == 1
    assert policy_peers_by_port(redis_docs, "atlas-redis-ingress") == {6379: {"atlas-server"}}


@pytest.mark.covers(rules=["RT-04"])
def test__server_env_join_follows_the_redis_service() -> None:
    """Enabling events gives every server replica the shared Redis URL (RT-04)."""
    docs = helm_render(SERVER_CHART, value_files=SERVER_VALUES, sets=("events.enabled=true",))
    envs = env_map(container(find(docs, "Deployment", "atlas-server"), "server"))
    assert env_value(envs, "AURELIUS_ATLAS_SERVER_REDIS_URL") == "redis://atlas-redis:6379/0"


@pytest.mark.covers(rules=["RT-11"])
def test__no_redis_configuration_means_no_event_setting() -> None:
    """Without events enabled, no Redis service or server setting renders (RT-11)."""
    server_docs = helm_render(SERVER_CHART, value_files=SERVER_VALUES)
    assert "atlas-redis" not in names(server_docs, "Deployment")
    server_envs = env_map(container(find(server_docs, "Deployment", "atlas-server"), "server"))
    assert "AURELIUS_ATLAS_SERVER_REDIS_URL" not in server_envs
    assert "AURELIUS_ATLAS_SERVER_REDIS_PASSWORD" not in server_envs


@pytest.mark.covers(rules=["RT-04"])
def test__redis_uses_a_generated_preserved_password_and_authenticated_probes(
    redis_docs: list[dict[str, Any]],
) -> None:
    """The chart generates <release>-redis/password and every probe authenticates (RT-04)."""
    secret = find(redis_docs, "Secret", "atlas-redis")
    assert set(secret["data"]) == {"password"}
    assert len(base64.b64decode(secret["data"]["password"])) == 32
    template = (REDIS_CHART / "templates/secret.yaml").read_text()
    assert "lookup" in template
    assert "randAlphaNum" in template
    deployment = find(redis_docs, "Deployment", "atlas-redis")
    redis = container(deployment, "redis")
    assert redis["env"] == [
        {
            "name": name,
            "valueFrom": {"secretKeyRef": {"name": "atlas-redis", "key": "password"}},
        }
        for name in ("REDIS_PASSWORD", "REDISCLI_AUTH")
    ]
    args = redis["args"]
    assert args[args.index("--protected-mode") + 1] == "yes"
    assert args[args.index("--requirepass") + 1] == "$(REDIS_PASSWORD)"
    for probe in ("readinessProbe", "livenessProbe", "startupProbe"):
        assert redis[probe]["exec"]["command"] == ["redis-cli", "-e", "ping"]


@pytest.mark.covers(rules=["RT-04"])
def test__redis_secret_name_and_password_overrides() -> None:
    """An external Secret suppresses generation; an explicit password supplies only that value."""
    external = helm_render(REDIS_CHART, value_files=TEST_VALUES, sets=("auth.secretName=external-redis",))
    assert "atlas-redis" not in names(external, "Secret")
    redis = container(find(external, "Deployment", "atlas-redis"), "redis")
    assert redis["env"][0]["valueFrom"]["secretKeyRef"] == {"name": "external-redis", "key": "password"}

    supplied = helm_render(REDIS_CHART, value_files=TEST_VALUES, sets=("auth.password=not-a-real-secret",))
    secret = find(supplied, "Secret", "atlas-redis")
    assert base64.b64decode(secret["data"]["password"]) == b"not-a-real-secret"

    custom = helm_render(REDIS_CHART, value_files=TEST_VALUES, release="custom")
    assert find(custom, "Secret", "custom-redis")


@pytest.mark.covers(rules=["RT-04"])
def test__server_defaults_to_the_redis_chart_password_secret() -> None:
    """Events enabled always renders the password join, defaulting to <release>-redis."""
    docs = helm_render(SERVER_CHART, value_files=SERVER_VALUES, sets=("events.enabled=true",))
    envs = env_map(container(find(docs, "Deployment", "atlas-server"), "server"))
    assert envs["AURELIUS_ATLAS_SERVER_REDIS_PASSWORD"]["valueFrom"]["secretKeyRef"] == {
        "name": "atlas-redis",
        "key": "password",
    }
    custom = helm_render(
        SERVER_CHART,
        value_files=SERVER_VALUES,
        release="custom",
        sets=("events.enabled=true", "events.passwordSecretName=external-redis"),
    )
    envs = env_map(container(find(custom, "Deployment", "custom-atlas-server"), "server"))
    assert envs["AURELIUS_ATLAS_SERVER_REDIS_PASSWORD"]["valueFrom"]["secretKeyRef"] == {
        "name": "external-redis",
        "key": "password",
    }


@pytest.mark.covers(rules=["RT-04"])
def test__e2e_redis_requires_a_password_and_authenticates_its_healthcheck() -> None:
    """Both event E2E stacks require a password, keep protected mode, and pass the server password."""
    for path, server_names in (
        (WORKSPACE / "apps/aurelius-atlas-server/e2e/docker-compose.yaml", ("events-replica-a", "events-replica-b")),
        (WORKSPACE / "apps/aurelius-atlas-webapp/e2e/docker-compose.yaml", ("atlas-server",)),
    ):
        document = compose_load(path)
        redis = document["services"]["events-redis"]
        assert redis["command"][:2] == ["redis-server", "--bind"]
        assert redis["command"][redis["command"].index("--protected-mode") + 1] == "yes"
        assert redis["command"][redis["command"].index("--requirepass") + 1].find("REDIS_PASSWORD") >= 0
        assert "REDIS_PASSWORD" in redis["environment"]
        assert "REDISCLI_AUTH" in redis["environment"]
        assert redis["healthcheck"]["test"] == ["CMD", "redis-cli", "-e", "ping"]
        for name in server_names:
            env = document["services"][name]["environment"]
            assert env["AURELIUS_ATLAS_SERVER_REDIS_PASSWORD"]


@pytest.mark.covers(rules=["CHT-93"])
def test__redis_image_carries_its_committed_digest(redis_docs: list[dict[str, Any]]) -> None:
    """The hardened Redis image is pinned by its committed digest (CHT-93)."""
    image = container(find(redis_docs, "Deployment", "atlas-redis"), "redis")["image"]
    assert image.startswith("dhi.io/redis@sha256:")
    assert len(image.rsplit(":", 1)[1]) == 64


@pytest.mark.covers(rules=["RT-04", "RT-11"])
def test__umbrella_redis_is_opt_in_and_joins_the_server() -> None:
    """The umbrella renders Redis only when both opt-in values are enabled (RT-04/RT-11)."""
    values = UMBRELLA_CHART / "tests/values.test.yaml"
    off = helm_render(UMBRELLA_CHART, value_files=(values,))
    assert "atlas-redis" not in names(off, "Deployment")
    server = find(off, "Deployment", "atlas-server")
    assert "AURELIUS_ATLAS_SERVER_REDIS_URL" not in env_map(container(server, "server"))
    on = helm_render(
        UMBRELLA_CHART,
        value_files=(values,),
        sets=("atlas-redis.enabled=true", "atlas-server.events.enabled=true"),
    )
    assert "atlas-redis" in names(on, "Deployment")
    server = find(on, "Deployment", "atlas-server")
    assert (
        env_value(env_map(container(server, "server")), "AURELIUS_ATLAS_SERVER_REDIS_URL")
        == "redis://atlas-redis:6379/0"
    )


@pytest.mark.covers(rules=["RT-04", "RT-11"])
def test__standalone_redis_profile_and_opt_in_url() -> None:
    """The standalone Redis service is profile-gated and its URL is empty by default (RT-04/RT-11)."""
    document = yaml.safe_load(compose_config(interpolate=False))
    redis = document["services"]["redis"]
    assert redis["profiles"] == ["events"]
    assert redis["image"] == "dhi.io/redis:8-alpine3.23"
    env = document["services"]["aurelius-atlas-server"]["environment"]
    assert env["AURELIUS_ATLAS_SERVER_REDIS_URL"] == "${AURELIUS_ATLAS_SERVER_REDIS_URL:-}"
    assert env["AURELIUS_ATLAS_SERVER_REDIS_PASSWORD"] == "${REDIS_PASSWORD:-${AURELIUS_ATLAS_SERVER_REDIS_PASSWORD:-}}"  # noqa: S105
    assert "redis-data" in document["volumes"]
    assert "ports" not in redis


@pytest.mark.covers(rules=["RT-04"])
def test__dev_redis_is_password_protected_and_loopback_only() -> None:
    """Development keeps its loopback publish while requiring an authenticated Redis."""
    piece = yaml.safe_load((WORKSPACE / "infra/redis/docker-compose.yaml").read_text())
    redis = piece["services"]["redis"]
    assert redis["ports"] == ["127.0.0.1:${REDIS_PORT:-6379}:6379"]
    assert redis["command"][:2] == ["redis-server", "--bind"]
    assert redis["command"][redis["command"].index("--protected-mode") + 1] == "yes"
    assert redis["command"][redis["command"].index("--requirepass") + 1].find("REDIS_PASSWORD") >= 0
    assert "REDISCLI_AUTH" in redis["environment"]
    assert redis["healthcheck"]["test"] == ["CMD", "redis-cli", "-e", "ping"]


@pytest.mark.covers(rules=["RT-04"])
def test__the_standalone_redis_piece_is_included() -> None:
    """The umbrella includes the Redis compose piece and its named data volume."""
    umbrella = (WORKSPACE / "docker/docker-compose.yaml").read_text()
    assert "redis/compose.yaml" in umbrella
    piece = yaml.safe_load((WORKSPACE / "infra/redis/docker-compose.yaml").read_text())
    assert piece["services"]["redis"]["profiles"] == ["events"]
    assert piece["services"]["redis"]["ports"] == ["127.0.0.1:${REDIS_PORT:-6379}:6379"]
    assert piece["volumes"]["redis-data"] is None


@pytest.mark.covers(rules=["EVT-04"])
def test__dev_exporter_and_puller_use_authenticated_otlp_not_prometheus_scrape() -> None:
    """The exporter reads Redis credentials and the puller exports only to OTLP (EVT-04)."""
    piece = yaml.safe_load((WORKSPACE / "infra/redis/docker-compose.yaml").read_text())
    exporter = piece["services"]["redis-exporter"]
    assert exporter["command"] == ["redis-exporter"]
    assert exporter["environment"]["REDIS_ADDR"] == "redis://redis:6379"
    redis_password = "${REDIS_PASSWORD:-${AURELIUS_ATLAS_SERVER_REDIS_PASSWORD:?}}"  # noqa: S105
    assert exporter["environment"]["REDIS_PASSWORD"] == redis_password
    assert "observability" not in exporter["networks"]
    puller = piece["services"]["metrics-puller"]
    assert puller["environment"]["OTEL_INGEST_CLIENT_ID"] == "otel-redis"
    config = yaml.safe_load((WORKSPACE / "infra/redis/config/metrics-puller.yaml").read_text())
    assert config["receivers"]["prometheus"]["config"]["scrape_configs"][0]["static_configs"][0]["targets"] == [
        "redis-exporter:9121"
    ]
    assert config["exporters"]["otlp"]["endpoint"] == "https://otel-collector:4317"
    assert config["exporters"]["otlp"]["auth"]["authenticator"] == "oauth2client"


@pytest.mark.covers(rules=["EVT-05"])
def test__helm_puller_scrapes_only_exporter_and_network_policy_does_not_open_redis() -> None:
    """Helm scrapes the exporter; Redis admits only server and exporter pods (EVT-05)."""
    docs = helm_render(
        REDIS_CHART, value_files=TEST_VALUES, sets=("telemetry.enabled=true", "global.domain=atlas.test")
    )
    config = yaml.safe_load(find(docs, "ConfigMap", "atlas-redis-metrics-puller")["data"]["config.yaml"])
    target = config["receivers"]["prometheus"]["config"]["scrape_configs"][0]["static_configs"][0]["targets"]
    assert target == ["atlas-redis-exporter:9121"]
    assert config["exporters"]["otlp"]["auth"]["authenticator"] == "oauth2client"
    assert policy_peers_by_port(docs, "atlas-redis-ingress")[6379] == {"atlas-server", "atlas-redis-exporter"}
    assert policy_peers_by_port(docs, "atlas-redis-exporter-ingress")[9121] == {"atlas-redis-metrics-puller"}
    exporter = container(find(docs, "Deployment", "atlas-redis-exporter"), "redis-exporter")
    assert exporter["args"][:2] == ["-redis.addr", "redis://atlas-redis:6379"]
    assert exporter["args"][-1] == "$(REDIS_PASSWORD)"
    assert exporter["env"][0]["valueFrom"]["secretKeyRef"] == {"name": "atlas-redis", "key": "password"}
    puller = container(find(docs, "Deployment", "atlas-redis-metrics-puller"), "metrics-puller")
    assert puller["env"][0]["valueFrom"]["secretKeyRef"] == {"name": "atlas-otel-clients", "key": "otel-redis"}


@pytest.mark.covers(rules=["EVT-06"])
def test__telemetry_failure_does_not_change_redis_or_event_wiring() -> None:
    """Telemetry is optional; disabling it removes only exporter/puller resources (EVT-06)."""
    docs = helm_render(REDIS_CHART, value_files=TEST_VALUES)
    assert "atlas-redis-exporter" not in names(docs, "Deployment")
    assert "atlas-redis-metrics-puller" not in names(docs, "Deployment")
    assert policy_peers_by_port(docs, "atlas-redis-ingress") == {6379: {"atlas-server"}}
    compose = yaml.safe_load((WORKSPACE / "infra/redis/docker-compose.yaml").read_text())
    assert compose["services"]["redis"]["profiles"] == ["events"]
    assert compose["services"]["metrics-puller"]["restart"] == "on-failure"
