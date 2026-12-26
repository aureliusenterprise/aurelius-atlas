"""VE-06..VE-10: validate-entity discovery and its bearer challenge."""

from __future__ import annotations

import pytest
from aurelius_atlas_validate_entity.discovery import (
    METADATA_PATH,
    RESOURCE_NAME,
    challenge,
    metadata_document,
    metadata_url,
    resource_for,
)

API = "https://validate.example.com/validate-entity"
DEDICATED = "https://dashboard.example.com/validate-entity"
ROOT = "https://root.example.com/"
ISSUER = "https://keycloak.test/realms/aurelius-atlas"


@pytest.mark.covers("aurelius_atlas_validate_entity.discovery.resource_for", rules=["VE-07", "VE-09"])
@pytest.mark.parametrize(
    ("host", "expected"),
    [
        ("dashboard.example.com", DEDICATED),
        ("DASHBOARD.example.com:21003", DEDICATED),  # case and port do not matter
        ("validate.example.com", API),
        ("unknown.example.org", API),  # a forged Host selects the fallback, never itself
        (None, API),
        ("[::1", API),  # malformed
        ("dashboard.example.com:bad", API),  # a malformed port is not a host match
        ("https://dashboard.example.com", API),  # a Host is not a URL
        ("user@dashboard.example.com", API),  # userinfo is not a host match
        ("dashboard.example.com:21003 ", API),  # whitespace is malformed
        ("?", API),  # a bare query delimiter is not a host
        ("#", API),  # a bare fragment delimiter is not a host
        ("?#", API),  # both bare delimiters are not a host
        ("dashboard.example.com?", API),  # a trailing query delimiter is malformed
        ("dashboard.example.com#", API),  # a trailing fragment delimiter is malformed
        ("dashboard.example.com?#", API),  # both trailing delimiters are malformed
    ],
)
def test__the_resource_is_the_configured_url_of_the_requests_host(host: str | None, expected: str) -> None:
    """The Host selects among configured URLs; anything else gets the first, never a built URL (VE-07)."""
    assert resource_for((API, DEDICATED), host) == expected


@pytest.mark.covers("aurelius_atlas_validate_entity.discovery.resource_for", rules=["VE-09"])
def test__no_configured_url_means_no_resource() -> None:
    """An empty configuration disables resource selection and discovery (VE-09)."""
    assert resource_for((), "validate.example.com") is None


@pytest.mark.covers("aurelius_atlas_validate_entity.discovery.metadata_url", rules=["VE-08"])
def test__the_metadata_lives_between_the_host_and_the_canonical_path() -> None:
    """Insert the well-known path before the resource path, following the server/data2model/MCP rule.

    That rule removes repeated trailing slashes here; lineage-model is the exception because it
    preserves a non-root trailing slash, so sibling behavior is not claimed to be uniform.
    """
    assert METADATA_PATH == "/.well-known/oauth-protected-resource"
    assert metadata_url(API) == "https://validate.example.com/.well-known/oauth-protected-resource/validate-entity"
    assert metadata_url(ROOT) == "https://root.example.com/.well-known/oauth-protected-resource"
    assert metadata_url("https://validate.example.com") == (
        "https://validate.example.com/.well-known/oauth-protected-resource"
    )
    assert metadata_url("https://validate.example.com/validate-entity///") == (
        "https://validate.example.com/.well-known/oauth-protected-resource/validate-entity"
    )
    assert metadata_url("https://validate.example.com///") == (
        "https://validate.example.com/.well-known/oauth-protected-resource"
    )


@pytest.mark.covers("aurelius_atlas_validate_entity.discovery.metadata_document", rules=["VE-06", "VE-07", "VE-10"])
def test__the_document_has_exact_fields_and_the_configured_issuer() -> None:
    """The document carries the exact VE-06 fields, both scopes, and the one configured issuer (VE-10)."""
    assert RESOURCE_NAME == "Aurelius Atlas validate-entity API"
    document = metadata_document(API, ISSUER)
    assert document == {
        "resource": API,
        "authorization_servers": [ISSUER],
        "scopes_supported": ["openid", "organization"],
        "bearer_methods_supported": ["header"],
        "resource_name": "Aurelius Atlas validate-entity API",
    }


@pytest.mark.covers("aurelius_atlas_validate_entity.discovery.metadata_document", rules=["VE-07"])
@pytest.mark.covers("aurelius_atlas_validate_entity.discovery.challenge", rules=["VE-08"])
def test__the_canonical_resource_and_its_metadata_address_stay_distinct() -> None:
    """The document keeps the canonical resource identifier; only the challenge derives its metadata URL."""
    assert metadata_document(API, ISSUER)["resource"] == API
    assert metadata_document(API, ISSUER)["resource"] != metadata_url(API)
    assert metadata_document(ROOT, ISSUER)["resource"] == ROOT
    assert challenge(API) == (
        'Bearer resource_metadata="https://validate.example.com/.well-known/oauth-protected-resource/validate-entity"'
    )


@pytest.mark.covers("aurelius_atlas_validate_entity.discovery.challenge", rules=["VE-08", "VE-09"])
def test__the_challenge_names_the_metadata_only_with_a_resource() -> None:
    """A configured resource gets the exact bearer challenge; no resource returns None (VE-08, VE-09)."""
    configured = challenge(API)
    assert configured == (
        'Bearer resource_metadata="https://validate.example.com/.well-known/oauth-protected-resource/validate-entity"'
    )
    assert configured is not None
    assert "scope" not in configured
    assert challenge(ROOT) == (
        'Bearer resource_metadata="https://root.example.com/.well-known/oauth-protected-resource"'
    )
    assert challenge(None) is None
