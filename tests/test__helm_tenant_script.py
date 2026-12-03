"""``helm/bin/tenant.sh``: the tenant command on a cluster, as a Job of the operators CronJob (15.8c).

The script runs against a stand-in ``kubectl`` on the ``PATH``: a small Python program that records each call
with what it read on stdin, and answers as the cluster would. It finds the CronJob, hands out a Job made from
it, applies the script's JSON patch locally as ``kubectl patch --local`` does, and reports the Job's state, log
and exit code from a scenario the test writes (TKS-08 to TKS-13).
"""

import json
import os
import re
import shutil
import signal
import subprocess
import time
from pathlib import Path
from typing import Any

import pytest
from conftest import WORKSPACE

SCRIPT = WORKSPACE / "helm/bin/tenant.sh"
BASH = shutil.which("bash") or "/bin/bash"
"""The script runs under bash by its full path."""
CRONJOB = "atlas-server-operators"
PASSWORDS_FILE = "/passwords/passwords.json"
POLICY = re.compile(r"^(?=.*[A-Z])(?=.*[a-z])(?=.*\d)(?=.*[^A-Za-z0-9]).{12,}$")
"""The production realm's password policy: length 12, upper, lower, digit, special character."""

FAKE_KUBECTL = r'''#!/usr/bin/env python3
"""A stand-in kubectl: records each call and answers from the scenario."""
import json, os, sys
from pathlib import Path

state = Path(os.environ["FAKE_KUBECTL_STATE"])
scenario = json.loads((state / "scenario.json").read_text())
argv = sys.argv[1:]
call = {"argv": argv}
words, i = [], 0
while i < len(argv):
    if argv[i] in ("--context", "-n"):
        i += 2
        continue
    words.append(argv[i])
    i += 1
reads_stdin = "-" in words or any(w.endswith("=/dev/stdin") for w in words)
if reads_stdin:
    call["stdin"] = sys.stdin.read()
with (state / "calls.jsonl").open("a") as calls:
    calls.write(json.dumps(call) + "\n")

def pointer(doc, path):
    parts = [p.replace("~1", "/").replace("~0", "~") for p in path.split("/")[1:]]
    for p in parts[:-1]:
        doc = doc[int(p)] if isinstance(doc, list) else doc[p]
    return doc, parts[-1]

def counter(name):
    f = state / name
    n = int(f.read_text()) if f.exists() else 0
    f.write_text(str(n + 1))
    return n

verb = words[0]
if verb == "get" and words[1] == "cronjob":
    print("\n".join(scenario["cronjobs"]))
elif verb == "create" and words[1] == "job":
    name = words[2]
    print(json.dumps({
        "apiVersion": "batch/v1", "kind": "Job", "metadata": {"name": name},
        "spec": {"backoffLimit": 1, "template": {"spec": {
            "restartPolicy": "Never",
            "containers": [{"name": "operators",
                            "command": ["python", "-m", "aurelius_atlas_server.provisioning", "operators"],
                            "volumeMounts": [{"name": "tls", "mountPath": "/etc/aurelius-atlas/tls"}]}],
            "volumes": [{"name": "tls", "secret": {"secretName": "atlas-server-tls"}}]}}},
    }))
elif verb == "patch":
    doc = json.loads(call["stdin"])
    for op in json.loads(argv[argv.index("-p") + 1]):
        parent, key = pointer(doc, op["path"])
        if isinstance(parent, list):
            if key == "-":
                parent.append(op["value"])
            else:
                parent[int(key)] = op["value"]
        else:
            parent[key] = op["value"]
    print(json.dumps(doc))
elif verb == "create" and words[1] == "-f":
    (state / "job.json").write_text(call["stdin"])
elif verb == "get" and words[1] == "job":
    states = scenario["states"]
    print(states[min(counter("polls"), len(states) - 1)], end="")
elif verb == "logs":
    print(scenario["logs"], end="")
elif verb == "get" and words[1] == "pods":
    print(scenario.get("exit_code", 0), end="")
sys.exit(0)
'''


class Cluster:
    """The stand-in cluster: its scenario, and what the script asked of it."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.bin = root / "bin"
        self.bin.mkdir()
        kubectl = self.bin / "kubectl"
        kubectl.write_text(FAKE_KUBECTL)
        kubectl.chmod(0o755)

    def scenario(self, **values: object) -> None:
        """Write what the cluster answers."""
        answers: dict[str, object] = {"cronjobs": [CRONJOB], "states": ["/", "1/"], "logs": "", "exit_code": 0}
        answers.update(values)
        (self.root / "scenario.json").write_text(json.dumps(answers))

    def env(self) -> dict[str, str]:
        """The script's environment: the stand-in first on the PATH, a fast poll."""
        return {
            **os.environ,
            "PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}",
            "FAKE_KUBECTL_STATE": str(self.root),
            "TENANT_SCRIPT_POLL": "0.1",
        }

    def run(self, *args: str) -> subprocess.CompletedProcess[str]:
        """Run the script to its end."""
        return subprocess.run(  # noqa: S603 - the repository's own script
            [BASH, str(SCRIPT), *args], env=self.env(), capture_output=True, text=True, timeout=60, check=False
        )

    def calls(self) -> list[dict[str, Any]]:
        """Each kubectl call, in order."""
        path = self.root / "calls.jsonl"
        if not path.exists():
            return []
        return [json.loads(line) for line in path.read_text().splitlines()]

    def verbs(self) -> list[list[str]]:
        """Each call's words without the context and namespace flags."""
        out = []
        for call in self.calls():
            argv, words, i = call["argv"], [], 0
            while i < len(argv):
                if argv[i] in ("--context", "-n"):
                    i += 2
                    continue
                words.append(argv[i])
                i += 1
            out.append(words)
        return out

    def job(self) -> dict[str, Any]:
        """The Job the script made."""
        return json.loads((self.root / "job.json").read_text())

    def secret_passwords(self) -> dict[str, str]:
        """The passwords the Secret was made with, from the stdin of its create call."""
        for call, words in zip(self.calls(), self.verbs(), strict=True):
            if words[:3] == ["create", "secret", "generic"]:
                return json.loads(call["stdin"])
        return {}

    def polls(self) -> int:
        """How often the script asked for the Job's state."""
        path = self.root / "polls"
        return int(path.read_text()) if path.exists() else 0

    def deleted(self) -> set[str]:
        """The kinds the script deleted: job, secret."""
        return {w[1] for w in self.verbs() if w[0] == "delete"}


@pytest.fixture
def cluster(tmp_path: Path) -> Cluster:
    """A stand-in cluster with a release whose tenancy is on."""
    c = Cluster(tmp_path)
    c.scenario()
    return c


def _container(job: dict[str, Any]) -> dict[str, Any]:
    return job["spec"]["template"]["spec"]["containers"][0]


@pytest.mark.covers(rules=["TKS-08"])
def test__no_argument_prints_the_usage_and_exits_2(cluster: Cluster) -> None:
    """Without a command the script shows its usage and asks nothing of the cluster."""
    result = cluster.run()
    assert result.returncode == 2
    assert "Usage: helm/bin/tenant.sh" in result.stdout
    assert "add <tenant>" in result.stdout
    assert cluster.calls() == []


@pytest.mark.covers(rules=["TKS-08"])
def test__context_and_namespace_reach_every_call(cluster: Cluster) -> None:
    """-n and --context go on every kubectl call that talks to the cluster."""
    cluster.scenario(logs="demo\tactive\ttrusts operators\t-\n")
    assert cluster.run("-n", "atlas", "--context", "aks", "list").returncode == 0
    for call in cluster.calls():
        argv = call["argv"]
        assert argv[argv.index("--context") + 1] == "aks"
        assert argv[argv.index("-n") + 1] == "atlas"


@pytest.mark.covers(rules=["TKS-08"])
def test__the_script_sets_passwords_from_itself(cluster: Cluster) -> None:
    """A --passwords-from of the caller is refused before the cluster is asked anything."""
    result = cluster.run("add", "demo", "--passwords-from", "passwords.json")
    assert result.returncode == 2
    assert "--passwords-from" in result.stderr
    assert cluster.calls() == []


@pytest.mark.covers(rules=["TKS-09"])
def test__no_operators_cronjob_makes_nothing(cluster: Cluster) -> None:
    """Without the release's operators CronJob, as with tenancy off, the script says so and makes nothing."""
    cluster.scenario(cronjobs=["atlas-server-backup"])
    result = cluster.run("-r", "atlas", "list")
    assert result.returncode == 1
    assert "tenancy" in result.stderr
    assert [w[0] for w in cluster.verbs()] == ["get"]
    selector = cluster.verbs()[0][cluster.verbs()[0].index("-l") + 1]
    assert selector == "app.kubernetes.io/name=atlas-server,app.kubernetes.io/instance=atlas"


@pytest.mark.covers(rules=["TKS-10", "TKS-13"])
def test__list_runs_once_as_a_job_of_the_cronjob(cluster: Cluster) -> None:
    """A command with no people runs as given, once, with no Secret; the Job goes afterwards."""
    cluster.scenario(logs="demo\tactive\ttrusts operators\tsample_data\n")
    result = cluster.run("list")
    assert result.returncode == 0
    assert cluster.polls() == 2, "the script must wait until the Job has ended"
    assert "demo\tactive" in result.stdout
    create = next(w for w in cluster.verbs() if w[:2] == ["create", "job"])
    assert f"--from=cronjob/{CRONJOB}" in create
    job = cluster.job()
    assert _container(job)["command"] == ["python", "-m", "aurelius_atlas_server.provisioning", "list"]
    assert job["spec"]["backoffLimit"] == 0
    assert [v["name"] for v in job["spec"]["template"]["spec"]["volumes"]] == ["tls"]
    assert not any(w[:2] == ["create", "secret"] for w in cluster.verbs())
    assert cluster.deleted() == {"job"}


@pytest.mark.covers(rules=["TKS-13"])
@pytest.mark.parametrize(
    "args",
    [
        ("samples",),
        ("user", "demo", "remove", "alice"),
        ("admin", "demo", "add", "alice"),
        ("trust", "demo", "off"),
        ("remove", "demo"),
    ],
)
def test__other_commands_pass_through_without_a_secret(cluster: Cluster, args: tuple[str, ...]) -> None:
    """Every command but add and user add reaches the command as it is, with no Secret."""
    assert cluster.run(*args).returncode == 0
    assert _container(cluster.job())["command"][3:] == list(args)
    assert not any(w[:2] == ["create", "secret"] for w in cluster.verbs())


@pytest.mark.covers(rules=["TKS-11", "TKS-12"])
def test__add_hands_the_passwords_in_a_secret_and_prints_the_made_ones(cluster: Cluster) -> None:
    """Add --users all: three passwords in the Secret, the command reads them, the made ones print here alone."""
    cluster.scenario(
        logs=(
            "Tenant demo: sample_data\n"
            "  demo_atlas (atlas): made\n"
            "  demo_steward (steward): made\n"
            "  demo_scientist (scientist): existed, password unchanged\n"
        )
    )
    result = cluster.run("add", "demo", "--sample", "sample_data", "--users", "all")
    assert result.returncode == 0

    passwords = cluster.secret_passwords()
    assert set(passwords) == {"demo_atlas", "demo_steward", "demo_scientist"}
    assert all(POLICY.match(p) for p in passwords.values())
    assert len(set(passwords.values())) == 3

    container = _container(cluster.job())
    assert container["command"][3:] == [
        "add", "demo", "--sample", "sample_data", "--users", "all", "--passwords-from", PASSWORDS_FILE
    ]  # fmt: skip
    secret_name = cluster.job()["metadata"]["name"]
    volumes = cluster.job()["spec"]["template"]["spec"]["volumes"]
    assert {"name": "passwords", "secret": {"secretName": secret_name}} in volumes
    assert {"name": "passwords", "mountPath": "/passwords", "readOnly": True} in container["volumeMounts"]

    assert passwords["demo_atlas"] in result.stdout
    assert passwords["demo_steward"] in result.stdout
    assert passwords["demo_scientist"] not in result.stdout
    for call in cluster.calls():
        assert not any(p in " ".join(call["argv"]) for p in passwords.values())
    assert cluster.deleted() == {"job", "secret"}


@pytest.mark.covers(rules=["TKS-11"])
def test__add_without_all_makes_only_the_administrator(cluster: Cluster) -> None:
    """Without --users all the command may make <tenant>_atlas alone, so only its password is made."""
    cluster.scenario(logs="Tenant acme\n  acme_atlas (atlas): made\n")
    result = cluster.run("add", "acme")
    assert result.returncode == 0
    assert set(cluster.secret_passwords()) == {"acme_atlas"}
    assert cluster.secret_passwords()["acme_atlas"] in result.stdout


@pytest.mark.covers(rules=["TKS-11"])
def test__user_add_hands_in_that_user_alone(cluster: Cluster) -> None:
    """User <tenant> add <name>: one password, for the person named."""
    cluster.scenario(logs="Tenant demo\n  alice (steward): made\n")
    result = cluster.run("user", "demo", "add", "alice", "--role", "steward")
    assert result.returncode == 0
    assert set(cluster.secret_passwords()) == {"alice"}
    assert _container(cluster.job())["command"][-2:] == ["--passwords-from", PASSWORDS_FILE]
    assert cluster.secret_passwords()["alice"] in result.stdout


@pytest.mark.covers(rules=["TKS-10", "TKS-12"])
def test__a_failed_command_exits_with_its_code_and_cleans_up(cluster: Cluster) -> None:
    """A failed Job: its output printed, the command's exit code returned, no password shown, both deleted."""
    cluster.scenario(states=["/", "/1"], logs="no sample nope: the sample folder holds small\n", exit_code=3)
    result = cluster.run("add", "demo", "--sample", "nope")
    assert result.returncode == 3
    assert cluster.polls() == 2, "the script must wait until the Job has ended"
    assert "no sample nope" in result.stdout
    assert cluster.secret_passwords()["demo_atlas"] not in result.stdout
    assert cluster.deleted() == {"job", "secret"}


@pytest.mark.covers(rules=["TKS-10", "TKS-12"])
def test__an_interruption_deletes_the_job_and_the_secret(cluster: Cluster) -> None:
    """Ctrl-C while the Job runs still deletes the Job and the Secret."""
    cluster.scenario(states=["/"])
    process = subprocess.Popen(  # noqa: S603 - the repository's own script
        [BASH, str(SCRIPT), "add", "demo"],
        env=cluster.env(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    deadline = time.monotonic() + 30
    while not (cluster.root / "polls").exists():
        assert time.monotonic() < deadline, "the script never started waiting for its Job"
        time.sleep(0.05)
    process.send_signal(signal.SIGINT)
    stdout, _ = process.communicate(timeout=30)
    assert process.returncode == 130
    assert cluster.deleted() == {"job", "secret"}
    assert cluster.secret_passwords()["demo_atlas"] not in stdout
