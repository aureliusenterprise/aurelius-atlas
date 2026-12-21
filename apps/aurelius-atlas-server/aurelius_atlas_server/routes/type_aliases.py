"""The tenant's curated type alias vocabulary under ``/api/aurelius/v1/type-aliases`` (7.72, TAL-01..TAL-06).

Each entry names a base entity type and an alias, with its own GUID. The routes read and write the
tenant's own ``type-aliases`` index through its store set (ADR 063). The role ``atlas-read`` grants
reads, and ``atlas-aliases`` gates every change (TAL-06).
"""

from typing import Annotated

from aurelius_atlas_core.type_alias_store import StoredTypeAlias
from aurelius_atlas_model.errors import validate_guid
from fastapi import APIRouter, Depends, Request

from aurelius_atlas_server.authorization import AtlasPrivilege, verify_access
from aurelius_atlas_server.bodies import validate_json_body
from aurelius_atlas_server.deps import Authorizer, StoreSet
from aurelius_atlas_server.errors import AtlasJSONResponse
from aurelius_atlas_server.models import TypeAlias, TypeAliasAnswer, TypeAliasRenameRequest, TypeAliasRequest
from aurelius_atlas_server.openapi import json_response, no_content, request_body

TYPE_ALIASES = APIRouter(prefix="/api/aurelius/v1/type-aliases", tags=["Type aliases"])

ALIASES_RESPONSE = json_response(TypeAliasAnswer, description="The tenant's curated type alias vocabulary (TAL-02).")


async def alias_body(request: Request) -> TypeAliasRequest:
    """The request body as a ``TypeAliasRequest``.

    Raises:
        AtlasError: ``BAD_REQUEST`` for a body that is not JSON or not a ``TypeAliasRequest``.
    """
    return validate_json_body(TypeAliasRequest, await request.body())


type Body = Annotated[TypeAliasRequest, Depends(alias_body)]


async def rename_body(request: Request) -> TypeAliasRenameRequest:
    """The request body as a ``TypeAliasRenameRequest``.

    Raises:
        AtlasError: ``BAD_REQUEST`` for a body that is not JSON or not a ``TypeAliasRenameRequest``.
    """
    return validate_json_body(TypeAliasRenameRequest, await request.body())


type RenameBody = Annotated[TypeAliasRenameRequest, Depends(rename_body)]


@TYPE_ALIASES.get("", responses=ALIASES_RESPONSE)
async def list_type_aliases(store: StoreSet, authorized: Authorizer) -> AtlasJSONResponse:
    """The tenant's curated type aliases, sorted (TAL-02, TAL-06)."""
    verify_access(authorized, AtlasPrivilege.TYPE_ALIAS_READ, "read type aliases")
    aliases = await store.type_aliases.list()
    return AtlasJSONResponse(content=TypeAliasAnswer(aliases=[_answer(alias) for alias in aliases]).to_json())


@TYPE_ALIASES.post(
    "",
    responses=json_response(TypeAliasAnswer, description="The alias added to the vocabulary (TAL-03)."),
    **request_body(TypeAliasRequest, description="The alias to add."),
)
async def create_type_alias(body: Body, store: StoreSet, authorized: Authorizer) -> AtlasJSONResponse:
    """Add one alias to the tenant's vocabulary (TAL-03, TAL-04, TAL-06).

    Raises:
        AtlasError: ``BAD_REQUEST`` for a blank or over-long alias; ``TYPE_ALIAS_ALREADY_EXISTS`` for a
            duplicate; ``UNAUTHORIZED_ACCESS`` without ``TYPE_ALIAS_CREATE``.
    """
    verify_access(authorized, AtlasPrivilege.TYPE_ALIAS_CREATE, f"create type alias {body.alias}")
    alias = await store.type_aliases.create(body.type_name, body.alias)
    return AtlasJSONResponse(content=TypeAliasAnswer(aliases=[_answer(alias)]).to_json())


@TYPE_ALIASES.put(
    "/{guid}",
    responses=json_response(TypeAliasAnswer, description="The alias renamed in the vocabulary (TAL-10)."),
    **request_body(TypeAliasRenameRequest, description="The new alias text."),
)
async def rename_type_alias(guid: str, body: RenameBody, store: StoreSet, authorized: Authorizer) -> AtlasJSONResponse:
    """Rename one alias in the tenant's vocabulary (7.73, TAL-10, TAL-06).

    Raises:
        AtlasError: ``BAD_REQUEST`` for a blank or over-long new alias;
            ``TYPE_ALIAS_NOT_FOUND`` when the old alias is not stored;
            ``TYPE_ALIAS_ALREADY_EXISTS`` when the new alias is already stored;
            ``UNAUTHORIZED_ACCESS`` without ``TYPE_ALIAS_UPDATE``.
    """
    validate_guid("guid", guid)
    verify_access(authorized, AtlasPrivilege.TYPE_ALIAS_UPDATE, f"rename type alias {guid}")
    renamed = await store.type_aliases.rename(guid, body.alias)
    return AtlasJSONResponse(content=TypeAliasAnswer(aliases=[_answer(renamed)]).to_json())


@TYPE_ALIASES.delete("/{guid}", status_code=204, responses=no_content("The alias is removed (TAL-05)."))
async def delete_type_alias(guid: str, store: StoreSet, authorized: Authorizer) -> None:
    """Remove one alias from the tenant's vocabulary (TAL-05, TAL-06).

    Raises:
        AtlasError: ``TYPE_ALIAS_NOT_FOUND`` when the alias is not stored; ``UNAUTHORIZED_ACCESS``
            without ``TYPE_ALIAS_DELETE``.
    """
    validate_guid("guid", guid)
    verify_access(authorized, AtlasPrivilege.TYPE_ALIAS_DELETE, f"delete type alias {guid}")
    await store.type_aliases.delete(guid)


def _answer(alias: StoredTypeAlias) -> TypeAlias:
    """The public JSON shape of one stored alias."""
    return TypeAlias(guid=alias.guid, type_name=alias.type_name, alias=alias.alias)
