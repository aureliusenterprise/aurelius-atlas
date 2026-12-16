"""The login and logout pages: a browser's sign-in at the identity provider, and its sign-out (AUT-05, AUT-07).

Where Atlas's Keycloak adapter signs a browser in (``login.jsp``) and out (``logout.html``).
"""

from fastapi import APIRouter, Request, Response
from fastapi.responses import PlainTextResponse, RedirectResponse

from aurelius_atlas_server.authentication import (
    LOGIN_PATH,
    SESSION_COOKIE,
    SIGNED_OUT_COOKIE,
    SIGNED_OUT_SECONDS,
    Login,
    SessionStore,
    current_tenancy,
    set_session_cookie,
)
from aurelius_atlas_server.deps import Settings
from aurelius_atlas_server.errors import AtlasError, atlas_error_handler
from aurelius_atlas_server.oidc_client import OidcClient, SignInError
from aurelius_atlas_server.root_path import under_root

LOGIN = APIRouter(tags=["Login"])

SIGN_IN_FAILED = "Sign-in failed"


def _base_url(request: Request, settings: Settings) -> str:
    """The server's base URL without a trailing slash: the configured public URL when set, else the request's
    base URL. The caller adds whatever follows the slash, so the two read the same either way.
    """  # noqa: D205 - one sentence
    return settings.public_url.rstrip("/") if settings.public_url else str(request.base_url).rstrip("/")


@LOGIN.get(
    LOGIN_PATH,
    responses={
        302: {"description": "To the provider's sign-in page, or to the page first asked once it returns."},
        401: {
            "description": "Sign-in failed.",
            "content": {"text/plain; charset=utf-8": {"schema": {"type": "string"}}},
        },
        403: {"description": "With tenancy on: the token names no organization, several, or one not provisioned."},
    },
)
async def login(request: Request, settings: Settings) -> Response:
    """Start a sign-in at the provider, or finish one on its return to the page first asked (AUT-05); a token that
    names no tenant to act in signs nobody in (TEN-07).
    """  # noqa: D205 - one sentence
    sessions: SessionStore = request.app.state.sessions
    oidc: OidcClient = request.app.state.oidc
    redirect_uri = f"{_base_url(request, settings)}/{LOGIN_PATH.lstrip('/')}"
    session = sessions.get(request.cookies.get(SESSION_COOKIE))
    params = request.query_params
    if "code" in params or "error" in params:
        login_state = None if session is None else session.login
        if session is None or login_state is None or params.get("state") != login_state.state or "error" in params:
            return PlainTextResponse(SIGN_IN_FAILED, status_code=401)
        await current_tenancy(request)  # the sign-in names its user by the latest provisioned tenants (TPR-07)
        try:
            await oidc.sign_in(session, login_state, params["code"], redirect_uri)
        except SignInError:
            return PlainTextResponse(SIGN_IN_FAILED, status_code=401)
        except AtlasError as refused:  # no tenant to act in: the session is not kept (TEN-07)
            sessions.remove(session.id)
            response = atlas_error_handler(request, refused)
            response.delete_cookie(SESSION_COOKIE, path="/", secure=True, httponly=True, samesite="lax")
            return response
        session = sessions.renew(session)
        target, session.return_to = _local(session.return_to, under_root(request.scope, "/")), None
        response = RedirectResponse(target, status_code=302)
        set_session_cookie(response, session)
        response.delete_cookie(SIGNED_OUT_COOKIE, path="/", secure=True, httponly=True, samesite="lax")
        return response
    session = session if session is not None else sessions.create()
    session.login = Login()
    # Signed out by its own hand: the provider asks for credentials, even when the dashboard's script cut the
    # sign-out short and the provider still holds its session (DD-640).
    prompt = "login" if SIGNED_OUT_COOKIE in request.cookies else None
    response = RedirectResponse(
        await oidc.authorization_url(session.login, redirect_uri, prompt=prompt), status_code=302
    )
    set_session_cookie(response, session)
    return response


@LOGIN.get("/logout.html", responses={302: {"description": "To the provider's sign-out, then back to the dashboards."}})
async def logout(request: Request, settings: Settings) -> Response:
    """End the session and sign out at the provider, back to the dashboards; the next sign-in asks for credentials
    (AUT-07, DD-640).
    """  # noqa: D205 - one sentence
    sessions: SessionStore = request.app.state.sessions
    oidc: OidcClient = request.app.state.oidc
    session = sessions.get(request.cookies.get(SESSION_COOKIE))
    id_token = None if session is None else session.id_token
    if session is not None:
        sessions.remove(session.id)
    # the provider matches this against its registered post-logout URIs, which carry the trailing slash
    post_logout_redirect_uri = f"{_base_url(request, settings)}/"
    response = RedirectResponse(await oidc.end_session_url(id_token, post_logout_redirect_uri), status_code=302)
    response.delete_cookie(SESSION_COOKIE, path="/", secure=True, httponly=True, samesite="lax")
    # the next sign-in asks for credentials, whether or not the browser completes the provider's sign-out (DD-640)
    response.set_cookie(
        SIGNED_OUT_COOKIE, "1", max_age=SIGNED_OUT_SECONDS, httponly=True, secure=True, samesite="lax", path="/"
    )
    return response


def _local(path: str | None, home: str) -> str:
    """A page of this server to return to: its own path, else ``home``; never another site (PFX-03)."""
    if path is None or not path.startswith("/") or path.startswith("//") or "\\" in path:
        return home
    return path
