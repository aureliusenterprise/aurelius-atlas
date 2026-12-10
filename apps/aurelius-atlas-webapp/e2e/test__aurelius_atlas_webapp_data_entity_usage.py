"""E2E: a data entity uses another, and a delete ends the link (18.9, EUS-02, EUS-05, EUS-08).

The editor's ``uses`` picker links two seeded data entities; the details page of each draws the other in its
Uses or Used By box; deleting the using entity ends the link, so the used entity's Used By box is empty again.
The scenario rides the served stack (browser -> nginx -> server) and cleans up after itself (DD-223).
"""

import re
import secrets
from urllib.parse import urljoin

import pytest
from conftest import _goto_app
from playwright.sync_api import Page, expect
from test__aurelius_atlas_webapp import (
    _active_edge,
    _delete_entity,
    _open_editor_from_details,
    _seed_entities,
    _wait_entity_read,
    _wait_search_cards,
)


def _open_details(page: Page, root_url: str, guid: str, name: str) -> None:
    _goto_app(page, urljoin(root_url, f"/en-US/search/details/{guid}"))
    expect(page.locator("h1.aurelius-details-title")).to_have_text(name)


# impact=major, likelihood=medium (a new relationship on the editor's generic
# picker and two new card boxes; the delete path is shared with every type)
@pytest.mark.high
@pytest.mark.covers(rules=["EUS-02", "EUS-05", "EUS-08"])
def test__the_editor_links_a_used_data_entity_and_a_delete_ends_the_link(
    authenticated: Page, root_url: str, user_token: str
) -> None:
    """A pick on the ``Uses`` picker shows on both details pages; deleting the user empties Used By.

    The order is linked to the customer from the order's editor (EUS-08's picker), the read answers the edge
    on both ends (EUS-02), the order's Uses box and the customer's Used By box each draw the other's card
    (EUS-08), and a soft delete of the order ends the relationship, so the customer's box counts zero
    (EUS-05, DV-211).
    """
    run = secrets.token_hex(4)
    order_name, customer_name = f"zz{run}order", f"zz{run}customer"
    guids = _seed_entities(authenticated, root_url, user_token, "m4i_data_entity", [order_name, customer_name])
    order, customer = guids["-0"], guids["-1"]

    try:
        _open_editor_from_details(authenticated, root_url, order)
        editor = authenticated.locator(".aurelius-modal")
        block = editor.locator('.aurelius-editor-relationship[data-field="uses"]')
        expect(block).to_contain_text("Uses")

        block.locator(".aurelius-token-input").fill(customer_name)
        row = block.locator('[role="option"]').filter(has_text=customer_name)
        expect(row).to_be_visible(timeout=10_000)
        row.click()
        expect(block.locator(".aurelius-token-chip")).to_have_count(1)

        editor.locator("button.aurelius-editor-save").click()
        expect(authenticated).to_have_url(re.compile(rf"/en-US/search/details/{order}$"))

        # Both ends read the one edge (EUS-02); the reads search the edge
        # records, so wait their near-real-time visibility (CLS-12's race).
        _wait_entity_read(
            authenticated, root_url, user_token, order, predicate=lambda e: _active_edge(e, "uses", customer)
        )
        _wait_entity_read(
            authenticated, root_url, user_token, customer, predicate=lambda e: _active_edge(e, "usedBy", order)
        )
        _wait_search_cards(authenticated, root_url, user_token, [order, customer])

        # EUS-08: each page draws the other entity in its own box.
        _open_details(authenticated, root_url, order, order_name)
        uses = authenticated.locator("#uses-entities")
        expect(uses.locator("aurelius-atlas-ui-entity-card")).to_have_count(1)
        expect(uses.locator("aurelius-atlas-ui-entity-card")).to_contain_text(customer_name)

        _open_details(authenticated, root_url, customer, customer_name)
        used_by = authenticated.locator("#used-by-entities")
        expect(used_by.locator("aurelius-atlas-ui-entity-card")).to_have_count(1)
        expect(used_by.locator("aurelius-atlas-ui-entity-card")).to_contain_text(order_name)

        # EUS-05: the soft delete of the order ends the link on the customer.
        _delete_entity(authenticated, root_url, user_token, order)
        _wait_entity_read(
            authenticated, root_url, user_token, customer, predicate=lambda e: not _active_edge(e, "usedBy", order)
        )
        _open_details(authenticated, root_url, customer, customer_name)
        used_by = authenticated.locator("#used-by-entities")
        expect(used_by.locator(".aurelius-card-section-count")).to_contain_text("0 result(s)")
        expect(used_by.locator("aurelius-atlas-ui-entity-card")).to_have_count(0)
    finally:
        _delete_entity(authenticated, root_url, user_token, customer)
        _delete_entity(authenticated, root_url, user_token, order)


# impact=major, likelihood=medium (one save edits both ends of the same
# relationship type, in opposite directions)
@pytest.mark.high
@pytest.mark.covers(rules=["EUS-02", "EUS-10"])
def test__one_editor_save_turns_used_by_into_uses(authenticated: Page, root_url: str, user_token: str) -> None:
    """Entity 1 is used by entity 2; one save of entity 1 moves entity 2 from Used By to Uses (EUS-10).

    The link is seeded through the API (entity 2 uses entity 1). In entity 1's editor the person removes the
    chip from the Used By picker and picks entity 2 on the Uses picker, then saves once. Afterwards entity 1
    uses entity 2 and nothing is left of the old direction, on either end.
    """
    run = secrets.token_hex(4)
    one_name, two_name = f"zz{run}one", f"zz{run}two"
    guids = _seed_entities(authenticated, root_url, user_token, "m4i_data_entity", [one_name, two_name])
    one, two = guids["-0"], guids["-1"]

    try:
        seeded = authenticated.request.post(
            urljoin(root_url, "/api/atlas/v2/entity"),
            headers={"authorization": f"Bearer {user_token}"},
            data={
                "entity": {
                    "typeName": "m4i_data_entity",
                    "guid": two,
                    "attributes": {"qualifiedName": two_name, "name": two_name},
                    "relationshipAttributes": {"uses": [{"guid": one, "typeName": "m4i_data_entity"}]},
                }
            },
        )
        assert seeded.status == 200, seeded.text()
        _wait_entity_read(authenticated, root_url, user_token, one, predicate=lambda e: _active_edge(e, "usedBy", two))
        _wait_search_cards(authenticated, root_url, user_token, [one, two])

        _open_editor_from_details(authenticated, root_url, one)
        editor = authenticated.locator(".aurelius-modal")
        used_by = editor.locator('.aurelius-editor-relationship[data-field="usedBy"]')
        uses = editor.locator('.aurelius-editor-relationship[data-field="uses"]')
        expect(used_by.locator(".aurelius-token-chip")).to_have_count(1)

        used_by.locator(".aurelius-classification-chip-delete").first.click()
        expect(used_by.locator(".aurelius-token-chip")).to_have_count(0)
        uses.locator(".aurelius-token-input").fill(two_name)
        row = uses.locator('[role="option"]').filter(has_text=two_name)
        expect(row).to_be_visible(timeout=10_000)
        row.click()
        expect(uses.locator(".aurelius-token-chip")).to_have_count(1)

        editor.locator("button.aurelius-editor-save").click()
        expect(authenticated).to_have_url(re.compile(rf"/en-US/search/details/{one}$"))

        turned = _wait_entity_read(
            authenticated,
            root_url,
            user_token,
            one,
            predicate=lambda e: _active_edge(e, "uses", two) and not _active_edge(e, "usedBy", two),
        )
        assert not _active_edge(turned, "usedBy", two), turned
        other = _wait_entity_read(
            authenticated, root_url, user_token, two, predicate=lambda e: _active_edge(e, "usedBy", one)
        )
        assert not _active_edge(other, "uses", one), other
    finally:
        _delete_entity(authenticated, root_url, user_token, one)
        _delete_entity(authenticated, root_url, user_token, two)
