"""Where an API client finds its authorization server: the RFC 9728 metadata and the 401 challenge.

An API client that meets a ``401`` reads ``resource_metadata`` from the challenge, fetches that
document, and signs in at the authorization server it names. This module holds the pure parts: which
public URL a request is answered with, where that URL's metadata lives, the document, and the
challenge text. The metadata route and the authentication middleware call them (DD-1064, DD-1065).

The public URLs are configured, never built from a request: the request's ``Host`` only selects one
of them (DD-1061). Unlike the MCP front door's copy of these functions, the challenge keeps the
server's ``realm="atlas.com"`` and adds no ``scope`` parameter (AUT-13), and the document's scopes
depend on tenancy (AUT-11).
"""

from __future__ import annotations

from collections.abc import Sequence
from urllib.parse import urlsplit, urlunsplit

METADATA_PATH = "/.well-known/oauth-protected-resource"
"""The RFC 9728 well-known path, served by the app at its root (AUT-11)."""

RESOURCE_NAME = "Aurelius Atlas REST API"
"""The resource's name as a client shows it (AUT-11)."""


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
            or parts.username is not None
            or parts.password is not None
            or parts.netloc.endswith(":")
            or any(character.isspace() for character in host)
        ):
            return None
        _ = parts.port
    except ValueError:  # a malformed Host selects nothing
        return None
    return parts.hostname.lower()


def resource_for(resource_urls: Sequence[str], host: str | None) -> str | None:
    """The configured public URL whose host is the request's, else the first; None when none is configured (AUT-12).

    Host matching ignores case and a port. An unknown or malformed Host selects the first configured
    URL, never a URL constructed from that Host.

    :param resource_urls: the configured public REST API URLs, the fallback first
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
    """The RFC 9728 metadata address of a resource: the well-known path between its host and its path (AUT-13).

    ``https://example.com/api`` has its metadata at
    ``https://example.com/.well-known/oauth-protected-resource/api``; a resource at a host's root has
    it at the well-known path itself.

    :param resource: a configured public REST API URL
    :return: the URL a client fetches the document from
    """
    parts = urlsplit(resource)
    path = parts.path.rstrip("/")
    return urlunsplit((parts.scheme, parts.netloc, f"{METADATA_PATH}{path}", "", ""))


def path_form_matches(resource_urls: Sequence[str], host: str | None, path: str) -> bool:
    """Whether a path-form request exactly matches one configured resource's metadata URL (AUT-12).

    Both the host and the path must match: the route answers a path-form request only for a
    configured resource, and a forged ``Host`` or another path answers nothing.

    :param resource_urls: the configured public REST API URLs
    :param host: the request's ``Host`` header, with or without a port
    :param path: the request path, without its query
    :return: whether the request's host and path name one configured resource's metadata address
    """
    wanted = _host_name(host)
    if wanted is None:
        return False
    for url in resource_urls:
        parts = urlsplit(url)
        if wanted == (parts.hostname or "").lower() and path == f"{METADATA_PATH}{parts.path.rstrip('/')}":
            return True
    return False


def metadata_document(resource: str, issuer: str, *, tenancy_enabled: bool) -> dict[str, object]:
    """The RFC 9728 document: the resource and the one authorization server its tokens come from (AUT-11, AUT-15).

    :param resource: the public REST API URL the client connected to
    :param issuer: the realm the verifier accepts tokens from
    :param tenancy_enabled: whether tenancy is on, adding the ``organization`` scope
    :return: the JSON body of the metadata route
    """
    scopes = ["openid", "organization"] if tenancy_enabled else ["openid"]
    return {
        "resource": resource,
        "authorization_servers": [issuer],
        "scopes_supported": scopes,
        "bearer_methods_supported": ["header"],
        "resource_name": RESOURCE_NAME,
    }


def challenge(resource: str | None) -> str:
    """The ``WWW-Authenticate`` value of a ``401``: the realm alone without a resource, else naming the metadata.

    The server's ``realm="atlas.com"`` stays first (AUT-13); no ``scope`` parameter is added (AUT-14).

    :param resource: the resource the request is answered with, or None when none is configured
    :return: the header value
    """
    if resource is None:
        return 'Bearer realm="atlas.com"'
    return f'Bearer realm="atlas.com", resource_metadata="{metadata_url(resource)}"'
