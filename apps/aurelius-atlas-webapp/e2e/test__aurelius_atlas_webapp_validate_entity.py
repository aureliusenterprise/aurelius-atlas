"""E2E: validate-entity discovery and its bearer challenge through the webapp proxy.

The public resource is the fixed webapp origin's ``/validate-entity`` path. Its
RFC 9728 metadata and the app's auth challenge therefore name addresses on that
same origin, while nginx forwards both requests to the validate-entity API.
"""

from urllib.parse import urljoin

import pytest
from conftest import KEYCLOAK_ISSUER
from playwright.sync_api import Page

VALIDATE_ENTITY_PATH = "/validate-entity/"
VALIDATE_ENTITY_RESOURCE = "https://localhost:18444/validate-entity"
VALIDATE_ENTITY_METADATA_PATH = "/.well-known/oauth-protected-resource/validate-entity"
VALIDATE_ENTITY_METADATA_URL = f"https://localhost:18444{VALIDATE_ENTITY_METADATA_PATH}"


# impact=severe, likelihood=low (discovery is the client's entry point to the API)
@pytest.mark.high
@pytest.mark.covers(rules=["VE-06", "VE-07", "VE-09", "VE-10", "VE-12"])
def test__validate_entity_metadata_is_anonymous_through_the_webapp_proxy(page: Page, root_url: str) -> None:
    """The public resource advertises its issuer and organization scope anonymously (VE-06..VE-10, VE-12)."""
    response = page.request.get(urljoin(root_url, VALIDATE_ENTITY_METADATA_PATH))

    assert response.status == 200
    assert response.headers["content-type"] == "application/json"
    assert response.json() == {
        "resource": VALIDATE_ENTITY_RESOURCE,
        "authorization_servers": [KEYCLOAK_ISSUER],
        "scopes_supported": ["openid", "organization"],
        "bearer_methods_supported": ["header"],
        "resource_name": "Aurelius Atlas validate-entity API",
    }


# impact=severe, likelihood=low (an open aux data plane; the verifier moves rarely)
@pytest.mark.high
@pytest.mark.covers(rules=["VE-03", "VE-08"])
def test__validate_entity_anonymous_request_reaches_the_aux_401(page: Page, root_url: str) -> None:
    """The proxy adds no auth: an anonymous draft gets the app's challenge naming its metadata (VE-03, VE-08)."""
    response = page.request.post(
        urljoin(root_url, VALIDATE_ENTITY_PATH),
        data={"typeName": "m4i_dataset", "attributes": {}},
    )

    assert response.status == 401
    assert response.headers["www-authenticate"] == f'Bearer resource_metadata="{VALIDATE_ENTITY_METADATA_URL}"'
