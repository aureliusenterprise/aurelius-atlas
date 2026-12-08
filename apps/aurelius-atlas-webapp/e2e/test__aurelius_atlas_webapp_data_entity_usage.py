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
        drawer = authenticated.locator(".aurelius-drawer")
        block = drawer.locator('.aurelius-editor-relationship[data-field="uses"]')
        expect(block).to_contain_text("Uses")

        block.locator(".aurelius-token-input").fill(customer_name)
        row = block.locator('[role="option"]').filter(has_text=customer_name)
        expect(row).to_be_visible(timeout=10_000)
        row.click()
        expect(block.locator(".aurelius-token-chip")).to_have_count(1)

        drawer.locator("button.aurelius-editor-save").click()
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
