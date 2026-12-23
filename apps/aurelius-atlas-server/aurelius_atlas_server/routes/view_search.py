"""The search door of the view family: ``POST /api/aurelius/v1/search`` (AVR-01..09, AVR-11, AVR-13).

The door opens on every active entity of the request's tenant (DD-586) and answers 16.1 cards, facet
counts and a total (AVR-08). Its refusals are ``VIEW_REFUSED`` in the Aurelius error shape, one message
per problem (AVR-13, SBM-08); without ``ENTITY_READ`` the answer is ``VIEW_FORBIDDEN`` (AVR-01).
"""

from aurelius_atlas_core.view_search import MODES, ViewSearchEngine
from fastapi import APIRouter, Request

from aurelius_atlas_server.authorization import AtlasPrivilege, is_access_allowed
from aurelius_atlas_server.bodies import Body
from aurelius_atlas_server.deps import Authorizer, StoreSet
from aurelius_atlas_server.embedding import embed_query, query_embedder
from aurelius_atlas_server.errors import AtlasError, AtlasErrorCode
from aurelius_atlas_server.models import ViewSearchAnswer, ViewSearchRequest
from aurelius_atlas_server.openapi import json_response, request_body

VIEW_SEARCH = APIRouter(prefix="/api/aurelius/v1", tags=["View family"])

VIEW_SEARCH_RESULT = json_response(ViewSearchAnswer, description="The door's answer: cards, facets, and total.")

VIEW_SEARCH_BODY = request_body(ViewSearchRequest, required=False, description="The door's request document.")


@VIEW_SEARCH.post("/search", responses=VIEW_SEARCH_RESULT, **VIEW_SEARCH_BODY)
async def search(request: Request, body: Body, found: StoreSet, authorized: Authorizer) -> dict[str, object]:
    """The view door's search: cards, facet counts and a total over every active entity (AVR-08).

    In a meaning mode the query is embedded first, so a server with embedding off answers 404 before the
    door reads the body (ASV-09); the door refuses an empty query itself (ASV-06).
    """
    if not is_access_allowed(authorized, AtlasPrivilege.ENTITY_READ):
        raise AtlasError(AtlasErrorCode.VIEW_FORBIDDEN, authorized.user)
    asked = body if isinstance(body, dict) else {}  # the door itself refuses any other body (AVR-02)
    mode = asked.get("mode") if isinstance(asked.get("mode"), str) else "keyword"
    vector = None
    if mode in MODES[1:]:
        embedder = query_embedder(request)
        query = asked.get("query")
        if isinstance(query, str) and query.strip():
            vector = await embed_query(embedder, query)
    await found.typedef_store.refresh()  # the cards name attributes through the registry (ERD-10, TSS-06)
    # A hybrid search ranks by the tenant's factors (HYB-04, RNK-01); the other modes need none.
    ranking = await found.search_ranking.factors() if mode == "hybrid" else None
    # An empty body asks for everything, as App Search's engine reads one (ASE-04); the door's own
    # refusals answer VIEW_REFUSED through the error handler (AVR-13).
    # The store fills each card's propagated tags with one batched read of the page (VDR-12, DD-836).
    type_aliases = (
        await found.type_aliases.cached() if is_access_allowed(authorized, AtlasPrivilege.TYPE_ALIAS_READ) else None
    )
    return await ViewSearchEngine(
        found.documents, found.registry, found.entity_store, type_aliases=type_aliases
    ).search({} if body is None else body, vector=vector, ranking=ranking)
