"""E2E: the browser receives entity invalidations through nginx (24.5, RT-07 to RT-09).

The browser signs in through the existing reader fixture; the committed write rides the
writer's token, so the visible read and the write are different identities. The stack's
private Redis and the server's event route are the only event infrastructure; the shared
infra stacks are reused and never restarted (DD-223).
"""

import json
import secrets
import time
from urllib.parse import urljoin

import pytest
from conftest import _goto_app
from playwright.sync_api import Page, expect
from test__aurelius_atlas_webapp import _delete_entity, _seed_entities, _wait_entity_read


# impact=major, likelihood=high (24.5's increment promotion: refresh through
# nginx is a new promise, proven only here, with the stream on the browser's own
# connection)
@pytest.mark.high
@pytest.mark.covers(rules=["RT-07", "RT-08", "RT-09"])
def test__another_users_commit_refreshes_visible_details_through_nginx(
    reader_authenticated: Page, root_url: str, user_token: str
) -> None:
    """An SSE invalidation reloads the visible entity without a browser reload (RT-07, RT-08, RT-09)."""
    run = secrets.token_hex(4)
    name = f"zz{run}realtime"
    after = f"after-{run}"
    guids = _seed_entities(reader_authenticated, root_url, user_token, "DataSet", [name])
    guid = guids["-0"]

    try:
        _wait_entity_read(
            reader_authenticated,
            root_url,
            user_token,
            guid,
            predicate=lambda entity: entity.get("attributes", {}).get("name") == name,
        )
        # Watch the request through the browser, not just the API client:
        # nginx is the path under test. Attach before navigation because the
        # SPA opens the stream during boot.
        stream_opened = False

        def observe_stream(request: object) -> None:
            nonlocal stream_opened
            if getattr(request, "url", "").endswith("/api/aurelius/v1/events"):
                stream_opened = True

        reader_authenticated.on("request", observe_stream)
        _goto_app(reader_authenticated, urljoin(root_url, f"/en-US/search/details/{guid}"))
        expect(reader_authenticated.locator("h1.aurelius-details-title")).to_have_text(name)
        expect(reader_authenticated.locator(".aurelius-details-description-empty")).to_be_visible()

        deadline = time.monotonic() + 30
        while not stream_opened and time.monotonic() < deadline:
            reader_authenticated.wait_for_timeout(200)
        assert stream_opened, "the browser did not open the event stream through nginx"

        updated = reader_authenticated.request.put(
            urljoin(root_url, f"/api/atlas/v2/entity/guid/{guid}"),
            params={"name": "description"},
            data=json.dumps(after),
            headers={"content-type": "application/json", "authorization": f"Bearer {user_token}"},
        )
        assert updated.status == 200, updated.text()
        _wait_entity_read(
            reader_authenticated,
            root_url,
            user_token,
            guid,
            predicate=lambda entity: entity.get("attributes", {}).get("description") == after,
        )
        expect(reader_authenticated.locator(".aurelius-details-description")).to_have_text(after, timeout=30_000)
        assert reader_authenticated.url.endswith(f"/en-US/search/details/{guid}")
    finally:
        _delete_entity(reader_authenticated, root_url, user_token, guid)


# impact=major, likelihood=high (24.5's increment promotion: edit protection on
# the realtime invalidation path is a new promise, proven only here)
@pytest.mark.high
@pytest.mark.covers(rules=["RT-07", "RT-08", "RT-09"])
def test__another_users_commit_does_not_overwrite_an_open_dirty_editor(
    reader_authenticated: Page, root_url: str, user_token: str
) -> None:
    """An invalidation evicts the visible view but preserves the editor's dirty draft (RT-09)."""
    run = secrets.token_hex(4)
    name = f"zz{run}draft"
    kept = f"draft-{run}"
    remote = f"remote-{run}"
    guids = _seed_entities(reader_authenticated, root_url, user_token, "DataSet", [name])
    guid = guids["-0"]

    try:
        stream_opened = False

        def observe_stream(request: object) -> None:
            nonlocal stream_opened
            if getattr(request, "url", "").endswith("/api/aurelius/v1/events"):
                stream_opened = True

        reader_authenticated.on("request", observe_stream)
        _goto_app(reader_authenticated, urljoin(root_url, f"/en-US/search/details/{guid}(editor:edit/{guid})"))
        drawer = reader_authenticated.locator(".aurelius-modal")
        expect(drawer).to_be_visible()
        description = reader_authenticated.locator("textarea#editor-description")
        expect(description).to_have_value("")
        description.fill(kept)
        deadline = time.monotonic() + 30
        while not stream_opened and time.monotonic() < deadline:
            reader_authenticated.wait_for_timeout(200)
        assert stream_opened, "the browser did not open the event stream through nginx"

        updated = reader_authenticated.request.put(
            urljoin(root_url, f"/api/atlas/v2/entity/guid/{guid}"),
            params={"name": "description"},
            data=json.dumps(remote),
            headers={"content-type": "application/json", "authorization": f"Bearer {user_token}"},
        )
        assert updated.status == 200, updated.text()
        _wait_entity_read(
            reader_authenticated,
            root_url,
            user_token,
            guid,
            predicate=lambda entity: entity.get("attributes", {}).get("description") == remote,
        )

        # The event may arrive while the request is in flight; the dirty draft
        # is the assertion, not a timing assumption about the network.
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if description.input_value() != kept:
                pytest.fail("the remote invalidation overwrote the open dirty editor draft")
            reader_authenticated.wait_for_timeout(200)
        expect(description).to_have_value(kept)
        expect(drawer).to_be_visible()
    finally:
        reader_authenticated.locator("#editor-name").press("Escape")
        _delete_entity(reader_authenticated, root_url, user_token, guid)
