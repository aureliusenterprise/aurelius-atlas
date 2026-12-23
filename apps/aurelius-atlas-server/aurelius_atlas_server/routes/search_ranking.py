"""The tenant's search ranking factors under ``/api/aurelius/v1/search/ranking`` (16.9a, RNK-03..RNK-06).

A hybrid search scores each entity by the tenant's factors (HYB-04). The routes read, store and reset them in
the tenant's own ``search-ranking`` index through its store set (RNK-01, DD-1069). The role ``atlas-admin``
grants ``SEARCH_RANKING_MANAGE``, which every route needs (RNK-06, DD-1070). The path is Aurelius's own; no
Atlas answer changes.
"""

from aurelius_atlas_core.search_ranking import DEFAULT_FACTORS, RankingFactors, parse_factors, type_tiers
from aurelius_atlas_core.view_search import CATALOGUE_TYPE_PREFIX
from aurelius_atlas_model.base import AtlasModel
from aurelius_atlas_model.typedef import TypeCategory
from fastapi import APIRouter

from aurelius_atlas_server.authorization import AtlasPrivilege, verify_access
from aurelius_atlas_server.bodies import Body
from aurelius_atlas_server.deps import Authorizer, StoreSet
from aurelius_atlas_server.errors import AtlasJSONResponse
from aurelius_atlas_server.openapi import json_response, request_body
from aurelius_atlas_server.tenant_stores import TenantStores

__all__ = ["SEARCH_RANKING", "RankingAnswer", "RankingFactorsShape"]

SEARCH_RANKING = APIRouter(prefix="/api/aurelius/v1/search", tags=["Search ranking"])


class RankingFactorsShape(AtlasModel):
    """The ranking factors, as the routes take and answer them (RNK-02)."""

    tier_multipliers: dict[str, float]
    text_weight: float
    exact_name_bonus: float
    semantic_weight: float
    semantic_candidates: int
    semantic_minimum: float


class RankingAnswer(AtlasModel):
    """The tenant's factors, the defaults, and each tier's types (RNK-03)."""

    factors: RankingFactorsShape
    defaults: RankingFactorsShape
    tiers: dict[str, list[str]]


RANKING_RESPONSE = json_response(RankingAnswer, description="The tenant's ranking factors, the defaults and tiers.")


def _answer(stores: TenantStores, factors: RankingFactors) -> AtlasJSONResponse:
    """The answer of every route: the factors, the defaults, and the tiers of the tenant's types (RNK-03)."""
    catalogue = stores.registry.typedef_names(TypeCategory.ENTITY)
    tiers = type_tiers(stores.registry, (name for name in catalogue if name.startswith(CATALOGUE_TYPE_PREFIX)))
    return AtlasJSONResponse(
        content={
            "factors": factors.to_json(),
            "defaults": DEFAULT_FACTORS.to_json(),
            "tiers": {str(tier): names for tier, names in tiers.items()},
        }
    )


@SEARCH_RANKING.get("/ranking", responses=RANKING_RESPONSE)
async def get_ranking(found: StoreSet, authorized: Authorizer) -> AtlasJSONResponse:
    """The tenant's ranking factors, read fresh from its index (RNK-03, RNK-06)."""
    verify_access(authorized, AtlasPrivilege.SEARCH_RANKING_MANAGE, "read the search ranking")
    return _answer(found, await found.search_ranking.stored() or DEFAULT_FACTORS)


@SEARCH_RANKING.put(
    "/ranking",
    responses=RANKING_RESPONSE,
    **request_body(RankingFactorsShape, description="The whole set of factors to rank with."),
)
async def put_ranking(body: Body, found: StoreSet, authorized: Authorizer) -> AtlasJSONResponse:
    """Store the tenant's whole set of factors (RNK-04, RNK-06).

    Raises:
        AtlasError: ``RANKING_REFUSED``, one message per problem, for a missing, unknown or out-of-bounds
            factor; ``UNAUTHORIZED_ACCESS`` without ``SEARCH_RANKING_MANAGE``.
    """
    verify_access(authorized, AtlasPrivilege.SEARCH_RANKING_MANAGE, "change the search ranking")
    return _answer(found, await found.search_ranking.put(parse_factors(body)))


@SEARCH_RANKING.delete("/ranking", responses=RANKING_RESPONSE)
async def delete_ranking(found: StoreSet, authorized: Authorizer) -> AtlasJSONResponse:
    """Remove the tenant's factors, so it ranks with the defaults again (RNK-05, RNK-06)."""
    verify_access(authorized, AtlasPrivilege.SEARCH_RANKING_MANAGE, "reset the search ranking")
    return _answer(found, await found.search_ranking.delete())
