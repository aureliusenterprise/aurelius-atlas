r"""Capture the user guide's screenshots from a running Aurelius Atlas install.

Signs in with up to three accounts of one tenant and saves each scene as a 1280x720 PNG in
``docs/assets/user-guide/``. The scenes walk the ``sample_data`` catalogue, so the tenant must hold it.

The passwords arrive only through the environment; nothing is written but the images::

    SHOT_READER_USER=demo_scientist SHOT_READER_PASSWORD=... \
    SHOT_STEWARD_USER=demo_steward SHOT_STEWARD_PASSWORD=... \
    SHOT_ADMIN_USER=demo_atlas SHOT_ADMIN_PASSWORD=... \
    python tools/docs_screenshots.py

Optional: ``SHOT_BASE_URL`` (default ``https://azure.aurelius-atlas.com``), ``SHOT_TENANT`` (default
``demo``, chosen when Keycloak asks which organization), ``SHOT_OUT`` (default ``docs/assets/user-guide``),
and ``SHOT_ONLY`` (comma-separated scene names). An account left unset skips its scenes. A scene that
fails is reported and the run goes on; the exit code counts the failures.
"""

from __future__ import annotations

import os
import re
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from playwright.sync_api import Browser, Page, ViewportSize, sync_playwright

VIEWPORT: ViewportSize = {"width": 1280, "height": 720}
SAMPLE_DATASET = "NL1-HR-001"
QUALITY_RECORD = "HIER_ORGANIZATION"
MEANING_QUERY = "where do we keep employee addresses"
TIMEOUT_MS = 30_000


@dataclass(frozen=True)
class Account:
    """One sign-in, read from the environment."""

    username: str
    password: str


@dataclass(frozen=True)
class Run:
    """Where the install answers and where the images go."""

    base: str
    tenant: str
    out: Path
    only: frozenset[str]


def _account(role: str) -> Account | None:
    username = os.environ.get(f"SHOT_{role}_USER", "")
    password = os.environ.get(f"SHOT_{role}_PASSWORD", "")
    return Account(username, password) if username and password else None


def _sign_in(page: Page, run: Run, account: Account) -> None:
    """Pass Keycloak's form, the username-first variant included, and the organization picker."""
    page.goto(f"{run.base}/en-US/")
    page.locator("#username").wait_for(timeout=TIMEOUT_MS)
    page.locator("#username").fill(account.username)
    if not page.locator("#password").is_visible():
        page.locator("#kc-login").click()
        page.locator("#password").wait_for(timeout=TIMEOUT_MS)
    page.locator("#password").fill(account.password)
    page.locator("#kc-login").click()
    tenant = page.get_by_role("link", name=re.compile(f"^{re.escape(run.tenant)}$", re.IGNORECASE))
    button = page.get_by_role("button", name=re.compile(f"^{re.escape(run.tenant)}$", re.IGNORECASE))
    page.wait_for_url(re.compile(f"^{re.escape(run.base)}|/organization|/login-actions"), timeout=TIMEOUT_MS)
    if not page.url.startswith(run.base):
        (tenant if tenant.count() else button).first.click()
    page.wait_for_url(re.compile(f"^{re.escape(run.base)}"), timeout=TIMEOUT_MS)
    page.locator("nav.navbar").wait_for(state="visible", timeout=TIMEOUT_MS)
    page.wait_for_url(re.compile(r"^[^#]*$"), timeout=TIMEOUT_MS)


def _settle(page: Page) -> None:
    page.wait_for_load_state("networkidle", timeout=TIMEOUT_MS)
    page.wait_for_timeout(500)


def _open_record(page: Page, run: Run, name: str) -> str:
    """Search for a record by name, open it, and answer its guid."""
    page.goto(f"{run.base}/en-US/search/results?query={name}")
    page.get_by_role("link", name=name, exact=True).first.click()
    page.wait_for_url(re.compile(r"/search/details/"), timeout=TIMEOUT_MS)
    _settle(page)
    return page.url.rsplit("/details/", 1)[1].split("?")[0].split("(")[0]


def _shoot(page: Page, run: Run, name: str) -> None:
    _settle(page)
    page.screenshot(path=run.out / f"{name}.png")


def _landing(page: Page, run: Run) -> None:
    page.goto(f"{run.base}/en-US/search/browse")
    _shoot(page, run, "landing")


def _search_results(page: Page, run: Run) -> None:
    page.goto(f"{run.base}/en-US/search/results?query={SAMPLE_DATASET}")
    _shoot(page, run, "search-results")


def _search_meaning(page: Page, run: Run) -> None:
    page.goto(f"{run.base}/en-US/search/results?query={MEANING_QUERY}")
    _shoot(page, run, "search-meaning")


def _entity_details(page: Page, run: Run) -> None:
    _open_record(page, run, SAMPLE_DATASET)
    _shoot(page, run, "entity-details")


def _lineage(page: Page, run: Run) -> None:
    _open_record(page, run, SAMPLE_DATASET)
    page.locator("#lineage-model").scroll_into_view_if_needed()
    page.locator("#lineage-model svg").first.wait_for(timeout=TIMEOUT_MS)
    _shoot(page, run, "lineage-diagram")


def _quality(page: Page, run: Run) -> None:
    _open_record(page, run, QUALITY_RECORD)
    page.get_by_text("Data Quality Rules").first.scroll_into_view_if_needed()
    _shoot(page, run, "data-quality-box")


def _settings(page: Page, run: Run) -> None:
    page.goto(f"{run.base}/en-US/search/browse(drawer:settings)")
    _shoot(page, run, "settings-panel")


def _create_entity(page: Page, run: Run) -> None:
    page.goto(f"{run.base}/en-US/search/browse(editor:create)")
    _shoot(page, run, "create-entity")


def _history(page: Page, run: Run) -> None:
    guid = _open_record(page, run, SAMPLE_DATASET)
    page.goto(f"{run.base}/en-US/search/details/{guid}(editor:edit/{guid})")
    page.get_by_role("tab", name="History").click()
    _shoot(page, run, "history-tab")


def _rule_editor(page: Page, run: Run) -> None:
    page.goto(f"{run.base}/en-US/search/browse(editor:create/m4i_data_quality)")
    _shoot(page, run, "rule-editor")


def _search_ranking(page: Page, run: Run) -> None:
    page.goto(f"{run.base}/en-US/admin/search-ranking")
    _shoot(page, run, "admin-search-ranking")


def _type_aliases(page: Page, run: Run) -> None:
    page.goto(f"{run.base}/en-US/admin/type-aliases")
    _shoot(page, run, "admin-type-aliases")


Scene = Callable[[Page, Run], None]

SCENES: dict[str, tuple[Scene, ...]] = {
    "READER": (_landing, _search_results, _search_meaning, _entity_details, _lineage, _quality, _settings),
    "STEWARD": (_create_entity, _history, _rule_editor),
    "ADMIN": (_search_ranking, _type_aliases),
}


def _scene_name(scene: Scene) -> str:
    return scene.__name__.lstrip("_").replace("_", "-")


def _capture(browser: Browser, run: Run, role: str, account: Account) -> int:
    scenes = [s for s in SCENES[role] if not run.only or _scene_name(s) in run.only]
    if not scenes:
        return 0
    context = browser.new_context(viewport=VIEWPORT, locale="en-US")
    page = context.new_page()
    failures = 0
    try:
        _sign_in(page, run, account)
        print(f"{role.lower()}: signed in")
        for scene in scenes:
            try:
                scene(page, run)
                print(f"  {_scene_name(scene)}: saved")
            except Exception as error:  # noqa: BLE001 - one scene's failure must not stop the others
                failures += 1
                print(f"  {_scene_name(scene)}: FAILED {type(error).__name__}: {str(error).splitlines()[0]}")
    except Exception as error:  # noqa: BLE001 - report the sign-in failure and go on to the next account
        failures += len(scenes)
        print(f"{role.lower()}: sign-in FAILED {type(error).__name__}: {str(error).splitlines()[0]}")
    finally:
        context.close()
    return failures


def main() -> int:
    """Capture every scene whose account is set, and answer the number of failures."""
    run = Run(
        base=os.environ.get("SHOT_BASE_URL", "https://azure.aurelius-atlas.com").rstrip("/"),
        tenant=os.environ.get("SHOT_TENANT", "demo"),
        out=Path(os.environ.get("SHOT_OUT", "docs/assets/user-guide")),
        only=frozenset(n for n in os.environ.get("SHOT_ONLY", "").split(",") if n),
    )
    run.out.mkdir(parents=True, exist_ok=True)
    failures = 0
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            for role in SCENES:
                account = _account(role)
                if account is None:
                    print(f"{role.lower()}: SHOT_{role}_USER or SHOT_{role}_PASSWORD unset, scenes skipped")
                    continue
                failures += _capture(browser, run, role, account)
        finally:
            browser.close()
    return failures


if __name__ == "__main__":
    sys.exit(min(main(), 125))
