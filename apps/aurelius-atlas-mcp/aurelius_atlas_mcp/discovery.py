"""Where an MCP client signs in: the protected resource metadata (RFC 9728) and the challenge (MCP-41..MCP-45).

An MCP client that meets a ``401`` reads ``resource_metadata`` from the challenge, fetches
that document, and signs in at the authorization server it names. This module holds the
pure parts: which public URL a request is answered with, where that URL's metadata lives,
the document, and the challenge text. The route and the gate call them (DD-1058).

The public URLs are configured, never built from a request: the request's ``Host`` only
selects one of them (DD-1061).
"""

from __future__ import annotations

from collections.abc import Sequence
from urllib.parse import urlsplit, urlunsplit

METADATA_PATH = "/.well-known/oauth-protected-resource"
"""The RFC 9728 well-known path, served by the app at its root (MCP-41)."""

SCOPES = ("openid", "organization")
"""The scopes a client asks for: ``organization`` puts the tenant and its groups in the token (DD-581)."""

RESOURCE_NAME = "Aurelius Atlas"
"""The resource's name as a client shows it to the person signing in."""


def resource_for(resource_urls: Sequence[str], host: str | None) -> str | None:
    """The configured public URL whose host is the request's, else the first; None when none is configured (MCP-42).

    :param resource_urls: the configured public MCP URLs, the fallback first
    :param host: the request's ``Host`` header, with or without a port
    :return: the resource URL to answer with
    """
    if not resource_urls:
        return None
    try:
        wanted = urlsplit(f"//{host}").hostname if host else None
    except ValueError:  # a malformed Host selects nothing
        wanted = None
    for url in resource_urls:
        if wanted and urlsplit(url).hostname == wanted:
            return url
    return resource_urls[0]


def metadata_url(resource: str) -> str:
    """The RFC 9728 metadata address of a resource: the well-known path between its host and its path (MCP-43).

    ``https://example.com/mcp`` has its metadata at
    ``https://example.com/.well-known/oauth-protected-resource/mcp``; a resource at a
    host's root has it at the well-known path itself.

    :param resource: a configured public MCP URL
    :return: the URL a client fetches the document from
    """
    parts = urlsplit(resource)
    path = parts.path.rstrip("/")
    return urlunsplit((parts.scheme, parts.netloc, f"{METADATA_PATH}{path}", "", ""))


def metadata_document(resource: str, issuer: str) -> dict[str, object]:
    """The RFC 9728 document: the resource and the one authorization server its tokens come from (MCP-41, MCP-45).

    :param resource: the public MCP URL the client connected to
    :param issuer: the realm the gate verifies tokens against
    :return: the JSON body of the metadata route
    """
    return {
        "resource": resource,
        "authorization_servers": [issuer],
        "scopes_supported": list(SCOPES),
        "bearer_methods_supported": ["header"],
        "resource_name": RESOURCE_NAME,
    }


def challenge(resource: str | None) -> str:
    """The ``WWW-Authenticate`` value of a ``401``: bare without a resource, else naming the metadata (MCP-43, MCP-44).

    :param resource: the resource the request is answered with, or None when none is configured
    :return: the header value
    """
    if resource is None:
        return "Bearer"
    return f'Bearer resource_metadata="{metadata_url(resource)}", scope="{" ".join(SCOPES)}"'
