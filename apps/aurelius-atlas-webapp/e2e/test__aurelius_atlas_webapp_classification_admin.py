"""E2E: an admin creates, renames, and deletes a classification (7.66, CLD-03..CLD-10).

The writer (who holds ``atlas-types``) reaches the Classifications page from the Admin menu (7.70), creates a
classification with an English and a Dutch name, sees each on a tagged entity's chip in its own build, renames
it and sees the new name, cannot delete it while the entity carries it, and deletes it once the tag is gone. The
reader (``atlas-read`` only) gets no Admin button and is sent away from the page. The scenario rides the served
stack (browser -> nginx -> server), names everything with a run word, and cleans up after itself (DD-223).
"""

import re
import secrets
import time
from urllib.parse import urljoin

import pytest
from conftest import _goto_app
from playwright.sync_api import Locator, Page, expect
from test__aurelius_atlas_webapp import (
    _delete_entity,
    _open_editor_from_details,
    _seed_entities,
    _wait_entity_read,
)


def _open_menu_entry(page: Page) -> None:
    """Open the Admin menu left of the settings gear and follow its Classifications entry (ADN-01, ADN-03)."""
    admin = page.locator(".aurelius-navbar-utility .aurelius-admin-trigger")
    admin.click()
    expect(admin).to_have_attribute("aria-expanded", "true")
    page.locator("#aurelius-admin-panel a.dropdown-item", has_text="Classifications").click()
    # ADN-04: following the entry closes the panel over the page it opens.
    expect(admin).to_have_attribute("aria-expanded", "false")


def _tag_in_editor(page: Page, root_url: str, guid: str, typed: str, shown: str) -> None:
    """Tag the entity through its editor: type, pick the option that shows ``shown``, and save (CLD-16, CLD-17)."""
    _open_editor_from_details(page, root_url, guid)
    drawer = page.locator(".aurelius-modal")
    drawer.locator("input.aurelius-editor-classification-input").fill(typed)
    option = drawer.locator('[role="option"]', has_text=shown)
    expect(option).to_have_count(1)
    option.dispatch_event("mousedown")
    expect(drawer.locator(".aurelius-editor-tag")).to_have_text(shown)
    drawer.locator("button.aurelius-editor-save").click()
    expect(page).to_have_url(re.compile(rf"/en-US/search/details/{guid}$"))


def _limit_types(page: Page, internal: str, shown: str) -> Locator:
    """Open a row's Edit, add the entity type that shows ``shown`` to Applies to, and save (CLD-18, CLD-19).

    Returns:
        The dialog, open on a refusal and hidden after a save.
    """
    _row(page, internal).get_by_role("button", name="Edit").click()
    dialog = _dialog(page)
    field = dialog.locator(".aurelius-classification-entity-types")
    field.locator("input[role=combobox]").fill(shown)
    field.locator('[role="option"]', has_text=re.compile(rf"^\s*{re.escape(shown)}\s*$")).dispatch_event("mousedown")
    expect(field.locator(".aurelius-editor-tag")).to_have_text([shown])
    dialog.locator("[modal-footer] button", has_text="Save").click()
    return dialog


def _limit_to_the_tagged_type(page: Page, internal: str) -> None:
    """Refuse a list without the tagged data entity's type, then save one with it (CLD-18..CLD-20)."""
    # CLD-20: limited to a type the tagged data entity is not, the save is refused in the dialog.
    refused = _limit_types(page, internal, "Dataset")
    expect(refused.locator(".aurelius-classification-error")).to_contain_text("leaves out")
    refused.locator("[modal-footer] button", has_text="Cancel").click()
    expect(_row(page, internal).locator(".aurelius-classification-applies-to")).to_have_text("All")

    # CLD-18: limited to the data entity's own type, it saves and the row says so.
    expect(_limit_types(page, internal, "Data Entity")).to_be_hidden()
    expect(_row(page, internal).locator(".aurelius-classification-applies-to")).to_have_text("Data Entity")


def _untag(page: Page, root_url: str, token: str, guid: str, classification: str) -> None:
    """Remove the classification from the entity; a tag already gone is fine."""
    page.request.delete(
        urljoin(root_url, f"/api/atlas/v2/entity/guid/{guid}/classification/{classification}"),
        headers={"authorization": f"Bearer {token}"},
    )


def _chip(page: Page, root_url: str, locale: str, guid: str, text: str) -> None:
    """The entity's details header shows a chip with the text, in the locale's build (CLD-02)."""
    _goto_app(page, urljoin(root_url, f"/{locale}/search/details/{guid}"))
    expect(page.locator(".aurelius-details-classifications")).to_contain_text(text, timeout=15_000)


def _dialog(page: Page) -> Locator:
    """The create and edit dialog, apart from the overview modal it opens over (CLD-21, CLD-22)."""
    return page.locator("dialog.aurelius-modal", has=page.locator("form.aurelius-classification-form"))


def _row(page: Page, internal: str) -> Locator:
    """The page's row of one classification (CLD-05)."""
    return page.locator(f'tr[data-classification="{internal}"]')


def _wait_count(page: Page, root_url: str, internal: str, count: str, *, timeout: float = 30) -> None:
    """Reload the page until the row counts the entities (the metrics search the store, near real time)."""
    deadline = time.monotonic() + timeout
    while True:
        _goto_app(page, urljoin(root_url, "/en-US/classifications"))
        cell = _row(page, internal).locator(".aurelius-classification-count")
        expect(cell).to_be_visible()
        if cell.inner_text().strip() == count:
            return
        assert time.monotonic() < deadline, f"{internal} never counted {count} entities"
        time.sleep(1)


# impact=major, likelihood=medium (a new admin page that writes type
# definitions, and a name lookup every classification chip now rides)
@pytest.mark.high
@pytest.mark.covers(
    rules=[
        "CLD-02",
        "CLD-04",
        "CLD-05",
        "CLD-06",
        "CLD-07",
        "CLD-08",
        "CLD-09",
        "CLD-10",
        "CLD-16",
        "CLD-17",
        "CLD-18",
        "CLD-19",
        "CLD-20",
        "CLD-21",
        "CLD-22",
        "ADN-01",
        "ADN-03",
        "ADN-04",
    ]
)
def test__an_admin_creates_renames_and_deletes_a_classification(
    authenticated: Page, root_url: str, user_token: str
) -> None:
    """Create with two names, see each on a chip in its build, rename, refuse the delete in use, delete."""
    page = authenticated
    run = secrets.token_hex(4)
    english, dutch, renamed = f"Zz{run} sensitive", f"Zz{run} gevoelig", f"Zz{run} confidential"
    internal = f"zz{run}_sensitive"
    guid = _seed_entities(page, root_url, user_token, "m4i_data_entity", [f"zz{run}tagged"])["-0"]

    try:
        _goto_app(page, urljoin(root_url, "/en-US/search/browse"))
        _open_menu_entry(page)
        # CLD-22: the overview opens as a modal over the screen underneath.
        expect(page).to_have_url(re.compile(r"/en-US/search/browse\(admin:classifications\)$"))
        expect(page.get_by_role("dialog", name="Classifications", exact=True)).to_be_visible()

        # CLD-06..CLD-08: one field per language, the internal name derived from the English one.
        page.get_by_role("button", name="New classification").click()
        dialog = _dialog(page)
        save = dialog.locator("[modal-footer] button", has_text="Save")
        expect(save).to_be_disabled()
        dialog.locator("#classification-name-en-US").fill(english)
        dialog.locator("#classification-name-nl-NL").fill(dutch)
        expect(dialog.locator("#classification-internal-name")).to_have_value(internal)
        save.click()
        expect(dialog).to_be_hidden()
        expect(_row(page, internal)).to_contain_text(english)
        expect(_row(page, internal)).to_contain_text(dutch)

        # CLD-16, CLD-17: the editor's tag box offers the new classification on a
        # data entity, and finds it by the start of its Dutch name in the English build.
        _tag_in_editor(page, root_url, guid, dutch.rsplit(maxsplit=1)[-1][:5], english)

        # CLD-02: the tagged entity's chip shows the name of each build's language.
        _wait_entity_read(
            page,
            root_url,
            user_token,
            guid,
            predicate=lambda e: internal in {c.get("typeName") for c in e.get("classifications") or []},
        )
        _chip(page, root_url, "en-US", guid, english)
        _chip(page, root_url, "nl-NL", guid, dutch)

        # CLD-09: a rename keeps the internal name and shows the new name everywhere.
        _goto_app(page, urljoin(root_url, "/en-US/classifications"))
        _row(page, internal).get_by_role("button", name="Edit").click()
        expect(dialog.locator("#classification-internal-name")).to_have_value(internal)
        dialog.locator("#classification-name-en-US").fill(renamed)
        dialog.locator("[modal-footer] button", has_text="Save").click()
        expect(dialog).to_be_hidden()
        expect(_row(page, internal)).to_contain_text(renamed)
        _chip(page, root_url, "en-US", guid, renamed)

        # CLD-10: while the entity carries it, Delete is refused.
        _wait_count(page, root_url, internal, "1")
        expect(_row(page, internal).get_by_role("button", name="Delete")).to_be_disabled()

        # CLD-18..CLD-20: Applies to refuses a type that leaves the tagged entity out, and saves its own.
        _limit_to_the_tagged_type(page, internal)

        # CLD-10: with the tag gone, Delete asks first and removes the row.
        _untag(page, root_url, user_token, guid, internal)
        _wait_count(page, root_url, internal, "0")
        _row(page, internal).get_by_role("button", name="Delete").click()
        confirm = page.locator("dialog.aurelius-modal", has_text="Delete this classification?")
        expect(confirm).to_be_visible()
        confirm.locator(".modal-card-foot button", has_text="Delete").click()
        expect(_row(page, internal)).to_have_count(0)
    finally:
        _untag(page, root_url, user_token, guid, internal)
        _delete_entity(page, root_url, user_token, guid)
        page.request.delete(
            urljoin(root_url, f"/api/atlas/v2/types/typedef/name/{internal}"),
            headers={"authorization": f"Bearer {user_token}"},
        )


# impact=major, likelihood=low (the gate shares the write gate's reading)
@pytest.mark.high
@pytest.mark.covers(rules=["CLD-03", "ADN-02", "ADN-03"])
def test__a_reader_gets_no_classifications_page(reader_authenticated: Page, root_url: str) -> None:
    """Without ``atlas-types`` there is no Admin button, and a deep link lands on the search page."""
    page = reader_authenticated
    _goto_app(page, urljoin(root_url, "/en-US/search/browse"))
    # ADN-02: no Admin button at all, while the gear beside it shows.
    expect(page.locator('.aurelius-navbar-utility a[aria-label="Settings"]')).to_be_visible()
    expect(page.locator(".aurelius-admin-menu")).to_have_count(0)
    # ADN-03: nor an entry left behind in the account menu.
    page.locator(".navbar-item.has-dropdown > .navbar-link").hover()
    expect(page.locator(".navbar-dropdown button.navbar-item", has_text="Logout")).to_be_visible()
    expect(page.locator(".navbar-dropdown a.navbar-item", has_text="Classifications")).to_have_count(0)

    _goto_app(page, urljoin(root_url, "/en-US/classifications"))
    expect(page).to_have_url(re.compile(r"/en-US/search/browse"))
