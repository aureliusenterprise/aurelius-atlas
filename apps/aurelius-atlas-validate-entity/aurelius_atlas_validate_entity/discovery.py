"""Pure RFC 9728 discovery helpers for the validate-entity API (VE-06..VE-10).

An API client that meets a ``401`` reads ``resource_metadata`` from the challenge, fetches that
document, and signs in at the authorization server it names. This module holds the pure parts: which
public URL a request is answered with, where that URL's metadata lives, the document, and the
challenge text. The metadata route and the authentication boundary call them.

The public URLs are configured, never built from a request: the request's ``Host`` only selects one
of them (DD-1061). Unknown or malformed Host values therefore select the first configured URL.
"""

from __future__ import annotations

from collections.abc import Sequence
from urllib.parse import urlsplit, urlunsplit

METADATA_PATH = "/.well-known/oauth-protected-resource"
"""The RFC 9728 well-known path, served by the app at its root (VE-06)."""

RESOURCE_NAME = "Aurelius Atlas validate-entity API"
"""The resource's name as a client shows it (VE-06)."""


def _host_name(host: str | None) -> str | None:
    """The normalized request host name, or None for an absent or malformed Host."""
    if not host:
        return None
    try:
        parts = urlsplit(f"//{host}")
        if (
            not parts.hostname
            or parts.path
            or parts.query
            or parts.fragment
            or "?" in host
            or "#" in host
            or parts.username is not None
            or parts.password is not None
            or parts.netloc.endswith(":")
            or any(character.isspace() for character in host)
        ):
            return None
        _ = parts.port  # Validate the port even though selection ignores it.
    except ValueError:  # a malformed Host selects nothing
        return None
    return parts.hostname.lower()


def resource_for(resource_urls: Sequence[str], host: str | None) -> str | None:
    """The configured public URL whose host is the request's, else the first; None when none is configured (VE-07).

    Host matching ignores case and a port. An unknown or malformed Host selects the first configured
    URL, never a URL constructed from that Host.

    :param resource_urls: the configured public validate-entity URLs, the fallback first
    :param host: the request's ``Host`` header, with or without a port
    :return: the resource URL to answer with
    """
    if not resource_urls:
        return None
    wanted = _host_name(host)
    for url in resource_urls:
        if wanted and (urlsplit(url).hostname or "").lower() == wanted:
            return url
    return resource_urls[0]


def metadata_url(resource: str) -> str:
    """The RFC 9728 metadata address of a resource: the well-known path between its host and its path (VE-08).

    ``https://example.com/validate-entity`` has its metadata at
    ``https://example.com/.well-known/oauth-protected-resource/validate-entity``; a resource at a
    host's root has it at the well-known path itself.

    :param resource: a configured public validate-entity URL
    :return: the URL a client fetches the document from
    """
    parts = urlsplit(resource)
    path = parts.path.rstrip("/")
    return urlunsplit((parts.scheme, parts.netloc, f"{METADATA_PATH}{path}", "", ""))


def metadata_document(resource: str, issuer: str) -> dict[str, object]:
    """The RFC 9728 document with exactly the validate-entity fields (VE-06, VE-07, VE-10).

    Tenant selection reads the organization claim, so the document advertises both ``organization``
    and ``openid`` (VE-06).

    :param resource: the canonical public validate-entity URL the client connected to
    :param issuer: the realm the verifier accepts tokens from
    :return: the JSON body of the metadata route
    """
    return {
        "resource": resource,
        "authorization_servers": [issuer],
        "scopes_supported": ["openid", "organization"],
        "bearer_methods_supported": ["header"],
        "resource_name": RESOURCE_NAME,
    }


def challenge(resource: str | None) -> str | None:
    """The ``WWW-Authenticate`` value naming the metadata, or None without a configured resource (VE-08, VE-09).

    No ``scope`` parameter is added. None tells the authentication boundary to leave the original
    exception headers untouched.

    :param resource: the resource the request is answered with, or None when none is configured
    :return: the header value, or None when discovery is disabled
    """
    if resource is None:
        return None
    return f'Bearer resource_metadata="{metadata_url(resource)}"'
