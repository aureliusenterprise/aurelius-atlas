"""The anonymous RFC 9728 protected-resource metadata route (LM-16, LM-17, LM-19, LM-20).

The route is mounted at the app's own root, outside the lineage router and its bearer
gate: a client that meets a ``401`` must be able to fetch this document without a token.
Only the exact well-known path is registered — no blanket ``/.well-known/*`` route and no
path-form proxy (DD-1069). With no configured public URL the route answers ``404`` (LM-19).
"""

from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse

from aurelius_atlas_lineage_model.discovery import METADATA_PATH, metadata_document, resource_for
from aurelius_atlas_lineage_model.settings import LineageModelSettings


def build_discovery_router(settings: LineageModelSettings) -> APIRouter:
    """The anonymous root metadata router, built from the app's settings (LM-16).

    The router holds the settings, not a verifier: the route has no authentication
    dependency, and the resource is selected only from the configured public URLs.
    """
    router = APIRouter()

    @router.get(METADATA_PATH, include_in_schema=False)
    def protected_resource_metadata(request: Request) -> Response:
        """The RFC 9728 document for the configured resource, or 404 while discovery is off (LM-16)."""
        resource = resource_for(settings.resources, request.headers.get("host"))
        if resource is None:
            return Response(status_code=404)
        return JSONResponse(metadata_document(resource, settings.issuer))

    return router
