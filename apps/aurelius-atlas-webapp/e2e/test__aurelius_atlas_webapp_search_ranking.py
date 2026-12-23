"""E2E: an admin tunes the tenant's search ranking in the admin menu (16.9b, RKW-01, RKW-03, RKW-06, RKW-07).

The writer (who holds ``atlas-admin``) opens the Search ranking tab, sees the tiers named after their types,
raises the quality tier's multiplier, saves, finds it stored after a reload, and resets to the defaults. The
reader (``atlas-read`` only) is sent away from the page. The scenario rides the served stack (browser ->
nginx -> server) and puts back whatever factors the tenant held before it ran (DD-223).
"""

import re
from urllib.parse import urljoin

import pytest
from conftest import _goto_app
from playwright.sync_api import Page, expect

RANKING = "/api/aurelius/v1/search/ranking"


def _quality_multiplier(page: Page):  # noqa: ANN202 - a Playwright locator
    """The quality tier's multiplier field: tier 4 (RKW-03)."""
    return page.locator('[data-ranking-field="tier.4"] input[type=number]')


# impact=major, likelihood=medium (the only end-to-end proof that the tab stores
# and resets the factors; the form's rules are covered by component tests)
@pytest.mark.high
@pytest.mark.covers(rules=["RKW-01", "RKW-03", "RKW-06", "RKW-07"])
def test__an_admin_tunes_and_resets_the_search_ranking(authenticated: Page, root_url: str, user_token: str) -> None:
    """Raise the quality tier, save, find it stored after a reload, then reset to the defaults."""
    page = authenticated
    headers = {"authorization": f"Bearer {user_token}"}
    before = page.request.get(urljoin(root_url, RANKING), headers=headers).json()

    try:
        _goto_app(page, urljoin(root_url, "/en-US/admin/search-ranking"))
        expect(page.locator("nav[role=tablist] a[role=tab]", has_text="Search ranking")).to_have_attribute(
            "aria-selected", "true"
        )
        expect(page.locator('[data-ranking-field="tier.1"] label')).to_have_text("Data Entity, Dataset")
        expect(page.locator('[data-ranking-field="tier.4"] label')).to_contain_text("Data Quality")

        # RKW-06: save a changed multiplier; it is stored.
        _quality_multiplier(page).fill("0.2")
        page.get_by_role("button", name="Save").click()
        expect(page.get_by_role("status").filter(has_text="within 30 seconds")).to_be_visible()
        page.reload()
        expect(_quality_multiplier(page)).to_have_value("0.2")

        # RKW-07: reset to the defaults, after the confirmation.
        page.get_by_role("button", name="Reset to defaults").click()
        dialog = page.locator("dialog.aurelius-modal")
        dialog.locator("footer button", has_text="Reset to defaults").click()
        expect(_quality_multiplier(page)).to_have_value(str(before["defaults"]["tierMultipliers"]["4"]))
    finally:
        if before["factors"] == before["defaults"]:
            page.request.delete(urljoin(root_url, RANKING), headers=headers)
        else:
            page.request.put(urljoin(root_url, RANKING), headers=headers, data=before["factors"])


# impact=major, likelihood=low (the gate shares the admin gates' reading)
@pytest.mark.high
@pytest.mark.covers(rules=["RKW-01"])
def test__a_reader_gets_no_search_ranking_tab(reader_authenticated: Page, root_url: str) -> None:
    """Without ``atlas-admin`` a deep link to the Search ranking tab lands on the search page."""
    page = reader_authenticated
    _goto_app(page, urljoin(root_url, "/en-US/admin/search-ranking"))
    expect(page).to_have_url(re.compile(r"/en-US/search/browse"))
