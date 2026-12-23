"""``helm/bin/deploy-aks.sh``: the AKS MCP resource carrier and overlay render (MCP-41/MCP-42).

The script runs against stand-in ``kubectl``, ``helm``, ``az``, ``dig`` and
``curl`` programs on the ``PATH``: a small fake Helm records the generated
overlay and answers a minimal render, so the tests exercise ``write_overlay``
and ``check_render`` without a cluster, an AKS apply, or a network call.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml
from conftest import WORKSPACE

SCRIPT = WORKSPACE / "helm/bin/deploy-aks.sh"
AKS_EXAMPLE = WORKSPACE / "helm/environments/aks.env.example"
BASH = shutil.which("bash") or "/bin/bash"
PYTHON = sys.executable

FAKE_HELM = r'''#!__PYTHON__
"""A stand-in Helm: records the overlay and answers a minimal umbrella render."""
import json, os, sys
from pathlib import Path
import yaml

state = Path(os.environ["FAKE_AKS_STATE"])
argv = sys.argv[1:]
# Drop the script's --kube-context value before reading the verb.
words, i = [], 0
while i < len(argv):
    if argv[i] == "--kube-context":
        i += 2
        continue
    words.append(argv[i])
    i += 1

def record(call):
    with (state / "helm-calls.jsonl").open("a") as calls:
        calls.write(json.dumps(call) + "\n")

def counter(name):
    f = state / name
    n = int(f.read_text()) if f.exists() else 0
    f.write_text(str(n + 1))
    return n

if words[:1] == ["version"]:
    print("3.14.0")
    sys.exit(0)
if words[:1] == ["template"]:
    record({"argv": argv})
    overlay_path = words[words.index("-f") + 1]
    overlay_text = Path(overlay_path).read_text()
    n = counter("overlay")
    (state / f"overlay-{n}.yaml").write_text(overlay_text)
    overlay = yaml.safe_load(overlay_text) or {}
    resource = ((overlay.get("atlas-mcp") or {}).get("resourceUrl"))
    mcp_host = (((overlay.get("global") or {}).get("hosts") or {}).get("mcp") or {}).get("enabled")
    render = [
        {
            "apiVersion": "gateway.networking.k8s.io/v1",
            "kind": "Gateway",
            "metadata": {"name": "atlas"},
            "spec": {"listeners": [{"name": "mcp", "hostname": "mcp.example"}]},
        },
        {
            "apiVersion": "v1",
            "kind": "Service",
            "metadata": {"name": "atlas-keycloak"},
            "spec": {"ports": [{"name": "https-issuer", "port": 8443}]},
        },
        {
            "apiVersion": "apps/v1",
            "kind": "Deployment",
            "metadata": {"name": "atlas-mcp"},
            "spec": {
                "template": {
                    "spec": {
                        "containers": [
                            {
                                "name": "mcp",
                                "env": [
                                    {"name": "AURELIUS_ATLAS_MCP_RESOURCE_URL", "value": resource},
                                    {"name": "MCP_HOST_ENABLED", "value": mcp_host},
                                ],
                            }
                        ]
                    }
                }
            },
        },
    ]
    text = yaml.safe_dump_all(render, sort_keys=False)
    (state / "render-last.yaml").write_text(text)
    print(text, end="")
    sys.exit(0)
record({"argv": argv})
if words[:1] == ["list"]:
    print("[]")
elif words[:1] == ["get"]:
    print("{}")
elif words[:1] == ["status"]:
    sys.exit(0)
sys.exit(0)
'''

FAKE_KUBECTL = r'''#!__PYTHON__
"""A stand-in kubectl: answers enough for check mode without a cluster."""
import json, sys

argv = sys.argv[1:]
words, i = [], 0
while i < len(argv):
    if argv[i] in ("--context", "-n"):
        i += 2
        continue
    words.append(argv[i])
    i += 1

if words[:1] == ["version"]:
    if "--client" in words:
        print(json.dumps({"clientVersion": {"minor": "34"}}))
    else:
        print(json.dumps({"serverVersion": {"minor": "34"}}))
elif words[:1] == ["config"]:
    pass
elif words[:1] == ["get"] and "--raw" in words:
    pass
elif words[:1] == ["get"]:
    if "-o" in words and "json" in words:
        print("{}")
    else:
        print("")
elif words[:1] in (["rollout"], ["wait"], ["exec"], ["diff"], ["patch"], ["create"]):
    pass
sys.exit(0)
'''

FAKE_AZ = r'''#!__PYTHON__
"""A stand-in az: answers the read-only preflight calls."""
import sys

argv = sys.argv[1:]
text = " ".join(argv)
if "public-ip" in text:
    print("203.0.113.10")
elif "nodeResourceGroup" in text:
    print("node-rg")
elif "podCidr" in text:
    print("10.244.0.0/16")
elif "location" in text:
    print("eastus")
elif "version" in text and "aks" in text:
    print("1.34.0")
sys.exit(0)
'''

FAKE_CMD = r'''#!__PYTHON__
"""A stand-in command: exit successfully without touching the network."""
import sys

if "dig" in sys.argv[0]:
    print("203.0.113.10")
sys.exit(0)
'''


class FakeCommands:
    """The stand-in tools: their state and the recorded Helm calls."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.bin = root / "bin"
        self.bin.mkdir()
        for name, body in (
            ("helm", FAKE_HELM),
            ("kubectl", FAKE_KUBECTL),
            ("az", FAKE_AZ),
            ("dig", FAKE_CMD),
            ("curl", FAKE_CMD),
        ):
            path = self.bin / name
            path.write_text(body.replace("__PYTHON__", PYTHON))
            path.chmod(0o755)
        python = self.bin / "python3"
        python.symlink_to(PYTHON)

    def env(self) -> dict[str, str]:
        """The script's environment with the fake commands first on PATH."""
        return {
            **os.environ,
            "PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}",
            "FAKE_AKS_STATE": str(self.root),
        }

    def run(self, *args: str) -> subprocess.CompletedProcess[str]:
        """Run deploy-aks.sh to its end with the supplied arguments."""
        return subprocess.run(  # noqa: S603 - the repository's own script
            [BASH, str(SCRIPT), *args],
            env=self.env(),
            cwd=WORKSPACE,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )

    def helm_calls(self) -> list[dict[str, Any]]:
        """Every Helm invocation the fake recorded, in order."""
        path = self.root / "helm-calls.jsonl"
        if not path.exists():
            return []
        return [json.loads(line) for line in path.read_text().splitlines()]

    def overlay_last(self) -> str:
        """The values overlay the fake Helm was last asked to render."""
        overlays = sorted(self.root.glob("overlay-*.yaml"), key=lambda p: int(p.stem.removeprefix("overlay-")))
        assert overlays, "the fake Helm was not asked to render an overlay"
        return overlays[-1].read_text()

    def render_last(self) -> list[dict[str, Any]]:
        """The documents from the last fake Helm render."""
        path = self.root / "render-last.yaml"
        assert path.exists(), "the fake Helm wrote no render"
        return [doc for doc in yaml.safe_load_all(path.read_text()) if doc]


def _settings(
    tmp_path: Path,
    *,
    mcp_resource_url: str | None = None,
    mcp_host_enabled: str | None = None,
) -> Path:
    """The AKS example as a settings file, optionally overriding the two MCP knobs."""
    text = AKS_EXAMPLE.read_text()
    if mcp_resource_url is not None:
        text = text.replace(
            "MCP_RESOURCE_URL=https://mcp.azure.aurelius-atlas.com/",
            f"MCP_RESOURCE_URL={mcp_resource_url}",
        )
    if mcp_host_enabled is not None:
        text = text.replace("MCP_HOST_ENABLED=true", f"MCP_HOST_ENABLED={mcp_host_enabled}")
    text += "\nPOD_CIDR=10.244.0.0/16\nDNS_RESOLVER=10.96.0.10\n"
    settings = tmp_path / "aks.env"
    settings.write_text(text)
    return settings


def _render_env(docs: list[dict[str, Any]]) -> dict[str, Any]:
    deployment = next(d for d in docs if d["kind"] == "Deployment" and d["metadata"]["name"] == "atlas-mcp")
    env = deployment["spec"]["template"]["spec"]["containers"][0]["env"]
    return {entry["name"]: entry.get("value") for entry in env}


@pytest.mark.covers(rules=["MCP-41", "MCP-42"])
def test__aks_example_carries_the_required_mcp_resource_placeholder_and_host_opt_in() -> None:
    """aks.env.example labels the non-production placeholder and selects the dedicated host."""
    text = AKS_EXAMPLE.read_text()
    assert "MCP_RESOURCE_URL=https://mcp.azure.aurelius-atlas.com/" in text
    assert "MCP_HOST_ENABLED=true" in text
    assert "non-production placeholder" in text.lower()
    assert "replace it" in text.lower()
    assert "never derives it from DOMAIN" in text
    assert "DOMAIN=azure.aurelius-atlas.com" in text


@pytest.mark.covers(rules=["MCP-41", "MCP-42"])
def test__deploy_aks_writes_the_dedicated_root_resource_url_verbatim(tmp_path: Path) -> None:
    """The dedicated-root setting reaches overwrite and the fake Helm render verbatim."""
    fake = FakeCommands(tmp_path)
    settings = _settings(tmp_path)
    result = fake.run("check", str(settings))
    assert result.returncode == 0, result.stderr

    overlay = yaml.safe_load(fake.overlay_last())
    assert overlay["global"]["hosts"]["mcp"]["enabled"] is True
    assert overlay["atlas-mcp"]["resourceUrl"] == "https://mcp.azure.aurelius-atlas.com/"
    env = _render_env(fake.render_last())
    assert env["AURELIUS_ATLAS_MCP_RESOURCE_URL"] == "https://mcp.azure.aurelius-atlas.com/"
    assert env["MCP_HOST_ENABLED"] is True


@pytest.mark.covers(rules=["MCP-41", "MCP-42"])
def test__deploy_aks_writes_an_explicit_legacy_mcp_override_with_host_disabled(tmp_path: Path) -> None:
    """A legacy /mcp URL is copied verbatim while the dedicated host stays off."""
    fake = FakeCommands(tmp_path)
    legacy = "https://app.azure.aurelius-atlas.com/mcp"
    settings = _settings(tmp_path, mcp_resource_url=legacy, mcp_host_enabled="false")
    result = fake.run("check", str(settings))
    assert result.returncode == 0, result.stderr

    overlay = yaml.safe_load(fake.overlay_last())
    assert overlay["global"]["hosts"]["mcp"]["enabled"] is False
    assert overlay["atlas-mcp"]["resourceUrl"] == legacy
    env = _render_env(fake.render_last())
    assert env["AURELIUS_ATLAS_MCP_RESOURCE_URL"] == legacy
    assert env["MCP_HOST_ENABLED"] is False


@pytest.mark.covers(rules=["MCP-41", "MCP-42"])
def test__deploy_aks_never_derives_the_resource_url_from_domain(tmp_path: Path) -> None:
    """A supplied full URL different from mcp.<DOMAIN> is preserved, not rewritten."""
    fake = FakeCommands(tmp_path)
    supplied = "https://mcp.other.example/"
    settings = _settings(tmp_path, mcp_resource_url=supplied, mcp_host_enabled="true")
    result = fake.run("check", str(settings))
    assert result.returncode == 0, result.stderr

    overlay = yaml.safe_load(fake.overlay_last())
    assert overlay["global"]["domain"] == "azure.aurelius-atlas.com"
    assert overlay["atlas-mcp"]["resourceUrl"] == supplied
    env = _render_env(fake.render_last())
    assert env["AURELIUS_ATLAS_MCP_RESOURCE_URL"] == supplied


@pytest.mark.covers(rules=["MCP-41", "MCP-42"])
@pytest.mark.parametrize("mode", ["missing", "empty"])
def test__deploy_aks_requires_mcp_resource_url_before_render(tmp_path: Path, mode: str) -> None:
    """Missing or empty MCP_RESOURCE_URL fails before Helm is called, with no DOMAIN fallback."""
    fake = FakeCommands(tmp_path)
    settings = _settings(tmp_path)
    text = settings.read_text()
    if mode == "missing":
        text = text.replace("MCP_RESOURCE_URL=https://mcp.azure.aurelius-atlas.com/\n", "")
    else:
        text = text.replace(
            "MCP_RESOURCE_URL=https://mcp.azure.aurelius-atlas.com/",
            "MCP_RESOURCE_URL=",
        )
    settings.write_text(text)

    result = fake.run("check", str(settings))
    assert result.returncode != 0
    assert "MCP_RESOURCE_URL" in result.stderr
    assert fake.helm_calls() == []
