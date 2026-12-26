"""Chart-contract suite for the four aux API charts (CHT-27/28, 10.3a; MCP-20/22, 21.2).

The aux apps (data2model, lineage-model, validate-entity, mcp) share one
template family, so the shape rules are parametrized across all four. CHT-27
pins the per-Service leaf certificate; CHT-28 applies to lineage-model only —
its two upstream URLs are joins to the co-deployed Services (DD-294's second
finding: settings.py requires both with no defaults). MCP is the aux shape
without a credential (DD-893): it joins no telemetry roster, so the OTLP
parametrizations run over the three credential-bearing charts and the MCP
absence is pinned in its own case.
"""

from pathlib import Path
from typing import Any

import pytest
import yaml
from conftest import (
    AUX_CHARTS,
    env_map,
    env_value,
    find,
    find_all,
    helm_render,
    names,
    peer_labels,
    pod_spec,
    policy_peers_by_port,
)

AUX = sorted(AUX_CHARTS)

# The three aux charts that carry the OTLP leg; MCP has none (DD-893 — the
# front door mints nothing: it has no service identity to mint with, DV-208).
AUX_CREDENTIALED = [c for c in AUX if c != "mcp"]


@pytest.fixture(scope="session", params=AUX)
def aux_docs(request: pytest.FixtureRequest) -> list[dict[str, Any]]:
    """Each aux chart at its defaults (the bare render, CHT-27)."""
    chart = AUX_CHARTS[request.param]
    return helm_render(chart, value_files=(chart / "tests/values.test.yaml",))


@pytest.mark.covers(rules=["CHT-27"])
def test__leaf_certificate_san_is_the_service_name(aux_docs: list[dict[str, Any]]) -> None:
    """One Certificate per Service; SANs are the Service name and its FQDNs."""
    service_name = _expect(aux_docs)
    assert {d["metadata"]["name"] for d in aux_docs if d["kind"] == "Service"} == {service_name}
    cert = find(aux_docs, "Certificate", service_name)
    assert cert["spec"]["dnsNames"] == [
        service_name,
        f"{service_name}.atlas",
        f"{service_name}.atlas.svc",
        f"{service_name}.atlas.svc.cluster.local",
    ]
    assert cert["spec"]["secretName"] == f"{service_name}-tls"
    assert cert["spec"]["issuerRef"]["name"] == "aurelius-atlas-selfsigned"
    # No Secret of the chart's own — cert-manager writes the leaf (CHT-22 twin).
    assert "Secret" not in {d["kind"] for d in aux_docs if d["metadata"]["name"] == f"{service_name}-tls"}


@pytest.mark.covers(rules=["CHT-27"])
def test__leaf_secret_mounted_read_only(aux_docs: list[dict[str, Any]]) -> None:
    """The whole leaf Secret rides the shared CA/TLS mount point, read-only."""
    deployment = find(aux_docs, "Deployment", _expect(aux_docs))
    volumes = {v["name"]: v for v in pod_spec(deployment)["volumes"]}
    assert volumes["tls"]["secret"]["secretName"] == f"{_expect(aux_docs)}-tls"
    mounts = {m["name"]: m for m in _app(aux_docs)["volumeMounts"]}
    assert mounts["tls"]["mountPath"] == "/etc/aurelius-atlas/tls"
    assert mounts["tls"]["readOnly"] is True


@pytest.mark.covers(rules=["CHT-27"])
def test__uid_pinned_with_fsgroup(aux_docs: list[dict[str, Any]]) -> None:
    """The dhi.io nonroot uid (65532) and fsGroup, read-only rootfs (DD-257)."""
    psc = pod_spec(find(aux_docs, "Deployment", _expect(aux_docs)))["securityContext"]
    assert psc["runAsUser"] == 65532
    assert psc["runAsGroup"] == 65532  # KSV-0021 (DD-282 follow-up)
    assert psc["runAsNonRoot"] is True
    assert psc["fsGroup"] == 65532
    sc = _app(aux_docs)["securityContext"]
    assert sc["readOnlyRootFilesystem"] is True


def test__service_on_the_settings_port(aux_docs: list[dict[str, Any]]) -> None:
    """ClusterIP Service; the port matches the app's settings default."""
    name = _expect(aux_docs)
    service = find(aux_docs, "Service", name)
    assert service["spec"]["type"] == "ClusterIP"
    (port,) = service["spec"]["ports"]
    assert port["name"] == "https"
    assert port["port"] == port["targetPort"]


@pytest.mark.covers(rules=["CHT-28"])
def test__lineage_upstreams_are_joins(lineage_docs: list[dict[str, Any]]) -> None:
    """ATLAS_BASE_URL/DATA2MODEL_URL point at the co-deployed Services."""
    envs = env_map(_app(lineage_docs))
    assert env_value(envs, "AURELIUS_ATLAS_LINEAGE_MODEL_ATLAS_BASE_URL") == "https://atlas-server:21000/"
    assert env_value(envs, "AURELIUS_ATLAS_LINEAGE_MODEL_DATA2MODEL_URL") == "https://atlas-data2model:21001/"


@pytest.mark.covers(rules=["LDG-05"])
def test__lineage_admits_the_browser_client(lineage_docs: list[dict[str, Any]]) -> None:
    """The chart joins the browser client to the audiences (7.22a, DD-385).

    The details page calls the API with the user's own token (azp `aurelius`),
    so the verifier must accept it beside the app's own audience — the join is
    a JSON list, the shape the app's settings parse (pydantic list field).
    """
    envs = env_map(_app(lineage_docs))
    assert env_value(envs, "AURELIUS_ATLAS_LINEAGE_MODEL_AUTH_AUDIENCE") == "aurelius-atlas-lineage-model"
    assert env_value(envs, "AURELIUS_ATLAS_LINEAGE_MODEL_AUTH_EXTRA_AUDIENCES") == '["aurelius"]'


@pytest.mark.covers(rules=["CHT-42", "CHT-90"])
@pytest.mark.parametrize("component", AUX_CREDENTIALED)
def test__telemetry_join_names_collector_and_public_issuer(component: str) -> None:
    """telemetry.enabled wires the per-service OTLP join (CHT-21's twin, CHT-42).

    OTEL_ENDPOINT/OTEL_TOKEN_URL/OTEL_CLIENT_SECRET exactly as the server
    chart's join: the collector's HTTP+OIDC leg, the issuer's public realm
    token URL — the same URL the browser authenticates against, resolvable
    in-cluster per DD-265 — and the ingest client secret. CHT-90 (DD-277):
    on the prod realm the join is the chart's own client key in the
    <release>-otel-clients Secret; the container-facing env name is
    unchanged.
    """
    chart = AUX_CHARTS[component]
    docs = helm_render(chart, value_files=(chart / "tests/values.test.yaml",), sets=("telemetry.enabled=true",))
    prefix = _PREFIXES[component]
    envs = env_map(_app(docs))
    assert env_value(envs, f"{prefix}OTEL_ENDPOINT") == "https://atlas-observability:4319"
    assert (
        env_value(envs, f"{prefix}OTEL_TOKEN_URL")
        == "https://auth.atlas.test/realms/aurelius-atlas/protocol/openid-connect/token"
    )
    secret = envs[f"{prefix}OTEL_CLIENT_SECRET"]["valueFrom"]["secretKeyRef"]
    assert secret == {"name": "atlas-otel-clients", "key": _OTEL_CLIENT_IDS[component]}


@pytest.mark.covers(rules=["CHT-111"])
@pytest.mark.parametrize("component", AUX)
def test__auth_realm_follows_the_global_realm(component: str) -> None:
    """AUTH_REALM joins global.realm — never a static config literal (CHT-111, 10.12).

    The aux APIs verify tokens against /realms/<realm> under the same CHT-74
    one-fact contract as every other realm-bearing env: a static "master"
    would verify prod-realm tokens against the wrong issuer (latent since
    10.7, closed here). The master hatch retargets it from the same one fact.
    """
    chart = AUX_CHARTS[component]
    prefix = _PREFIXES[component]

    docs = helm_render(chart, value_files=(chart / "tests/values.test.yaml",))
    envs = env_map(_app(docs))
    assert env_value(envs, f"{prefix}AUTH_REALM") == "aurelius-atlas"

    docs = helm_render(
        chart,
        value_files=(chart / "tests/values.test.yaml",),
        sets=("global.realm=master",),
    )
    envs = env_map(_app(docs))
    assert env_value(envs, f"{prefix}AUTH_REALM") == "master"


@pytest.mark.covers(rules=["CHT-90", "CHT-91"])
@pytest.mark.parametrize("component", AUX_CREDENTIALED)
def test__master_realm_join_falls_back_to_the_shared_key(component: str) -> None:
    """global.realm=master restores the shared ingest key on the join (CHT-90/91).

    The master hatch keeps the master asset's single shared placeholder, so
    the join reverts to OTEL_INGEST_CLIENT_SECRET.
    """
    chart = AUX_CHARTS[component]
    docs = helm_render(
        chart,
        value_files=(chart / "tests/values.test.yaml",),
        sets=("telemetry.enabled=true", "global.realm=master"),
    )
    prefix = _PREFIXES[component]
    envs = env_map(_app(docs))
    secret = envs[f"{prefix}OTEL_CLIENT_SECRET"]["valueFrom"]["secretKeyRef"]
    assert secret == {"name": "atlas-otel-clients", "key": "OTEL_INGEST_CLIENT_SECRET"}


@pytest.mark.covers(rules=["CHT-42"])
@pytest.mark.parametrize("component", AUX)
def test__telemetry_off_renders_no_collector_env(component: str) -> None:
    """The default render carries no collector env (CHT-42).

    The join is opt-in and the umbrella turns it on.
    """
    chart = AUX_CHARTS[component]
    docs = helm_render(chart, value_files=(chart / "tests/values.test.yaml",))
    envs = env_map(_app(docs))
    prefix = _PREFIXES[component]
    assert f"{prefix}OTEL_ENDPOINT" not in envs
    assert f"{prefix}OTEL_CLIENT_SECRET" not in envs


_PREFIXES = {
    "data2model": "AURELIUS_ATLAS_DATA2MODEL_",
    "lineage-model": "AURELIUS_ATLAS_LINEAGE_MODEL_",
    "validate-entity": "AURELIUS_ATLAS_VALIDATE_ENTITY_",
    "mcp": "AURELIUS_ATLAS_MCP_",
}

# The ingest client each credential-bearing aux chart is (CHT-90): the key it
# joins on in the <release>-otel-clients Secret on a non-master realm
# (DD-277). MCP has none — the absence is the rule (DD-893, DV-208), pinned
# by test__mcp_renders_no_credential_even_with_telemetry_on.
_OTEL_CLIENT_IDS = {
    "data2model": "otel-data2model",
    "lineage-model": "otel-lineage-model",
    "validate-entity": "otel-validate-entity",
}


@pytest.fixture(scope="session")
def lineage_docs() -> list[dict[str, Any]]:
    """lineage-model at its defaults (the CHT-28 render)."""
    chart = AUX_CHARTS["lineage-model"]
    return helm_render(chart, value_files=(chart / "tests/values.test.yaml",))


def _expect(docs: list[dict[str, Any]]) -> str:
    """The single Deployment's name (== the aux Service name)."""
    deploys = [d for d in docs if d["kind"] == "Deployment"]
    assert len(deploys) == 1
    return deploys[0]["metadata"]["name"]


def _app(docs: list[dict[str, Any]]) -> dict[str, Any]:
    """The app container (the chart names it after the short component)."""
    deployment = find(docs, "Deployment", _expect(docs))
    (app,) = pod_spec(deployment)["containers"]
    return app


@pytest.mark.covers(rules=["CHT-66"])
def test__data2model_admits_only_lineage_model() -> None:
    """21001 accepts the lineage-model join only (CHT-66)."""
    chart = AUX_CHARTS["data2model"]
    docs = helm_render(chart, value_files=(chart / "tests/values.test.yaml",))
    policy = find(docs, "NetworkPolicy", "atlas-data2model-ingress")
    assert policy["spec"]["podSelector"]["matchLabels"] == peer_labels("atlas-data2model")
    assert policy_peers_by_port(docs, "atlas-data2model-ingress") == {21001: {"atlas-lineage-model"}}


@pytest.mark.covers(rules=["EDT-22", "CHT-160"])
def test__validate_entity_admits_the_webapp_and_the_mcp() -> None:
    """21003 accepts the webapp and MCP joins (7.24, EDT-22, DD-445; CHT-160).

    Since 7.24 the webapp's nginx dials this API — the `/validate-entity/`
    location, the editor's governance banner data path. Before it, nothing
    dialed the port and the chart rendered no policy (CHT-66's second half,
    LDG-06's sibling). The MCP server's verdict tool dials it too (21.2) and
    joined the allow in 10.20; the rules-leg failure on atlas-dev (2026-12-04)
    showed what a verified-but-unlisted caller does under the namespace deny.
    """
    chart = AUX_CHARTS["validate-entity"]
    docs = helm_render(chart, value_files=(chart / "tests/values.test.yaml",))
    policy = find(docs, "NetworkPolicy", "atlas-validate-entity-ingress")
    assert policy["spec"]["podSelector"]["matchLabels"] == peer_labels("atlas-validate-entity")
    assert policy_peers_by_port(docs, "atlas-validate-entity-ingress") == {21003: {"atlas-webapp", "atlas-mcp"}}

    off = helm_render(chart, value_files=(chart / "tests/values.test.yaml",), sets=("networkPolicy.enabled=false",))
    assert names(off, "NetworkPolicy") == set()


@pytest.mark.covers(rules=["DTM-10"])
def test__data2model_admits_the_browser_client() -> None:
    """The chart verifies the browser client's own audience (8.1, AUX-04, DD-385).

    The lineage app forwards the user's token to `/extract` (LM-04), so the
    browser's audience must pass here — the chart's first values named the
    app's own client id, a client no realm defines, and every lineage extract
    401'd into the webapp's 502 alert. No extra-audiences join: the app keeps
    no own client identity at the boundary (the validate-entity shape).
    """
    chart = AUX_CHARTS["data2model"]
    docs = helm_render(chart, value_files=(chart / "tests/values.test.yaml",))
    envs = env_map(_app(docs))
    assert env_value(envs, "AURELIUS_ATLAS_DATA2MODEL_AUTH_AUDIENCE") == "aurelius"
    assert "AURELIUS_ATLAS_DATA2MODEL_AUTH_EXTRA_AUDIENCES" not in envs


@pytest.mark.covers(rules=["DTM-18"])
def test__data2model_resource_urls_stay_absent_without_an_explicit_list(tmp_path: Path) -> None:
    """DTM-18: no public URL is derived from domains or internal addresses."""
    chart = AUX_CHARTS["data2model"]
    name = "AURELIUS_ATLAS_DATA2MODEL_RESOURCE_URLS"
    test_values = (chart / "tests/values.test.yaml",)

    renders = (
        helm_render(chart, value_files=test_values),
        # The bare chart requires an issuer; supply only that required value to
        # exercise the otherwise-default values without a domain.
        helm_render(chart, sets=("global.issuer.url=https://auth.atlas.test",)),
        # A domain alone supplies the issuer fallback, but must not supply a
        # public data2model resource URL.
        helm_render(chart, sets=("global.domain=example.com",)),
    )
    for docs in renders:
        assert name not in env_map(_app(docs))

    empty = tmp_path / "empty-resource-urls.yaml"
    empty.write_text("resourceUrls: []\n")
    docs = helm_render(chart, value_files=(*test_values, empty))
    assert name not in env_map(_app(docs))


@pytest.mark.covers(rules=["DTM-18"])
def test__data2model_renders_the_explicit_resource_urls_as_json() -> None:
    """DTM-18: an explicit list alone enables the resource URL setting."""
    chart = AUX_CHARTS["data2model"]
    docs = helm_render(
        chart,
        value_files=(chart / "tests/values.test.yaml",),
        sets=(
            "resourceUrls[0]=https://front.example.com/",
            "resourceUrls[1]=https://api.example.com/v1",
        ),
    )
    envs = env_map(_app(docs))
    rendered = env_value(envs, "AURELIUS_ATLAS_DATA2MODEL_RESOURCE_URLS")
    assert rendered == '["https://front.example.com/","https://api.example.com/v1"]'
    assert yaml.safe_load(rendered) == [
        "https://front.example.com/",
        "https://api.example.com/v1",
    ]


@pytest.mark.covers(rules=["EDT-22"])
def test__validate_entity_admits_the_browser_client() -> None:
    """The chart verifies the browser client's own audience (7.24, DD-445).

    The editor calls the API with the user's token through nginx, so the
    audience is `aurelius` itself — the endpoint is the browser's from begin
    to end (AUX-04, DV-75). Unlike the lineage app's DD-385 pair, no extra-
    audiences join: the app forwards nothing and keeps no own client identity
    at the boundary.
    """
    chart = AUX_CHARTS["validate-entity"]
    docs = helm_render(chart, value_files=(chart / "tests/values.test.yaml",))
    envs = env_map(_app(docs))
    assert env_value(envs, "AURELIUS_ATLAS_VALIDATE_ENTITY_AUTH_AUDIENCE") == "aurelius"
    assert "AURELIUS_ATLAS_VALIDATE_ENTITY_AUTH_EXTRA_AUDIENCES" not in envs


@pytest.mark.covers(rules=["VE-11"])
def test__validate_entity_derives_or_replaces_its_resource_urls(tmp_path: Path) -> None:
    """VE-11 derives the public validation resource from the global host.

    An explicit list replaces derivation, and the shipped empty list is the
    unset sentinel. The test values deliberately declare no `global.hosts`, so
    these renders also prove the standalone dig/default-dict path.
    """
    chart = AUX_CHARTS["validate-entity"]
    name = "AURELIUS_ATLAS_VALIDATE_ENTITY_RESOURCE_URLS"
    test_values = (chart / "tests/values.test.yaml",)
    empty = tmp_path / "empty-resource-urls.yaml"
    empty.write_text("resourceUrls: []\n")

    for docs in (
        helm_render(chart, value_files=test_values),
        helm_render(chart, value_files=(*test_values, empty)),
    ):
        envs = env_map(_app(docs))
        assert yaml.safe_load(env_value(envs, name)) == ["https://atlas.test/validate-entity"]

    docs = helm_render(chart, value_files=test_values, sets=("global.hosts.app.host=www.example.com",))
    envs = env_map(_app(docs))
    assert yaml.safe_load(env_value(envs, name)) == ["https://www.example.com/validate-entity"]

    docs = helm_render(
        chart,
        value_files=test_values,
        sets=(
            "resourceUrls[0]=https://front.example.com/validate-entity",
            "resourceUrls[1]=https://api.example.com/validate-entity",
        ),
    )
    envs = env_map(_app(docs))
    assert yaml.safe_load(env_value(envs, name)) == [
        "https://front.example.com/validate-entity",
        "https://api.example.com/validate-entity",
    ]


@pytest.mark.covers(rules=["VE-11"])
def test__validate_entity_resource_urls_stay_absent_without_a_host_or_list() -> None:
    """VE-11 renders no resource URL variable without a host, domain, or list."""
    chart = AUX_CHARTS["validate-entity"]
    name = "AURELIUS_ATLAS_VALIDATE_ENTITY_RESOURCE_URLS"

    # A bare standalone render has no global.hosts map and no domain.
    docs = helm_render(chart, sets=("global.issuer.url=https://auth.atlas.test",))
    assert name not in env_map(_app(docs))

    docs = helm_render(
        chart,
        value_files=(chart / "tests/values.test.yaml",),
        sets=("global.domain=", "global.issuer.url=https://auth.example.com"),
    )
    assert name not in env_map(_app(docs))


@pytest.mark.covers(rules=["CHT-113", "VEV-04"])
def test__validate_entity_catalogue_leg_joins_server_secret_and_issuer(tmp_path: Path) -> None:
    """The 12.7 rules leg renders as joins (CHT-113, VEV-04, DD-499).

    SERVER_BASE_URL points at the co-deployed server's Service (CHT-28's
    shape); TOKEN_URL rides the issuer's realm token endpoint (the CHT-41/
    DD-265 join the OTLP leg makes, the realm the CHT-74 fact); the secret is
    the <release>-validate-entity-client the master realm's import resolves
    (CHT-109's two-ends-of-one-client pattern). credentialSecrets.
    validateEntityClient brings your own.
    """
    chart = AUX_CHARTS["validate-entity"]
    docs = helm_render(chart, value_files=(chart / "tests/values.test.yaml",))
    envs = env_map(_app(docs))
    assert env_value(envs, "AURELIUS_ATLAS_VALIDATE_ENTITY_SERVER_BASE_URL") == "https://atlas-server:21000"
    assert (
        env_value(envs, "AURELIUS_ATLAS_VALIDATE_ENTITY_TOKEN_URL")
        == "https://auth.atlas.test/realms/aurelius-atlas/protocol/openid-connect/token"
    )
    join = envs["AURELIUS_ATLAS_VALIDATE_ENTITY_SERVER_CLIENT_SECRET"]["valueFrom"]["secretKeyRef"]
    assert join == {"name": "atlas-validate-entity-client", "key": "client-secret"}

    # The realm fact retargets both the mint URL and the import consumer (CHT-74).
    master = helm_render(chart, value_files=(chart / "tests/values.test.yaml",), sets=("global.realm=master",))
    master_envs = env_map(_app(master))
    assert (
        env_value(master_envs, "AURELIUS_ATLAS_VALIDATE_ENTITY_TOKEN_URL")
        == "https://auth.atlas.test/realms/master/protocol/openid-connect/token"
    )

    # The bring-your-own path (CHT-109's twin): a named Secret wins verbatim.
    values = tmp_path / "leg.yaml"
    values.write_text("credentialSecrets:\n    validateEntityClient: my-leg-secret\n")
    docs = helm_render(chart, value_files=(*(chart / "tests/values.test.yaml",), values))
    envs = env_map(_app(docs))
    join = envs["AURELIUS_ATLAS_VALIDATE_ENTITY_SERVER_CLIENT_SECRET"]["valueFrom"]["secretKeyRef"]
    assert join == {"name": "my-leg-secret", "key": "client-secret"}


@pytest.mark.covers(rules=["MCP-19"])
def test__mcp_admits_the_webapp() -> None:
    """21005 accepts the webapp join only (21.2, MCP-19, DD-894).

    An agent never dials this API — the webapp's nginx /mcp location is the
    one front door (the deployment decision for 21.2), the same shape the
    webapp's chart pins for /validate-entity/ (EDT-22's sibling).
    """
    chart = AUX_CHARTS["mcp"]
    docs = helm_render(chart, value_files=(chart / "tests/values.test.yaml",))
    policy = find(docs, "NetworkPolicy", "atlas-mcp-ingress")
    assert policy["spec"]["podSelector"]["matchLabels"] == peer_labels("atlas-mcp")
    assert policy_peers_by_port(docs, "atlas-mcp-ingress") == {21005: {"atlas-webapp"}}

    off = helm_render(chart, value_files=(chart / "tests/values.test.yaml",), sets=("networkPolicy.enabled=false",))
    assert names(off, "NetworkPolicy") == set()


@pytest.mark.covers(rules=["MCP-02"])
def test__mcp_verifies_the_browser_client() -> None:
    """The chart verifies the browser client's own audience (21.1 MCP-02, DD-890).

    An agent mints the token the webapp's browser mints and the app forwards
    it unchanged, so the audience is `aurelius` itself (AUX-04, DV-75) — the
    validate-entity/data2model shape, no extra-audiences join: the app keeps
    no own client identity anywhere (DV-208).
    """
    chart = AUX_CHARTS["mcp"]
    docs = helm_render(chart, value_files=(chart / "tests/values.test.yaml",))
    envs = env_map(_app(docs))
    assert env_value(envs, "AURELIUS_ATLAS_MCP_AUTH_AUDIENCE") == "aurelius"
    assert "AURELIUS_ATLAS_MCP_AUTH_EXTRA_AUDIENCES" not in envs


@pytest.mark.covers(rules=["MCP-21"])
def test__mcp_catalogue_legs_are_joins() -> None:
    """The two catalogue legs join the co-deployed Services (21.2, MCP-21, DD-895).

    SERVER_BASE_URL (every discovery, read, write and typedef tool) and
    VALIDATE_ENTITY_BASE_URL (the verdicts tool, MCP-12) both derive from the
    sibling chart names (CHT-28's shape) and each takes its own override by
    name — the siblingService rule the aux charts share.
    """
    chart = AUX_CHARTS["mcp"]
    docs = helm_render(chart, value_files=(chart / "tests/values.test.yaml",))
    envs = env_map(_app(docs))
    assert env_value(envs, "AURELIUS_ATLAS_MCP_SERVER_BASE_URL") == "https://atlas-server:21000"
    assert env_value(envs, "AURELIUS_ATLAS_MCP_VALIDATE_ENTITY_BASE_URL") == "https://atlas-validate-entity:21003"

    # Named overrides win, per leg (CHT-28's rule).
    docs = helm_render(
        chart,
        value_files=(chart / "tests/values.test.yaml",),
        sets=("atlas.service=our-catalogue", "validateEntity.service=our-verdicts"),
    )
    envs = env_map(_app(docs))
    assert env_value(envs, "AURELIUS_ATLAS_MCP_SERVER_BASE_URL") == "https://our-catalogue:21000"
    assert env_value(envs, "AURELIUS_ATLAS_MCP_VALIDATE_ENTITY_BASE_URL") == "https://our-verdicts:21003"


@pytest.mark.covers(rules=["MCP-22"])
def test__mcp_renders_no_credential_even_with_telemetry_on() -> None:
    """The front door names no secret, under any values (21.2, MCP-22, DD-893).

    The aux family's credential joins — a service client secret, a TOKEN_URL
    to mint with, the OTLP leg and its ingest client — all need an identity
    this app does not have (DV-208): every call carries the caller's own
    token. Even a telemetry.enabled=true render stays empty, because the
    deployment template carries no such block to switch on.
    """
    chart = AUX_CHARTS["mcp"]
    for sets in ((), ("telemetry.enabled=true",)):
        docs = helm_render(chart, value_files=(chart / "tests/values.test.yaml",), sets=sets)
        envs = env_map(_app(docs))
        assert not [k for k in envs if "CLIENT_SECRET" in k], sets
        assert not [k for k in envs if k.endswith("TOKEN_URL")], sets
        assert not [k for k in envs if k.endswith("OTEL_ENDPOINT")], sets
        assert not [k for k in envs if "OTEL_" in k], sets
        rendered = yaml.dump(docs)
        assert "secretKeyRef" not in rendered, sets  # tls mounts are `secret:`, not refs
        assert "otel-clients" not in rendered, sets


@pytest.mark.covers(rules=["LM-21"])
def test__lineage_model_derives_its_resource_url_from_the_globals() -> None:
    """The OAuth metadata names the lineage resource's public URL (LM-21, DD-1069).

    The apex proxy's URL is the fallback — nginx forwards the browser's Host.
    An explicit list replaces the derived list, and a render with neither a
    domain nor a list names none, so the app serves no metadata. A standalone
    render without `global.hosts` must not fail: the helper reads it with
    `dig` over a default dict.
    """
    chart = AUX_CHARTS["lineage-model"]
    test_values = (chart / "tests/values.test.yaml",)

    def urls(*sets: str) -> Any:  # noqa: ANN401 - the decoded JSON list, or None
        envs = env_map(_app(helm_render(chart, value_files=test_values, sets=sets)))
        name = "AURELIUS_ATLAS_LINEAGE_MODEL_RESOURCE_URLS"
        return yaml.safe_load(env_value(envs, name)) if name in envs else None

    assert urls() == ["https://atlas.test/lineage-model"]
    assert urls("global.hosts.app.host=www.example.com") == ["https://www.example.com/lineage-model"]
    assert urls(
        "global.domain=",
        "global.issuer.url=https://auth.example.com",
        "global.hosts.app.host=www.example.com",
    ) == ["https://www.example.com/lineage-model"]
    assert urls("resourceUrls[0]=https://front.example.com/lineage-model") == [
        "https://front.example.com/lineage-model"
    ]
    assert urls("global.domain=", "global.issuer.url=https://auth.example.com") is None


@pytest.mark.covers(rules=["MCP-47", "MCP-44"])
def test__mcp_derives_its_public_urls_from_the_globals() -> None:
    """The OAuth metadata names the addresses a client connects to (21.7, MCP-47, DD-1061).

    The apex proxy's URL comes first — nginx forwards the browser's Host, and the
    first URL is the fallback — then the dedicated host's while it is on. An
    explicit list wins, and a render with neither a domain nor a list names none,
    so the app serves no metadata (MCP-44).
    """
    chart = AUX_CHARTS["mcp"]
    test_values = (chart / "tests/values.test.yaml",)

    def urls(*sets: str) -> Any:  # noqa: ANN401 - the decoded JSON list, or None
        envs = env_map(_app(helm_render(chart, value_files=test_values, sets=sets)))
        name = "AURELIUS_ATLAS_MCP_RESOURCE_URLS"
        return yaml.safe_load(env_value(envs, name)) if name in envs else None

    assert urls() == ["https://atlas.test/mcp"]
    assert urls("global.hosts.mcp.enabled=true") == ["https://atlas.test/mcp", "https://mcp.atlas.test/"]
    custom = ("global.hosts.mcp.host=agents.example.com", "global.hosts.app.host=www.example.com")
    assert urls("global.hosts.mcp.enabled=true", *custom) == [
        "https://www.example.com/mcp",
        "https://agents.example.com/",
    ]
    assert urls("resourceUrls[0]=https://front.example.com/mcp") == ["https://front.example.com/mcp"]
    assert urls("global.domain=", "global.issuer.url=https://auth.example.com") is None


@pytest.mark.covers(rules=["LDG-06"])
def test__lineage_model_admits_the_webapp() -> None:
    """21002 accepts the webapp join only (7.22a, LDG-06, DD-384).

    Since 7.22a the webapp's nginx dials this API — the `/lineage-model/`
    location, the details page's lineage data path. Before it, nothing
    dialed the port and the chart rendered no policy (CHT-66's second half).
    """
    chart = AUX_CHARTS["lineage-model"]
    docs = helm_render(chart, value_files=(chart / "tests/values.test.yaml",))
    policy = find(docs, "NetworkPolicy", "atlas-lineage-model-ingress")
    assert policy["spec"]["podSelector"]["matchLabels"] == peer_labels("atlas-lineage-model")
    assert policy_peers_by_port(docs, "atlas-lineage-model-ingress") == {21002: {"atlas-webapp"}}

    off = helm_render(chart, value_files=(chart / "tests/values.test.yaml",), sets=("networkPolicy.enabled=false",))
    assert names(off, "NetworkPolicy") == set()


@pytest.mark.covers(rules=["CHT-92"])
@pytest.mark.parametrize("component", AUX)
def test__image_digest_override_replaces_the_tag(component: str) -> None:
    """image.digest renders <base>@<digest> in every aux chart (CHT-92).

    Same helper family as the server chart; the field stays empty in the
    repo (CHT-94) and this is the operator override path.
    """
    chart = AUX_CHARTS[component]
    docs = helm_render(chart, value_files=(chart / "tests/values.test.yaml",), sets=(f"image.digest=sha256:{9:064d}",))
    (deployment,) = find_all(docs, "Deployment")
    (app,) = pod_spec(deployment)["containers"]
    assert app["image"] == f"ghcr.io/aureliusenterprise/aurelius-atlas-{component}@sha256:" + "0" * 63 + "9"
