"""Chart-contract suite for ``atlas-keycloak`` (CHT-16..18, 10.2).

Keycloak's cluster shape asserted at the render: prod-mode boot, the issuer
hostname chain, the RSS companion, the realm asset and its placeholder
resolution, the management-port probes, and the bundled Postgres — the cert-
copy boot, the pg_hba, the verify-full JDBC pin (the dev compose sibling is
the reference, ``infra/keycloak/docker-compose.yaml``).
"""

import base64
import json
from pathlib import Path
from typing import Any

import pytest
import yaml
from conftest import (
    KC_CHART,
    OTEL_CLIENT_IDS,
    SCANNER_CLIENT_IDS,
    WORKSPACE,
    container,
    env_map,
    env_value,
    find,
    helm_render,
    helm_render_fails,
    names,
    peer_labels,
    pinned_ref,
    pod_spec,
    policy_peers_by_port,
)

MAX_DESCRIPTION = 255
"""The length of Keycloak's description columns: a longer one fails the realm's import."""

URI_SEPARATOR = "##"
"""How Keycloak joins a client's post-logout redirect URIs; a newline makes one invalid URI of them."""

KEYCLOAK_PASSWORD_POLICIES = {
    "length",
    "maxLength",
    "digits",
    "lowerCase",
    "upperCase",
    "specialChars",
    "notUsername",
    "notEmail",
    "passwordHistory",
    "forceExpiredPasswordChange",
    "hashAlgorithm",
    "hashIterations",
    "regexPattern",
    "passwordBlacklist",
}
"""Keycloak 26's built-in password policies; any other name fails the import ("Password policy not found")."""

DEV_SCOPES = (
    "acr",
    "address",
    "basic",
    "microprofile-jwt",
    "offline_access",
    "organization",
    "phone",
    "role_list",
    "saml_organization",
    "web-origins",
)
"""The client scopes the production realm takes from the dev realm unchanged (TKS-01, DD-731): Keycloak's built-ins,
which a realm file that lists client scopes no longer gets."""


@pytest.mark.covers(rules=["CHT-16"])
def test__prod_mode_boot_and_workload_shapes(kc_docs: list[dict[str, Any]]) -> None:
    """``kc.sh start --import-realm``, never start-dev (CHT-16).

    StatefulSet + ClusterIP + the RSS headless Service for JGroups discovery.
    """
    ss = find(kc_docs, "StatefulSet", "atlas-keycloak")
    assert container(ss, "keycloak")["image"] == pinned_ref("dhi.io/keycloak")  # CHT-93
    command = container(ss, "keycloak")["command"]
    assert "start" in command
    assert "--import-realm" in command
    assert not any("start-dev" in part for part in command)
    assert ss["spec"]["serviceName"] == "atlas-keycloak-rss"
    assert find(kc_docs, "Service", "atlas-keycloak")["spec"]["type"] == "ClusterIP"
    rss = find(kc_docs, "Service", "atlas-keycloak-rss")
    assert rss["spec"]["clusterIP"] == "None"
    assert rss["spec"]["publishNotReadyAddresses"] is True
    assert any("-Djgroups.dns.query=atlas-keycloak-rss" in part for part in command)


@pytest.mark.covers(rules=["CHT-16"])
def test__runs_as_image_uid_with_fs_group(kc_docs: list[dict[str, Any]]) -> None:
    """The pod runs the image's uid (65532), which owns the Quarkus build dir.

    DD-257: the hardened image does no privilege drop; `kc.sh start` re-augments
    in place, so a foreign uid cannot write it. fsGroup matches for the data.
    """
    ss = find(kc_docs, "StatefulSet", "atlas-keycloak")
    psc = pod_spec(ss)["securityContext"]
    assert psc["runAsNonRoot"] is True
    assert psc["runAsUser"] == 65532
    assert psc["fsGroup"] == 65532
    assert psc["seccompProfile"] == {"type": "RuntimeDefault"}


@pytest.mark.covers(rules=["CHT-16"])
def test__replicas_above_one_fails_render() -> None:
    """Multi-node Keycloak is a later increment, so replicas 2 fails the render."""
    error = helm_render_fails(KC_CHART, sets=("replicas=2",))
    assert "replicas > 1" in error


@pytest.mark.covers(rules=["CHT-16"])
def test__hostname_chain() -> None:
    """KC_HOSTNAME: explicit hostname, then issuer.url's host, then the domain."""

    def hostname(sets: tuple[str, ...]) -> str:
        ss = find(helm_render(KC_CHART, sets=sets), "StatefulSet", "atlas-keycloak")
        return env_value(env_map(container(ss, "keycloak")), "KC_HOSTNAME")

    assert hostname(("hostname=kc.example.com",)) == "kc.example.com"
    assert hostname(("global.issuer.url=https://auth.example.com/", "hostname=")) == "auth.example.com"
    assert hostname(("global.domain=atlas.example", "hostname=", "global.issuer.url=")) == "auth.atlas.example"


@pytest.mark.covers(rules=["CHT-16", "CHT-80", "CHT-89", "CHT-110"])
def test__credentials_from_generated_secrets(kc_docs: list[dict[str, Any]]) -> None:
    """Every credential arrives via secretKeyRef, none inline (CHT-16/19).

    Admin, database, and otel-client credentials point at the
    <release>-<purpose> Secret names the umbrella generates; the demo-user
    pair rides the master realm only (CHT-80), asserted on the master render.
    CHT-89 (DD-277): the prod import carries one placeholder per otel client
    (CHT-87), so the pod feeds one env per client id joined on the client's
    key; master's asset shares one placeholder and keeps the single env.
    """
    ss = find(kc_docs, "StatefulSet", "atlas-keycloak")
    envs = env_map(container(ss, "keycloak"))
    refs = {
        "KC_BOOTSTRAP_ADMIN_USERNAME": ("atlas-keycloak-admin", "user"),
        "KC_BOOTSTRAP_ADMIN_PASSWORD": ("atlas-keycloak-admin", "password"),
        "KC_DB_USERNAME": ("atlas-keycloak-database", "user"),
        "KC_DB_PASSWORD": ("atlas-keycloak-database", "password"),
    }
    for client in OTEL_CLIENT_IDS:
        envs_name = f"{client.upper().replace('-', '_')}_CLIENT_SECRET"
        refs[envs_name] = ("atlas-otel-clients", client)
    for name, (secret, key) in refs.items():
        ref = envs[name]["valueFrom"]["secretKeyRef"]
        assert ref == {"name": secret, "key": key}, name
        assert "value" not in envs[name], name
    # The prod asset spells no shared placeholder (CHT-87): no env feeds it.
    assert "OTEL_INGEST_CLIENT_SECRET" not in envs
    # The hardened realm seeds no users, so its pod carries no DEV_USER env.
    assert not [n for n in envs if n.startswith("DEV_USER_")]
    # CHT-83: the grafana placeholder feeds the prod asset's client (CHT-81).
    ref = envs["GRAFANA_CLIENT_SECRET"]["valueFrom"]["secretKeyRef"]
    assert ref == {"name": "atlas-grafana-oauth", "key": "client-secret"}
    # CHT-110 (10.12): the server client's placeholder feeds both assets'
    # client (master's since 6.1a/DD-250) — joined on every realm, unlike
    # grafana's prod-only credential.
    ref = envs["ATLAS_SERVER_CLIENT_SECRET"]["valueFrom"]["secretKeyRef"]
    assert ref == {"name": "atlas-server-client", "key": "client-secret"}
    # CHT-113 (12.7): the validate-entity client rides the master asset only
    # (the prod realm's join lands with 12.3), so its env is absent here.
    assert "VALIDATE_ENTITY_CLIENT_SECRET" not in envs

    master = find(helm_render(KC_CHART, sets=("realm.name=master",)), "StatefulSet", "atlas-keycloak")
    master_envs = env_map(container(master, "keycloak"))
    for name, key in (("DEV_USER_WRITER_PASSWORD", "writer-password"), ("DEV_USER_READER_PASSWORD", "reader-password")):
        ref = master_envs[name]["valueFrom"]["secretKeyRef"]
        assert ref == {"name": "atlas-keycloak-users", "key": key}, name
    # master's asset shares one placeholder: the single shared env (CHT-89).
    ref = master_envs["OTEL_INGEST_CLIENT_SECRET"]["valueFrom"]["secretKeyRef"]
    assert ref == {"name": "atlas-otel-clients", "key": "OTEL_INGEST_CLIENT_SECRET"}
    # CHT-110: the server client's env rides master too — its asset carries
    # the same ${ATLAS_SERVER_CLIENT_SECRET} placeholder.
    ref = master_envs["ATLAS_SERVER_CLIENT_SECRET"]["valueFrom"]["secretKeyRef"]
    assert ref == {"name": "atlas-server-client", "key": "client-secret"}
    # CHT-113 (12.7): master's asset carries the validate-entity client (the
    # realm join of 12.7), so its placeholder feeds the same-named env.
    ref = master_envs["VALIDATE_ENTITY_CLIENT_SECRET"]["valueFrom"]["secretKeyRef"]
    assert ref == {"name": "atlas-validate-entity-client", "key": "client-secret"}
    assert not [
        n
        for n in master_envs
        if n.endswith("_CLIENT_SECRET")
        and n
        not in (
            "OTEL_INGEST_CLIENT_SECRET",
            "ATLAS_SERVER_CLIENT_SECRET",
            "VALIDATE_ENTITY_CLIENT_SECRET",
            "PROVISIONING_CLIENT_SECRET",
            "ATLAS_ADMIN_CLIENT_SECRET",
        )
    ]
    # TRM-11 (15.5b): both assets carry the provisioning client, so its env rides every realm.
    # DD-666: the platform admin client follows the same rule, on both realms.
    for envs in (master_envs, env_map(container(find(kc_docs, "StatefulSet", "atlas-keycloak"), "keycloak"))):
        ref = envs["PROVISIONING_CLIENT_SECRET"]["valueFrom"]["secretKeyRef"]
        assert ref == {"name": "atlas-provisioning-client", "key": "client-secret"}
        ref = envs["ATLAS_ADMIN_CLIENT_SECRET"]["valueFrom"]["secretKeyRef"]
        assert ref == {"name": "atlas-admin-client", "key": "client-secret"}
    # master's asset has no grafana client: no env, no credential (CHT-80's rule).
    assert "GRAFANA_CLIENT_SECRET" not in master_envs


@pytest.mark.covers(rules=["CHT-16", "CHT-78"])
def test__realm_configmap_byte_copies_the_dev_import() -> None:
    """The master asset renders byte-identical to the dev import (the drift guard).

    DD-256: one authored realm file; editing the dev import means re-running
    the copy, and this test is what enforces it. CHT-78: selecting master
    keeps that path exactly — the asset carries no host tokens, so the
    substitution is a no-op on it.
    """
    docs = helm_render(KC_CHART, sets=("realm.name=master",))
    cm = find(docs, "ConfigMap", "atlas-keycloak-realm")
    asset = (KC_CHART / "files/master.json").read_bytes()
    assert cm["data"]["master.json"].encode() == asset
    dev_import = (WORKSPACE / "infra/keycloak/import/master.json").read_bytes()
    assert asset == dev_import


@pytest.mark.covers(rules=["CHT-16"])
def test__realm_mounts_at_import_dir_with_placeholder_flag(kc_docs: list[dict[str, Any]]) -> None:
    """The realm mounts at the import dir and Keycloak resolves the placeholders.

    The ``${...}`` secrets resolve via the JVM's own
    replace-placeholders flag (DD-256), never by Helm substitution.
    """
    ss = find(kc_docs, "StatefulSet", "atlas-keycloak")
    mount = next(vm for vm in container(ss, "keycloak")["volumeMounts"] if vm["name"] == "realm")
    assert mount["mountPath"] == "/opt/keycloak/data/import"
    volumes = {v["name"]: v for v in pod_spec(ss)["volumes"]}
    assert volumes["realm"]["configMap"]["name"] == "atlas-keycloak-realm"
    envs = env_map(container(ss, "keycloak"))
    assert "-Dkeycloak.migration.replace-placeholders=true" in env_value(envs, "JAVA_OPTS_APPEND")


def _keycloak_env(sets: tuple[str, ...]) -> dict[str, dict[str, Any]]:
    """The Keycloak container's env, rendered with the given ``--set`` values."""
    return env_map(container(find(helm_render(KC_CHART, sets=sets), "StatefulSet", "atlas-keycloak"), "keycloak"))


@pytest.mark.covers(rules=["CHT-16"])
def test__jvm_flags_keep_keycloaks_defaults_and_fit_the_limit(kc_docs: list[dict[str, Any]]) -> None:
    """The heap and extra flags ride JAVA_OPTS_KC_HEAP and JAVA_OPTS_APPEND, never JAVA_OPTS.

    kc.sh drops its own defaults (the 256m metaspace cap, exit on OOM, G1) once JAVA_OPTS is set,
    and the uncapped JVM outgrew its limit until the kernel killed it (exit 137). The heap starts
    small and grows to its cap; the limit leaves room beside it for metaspace, code caches and
    thread stacks; MALLOC_ARENA_MAX caps glibc's arenas.
    """
    keycloak = container(find(kc_docs, "StatefulSet", "atlas-keycloak"), "keycloak")
    envs = env_map(keycloak)
    assert "JAVA_OPTS" not in envs
    assert env_value(envs, "JAVA_OPTS_KC_HEAP") == "-Xms128m -Xmx384m"
    assert env_value(envs, "JAVA_OPTS_APPEND") == "-Dkeycloak.migration.replace-placeholders=true"
    assert env_value(envs, "MALLOC_ARENA_MAX") == "2"
    assert keycloak["resources"]["requests"]["memory"] == "768Mi"
    assert keycloak["resources"]["limits"]["memory"] == "1Gi"

    tuned_sets = ("heap=768m", "heapInitial=256m", "mallocArenaMax=4", "extraJavaOpts=-XX:+HeapDumpOnOutOfMemoryError")
    tuned = _keycloak_env(tuned_sets)
    assert env_value(tuned, "JAVA_OPTS_KC_HEAP") == "-Xms256m -Xmx768m"
    assert env_value(tuned, "MALLOC_ARENA_MAX") == "4"
    assert env_value(tuned, "JAVA_OPTS_APPEND") == (
        "-Dkeycloak.migration.replace-placeholders=true -XX:+HeapDumpOnOutOfMemoryError"
    )

    pinned_sets = ("heap=512m", "heapInitial=", "mallocArenaMax=0")
    pinned = _keycloak_env(pinned_sets)
    assert env_value(pinned, "JAVA_OPTS_KC_HEAP") == "-Xms512m -Xmx512m"
    assert "MALLOC_ARENA_MAX" not in pinned


@pytest.mark.covers(rules=["CHT-16"])
def test__telemetry_renders_only_when_pointed_at_a_collector() -> None:
    """No endpoint means no telemetry env (CHT-16)."""
    bare = find(helm_render(KC_CHART), "StatefulSet", "atlas-keycloak")
    bare_envs = env_map(container(bare, "keycloak"))
    assert not [n for n in bare_envs if n.startswith("OTEL_EXPORTER") or n == "OTEL_SERVICE_NAME"]
    # DD-664: the feature flags ride the same gate — with no endpoint there
    # is nothing to export, and KC_METRICS_ENABLED alone would only open /
    # metrics on the (unpublished) management port.
    assert not [n for n in bare_envs if n in ("KC_METRICS_ENABLED", "KC_TRACING_ENABLED")]

    docs = helm_render(KC_CHART, sets=("telemetry.endpoint=https://collector:4320",))
    ss = find(docs, "StatefulSet", "atlas-keycloak")
    envs = env_map(container(ss, "keycloak"))
    assert env_value(envs, "OTEL_SERVICE_NAME") == "keycloak"
    assert env_value(envs, "OTEL_EXPORTER_OTLP_ENDPOINT") == "https://collector:4320"
    assert env_value(envs, "OTEL_EXPORTER_OTLP_CERTIFICATE") == "/etc/aurelius-atlas/tls/ca.crt"
    header = envs["OTEL_EXPORTER_OTLP_HEADERS"]["valueFrom"]["secretKeyRef"]
    assert header == {"name": "atlas-collector-legacy", "key": "otel-header"}
    # DD-664: both features ship off — without these the exporter carries
    # nothing (the live proof: 0 series in Prometheus for 7 days).
    assert env_value(envs, "KC_METRICS_ENABLED") == "true"
    assert env_value(envs, "KC_TRACING_ENABLED") == "true"
    # DD-664: the Vert.x sender ignores the generic ENDPOINT/HEADERS (it
    # dials localhost:4317 un-authenticated) — the QUARKUS_-prefixed pair
    # carries the identical values, the secret the same header.
    assert env_value(envs, "QUARKUS_OTEL_EXPORTER_OTLP_ENDPOINT") == "https://collector:4320"
    qheader = envs["QUARKUS_OTEL_EXPORTER_OTLP_HEADERS"]["valueFrom"]["secretKeyRef"]
    assert qheader == {"name": "atlas-collector-legacy", "key": "otel-header"}


@pytest.mark.covers(rules=["CHT-42"])
def test__telemetry_enabled_derives_the_sibling_collector() -> None:
    """telemetry.enabled derives the sibling collector endpoint by the name rule (CHT-42).

    The umbrella cannot template a values file — legacy gRPC :4320, 0.1
    sampler. Quarkus' OTLP sender ignores the generic CERTIFICATE var, so the
    chart also renders the runtime trust-cert knob (dev's p12 workaround).
    """
    docs = helm_render(KC_CHART, sets=("global.domain=atlas.test", "telemetry.enabled=true"))
    envs = env_map(container(find(docs, "StatefulSet", "atlas-keycloak"), "keycloak"))
    assert env_value(envs, "OTEL_EXPORTER_OTLP_ENDPOINT") == "https://atlas-observability:4320"
    assert env_value(envs, "QUARKUS_OTEL_EXPORTER_OTLP_TRUST_CERT_CERTS") == "/etc/aurelius-atlas/tls/ca.crt"
    assert env_value(envs, "OTEL_TRACES_SAMPLER_ARG") == "0.1"


@pytest.mark.covers(rules=["CHT-41"])
def test__service_answers_the_https_standard_port(kc_docs: list[dict[str, Any]]) -> None:
    """The Service answers the https standard port (CHT-41, DD-265).

    443 beside 8443 (both → the browser listener) so the public issuer URL
    dials in-cluster without a port suffix. At the defaults (no telemetry) 9000
    carries no entry (CHT-71 stands); the puller's scrape adds it (DD-664).
    """
    service = find(kc_docs, "Service", "atlas-keycloak")
    ports = {p["port"]: p["targetPort"] for p in service["spec"]["ports"]}
    assert ports == {8443: "https", 443: "https"}
    # CHT-129 (DD-646): the TLS port names its wire so a gateway that reads
    # appProtocol speaks TLS to it; the issuer alias is the same listener.
    https_port = next(p for p in service["spec"]["ports"] if p["name"] == "https")
    assert https_port["appProtocol"] == "HTTPS"
    # The issuer host stays the browser hostname — the chart adds no
    # hostname-v2 option; the claim follows the request's Host (CHT-41).
    envs = env_map(container(find(kc_docs, "StatefulSet", "atlas-keycloak"), "keycloak"))
    assert "KC_HOSTNAME_URL" not in envs


@pytest.mark.covers(rules=["CHT-43"])
def test__metrics_puller_renders_when_telemetry_enabled() -> None:
    """telemetry.enabled renders the puller (CHT-43, DD-266).

    The contrib image, the dev config's keycloak-infra service.name, the db +
    client joins, the public mint URL, and the per-service collector target.
    """
    docs = helm_render(KC_CHART, sets=("global.domain=atlas.test", "telemetry.enabled=true"))
    deployment = find(docs, "Deployment", "atlas-keycloak-metrics-puller")
    app = container(deployment, "metrics-puller")
    assert app["image"] == pinned_ref("dhi.io/opentelemetry-collector")  # CHT-93
    psc = pod_spec(deployment)["securityContext"]
    assert psc["runAsUser"] == 65532
    assert psc["fsGroup"] == 65532

    config = yaml.safe_load(find(docs, "ConfigMap", "atlas-keycloak-metrics-puller")["data"]["config.yaml"])
    (upsert,) = config["processors"]["resource"]["attributes"]
    assert upsert["value"] == "keycloak-infra"  # the dashboard's exported_job pin
    # DD-664: the second pipeline scrapes the server's management port, and
    # attributes its series to service.name=keycloak (the dashboard's other
    # exported_job pin). Separate resource processor — one upsert cannot
    # serve two pipelines.
    (server_upsert,) = config["processors"]["resource/server"]["attributes"]
    assert server_upsert["value"] == "keycloak"
    scrape = config["receivers"]["prometheus"]["config"]["scrape_configs"][0]
    assert scrape["job_name"] == "keycloak"
    assert scrape["scheme"] == "https"  # prod mode puts TLS on mgmt too (DD-260)
    (target,) = scrape["static_configs"][0]["targets"]
    assert target == "atlas-keycloak:9000"
    assert scrape["tls_config"]["ca_file"] == "/etc/aurelius-atlas/tls/ca.crt"
    assert config["service"]["pipelines"]["metrics/server"] == {
        "receivers": ["prometheus"],
        "processors": ["resource/server", "batch"],
        "exporters": ["otlp"],
    }
    receiver = config["receivers"]["postgresql"]
    assert receiver["endpoint"] == "atlas-keycloak-postgres:5432"
    assert receiver["databases"] == ["keycloak"]
    assert config["exporters"]["otlp"]["endpoint"] == "https://atlas-observability:4317"
    oauth = config["extensions"]["oauth2client"]
    assert oauth["token_url"] == "https://auth.atlas.test/realms/aurelius-atlas/protocol/openid-connect/token"  # noqa: S105  # a public URL, not a secret
    assert oauth["client_id"] == "otel-keycloak"

    envs = env_map(app)
    assert envs["KEYCLOAK_DATABASE_USERNAME"]["valueFrom"]["secretKeyRef"] == {
        "name": "atlas-keycloak-database",
        "key": "user",
    }
    assert envs["KEYCLOAK_DATABASE_PASSWORD"]["valueFrom"]["secretKeyRef"] == {
        "name": "atlas-keycloak-database",
        "key": "password",
    }
    # CHT-90: the puller's join is its own client key on the prod realm; the
    # container-facing env name (and the config's ${env:...} reference) stay.
    assert envs["OTEL_INGEST_CLIENT_SECRET"]["valueFrom"]["secretKeyRef"] == {
        "name": "atlas-otel-clients",
        "key": "otel-keycloak",
    }


@pytest.mark.covers(rules=["CHT-44"])
def test__puller_containers_have_read_only_roots() -> None:
    """Both puller containers pin a read-only root filesystem (DD-282 follow-up).

    The puller reads its ConfigMap/Certificates and writes nothing (no
    file_storage extension), and curl writes nothing — the same posture the
    stateful keycloak/postgres workloads joined with the Tier 3 close.
    """
    docs = helm_render(KC_CHART, sets=("global.domain=atlas.test", "telemetry.enabled=true"))
    deployment = find(docs, "Deployment", "atlas-keycloak-metrics-puller")
    (init,) = pod_spec(deployment)["initContainers"]
    assert init["securityContext"]["readOnlyRootFilesystem"] is True
    assert init["resources"]["limits"]["memory"] == "32Mi"  # KSV-0015/16/18 (DD-282)
    app = container(deployment, "metrics-puller")
    assert app["securityContext"]["readOnlyRootFilesystem"] is True


@pytest.mark.covers(rules=["CHT-17"])
def test__wait_for_postgres_is_a_read_only_bounded_gate(kc_docs: list[dict[str, Any]]) -> None:
    """The DB boot gate runs read-only with bounded resources (DD-282 follow-up).

    bash's /dev/tcp opens no files, so the gate takes a read-only root like
    every other container in the pod (the Tier 3 close).
    """
    ss = find(kc_docs, "StatefulSet", "atlas-keycloak")
    init = next(c for c in pod_spec(ss)["initContainers"] if c["name"] == "wait-for-postgres")
    sc = init["securityContext"]
    assert sc["readOnlyRootFilesystem"] is True
    assert sc["capabilities"]["drop"] == ["ALL"]
    assert init["resources"]["limits"]["memory"] == "128Mi"


@pytest.mark.covers(rules=["CHT-16"])
def test__kc_build_init_backs_the_read_only_root(kc_docs: list[dict[str, Any]]) -> None:
    """The kc-build stage persists the chart's build options into the kc-home emptyDir.

    The read-only-rooted runtime then never rebuilds (DD-282 Tier 3). The
    image ships a build whose options (h2, health off, /auth) differ from
    this chart's runtime env, so a bare start re-runs the Quarkus build and
    rewrites /opt/keycloak/lib — the live overlay's write map. The stage runs
    the same build with the chart's own options; the pins below are the
    parity pairs with the runtime container's env — drift here and the
    runtime rebuilds again (the cluster boot log's "build time options ...-
    differ" warning is the live control).
    """
    ss = find(kc_docs, "StatefulSet", "atlas-keycloak")
    spec = pod_spec(ss)
    (build,) = [c for c in spec["initContainers"] if c["name"] == "kc-build"]
    assert build["image"] == pinned_ref("dhi.io/keycloak")
    script = " ".join(build["command"])
    # -r, never -a: preserving the source's ownership/timestamps on the
    # emptyDir mountpoint is EPERM for the non-root copy user.
    assert "cp -r /opt/keycloak/. /kc-home/" in script
    assert "kc.sh build --http-relative-path=/" in script
    assert build["securityContext"]["readOnlyRootFilesystem"] is True
    assert build["resources"]["limits"]["memory"] == "512Mi"
    # Parity: the build stage's options are the runtime's own.
    app = container(ss, "keycloak")
    assert env_value(env_map(build), "KC_DB") == env_value(env_map(app), "KC_DB")
    assert env_value(env_map(build), "KC_HEALTH_ENABLED") == env_value(env_map(app), "KC_HEALTH_ENABLED")
    assert "--http-relative-path=/" in " ".join(app["command"])
    # The runtime home is the emptyDir the stage fills; the root is read-only.
    mounts = {m["name"]: m for m in app["volumeMounts"]}
    assert mounts["kc-home"]["mountPath"] == "/opt/keycloak"
    assert mounts["tmp"]["mountPath"] == "/tmp"  # noqa: S108  # a mountPath assertion, not a temp-file use
    assert app["securityContext"]["readOnlyRootFilesystem"] is True
    volumes = {v["name"]: v for v in spec["volumes"]}
    assert "emptyDir" in volumes["kc-home"]
    assert "emptyDir" in volumes["tmp"]
    # The bundled-DB gate rides after the build stage.
    assert [c["name"] for c in spec["initContainers"]] == ["kc-build", "wait-for-postgres"]


@pytest.mark.covers(rules=["CHT-90", "CHT-91"])
def test__puller_master_realm_join_falls_back_to_the_shared_key() -> None:
    """global.realm=master restores the shared ingest key on the puller join (CHT-90/91)."""
    docs = helm_render(
        KC_CHART,
        sets=("global.domain=atlas.test", "telemetry.enabled=true", "realm.name=master"),
    )
    app = container(find(docs, "Deployment", "atlas-keycloak-metrics-puller"), "metrics-puller")
    envs = env_map(app)
    assert envs["OTEL_INGEST_CLIENT_SECRET"]["valueFrom"]["secretKeyRef"] == {
        "name": "atlas-otel-clients",
        "key": "OTEL_INGEST_CLIENT_SECRET",
    }


@pytest.mark.covers(rules=["CHT-43"])
def test__puller_gates_on_telemetry_and_bundled_database() -> None:
    """The puller gates on telemetry and the bundled database (CHT-43).

    Default off; external flavour (no bundled Postgres to watch) renders no
    puller even with telemetry on.
    """
    assert "atlas-keycloak-metrics-puller" not in names(helm_render(KC_CHART), "Deployment")
    docs = helm_render(
        KC_CHART,
        sets=(
            "global.domain=atlas.test",
            "telemetry.enabled=true",
            "database.flavor=external",
            "database.url=jdbc:postgresql://db.example:5432/keycloak?sslmode=verify-full&sslrootcert=/etc/aurelius-atlas/tls/ca.crt",
        ),
    )
    assert "atlas-keycloak-metrics-puller" not in names(docs, "Deployment")


@pytest.mark.covers(rules=["CHT-16"])
def test__management_port_probes_and_tls_listener(kc_docs: list[dict[str, Any]]) -> None:
    """HTTPS management probes, TLS browser listener, no dev truststore (CHT-16).

    Prod mode puts TLS on the management interface too (DD-260), so the
    probes' scheme is HTTPS — the plaintext probe the dev healthcheck uses
    only worked on the compose's named relaxation (ADR 039).
    """
    ss = find(kc_docs, "StatefulSet", "atlas-keycloak")
    c = container(ss, "keycloak")
    for probe in ("startupProbe", "readinessProbe", "livenessProbe"):
        assert c[probe]["httpGet"]["port"] == "management"
        assert c[probe]["httpGet"]["path"] == "/health/ready"
        assert c[probe]["httpGet"]["scheme"] == "HTTPS"
    assert c["startupProbe"]["failureThreshold"] * c["startupProbe"]["periodSeconds"] >= 300
    ports = {p["name"]: p["containerPort"] for p in c["ports"]}
    assert ports == {"https": 8443, "management": 9000, "jgroups": 7800}
    envs = env_map(c)
    assert env_value(envs, "KC_HTTPS_CERTIFICATE_FILE") == "/etc/aurelius-atlas/tls/tls.crt"
    assert env_value(envs, "KC_HTTP_ENABLED") == "false"
    assert "trustStore" not in yaml.dump(ss)


@pytest.mark.covers(rules=["CHT-16"])
def test__certificate_covers_issuer_and_cluster_names() -> None:
    """The Certificate SANs are the issuer host plus the in-cluster names."""
    docs = helm_render(KC_CHART, sets=("global.domain=atlas.example",))
    cert = find(docs, "Certificate", "atlas-keycloak")
    sans = set(cert["spec"]["dnsNames"])
    assert "auth.atlas.example" in sans
    assert {"atlas-keycloak", "atlas-keycloak.atlas.svc.cluster.local", "atlas-keycloak-rss"} <= sans
    assert cert["spec"]["secretName"] == "atlas-keycloak-tls"


@pytest.mark.covers(rules=["CHT-17"])
def test__postgres_certificate_covers_probe_and_jdbc_names(kc_docs: list[dict[str, Any]]) -> None:
    """The database Certificate SANs are the JDBC names plus the probe's dial.

    The pg_isready probes dial 127.0.0.1 under verify-full, so the loopback
    address must be a SAN (DD-258 — the dev tls.json lists it for this).
    """
    cert = find(kc_docs, "Certificate", "atlas-keycloak-postgres")
    sans = set(cert["spec"]["dnsNames"])
    assert {"atlas-keycloak-postgres", "atlas-keycloak-postgres.atlas.svc.cluster.local"} <= sans
    assert cert["spec"]["ipAddresses"] == ["127.0.0.1"]


@pytest.mark.covers(rules=["CHT-16"])
def test__bundled_flavor_waits_for_the_database(kc_docs: list[dict[str, Any]]) -> None:
    """A wait-for-postgres init container ports the compose depends_on (DD-258)."""
    ss = find(kc_docs, "StatefulSet", "atlas-keycloak")
    inits = pod_spec(ss)["initContainers"]
    assert "wait-for-postgres" in [c["name"] for c in inits]
    gate = next(c for c in inits if c["name"] == "wait-for-postgres")
    script = " ".join(gate["command"])
    assert "/dev/tcp/atlas-keycloak-postgres/5432" in script


@pytest.mark.covers(rules=["CHT-17"])
def test__bundled_postgres_boot(kc_docs: list[dict[str, Any]]) -> None:
    """The cert-copy boot, tmpfs /tmp, scram, and the shared Secret (CHT-17)."""
    ss = find(kc_docs, "StatefulSet", "atlas-keycloak-postgres")
    spec = pod_spec(ss)
    c = container(ss, "postgres")
    assert c["image"] == pinned_ref("dhi.io/postgres")  # CHT-93
    boot = c["command"][2]
    assert "mktemp -d" in boot
    assert "install -m 600 /certs/tls.crt" in boot
    assert "-c ssl=on" in boot
    assert "-c hba_file=/conf/pg_hba.conf" in boot
    volumes = {v["name"]: v for v in spec["volumes"]}
    assert volumes["tmp"]["emptyDir"].get("medium") == "Memory"
    assert "emptyDir" in volumes["run"]  # the unix-socket dir (DD-282 Tier 3)
    assert volumes["certs"]["secret"]["secretName"] == "atlas-keycloak-postgres-tls"
    assert volumes["conf"]["configMap"]["name"] == "atlas-keycloak-postgres"
    # Postgres 18 refuses a group-writable data dir; the kubelet's default
    # fsGroup policy would chmod the volume to 2770 on every remount (DD-662).
    assert spec["securityContext"]["fsGroupChangePolicy"] == "OnRootMismatch"
    assert container(ss, "postgres")["securityContext"]["readOnlyRootFilesystem"] is True
    run_mount = next(m for m in container(ss, "postgres")["volumeMounts"] if m["name"] == "run")
    assert run_mount["mountPath"] == "/run/postgresql"
    envs = env_map(c)
    assert env_value(envs, "POSTGRES_HOST_AUTH_METHOD") == "scram-sha-256"
    assert envs["POSTGRES_USER"]["valueFrom"]["secretKeyRef"] == {"name": "atlas-keycloak-database", "key": "user"}
    assert env_value(envs, "POSTGRES_DB") == "keycloak"
    # The probes pin verify-full against the issuer CA.
    for probe in ("startupProbe", "readinessProbe", "livenessProbe"):
        script = " ".join(c[probe]["exec"]["command"])
        assert "PGSSLMODE=verify-full" in script, probe
        assert "pg_isready" in script, probe


@pytest.mark.covers(rules=["CHT-17"])
def test__pg_hba_and_jdbc_verify_full(kc_docs: list[dict[str, Any]]) -> None:
    """The pg_hba is local-trust + hostssl-scram; the JDBC URL pins verify-full."""
    cm = find(kc_docs, "ConfigMap", "atlas-keycloak-postgres")
    hba = cm["data"]["pg_hba.conf"]
    assert "local all all trust" in hba
    assert "hostssl all all all scram-sha-256" in hba
    ss = find(kc_docs, "StatefulSet", "atlas-keycloak")
    jdbc = env_value(env_map(container(ss, "keycloak")), "KC_DB_URL")
    assert jdbc.startswith("jdbc:postgresql://atlas-keycloak-postgres:5432/keycloak?")
    assert "sslmode=verify-full" in jdbc
    assert "sslrootcert=/etc/aurelius-atlas/tls/ca.crt" in jdbc


@pytest.mark.covers(rules=["CHT-17"])
def test__external_flavor_renders_no_postgres() -> None:
    """flavor=external drops every Postgres resource and takes the URL (CHT-17).

    The wait-for-postgres init is bundled-only too — an external database is
    somebody else's availability contract (the kc-build stage is not: the
    read-only root needs it for every flavour).
    """
    docs = helm_render(
        KC_CHART,
        sets=(
            "database.flavor=external",
            "database.url=jdbc:postgresql://db.example:5432/keycloak?sslmode=verify-full&sslrootcert=/etc/aurelius-atlas/tls/ca.crt",
        ),
    )
    ss = find(docs, "StatefulSet", "atlas-keycloak")
    assert [c["name"] for c in pod_spec(ss)["initContainers"]] == ["kc-build"]
    pg_names = {"atlas-keycloak-postgres", "atlas-keycloak-postgres-tls"}
    assert not pg_names & names(docs, "StatefulSet")
    assert not pg_names & names(docs, "Service")
    assert not pg_names & names(docs, "Certificate")
    ss = find(docs, "StatefulSet", "atlas-keycloak")
    jdbc = env_value(env_map(container(ss, "keycloak")), "KC_DB_URL")
    assert jdbc.startswith("jdbc:postgresql://db.example:5432/")

    error = helm_render_fails(KC_CHART, sets=("database.flavor=external",))
    assert "database.url" in error


@pytest.mark.covers(rules=["CHT-18"])
def test__pdbs_for_stateful_pair(kc_docs: list[dict[str, Any]]) -> None:
    """Keycloak and its database each get a minAvailable-1 PDB (CHT-18)."""
    for name in ("atlas-keycloak", "atlas-keycloak-postgres"):
        pdb = find(kc_docs, "PodDisruptionBudget", name)
        assert pdb["spec"]["minAvailable"] == 1


@pytest.mark.covers(rules=["CHT-18"])
def test__postgres_volume_claim_storage_class() -> None:
    """The PG claim omits storageClassName at "" and carries it when set."""
    bare = find(helm_render(KC_CHART), "StatefulSet", "atlas-keycloak-postgres")
    assert "storageClassName" not in bare["spec"]["volumeClaimTemplates"][0]["spec"]
    docs = helm_render(KC_CHART, sets=("global.storageClass=fast-ssd",))
    ss = find(docs, "StatefulSet", "atlas-keycloak-postgres")
    assert ss["spec"]["volumeClaimTemplates"][0]["spec"]["storageClassName"] == "fast-ssd"


@pytest.mark.covers(rules=["CHT-62", "CHT-71"])
def test__keycloak_admits_the_in_cluster_dialers(kc_docs: list[dict[str, Any]]) -> None:
    """8443 accepts every credential-holder; 7800 only Keycloak; no 9000 at defaults (CHT-62/71).

    The dialer set is the full one — the four apps, the collector (JWKS and
    issuer-wait, DD-265's split-horizon), and the ES puller (its mint URL) —
    not a per-flag negotiation the chart cannot see. The management port
    appears in no bare rule; kubelet probes ride the node (the telemetry
    render adds the chart's own puller — DD-664, pinned below).
    """
    policy = find(kc_docs, "NetworkPolicy", "atlas-keycloak-ingress")
    assert policy["spec"]["podSelector"]["matchLabels"] == peer_labels("atlas-keycloak")
    assert policy_peers_by_port(kc_docs, "atlas-keycloak-ingress") == {
        8443: {
            "atlas-server",
            "atlas-data2model",
            "atlas-lineage-model",
            "atlas-validate-entity",
            "atlas-observability",
            "atlas-elasticsearch-metrics-puller",
            "atlas-redis-metrics-puller",
        },
        443: {
            "atlas-server",
            "atlas-data2model",
            "atlas-lineage-model",
            "atlas-validate-entity",
            "atlas-observability",
            "atlas-elasticsearch-metrics-puller",
            "atlas-redis-metrics-puller",
        },
        7800: {"atlas-keycloak"},
    }
    collector = [
        e["podSelector"]["matchLabels"]
        for r in policy["spec"]["ingress"]
        for e in r["from"]
        if e["podSelector"]["matchLabels"]["app.kubernetes.io/name"] == "atlas-observability"
    ]
    # CHT-86: Grafana's generic_oauth login (token exchange + JWKS) dials too.
    assert sorted(c.get("app.kubernetes.io/component") or "" for c in collector) == ["grafana", "observability"]
    ports = {p["port"] for r in policy["spec"]["ingress"] for p in r["ports"]}
    assert ports == {8443, 443, 7800}  # CHT-71: no management 9000


@pytest.mark.covers(rules=["CHT-62", "CHT-63"])
def test__telemetry_adds_the_keycloak_puller_to_both_policies() -> None:
    """The chart's own puller (telemetry-gated) dials Keycloak, Postgres, and (DD-664) the management scrape."""
    docs = helm_render(KC_CHART, sets=("global.domain=atlas.test", "telemetry.enabled=true"))
    dialers = policy_peers_by_port(docs, "atlas-keycloak-ingress")
    assert dialers[9000] == {"atlas-keycloak-metrics-puller"}  # DD-664: scrape, puller only
    # DD-664: the scrape target needs a Service entry beside the rule — the
    # same puller gate (no puller at the defaults, so no 9000 there).
    service = find(docs, "Service", "atlas-keycloak")
    assert {p["port"]: p["targetPort"] for p in service["spec"]["ports"]} == {
        8443: "https",
        443: "https",
        9000: "management",
    }
    assert dialers[8443] == {
        "atlas-server",
        "atlas-data2model",
        "atlas-lineage-model",
        "atlas-validate-entity",
        "atlas-observability",
        "atlas-elasticsearch-metrics-puller",
        "atlas-keycloak-metrics-puller",
        "atlas-redis-metrics-puller",
    }
    assert dialers[443] == dialers[8443]
    assert dialers[7800] == {"atlas-keycloak"}
    assert policy_peers_by_port(docs, "atlas-keycloak-postgres-ingress") == {
        5432: {"atlas-keycloak", "atlas-keycloak-metrics-puller", "atlas-keycloak-db-backup"}
    }


@pytest.mark.covers(rules=["CHT-63", "CHT-143"])
def test__bundled_postgres_admits_only_keycloak(kc_docs: list[dict[str, Any]]) -> None:
    """5432 accepts the Keycloak pods and the backup pod (CHT-63/143, bare render)."""
    policy = find(kc_docs, "NetworkPolicy", "atlas-keycloak-postgres-ingress")
    assert policy["spec"]["podSelector"]["matchLabels"] == peer_labels("atlas-keycloak-postgres")
    assert policy_peers_by_port(kc_docs, "atlas-keycloak-postgres-ingress") == {
        5432: {"atlas-keycloak", "atlas-keycloak-db-backup"}
    }
    ports = {p["port"] for r in policy["spec"]["ingress"] for p in r["ports"]}
    assert ports == {5432}


@pytest.mark.covers(rules=["CHT-63"])
def test__external_database_renders_no_postgres_policy() -> None:
    """An external database moves the target off-cluster — no policy here (CHT-63)."""
    docs = helm_render(
        KC_CHART,
        sets=(
            "global.domain=atlas.test",
            "database.flavor=external",
            "database.url=jdbc:postgresql://db.example:5432/keycloak?sslmode=verify-full&sslrootcert=/etc/aurelius-atlas/tls/ca.crt",
        ),
    )
    assert names(docs, "NetworkPolicy") == {"atlas-keycloak-ingress"}


_IDP_EGRESS = "atlas-keycloak-identity-provider-egress"
_IDP_EGRESS_ON = ("global.domain=atlas.test", "networkPolicy.egress.identityProviders.enabled=true")


@pytest.mark.covers(rules=["CHT-172"])
def test__identity_provider_egress_is_off_by_default(kc_docs: list[dict[str, Any]]) -> None:
    """A realm that brokers no provider dials out to nothing (CHT-172, DD-968).

    The stock render carries no egress policy for Keycloak, so the namespace's
    deny (10.19) holds for its pods.
    """
    assert _IDP_EGRESS not in names(kc_docs, "NetworkPolicy")


@pytest.mark.covers(rules=["CHT-172"])
def test__identity_provider_egress_is_public_443_from_keycloak_alone() -> None:
    """Switched on, Keycloak reaches a brokered provider on 443 and nothing private (CHT-172, DD-1028).

    The rule selects the Keycloak pods by the chart's selector labels, which the
    bundled Postgres, the backup and the restore pods don't carry, and opens
    443/TCP to the public internet minus private and link-local space: no
    second east-west path, and not the cloud metadata server.
    """
    policy = find(helm_render(KC_CHART, sets=_IDP_EGRESS_ON), "NetworkPolicy", _IDP_EGRESS)
    assert policy["spec"]["podSelector"]["matchLabels"] == peer_labels("atlas-keycloak")
    assert policy["spec"]["policyTypes"] == ["Egress"]
    (rule,) = policy["spec"]["egress"]
    (peer,) = rule["to"]
    assert peer["ipBlock"]["cidr"] == "0.0.0.0/0"
    assert peer["ipBlock"]["except"] == ["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "169.254.0.0/16"]
    assert rule["ports"] == [{"port": 443, "protocol": "TCP"}]


@pytest.mark.covers(rules=["CHT-173"])
def test__identity_provider_egress_follows_the_network_policy_switch() -> None:
    """The chart's networkPolicy.enabled gates the egress rule with the ingress ones (CHT-173).

    With policies off nothing is denied, so a rule that opens a path would only
    state a need; with policies on and a release prefix, the rule and its
    selector follow the release's names.
    """
    off = helm_render(KC_CHART, sets=(*_IDP_EGRESS_ON, "networkPolicy.enabled=false"))
    assert names(off, "NetworkPolicy") == set()
    prefixed = helm_render(KC_CHART, release="foo", sets=_IDP_EGRESS_ON)
    policy = find(prefixed, "NetworkPolicy", "foo-atlas-keycloak-identity-provider-egress")
    assert policy["spec"]["podSelector"]["matchLabels"] == peer_labels("atlas-keycloak", instance="foo")


@pytest.mark.covers(rules=["CHT-70"])
def test__puller_peers_follow_the_release_prefix() -> None:
    """fullname-derived peers carry the release-qualified pod name (CHT-70)."""
    docs = helm_render(KC_CHART, release="foo", sets=("global.domain=atlas.test", "telemetry.enabled=true"))
    peers = [
        e["podSelector"]["matchLabels"]
        for r in find(docs, "NetworkPolicy", "foo-atlas-keycloak-ingress")["spec"]["ingress"]
        if r["ports"][0]["port"] == 8443
        for e in r["from"]
    ]
    assert peer_labels("foo-atlas-keycloak-metrics-puller", instance="foo") in peers
    assert peer_labels("atlas-server", instance="foo") in peers
    pg_peers = [
        e["podSelector"]["matchLabels"]
        for r in find(docs, "NetworkPolicy", "foo-atlas-keycloak-postgres-ingress")["spec"]["ingress"]
        for e in r["from"]
    ]
    assert peer_labels("foo-atlas-keycloak-metrics-puller", instance="foo") in pg_peers
    assert peer_labels("atlas-keycloak", instance="foo") in pg_peers


@pytest.mark.covers(rules=["CHT-62", "CHT-72"])
def test__keycloak_network_policy_off_changes_nothing_else() -> None:
    """The disable switch removes both policies and nothing else (CHT-72)."""
    on = helm_render(KC_CHART)
    off = helm_render(KC_CHART, sets=("networkPolicy.enabled=false",))
    assert names(on, "NetworkPolicy") == {"atlas-keycloak-ingress", "atlas-keycloak-postgres-ingress"}
    assert names(off, "NetworkPolicy") == set()

    def rest(docs: list[dict[str, Any]]) -> list[tuple[str, str]]:
        return sorted((d["kind"], d["metadata"]["name"]) for d in docs if d["kind"] != "NetworkPolicy")

    assert rest(on) == rest(off)


# --------------------------------------------------------------------------
# 10.7 — the production identity realm (CHT-74..80).


def _rendered_asset(docs: list[dict[str, Any]], realm: str = "aurelius-atlas") -> dict[str, Any]:
    """The imported realm asset, parsed out of the rendered ConfigMap."""
    cm = find(docs, "ConfigMap", "atlas-keycloak-realm")
    return json.loads(cm["data"][f"{realm}.json"])


def _dev_asset() -> dict[str, Any]:
    return json.loads((KC_CHART / "files/master.json").read_text())


@pytest.mark.covers(rules=["CHT-74"])
def test__stock_import_selects_the_production_realm(kc_docs: list[dict[str, Any]]) -> None:
    """The chart's default realm is aurelius-atlas, asset and stamp alike.

    CHT-74: files/<global.realm>.json is what Keycloak imports, and the file
    stamps realm/id = that name — a renamed global.realm selects the peer
    asset in the same render.
    """
    asset = _rendered_asset(kc_docs)
    assert asset["realm"] == "aurelius-atlas"

    docs = helm_render(KC_CHART, sets=("global.realm=master",))
    assert find(docs, "ConfigMap", "atlas-keycloak-realm")["data"].keys() == {"master.json"}

    # realm.name overrides global.realm (the chart-level pin wins).
    docs = helm_render(KC_CHART, sets=("global.realm=master", "realm.name=aurelius-atlas"))
    assert find(docs, "ConfigMap", "atlas-keycloak-realm")["data"].keys() == {"aurelius-atlas.json"}


@pytest.mark.covers(rules=["CHT-78"])
def test__unknown_realm_fails_the_render() -> None:
    """A realm with no shipped asset is a render error, never a silent no-import."""
    error = helm_render_fails(KC_CHART, sets=("realm.name=does-not-exist",))
    assert "not a shipped realm asset" in error


@pytest.mark.covers(rules=["CHT-118", "CHT-119"])
def test__prod_realm_carries_no_scanner_registration(kc_docs: list[dict[str, Any]]) -> None:
    """Scanner clients are the deployment's own registration (CHT-118/119, DD-509).

    The scanners run on customer systems (DD-508), so the hardened realm
    registers none of them and the chart's import envs feed no scanner
    secret: the deployment registers the client in its own issuer and places
    its own credential Secret (the chart's auth.secretName join, CHT-116).
    The dev realm (import/master.json, carried by the master asset and fed by
    the dev compose) keeps the clients 12.2/13.1/13.3 landed there for the
    repo's own stack — that is the dev path, not the shipped contract.
    """
    asset = _rendered_asset(kc_docs)
    clients = {c["clientId"] for c in asset["clients"]}
    assert not clients & set(SCANNER_CLIENT_IDS)
    placeholders = json.dumps(asset)
    for client in SCANNER_CLIENT_IDS:
        env = f"{client.removeprefix('aurelius-atlas-').upper().replace('-', '_')}_CLIENT_SECRET"
        assert env not in placeholders
    envs = env_map(container(find(kc_docs, "StatefulSet", "atlas-keycloak"), "keycloak"))
    assert not [n for n in envs if n.endswith("_SCANNER_CLIENT_SECRET")]


@pytest.mark.covers(rules=["CHT-75", "CHT-110", "CHT-137"])
def test__prod_asset_carries_only_the_application_surface(kc_docs: list[dict[str, Any]]) -> None:
    """Minimal authoring: the app's clients/roles/scope, no Keycloak built-ins.

    CHT-75: Keycloak recreates its own per-realm defaults when the realm is
    imported, so the asset never carries them (and never master's admin
    composites); no end-users are seeded — the hardened realm is empty of
    people, an operator provisions them.
    """
    asset = _rendered_asset(kc_docs)
    client_ids = {c["clientId"] for c in asset["clients"]}
    otel = {
        "otel-atlas-server",
        "otel-data2model",
        "otel-elasticsearch",
        "otel-keycloak",
        "otel-lineage-model",
        "otel-postgres",
        "otel-redis",
        "otel-validate-entity",
    }
    assert (
        client_ids
        == {
            "aurelius",
            "aurelius-mcp",
            "aurelius-atlas-server",
            "grafana",
            "aurelius-atlas-provisioning",
            "aurelius-atlas-admin",
            "aurelius-atlas-validate-entity",
            "account",
            "account-console",
        }
        | otel
    )  # grafana: CHT-81; server client: CHT-110, both realms; the provisioning client: TRM-11;
    # the MCP sign-in client: MCP-49 (21.7);
    # the admin client: DD-666; the validator client: CHT-113 (12.7, VEV-04);
    # the account pair: IRT-06 (the live 403: Keycloak makes its built-ins before
    # importing a file's client scopes, so an unnamed console gets none, its token
    # carries no roles, and the account page answers 403 — the asset names them)
    assert (
        not {
            "admin-cli",
            "broker",
            "security-admin-console",
            "realm-management",
            "master-realm",
        }
        & client_ids
    )
    # The named account pair carries what Keycloak would have made, plus the
    # browser webOrigins the webapp's cross-origin account call needs (SHC-10).
    (account,) = [c for c in asset["clients"] if c["clientId"] == "account"]
    (console,) = [c for c in asset["clients"] if c["clientId"] == "account-console"]
    (aur,) = [c for c in asset["clients"] if c["clientId"] == "aurelius"]
    for built_in in (account, console):
        assert {"roles", "profile", "email", "basic"} <= set(built_in["defaultClientScopes"])
        assert built_in["redirectUris"] == ["/realms/aurelius-atlas/account/*"]
    assert account["webOrigins"] == aur["webOrigins"]  # the same browser hosts (SHC-10)
    assert console["webOrigins"] == []  # the console calls its own origin
    # The default role grants everyone the account page's two roles, and the
    # scope mappings hand them to both the console's token and the webapp's.
    default = next(role for role in asset["roles"]["realm"] if role["name"] == "default-roles-aurelius-atlas")
    assert sorted(default["composites"]["client"]["account"]) == ["manage-account", "view-profile"]
    assert {"client": "account-console", "roles": ["manage-account", "view-groups"]} in asset["clientScopeMappings"][
        "account"
    ]
    # No person: the provisioning (TRM-11), admin (DD-666) and validator (CHT-113) clients' service accounts.
    assert sorted(user["username"] for user in asset.get("users", [])) == [
        "service-account-aurelius-atlas-admin",
        "service-account-aurelius-atlas-provisioning",
        "service-account-aurelius-atlas-validate-entity",
    ]
    # IRT-06: the default role is the asset's own now — it is what grants every
    # person the account page's two roles, which Keycloak would have wired itself
    # only for a built-in it created on its own.
    assert asset["defaultRole"]["name"] == "default-roles-aurelius-atlas"
    assert not asset.get("realmRoles")
    # email/profile/roles (CHT-133, DD-656, DD-659): the clients name them
    # in their default scopes, and Keycloak drops unresolvable references at
    # import, so an undefined scope silently vanishes from tokens. Grafana's
    # login proved it live twice: the authorize request died with
    # invalid_scope, and later the role gate denied every user, until the
    # realm defined them. The audience scope stays the only custom one.
    # TKS-01 (15.8a, DD-731): after the four, every other scope a client or the
    # realm's defaults name, as the dev realm defines it.
    assert [s["name"] for s in asset["clientScopes"]] == ["email", "profile", "otel-ingest", "roles", *DEV_SCOPES]
    assert not asset.get("components")
    # The one flow family the asset carries is the application's own (MCP-49, 21.7): browser-mcp,
    # Keycloak's browser flow without the SSO cookie, bound to aurelius-mcp. No built-in rides along.
    flows = asset.get("authenticationFlows", [])
    assert {f["alias"] for f in flows if f["topLevel"]} == {"browser-mcp"}
    assert all(f["alias"] == "browser-mcp" or f["alias"].startswith("MCP ") for f in flows)
    assert not [f["alias"] for f in flows if f["builtIn"]]
    roles = asset["roles"]["client"]
    assert {r["name"] for r in roles["aurelius"]} == {"aurelius-write"}
    assert {r["name"] for r in roles["grafana"]} == {"admin", "editor"}  # CHT-81
    atlas = {"atlas-read", "atlas-write", "atlas-types", "atlas-admin", "atlas-classifications", "atlas-aliases"}
    assert {r["name"] for r in roles["aurelius-atlas-server"]} == atlas  # 6.2c, DD-300
    # IRT-06: Keycloak's built-in account roles, so the default role's composites
    # and the console's scope mapping resolve at import.
    assert {r["name"] for r in roles["account"]} == {
        "delete-account",
        "manage-account",
        "manage-account-links",
        "manage-consent",
        "view-applications",
        "view-consent",
        "view-groups",
        "view-profile",
    }
    assert set(roles) == {"account", "aurelius", "aurelius-atlas-server", "grafana"}


@pytest.mark.covers(rules=["CHT-76", "CHT-110"])
def test__prod_realm_is_hardened(kc_docs: list[dict[str, Any]]) -> None:
    """The pentest H3 list, read off the imported asset.

    Realm flags: TLS everywhere, brute force on, self-service off, a real
    password policy, events on. The aurelius browser client stays public +
    standard-flow, loses ROPC, gains PKCE S256, and pins its post-logout
    URIs; the otel-* accounts stay confidential service accounts with one
    per-client placeholder secret each (CHT-87, DD-277 — never a rendered
    secret).
    """
    asset = _rendered_asset(kc_docs)
    assert asset["sslRequired"] == "all"
    assert asset["bruteForceProtected"] is True
    assert asset["failureFactor"] <= 30
    assert asset["registrationAllowed"] is False
    assert asset["resetPasswordAllowed"] is False
    assert asset["rememberMe"] is False
    policies = {term.split("(")[0] for term in asset["passwordPolicy"].split(" and ")}
    assert {"length", "upperCase", "lowerCase", "digits", "specialChars"} <= policies
    assert policies <= KEYCLOAK_PASSWORD_POLICIES  # an unknown name fails the import ("Password policy not found")
    assert asset["eventsEnabled"] is True
    assert asset["adminEventsEnabled"] is True

    (aur,) = [c for c in asset["clients"] if c["clientId"] == "aurelius"]
    assert aur["publicClient"] is True
    assert aur["standardFlowEnabled"] is True
    assert aur["directAccessGrantsEnabled"] is False
    assert aur["bearerOnly"] is False
    assert aur["serviceAccountsEnabled"] is False
    assert aur["attributes"]["pkce.code.challenge.method"] == "S256"
    assert aur["attributes"]["post.logout.redirect.uris"] != "*"  # dev's pin, replaced by hosts

    # CHT-110 (10.12): the server client is the confidential RP of its own
    # API — auth-code + PKCE, no ROPC, no service account, placeholder secret.
    (srv,) = [c for c in asset["clients"] if c["clientId"] == "aurelius-atlas-server"]
    assert srv["publicClient"] is False
    assert srv["standardFlowEnabled"] is True
    assert srv["directAccessGrantsEnabled"] is False
    assert srv["bearerOnly"] is False
    assert srv["serviceAccountsEnabled"] is False
    assert srv["clientAuthenticatorType"] == "client-secret"
    assert srv["secret"] == "${ATLAS_SERVER_CLIENT_SECRET}"  # noqa: S105  # the placeholder, never a secret
    assert srv["attributes"]["pkce.code.challenge.method"] == "S256"

    for client in asset["clients"]:
        if not client["clientId"].startswith("otel-"):
            continue
        assert client["publicClient"] is False
        assert client["serviceAccountsEnabled"] is True
        assert client["standardFlowEnabled"] is False
        # CHT-87: one placeholder per client, derived from the client id.
        env = client["clientId"].upper().replace("-", "_")
        assert client["secret"] == f"${{{env}_CLIENT_SECRET}}"  # the placeholder rule, never a secret


@pytest.mark.covers(rules=["CHT-77", "CHT-110"])
def test__browser_origins_carry_the_deployed_hosts() -> None:
    """Host tokens substitute to real hosts; localhost never reaches a cluster.

    CHT-77: values hosts win, else the derived default (the apex for the
    product, <label>.<domain> otherwise, ADR 069); the bare render falls back
    to <release>.localhost so lint/template succeed. Credential placeholders
    survive substitution verbatim (DD-256's rule).
    """
    docs = helm_render(KC_CHART, sets=("global.domain=atlas.example",))
    asset = _rendered_asset(docs)
    (aur,) = [c for c in asset["clients"] if c["clientId"] == "aurelius"]
    assert aur["redirectUris"] == ["https://atlas.example/*", "https://dashboard.atlas.example/*"]
    assert aur["webOrigins"] == ["https://atlas.example", "https://dashboard.atlas.example"]
    post_logout = aur["attributes"]["post.logout.redirect.uris"].split(URI_SEPARATOR)
    assert set(post_logout) == {"https://atlas.example/*", "https://dashboard.atlas.example/*"}
    # CHT-110 (10.12): the server client's AUT-05 return leg lands on its own
    # login.jsp — the browser hosts, per-host.
    (srv,) = [c for c in asset["clients"] if c["clientId"] == "aurelius-atlas-server"]
    assert srv["redirectUris"] == ["https://atlas.example/login.jsp", "https://dashboard.atlas.example/login.jsp"]
    srv_post_logout = set(srv["attributes"]["post.logout.redirect.uris"].split(URI_SEPARATOR))
    assert srv_post_logout == {"https://atlas.example/*", "https://dashboard.atlas.example/*"}

    docs = helm_render(
        KC_CHART,
        sets=(
            "global.domain=atlas.example",
            "global.hosts.app.host=docs.example",
            "global.hosts.dashboard.host=dash.example",
        ),
    )
    text = find(docs, "ConfigMap", "atlas-keycloak-realm")["data"]["aurelius-atlas.json"]
    assert "https://docs.example/*" in text
    assert "https://dash.example" in text
    assert "https://atlas.example" not in text

    # No cluster render of the prod asset carries a localhost browser origin
    # or a + — the aurelius client's, checked per-client since the grafana
    # client deliberately registers a localhost redirect (CHT-82, DD-276).
    for rendered in (
        docs,
        helm_render(KC_CHART, sets=("global.domain=atlas.example",)),
    ):
        text = find(rendered, "ConfigMap", "atlas-keycloak-realm")["data"]["aurelius-atlas.json"]
        (a,) = [c for c in json.loads(text)["clients"] if c["clientId"] == "aurelius"]
        uris = a["redirectUris"] + a["webOrigins"] + a["attributes"]["post.logout.redirect.uris"].split(URI_SEPARATOR)
        assert not [u for u in uris if "localhost" in u or "127.0.0.1" in u or u == "+"], uris
        assert "127.0.0.1" not in text
        # The stock "+" is the account pair's own logout answer only (IRT-06): it
        # resolves to the console's same auth origin, and the chart has no auth-host
        # token to spell it. No other client carries it.
        plus = [
            c["clientId"]
            for c in json.loads(text)["clients"]
            if c.get("attributes", {}).get("post.logout.redirect.uris") == "+"
        ]
        assert set(plus) == {"account", "account-console"}, plus
    # CHT-87: every per-client placeholder survives substitution verbatim.
    for client in OTEL_CLIENT_IDS:
        env = client.upper().replace("-", "_")
        assert f"${{{env}_CLIENT_SECRET}}" in text  # the placeholder, never a secret
    assert "${OTEL_INGEST_CLIENT_SECRET}" not in text  # the shared spelling is gone


@pytest.mark.covers(rules=["CHT-81", "CHT-82"])
def test__grafana_client_is_a_prod_only_confidential_rp() -> None:
    """The grafana relying-party client: confidential, placeholder secret, host + localhost redirects.

    CHT-81: the one client the dev asset lacks — publicClient off,
    standard flow on, ROPC/device/CIBA off, ${GRAFANA_CLIENT_SECRET} as its
    secret, PKCE S256, and the editor/admin client roles. CHT-82: its
    redirects are the substituted grafana host plus the deliberate
    localhost port-forward entry.
    """
    prod_text = (KC_CHART / "files/aurelius-atlas.json").read_text()
    assert "${GRAFANA_CLIENT_SECRET}" in prod_text  # the placeholder, never a secret
    assert "grafana" not in (KC_CHART / "files/master.json").read_text()
    assert "grafana" not in (WORKSPACE / "infra/keycloak/import/master.json").read_text()

    asset = _rendered_asset(helm_render(KC_CHART, sets=("global.domain=atlas.example",)))
    (g,) = [c for c in asset["clients"] if c["clientId"] == "grafana"]
    assert g["publicClient"] is False
    assert g["standardFlowEnabled"] is True
    assert g["implicitFlowEnabled"] is False
    assert g["directAccessGrantsEnabled"] is False
    assert g["serviceAccountsEnabled"] is False
    assert g["clientAuthenticatorType"] == "client-secret"
    assert g["secret"] == "${GRAFANA_CLIENT_SECRET}"  # noqa: S105  # the placeholder, never a secret
    assert g["attributes"]["pkce.code.challenge.method"] == "S256"
    assert g["redirectUris"] == [
        "https://observability.atlas.example/login/generic_oauth",
        "http://localhost:3000/login/generic_oauth",
    ]
    assert g["webOrigins"] == ["https://observability.atlas.example"]

    roles = {r["name"]: r for r in asset["roles"]["client"]["grafana"]}
    assert set(roles) == {"admin", "editor"}
    for role in roles.values():
        assert role["clientRole"] is True
        assert role["containerId"] == g["id"]


@pytest.mark.covers(rules=["CHT-82"])
def test__grafana_host_token_follows_the_host_rule() -> None:
    """__O11Y_HOST__ substitutes like the browser hosts (CHT-82).

    Values override wins, else observability.<domain>; the bare render falls
    back to <release>.localhost so lint/template succeed.
    """
    docs = helm_render(
        KC_CHART,
        sets=("global.domain=atlas.example", "global.hosts.o11y.host=metrics.example"),
    )
    text = find(docs, "ConfigMap", "atlas-keycloak-realm")["data"]["aurelius-atlas.json"]
    assert "https://metrics.example/login/generic_oauth" in text
    assert "observability.atlas.example" not in text

    bare = helm_render(KC_CHART, release="foo")
    text = find(bare, "ConfigMap", "foo-atlas-keycloak-realm")["data"]["aurelius-atlas.json"]
    assert "https://foo.localhost/login/generic_oauth" in text


def _without_mcp_client(realm: dict[str, Any]) -> list[dict[str, Any]]:
    """The catalogue roles' client scope mappings, less the prod-own MCP sign-in client's (MCP-49)."""
    mappings = realm["clientScopeMappings"]["aurelius-atlas-server"]
    return [mapping for mapping in mappings if mapping["client"] != "aurelius-mcp"]


@pytest.mark.covers(rules=["CHT-79", "CHT-110", "AUZ-15", "CHT-137"])
def test__prod_asset_stays_peer_faithful_to_the_dev_asset() -> None:
    """The two-realm drift guard (CHT-79): application peers must match.

    Structural, not byte — the prod asset is minimally authored (DD-273):
    the otel-* clients and the otel-ingest scope equal their dev peers
    exactly (modulo ids), and the aurelius client differs only in the
    hardening fields. An identity change in the dev realm that is neither
    mirrored here nor named in its commit fails this test. CHT-81's grafana
    client is the one named exception: prod-only (the dev compose Grafana
    stays anonymous, DV-113), so the prod set is the dev set plus it.
    CHT-87 (DD-277) amends the rule once more: the otel peers equal minus
    id *and* secret — the prod secret is deliberately the per-client
    placeholder where dev shares one, and the delta itself is pinned.
    """
    prod = json.loads((KC_CHART / "files/aurelius-atlas.json").read_text())
    dev = _dev_asset()
    dev_by_id = {c["clientId"]: c for c in dev["clients"]}
    prod_by_id = {c["clientId"]: c for c in prod["clients"]}

    own = {
        "aurelius",
        "aurelius-mcp",  # MCP-49 (21.7): the dev realm's agents mint tokens of "aurelius" directly
        "aurelius-atlas-server",
        "grafana",
        "aurelius-atlas-provisioning",
        "aurelius-atlas-admin",
        "aurelius-atlas-validate-entity",
        "account",  # IRT-06: the account pair, checked in its own test below
        "account-console",
    }
    assert set(prod_by_id) - own == {c for c in dev_by_id if c.startswith("otel-")}
    # TRM-11: the provisioning client is the same in both realms.
    assert prod_by_id["aurelius-atlas-provisioning"] == dev_by_id["aurelius-atlas-provisioning"]
    # DD-666: so is the platform admin client.
    assert prod_by_id["aurelius-atlas-admin"] == dev_by_id["aurelius-atlas-admin"]
    # CHT-113 (12.7, VEV-04): so is the validate-entity service client. It is a faithful copy, not
    # a prod-own client — leaving it out let the prod realm ship without the identity the app's
    # rules leg mints as, so every POST / answered 502 and the editor's governance banner went blank.
    # The explicit access KeyErrors if the client ever vanishes (the otel set-equality alone would not).
    assert prod_by_id["aurelius-atlas-validate-entity"] == dev_by_id["aurelius-atlas-validate-entity"]
    assert "grafana" not in dev_by_id  # CHT-81: the exception is prod-only
    for name in set(prod_by_id) - own:
        prod_client, dev_client = prod_by_id[name], dev_by_id[name]
        # CHT-87: the secret is the one allowed delta, spelled per client.
        env = name.upper().replace("-", "_")
        assert prod_client["secret"] == f"${{{env}_CLIENT_SECRET}}"
        assert dev_client["secret"] == "${OTEL_INGEST_CLIENT_SECRET}"  # noqa: S105
        assert {k: v for k, v in prod_client.items() if k != "secret"} == {
            k: v for k, v in dev_client.items() if k != "secret"
        }, name

    def strip_ids(obj: dict[str, Any]) -> dict[str, Any]:
        out = {k: v for k, v in obj.items() if k != "id"}
        if "protocolMappers" in out:
            out["protocolMappers"] = [{k: v for k, v in pm.items() if k != "id"} for pm in out["protocolMappers"]]
        return out

    dev_scope = next(s for s in dev["clientScopes"] if s["name"] == "otel-ingest")
    prod_scope = next(s for s in prod["clientScopes"] if s["name"] == "otel-ingest")
    assert strip_ids(prod_scope) == strip_ids(dev_scope)
    # CHT-133 (DD-656): the two built-in scopes prod adds are prod-only like
    # the grafana client they serve (the dev compose's Grafana stays
    # anonymous, DV-113) — trimmed to the mappers the logins read, in the
    # shape the live realm proved. They share no peer to drift from.
    assert {s["name"] for s in prod["clientScopes"]} == {"email", "profile", "otel-ingest", "roles", *DEV_SCOPES}
    email = next(s for s in prod["clientScopes"] if s["name"] == "email")
    assert {m["name"] for m in email["protocolMappers"]} == {"email", "email_verified"}
    profile = next(s for s in prod["clientScopes"] if s["name"] == "profile")
    assert {m["name"] for m in profile["protocolMappers"]} == {"username", "given name", "family name"}
    # roles (DD-661, CHT-137): the resource_access.<client>.roles claim the
    # Grafana gate and the server authorization read. Without the definition
    # the clients' scope references resolve to nothing and no token carries
    # the claim (the live denial that proved it).
    roles_scope = next(s for s in prod["clientScopes"] if s["name"] == "roles")
    mapper = next(
        m for m in roles_scope["protocolMappers"] if m["protocolMapper"] == "oidc-usermodel-client-role-mapper"
    )
    assert mapper["config"]["claim.name"] == "resource_access.${client_id}.roles"
    assert mapper["config"]["id.token.claim"] == "true"
    assert mapper["config"]["access.token.claim"] == "true"
    assert mapper["config"]["multivalued"] == "true"

    dev_aur, prod_aur = dev_by_id["aurelius"], prod_by_id["aurelius"]
    assert set(dev_aur) == set(prod_aur)
    hardened = {"id", "directAccessGrantsEnabled", "attributes", "redirectUris", "webOrigins"}
    changed = {k for k in dev_aur if dev_aur[k] != prod_aur[k]}
    assert changed <= hardened, changed
    # CHT-110 (10.12): the server client carries the same drift rule — the
    # localhost pins become host tokens, its secret placeholder is the one
    # spelling both assets share (6.1a/DD-250's client, unchanged otherwise).
    dev_srv, prod_srv = dev_by_id["aurelius-atlas-server"], prod_by_id["aurelius-atlas-server"]
    assert set(dev_srv) == set(prod_srv)
    assert dev_srv["secret"] == prod_srv["secret"] == "${ATLAS_SERVER_CLIENT_SECRET}"  # noqa: S105
    srv_changed = {k for k in dev_srv if dev_srv[k] != prod_srv[k]}
    assert srv_changed <= {"attributes", "redirectUris"}, srv_changed
    # The aurelius-write role is dev's, re-pointed at the prod client id.
    dev_role = next(r for r in dev["roles"]["client"]["aurelius"] if r["name"] == "aurelius-write")
    (prod_role,) = prod["roles"]["client"]["aurelius"]
    (prod_client,) = [c for c in prod["clients"] if c["clientId"] == "aurelius"]
    assert strip_ids(prod_role) == {**strip_ids(dev_role), "containerId": prod_client["id"]}
    # 6.2c (DD-300): the server client's four atlas roles, and their mapping into
    # the aurelius client's scope, are dev's exactly; no user holds them in prod.
    assert prod["roles"]["client"]["aurelius-atlas-server"] == dev["roles"]["client"]["aurelius-atlas-server"]
    # MCP-49 (21.7): the prod-own MCP sign-in client carries the same mapping as aurelius.
    assert _without_mcp_client(prod) == dev["clientScopeMappings"]["aurelius-atlas-server"]


@pytest.mark.covers(rules=["IRT-06", "CHT-79"])
def test__prod_asset_names_the_account_pair_like_dev() -> None:
    """The account pair keeps dev's shape (IRT-06), so a fresh import serves the account page.

    Keycloak creates its built-ins before a file's client scopes exist, so an
    unnamed console gets none and the account page 403s — the live denial that
    made the asset name the pair. The account client gains the browser
    webOrigins (the webapp's cross-origin language save, SHC-10); the console
    stays same-origin; the paths carry the realm's own name; and both the
    console's and the webapp's scope mappings carry the account roles.
    """
    prod = json.loads((KC_CHART / "files/aurelius-atlas.json").read_text())
    dev = _dev_asset()
    prod_by_id = {c["clientId"]: c for c in prod["clients"]}
    dev_by_id = {c["clientId"]: c for c in dev["clients"]}

    def strip_ids(obj: dict[str, Any]) -> dict[str, Any]:
        out = {k: v for k, v in obj.items() if k != "id"}
        if "protocolMappers" in out:
            out["protocolMappers"] = [{k: v for k, v in pm.items() if k != "id"} for pm in out["protocolMappers"]]
        return out

    hardened = {"id", "directAccessGrantsEnabled", "attributes", "redirectUris", "webOrigins"}
    for built_in, allowed in (("account", hardened), ("account-console", hardened - {"webOrigins"})):
        dev_bi, prod_bi = strip_ids(dev_by_id[built_in]), strip_ids(prod_by_id[built_in])
        prod_bi.pop("description")  # the prod-only reason, like grafana's
        assert set(dev_bi) <= set(prod_bi)
        changed = {k for k in dev_bi if dev_bi[k] != prod_bi[k]}
        assert changed <= allowed | {"baseUrl", "redirectUris"}, (built_in, changed)
        assert prod_bi["redirectUris"] == ["/realms/aurelius-atlas/account/*"]
        assert {"roles", "basic", "profile", "email"} <= set(prod_bi["defaultClientScopes"])
    for entry in dev["clientScopeMappings"]["account"]:
        assert entry in prod["clientScopeMappings"]["account"]
    assert {"client": "aurelius", "roles": ["manage-account", "view-profile"]} in prod["clientScopeMappings"]["account"]
    for asset in (prod, dev):
        default = next(r for r in asset["roles"]["realm"] if r["name"].startswith("default-roles"))
        assert sorted(default["composites"]["client"]["account"]) == ["manage-account", "view-profile"]


@pytest.mark.covers(rules=["TKS-01", "TKS-03"])
def test__prod_asset_defines_every_scope_it_names() -> None:
    """Every client scope a client or the realm's defaults name is defined in the production realm (TKS-01).

    A realm file that lists client scopes gets none of Keycloak's built-in ones, and Keycloak drops a reference
    it cannot resolve: with tenancy on, the webapp's sign-in asked for the undefined ``organization`` and failed
    with ``invalid_scope``. The scopes the realm takes from dev are dev's own, ids aside, so the realms cannot drift.
    The ``roles`` scope resolves the audience and carries the realm roles beside DD-661's mapper (TKS-03).
    """
    prod = json.loads((KC_CHART / "files/aurelius-atlas.json").read_text())
    dev = _dev_asset()
    defined = {scope["name"] for scope in prod["clientScopes"]}
    named = set(prod["defaultDefaultClientScopes"]) | set(prod["defaultOptionalClientScopes"])
    for client_ in prod["clients"]:
        named |= set(client_.get("defaultClientScopes") or []) | set(client_.get("optionalClientScopes") or [])
    assert named <= defined, sorted(named - defined)

    def strip_ids(obj: dict[str, Any]) -> dict[str, Any]:
        out = {k: v for k, v in obj.items() if k != "id"}
        out["protocolMappers"] = [{k: v for k, v in pm.items() if k != "id"} for pm in out.get("protocolMappers", [])]
        return out

    prod_by_name = {scope["name"]: scope for scope in prod["clientScopes"]}
    dev_by_name = {scope["name"]: scope for scope in dev["clientScopes"]}
    for name in DEV_SCOPES:
        assert "id" not in prod_by_name[name], name  # Keycloak makes the ids at import
        assert strip_ids(prod_by_name[name]) == strip_ids(dev_by_name[name]), name
    organization = prod_by_name["organization"]["protocolMappers"]
    assert [mapper["protocolMapper"] for mapper in organization] == ["oidc-organization-membership-mapper"]
    roles = {mapper["protocolMapper"] for mapper in prod_by_name["roles"]["protocolMappers"]}
    assert roles == {
        "oidc-usermodel-client-role-mapper",
        "oidc-audience-resolve-mapper",
        "oidc-usermodel-realm-role-mapper",
    }


@pytest.mark.covers(rules=["CHT-80", "CHT-87"])
def test__demo_user_placeholders_are_master_only() -> None:
    """The prod asset carries only the otel placeholders (no user secrets).

    CHT-87 (DD-277) amended the otel side: seven per-client placeholders
    replace the single shared one; master's asset keeps the shared spelling.
    """
    prod_text = (KC_CHART / "files/aurelius-atlas.json").read_text()
    for client in OTEL_CLIENT_IDS:
        env = client.upper().replace("-", "_")
        assert f"${{{env}_CLIENT_SECRET}}" in prod_text  # placeholders, never secrets
    assert "${OTEL_INGEST_CLIENT_SECRET}" not in prod_text  # the shared spelling is prod-free now
    assert "${DEV_USER_WRITER_PASSWORD}" not in prod_text
    assert "${DEV_USER_READER_PASSWORD}" not in prod_text
    master_text = (KC_CHART / "files/master.json").read_text()
    assert "${DEV_USER_WRITER_PASSWORD}" in master_text
    assert "${OTEL_INGEST_CLIENT_SECRET}" in master_text  # master's asset shares one


@pytest.mark.covers(rules=["CHT-92"])
def test__digest_wins_over_tag_at_keycloak_and_postgres() -> None:
    """image.digest / postgres.image.digest render <repo>@<digest> (CHT-92).

    The digest always wins whatever produced the tag; the repository stays
    dhi.io. Third-party digests are committed (CHT-93), so this exercises the
    override path an operator uses to pin a hand-picked patch level.
    """
    docs = helm_render(
        KC_CHART,
        sets=(f"image.digest=sha256:{1:064d}", f"postgres.image.digest=sha256:{2:064d}"),
    )
    ss = find(docs, "StatefulSet", "atlas-keycloak")
    assert container(ss, "keycloak")["image"] == "dhi.io/keycloak@sha256:" + "0" * 63 + "1"
    pg = find(docs, "StatefulSet", "atlas-keycloak-postgres")
    assert container(pg, "postgres")["image"] == "dhi.io/postgres@sha256:" + "0" * 63 + "2"


@pytest.mark.covers(rules=["CHT-75", "CHT-76"])
@pytest.mark.parametrize(
    "path",
    [
        WORKSPACE / "infra/keycloak/import/master.json",
        KC_CHART / "files/aurelius-atlas.json",
        WORKSPACE / "docker/keycloak/aurelius-atlas.json",
    ],
    ids=["dev", "chart", "stack"],
)
def test__every_realm_file_is_one_keycloak_imports(path: Any) -> None:  # noqa: ANN401 - a path
    """What Keycloak 26.7 refuses at import, and the realm with it: a description over its 255-character column,
    post-logout URIs joined other than by ``##``, a password policy it doesn't know.
    """  # noqa: D205 - one sentence
    realm = json.loads(path.read_text())
    long = []

    def walk(node: Any, where: str) -> None:  # noqa: ANN401 - JSON
        if isinstance(node, dict):
            for key, value in node.items():
                if key == "description" and isinstance(value, str) and len(value) > MAX_DESCRIPTION:
                    long.append((where, len(value)))
                walk(value, str(node.get("clientId") or node.get("name") or where))
        elif isinstance(node, list):
            for value in node:
                walk(value, where)

    walk(realm, "realm")
    assert long == []
    for client in realm["clients"]:
        uris = client.get("attributes", {}).get("post.logout.redirect.uris", "")
        assert "\n" not in uris, client["clientId"]
    if "passwordPolicy" in realm:
        names = {term.split("(")[0] for term in realm["passwordPolicy"].split(" and ")}
        assert names <= KEYCLOAK_PASSWORD_POLICIES


# --------------------------------------------------------------------------
# 10.16 — the Keycloak database backup (CHT-137..145, FND-002).


def _backup_pod(docs: list[dict[str, Any]]) -> dict[str, Any]:
    """The CronJob's pod template spec (the jobTemplate's template, CHT-137)."""
    return find(docs, "CronJob", "atlas-keycloak-db-backup")["spec"]["jobTemplate"]["spec"]["template"]["spec"]


def _backup_container(spec: dict[str, Any]) -> dict[str, Any]:
    """The CronJob pod's one container (there is exactly one, CHT-137)."""
    (c,) = spec["containers"]
    assert c["name"] == "pg-dump"
    return c


@pytest.mark.covers(rules=["CHT-137"])
def test__bundled_default_renders_the_backup_cronjob(kc_docs: list[dict[str, Any]]) -> None:
    """A bundled Keycloak gets one CronJob and its claim, on and off switchable (CHT-137).

    Default on (DD-937): the posture of the store snapshots — an installed
    release is protected without an operator remembering a value.
    """
    assert names(kc_docs, "CronJob") == {"atlas-keycloak-db-backup"}
    cronjob = find(kc_docs, "CronJob", "atlas-keycloak-db-backup")
    assert cronjob["spec"]["schedule"] == "0 3 * * *"
    assert cronjob["spec"]["concurrencyPolicy"] == "Forbid"
    assert find(kc_docs, "PersistentVolumeClaim", "atlas-keycloak-db-backup")

    off = helm_render(KC_CHART, sets=("backup.enabled=false",))
    assert not names(off, "CronJob")
    assert "atlas-keycloak-db-backup" not in names(off, "PersistentVolumeClaim")


@pytest.mark.covers(rules=["CHT-137"])
def test__external_flavor_renders_no_backup() -> None:
    """An external Keycloak database is a deployment's own backup job (CHT-137)."""
    docs = helm_render(
        KC_CHART,
        sets=(
            "database.flavor=external",
            "database.url=jdbc:postgresql://db.example:5432/keycloak?sslmode=verify-full&sslrootcert=/etc/aurelius-atlas/tls/ca.crt",
        ),
    )
    assert not names(docs, "CronJob")
    assert "atlas-keycloak-db-backup" not in names(docs, "PersistentVolumeClaim")


@pytest.mark.covers(rules=["CHT-138"])
def test__backup_runs_the_postgres_image_as_uid_70(kc_docs: list[dict[str, Any]]) -> None:
    """Same digest-pinned image as the bundled Postgres, uid 70, locked down (CHT-138).

    The dump client can never outrun the server's major version, and the
    image already carries sh, pg_dump, and busybox gzip/find.
    """
    c = _backup_container(_backup_pod(kc_docs))
    assert c["image"] == pinned_ref("dhi.io/postgres")
    psc = _backup_pod(kc_docs)["securityContext"]
    assert psc["runAsNonRoot"] is True
    assert psc["runAsUser"] == 70
    assert psc["runAsGroup"] == 70
    assert psc["fsGroup"] == 70  # the claim belongs to the database user
    assert psc["seccompProfile"] == {"type": "RuntimeDefault"}
    csc = c["securityContext"]
    assert csc["readOnlyRootFilesystem"] is True
    assert csc["allowPrivilegeEscalation"] is False
    assert csc["capabilities"]["drop"] == ["ALL"]


@pytest.mark.covers(rules=["CHT-139", "CHT-140"])
def test__backup_dials_the_database_over_tls_with_secret_creds(kc_docs: list[dict[str, Any]]) -> None:
    """verify-full against the issuer CA, the Service name as host, creds by secretKeyRef (CHT-139/140).

    The host is one of the database Certificate's SANs (the pair the JDBC URL
    uses); the password never passes through a value or a rendered string.
    """
    envs = env_map(_backup_container(_backup_pod(kc_docs)))
    assert env_value(envs, "PGHOST") == "atlas-keycloak-postgres"
    assert env_value(envs, "PGPORT") == "5432"
    assert env_value(envs, "PGDATABASE") == "keycloak"
    assert env_value(envs, "PGSSLMODE") == "verify-full"
    assert env_value(envs, "PGSSLROOTCERT") == "/etc/aurelius-atlas/tls/ca.crt"
    for key in ("user", "password"):
        assert envs[f"PG{key.upper()}"]["valueFrom"]["secretKeyRef"] == {
            "name": "atlas-keycloak-database",
            "key": key,
        }
    cert = find(kc_docs, "Certificate", "atlas-keycloak-postgres")
    assert "atlas-keycloak-postgres" in cert["spec"]["dnsNames"]
    volumes = {v["name"]: v for v in _backup_pod(kc_docs)["volumes"]}
    assert volumes["tls"]["secret"]["secretName"] == "atlas-keycloak-tls"


@pytest.mark.covers(rules=["CHT-141", "CHT-142"])
def test__backup_writes_timestamped_gzips_and_prunes_its_own(kc_docs: list[dict[str, Any]]) -> None:
    """pg_dump into a timestamped .sql.gz on the claim; find -mtime prunes (CHT-141/142)."""
    spec = _backup_pod(kc_docs)
    script = _backup_container(spec)["command"][2]
    assert "pg_dump" in script
    assert "date -u +%Y%m%dT%H%M%SZ" in script
    assert "gzip" in script
    assert "find /backups -name '*.sql.gz'" in script
    assert '-mtime +"7"' in script  # backup.retentionDays, the default (CHT-142)
    volumes = {v["name"]: v for v in spec["volumes"]}
    assert volumes["backups"]["persistentVolumeClaim"]["claimName"] == "atlas-keycloak-db-backup"
    claim = find(kc_docs, "PersistentVolumeClaim", "atlas-keycloak-db-backup")
    # Kept on uninstall, the store-snapshot claim's policy (CHT-141).
    assert claim["metadata"]["annotations"]["helm.sh/resource-policy"] == "keep"
    # Apart from the data volume: the database writes its own claim template.
    pg_sts = find(kc_docs, "StatefulSet", "atlas-keycloak-postgres")
    data_claims = {t["metadata"]["name"] for t in pg_sts["spec"].get("volumeClaimTemplates", [])}
    assert data_claims
    assert "atlas-keycloak-db-backup" not in data_claims


@pytest.mark.covers(rules=["CHT-141"])
def test__the_backup_claim_takes_its_storage_class() -> None:
    """backup.storageClass wins; empty follows global.storageClass; bare names none (CHT-141, DD-939).

    The live test on atlas-dev showed a cold dump volume inheriting the
    database's hot SSD class could not provision once that quota filled.
    """
    override = helm_render(KC_CHART, sets=("global.storageClass=standard-rwo", "backup.storageClass=cold-hdd"))
    spec = find(override, "PersistentVolumeClaim", "atlas-keycloak-db-backup")["spec"]
    assert spec["storageClassName"] == "cold-hdd"

    fallback = helm_render(KC_CHART, sets=("global.storageClass=standard-rwo",))
    spec = find(fallback, "PersistentVolumeClaim", "atlas-keycloak-db-backup")["spec"]
    assert spec["storageClassName"] == "standard-rwo"

    bare = find(helm_render(KC_CHART), "PersistentVolumeClaim", "atlas-keycloak-db-backup")["spec"]
    assert "storageClassName" not in bare  # both empty: the platform default


@pytest.mark.covers(rules=["CHT-142"])
def test__backup_retention_is_configurable() -> None:
    """backup.retentionDays reaches the prune command (CHT-142)."""
    docs = helm_render(KC_CHART, sets=("backup.retentionDays=14", "backup.schedule=30 4 * * *"))
    assert '-mtime +"14"' in _backup_container(_backup_pod(docs))["command"][2]
    assert find(docs, "CronJob", "atlas-keycloak-db-backup")["spec"]["schedule"] == "30 4 * * *"


@pytest.mark.covers(rules=["CHT-143"])
def test__postgres_admits_the_backup_pod(kc_docs: list[dict[str, Any]]) -> None:
    """5432 adds the backup pod beside Keycloak (CHT-143)."""
    peers = [
        e["podSelector"]["matchLabels"]
        for r in find(kc_docs, "NetworkPolicy", "atlas-keycloak-postgres-ingress")["spec"]["ingress"]
        for e in r["from"]
    ]
    assert peer_labels("atlas-keycloak-db-backup", component="database-backup") in peers
    # The backup pod's own labels match it (and no workload's selector grabs it).
    cronjob = find(kc_docs, "CronJob", "atlas-keycloak-db-backup")
    pod_labels = cronjob["spec"]["jobTemplate"]["spec"]["template"]["metadata"]["labels"]
    expected = peer_labels("atlas-keycloak-db-backup", component="database-backup")
    assert all(pod_labels.get(k) == v for k, v in expected.items())
    for sts in [d for d in kc_docs if d["kind"] == "StatefulSet"]:
        sel = sts["spec"]["selector"]["matchLabels"]
        assert not all(pod_labels.get(k) == v for k, v in sel.items()), sts["metadata"]["name"]


@pytest.mark.covers(rules=["CHT-143"])
def test__backup_off_renders_no_extra_postgres_peer() -> None:
    """backup.enabled=false drops the peer too — the policy admits no absent pod (CHT-143)."""
    docs = helm_render(KC_CHART, sets=("backup.enabled=false",))
    assert policy_peers_by_port(docs, "atlas-keycloak-postgres-ingress") == {5432: {"atlas-keycloak"}}


@pytest.mark.covers(rules=["CHT-144"])
def test__backup_records_each_run_in_the_database(kc_docs: list[dict[str, Any]]) -> None:
    """The run puts its record table up, and writes a row only after a good dump (CHT-144).

    psql runs over the same PG* env pg_dump uses (CHT-139/140), and the table
    comes up before the dump so the puller's scrape finds the relation from the
    first install (DD-938).
    """
    script = _backup_container(_backup_pod(kc_docs))["command"][2]
    create = script.index("CREATE TABLE IF NOT EXISTS atlas_backup_run")
    insert = script.index("INSERT INTO atlas_backup_run VALUES (now())")
    dump = script.index("pg_dump > ")
    assert create < dump < insert  # the row lands only after a successful dump
    assert script.count("psql -q -c") == 2
    envs = env_map(_backup_container(_backup_pod(kc_docs)))
    assert env_value(envs, "PGSSLMODE") == "verify-full"  # the record shares the dump's trust (CHT-139)


@pytest.mark.covers(rules=["CHT-145"])
def test__the_puller_exports_the_backup_record_as_a_gauge() -> None:
    """The always-on puller ages the record into the gauge the overdue rule reads (CHT-145, DD-938).

    A CronJob that runs once a day cannot carry a continuously-read series, so
    the keycloak-infra pipeline — already TLS-dialing this database — exports
    max(ts) as the epoch seconds of the last run, the snapshot gauge's shape.
    """
    docs = helm_render(KC_CHART, sets=("global.domain=atlas.test", "telemetry.enabled=true"))
    config = yaml.safe_load(find(docs, "ConfigMap", "atlas-keycloak-metrics-puller")["data"]["config.yaml"])

    reader = config["receivers"]["sqlquery"]
    assert reader["driver"] == "postgres"
    assert reader["host"] == "atlas-keycloak-postgres"
    assert reader["database"] == "keycloak"
    # Credentials reuse the DB env the postgresql receiver reads; no new
    # secret, no password in the ConfigMap (R5, the CHT-140 posture).
    for key in ("username", "password"):
        assert reader[key] == f"${{env:KEYCLOAK_DATABASE_{key.upper()}}}"
    assert reader["additional_params"]["sslmode"] == "verify-full"
    assert reader["additional_params"]["sslrootcert"] == "/etc/aurelius-atlas/tls/ca.crt"
    assert config["service"]["pipelines"]["metrics"]["receivers"] == ["postgresql", "sqlquery"]

    (query,) = reader["queries"]
    # Empty table → no row → no series → the rule reads no data, not stale.
    assert "having max(ts) is not null" in query["sql"]
    (metric,) = query["metrics"]
    # Dotted name + unit s render as the _seconds gauge (the exporter appends
    # the unit), the exact pattern of aurelius_atlas_snapshot_last_success.
    assert metric["metric_name"] == "aurelius_atlas.keycloak.backup.last.success"
    assert metric["unit"] == "s"
    assert metric["data_type"] == "gauge"


@pytest.mark.covers(rules=["CHT-145"])
def test__backup_off_renders_no_gauge_reader() -> None:
    """Backups off removes the reader too, so a stale leftover row cannot fire (CHT-145)."""
    docs = helm_render(KC_CHART, sets=("global.domain=atlas.test", "telemetry.enabled=true", "backup.enabled=false"))
    config = yaml.safe_load(find(docs, "ConfigMap", "atlas-keycloak-metrics-puller")["data"]["config.yaml"])
    assert "sqlquery" not in config["receivers"]
    assert config["service"]["pipelines"]["metrics"]["receivers"] == ["postgresql"]


@pytest.mark.covers(rules=["CHT-145"])
def test__an_overdue_backup_raises_an_alert() -> None:
    """The rule reads the puller's gauge: two missed daily runs fire; no data, backup off, is OK (CHT-145).

    The snapshot rule's shape (the test__snapshots.py sibling), at daily scale:
    172800 is two days, the schedule's two missed runs.
    """
    rules = yaml.safe_load((WORKSPACE / "infra/observability/config/grafana/alerting/rules.yaml").read_text())
    [rule] = [rule for rule in rules["groups"][0]["rules"] if rule["uid"] == "aurelius-atlas-keycloak-backup-overdue"]
    expression, threshold = rule["data"][0]["model"]["expr"], rule["data"][1]["model"]["conditions"][0]

    assert 'aurelius_atlas_keycloak_backup_last_success_seconds{exported_job="keycloak-infra"}' in expression
    assert expression.startswith("time() - max(")
    assert threshold["evaluator"] == {"type": "gt", "params": [172800]}
    assert (rule["noDataState"], rule["execErrState"], rule["for"]) == ("OK", "Alerting", "15m")
    assert rule["labels"] == {"severity": "critical", "team": "maintainers"}


# 10.17 — the Keycloak database restore (CHT-146..148, FND-002).


def _restore_pod(docs: list[dict[str, Any]]) -> dict[str, Any]:
    """The restore Job's pod template spec (CHT-146)."""
    return find(docs, "Job", "atlas-keycloak-db-restore")["spec"]["template"]["spec"]


def _restore_container(spec: dict[str, Any]) -> dict[str, Any]:
    """The restore pod's one container (there is exactly one, CHT-147)."""
    (c,) = spec["containers"]
    assert c["name"] == "pg-restore"
    return c


def _restore_render(sets: tuple[str, ...] = ()) -> list[dict[str, Any]]:
    """A render that asks for a restore, scaled as the gate requires (CHT-146)."""
    return helm_render(KC_CHART, sets=("replicas=0", "restore.enabled=true", *sets))


@pytest.mark.covers(rules=["CHT-146"])
def test__restore_on_renders_one_job_and_off_or_external_renders_none(kc_docs: list[dict[str, Any]]) -> None:
    """The Job appears only for a bundled database asked to restore, off by default (CHT-146)."""
    assert "atlas-keycloak-db-restore" not in names(kc_docs, "Job")  # default off (DD-941)
    docs = _restore_render()
    assert names(docs, "Job") == {"atlas-keycloak-db-restore"}
    off = helm_render(KC_CHART, sets=("replicas=0",))
    assert not names(off, "Job")
    external = helm_render(
        KC_CHART,
        sets=(
            "replicas=0",
            "restore.enabled=true",
            "database.flavor=external",
            "database.url=jdbc:postgresql://db.example:5432/keycloak?sslmode=verify-full&sslrootcert=/etc/aurelius-atlas/tls/ca.crt",
        ),
    )
    assert not names(external, "Job")


@pytest.mark.covers(rules=["CHT-146"])
def test__restore_with_running_keycloak_fails_the_render() -> None:
    """A boot against the empty database writes its own schema first, so the gate is a fail (CHT-146, DD-941).

    The server chart's snapshot-restore rule (SNP-07), applied here: a release
    with both on would answer with a failed Job and no explanation.
    """
    stderr = helm_render_fails(KC_CHART, sets=("restore.enabled=true",))  # replicas defaults to 1
    assert "replicas=0" in stderr


@pytest.mark.covers(rules=["CHT-147"])
def test__restore_replays_the_newest_dump_over_tls() -> None:
    """Same image as the database, a port wait, newest-dump pick, verify-full + secret creds (CHT-147)."""
    docs = _restore_render()
    spec = _restore_pod(docs)
    c = _restore_container(spec)
    assert c["image"] == pinned_ref("dhi.io/postgres")  # CHT-138's rule, one client
    script = c["command"][2]
    assert "pg_isready" in script.split("zcat")[0]  # the database first, always
    assert "ls -1 /backups/keycloak-*.sql.gz" in script  # the newest dump (CHT-147)
    assert "tail -n 1" in script
    assert "zcat" in script
    assert "psql" in script
    assert "ON_ERROR_STOP=1" in script  # a half-replayed database is a failed Job, not a booted one
    assert "kc.sh" not in json.dumps(spec)  # starts no Keycloak (CHT-147)
    envs = env_map(c)
    assert env_value(envs, "PGHOST") == "atlas-keycloak-postgres"
    assert env_value(envs, "PGSSLMODE") == "verify-full"
    assert env_value(envs, "PGSSLROOTCERT") == "/etc/aurelius-atlas/tls/ca.crt"
    for key in ("user", "password"):
        assert envs[f"PG{key.upper()}"]["valueFrom"]["secretKeyRef"] == {
            "name": "atlas-keycloak-database",
            "key": key,
        }
    volumes = {v["name"]: v for v in spec["volumes"]}
    assert volumes["backups"]["persistentVolumeClaim"]["claimName"] == "atlas-keycloak-db-backup"
    assert volumes["tls"]["secret"]["secretName"] == "atlas-keycloak-tls"
    (mount,) = [m for m in c["volumeMounts"] if m["name"] == "backups"]
    assert mount["readOnly"] is True  # the replay reads the dumps, writes only the database


@pytest.mark.covers(rules=["CHT-147"])
def test__restore_can_name_its_dump() -> None:
    """restore.dump picks that file instead of the newest (CHT-147)."""
    script = _restore_container(_restore_pod(_restore_render(("restore.dump=keycloak-20261128T030000Z.sql.gz",))))[
        "command"
    ][2]
    assert 'dump="/backups/keycloak-20261128T030000Z.sql.gz"' in script
    assert "tail -n 1" not in script


@pytest.mark.covers(rules=["CHT-148"])
def test__postgres_admits_the_restore_pod() -> None:
    """5432 adds the restore pod beside Keycloak and the backup (CHT-148)."""
    docs = _restore_render()
    peers = [
        e["podSelector"]["matchLabels"]
        for r in find(docs, "NetworkPolicy", "atlas-keycloak-postgres-ingress")["spec"]["ingress"]
        for e in r["from"]
    ]
    assert peer_labels("atlas-keycloak-db-restore", component="database-restore") in peers
    pod_labels = find(docs, "Job", "atlas-keycloak-db-restore")["spec"]["template"]["metadata"]["labels"]
    expected = peer_labels("atlas-keycloak-db-restore", component="database-restore")
    assert all(pod_labels.get(k) == v for k, v in expected.items())


@pytest.mark.covers(rules=["CHT-148"])
def test__restore_off_renders_no_extra_postgres_peer(kc_docs: list[dict[str, Any]]) -> None:
    """The default render admits no restore pod that does not exist (CHT-148)."""
    assert policy_peers_by_port(kc_docs, "atlas-keycloak-postgres-ingress") == {
        5432: {"atlas-keycloak", "atlas-keycloak-db-backup"}
    }


# ─── 10.18: the Aurelius theme (CHT-149..151) ──────────────────────────────

THEME_SOURCE = WORKSPACE / "infra/keycloak/themes/aurelius"
"""The theme the standalone stack mounts (SKT-01): the one authored source."""

THEME_COPY = KC_CHART / "files/themes/aurelius"
"""The chart's byte copy of it (DD-962): Helm reads files only inside the chart."""

THEME_REALM_KEYS = ("accountTheme", "defaultLocale", "internationalizationEnabled", "loginTheme", "supportedLocales")
"""The realm settings that switch the theme and the languages on (CHT-150)."""


def _theme_files(root: Path) -> dict[str, bytes]:
    """Every file under a theme folder, by its path in the theme."""
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def _theme_file(docs: list[dict[str, Any]], path: str) -> bytes:
    """A theme file's bytes as the ConfigMap renders it, text or image."""
    cm = find(docs, "ConfigMap", "atlas-keycloak-theme")
    key = path.replace("/", ".")
    if key in cm.get("binaryData", {}):
        return base64.b64decode(cm["binaryData"][key])
    return cm["data"][key].encode()


@pytest.mark.covers(rules=["CHT-149"])
def test__theme_copy_equals_the_standalone_theme() -> None:
    """The chart's copy is the standalone theme byte for byte (the DD-962 drift guard)."""
    source = _theme_files(THEME_SOURCE)
    assert source, "the standalone theme is missing"
    assert _theme_files(THEME_COPY) == source


@pytest.mark.covers(rules=["CHT-149"])
def test__theme_configmap_carries_every_file(kc_docs: list[dict[str, Any]]) -> None:
    """Each copy file renders with its bytes: images as binaryData, text as data.

    The account properties carry CHT-151's one rewritten line, which its own test checks.
    """
    cm = find(kc_docs, "ConfigMap", "atlas-keycloak-theme")
    copy = _theme_files(THEME_COPY)
    assert set(cm["data"]) | set(cm["binaryData"]) == {p.replace("/", ".") for p in copy}
    assert set(cm["binaryData"]) == {p.replace("/", ".") for p in copy if p.endswith((".png", ".ico"))}
    for path, content in copy.items():
        if path != "account/theme.properties":
            assert _theme_file(kc_docs, path) == content, path


@pytest.mark.covers(rules=["CHT-149"])
def test__theme_mounts_read_only_at_its_paths(kc_docs: list[dict[str, Any]]) -> None:
    """Keycloak finds the theme at themes/aurelius, each key back at its path; a change rolls the pod."""
    ss = find(kc_docs, "StatefulSet", "atlas-keycloak")
    mount = next(vm for vm in container(ss, "keycloak")["volumeMounts"] if vm["name"] == "theme")
    assert mount == {"name": "theme", "mountPath": "/opt/keycloak/themes/aurelius", "readOnly": True}
    volume = next(v for v in pod_spec(ss)["volumes"] if v["name"] == "theme")
    assert volume["configMap"]["name"] == "atlas-keycloak-theme"
    items = {i["key"]: i["path"] for i in volume["configMap"]["items"]}
    assert items == {p.replace("/", "."): p for p in _theme_files(THEME_COPY)}
    assert len(ss["spec"]["template"]["metadata"]["annotations"]["checksum/theme"]) == 64


@pytest.mark.covers(rules=["CHT-150"])
def test__realm_names_the_theme_and_languages() -> None:
    """The production realm holds the standalone realm's five theme settings; master holds none."""
    prod = json.loads((KC_CHART / "files/aurelius-atlas.json").read_text())
    standalone = json.loads((WORKSPACE / "docker/keycloak/aurelius-atlas.json").read_text())
    assert {k: prod[k] for k in THEME_REALM_KEYS} == {k: standalone[k] for k in THEME_REALM_KEYS}
    assert prod["loginTheme"] == prod["accountTheme"] == "aurelius"
    assert prod["supportedLocales"] == ["en", "nl"]
    master = json.loads((KC_CHART / "files/master.json").read_text())
    assert "loginTheme" not in master
    assert "accountTheme" not in master


@pytest.mark.covers(rules=["CHT-150"])
def test__realm_render_carries_the_theme(kc_docs: list[dict[str, Any]]) -> None:
    """The rendered realm the import reads names the theme too."""
    realm = json.loads(find(kc_docs, "ConfigMap", "atlas-keycloak-realm")["data"]["aurelius-atlas.json"])
    assert realm["loginTheme"] == realm["accountTheme"] == "aurelius"
    assert realm["internationalizationEnabled"] is True


@pytest.mark.covers(rules=["CHT-151"])
def test__account_logo_leads_to_the_app_host() -> None:
    """The account logo leads to the webapp; its logoUrl line is the only one that differs from the copy."""

    def account(sets: tuple[str, ...]) -> list[str]:
        return _theme_file(helm_render(KC_CHART, sets=sets), "account/theme.properties").decode().splitlines()

    copy = (THEME_COPY / "account/theme.properties").read_text().splitlines()
    assert "logoUrl=/" in copy
    rendered = account(("global.domain=atlas.example",))
    assert "logoUrl=https://atlas.example/" in rendered
    assert [a for a, b in zip(copy, rendered, strict=True) if a != b] == ["logoUrl=/"]
    assert "logoUrl=https://app.example.net/" in account(
        ("global.domain=atlas.example", "global.hosts.app.host=app.example.net")
    )


@pytest.mark.covers(rules=["CHT-151"])
def test__login_part_is_not_rewritten(kc_docs: list[dict[str, Any]]) -> None:
    """The login part has no logo link; its properties render as copied."""
    assert _theme_file(kc_docs, "login/theme.properties") == (THEME_COPY / "login/theme.properties").read_bytes()


# ─── 10.18: the account logo in the person's language (CHT-152, DD-965) ─────

UPSTREAM_ACCOUNT_TEMPLATE = WORKSPACE / "infra/keycloak/themes/upstream/keycloak.v3-account-index-26.7.4.ftl"
"""Keycloak's own account console template, the one the theme's copy overrides (DD-965)."""

LOGO_BY_LOCALE = '<#if locale?starts_with("nl")>nl-NL<#else>en-US</#if>/'
"""What the theme appends to the logo link: the webapp's folder of the console's language."""


@pytest.mark.covers(rules=["CHT-152"])
def test__account_template_changes_the_logo_link_alone() -> None:
    """The theme's index.ftl is Keycloak's own but for the logo link, which gains the language's folder."""
    ours = (THEME_SOURCE / "account/index.ftl").read_text().splitlines()
    upstream = UPSTREAM_ACCOUNT_TEMPLATE.read_text().splitlines()
    changed = [(a, b) for a, b in zip(upstream, ours, strict=True) if a != b]
    assert changed == [
        (
            '        "logoUrl": "${properties.logoUrl!""}",',
            f'        "logoUrl": "${{properties.logoUrl!""}}{LOGO_BY_LOCALE}",',
        )
    ]


@pytest.mark.covers(rules=["CHT-152"])
def test__account_template_reference_is_the_pinned_keycloak() -> None:
    """The reference template is the Keycloak the chart and the stacks run: bumping one names the other.

    A new Keycloak minor may change its index.ftl; refresh the reference from the image's
    org.keycloak.keycloak-account-ui jar and carry the one-line change over.
    """
    version = UPSTREAM_ACCOUNT_TEMPLATE.stem.rsplit("-", 1)[1]
    minor = ".".join(version.split(".")[:2])
    chart_tag = yaml.safe_load((KC_CHART / "values.yaml").read_text())["image"]["tag"]
    assert chart_tag.startswith(f"{minor}-")
    compose = (WORKSPACE / "infra/keycloak/docker-compose.yaml").read_text()
    assert f"image: dhi.io/keycloak:{minor}-" in compose


@pytest.mark.covers(rules=["CHT-152", "CHT-151"])
def test__rendered_account_logo_leads_to_the_language_folder() -> None:
    """On a cluster the link is the app host's address followed by the language's folder."""
    docs = helm_render(KC_CHART, sets=("global.domain=atlas.example",))
    template = _theme_file(docs, "account/index.ftl").decode()
    assert f'"logoUrl": "${{properties.logoUrl!""}}{LOGO_BY_LOCALE}",' in template
    properties = _theme_file(docs, "account/theme.properties").decode()
    assert "logoUrl=https://atlas.example/" in properties.splitlines()
