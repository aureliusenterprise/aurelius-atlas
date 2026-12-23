"""Chart-contract suite for the umbrella's trust + credentials (CHT-19, 10.2).

The two joins the umbrella owns: the issuer every Certificate references
(DD-286) and the generated credentials the stateful workloads consume
(DD-287/DD-254). The component charts' own shapes are asserted at their own
renders (``test__charts_elasticsearch``/``test__charts_keycloak``); here the
umbrella composes them with the issuer and secrets under the CI test values.
"""

import base64
import json
import re
from typing import Any

import pytest
import yaml
from conftest import (
    OTEL_CLIENT_IDS,
    PINNED,
    SCANNER_CLIENT_IDS,
    UMBRELLA_CHART,
    container,
    env_map,
    env_value,
    find,
    find_all,
    helm_render,
    helm_render_fails,
    names,
)

TEST_VALUES = (UMBRELLA_CHART / "tests/values.test.yaml",)


@pytest.mark.covers(rules=["MCP-41", "MCP-42"])
def test__umbrella_stock_resource_url_is_an_empty_required_placeholder() -> None:
    """The stock umbrella carrier requires resourceUrl with no production default (MCP-41/MCP-42).

    The empty value is an input placeholder, not a cross-domain fallback; the
    test values carry the approved non-production dedicated-root placeholder.
    """
    text = (UMBRELLA_CHART / "values.yaml").read_text()
    values = yaml.safe_load(text)
    assert values["atlas-mcp"]["resourceUrl"] == ""
    assert values["global"]["hosts"]["mcp"]["enabled"] is False
    assert "https://atlas.localhost/mcp" not in text
    assert "not a production default or" in text

    test_values = yaml.safe_load((UMBRELLA_CHART / "tests/values.test.yaml").read_text())
    assert test_values["atlas-mcp"]["resourceUrl"] == "https://mcp.atlas.test/"


@pytest.mark.covers(rules=["MCP-41", "MCP-42"])
def test__umbrella_mcp_resource_url_renders_the_exact_placeholder(umbrella_docs: list[dict[str, Any]]) -> None:
    """The umbrella passes its test carrier URL unchanged, independent of global.domain (MCP-41/MCP-42)."""
    envs = env_map(container(find(umbrella_docs, "Deployment", "atlas-mcp"), "mcp"))
    assert env_value(envs, "AURELIUS_ATLAS_MCP_RESOURCE_URL") == "https://mcp.atlas.test/"

    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("global.domain=other.example",),
    )
    envs = env_map(container(find(docs, "Deployment", "atlas-mcp"), "mcp"))
    assert env_value(envs, "AURELIUS_ATLAS_MCP_RESOURCE_URL") == "https://mcp.atlas.test/"


@pytest.mark.covers(rules=["MCP-41", "MCP-42"])
def test__umbrella_empty_resource_url_fails_the_render() -> None:
    """An empty umbrella carrier value fails the template render (MCP-41/MCP-42)."""
    error = helm_render_fails(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("atlas-mcp.resourceUrl=",),
    )
    assert "resourceUrl is required" in error


@pytest.mark.covers(rules=["MCP-41", "MCP-42"])
def test__umbrella_legacy_mcp_override_renders_with_host_disabled() -> None:
    """An explicit legacy /mcp URL renders verbatim while the dedicated host stays off (MCP-41/MCP-42)."""
    legacy = "https://app.atlas.test/mcp"
    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("global.hosts.mcp.enabled=false", f"atlas-mcp.resourceUrl={legacy}"),
    )
    envs = env_map(container(find(docs, "Deployment", "atlas-mcp"), "mcp"))
    assert env_value(envs, "AURELIUS_ATLAS_MCP_RESOURCE_URL") == legacy
    listeners = {lst["name"] for lst in find(docs, "Gateway", "atlas")["spec"]["listeners"]}
    assert "mcp" not in listeners


@pytest.mark.covers(rules=["CHT-19"])
def test__create_issuer_renders_the_ca_chain(umbrella_docs: list[dict[str, Any]]) -> None:
    """CreateIssuer renders bootstrap Issuer + CA Certificate + CA Issuer (DD-259).

    One CA for every leaf: the bare self-signed ClusterIssuer this replaced
    gave each Certificate its own private root, so no consumer could verify
    a peer. The chain is namespaced — a ClusterIssuer cannot read the CA
    Secret the chart writes into the app namespace. cert-manager itself is
    a cluster prerequisite, never installed here.
    """
    bootstrap = find(umbrella_docs, "Issuer", "aurelius-atlas-selfsigned-bootstrap")
    assert bootstrap["spec"] == {"selfSigned": {}}
    assert bootstrap["metadata"]["namespace"] == "atlas"
    root = find(umbrella_docs, "Certificate", "aurelius-atlas-selfsigned-ca")
    assert root["spec"]["isCA"] is True
    assert root["spec"]["secretName"] == "aurelius-atlas-selfsigned-ca"
    assert root["spec"]["issuerRef"]["name"] == "aurelius-atlas-selfsigned-bootstrap"
    assert root["spec"]["issuerRef"]["kind"] == "Issuer"
    ca = find(umbrella_docs, "Issuer", "aurelius-atlas-selfsigned")
    assert ca["spec"] == {"ca": {"secretName": "aurelius-atlas-selfsigned-ca"}}
    assert "ClusterIssuer" not in {d["kind"] for d in umbrella_docs}
    assert not (names(umbrella_docs, "Deployment") & {"cert-manager"})


@pytest.mark.covers(rules=["CHT-19"])
def test__bring_your_own_issuer_installs_the_external_ca() -> None:
    """CreateIssuer off renders no issuer chain; caBundle becomes the CA Secret."""
    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("global.trust.createIssuer=false", "global.trust.caBundle=-----FAKE-CA-PEM-----"),
    )
    assert not {"Issuer", "ClusterIssuer"} & {d["kind"] for d in docs}
    assert not {c["metadata"]["name"] for c in find_all(docs, "Certificate")} & {"aurelius-atlas-selfsigned-ca"}
    ca = find(docs, "Secret", "aurelius-atlas-selfsigned-ca")
    assert base64.b64decode(ca["data"]["ca.crt"]).decode() == "-----FAKE-CA-PEM-----"


@pytest.mark.covers(rules=["CHT-19"])
def test__certificates_reference_the_umbrella_issuer(umbrella_docs: list[dict[str, Any]]) -> None:
    """Every workload Certificate points at the umbrella's CA Issuer (DD-286/259)."""
    certs = find_all(umbrella_docs, "Certificate")
    assert {c["metadata"]["name"] for c in certs} == {
        "aurelius-atlas-selfsigned-ca",
        "atlas-elasticsearch",
        "atlas-keycloak",
        "atlas-keycloak-postgres",
        "atlas-server",
        "atlas-webapp",  # the listener leaf the BackendTLSPolicy validates (DD-270)
        "atlas-data2model",
        "atlas-lineage-model",
        "atlas-validate-entity",
        "atlas-mcp",  # the agent front door's leaf (21.2, MCP-20, DD-895)
        "atlas-observability",  # the collector's cluster-names-only leaf (CHT-36)
        "atlas-observability-loki",  # the mesh leaves (CHT-134, DD-655)
        "atlas-observability-tempo",
        "atlas-observability-prometheus",
        "atlas-edge-tls",  # the browser-facing edge leaf (CHT-29)
    }
    for cert in certs:
        if cert["metadata"]["name"] == "aurelius-atlas-selfsigned-ca":
            continue  # the root signs against the bootstrap, by chain design
        assert cert["spec"]["issuerRef"]["name"] == "aurelius-atlas-selfsigned"
        assert cert["spec"]["issuerRef"]["kind"] == "Issuer"


@pytest.mark.covers(rules=["CHT-19", "CHT-80", "CHT-88"])
def test__generated_secrets_with_expected_keys(umbrella_docs: list[dict[str, Any]]) -> None:
    """The secrets 10.2's workloads consume, with the keys they read.

    The demo-user Secret is the master realm's (CHT-80): the stock render —
    the hardened aurelius-atlas realm — generates no demo passwords.
    CHT-88 (DD-277): the otel-clients Secret is realm-shaped — one key per
    client id on the prod realm, each independently generated; master keeps
    the single shared OTEL_INGEST_CLIENT_SECRET key.
    """
    secrets = {s["metadata"]["name"]: s for s in find_all(umbrella_docs, "Secret")}
    expected = {
        "atlas-elasticsearch": {"elastic-password"},
        "atlas-keycloak-admin": {"user", "password"},
        "atlas-keycloak-database": {"user", "password"},
        "atlas-otel-clients": set(OTEL_CLIENT_IDS),  # CHT-88: realm-shaped keys
        "atlas-grafana-oauth": {"client-secret"},  # CHT-83: feeds the realm import and Grafana
        "atlas-server-client": {"client-secret"},  # CHT-109: the realm import and the server's auth join
        # CHT-113 (12.7): the app's rules leg joins it; the master import too.
        "atlas-validate-entity-client": {"client-secret"},
        "atlas-admin-client": {"client-secret"},  # DD-666: the realm import's admin client
    }
    assert "atlas-keycloak-users" not in secrets
    assert expected.keys() <= secrets.keys()
    # CHT-119 (12.3, DD-509): no scanner credential among them — the
    # deployment registers its scanner clients and places its own Secret;
    # the umbrella generates none.
    assert not [name for name in secrets if name.endswith("-scanner-clients")]
    assert not [key for s in secrets.values() for key in s["data"] if key in SCANNER_CLIENT_IDS]
    for name, keys in expected.items():
        assert set(secrets[name]["data"]) == keys, name
    # Generated credentials are 32 random chars (b64 >= 44); the usernames are
    # short values by design, so only the secret-bearing keys are length-checked.
    for name in ("atlas-elasticsearch", "atlas-otel-clients", "atlas-server-client", "atlas-validate-entity-client"):
        assert all(len(v) >= 44 for v in secrets[name]["data"].values()), name
    for name in ("atlas-keycloak-admin", "atlas-keycloak-database"):
        assert len(secrets[name]["data"]["password"]) >= 44, name
    # The per-client values are independently random (DD-277's rotation rule):
    # no two keys may share a generated value.
    values = list(secrets["atlas-otel-clients"]["data"].values())
    assert len(set(values)) == len(values)

    master_docs = helm_render(
        UMBRELLA_CHART,
        value_files=(UMBRELLA_CHART / "tests/values.test.yaml",),
        sets=("atlas-keycloak.realm.name=master",),
    )
    master_secrets = {s["metadata"]["name"]: s for s in find_all(master_docs, "Secret")}
    users = master_secrets["atlas-keycloak-users"]
    assert set(users["data"]) == {"writer-password", "reader-password"}
    assert all(len(v) >= 44 for v in users["data"].values())
    # master's asset shares one placeholder: the Secret keeps the one key.
    assert set(master_secrets["atlas-otel-clients"]["data"]) == {"OTEL_INGEST_CLIENT_SECRET"}
    # The master realm has no grafana client (CHT-81); the stock render's
    # grafana-oauth rides the observability chart, so master keeps it (its
    # Grafana still logs in) — a master-only install with obs off is the
    # case with no consumer (test__grafana_oauth_secret_gates_on_consumers).
    assert "atlas-grafana-oauth" in master_secrets
    # CHT-109/110: master's asset carries the server client too (since
    # 6.1a/DD-250), so its credential rides both realms.
    assert set(master_secrets["atlas-server-client"]["data"]) == {"client-secret"}
    # CHT-113: the validate-entity credential rides both realms too — master
    # for its import placeholder, the prod realm for the app's Deployment join.
    assert set(master_secrets["atlas-validate-entity-client"]["data"]) == {"client-secret"}


@pytest.mark.covers(rules=["CHT-88"])
def test__otel_client_secret_keys_match_the_asset_roster(umbrella_docs: list[dict[str, Any]]) -> None:
    """The roster-drift guard (CHT-88): Secret keys == asset placeholders == KC envs.

    The Secret, the imported asset's placeholders (CHT-87), and the
    StatefulSet's import envs (CHT-89) are three copies of one roster; an
    added or renamed otel client that misses one of them fails this test.
    """
    secret = find(umbrella_docs, "Secret", "atlas-otel-clients")
    assert set(secret["data"]) == set(OTEL_CLIENT_IDS)

    asset = json.loads(find(umbrella_docs, "ConfigMap", "atlas-keycloak-realm")["data"]["aurelius-atlas.json"])
    asset_ids = {c["clientId"] for c in asset["clients"] if c["clientId"].startswith("otel-")}
    assert asset_ids == set(OTEL_CLIENT_IDS)

    ss = find(umbrella_docs, "StatefulSet", "atlas-keycloak")
    envs = env_map(container(ss, "keycloak"))
    joined = set()
    for name, env in envs.items():
        ref = env.get("valueFrom", {}).get("secretKeyRef")
        if name.endswith("_CLIENT_SECRET") and ref and ref["name"] == "atlas-otel-clients":
            joined.add(ref["key"])
    assert joined == set(OTEL_CLIENT_IDS)


@pytest.mark.covers(rules=["CHT-88"])
def test__per_client_values_override_leaves_the_others_generated() -> None:
    """Supplying one client's secret changes only that key (CHT-88, DD-277).

    The rotation story: rotate one leaked producer credential without
    disturbing the other six.
    """
    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("secrets.otelClients.clients.otel-postgres=supplied-pg",),
    )
    secret = find(docs, "Secret", "atlas-otel-clients")
    assert set(secret["data"]) == set(OTEL_CLIENT_IDS)
    assert secret["data"]["otel-postgres"] == "c3VwcGxpZWQtcGc="  # b64("supplied-pg")
    others = {k: v for k, v in secret["data"].items() if k != "otel-postgres"}
    assert all(len(v) >= 44 for v in others.values())


@pytest.mark.covers(rules=["CHT-83"])
def test__grafana_oauth_secret_gates_on_consumers() -> None:
    """<release>-grafana-oauth generates for either consumer (CHT-83, DD-275).

    The observability chart's Grafana joins it; a non-master keycloak install
    feeds the realm import. With both consumers gone (obs disabled, keycloak
    on master), nothing generates — CHT-80's unused-credential rule.
    """
    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("atlas-observability.enabled=false",),
    )
    # Keycloak still imports the prod realm: the import placeholder needs it.
    assert "atlas-grafana-oauth" in names(docs, "Secret")

    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("atlas-observability.enabled=false", "atlas-keycloak.realm.name=master"),
    )
    assert "atlas-grafana-oauth" not in names(docs, "Secret")

    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("secrets.grafanaOauth.clientSecret=supplied-oauth",),
    )
    secret = find(docs, "Secret", "atlas-grafana-oauth")
    assert secret["data"]["client-secret"] == "c3VwcGxpZWQtb2F1dGg="  # b64("supplied-oauth")


@pytest.mark.covers(rules=["CHT-109"])
def test__server_client_secret_gates_on_both_consumers() -> None:
    """<release>-server-client generates for either consumer (CHT-109, 10.12).

    The Keycloak import placeholder rides both shipped realm assets (not
    realm-gated, unlike grafana's), and the server chart joins the same
    Secret for AUTH_CLIENT_SECRET. Either consumer alone keeps it; with both
    disabled nothing generates. A supplied value wins verbatim.
    """
    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("atlas-server.enabled=false",),
    )
    assert "atlas-server-client" in names(docs, "Secret")  # keycloak's import alone

    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("atlas-keycloak.enabled=false",),
    )
    assert "atlas-server-client" in names(docs, "Secret")  # the server's join alone

    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("atlas-keycloak.enabled=false", "atlas-server.enabled=false"),
    )
    assert "atlas-server-client" not in names(docs, "Secret")

    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("secrets.serverClient.clientSecret=supplied-srv",),
    )
    secret = find(docs, "Secret", "atlas-server-client")
    assert secret["data"]["client-secret"] == "c3VwcGxpZWQtc3J2"  # b64("supplied-srv")


@pytest.mark.covers(rules=["CHT-19"])
def test__admin_client_secret_gates_on_both_consumers() -> None:
    """<release>-admin-client generates for either consumer (DD-666).

    The Keycloak import placeholder rides both shipped realm assets, and the
    operator reads the same Secret as the client credential — either consumer
    alone keeps it, both disabled stops it, a supplied value wins verbatim.
    """
    for off in ("atlas-server.enabled=false", "atlas-keycloak.enabled=false"):
        docs = helm_render(UMBRELLA_CHART, value_files=TEST_VALUES, sets=(off,))
        assert "atlas-admin-client" in names(docs, "Secret"), off

    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("atlas-keycloak.enabled=false", "atlas-server.enabled=false"),
    )
    assert "atlas-admin-client" not in names(docs, "Secret")

    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("secrets.adminClient.clientSecret=supplied-adm",),
    )
    secret = find(docs, "Secret", "atlas-admin-client")
    assert secret["data"]["client-secret"] == "c3VwcGxpZWQtYWRt"  # b64("supplied-adm")


@pytest.mark.covers(rules=["CHT-108", "CHT-109", "CHT-110"])
def test__server_auth_joins_meet_the_import_credential(umbrella_docs: list[dict[str, Any]]) -> None:
    """The composed render closes the loop: server join == import env == Secret.

    6.1a made AUTH_SERVER_URL/AUTH_CLIENT_SECRET required, so a stock
    umbrella must boot the server: the AUTH_* block renders from the issuer,
    the realm, and the same <release>-server-client the realm import reads
    (CHT-108/109/110 — one client, both ends of the secret).
    """
    deployment = find(umbrella_docs, "Deployment", "atlas-server")
    envs = env_map(container(deployment, "server"))
    assert env_value(envs, "AURELIUS_ATLAS_SERVER_AUTH_SERVER_URL") == "https://auth.atlas.example"
    assert env_value(envs, "AURELIUS_ATLAS_SERVER_AUTH_REALM") == "aurelius-atlas"
    assert env_value(envs, "AURELIUS_ATLAS_SERVER_AUTH_CLIENT_ID") == "aurelius-atlas-server"
    # 12.7 (VEV-04) plus CHT-120 (12.3): the chart default admits the
    # validate-entity app's client and the scanner clients beside the webapp's
    # — acceptance is the server's grant, not a registration — and the
    # platform admin client (DD-666).
    assert env_value(envs, "AURELIUS_ATLAS_SERVER_AUTH_AUDIENCES") == json.dumps(
        ["aurelius", "aurelius-atlas-validate-entity", *SCANNER_CLIENT_IDS, "aurelius-atlas-admin"],
        separators=(",", ":"),
    )
    assert env_value(envs, "AURELIUS_ATLAS_SERVER_AUTH_CA_FILE") == "/etc/aurelius-atlas/tls/ca.crt"
    join = envs["AURELIUS_ATLAS_SERVER_AUTH_CLIENT_SECRET"]["valueFrom"]["secretKeyRef"]
    assert join == {"name": "atlas-server-client", "key": "client-secret"}

    ss = find(umbrella_docs, "StatefulSet", "atlas-keycloak")
    kc_envs = env_map(container(ss, "keycloak"))
    assert kc_envs["ATLAS_SERVER_CLIENT_SECRET"]["valueFrom"]["secretKeyRef"] == join

    # The credential itself: one Secret, 32 random chars (CHT-19's pattern).
    secret = find(umbrella_docs, "Secret", "atlas-server-client")
    assert len(base64.b64decode(secret["data"]["client-secret"])) == 32


@pytest.mark.covers(rules=["CHT-113"])
def test__validate_entity_client_secret_gates_on_consumers() -> None:
    """<release>-validate-entity-client generates for either consumer (CHT-113, 12.7).

    The master realm's import placeholder and the app's Deployment join read
    the one Secret (CHT-109's two-consumer shape). The import consumer is
    master-only — the prod realm's client join lands with 12.3 — so with the
    app disabled the credential follows the realm, and with both consumers
    gone nothing generates (CHT-80's unused-credential rule). A supplied value
    wins verbatim.
    """
    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("atlas-validate-entity.enabled=false",),
    )
    assert "atlas-validate-entity-client" not in names(docs, "Secret")  # prod realm: no import consumer

    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("atlas-validate-entity.enabled=false", "atlas-keycloak.realm.name=master"),
    )
    assert "atlas-validate-entity-client" in names(docs, "Secret")  # master's import alone

    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("atlas-validate-entity.enabled=false", "atlas-keycloak.enabled=false"),
    )
    assert "atlas-validate-entity-client" not in names(docs, "Secret")

    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("secrets.validateEntityClient.clientSecret=supplied-ve",),
    )
    secret = find(docs, "Secret", "atlas-validate-entity-client")
    assert secret["data"]["client-secret"] == "c3VwcGxpZWQtdmU="  # b64("supplied-ve")


@pytest.mark.covers(rules=["CHT-113", "VEV-04"])
def test__the_master_realm_closes_the_validate_entity_leg() -> None:
    """The composed master render closes the loop: app join == import env == Secret.

    12.7's deployed leg, end to end (DD-499): the app mints the client the
    realm import resolved from the same Secret, against the co-deployed
    server's Service — and the server answers that client's audience.
    """
    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("global.realm=master",),
    )
    app_envs = env_map(container(find(docs, "Deployment", "atlas-validate-entity"), "validate-entity"))
    assert env_value(app_envs, "AURELIUS_ATLAS_VALIDATE_ENTITY_SERVER_BASE_URL") == "https://atlas-server:21000"
    assert (
        env_value(app_envs, "AURELIUS_ATLAS_VALIDATE_ENTITY_TOKEN_URL")
        == "https://auth.atlas.example/realms/master/protocol/openid-connect/token"
    )
    join = app_envs["AURELIUS_ATLAS_VALIDATE_ENTITY_SERVER_CLIENT_SECRET"]["valueFrom"]["secretKeyRef"]
    assert join == {"name": "atlas-validate-entity-client", "key": "client-secret"}

    kc_envs = env_map(container(find(docs, "StatefulSet", "atlas-keycloak"), "keycloak"))
    assert kc_envs["VALIDATE_ENTITY_CLIENT_SECRET"]["valueFrom"]["secretKeyRef"] == join

    server_envs = env_map(container(find(docs, "Deployment", "atlas-server"), "server"))
    assert "aurelius-atlas-validate-entity" in json.loads(
        env_value(server_envs, "AURELIUS_ATLAS_SERVER_AUTH_AUDIENCES")
    )


@pytest.mark.covers(rules=["CHT-19"])
def test__supplied_values_win_over_generation() -> None:
    """A credential supplied in values appears verbatim, not regenerated."""
    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("secrets.elasticsearch.password=supplied-pw",),
    )
    secret = find(docs, "Secret", "atlas-elasticsearch")
    assert secret["data"]["elastic-password"] == "c3VwcGxpZWQtcHc="


@pytest.mark.covers(rules=["CHT-19"])
def test__secrets_gate_with_their_consumers() -> None:
    """Disabling a consumer chart stops generating its credentials."""
    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("atlas-keycloak.enabled=false",),
    )
    secret_names = names(docs, "Secret")
    assert not {n for n in secret_names if n.startswith("atlas-keycloak") or n.endswith("otel-clients")}
    assert "atlas-elasticsearch" in secret_names


@pytest.mark.covers(rules=["CHT-19", "CHT-40"])
def test__grafana_admin_secret_gates_on_observability(umbrella_docs: list[dict[str, Any]]) -> None:
    """<release>-grafana-admin gates on the observability chart (CHT-19/40, DD-267).

    Generated under the CHT-19 pattern, key pair user/password, and the
    secret stops when the chart is disabled.
    """
    secret = find(umbrella_docs, "Secret", "atlas-grafana-admin")
    assert set(secret["data"]) == {"user", "password"}
    assert len(base64.b64decode(secret["data"]["password"])) == 32

    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("atlas-observability.enabled=false",),
    )
    assert "atlas-grafana-admin" not in names(docs, "Secret")


@pytest.mark.covers(rules=["CHT-42"])
def test__stock_install_is_a_self_observing_system(umbrella_docs: list[dict[str, Any]]) -> None:
    """The stock install is a self-observing system (CHT-42, ADR 016).

    The umbrella's enablement makes the stock render carry every telemetry
    join: the server + aux per-service legs, Keycloak's legacy leg, the
    collector's issuer-wait, and both puller Deployments.
    """
    deployments = names(umbrella_docs, "Deployment")
    assert {"atlas-elasticsearch-metrics-puller", "atlas-keycloak-metrics-puller"} <= deployments
    assert {"atlas-observability", "atlas-observability-prometheus", "atlas-observability-grafana"} <= deployments

    server = find(umbrella_docs, "Deployment", "atlas-server")
    server_envs = {e["name"] for e in container(server, "server")["env"]}
    assert "AURELIUS_ATLAS_SERVER_OTEL_ENDPOINT" in server_envs
    keycloak = find(umbrella_docs, "StatefulSet", "atlas-keycloak")
    keycloak_envs = {e["name"] for e in container(keycloak, "keycloak")["env"]}
    assert {"OTEL_EXPORTER_OTLP_ENDPOINT", "QUARKUS_OTEL_EXPORTER_OTLP_TRUST_CERT_CERTS"} <= keycloak_envs


@pytest.mark.covers(rules=["CHT-60"])
def test__namespace_default_deny_renders_once(umbrella_docs: list[dict[str, Any]]) -> None:
    """One deny-all-ingress policy selects every pod and allows nothing (CHT-60).

    The namespace contract lives here, not in the component charts: a
    component's networkPolicy.enabled=false must never open the whole
    namespace by removing a deny it never owned.
    """
    deny = find(umbrella_docs, "NetworkPolicy", "atlas-deny-all-ingress")
    assert deny["spec"]["podSelector"] == {}
    assert deny["spec"]["policyTypes"] == ["Ingress"]
    assert "ingress" not in deny["spec"]
    assert "egress" not in deny["spec"]
    # Exactly one ingress deny in the render — the component charts never render one.
    assert len(_empty_policies(umbrella_docs, "Ingress")) == 1


@pytest.mark.covers(rules=["CHT-153"])
def test__namespace_default_deny_egress_renders_once(umbrella_docs: list[dict[str, Any]]) -> None:
    """One deny-all-egress policy selects every pod and allows nothing (CHT-153).

    The mirror of CHT-60 on the other direction (DD-966): the namespace
    contract belongs to the umbrella, so no component chart carries an
    egress deny a disabled switch could remove. The two allows the deny
    needs beside it (DNS, in-cluster) select every pod too, so the count
    pins the *denies*: a policy that opens nothing.
    """
    deny = find(umbrella_docs, "NetworkPolicy", "atlas-deny-all-egress")
    assert deny["spec"]["podSelector"] == {}
    assert deny["spec"]["policyTypes"] == ["Egress"]
    assert "egress" not in deny["spec"]
    assert "ingress" not in deny["spec"]
    assert len(_empty_policies(umbrella_docs, "Egress")) == 1


def _empty_policies(docs: list[dict[str, Any]], direction: str) -> list[dict[str, Any]]:
    """The every-pod policies of one direction that carry no rules at all."""
    return [
        d
        for d in docs
        if d["kind"] == "NetworkPolicy"
        and d["spec"]["podSelector"] == {}
        and d["spec"]["policyTypes"] == [direction]
        and direction.lower() not in d["spec"]
    ]


@pytest.mark.covers(rules=["CHT-154"])
def test__egress_allows_dns(umbrella_docs: list[dict[str, Any]]) -> None:
    """Name resolution survives the deny: CoreDNS on 53, both protocols (CHT-154).

    The two selectors share one `to` element on purpose, which intersects
    them: CoreDNS pods *inside* kube-system. Split into two elements they
    would union, and the rule would open all of kube-system and every
    `k8s-app: kube-dns` pod in any namespace. The pin asserts one element,
    and `to` (not `from`): an egress peer is a destination.
    """
    policy = find(umbrella_docs, "NetworkPolicy", "atlas-allow-egress-dns")
    assert policy["spec"]["podSelector"] == {}
    assert policy["spec"]["policyTypes"] == ["Egress"]
    (rule,) = policy["spec"]["egress"]
    (peer,) = rule["to"]
    assert peer["namespaceSelector"] == {"matchLabels": {"kubernetes.io/metadata.name": "kube-system"}}
    assert peer["podSelector"] == {"matchLabels": {"k8s-app": "kube-dns"}}
    assert {(p["port"], p["protocol"]) for p in rule["ports"]} == {(53, "UDP"), (53, "TCP")}


@pytest.mark.covers(rules=["CHT-155"])
def test__egress_allows_the_namespaces_own_pods(umbrella_docs: list[dict[str, Any]]) -> None:
    """The in-cluster blanket names the rendered namespace, not a fixed one (CHT-155).

    One rule replaces the per-peer egress lists nine component charts would
    otherwise duplicate (DD-967), and the ingress allows stay the gate. It
    follows `global.namespace`, so a rename retargets it in one place.
    """
    for namespace in ("atlas", "atlas-dev"):
        docs = (
            umbrella_docs
            if namespace == "atlas"
            else helm_render(UMBRELLA_CHART, value_files=TEST_VALUES, sets=(f"global.namespace={namespace}",))
        )
        policy = find(docs, "NetworkPolicy", "atlas-allow-egress-cluster")
        assert policy["spec"]["podSelector"] == {}
        assert policy["spec"]["policyTypes"] == ["Egress"]
        (rule,) = policy["spec"]["egress"]
        (peer,) = rule["to"]
        assert peer == {"namespaceSelector": {"matchLabels": {"kubernetes.io/metadata.name": namespace}}}
        assert "ports" not in rule, "the blanket opens the namespace, not one port"


def _ip_block_egress_policies(docs: list[dict[str, Any]]) -> list[str]:
    """The names of policies whose egress rules admit an ipBlock destination."""
    return sorted(
        d["metadata"]["name"]
        for d in docs
        if d["kind"] == "NetworkPolicy"
        and any("ipBlock" in peer for rule in d["spec"].get("egress", []) for peer in rule.get("to", []))
    )


_GRAFANA_CATALOG_EGRESS = "atlas-observability-grafana-plugins-egress"


@pytest.mark.covers(rules=["CHT-156", "CHT-159"])
def test__stock_install_opens_only_the_grafana_catalog_egress(umbrella_docs: list[dict[str, Any]]) -> None:
    """The stock bundle carries exactly one external egress policy (CHT-156).

    The namespace contract's own policies hold no ipBlock peer, and the one
    external path is the observability chart's Grafana plugin-catalog rule
    (CHT-159, DD-969), which selects Grafana's pods alone — so no other pod
    reaches a public address or the node metadata server (169.254.0.0/16),
    while DNS and in-cluster traffic ride the two allow rules. DD-968 lists
    what was checked; the acceptance hand check re-proves it on cluster.
    """
    assert _ip_block_egress_policies(umbrella_docs) == [_GRAFANA_CATALOG_EGRESS]
    for name in (_UMBRELLA_EGRESS, *_UMBRELLA_EGRESS_ALLOWS):
        policy = find(umbrella_docs, "NetworkPolicy", name)
        for rule in policy["spec"].get("egress", []):
            assert all("ipBlock" not in peer for peer in rule.get("to", [])), name


@pytest.mark.covers(rules=["CHT-157"])
def test__allow_external_renders_the_ip_block_egress_rules(umbrella_docs: list[dict[str, Any]]) -> None:
    """The escape hatch is empty by default and opt-in per deployment (CHT-157).

    Mirrors `gatewaySourceRanges` in shape: a list of CIDRs rendered as
    ipBlock peers on its own every-pod policy, so a future dial-out never
    edits a template (DD-968 requires such a change to name its caller and
    destination in a DD).
    """
    assert "atlas-allow-egress-external" not in names(umbrella_docs, "NetworkPolicy")

    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("networkPolicy.egress.allowExternal={1.1.1.1/32,9.9.9.9/32}",),
    )
    policy = find(docs, "NetworkPolicy", "atlas-allow-egress-external")
    assert policy["spec"]["podSelector"] == {}
    assert policy["spec"]["policyTypes"] == ["Egress"]
    (rule,) = policy["spec"]["egress"]
    assert {peer["ipBlock"]["cidr"] for peer in rule["to"]} == {"1.1.1.1/32", "9.9.9.9/32"}
    # The hatch adds one policy and changes nothing else in the egress set.
    assert names(docs, "NetworkPolicy") == names(umbrella_docs, "NetworkPolicy") | {"atlas-allow-egress-external"}
    assert _ip_block_egress_policies(docs) == ["atlas-allow-egress-external", _GRAFANA_CATALOG_EGRESS]


@pytest.mark.covers(rules=["CHT-174"])
def test__keycloak_identity_provider_egress_is_the_second_external_path(umbrella_docs: list[dict[str, Any]]) -> None:
    """An install that brokers a provider opens one more external path, Keycloak's (CHT-174, DD-1028).

    The umbrella passes the switch through to the Keycloak chart; turned on,
    the install's ipBlock egress set is Grafana's catalog rule and Keycloak's
    provider rule, and every other policy is as in the stock render.
    """
    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("atlas-keycloak.networkPolicy.egress.identityProviders.enabled=true",),
    )
    keycloak_egress = "atlas-keycloak-identity-provider-egress"
    assert _ip_block_egress_policies(docs) == [keycloak_egress, _GRAFANA_CATALOG_EGRESS]
    assert names(docs, "NetworkPolicy") == names(umbrella_docs, "NetworkPolicy") | {keycloak_egress}


_UMBRELLA_EGRESS = "atlas-deny-all-egress"
_UMBRELLA_INGRESS = "atlas-deny-all-ingress"
_UMBRELLA_EGRESS_ALLOWS = ("atlas-allow-egress-dns", "atlas-allow-egress-cluster")


def _ingress_scope(policy_names: set[str]) -> set[str]:
    """The every-pod ingress policies the umbrella owns: the deny and the edge allows."""
    return {n for n in policy_names if n == _UMBRELLA_INGRESS or n.startswith("atlas-edge-")}


def _umbrella_scope(policy_names: set[str]) -> set[str]:
    """The policies the umbrella itself owns.

    Both deny-alls, the edge allows, and the egress allows of 10.19
    (CHT-158 extends CHT-72's single switch to the egress half).
    """
    return {
        n
        for n in policy_names
        if n in {_UMBRELLA_INGRESS, _UMBRELLA_EGRESS, *_UMBRELLA_EGRESS_ALLOWS}
        or n.startswith(("atlas-edge-", "atlas-allow-egress-external"))
    }


@pytest.mark.covers(rules=["CHT-72", "CHT-73", "CHT-158"])
def test__network_policy_off_drops_umbrella_scope(umbrella_docs: list[dict[str, Any]]) -> None:
    """Umbrella networkPolicy.enabled=false drops exactly its own policies (CHT-72).

    The umbrella's switch owns the two deny-alls, the edge allows, and the
    egress allows; the component charts keep their own (each chart's switch
    is tested there — the split is the point, and no switch re-renders
    anything else). CHT-158 extends that to the egress half: one switch,
    both directions, and every other resource byte-identical.

    The half of CHT-73 that still stands is asserted here: each policy is
    single-direction, and the ingress-scope ones (the ingress deny and the
    edge allows) stay Ingress-only. Its other half — no policy touches
    Egress at all — is superseded by CHT-153 (DD-966).
    """
    policies = [d for d in umbrella_docs if d["kind"] == "NetworkPolicy"]
    assert policies, "the stock render must carry policies"
    for policy in policies:
        (direction,) = policy["spec"]["policyTypes"]
        assert direction in {"Ingress", "Egress"}, policy["metadata"]["name"]
        opposite = "egress" if direction == "Ingress" else "ingress"
        assert opposite not in policy["spec"], policy["metadata"]["name"]
    for policy in policies:
        if policy["metadata"]["name"] in _ingress_scope(names(umbrella_docs, "NetworkPolicy")):
            assert policy["spec"]["policyTypes"] == ["Ingress"], policy["metadata"]["name"]

    docs = helm_render(
        UMBRELLA_CHART,
        value_files=TEST_VALUES,
        sets=("networkPolicy.enabled=false",),
    )
    after = names(docs, "NetworkPolicy")
    umbrella_before = _umbrella_scope(names(umbrella_docs, "NetworkPolicy"))
    assert _umbrella_scope(after) == set()
    assert after == names(umbrella_docs, "NetworkPolicy") - umbrella_before

    def inventory(render: list[dict[str, Any]]) -> list[str]:
        return sorted(
            f"{d['kind']}/{d['metadata']['name']}"
            for d in render
            if d["kind"] != "NetworkPolicy" or d["metadata"]["name"] not in umbrella_before
        )

    assert inventory(docs) == inventory(umbrella_docs)


@pytest.mark.covers(rules=["CHT-74", "CHT-111"])
def test__every_consumer_names_the_imported_realm(umbrella_docs: list[dict[str, Any]]) -> None:
    """One realm fact, every join (CHT-74).

    The realm the Keycloak chart imports is the realm every realm-bearing
    value names: rather than enumerate the env slots, the pin is that every
    ``/realms/<x>`` URL and the SPA's bare realm in the composed render name
    the imported one. A consumer drifting from global.realm fails here.
    """
    realm_cm = find(umbrella_docs, "ConfigMap", "atlas-keycloak-realm")
    (realm_file,) = realm_cm["data"].keys()
    realm = json.loads(realm_cm["data"][realm_file])["realm"]
    assert realm == "aurelius-atlas" == realm_file.removesuffix(".json")

    webapp = find(umbrella_docs, "ConfigMap", "atlas-webapp-config")
    assert yaml.safe_load(webapp["data"]["config.json"])["keycloak"]["realm"] == realm

    # CHT-111 (10.12): the auth realm is a realm-bearing env too — the server
    # and the aux APIs verify against the imported realm, never a static
    # literal.
    for kind, name, prefix, container_name in (
        ("Deployment", "atlas-server", "AURELIUS_ATLAS_SERVER_", "server"),
        ("Deployment", "atlas-data2model", "AURELIUS_ATLAS_DATA2MODEL_", "data2model"),
        ("Deployment", "atlas-lineage-model", "AURELIUS_ATLAS_LINEAGE_MODEL_", "lineage-model"),
        ("Deployment", "atlas-validate-entity", "AURELIUS_ATLAS_VALIDATE_ENTITY_", "validate-entity"),
        ("Deployment", "atlas-mcp", "AURELIUS_ATLAS_MCP_", "mcp"),  # 21.2, MCP-20
    ):
        workload = find(umbrella_docs, kind, name)
        auth_realm = env_value(env_map(container(workload, container_name)), f"{prefix}AUTH_REALM")
        assert auth_realm == realm, name

    mcp_envs = env_map(container(find(umbrella_docs, "Deployment", "atlas-mcp"), "mcp"))
    assert env_value(mcp_envs, "AURELIUS_ATLAS_MCP_RESOURCE_URL") == "https://mcp.atlas.test/"

    named = set()
    for doc in umbrella_docs:
        text = yaml.dump(doc)
        for match in re.finditer(r"/realms/([^/\"'\s\\]+)", text):
            named.add(match.group(1))
    assert named == {realm}


def _render_images(docs: list[dict[str, Any]]) -> set[str]:
    """Every container/initContainer image across every workload document."""
    images: set[str] = set()
    for doc in docs:
        spec = doc.get("spec") or {}
        template = spec.get("template") if isinstance(spec, dict) else None
        pod = template.get("spec") if isinstance(template, dict) else None
        if not isinstance(pod, dict):
            continue
        for c in pod.get("containers", []) + pod.get("initContainers", []):
            images.add(c["image"])
    return images


@pytest.mark.covers(rules=["CHT-97"])
def test__every_image_is_tagged_aurelius_or_pinned_third_party(umbrella_docs: list[dict[str, Any]]) -> None:
    """The stock stack renders no unpinned image (CHT-97).

    The CI-side twin of the scheduled registry check (CHT-96): each image is
    either an Aurelius tag reference (``ghcr.io/aureliusenterprise/<name>:``
    — the shape CHT-94 keeps for own images) or a pinned
    third-party reference (``<known repo>@sha256:<64 hex>`` from the
    committed set, CHT-93). A third-party image that lost its digest, or a
    new repo nobody pinned, fails here.
    """
    aurelius = re.compile(r"^ghcr\.io/aureliusenterprise/[a-z0-9-]+:[A-Za-z0-9._-]+$")
    pinned = re.compile(r"^([a-z0-9./-]+)@sha256:([0-9a-f]{64})$")
    images = _render_images(umbrella_docs)
    assert images, "the render carries no workload images"
    seen_repos: set[str] = set()
    for image in sorted(images):
        if aurelius.match(image):
            continue
        match = pinned.match(image)
        assert match, f"unpinned image reference: {image}"
        repo, digest = match.groups()
        assert PINNED.get(repo) == f"sha256:{digest}", f"digest does not match the committed pin: {image}"
        seen_repos.add(repo)
    assert seen_repos == set(PINNED), f"the stack stopped rendering: {set(PINNED) - seen_repos}"


@pytest.mark.covers(rules=["CHT-94"])
def test__aurelius_images_render_by_tag_in_the_repo(umbrella_docs: list[dict[str, Any]]) -> None:
    """Aurelius images render tag-shaped, everywhere (CHT-94).

    Own images are not digest-pinned: their tags are written only by the
    signed publish chain and the chart artifact is itself immutable and
    signed, so no render — committed or packaged — carries an ``@sha256:``
    on a ghcr.io/aureliusenterprise image.
    """
    for image in sorted(_render_images(umbrella_docs)):
        if image.startswith("ghcr.io/aureliusenterprise/"):
            assert "@sha256:" not in image, image
