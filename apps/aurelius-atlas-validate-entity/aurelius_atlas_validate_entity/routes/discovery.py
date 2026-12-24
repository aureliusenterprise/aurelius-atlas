"""The anonymous RFC 9728 protected-resource metadata route (VE-06, VE-07, VE-09, VE-10)."""

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from aurelius_atlas_validate_entity.discovery import METADATA_PATH, metadata_document, resource_for
from aurelius_atlas_validate_entity.settings import ValidateEntitySettings


def build_discovery_router(settings: ValidateEntitySettings) -> APIRouter:
    """Build the anonymous metadata router from the configured public resources.

    The request's ``Host`` only selects a configured resource; an empty configuration
    disables discovery. The issuer is read from settings, never fetched (VE-10).
    """
    router = APIRouter()

    @router.get(METADATA_PATH, include_in_schema=False)
    async def discovery(request: Request) -> JSONResponse:
        """Answer the exact metadata document, or 404 when no resource is configured."""
        resource = resource_for(settings.resources, request.headers.get("host"))
        if resource is None:
            raise HTTPException(status_code=404)
        return JSONResponse(metadata_document(resource, settings.issuer))

    return router
