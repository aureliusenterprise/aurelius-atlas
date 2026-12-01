"""The CI secret boundary (FND-014, increment 23.1).

The self-hosted build pool used to hand every pull request the age key that
decrypts all the repository's ``.env.enc`` files, before a human read the diff.
That is the trust boundary finding FND-014 names. The fix puts the key behind a
GitHub environment whose required reviewer is a person, and keeps every
key-free check automatic.

This suite is the offline gate CIP-07 asks for. It reads the workflow YAML and
proves the boundary without running a build: no job that holds the key runs
against code a reviewer has not approved. CIP-08 (DD-947) widens the same
boundary from the age key to every job that reads a stored ``secrets.*`` value.
It never touches a secret, a runner, or the network. The rules it names are in
``specs/23-1-ci-least-privilege/spec.md``.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Final

import pytest
import yaml
from conftest import WORKSPACE

CI: Final = WORKSPACE / ".github/workflows/ci.yaml"
SCAN: Final = WORKSPACE / ".github/workflows/scan.yaml"
ROTATE: Final = WORKSPACE / ".github/workflows/rotate-keys.yaml"

GATE_JOB: Final = "approve-secrets"
ENVIRONMENT: Final = "ci-secrets"
AGE_KEY: Final = "SOPS_AGE_KEY"
SAME_REPO: Final = "github.event.pull_request.head.repo.full_name == github.repository"


def _load(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text())


def _jobs(path: Path) -> dict[str, dict[str, Any]]:
    return _load(path)["jobs"]


def _on_block(workflow: dict[str, Any]) -> dict[str, Any]:
    """The trigger block. YAML 1.1 parses the key ``on`` as the boolean ``True``."""
    for name in (True, "on"):
        for key, value in workflow.items():
            if key == name:
                return value
    msg = "workflow has no 'on' trigger block"
    raise KeyError(msg)


def _holds_age_key(job: dict[str, Any]) -> bool:
    """True when one of the job's steps passes the age key in its ``env``."""
    return any(AGE_KEY in str(step.get("env", {})) for step in job.get("steps", []) if isinstance(step, dict))


def _reads_stored_secret(job: dict[str, Any]) -> bool:
    """True when a step reads a repository secret through ``secrets.<NAME>``.

    ``secrets.*`` is the whole set of values a maintainer stored for the repo or
    environment: the age key, the Docker and Sonar credentials, and the Chromatic
    token. ``github.token`` and ``github.actor`` are deliberately NOT matched -
    they are the run's ephemeral token, which GitHub injects on every job and no
    gate can withhold, so they are not part of the boundary.
    """
    for step in job.get("steps", []):
        if not isinstance(step, dict):
            continue
        for field in ("env", "with"):
            if "secrets." in str(step.get(field, {})):
                return True
    return False


def _needs_of(job: dict[str, Any]) -> list[str]:
    needs = job.get("needs")
    return [needs] if isinstance(needs, str) else list(needs or [])


def _has_direct_gate(jobs: dict[str, dict[str, Any]], job_id: str, seen: set[str]) -> bool:
    """True when ``job_id`` needs the gate, or needs a job that is itself gate-guarded.

    A job that waits on the gate holds until a reviewer approves. A job that
    needs such a job is therefore held through it, so the boundary may be
    satisfied by a transitive ``needs`` chain, not only by naming the gate
    itself. ``seen`` stops the walk if a dependency cycle ever appears.
    """
    if job_id in seen:
        return False
    seen.add(job_id)
    if GATE_JOB in _needs_of(jobs[job_id]):
        return True
    return any(_has_direct_gate(jobs, needed, seen) for needed in _needs_of(jobs[job_id]))


def _waits_on_gate(job: dict[str, Any]) -> bool:
    """Direct dependency only: the job lists the gate and reads its result in ``if``."""
    return GATE_JOB in _needs_of(job) and f"needs.{GATE_JOB}.result" in str(job.get("if", ""))


def _jobs_holding_age_key(path: Path) -> set[str]:
    return {job_id for job_id, job in _jobs(path).items() if _holds_age_key(job)}


def _gate_condition_ok(job: dict[str, Any]) -> bool:
    """A job gated transitively skips when its direct gate-holder is skipped.

    A direct gate-holder reads ``needs.approve-secrets.result`` in its own ``if``.
    A job behind it inherits that behaviour only if it guards on the holder
    succeeding or skipping, which is what the ``if`` regex checks.
    """
    condition = str(job.get("if", ""))
    if GATE_JOB in _needs_of(job):
        return f"needs.{GATE_JOB}.result" in condition
    pattern = r"needs\.{job}\.result\s*==\s*'(?:success|skipped)'"
    return any(re.search(pattern.format(job=needed), condition) for needed in _needs_of(job))


def gate_guarded(jobs: dict[str, dict[str, Any]], job_id: str) -> bool:
    """True when the gate blocks this job, directly or through a job that waits on it."""
    return _has_direct_gate(jobs, job_id, set()) and _gate_condition_ok(jobs[job_id])


def _is_gated(jobs: dict[str, dict[str, Any]], job_id: str) -> bool:
    """A secret job is gated when the gate reaches it and the gate job declares the environment."""
    return gate_guarded(jobs, job_id) and jobs.get(GATE_JOB, {}).get("environment") == ENVIRONMENT


# The three key-holding steps the increment gates (spec, Scope). A fourth one
# appearing is a boundary regression, so the exact set is pinned, not "at least".
KEY_HOLDING_JOBS: Final = frozenset({"unit-tests", "e2e", "scan-sonar"})

# Every job that reads a repository secret, age key or not (spec CIP-08,
# DD-947). Chromatic holds no key but publishes with a stored token, so it
# belongs here: the gate guards every secret from unreviewed code.
SECRET_READING_JOBS: Final = frozenset({"unit-tests", "e2e", "scan-sonar", "chromatic"})


@pytest.mark.covers(rules=["CIP-01", "CIP-02", "CIP-04"])
def test__every_key_holding_job_waits_on_the_reviewer_gate() -> None:
    """The key reaches a job only past a human approval, and one approval covers the run."""
    jobs = _jobs(CI)
    key_jobs = _jobs_holding_age_key(CI)
    assert key_jobs == KEY_HOLDING_JOBS, f"unexpected key-holding jobs: {sorted(key_jobs)}"

    gate = jobs[GATE_JOB]
    assert gate.get("environment") == ENVIRONMENT, "the gate job must declare the required-reviewer environment"
    assert not _holds_age_key(gate), "the gate job releases the key, it never holds it itself"

    for job_id in key_jobs:
        job = jobs[job_id]
        assert gate_guarded(jobs, job_id), f"{job_id} holds the key without the {GATE_JOB} gate behind it"
        assert not job.get("environment"), (
            f"{job_id} must not carry its own environment: that would ask a reviewer to approve every job "
            "separately (CIP-04, one approval per run)"
        )

    gated = [job_id for job_id, job in jobs.items() if job.get("environment")]
    assert gated == [GATE_JOB], f"only the gate declares an environment, found {gated}"


@pytest.mark.covers(rules=["CIP-03"])
def test__key_free_checks_stay_automatic() -> None:
    """The cheap tree checks never wait for a reviewer and touch no secret.

    ``validate`` is the only fully key-free job left: pre-commit, the strict docs
    build, the chart render, and the tier ledger run on every pull request with
    no approval, reading at most the run's ephemeral ``github.token``. Chromatic
    is no longer in this set (CIP-08, DD-947): it reads a stored token, so it
    waits on the gate with the other secret-reading jobs.
    """
    jobs = _jobs(CI)
    for job_id in ("validate",):
        job = jobs[job_id]
        assert not _holds_age_key(job), f"{job_id} is a key-free job and must not hold the age key"
        assert not _reads_stored_secret(job), f"{job_id} is key-free and reads no repository secret"
        assert not job.get("environment"), f"{job_id} is key-free and must run with no approval"
        assert not gate_guarded(jobs, job_id), f"{job_id} is key-free and must stay automatic"


@pytest.mark.covers(rules=["CIP-08"])
def test__every_secret_reading_job_waits_on_the_gate() -> None:
    """Every job that reads a repository secret - not only the age key - clears the gate first.

    The finding is about the age key, but the same trust boundary covers the
    Docker credential and the Chromatic token: unreviewed pull-request code must
    not read any stored secret. The set is pinned, so a new secret-reading job
    that skips the gate fails here (DD-947).
    """
    jobs = _jobs(CI)
    readers = {job_id for job_id, job in jobs.items() if _reads_stored_secret(job)}
    assert readers == set(SECRET_READING_JOBS), f"secret-reading jobs changed: {sorted(readers)}"

    for job_id in readers:
        assert _is_gated(jobs, job_id), f"{job_id} reads a stored secret without waiting on the reviewer gate"
        assert not jobs[job_id].get("environment"), f"{job_id} must ride the gate job's environment, not its own"


@pytest.mark.covers(rules=["CIP-05"])
def test__fork_pull_requests_stay_locked_out() -> None:
    """A fork skips every pool job, so it never reaches the gate, the pool, or a secret (CHT-102)."""
    jobs = _jobs(CI)
    for job_id in ("validate", GATE_JOB, *sorted(KEY_HOLDING_JOBS), "chromatic"):
        condition = str(jobs[job_id].get("if", ""))
        assert SAME_REPO in condition, f"{job_id} lost the same-repo fork guard"


@pytest.mark.covers(rules=["CIP-06"])
def test__rotate_keys_keeps_the_key_and_stays_main_only() -> None:
    """The one job that must hold the key re-encrypts only code already merged to main (CIP-06)."""
    jobs = _jobs(ROTATE)
    key_jobs = {job_id for job_id, job in jobs.items() if _holds_age_key(job)}
    assert key_jobs, "rotate-keys.yaml must keep the age key, it is the job that rotates it"

    trigger = _on_block(_load(ROTATE))
    assert trigger["push"]["branches"] == ["main"], "rotate-keys must fire only on a push to main"
    for job_id in key_jobs:
        assert not jobs[job_id].get("environment"), "rotate-keys builds main and needs no reviewer gate"


@pytest.mark.covers(rules=["CIP-02"])
def test__weekly_scan_keeps_the_key_ungated() -> None:
    """The weekly scan builds only main from a schedule, so it holds the key with no approval."""
    jobs = _jobs(SCAN)
    key_jobs = {job_id for job_id, job in jobs.items() if _holds_age_key(job)}
    assert key_jobs, "scan.yaml is expected to hold the age key for the main branch suites"
    for job_id in key_jobs:
        assert not jobs[job_id].get("environment"), "the weekly main scan runs unattended, it is not gated"


@pytest.mark.covers(rules=["CIP-07"])
def test__no_age_key_job_is_ungated_in_ci() -> None:
    """The finding's literal gate: no job in ci.yaml holds the key without the reviewer gate behind it."""
    jobs = _jobs(CI)
    ungated = [job_id for job_id in _jobs_holding_age_key(CI) if not _is_gated(jobs, job_id)]
    assert not ungated, f"key-holding jobs with no reviewer gate: {ungated}"
