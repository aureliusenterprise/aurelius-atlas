"""DTM-13..DTM-15 and DTM-17: data2model discovery and its bearer challenge."""

from __future__ import annotations

from collections.abc import Callable

import httpx2 as httpx
import pytest
from aurelius_atlas_data2model.discovery import (
    METADATA_PATH,
    RESOURCE_NAME,
    challenge,
    metadata_document,
    metadata_url,
    resource_for,
)

API = "https://data2model.example.com/api"
DEDICATED = "https://dashboard.example.com/api"
ROOT = "https://root.example.com/"
ISSUER = "https://keycloak.test/realms/aurelius-atlas"


@pytest.mark.covers("aurelius_atlas_data2model.discovery.resource_for", rules=["DTM-14"])
@pytest.mark.parametrize(
    ("host", "expected"),
    [
        ("dashboard.example.com", DEDICATED),
        ("DASHBOARD.example.com:21001", DEDICATED),  # case and port do not matter
        ("data2model.example.com", API),
        ("unknown.example.org", API),  # a forged Host selects the fallback, never itself
        (None, API),
        ("[::1", API),  # malformed
        ("dashboard.example.com:bad", API),  # a malformed port is not a host match
        ("https://dashboard.example.com", API),  # a Host is not a URL
    ],
)
def test__the_resource_is_the_configured_url_of_the_requests_host(host: str | None, expected: str) -> None:
    """The Host selects among configured URLs; anything else gets the first, never a built URL (DTM-14)."""
    assert resource_for((API, DEDICATED), host) == expected


@pytest.mark.covers("aurelius_atlas_data2model.discovery.resource_for", rules=["DTM-14"])
def test__no_configured_url_means_no_resource() -> None:
    """An install that sets no URL has no resource to answer with."""
    assert resource_for((), "data2model.example.com") is None


@pytest.mark.covers("aurelius_atlas_data2model.discovery.metadata_url", rules=["DTM-13", "DTM-15"])
def test__the_metadata_lives_between_the_host_and_the_path() -> None:
    """RFC 9728 section 3.1: insert the well-known path before the resource's path, root included."""
    assert METADATA_PATH == "/.well-known/oauth-protected-resource"
    assert metadata_url(API) == "https://data2model.example.com/.well-known/oauth-protected-resource/api"
    assert metadata_url(ROOT) == "https://root.example.com/.well-known/oauth-protected-resource"
    assert metadata_url("https://data2model.example.com") == METADATA_PATH.join(("https://data2model.example.com", ""))


@pytest.mark.covers("aurelius_atlas_data2model.discovery.metadata_document", rules=["DTM-13", "DTM-17"])
def test__the_document_has_exact_fields_and_the_configured_issuer() -> None:
    """The document carries only the DTM-13 fields and the one issuer, with no organization (DTM-13, DTM-17)."""
    assert RESOURCE_NAME == "Aurelius Atlas data2model API"
    document = metadata_document(API, ISSUER)
    assert document == {
        "resource": API,
        "authorization_servers": [ISSUER],
        "scopes_supported": ["openid"],
        "bearer_methods_supported": ["header"],
        "resource_name": "Aurelius Atlas data2model API",
    }
    assert "organization" not in document


@pytest.mark.covers("aurelius_atlas_data2model.discovery.challenge", rules=["DTM-15"])
def test__the_challenge_names_the_metadata_only_with_a_resource() -> None:
    """A configured resource gets the exact bearer challenge; no resource returns None (DTM-15)."""
    configured = challenge(API)
    assert configured == (
        'Bearer resource_metadata="https://data2model.example.com/.well-known/oauth-protected-resource/api"'
    )
    assert configured is not None
    assert "scope" not in configured
    assert challenge(ROOT) == (
        'Bearer resource_metadata="https://root.example.com/.well-known/oauth-protected-resource"'
    )
    assert challenge(None) is None


@pytest.mark.covers("aurelius_atlas_data2model.discovery.challenge", rules=["DTM-15"])
async def test__no_resource_preserves_the_original_401_headers(
    client: httpx.AsyncClient, token: Callable[..., str]
) -> None:
    """Without a resource the existing missing- and invalid-token header behavior stays untouched."""
    missing = await client.post("/extract", json={})
    assert missing.status_code == 401
    assert missing.headers["www-authenticate"] == "Bearer"

    forged = token(audience="other", azp="other")
    invalid = await client.post("/extract", json={}, headers={"authorization": f"Bearer {forged}"})
    assert invalid.status_code == 401
    assert "www-authenticate" not in invalid.headers
