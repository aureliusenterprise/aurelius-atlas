"""What the signed-in user may do that the webapp cannot read from their token (CLD-14, DD-1009).

``GET /api/aurelius/v1/permissions`` answers whether the user may create, rename and delete classifications. Who
may is their tenant's choice, or the deployment's, and that choice is the server's: the token only carries the
roles. The path is Aurelius's own; no Atlas answer changes.
"""

from aurelius_atlas_core.authorization import Granted
from aurelius_atlas_model.base import AtlasModel
from fastapi import APIRouter

from aurelius_atlas_server.deps import Authorizer
from aurelius_atlas_server.errors import AtlasJSONResponse
from aurelius_atlas_server.openapi import json_response
from aurelius_atlas_server.routes.types import CLASSIFICATION_DEF_PRIVILEGE

__all__ = ["PERMISSIONS", "PermissionsAnswer", "manages_classifications"]

PERMISSIONS = APIRouter(prefix="/api/aurelius/v1", tags=["Permissions"])


class PermissionsAnswer(AtlasModel):
    """What the user may do beyond their token's roles (CLD-14)."""

    manage_classifications: bool


def manages_classifications(authorized: Granted) -> bool:
    """Whether the user may create, update and delete classification definitions, by either privilege (CLD-14)."""
    return all(
        authorized.is_access_allowed(privilege) or authorized.is_access_allowed(own)
        for privilege, own in CLASSIFICATION_DEF_PRIVILEGE.items()
    )


@PERMISSIONS.get(
    "/permissions",
    responses=json_response(PermissionsAnswer, description="What the signed-in user may do (CLD-14)."),
)
async def permissions(authorized: Authorizer) -> AtlasJSONResponse:
    """What the signed-in user may do in their tenant: whether they manage its classifications (CLD-14)."""
    answer = PermissionsAnswer(manage_classifications=manages_classifications(authorized))
    return AtlasJSONResponse(answer.model_dump(by_alias=True))
