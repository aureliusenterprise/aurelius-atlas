"""The app's name, logger and the tool-error posture of a failed upstream (MCP-14, MCP-15)."""

import logging

NAME = "aurelius-atlas-mcp"
"""The app's name: the MCP server name and the logger's name."""

LOGGER = logging.getLogger(NAME)

LIVENESS_STATUS = 200
"""The healthcheck's answer while the process serves (MCP-15, MCP-38).

The front door answers 200, not the 204 the proxy-only aux APIs answer: a
managed edge gateway (GKE) treats a non-200 health response as unhealthy
(DD-962)."""

LIVENESS_PATH = "/liveness"
"""The health route beside the MCP endpoint and one of the paths the gate lets through anonymously (DD-1058)."""

MCP_PATH = "/"
"""The path the MCP Streamable HTTP endpoint answers on (MCP-01)."""

PROTECTED_RESOURCE_METADATA_PATH = "/.well-known/oauth-protected-resource"
"""The RFC 9728 well-known path inserted between the resource host and its path/query (MCP-41, MCP-42)."""

SERVER_ERROR = 500
"""The status from which a catalogue answer is an outage for the relay's wording (MCP-14)."""

BAD_GATEWAY = "upstream unavailable"
"""How a transport failure — an unreachable catalogue — is named to the tool caller (MCP-14)."""
