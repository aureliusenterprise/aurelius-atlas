"""AUT-11..AUT-15: an API client finds its authorization server (RFC 9728) and the 401 points at it."""

import pytest
from aurelius_atlas_server.discovery import (
    METADATA_PATH,
    challenge,
    metadata_document,
    metadata_url,
    path_form_matches,
    resource_for,
)

API = "https://atlas.example.com/api"
DEDICATED = "https://dashboard.example.com/api"
ROOT = "https://root.example.com/"
ISSUER = "https://keycloak.test/realms/aurelius-atlas"


@pytest.mark.covers("aurelius_atlas_server.discovery.resource_for", rules=["AUT-12", "AUT-14"])
@pytest.mark.parametrize(
    ("host", "expected"),
    [
        ("dashboard.example.com", DEDICATED),
        ("DASHBOARD.example.com:21000", DEDICATED),  # case and port do not matter
        ("DASHBOARD.EXAMPLE.COM", DEDICATED),
        ("atlas.example.com", API),
        ("evil.example.org", API),  # a forged Host selects the fallback, never itself
        (None, API),
        ("[::1", API),  # malformed
    ],
)
def test__the_resource_is_the_configured_url_of_the_requests_host(host: str | None, expected: str) -> None:
    """The Host selects among the configured URLs; anything else gets the first, never a built URL (AUT-12)."""
    assert resource_for((API, DEDICATED), host) == expected


@pytest.mark.covers("aurelius_atlas_server.discovery.resource_for", rules=["AUT-14"])
def test__no_configured_url_means_no_resource() -> None:
    """An install that sets no URL has no resource to answer with."""
    assert resource_for((), "atlas.example.com") is None


@pytest.mark.covers("aurelius_atlas_server.discovery.metadata_url", rules=["AUT-13"])
def test__the_metadata_lives_between_the_host_and_the_path() -> None:
    """RFC 9728 section 3.1: the well-known path is inserted before the resource's path, root included."""
    assert metadata_url(API) == "https://atlas.example.com/.well-known/oauth-protected-resource/api"
    assert metadata_url(ROOT) == "https://root.example.com/.well-known/oauth-protected-resource"
    assert metadata_url("https://atlas.example.com") == "https://atlas.example.com/.well-known/oauth-protected-resource"


@pytest.mark.covers("aurelius_atlas_server.discovery.path_form_matches", rules=["AUT-12"])
@pytest.mark.parametrize(
    ("host", "path", "expected"),
    [
        ("atlas.example.com", "/.well-known/oauth-protected-resource/api", True),
        ("ATLAS.example.com:21000", "/.well-known/oauth-protected-resource/api", True),
        ("dashboard.example.com", "/.well-known/oauth-protected-resource/api", True),
        ("DASHBOARD.EXAMPLE.COM:21000", "/.well-known/oauth-protected-resource/api", True),
        ("evil.example.org", "/.well-known/oauth-protected-resource/api", False),  # host mismatch
        ("atlas.example.com", "/.well-known/oauth-protected-resource/other", False),  # path mismatch
        ("atlas.example.com", METADATA_PATH, False),  # the root form is not a path form
        ("atlas.example.com", "/.well-known/oauth-protected-resource/api/", False),
        (None, "/.well-known/oauth-protected-resource/api", False),
        ("[::1", "/.well-known/oauth-protected-resource/api", False),  # malformed
    ],
)
def test__a_path_form_matches_only_a_configured_host_and_path(
    host: str | None,
    path: str,
    expected: bool,  # noqa: FBT001 - the parametrized pair
) -> None:
    """Host and path must both match one configured resource exactly; otherwise the route answers 404 (AUT-12)."""
    assert path_form_matches((API, DEDICATED), host, path) is expected


@pytest.mark.covers("aurelius_atlas_server.discovery.metadata_document", rules=["AUT-11", "AUT-15"])
@pytest.mark.parametrize(
    ("tenancy_enabled", "scopes"),
    [(False, ["openid"]), (True, ["openid", "organization"])],
)
def test__the_document_names_the_resource_its_issuer_and_the_tenancy_scopes(
    tenancy_enabled: bool,  # noqa: FBT001 - the parametrized pair
    scopes: list[str],
) -> None:
    """The document carries the resource, the one issuer, the tenancy-dependent scopes and the header bearer method."""
    assert metadata_document(API, ISSUER, tenancy_enabled=tenancy_enabled) == {
        "resource": API,
        "authorization_servers": [ISSUER],
        "scopes_supported": scopes,
        "bearer_methods_supported": ["header"],
        "resource_name": "Aurelius Atlas REST API",
    }


@pytest.mark.covers("aurelius_atlas_server.discovery.challenge", rules=["AUT-13", "AUT-14"])
def test__the_challenge_keeps_the_realm_and_names_the_metadata_only_with_a_resource() -> None:
    """With a resource the challenge points at its metadata; without one it stays exactly as before, no scope."""
    assert challenge(API) == (
        'Bearer realm="atlas.com", '
        'resource_metadata="https://atlas.example.com/.well-known/oauth-protected-resource/api"'
    )
    assert challenge(ROOT) == (
        'Bearer realm="atlas.com", resource_metadata="https://root.example.com/.well-known/oauth-protected-resource"'
    )
    assert challenge(None) == 'Bearer realm="atlas.com"'
    assert "scope" not in challenge(API)
