"""Chart-contract suite for the webapp chart (CHT-23/24/25/26, 10.3a; DD-270).

The shape the spec pins: a TLS listener on 8080 behind the Gateway (the
Gateway's BackendTLSPolicy dials it, DD-270) with HTTPS probes and a
chart-issued leaf; the nginx config shipped as a byte-copy chart asset
resolved at pod start by an init container (DD-262) — Helm never renders a
placeholder; the CHT-25 placeholders computed by the chart (nineteen, the
seventeen plus the 21.2 MCP pair — 7.22a's lineage pair and 7.24's
validate-entity pair among them, joined by the Secret-fed token);
/config.json rendered from values for the SPA's bootstrap fetch.
"""

import base64
import hashlib
import re
from typing import Any

import pytest
import yaml
from conftest import WEBAPP_CHART, container, env_map, env_value, find, helm_render, pod_spec

TEST_VALUES = (WEBAPP_CHART / "tests/values.test.yaml",)

# The nineteen placeholder names the template contract fixes (CHT-25; the
# listener leaf paths join DD-270's pair; HSTS_HEADER joined with CHT-99;
# the lineage-model pair with 7.22a's LDG-06, DD-384; the validate-entity
# pair with 7.24's EDT-22, DD-445; the MCP pair with 21.2's MCP-19, DD-894).
PLACEHOLDERS = [
    "AURELIUS_ATLAS_WEBAPP_API_UPSTREAM",
    "AURELIUS_ATLAS_WEBAPP_HSTS_HEADER",
    "AURELIUS_ATLAS_WEBAPP_API_UPSTREAM_NAME",
    "AURELIUS_ATLAS_WEBAPP_DNS_RESOLVER",
    "AURELIUS_ATLAS_WEBAPP_KEYCLOAK_ORIGINS",
    "AURELIUS_ATLAS_WEBAPP_LINEAGE_MODEL_UPSTREAM",
    "AURELIUS_ATLAS_WEBAPP_LINEAGE_MODEL_UPSTREAM_NAME",
    "AURELIUS_ATLAS_WEBAPP_VALIDATE_ENTITY_UPSTREAM",
    "AURELIUS_ATLAS_WEBAPP_VALIDATE_ENTITY_UPSTREAM_NAME",
    "AURELIUS_ATLAS_WEBAPP_MCP_UPSTREAM",
    "AURELIUS_ATLAS_WEBAPP_MCP_UPSTREAM_NAME",
    "AURELIUS_ATLAS_WEBAPP_OTEL_UPSTREAM",
    "AURELIUS_ATLAS_WEBAPP_OTEL_UPSTREAM_NAME",
    "AURELIUS_ATLAS_WEBAPP_OTLP_ENDPOINT",
    "AURELIUS_ATLAS_WEBAPP_REALIP_BLOCK",
    "AURELIUS_ATLAS_WEBAPP_TLS_CA_FILE",
    "AURELIUS_ATLAS_WEBAPP_TLS_CERT_FILE",
    "AURELIUS_ATLAS_WEBAPP_TLS_KEY_FILE",
    "AURELIUS_ATLAS_WEBAPP_OTEL_INGEST_TOKEN",
]


@pytest.mark.covers(rules=["CHT-23", "CHT-129"])
def test__tls_service_and_https_probes(webapp_docs: list[dict[str, Any]]) -> None:
    """8080 ClusterIP with a TLS listener (DD-270), HTTPS probes, chart leaf."""
    # The https port carries appProtocol: HTTPS (DD-646, CHT-129).
    service = find(webapp_docs, "Service", "atlas-webapp")
    assert service["spec"]["type"] == "ClusterIP"
    assert service["spec"]["ports"] == [
        {"name": "https", "port": 8080, "targetPort": 8080, "protocol": "TCP", "appProtocol": "HTTPS"}
    ]
    app = container(find(webapp_docs, "Deployment", "atlas-webapp"), "webapp")
    assert app["readinessProbe"]["httpGet"]["scheme"] == "HTTPS"
    assert app["readinessProbe"]["httpGet"]["path"] == "/config.json"
    assert app["livenessProbe"]["httpGet"]["scheme"] == "HTTPS"
    cert = find(webapp_docs, "Certificate", "atlas-webapp")
    assert cert["spec"]["secretName"] == "atlas-webapp-tls"
    # CHT-22's SAN rule: the names the BackendTLSPolicy dials (SNI = Service).
    assert cert["spec"]["dnsNames"] == [
        "atlas-webapp",
        "atlas-webapp.atlas",
        "atlas-webapp.atlas.svc",
        "atlas-webapp.atlas.svc.cluster.local",
    ]
    # The listener's leaf pair mounts whole; the trust root stays item-picked.
    volumes = {v["name"]: v for v in pod_spec(find(webapp_docs, "Deployment", "atlas-webapp"))["volumes"]}
    assert volumes["leaf"]["secret"]["secretName"] == "atlas-webapp-tls"
    assert "items" not in volumes["leaf"]["secret"]
    assert volumes["ca"]["secret"]["items"] == [{"key": "ca.crt", "path": "ca.crt"}]


@pytest.mark.covers(rules=["CHT-23"])
def test__bring_your_own_leaf_renders_no_certificate() -> None:
    """tls.certSecretName brings the leaf: no Certificate, mounted as-is."""
    docs = helm_render(WEBAPP_CHART, value_files=TEST_VALUES, sets=("tls.certSecretName=my-leaf",))
    assert "Certificate" not in {d["kind"] for d in docs}
    volumes = {v["name"]: v for v in pod_spec(find(docs, "Deployment", "atlas-webapp"))["volumes"]}
    assert volumes["leaf"]["secret"]["secretName"] == "my-leaf"


@pytest.mark.covers(rules=["CHT-25"])
def test__trust_root_defaults_to_the_charts_own_certificate(webapp_docs: list[dict[str, Any]]) -> None:
    """The nginx trust root defaults to this chart's own Certificate Secret (DD-707).

    Its `ca.crt` cert-manager always writes, so the mount never dangles. A named
    trust root still wins.
    """
    volumes = {v["name"]: v for v in pod_spec(find(webapp_docs, "Deployment", "atlas-webapp"))["volumes"]}
    assert volumes["ca"]["secret"]["secretName"] == volumes["leaf"]["secret"]["secretName"] == "atlas-webapp-tls"

    # A named trust root wins over the own-certificate default, in both keys.
    for set_key, expected in (("tls.secretName", "my-ca"), ("global.trust.caSecretName", "other-ca")):
        docs = helm_render(WEBAPP_CHART, value_files=TEST_VALUES, sets=(f"{set_key}={expected}",))
        vols = {v["name"]: v for v in pod_spec(find(docs, "Deployment", "atlas-webapp"))["volumes"]}
        assert vols["ca"]["secret"]["secretName"] == expected


@pytest.mark.covers(rules=["CHT-23"])
def test__nginx_uid_with_writable_emptydirs(webapp_docs: list[dict[str, Any]]) -> None:
    """Read-only rootfs; the nginx pid/temp/log paths ride emptyDirs + fsGroup."""
    spec = pod_spec(find(webapp_docs, "Deployment", "atlas-webapp"))
    psc = spec["securityContext"]
    assert psc["runAsUser"] == 65532
    assert psc["runAsNonRoot"] is True
    assert psc["fsGroup"] == 65532
    # The resolve-nginx-config init carries its own bounded resources
    # (KSV-0011/0015/0016/0018, DD-282 follow-up).
    (init,) = spec["initContainers"]
    assert init["resources"]["limits"]["memory"] == "64Mi"
    assert (
        container(find(webapp_docs, "Deployment", "atlas-webapp"), "webapp")["securityContext"][
            "readOnlyRootFilesystem"
        ]
        is True
    )
    empty_dirs = {v["name"] for v in spec["volumes"] if "emptyDir" in v}
    mounts = {
        m["mountPath"]: m["name"]
        for m in container(find(webapp_docs, "Deployment", "atlas-webapp"), "webapp")["volumeMounts"]
    }
    for path in ("/run/nginx", "/var/lib/nginx/tmp", "/var/log/nginx"):
        assert path in mounts, path
        assert mounts[path] in empty_dirs, path


@pytest.mark.covers(rules=["CHT-24"])
def test__nginx_asset_is_a_byte_copy_of_the_app_template() -> None:
    """helm/files/nginx.conf.template == the app's own template (DD-256 pattern)."""
    chart_asset = (WEBAPP_CHART / "files/nginx.conf.template").read_bytes()
    app_template = (WEBAPP_CHART.parent / "nginx.conf.template").read_bytes()
    assert chart_asset == app_template, "the chart asset drifted from apps/aurelius-atlas-webapp/nginx.conf.template"


@pytest.mark.covers(rules=["CHT-24"])
def test__configmap_ships_the_raw_template(webapp_docs: list[dict[str, Any]]) -> None:
    """Helm never substitutes: the ConfigMap keeps every ${...} placeholder."""
    configmap = find(webapp_docs, "ConfigMap", "atlas-webapp-nginx")
    template = configmap["data"]["nginx.conf.template"]
    for name in PLACEHOLDERS:
        assert "${" + name + "}" in template, name


@pytest.mark.covers(rules=["CHT-130"])
def test__root_redirect_is_relative(webapp_docs: list[dict[str, Any]]) -> None:
    """`absolute_redirect off` keeps the root redirect relative (DD-647)."""
    # The container port must never reach Location: the Gateway's portmap
    # rewrite cannot undo it browser-side.
    template = find(webapp_docs, "ConfigMap", "atlas-webapp-nginx")["data"]["nginx.conf.template"]
    assert "absolute_redirect off;" in template
    assert template.index("absolute_redirect off;") < template.index("location = / {")


@pytest.mark.covers(rules=["CHT-24"])
def test__init_container_resolves_the_nineteen_placeholders(webapp_docs: list[dict[str, Any]]) -> None:
    """resolve-nginx-config: same image, sed per name, fail-loud guard."""
    init = _init(find(webapp_docs, "Deployment", "atlas-webapp"), "resolve-nginx-config")
    image_app = container(find(webapp_docs, "Deployment", "atlas-webapp"), "webapp")
    assert init["image"] == image_app["image"]
    script = " ".join(init["args"])
    assert init["command"] == ["/bin/sh", "-ec"]
    for name in PLACEHOLDERS:
        # Search side escaped so sed sees it literally; replacement side is
        # the shell expansion of the env var.
        assert f"s|\\${{{name}}}|${{{name}}}|g" in script, name
    assert "exit 1" in script  # the unresolved-placeholder guard
    # The init's env is exactly the nineteen names (CHT-25, DD-270, DD-384,
    # DD-445, DD-894).
    assert sorted(env_map(init)) == sorted(PLACEHOLDERS)


@pytest.mark.covers(rules=["CHT-25"])
def test__placeholder_values_are_chart_joins(webapp_docs: list[dict[str, Any]]) -> None:
    """Every placeholder derives from a peer name, the issuer, or a Secret."""
    init = _init(find(webapp_docs, "Deployment", "atlas-webapp"), "resolve-nginx-config")
    envs = env_map(init)
    assert env_value(envs, "AURELIUS_ATLAS_WEBAPP_API_UPSTREAM") == "https://atlas-server.atlas.svc.cluster.local:21000"
    assert env_value(envs, "AURELIUS_ATLAS_WEBAPP_API_UPSTREAM_NAME") == "atlas-server.atlas.svc.cluster.local"
    assert (
        env_value(envs, "AURELIUS_ATLAS_WEBAPP_OTEL_UPSTREAM")
        == "https://atlas-observability.atlas.svc.cluster.local:4318"
    )
    assert (
        env_value(envs, "AURELIUS_ATLAS_WEBAPP_LINEAGE_MODEL_UPSTREAM")
        == "https://atlas-lineage-model.atlas.svc.cluster.local:21002"
    )
    assert (
        env_value(envs, "AURELIUS_ATLAS_WEBAPP_LINEAGE_MODEL_UPSTREAM_NAME")
        == "atlas-lineage-model.atlas.svc.cluster.local"
    )
    assert (
        env_value(envs, "AURELIUS_ATLAS_WEBAPP_VALIDATE_ENTITY_UPSTREAM")
        == "https://atlas-validate-entity.atlas.svc.cluster.local:21003"
    )
    assert (
        env_value(envs, "AURELIUS_ATLAS_WEBAPP_VALIDATE_ENTITY_UPSTREAM_NAME")
        == "atlas-validate-entity.atlas.svc.cluster.local"
    )
    assert env_value(envs, "AURELIUS_ATLAS_WEBAPP_MCP_UPSTREAM") == "https://atlas-mcp.atlas.svc.cluster.local:21005"
    assert env_value(envs, "AURELIUS_ATLAS_WEBAPP_MCP_UPSTREAM_NAME") == "atlas-mcp.atlas.svc.cluster.local"
    assert (
        env_value(envs, "AURELIUS_ATLAS_WEBAPP_OTLP_ENDPOINT")
        == "https://atlas-observability.atlas.svc.cluster.local:4320"
    )
    assert env_value(envs, "AURELIUS_ATLAS_WEBAPP_KEYCLOAK_ORIGINS") == "https://auth.atlas.test"
    assert env_value(envs, "AURELIUS_ATLAS_WEBAPP_DNS_RESOLVER") == "10.96.0.10"
    assert env_value(envs, "AURELIUS_ATLAS_WEBAPP_TLS_CA_FILE") == "/etc/aurelius-atlas/tls/ca.crt"
    # The listener leaf paths (DD-270): the cert-manager Secret's key names,
    # mounted whole at tls.mountPath's sibling.
    assert env_value(envs, "AURELIUS_ATLAS_WEBAPP_TLS_CERT_FILE") == "/etc/aurelius-atlas/tls/leaf/tls.crt"
    assert env_value(envs, "AURELIUS_ATLAS_WEBAPP_TLS_KEY_FILE") == "/etc/aurelius-atlas/tls/leaf/tls.key"
    # The ingest bearer arrives from the Secret at pod start, never rendered.
    token = envs["AURELIUS_ATLAS_WEBAPP_OTEL_INGEST_TOKEN"]["valueFrom"]["secretKeyRef"]
    assert token == {"name": "atlas-collector-legacy", "key": "token"}


@pytest.mark.covers(rules=["CHT-25", "CHT-32"])
def test__realip_block_follows_the_values() -> None:
    """Empty by default (no hop trusted); a CIDR list becomes one line."""
    default = env_map(
        _init(
            find(helm_render(WEBAPP_CHART, value_files=TEST_VALUES), "Deployment", "atlas-webapp"),
            "resolve-nginx-config",
        )
    )
    assert env_value(default, "AURELIUS_ATLAS_WEBAPP_REALIP_BLOCK") == ""
    docs = helm_render(
        WEBAPP_CHART,
        value_files=TEST_VALUES,
        sets=("nginx.trustedProxyCIDRs={10.244.0.0/16,10.96.0.0/16}",),
    )
    init = _init(find(docs, "Deployment", "atlas-webapp"), "resolve-nginx-config")
    realip = env_value(env_map(init), "AURELIUS_ATLAS_WEBAPP_REALIP_BLOCK")
    assert "\n" not in realip  # sed-safe: one line
    expected = (
        "real_ip_header X-Forwarded-For; real_ip_recursive on; "
        "set_real_ip_from 10.244.0.0/16; set_real_ip_from 10.96.0.0/16;"
    )
    assert realip == expected


@pytest.mark.covers(rules=["CHT-26", "VER-01", "VER-04"])
def test__config_json_rendered_from_values(webapp_docs: list[dict[str, Any]]) -> None:
    """ApiBaseUrl / keycloak.url / otelExporterUrl, mounted at the SPA's path.

    Neither a version nor a copyright year rides it (7.34, DD-725/DD-726): the
    SPA reads the version from the server and prints the current year.
    """
    configmap = find(webapp_docs, "ConfigMap", "atlas-webapp-config")
    config = yaml.safe_load(configmap["data"]["config.json"])
    assert config["apiBaseUrl"] == "/api"
    assert config["keycloak"]["url"] == "https://auth.atlas.test"
    assert config["keycloak"]["realm"] == "aurelius-atlas"  # CHT-74: global.realm
    assert config["otelExporterUrl"] == "/otel/v1/traces"
    assert config["atlasClientId"] == "aurelius-atlas-server"  # EDT-09, DD-324
    assert config["lineageModelBaseUrl"] == "/lineage-model"  # 7.22a, LDG-07
    assert config["validateEntityBaseUrl"] == "/validate-entity"  # 7.24, EDT-22
    # The docs version folder defaults to the chart's appVersion, the tag the
    # release stamped (SHC-03, DD-886, DD-288). Read from Chart.yaml so a
    # release bump cannot break the pin.
    chart = yaml.safe_load((WEBAPP_CHART / "Chart.yaml").read_text())
    assert config["docsRef"] == chart["appVersion"]
    assert "appVersion" not in config  # VER-01, DD-725
    assert "appCopyright" not in config  # VER-04, DD-726
    mounts = {
        m["mountPath"]: m for m in container(find(webapp_docs, "Deployment", "atlas-webapp"), "webapp")["volumeMounts"]
    }
    mount = mounts["/usr/share/nginx/html/config.json"]
    assert mount["subPath"] == "config.json"
    assert mount["readOnly"] is True


def _init(deployment: dict[str, Any], name: str) -> dict[str, Any]:
    inits = [c for c in pod_spec(deployment)["initContainers"] if c["name"] == name]
    assert len(inits) == 1
    return inits[0]


@pytest.mark.covers(rules=["CHT-98"])
def test__resolved_config_volume_is_tmpfs(webapp_docs: list[dict[str, Any]]) -> None:
    """nginx-conf rides Memory, its secret-bearing content never on disk (CHT-98).

    The resolved config carries the legacy bearer in its otel_exporter block;
    the pid/temp/log emptyDirs beside it stay disk-backed — only this one
    holds a credential.
    """
    volumes = {v["name"]: v for v in pod_spec(find(webapp_docs, "Deployment", "atlas-webapp"))["volumes"]}
    assert volumes["nginx-conf"]["emptyDir"] == {"medium": "Memory"}
    for name in ("nginx-run", "nginx-lib", "nginx-log"):
        assert volumes[name]["emptyDir"] == {}, name


@pytest.mark.covers(rules=["CHT-99"])
def test__hsts_rides_the_listener_and_the_placeholder_gates_it() -> None:
    """HSTS renders through the placeholder; disabled substitutes nothing (CHT-99).

    Whole-directive placeholder like the realip block: the chart spells the
    add_header, the ConfigMap keeps only the hole, and the enable switch
    lands in the init's env — the compose/e2e shape is the empty side.
    """
    docs = helm_render(WEBAPP_CHART, value_files=TEST_VALUES)
    init = _init(find(docs, "Deployment", "atlas-webapp"), "resolve-nginx-config")
    hsts = env_value(env_map(init), "AURELIUS_ATLAS_WEBAPP_HSTS_HEADER")
    assert hsts == 'add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;'
    template = find(docs, "ConfigMap", "atlas-webapp-nginx")["data"]["nginx.conf.template"]
    assert "${AURELIUS_ATLAS_WEBAPP_HSTS_HEADER}" in template
    assert "Strict-Transport-Security" not in template  # substituted, not spelled
    off = helm_render(WEBAPP_CHART, value_files=TEST_VALUES, sets=("nginx.hsts.enabled=false",))
    off_init = _init(find(off, "Deployment", "atlas-webapp"), "resolve-nginx-config")
    assert env_value(env_map(off_init), "AURELIUS_ATLAS_WEBAPP_HSTS_HEADER") == ""


@pytest.mark.covers(rules=["LDG-06"])
def test__lineage_model_location_proxies_and_verifies(webapp_docs: list[dict[str, Any]]) -> None:
    """/lineage-model/ proxies to the aux API with the CA verified (7.22a, LDG-06).

    The third location beside /api/ and /otel/: the prefix is stripped (the
    aux API serves its route at its root), the upstream carries user bearer
    tokens so its certificate is verified with the name pinned (DD-142's
    posture), and it buckets like the browser legs it sits beside.
    """
    template = find(webapp_docs, "ConfigMap", "atlas-webapp-nginx")["data"]["nginx.conf.template"]
    body = template.split("location /lineage-model/ {")[1].split("\n    }")[0]
    assert "rewrite ^/lineage-model(/.*)$ $1 break;" in body
    assert "proxy_pass $lineage_model_upstream;" in body
    assert "proxy_ssl_verify on;" in body
    assert "proxy_ssl_name ${AURELIUS_ATLAS_WEBAPP_LINEAGE_MODEL_UPSTREAM_NAME};" in body
    assert "limit_req zone=atlas_lineage_model burst=100 nodelay;" in body
    assert "limit_req_zone $atlas_api_limit_addr zone=atlas_lineage_model:10m rate=600r/m;" in template


@pytest.mark.covers(rules=["EDT-22"])
def test__validate_entity_location_proxies_and_verifies(webapp_docs: list[dict[str, Any]]) -> None:
    """/validate-entity/ proxies to the aux API with the CA verified (7.24, EDT-22).

    The fourth location beside /api/, /otel/ and /lineage-model/: the prefix is
    stripped (the aux API serves its route at its root, DV-144), the upstream
    carries user bearer tokens so its certificate is verified with the name
    pinned (DD-142's posture), and it buckets like the browser legs beside it.
    """
    template = find(webapp_docs, "ConfigMap", "atlas-webapp-nginx")["data"]["nginx.conf.template"]
    body = template.split("location /validate-entity/ {")[1].split("\n    }")[0]
    assert "rewrite ^/validate-entity(/.*)$ $1 break;" in body
    assert "proxy_pass $validate_entity_upstream;" in body
    assert "proxy_ssl_verify on;" in body
    assert "proxy_ssl_name ${AURELIUS_ATLAS_WEBAPP_VALIDATE_ENTITY_UPSTREAM_NAME};" in body
    assert "limit_req zone=atlas_validate_entity burst=100 nodelay;" in body
    assert "limit_req_zone $atlas_api_limit_addr zone=atlas_validate_entity:10m rate=600r/m;" in template


@pytest.mark.covers(rules=["MCP-19", "MCP-40"])
def test__mcp_location_proxies_streams_and_verifies(webapp_docs: list[dict[str, Any]]) -> None:
    """/mcp proxies to the front door with the CA verified, buffering off (21.2, MCP-19, DD-894).

    The fifth location beside /api/, /otel/, /lineage-model/ and
    /validate-entity/ — the legacy /mcp path strips its prefix because the
    MCP app serves at its root, while the dedicated mcp.<domain> host reaches
    that root directly. An agent streams its session's responses as they land,
    so the leg buffers nothing and its read timeout outlives a long tool call;
    the CA verification is the DD-142 posture the bearer-carrying legs all share.
    """
    template = find(webapp_docs, "ConfigMap", "atlas-webapp-nginx")["data"]["nginx.conf.template"]
    body = template.split("location /mcp {")[1].split("\n    }")[0]
    assert "proxy_pass $mcp_upstream;" in body
    assert "rewrite ^/mcp(?:/(.*))?$ /$1 break;" in body
    assert "proxy_buffering off;" in body
    assert "proxy_read_timeout 3600s;" in body
    assert "proxy_http_version 1.1;" in body
    assert 'proxy_set_header Connection "";' in body
    assert "proxy_ssl_verify on;" in body
    assert "proxy_ssl_name ${AURELIUS_ATLAS_WEBAPP_MCP_UPSTREAM_NAME};" in body
    assert "limit_req zone=atlas_mcp burst=100 nodelay;" in body
    assert "limit_req_zone $atlas_api_limit_addr zone=atlas_mcp:10m rate=600r/m;" in template


@pytest.mark.covers(rules=["MCP-46"])
def test__mcp_metadata_location_reaches_the_apps_well_known_root(webapp_docs: list[dict[str, Any]]) -> None:
    """The RFC 9728 path form of https://<host>/mcp reaches the app's root form (21.7, MCP-46).

    An exact match, so no other /.well-known path changes; the upstream is the
    front door's, verified as /mcp's is (DD-894's reason), under the same
    limiter. nginx forwards the browser's Host, which selects the resource the
    app answers with (DD-1061).
    """
    template = find(webapp_docs, "ConfigMap", "atlas-webapp-nginx")["data"]["nginx.conf.template"]
    body = template.split("location = /.well-known/oauth-protected-resource/mcp {")[1].split("\n    }")[0]
    assert "set $mcp_upstream ${AURELIUS_ATLAS_WEBAPP_MCP_UPSTREAM};" in body
    assert "rewrite ^ /.well-known/oauth-protected-resource break;" in body
    assert "proxy_set_header Host $host;" in body
    assert "proxy_ssl_verify on;" in body
    assert "proxy_ssl_name ${AURELIUS_ATLAS_WEBAPP_MCP_UPSTREAM_NAME};" in body
    assert "limit_req zone=atlas_mcp burst=100 nodelay;" in body
    assert template.count("location = /.well-known/") == 4


@pytest.mark.covers(rules=["VE-12"])
def test__validate_entity_metadata_location_reaches_the_apps_well_known_root(
    webapp_docs: list[dict[str, Any]],
) -> None:
    """The validate-entity RFC 9728 path form reaches the app's root metadata route (VE-12).

    The exact location reuses /validate-entity/'s upstream, CA verification and
    limiter, and forwards the public Host for resource selection. The shipped
    app template, chart byte-copy, rendered ConfigMap, and e2e twin all carry it.
    """
    rendered = find(webapp_docs, "ConfigMap", "atlas-webapp-nginx")["data"]["nginx.conf.template"]
    app = WEBAPP_CHART.parent
    templates = [
        (app / "nginx.conf.template").read_text(),
        (app / "helm/files/nginx.conf.template").read_text(),
        rendered,
    ]
    for template in templates:
        body = template.split("location = /.well-known/oauth-protected-resource/validate-entity {")[1].split("\n    }")[
            0
        ]
        assert "set $validate_entity_upstream ${AURELIUS_ATLAS_WEBAPP_VALIDATE_ENTITY_UPSTREAM};" in body
        assert "rewrite ^ /.well-known/oauth-protected-resource break;" in body
        assert "proxy_pass $validate_entity_upstream;" in body
        assert "proxy_set_header Host $host;" in body
        assert "proxy_ssl_server_name on;" in body
        assert "proxy_ssl_verify on;" in body
        assert "proxy_ssl_trusted_certificate ${AURELIUS_ATLAS_WEBAPP_TLS_CA_FILE};" in body
        assert "proxy_ssl_name ${AURELIUS_ATLAS_WEBAPP_VALIDATE_ENTITY_UPSTREAM_NAME};" in body
        assert "limit_req zone=atlas_validate_entity burst=100 nodelay;" in body
        assert template.count("location = /.well-known/oauth-protected-resource/validate-entity {") == 1
        assert template.count("location = /.well-known/") == 4

    e2e = (app / "e2e/config/nginx.conf").read_text()
    body = e2e.split("location = /.well-known/oauth-protected-resource/validate-entity {")[1].split("\n    }")[0]
    assert "set $validate_entity_upstream aurelius-atlas-validate-entity;" in body
    assert "rewrite ^ /.well-known/oauth-protected-resource break;" in body
    assert "proxy_pass https://$validate_entity_upstream:21003;" in body
    assert "proxy_set_header Host $host;" in body
    assert "proxy_ssl_server_name on;" in body
    assert "proxy_ssl_verify on;" in body
    assert "proxy_ssl_trusted_certificate /certs/ca.pem;" in body
    assert "proxy_ssl_name aurelius-atlas-validate-entity;" in body
    assert "limit_req zone=atlas_validate_entity burst=100 nodelay;" in body
    assert e2e.count("location = /.well-known/oauth-protected-resource/validate-entity {") == 1


@pytest.mark.covers(rules=["LM-22"])
def test__lineage_model_metadata_location_reaches_the_apps_well_known_root(
    webapp_docs: list[dict[str, Any]],
) -> None:
    """The lineage-model RFC 9728 path form reaches the app's root metadata route (LM-22).

    The exact location reuses /lineage-model/'s upstream, CA verification and
    limiter, and forwards the public Host for resource selection. The shipped
    app template, chart byte-copy, rendered ConfigMap, and e2e twin all carry it.
    """
    rendered = find(webapp_docs, "ConfigMap", "atlas-webapp-nginx")["data"]["nginx.conf.template"]
    app = WEBAPP_CHART.parent
    templates = [
        (app / "nginx.conf.template").read_text(),
        (app / "helm/files/nginx.conf.template").read_text(),
        rendered,
    ]
    for template in templates:
        body = template.split("location = /.well-known/oauth-protected-resource/lineage-model {")[1].split("\n    }")[0]
        assert "set $lineage_model_upstream ${AURELIUS_ATLAS_WEBAPP_LINEAGE_MODEL_UPSTREAM};" in body
        assert "rewrite ^ /.well-known/oauth-protected-resource break;" in body
        assert "proxy_pass $lineage_model_upstream;" in body
        assert "proxy_set_header Host $host;" in body
        assert "proxy_ssl_server_name on;" in body
        assert "proxy_ssl_verify on;" in body
        assert "proxy_ssl_trusted_certificate ${AURELIUS_ATLAS_WEBAPP_TLS_CA_FILE};" in body
        assert "proxy_ssl_name ${AURELIUS_ATLAS_WEBAPP_LINEAGE_MODEL_UPSTREAM_NAME};" in body
        assert "limit_req zone=atlas_lineage_model burst=100 nodelay;" in body
        assert template.count("location = /.well-known/oauth-protected-resource/lineage-model {") == 1
        assert template.count("location = /.well-known/") == 4

    e2e = (app / "e2e/config/nginx.conf").read_text()
    body = e2e.split("location = /.well-known/oauth-protected-resource/lineage-model {")[1].split("\n    }")[0]
    assert "set $lineage_model_upstream aurelius-atlas-lineage-model;" in body
    assert "rewrite ^ /.well-known/oauth-protected-resource break;" in body
    assert "proxy_pass https://$lineage_model_upstream:21002;" in body
    assert "proxy_set_header Host $host;" in body
    assert "proxy_ssl_verify on;" in body
    assert "proxy_ssl_trusted_certificate /certs/ca.pem;" in body
    assert "proxy_ssl_name aurelius-atlas-lineage-model;" in body
    assert "limit_req zone=atlas_lineage_model burst=100 nodelay;" in body
    assert e2e.count("location = /.well-known/oauth-protected-resource/lineage-model {") == 1


@pytest.mark.covers(rules=["AUT-16"])
def test__rest_api_metadata_location_reaches_the_servers_well_known_root(
    webapp_docs: list[dict[str, Any]],
) -> None:
    """The RFC 9728 path form of https://<host>/api reaches the server's root form (AUT-16).

    The exact location reuses /api/'s upstream, CA verification and Host forwarding,
    and buckets with the API limit. The MCP and lineage-model metadata locations are
    the other exact /.well-known locations.
    """
    templates = [
        (WEBAPP_CHART.parent / "nginx.conf.template").read_text(),
        (WEBAPP_CHART / "files/nginx.conf.template").read_text(),
        find(webapp_docs, "ConfigMap", "atlas-webapp-nginx")["data"]["nginx.conf.template"],
    ]
    for template in templates:
        body = template.split("location = /.well-known/oauth-protected-resource/api {")[1].split("\n    }")[0]
        assert "set $api_upstream ${AURELIUS_ATLAS_WEBAPP_API_UPSTREAM};" in body
        assert "rewrite ^ /.well-known/oauth-protected-resource break;" in body
        assert "proxy_pass $api_upstream;" in body
        assert "proxy_set_header Host $host;" in body
        assert "proxy_ssl_server_name on;" in body
        assert "proxy_ssl_verify on;" in body
        assert "proxy_ssl_trusted_certificate ${AURELIUS_ATLAS_WEBAPP_TLS_CA_FILE};" in body
        assert "proxy_ssl_name ${AURELIUS_ATLAS_WEBAPP_API_UPSTREAM_NAME};" in body
        assert "limit_req zone=atlas_api burst=100 nodelay;" in body
        assert template.count("location = /.well-known/oauth-protected-resource/api {") == 1
        assert template.count("location = /.well-known/") == 4


@pytest.mark.covers(rules=["CHT-100"])
def test__otel_location_carries_its_own_limiter(webapp_docs: list[dict[str, Any]]) -> None:
    """The browser-leg zone beside /api/'s, in the shipped asset and its e2e twin (CHT-100)."""
    template = find(webapp_docs, "ConfigMap", "atlas-webapp-nginx")["data"]["nginx.conf.template"]
    assert "limit_req_zone $atlas_api_limit_addr zone=atlas_otel:10m rate=600r/m;" in template
    otel_body = template.split("location /otel/ {")[1].split("}")[0]
    assert "limit_req zone=atlas_otel burst=100 nodelay;" in otel_body
    e2e = (WEBAPP_CHART.parent / "e2e/config/nginx.conf").read_text()
    assert "limit_req_zone $binary_remote_addr zone=atlas_otel:10m rate=600r/m;" in e2e
    e2e_otel_body = e2e.split("location /otel/ {")[1].split("}")[0]
    assert "limit_req zone=atlas_otel burst=100 nodelay;" in e2e_otel_body


@pytest.mark.covers(rules=["CHT-92"])
def test__image_digest_override_replaces_the_tag() -> None:
    """image.digest renders <base>@<digest> at both joins (CHT-92).

    The app container and the resolve-nginx-config init share the one
    reference, so an operator-set digest lands on both. The field ships
    empty (CHT-94: own images ride the signed chart artifact), so this is
    the override path — repo renders stay tag-shaped.
    """
    docs = helm_render(WEBAPP_CHART, value_files=TEST_VALUES, sets=(f"image.digest=sha256:{6:064d}",))
    deployment = find(docs, "Deployment", "atlas-webapp")
    expected = "ghcr.io/aureliusenterprise/aurelius-atlas-webapp@sha256:" + "0" * 63 + "6"
    assert container(deployment, "webapp")["image"] == expected
    assert _init(deployment, "resolve-nginx-config")["image"] == expected


@pytest.mark.covers(rules=["CHT-112"])
def test__csp_pins_the_theme_script_hash() -> None:
    """Every nginx copy pins the inline theme script's current sha256 (7.23, DD-159).

    The CSP allows the one inline script in ``src/index.html`` by hash, and
    three files carry it (the app template, the chart's byte copy, the e2e
    config). A hash that no longer matches the script's bytes blocks the
    pre-render silently — the app boots, the theme flashes — so the pin is a
    contract with the HTML, not a constant. The recipe is the one documented
    beside the CSP header: sha256 over the script element's inner bytes.
    """
    html = (WEBAPP_CHART.parent / "src/index.html").read_text()
    (inner,) = re.findall(r"<script>(.*?)</script>", html, re.DOTALL)
    digest = "sha256-" + base64.b64encode(hashlib.sha256(inner.encode()).digest()).decode()

    app = WEBAPP_CHART.parent
    for name in ("nginx.conf.template", "helm/files/nginx.conf.template", "e2e/config/nginx.conf"):
        config = (app / name).read_text()
        assert f"'{digest}'" in config, f"{name} pins a stale theme-script hash"
