from __future__ import annotations

import asyncio
import contextlib
import json
import os
import re
import secrets
import time
from collections.abc import AsyncIterator, Callable

import httpx2 as httpx
import pytest
from aurelius_atlas_model.typedef import AtlasEntityDef, AtlasTypesDef
from aurelius_atlas_server_client import AtlasClient, AtlasClientError
from playwright.async_api import Browser, Page, Response, async_playwright
from playwright.async_api import Error as PlaywrightError

SESSION = "/api/atlas/admin/session"
USERNAME = "aurelius-writer"
"""The dev realm's writer the browser signs in as (6.1a)."""
SIGN_IN_PAGE = re.compile(r"/realms/master/protocol/openid-connect/auth")
RESOURCE = "https://localhost:21001/api"
"""The public REST resource published by this suite (AUT-11, AUT-13)."""
METADATA_URL = "https://localhost:21001/.well-known/oauth-protected-resource/api"
"""The resource's RFC 9728 metadata address (AUT-11)."""
ISSUER = "https://keycloak.localhost:8443/realms/master"
"""The dev realm the server verifies tokens against (AUT-15)."""

TEMPO_HOST = "127.0.0.1"
TEMPO_PORT = 3200
"""The dev Tempo query API (loopback-published, CIA-03): the ES probe reads the trace back through it."""


@pytest.fixture(scope="module")
async def browser() -> AsyncIterator[Browser]:
    """Chromium on Playwright's async API.

    pytest-playwright's sync ``page`` fixture keeps an event loop running on the main thread for the whole
    session, which stops pytest-asyncio from running the scenario tests after it; the async API shares
    pytest-asyncio's loop instead.
    """
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        yield browser
        await browser.close()


async def _rests_at_the_sign_in_page(page: Page, seconds: float) -> bool:
    """Poll whether the browser comes to rest at the Keycloak sign-in page within ``seconds``.

    The sign-out ends there through hops the test does not control (v3 stops at /n/login.jsp first) and the
    dashboard's own in-flight requests abort navigations on the way (ERR_ABORTED), which fails a
    ``wait_for_url`` waiting for one of those events even though the browser lands correctly. Polling the
    URL ignores the aborts and counts only the address the browser finally rests at.
    """
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if SIGN_IN_PAGE.search(page.url):
            return True
        await asyncio.sleep(0.25)
    return False


async def _open_at_the_sign_in_page(page: Page, url: str, before: Callable[[], None] = lambda: None) -> None:
    """Open ``url``, which sends a signed-out browser to the Keycloak sign-in page, with one retry.

    A concurrent suite's compose stack starting its networks aborts this first navigation with
    ERR_NETWORK_CHANGED (the webapp suite's documented race, DD-224): one retry rides over the route change.
    ``wait_for_url`` is inside the guard because the abort can surface there too; re-navigating is idempotent.
    ``before`` runs ahead of each attempt, so an attempt's leftovers never count against the next.
    """
    for attempt in (1, 2):
        before()
        try:
            await page.goto(url)
            await page.wait_for_url(SIGN_IN_PAGE)
        except PlaywrightError:
            if attempt == 2:
                raise
            await asyncio.sleep(1)
        else:
            return


async def _leave_for_the_sign_in_page(page: Page, url: str) -> None:
    """Leave the dashboard for ``url`` and wait until the browser rests at the Keycloak sign-in page.

    The first try goes by the page's own location, because the dashboard's requests may navigate the page at
    the same moment and abort a ``goto``. That leave can still be lost: the dashboard's navigation can win and
    keep the browser where it was, or a concurrent suite's network change (DD-224) can end it on Chromium's
    error page. So a browser that has not reached the sign-in page within 15 seconds leaves once more, by
    ``goto`` to the absolute ``url``, since a relative address on the error page would resolve against
    ``chrome-error://``. Both leaves ask the same idempotent thing of the server, and a browser Keycloak signs
    back in never reaches the sign-in page, so the retry hides no failed sign-out.
    """
    with contextlib.suppress(PlaywrightError):
        await page.evaluate("url => window.location.assign(url)", url)
    if await _rests_at_the_sign_in_page(page, 15.0):
        return
    with contextlib.suppress(PlaywrightError):
        await page.goto(url)
    if await _rests_at_the_sign_in_page(page, 30.0):
        return
    pytest.fail(f"the sign-out never reached the sign-in page: the browser rests at {page.url}")


# The browser fixture lives on the module loop, so the test runs there too.
# impact=severe, likelihood=low (the spine path moves rarely between increments)
@pytest.mark.high
@pytest.mark.asyncio(loop_scope="module")
@pytest.mark.covers(rules=["DSH-01", "DSH-02", "DSH-05", "DSH-06", "AUT-04", "AUT-05", "AUT-07", "AUT-09"])
@pytest.mark.parametrize("path", ["/", "/n/"], ids=["dashboardv2", "dashboardv3"])
async def test__dashboard_loads_and_asks_the_server_for_the_session(browser: Browser, server: str, path: str) -> None:
    """The dashboard sends the browser to sign in at the dev Keycloak, then its page and own files load.

    It asks for the session, which names the writer; signing out signs out at Keycloak and back to sign in.

    Playwright's bundled browsers have their own trust stores and cannot enroll the mkcert root, so page
    navigation skips certificate verification. This is the one named relaxation of the browser-facing path
    (ADR 039), as in the frontend example: the API tests in this directory verify the server's certificate
    against the CA.
    """
    context = await browser.new_context(ignore_https_errors=True)
    page = await context.new_page()
    broken: list[str] = []

    def record(response: Response) -> None:
        if "/api/" not in response.url and response.status >= 400:
            broken.append(f"{response.status} {response.url}")

    page.on("response", record)
    await _open_at_the_sign_in_page(page, f"{server}{path}", broken.clear)
    await page.locator("#username").fill(USERNAME)
    await page.locator("#password").fill(os.environ["DEV_USER_WRITER_PASSWORD"])
    async with page.expect_response(lambda response: SESSION in response.url, timeout=30_000) as session:
        await page.get_by_role("button", name="Sign in").click()

    answer = await session.value
    assert (answer.status, (await answer.json())["userName"]) == (200, USERNAME)
    assert page.url.startswith(f"{server}{path}")
    assert await page.title() == "Atlas"
    assert broken == []
    await _leave_for_the_sign_in_page(page, f"{server}/logout.html")
    await context.close()


# impact=severe, likelihood=low (a sign-out that leaves the person signed in)
@pytest.mark.high
@pytest.mark.asyncio(loop_scope="module")
@pytest.mark.covers(rules=["AUT-04", "AUT-05", "AUT-07"])
async def test__a_sign_out_cut_short_still_ends_at_the_sign_in_page(browser: Browser, server: str) -> None:
    """A sign-out dashboardv3 cuts short still ends at Keycloak's sign-in page, asking for credentials (DD-640).

    dashboardv3 sends the browser to its relative ``login.jsp`` when its calls answer 401, which can cancel the
    sign-out before the browser reaches Keycloak. Keycloak then still holds its session; the next sign-in must ask
    for credentials all the same, not sign the browser back in onto ``/n/login.jsp``. The cut is made certain:
    the server's sign-out runs without the browser following it to Keycloak, then the browser goes to
    ``/n/login.jsp`` as dashboardv3's script sends it.
    """
    context = await browser.new_context(ignore_https_errors=True)
    page = await context.new_page()
    await _open_at_the_sign_in_page(page, f"{server}/n/")
    await page.locator("#username").fill(USERNAME)
    await page.locator("#password").fill(os.environ["DEV_USER_WRITER_PASSWORD"])
    async with page.expect_response(lambda response: SESSION in response.url, timeout=30_000):
        await page.get_by_role("button", name="Sign in").click()

    # The cut: the server's sign-out runs, through the browser's own cookie jar, and the browser never follows its
    # redirect to Keycloak's end-session endpoint, so Keycloak keeps its session. Playwright's routes see only a
    # redirect chain's first request, so the cut is made here, not by dropping the provider's call.
    out = await context.request.get(f"{server}/logout.html", max_redirects=0)
    assert out.status == 302
    assert "/protocol/openid-connect/logout" in out.headers["location"]
    # dashboardv3's script may already be on its way there, which ends the page this runs in: the leave tolerates it.
    await _leave_for_the_sign_in_page(page, f"{server}/n/login.jsp")
    # The address can be the sign-in page's before its form is drawn: wait for the field. A browser Keycloak signed
    # back in leaves the page instead, so the wait fails then.
    await page.locator("#password").wait_for(state="visible", timeout=15_000)
    await context.close()


# impact=severe, likelihood=low (the spine path moves rarely between increments)
@pytest.mark.high
@pytest.mark.covers(
    "aurelius_atlas_server_client.client.AdminApi.version",
    "aurelius_atlas_server_client.client.AdminApi.status",
    "aurelius_atlas_server_client.client.AdminApi.liveness",
    "aurelius_atlas_server_client.client.AdminApi.readiness",
    rules=["ADM-01", "ADM-02", "ADM-03", "ADM-04", "CL-11"],
)
async def test__the_admin_answers_come_through_the_client_library(api: AtlasClient) -> None:
    """The client library reads the container's admin routes over TLS (CL-11, ADM-01..ADM-04).

    The typed twin of the dashboard's session call: the same server, the same
    dev CA, parsed into the contract models (CL-10) — readiness proves the
    store is healthy enough to serve, which is what the image's healthcheck asserts.
    """
    version = await api.admin.version()
    assert version.name == "aurelius-atlas"
    assert version.version
    assert (await api.admin.status()).status == "ACTIVE"
    assert await api.admin.liveness() == "Service is live"
    assert await api.admin.readiness() == "Service is ready to accept requests"


async def _fetch_trace(trace_id: str) -> str | None:
    """One Tempo trace-by-id poll: the NDJSON body when the trace is queryable, else None."""
    async with httpx.AsyncClient(timeout=10) as tempo:
        fetched = await tempo.get(
            f"http://{TEMPO_HOST}:{TEMPO_PORT}/api/traces/{trace_id}",
            params={"encoding": "json"},
        )
    return fetched.text if fetched.status_code == 200 else None


# impact=severe, likelihood=low (the spine path moves rarely between increments)
@pytest.mark.high
@pytest.mark.covers(rules=["CIA-07"])
async def test__the_store_calls_ride_the_server_trace(client: httpx.AsyncClient) -> None:
    """elasticsearch-py's native OTel spans ride the server trace (DD-210, DD-196, DD-222).

    elasticsearch-py >= 8.13 emits a span per store operation on the global
    tracer, on by default; ``setup_telemetry`` installs that tracer, so the
    app-owned per-service leg (the JWT pipeline, CIA-07) carries the store
    spans as children of the request span — with ``db.system.name`` and
    ``db.operation.name`` on them. The probe: mint a trace id, GET
    typedefs/headers with it as W3C ``traceparent``, read the trace back from
    Tempo, and require BOTH the server's request span and an
    ``elasticsearch``-attributed span under the caller's trace id — the store
    round-trip is visible inside the request it served.

    The probe also pins the stable HTTP semantic conventions (DD-222): the
    request span must carry ``http.request.method``/``http.route`` and none of
    the old ``http.method``/``http.url`` set, so one trace carries one
    convention — the store spans' ``db.system.name`` is stable natively, and
    the image's ``OTEL_SEMCONV_STABILITY_OPT_IN=http`` makes the ASGI spans
    match. A regression to the old set on the request span fails the probe.
    """
    trace_id = secrets.token_hex(16)
    parent_id = secrets.token_hex(8)

    # The e2e container exports on a 1s BatchSpanProcessor cycle (DD-225) and
    # Tempo's live store indexes within seconds; poll trace-by-id (404 first,
    # data after — the webapp suite's stamping-probe pattern, 120s). The GET
    # repeats every cycle: a store span lost in a collector/Tempo hiccup is
    # replaced by the next cycle's, so the probe fails only when ES emits no
    # spans at all.
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        response = await client.get(
            "/api/atlas/v2/types/typedefs/headers",
            headers={"traceparent": f"00-{trace_id}-{parent_id}-01"},
        )
        assert response.status_code == 200
        body = await _fetch_trace(trace_id)
        if body is not None:
            request_span = False
            store_span = False
            request_span_stable = False
            for line in body.strip().splitlines():
                for batch in json.loads(line).get("batches", []):
                    for scope in batch.get("scopeSpans", []):
                        for span in scope.get("spans", []):
                            attrs = {a["key"]: a["value"].get("stringValue", "") for a in span.get("attributes", [])}
                            if span.get("name") == "GET /api/atlas/v2/types/typedefs/headers":
                                request_span = True
                                # Stable HTTP semconv (DD-222): the ASGI span carries
                                # the http.request.method/http.route set, never the
                                # old http.method/http.url one.
                                request_span_stable = attrs.get("http.request.method") == "GET" and not (
                                    {"http.method", "http.url", "http.status_code"} & attrs.keys()
                                )
                            if attrs.get("db.system.name") == "elasticsearch":
                                store_span = True
            if request_span and store_span and request_span_stable:
                return
        await asyncio.sleep(1)

    pytest.fail(
        f"Tempo never showed a stable-semconv store span inside the request trace {trace_id} "
        "— ES not instrumented, or the ASGI span fell back to the old conventions (DD-222)"
    )


# impact=severe, likelihood=low (the spine path moves rarely between increments)
@pytest.mark.high
@pytest.mark.covers(
    "aurelius_atlas_server_client.client.AdminApi.session",
    rules=["AUT-02", "AUT-04", "AUT-13"],
)
async def test__the_api_needs_a_token_of_the_dev_realm(anonymous: httpx.AsyncClient, api: AtlasClient) -> None:
    """Without a token the API answers 401 with the bearer challenge; the writer's token names the writer.

    The challenge itself rides a raw request: the client's error carries the status and the body, not the
    ``www-authenticate`` header the assertion reads (DD-813). The session read moves to the client (CL-11).
    """
    refused = await anonymous.get(SESSION)
    assert (refused.status_code, refused.headers["www-authenticate"]) == (
        401,
        f'Bearer realm="atlas.com", resource_metadata="{METADATA_URL}"',
    )
    assert (await api.admin.session()).user_name == USERNAME


# impact=major, likelihood=medium (an API client's first request; discovery precedes sign-in)
@pytest.mark.high
@pytest.mark.covers(
    "aurelius_atlas_server.app.create_app",
    "aurelius_atlas_server.authentication.AuthenticationMiddleware.dispatch",
    "aurelius_atlas_server.discovery.resource_for",
    "aurelius_atlas_server.discovery.metadata_url",
    "aurelius_atlas_server.discovery.path_form_matches",
    "aurelius_atlas_server.discovery.metadata_document",
    "aurelius_atlas_server.discovery.challenge",
    rules=["AUT-11", "AUT-12", "AUT-13", "AUT-15"],
)
async def test__the_image_tells_a_client_where_to_sign_in(anonymous: httpx.AsyncClient) -> None:
    """Over the image: the anonymous 401 names the metadata URL and that URL names the dev issuer.

    The metadata request uses the same credential-free client and answers from the server's configured
    resource and issuer; it does not sign in or fetch the issuer.
    """
    refused = await anonymous.get(SESSION)
    assert refused.status_code == 401
    assert refused.headers["www-authenticate"] == (f'Bearer realm="atlas.com", resource_metadata="{METADATA_URL}"')

    answer = await anonymous.get(METADATA_URL)
    assert answer.status_code == 200
    assert answer.headers["content-type"] == "application/json"
    document = answer.json()
    assert document["resource"] == RESOURCE
    assert document["authorization_servers"] == [ISSUER]


# impact=severe, likelihood=low (the spine path moves rarely between increments)
@pytest.mark.high
@pytest.mark.covers(
    "aurelius_atlas_server_client.client.AdminApi.session",
    "aurelius_atlas_server_client.client.TypesApi.create_typedefs",
    "aurelius_atlas_server_client.client.TypesApi.typedef_by_name",
    rules=["AUZ-01", "AUZ-03", "AUZ-04", "AUZ-06", "CLW-13"],
)
async def test__the_reader_may_read_types_but_not_change_them(
    api: AtlasClient, reader_token: Callable[[], str]
) -> None:
    """The dev realm's reader holds ``atlas-read``: a type change is refused, the session allows no writes."""
    reader = api.with_token(reader_token)
    session = await reader.admin.session()
    assert (session.user_name, session.entity_create_allowed) == ("aurelius-reader", False)
    definition = AtlasTypesDef(entity_defs=[AtlasEntityDef(name=f"e2e_refused_{secrets.token_hex(4)}")])
    with pytest.raises(AtlasClientError) as refused:
        await reader.types.create_typedefs(definition)
    assert refused.value.info is not None
    assert (refused.value.status_code, refused.value.info.error_code) == (403, "ATLAS-403-00-001")
    assert (await reader.types.typedef_by_name("Asset")).name == "Asset"
