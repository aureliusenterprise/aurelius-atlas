"""LM-16..LM-20: lineage-model discovery and its bearer challenge."""

from __future__ import annotations

import pytest
from aurelius_atlas_lineage_model.discovery import (
    METADATA_PATH,
    RESOURCE_NAME,
    challenge,
    metadata_document,
    metadata_url,
    resource_for,
)

API = "https://lineage-model.example.com/lineage-model"
DEDICATED = "https://dashboard.example.com/lineage-model"
ROOT = "https://root.example.com/"
ISSUER = "https://keycloak.test/realms/aurelius-atlas"


@pytest.mark.covers("aurelius_atlas_lineage_model.discovery.resource_for", rules=["LM-17"])
@pytest.mark.parametrize(
    ("host", "expected"),
    [
        ("dashboard.example.com", DEDICATED),
        ("DASHBOARD.example.com:21002", DEDICATED),  # case and port do not matter
        ("lineage-model.example.com", API),
        ("unknown.example.org", API),  # a forged Host selects the fallback, never itself
        (None, API),
        ("[::1", API),  # malformed
        ("dashboard.example.com:bad", API),  # a malformed port is not a host match
        ("https://dashboard.example.com", API),  # a Host is not a URL
        ("dashboard.example.com:21002/extra", API),  # a path is not part of a Host
        ("dashboard.example.com?next=1", API),  # a query is not part of a Host
        ("dashboard.example.com#fragment", API),  # a fragment is not part of a Host
        ("dashboard.example.com?", API),  # even an empty query delimiter is malformed
        ("dashboard.example.com#", API),  # even an empty fragment delimiter is malformed
        ("dashboard.example.com?#", API),  # combined empty delimiters are malformed
        ("user@dashboard.example.com", API),  # userinfo is not a Host
        ("dashboard.example.com:", API),  # an empty port is malformed
        ("dashboard example.com", API),  # whitespace is malformed
    ],
)
def test__the_resource_is_the_configured_url_of_the_requests_host(host: str | None, expected: str) -> None:
    """The Host selects among configured URLs; anything else gets the first, never a built URL (LM-17)."""
    assert resource_for((API, DEDICATED), host) == expected


@pytest.mark.covers("aurelius_atlas_lineage_model.discovery.resource_for", rules=["LM-19"])
def test__no_configured_url_means_no_resource() -> None:
    """An install that sets no URL has no resource to answer with (LM-19)."""
    assert resource_for((), "lineage-model.example.com") is None


@pytest.mark.covers("aurelius_atlas_lineage_model.discovery.metadata_url", rules=["LM-18"])
def test__the_metadata_lives_between_the_host_and_the_path() -> None:
    """RFC 9728 section 3.1: insert the well-known path before the resource's path, root included (LM-18)."""
    assert METADATA_PATH == "/.well-known/oauth-protected-resource"
    assert metadata_url(API) == ("https://lineage-model.example.com/.well-known/oauth-protected-resource/lineage-model")
    assert metadata_url(ROOT) == "https://root.example.com/.well-known/oauth-protected-resource"
    assert metadata_url("https://lineage-model.example.com") == (
        "https://lineage-model.example.com/.well-known/oauth-protected-resource"
    )
    assert metadata_url("https://example.com/lineage-model/") == (
        "https://example.com/.well-known/oauth-protected-resource/lineage-model/"
    )


@pytest.mark.covers("aurelius_atlas_lineage_model.discovery.metadata_document", rules=["LM-16", "LM-20"])
def test__the_document_has_exact_fields_and_the_configured_issuer() -> None:
    """The document carries the exact fields, organization scope, and one configured issuer (LM-16, LM-20)."""
    assert RESOURCE_NAME == "Aurelius Atlas lineage-model API"
    document = metadata_document(API, ISSUER)
    assert document == {
        "resource": API,
        "authorization_servers": [ISSUER],
        "scopes_supported": ["openid", "organization"],
        "bearer_methods_supported": ["header"],
        "resource_name": "Aurelius Atlas lineage-model API",
    }


@pytest.mark.covers("aurelius_atlas_lineage_model.discovery.challenge", rules=["LM-18", "LM-19"])
def test__the_challenge_names_the_metadata_only_with_a_resource() -> None:
    """A configured resource gets the exact bearer challenge; no resource returns None (LM-18, LM-19)."""
    configured = challenge(API)
    assert configured == (
        'Bearer resource_metadata="https://lineage-model.example.com/.well-known/oauth-protected-resource/lineage-model"'
    )
    assert configured is not None
    assert "scope" not in configured
    assert challenge(ROOT) == (
        'Bearer resource_metadata="https://root.example.com/.well-known/oauth-protected-resource"'
    )
    assert challenge("https://example.com/lineage-model/") == (
        'Bearer resource_metadata="https://example.com/.well-known/oauth-protected-resource/lineage-model/"'
    )
    assert challenge(None) is None
