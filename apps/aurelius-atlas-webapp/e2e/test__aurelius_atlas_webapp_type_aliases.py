"""E2E: an admin manages the tenant's curated type alias vocabulary (7.73, TAL-07..TAL-09).

The writer (who holds ``atlas-aliases``) opens the admin panel's Type aliases tab, adds an alias, sees it
offered in the entity editor's Type alias field, saves an entity with it, and removes the alias. The reader
(``atlas-read`` only) gets no Type aliases tab and is sent away from the page. The scenario rides the served
stack (browser -> nginx -> server), names everything with a run word, and cleans up after itself (DD-223).
"""

import re
import secrets
from urllib.parse import urljoin

import pytest
from conftest import _goto_app
from playwright.sync_api import Page, expect
from test__aurelius_atlas_webapp import _delete_entity, _open_editor_from_details, _seed_entities


def _open_admin_type_aliases(page: Page) -> None:
    """Follow the Admin link to the admin panel's Type aliases tab (TAL-07)."""
    page.locator(".navbar-item.has-dropdown > .navbar-link").hover()
    page.locator(".navbar-dropdown a.aurelius-admin-link").click()
    expect(page).to_have_url(re.compile(r"/en-US/admin/classifications$"))
    page.locator("nav[role=tablist] a[role=tab]", has_text="Type aliases").click()
    expect(page).to_have_url(re.compile(r"/en-US/admin/type-aliases$"))


# impact=major, likelihood=medium (the only end-to-end proof of alias writes and
# the editor picker; the route and store are covered by component tests)
@pytest.mark.high
@pytest.mark.covers(rules=["TAL-07", "TAL-08", "TAL-09"])
def test__an_admin_manages_type_aliases_and_the_editor_offers_them(
    authenticated: Page, root_url: str, user_token: str
) -> None:
    """Add an alias, see it offered in the editor, save an entity with it, and remove the alias."""
    page = authenticated
    run = secrets.token_hex(4)
    alias = f"Zz{run} Topic"
    guid = _seed_entities(page, root_url, user_token, "m4i_data_entity", [f"zz{run}aliased"])["-0"]

    try:
        _goto_app(page, urljoin(root_url, "/en-US/search/browse"))
        _open_admin_type_aliases(page)

        # TAL-10: create the alias through the editor modal and see its row.
        page.get_by_role("button", name="New type alias").click()
        dialog = page.locator("dialog.aurelius-modal", has=page.locator("#type-alias-name"))
        dialog.locator("aurelius-atlas-ui-select select").select_option(label="Data Entity")
        dialog.locator("#type-alias-name").fill(alias)
        dialog.locator("[modal-footer] button", has_text="Save").click()
        expect(dialog).to_be_hidden()
        expect(page.locator(f'td[data-type-alias="{alias}"]')).to_be_visible()

        # TAL-09: the editor's Type alias field offers the alias.
        _open_editor_from_details(page, root_url, guid)
        drawer = page.locator(".aurelius-modal")
        alias_select = drawer.locator('[data-field="typeAlias"] select')
        expect(alias_select).to_be_visible()
        expect(alias_select.locator("option", has_text=alias)).to_have_count(1)
        alias_select.select_option(label=alias)
        drawer.locator("button.aurelius-editor-save").click()
        expect(page).to_have_url(re.compile(rf"/en-US/search/details/{guid}$"))

        # TAL-10: edit the alias through the editor modal, then delete it.
        _goto_app(page, urljoin(root_url, "/en-US/admin/type-aliases"))
        page.locator(f'td[data-type-alias="{alias}"] button.aurelius-type-alias-link').click()
        dialog = page.locator("dialog.aurelius-modal", has=page.locator("#type-alias-name"))
        expect(dialog.locator("#type-alias-name")).to_have_value(alias)
        dialog.locator("#type-alias-name").fill(f"{alias} Renamed")
        dialog.locator("[modal-footer] button", has_text="Save").click()
        expect(dialog).to_be_hidden()
        expect(page.locator(f'td[data-type-alias="{alias} Renamed"]')).to_be_visible()

        page.locator(f'td[data-type-alias="{alias} Renamed"] button.aurelius-type-alias-link').click()
        dialog = page.locator("dialog.aurelius-modal", has=page.locator("#type-alias-name"))
        del_button = dialog.locator("button.aurelius-type-alias-delete")
        del_button.dispatch_event("pointerdown")
        page.wait_for_timeout(3500)
        del_button.dispatch_event("pointerup")
        expect(page.locator(f'td[data-type-alias="{alias} Renamed"]')).to_have_count(0)
    finally:
        _delete_entity(page, root_url, user_token, guid)
        listed = page.request.get(
            urljoin(root_url, "/api/aurelius/v1/type-aliases"),
            headers={"authorization": f"Bearer {user_token}"},
        )
        for entry in listed.json().get("aliases", []):
            if entry.get("alias") in {alias, f"{alias} Renamed"}:
                page.request.delete(
                    urljoin(root_url, f"/api/aurelius/v1/type-aliases/{entry['guid']}"),
                    headers={"authorization": f"Bearer {user_token}"},
                )


# impact=major, likelihood=low (the gate shares the write gate's reading)
@pytest.mark.high
@pytest.mark.covers(rules=["TAL-07"])
def test__a_reader_gets_no_type_aliases_tab(reader_authenticated: Page, root_url: str) -> None:
    """Without ``atlas-aliases`` there is no Type aliases tab, and a deep link lands on the search page."""
    page = reader_authenticated
    _goto_app(page, urljoin(root_url, "/en-US/search/browse"))
    expect(page.locator(".aurelius-admin-link")).to_have_count(0)

    _goto_app(page, urljoin(root_url, "/en-US/admin/type-aliases"))
    expect(page).to_have_url(re.compile(r"/en-US/search/browse"))
