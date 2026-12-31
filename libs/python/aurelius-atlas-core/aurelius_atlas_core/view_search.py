"""``view_search``: the search door of the view family (AVR-02..09, AVR-11, AVR-13, AVR-14, DD-584 to DD-587).

One door over the entity index for every active entity of a catalogue (``m4i_``) type (DD-586, DD-1031):
the 14.4 engine's machinery — its field table idea, filter, facet and sort composition (DD-523, DD-525) —
pointed at the view's field names (AVR-03) instead of the engine's. The request is the door's own: flat
values, ``limit``/``offset`` paging, ``{cards, facets, total}`` out (AVR-08); the wire the engine keeps for
legacy parity is not reused (DD-584). Each hit's stored document becomes a 16.1 card, so a card holds the
entity's own values plus what the indexer stored; a card of an entity without a document has empty derived
fields (AVR-11, AVS-02).
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, NoReturn
from uuid import UUID

from aurelius_atlas_model.errors import AtlasError, AtlasErrorCode
from aurelius_atlas_model.typedef import TypeCategory
from aurelius_atlas_model.views import EntityCard
from aurelius_atlas_store_es.text_analysis import WORD
from aurelius_atlas_typesystem.entity_type import EntityType
from aurelius_atlas_typesystem.registry import TypeRegistry

from aurelius_atlas_core import es_clauses
from aurelius_atlas_core.app_search_answer import plain
from aurelius_atlas_core.app_search_document import APP_SEARCH_FIELD, QUALITY_TOTALS_FIELD, RELATION_FIELDS
from aurelius_atlas_core.app_search_query import Facet, Search, parse_sort, query_body, text_match
from aurelius_atlas_core.app_search_schema import (
    MAX_FACET_SIZE,
    Engine,
    EngineField,
    Errors,
    Kind,
    filter_clauses,
    known,
)
from aurelius_atlas_core.entity_documents import SearchDocuments
from aurelius_atlas_core.entity_store import WriteStore
from aurelius_atlas_core.free_text import MAX_QUERY_LENGTH
from aurelius_atlas_core.search_aggregator import ASSET_ENTITY_TYPE, OWNER_ATTRIBUTE
from aurelius_atlas_core.search_fields import KEYWORD, field_name, kind_of
from aurelius_atlas_core.search_query import FACET_SIZE, MAX_NEAREST, VectorQuery
from aurelius_atlas_core.search_ranking import DEFAULT_FACTORS, RankingFactors, meaning_scores, type_tiers
from aurelius_atlas_core.stored_entity import StoredEntity
from aurelius_atlas_core.type_alias_store import StoredTypeAlias, canonical_guid
from aurelius_atlas_core.view_derivation import (
    QUALITY_DIMENSIONS,
    Propagations,
    StoredVerdict,
    card_of,
    read_page_propagations,
    read_page_verdicts,
    view_of,
)

VIEW_ENGINE = "view"
"""The door's population by name: every active catalogue entity, typed out by ``filters.typeName`` (AVR-11, AVR-14)."""

CATALOGUE_TYPE_PREFIX = "m4i_"
"""The prefix of the catalogue's own types (the data dictionary, ADR 058): the only types the door holds (AVR-14)."""

HOLDS = (es_clauses.term("state", "ACTIVE"), es_clauses.prefix("typeName", CATALOGUE_TYPE_PREFIX))
"""The door holds every active entity of a catalogue type — with a document or not, unlike the engine's population
(AVR-11, DD-586) — and no entity of another type: Atlas's own types and the server's bookkeeping
(``__AtlasMetricsStat``, ``__AtlasAuditEntry``) are in no answer, facet or total, whatever the filters ask
(AVR-14, DD-1031, superseding DD-586's every type). ``filters.typeName`` narrows within it."""

DEFAULT_LIMIT = 10
MAX_LIMIT = 100
DEFAULT_OFFSET = 0
MAX_OFFSET = 10_000
"""``limit`` is 1 to 100 (10 by default) and ``offset`` 0 to 10,000 (0 by default), the window's end (AVR-07)."""

OPTION_NAMES = ("query", "filters", "facets", "sort", "limit", "offset", "mode")
"""The request's keys; any other is refused (AVR-02, ASV-01)."""

MODES = ("keyword", "semantic", "hybrid")
"""The door's modes (ASV-01): words alone, meaning alone, or both scored together (ADR 059, DD-595)."""

NEAREST_WINDOW = MAX_NEAREST
"""A meaning mode's window: ``offset + limit`` is at most 1,000, 11.4's rule of the same kNN search (ASV-08, DD-441)."""

_NAME_ATTRIBUTES = ("name", "qualifiedName", "description")
"""The card fields matched as words, however many types store them under their own qualified name (AVR-04 as
amended by 18.8/SPA-05: the prose field is ``description``, the m4i dictionary's ``definition`` is retired)."""

FRAGMENT_ATTRIBUTES = ("name", "qualifiedName")
"""The name attributes a query word is also matched inside of (AVR-15, DD-1032); ``description`` keeps whole words."""

FRAGMENT_MIN_LENGTH = 3
"""The shortest query word matched inside a value (AVR-15): a shorter one would match nearly every name."""

FRAGMENT_BOOST = 0.5
"""The score a fragment match adds, below a whole word's (DD-1032)."""

_MATCHED = (
    "typeName",
    "guid",
    "superTypeNames",
    "status",
    "createdBy",
    "updatedBy",
    "labels",
    "classificationNames",
)
"""The table's other text fields a query reaches: exact, as AVR-04 asks — a word matches a whole stored value."""

_TYPE_FIELDS = ("typeName", "superTypeNames")
"""The fields that name an entity's type, which a hybrid search's words never match (HYB-07)."""

EXCLUDED_SCORE = 1e-9
"""The ``min_score`` that leaves an entity scoring 0 out of a hybrid answer, its total and facets (HYB-05)."""

_TOTAL_PARTS = ("score", "count", "total")
"""The quality sub-fields a filter or facet names as ``quality.<dimension>.<part>`` (AVR-03)."""

SERVICE_TYPE = "serviceType"
OWNER = "owner"
"""The door's facet names that may count no field of the index (VSR-01, DD-599).

``serviceType`` is DD-093's ``ServiceTypeAggregator`` over the type counts, so it counts every matched
entity's type and not only the page of cards; ``owner`` counts ``Asset``'s owner attribute where the
registry defines one, and nothing where it does not. The aggregator itself stays for the wire's answers
until 16.6 (VSR-10).
"""

TYPE_ALIAS = "typeAlias"
TYPE_ALIAS_ATTRIBUTE = "typeAlias"
"""The door's facet name over the alias attribute, and the attribute's own name (VSR-11, MMS-09).

``typeAlias`` counts the pair of every matched entity's type and its alias attribute's value, so
the sidebar offers a row per alias a catalogue carries beside the type rows (7.63). Like the two
names above it is always accepted and answers empty where the registry holds nothing (DD-599's
posture, VSR-12); its index path is what the registry defines the attribute under (DD-972).
"""

PAIR_PAGE = 100
PAIR_PAGES = 5
"""The pair count's pages: 100 pairs a page, at most five pages (VSR-13)."""

SOURCE_TYPE = "sourceType"
"""The door's name for the document's source type, ``Technical`` or ``Business`` (RLF-01, LAS-03)."""

RELATIONS = {
    "related.dataDomain": RELATION_FIELDS["m4i_data_domain"],
    "related.dataEntity": RELATION_FIELDS["m4i_data_entity"],
    "related.dataset": RELATION_FIELDS["m4i_dataset"],
    "related.system": RELATION_FIELDS["m4i_system"],
    "related.collection": RELATION_FIELDS["m4i_collection"],
    "related.person": RELATION_FIELDS["m4i_person"],
}
"""The door's relation names and the document's relation field each reads, its GUIDs in ``<field>guid`` (RLF-02,
DD-1090). A facet counts the GUIDs and names each from the documents (RLF-03); a filter takes GUIDs (RLF-04)."""


@dataclass
class DoorRequest:
    """A search request checked against the door's fields, ready to run (AVR-02, ASV-01)."""

    query: str = ""
    filters: list[dict[str, Any]] = field(default_factory=list)
    facets: dict[str, Facet] = field(default_factory=dict)
    sort: list[tuple[str, str]] = field(default_factory=list)
    limit: int = DEFAULT_LIMIT
    offset: int = DEFAULT_OFFSET
    mode: str = "keyword"
    """The door's mode (ASV-01): ``keyword``, or a meaning mode the caller embedded a query for (ASV-03, HYB-01)."""


def name_paths(registry: TypeRegistry) -> dict[str, tuple[str, ...]]:
    """The search paths of each name attribute, by bare name: every entity type's, sorted (AVR-04, DD-586).

    A value of ``name`` is stored under the qualified name of the type that defines it, so the field the door
    calls ``name`` is a set of index paths, one per defining type — ``filters.typeName`` of one type narrows
    it to its one path (DD-586).
    """
    paths: dict[str, set[str]] = {name: set() for name in _NAME_ATTRIBUTES}
    for found_type in registry.types(TypeCategory.ENTITY):
        if not isinstance(found_type, EntityType):
            continue
        for attribute in found_type.all_attributes.values():
            if str(attribute.name) in paths and kind_of(attribute.attribute_type) == KEYWORD:
                paths[str(attribute.name)].add(f"{KEYWORD}.{attribute.qualified_name}")
    return {name: tuple(f"search.{path}" for path in sorted(found)) for name, found in paths.items()}


def alias_path(registry: TypeRegistry) -> str | None:
    """The index path of the alias attribute, whichever entity type defines it (VSR-12, DD-972).

    ``typeAlias`` is inherited from ``m4i_referenceable``, so the door asks the registry where it
    lives rather than naming a type: the path is ``search.<kind>.<qualified name>`` of the first
    entity type that defines it, as the ``owner`` row resolves ``Asset``'s owner attribute (VSR-01).
    None where no entity type defines it, which leaves the facet name accepted and empty (DD-599's
    posture) instead of refused.
    """
    for found_type in registry.types(TypeCategory.ENTITY):
        if not isinstance(found_type, EntityType):
            continue
        attribute = found_type.attribute(TYPE_ALIAS_ATTRIBUTE)
        if attribute is not None and kind_of(attribute.attribute_type) == KEYWORD:
            name = field_name(attribute)
            if name is not None:
                return f"search.{name}"
    return None


def door_fields(registry: TypeRegistry, type_name: str | None = None) -> dict[str, EngineField]:
    """The door's field table (AVR-03): the card's fields, their stored paths, and the quality sub-fields.

    ``type_name`` narrows the per-type fields — ``name``, ``qualifiedName``, ``description`` — to that type's
    own path when it defines them: a filter, facet or sort of one of them then reads a single index field
    (DD-586); without it they hold every type's paths and only filtering and matching reach them.
    """
    paths = name_paths(registry)
    fields: dict[str, EngineField] = {
        "guid": EngineField(Kind.TEXT, path="guid"),
        "typeName": EngineField(Kind.TEXT, path="typeName"),
        "superTypeNames": EngineField(Kind.TEXT, path="superTypeNames"),
        "status": EngineField(Kind.TEXT, path="state"),
        "createTime": EngineField(Kind.NUMBER, path="createTime"),
        "updateTime": EngineField(Kind.NUMBER, path="updateTime"),
        "createdBy": EngineField(Kind.TEXT, path="createdBy"),
        "updatedBy": EngineField(Kind.TEXT, path="updatedBy"),
        "labels": EngineField(Kind.TEXT, path="labels"),
        "classificationNames": EngineField(Kind.TEXT, path=f"search.{KEYWORD}.__traitNames"),
        "governed": EngineField(Kind.BOOL, path="governed", missing=False),
        "stale": EngineField(Kind.BOOL, path=f"{APP_SEARCH_FIELD}.stale", missing=False),
        "hasParent": EngineField(Kind.BOOL, path=f"{APP_SEARCH_FIELD}.hasparent", missing=False),
        SOURCE_TYPE: EngineField(Kind.TEXT, path=f"{APP_SEARCH_FIELD}.sourcetype"),
    }
    for name, relation in RELATIONS.items():
        fields[name] = EngineField(Kind.TEXT, path=f"{APP_SEARCH_FIELD}.{relation}guid")
    for name in _NAME_ATTRIBUTES:
        if type_name is None:
            fields[name] = EngineField(Kind.TEXT, paths=paths[name])
        else:
            single = _path_of(paths[name], type_name, registry)
            fields[name] = (
                EngineField(Kind.TEXT, path=single, text=f"{single}.text")
                if single is not None
                else EngineField(Kind.TEXT)
            )
    owner = None if (asset := registry.entity_type(ASSET_ENTITY_TYPE)) is None else asset.attribute(OWNER_ATTRIBUTE)
    owner_path = None if owner is None else field_name(owner)
    fields[OWNER] = EngineField(Kind.TEXT, path=None if owner_path is None else f"search.{owner_path}")
    fields[SERVICE_TYPE] = EngineField(Kind.TEXT)
    fields[TYPE_ALIAS] = EngineField(Kind.TEXT, path=alias_path(registry))
    # ``Asset``'s owner attribute, however the registry stores it, and the service-type roll-up (VSR-01):
    # both names are always asked for, and count nothing where the registry holds nothing for them (DD-599).
    # The alias row is the same posture for the pair facet and its filter (VSR-11, VSR-12): accepted
    # always, its path whatever type the registry defines the attribute under (DD-972).
    for dimension in QUALITY_DIMENSIONS:
        for part in _TOTAL_PARTS:
            path = f"{QUALITY_TOTALS_FIELD}.{dimension}.{part}"
            fields[f"quality.{dimension}.{part}"] = EngineField(Kind.NUMBER, path=path, missing=0.0)
    return fields


def _path_of(paths: tuple[str, ...], type_name: str, registry: TypeRegistry) -> str | None:
    """The one path of a name attribute that ``type_name``'s entities store, or none when it stores none."""
    entity_type = registry.entity_type(type_name)
    if entity_type is None:
        return None
    for name in _NAME_ATTRIBUTES:
        attribute = entity_type.attribute(name)
        if attribute is not None and kind_of(attribute.attribute_type) == KEYWORD:
            path = f"search.{KEYWORD}.{attribute.qualified_name}"
            return path if path in paths else None
    return None


def query_fields(registry: TypeRegistry, *, types: bool = True) -> dict[str, float]:
    """The fields a query's words are matched in, with their weights (AVR-04, DD-525).

    The words go over every type's analysed name, qualified name and description and over the classification
    names; the other text fields of the table are reached whole — a word matches a type name only by naming it
    exactly. Without ``types``, the type fields are left out: a hybrid search never matches a word on an entity's
    type alone (HYB-07).
    """
    matched = _MATCHED if types else tuple(name for name in _MATCHED if name not in _TYPE_FIELDS)
    fields: dict[str, float] = dict.fromkeys(matched, 1.0)
    for paths in name_paths(registry).values():
        fields.update({f"{path}.text": 1.0 for path in paths})
    return fields


def fragment_paths(registry: TypeRegistry) -> tuple[str, ...]:
    """The keyword paths a query word is matched inside of: every type's name and qualified name (AVR-15)."""
    paths = name_paths(registry)
    return tuple(path for name in FRAGMENT_ATTRIBUTES for path in paths[name])


def fragments(query: str) -> tuple[str, ...]:
    """The query's words matched inside values: each word of at least ``FRAGMENT_MIN_LENGTH``, once (AVR-15).

    A word is a run of word characters, as the ``.text`` sub-field reads one, so ``te*`` is the too-short ``te``.
    """
    found = (word.lower() for word in WORD.findall(query))
    return tuple(dict.fromkeys(word for word in found if len(word) >= FRAGMENT_MIN_LENGTH))


def parse(body: object, fields: Mapping[str, EngineField]) -> DoorRequest:
    """The request checked against the door's fields, one message per refusal (AVR-02, AVR-13).

    ``facets`` is a list of field names or an object of them with a ``size`` (1 to 250, 10 by default);
    ``sort`` is a field or ``_score`` with ``asc`` or ``desc``, or a list (AVR-05, AVR-06). A facet or sort of
    a field with no single stored value is refused (AVR-05), unless ``fields`` narrowed it (DD-586). A facet
    counts a quality score sub-field as a named field (DD-587); any other number field is refused (AVR-05).

    Raises:
        AtlasError: ``VIEW_REFUSED`` with every problem found.
    """
    if not isinstance(body, dict):
        _refuse(["The request body must be a JSON object"])
    errors = Errors(fields)
    for key in body:
        if key not in OPTION_NAMES:
            errors.add(f"The request holds an unknown option: {key}")
    request = DoorRequest(query=_query(body, errors))
    request.mode = _mode(body, errors)
    if (filters := body.get("filters")) is not None:
        request.filters = [filter_clauses(filters, errors, "Filters")]
    if (facets := body.get("facets")) is not None:
        request.facets = _facets(facets, fields, errors)
    request.sort = _sort(body, fields, errors)
    request.limit = _bounded(body, "limit", (1, MAX_LIMIT), DEFAULT_LIMIT, errors)
    request.offset = _bounded(body, "offset", (DEFAULT_OFFSET, MAX_OFFSET), DEFAULT_OFFSET, errors)
    if request.mode != "keyword":
        _checked_for_meaning(request, errors)
    if errors.messages:
        _refuse(errors.messages)
    return request


def _sort(body: dict[str, Any], fields: Mapping[str, EngineField], errors: Errors) -> list[tuple[str, str]]:
    """The requested sort; of a field with no single stored value, refused (AVR-05, DD-586)."""
    if (sort := body.get("sort")) is None:
        return []
    requested = parse_sort(sort, errors)
    for name, _direction in requested:
        if name != "_score" and fields[name].path is None:
            errors.add(f"Sort by {name} needs one stored value: filters.typeName must name one type")
    return requested


def _mode(body: dict[str, Any], errors: Errors) -> str:
    """The requested mode, ``keyword`` where the body leaves it out; any other value is refused (ASV-01)."""
    if (mode := body.get("mode")) is None:
        return "keyword"
    if not isinstance(mode, str) or mode not in MODES:
        errors.add(f"Mode must be one of: {', '.join(MODES)}")
        return "keyword"
    return mode


def _checked_for_meaning(request: DoorRequest, errors: Errors) -> None:
    """A meaning mode's own refusals, beside the shared ones (ASV-06, ASV-07, ASV-08).

    The query must carry words to embed, the order can only be by score, and the window stays
    inside 11.4's (DD-441): a kNN search cannot page past its own ``k``.
    """
    if not request.query.strip():
        errors.add(f"A {request.mode} search needs a query to embed")
    for name, direction in request.sort:
        if name != "_score" or direction != "desc":
            errors.add(f"A {request.mode} search answers by score descending only")
            break
    if request.offset + request.limit > NEAREST_WINDOW:
        errors.add(f"A {request.mode} search answers at most {NEAREST_WINDOW} entities: offset + limit is over it")


def _query(body: dict[str, Any], errors: Errors) -> str:
    """The query text, within the length limit; empty matches every document (AVR-02, AVR-04)."""
    if (query := body.get("query", "")) is None:
        return ""
    if not isinstance(query, str):
        errors.add("Query must be a string")
        return ""
    if len(query) > MAX_QUERY_LENGTH:
        errors.add(f"Query must be at most {MAX_QUERY_LENGTH} characters")
    return query


def _facets(facets: object, fields: Mapping[str, EngineField], errors: Errors) -> dict[str, Facet]:
    """Each asked field's facet, in request order; only fields with one stored value can be counted (AVR-05)."""
    if not isinstance(facets, (dict, list)):
        errors.add("Facets must be a list of field names or an object of them")
        return {}
    asked = facets.items() if isinstance(facets, dict) else ((name, {}) for name in facets)
    parsed: dict[str, Facet] = {}
    for name, options in asked:
        if known(name, errors, "Facets") is None:
            continue
        if name == TYPE_ALIAS:
            # Counted outside the terms aggregations: the pair of type and alias is a ``composite``
            # the door pages (VSR-11, VSR-13), so no lone ``terms`` of the alias path is ever asked.
            parsed[name] = Facet(_size(name, options, errors), {"_count": "desc"})
            continue
        if name in (SERVICE_TYPE, OWNER) and fields[name].path is None:
            # Counted outside the index: ``serviceType`` is summed from the type counts in the answer and an
            # ``owner`` the registry never defined counts no one. Both are asked for and answered empty
            # rather than refused (VSR-01, DD-599).
            parsed[name] = Facet(_size(name, options, errors), {"_count": "desc"})
            continue
        if fields[name].kind is Kind.NUMBER and not name.startswith("quality."):
            errors.add(f"Facet for {name}: number fields hold no values to count")
            continue
        if fields[name].path is None:
            errors.add(f"Facet for {name}: the field holds no single value to count")
            continue
        parsed[name] = Facet(_size(name, options, errors), {"_count": "desc"})
    return parsed


def _size(name: object, options: object, errors: Errors) -> int:
    """A facet's asked size, the default kept with the problem named when it is no size (AVR-05)."""
    if not isinstance(options, dict):
        errors.add(f"Facet for {name} must be an object with a size")
        return 10
    size = options.get("size", 10)
    if not isinstance(size, int) or isinstance(size, bool) or not 1 <= size <= MAX_FACET_SIZE:
        errors.add(f"Facet size for {name} must be between 1 and {MAX_FACET_SIZE}")
        return 10
    return size


def _bounded(body: dict[str, Any], name: str, bounds: tuple[int, int], default: int, errors: Errors) -> int:
    """A page number of the body within its bounds, ``default`` where the body leaves it out (AVR-07)."""
    if (value := body.get(name)) is None:
        return default
    least, most = bounds
    if not isinstance(value, int) or isinstance(value, bool) or not least <= value <= most:
        errors.add(f"{name.title()} must be between {least} and {most}")
        return default
    return value


def _refuse(messages: list[str]) -> NoReturn:
    """Answer every problem found as the door's refusal (AVR-13): the Atlas shape, one message each.

    Raises:
        AtlasError: ``VIEW_REFUSED`` always.
    """
    raise AtlasError(AtlasErrorCode.VIEW_REFUSED, "; ".join(messages), messages=messages)


class ViewSearchEngine:
    """The search door over ``documents``' entity index, typed by ``registry`` (AVR-08, DD-584).

    ``store`` lets the door fill each card's propagated classifications with one batched read of the page
    (VDR-12, DD-836); without it the door answers the field empty, as a door that reads none does (DD-835).
    """

    def __init__(
        self,
        documents: SearchDocuments,
        registry: TypeRegistry,
        store: WriteStore | None = None,
        type_aliases: Sequence[StoredTypeAlias] | None = None,
    ) -> None:
        """The door reading ``documents`` and naming attributes and fields through ``registry``.

        ``store`` fills each card's propagated classifications over the whole page (VDR-12, DD-836).
        ``type_aliases`` resolves stored GUIDs for display and alias filters when supplied.
        """
        self._documents = documents
        self._registry = registry
        self._store = store
        self._type_aliases = type_aliases

    async def search(
        self, body: object, *, vector: Sequence[float] | None = None, ranking: RankingFactors | None = None
    ) -> dict[str, Any]:
        """The answer to a search request: ``{cards, facets, total}`` (AVR-08).

        In a meaning mode, ``vector`` is the query's embedding and the door answers the nearest
        among those it holds, the filters inside the kNN search (ASV-03, DD-596). The answer's
        ``total`` and facets count the kNN search's hits, not the whole population (ASV-04, DD-597).
        In the hybrid mode, ``ranking`` is the tenant's factors, the defaults when None: the word matches
        and the meaning candidates are scored on one scale and counted together (HYB-01..08, DD-1066).

        Raises:
            AtlasError: ``VIEW_REFUSED`` for a request the door refuses (AVR-02, AVR-13).
        """
        fields = door_fields(self._registry, _single_type(body))
        request = parse(_rewrite_alias_filters(body, self._type_aliases, self._registry), fields)
        search = Search(
            engine=Engine(VIEW_ENGINE, HOLDS, fields),
            query="" if request.mode == "semantic" else request.query,
            # The pure semantic mode matches no words, as in 11.4 (DD-441); the text still had to carry them (ASV-06).
            filters=request.filters,
            facets={
                name: [facet] for name, facet in request.facets.items() if name != TYPE_ALIAS and name not in RELATIONS
            },
            sort=request.sort,
            size=request.limit,
            start=request.offset,
            search_fields=query_fields(self._registry, types=request.mode != "hybrid"),
            fragments=() if request.mode == "semantic" else fragments(request.query),
            fragment_fields=fragment_paths(self._registry),
            fragment_boost=FRAGMENT_BOOST,
            vector=None
            if vector is None or request.mode != "semantic"
            else VectorQuery(tuple(vector), request.offset + request.limit, 1.0),
        )
        asked = _asked(search, request)
        for name, facet in request.facets.items():
            if name in RELATIONS:
                asked["aggs"][_related(name)] = _relation_agg(name, facet.size)
        if request.mode == "hybrid" and vector is not None:
            asked["query"] = await self._hybrid_query(search, vector, ranking or DEFAULT_FACTORS)
        response = await self._documents.search_app_search(**asked)
        hits = response["hits"]
        aggregations = response.get("aggregations") or {}
        facets = _answered_facets({n: f for n, f in request.facets.items() if n not in RELATIONS}, aggregations)
        for name, facet in request.facets.items():
            if name in RELATIONS:
                facets[name] = _relation_rows(name, aggregations.get(_related(name), {}), facet.size)
        facets = {name: facets[name] for name in request.facets if name in facets}
        if SERVICE_TYPE in request.facets:
            feed = aggregations.get(_FEED, aggregations.get("typeName#0", {})).get("buckets", [])
            facets[SERVICE_TYPE] = _service_types(self._registry, feed)[: request.facets[SERVICE_TYPE].size]
        if TYPE_ALIAS in request.facets:
            facets[TYPE_ALIAS] = await self._pair_rows(
                search, asked, request.facets[TYPE_ALIAS].size, self._type_aliases
            )
        entities = [_stored(hit["_source"]) for hit in hits["hits"]]
        # The page's propagated tags and refused verdicts ride its cards, one batched read each (VDR-12, VDR-13).
        propagated = await read_page_propagations(self._store, entities) if self._store is not None else {}
        verdicts = await read_page_verdicts(self._store, entities) if self._store is not None else {}
        return {
            "cards": [
                _card(
                    entity,
                    self._registry,
                    propagated.get(entity.guid),
                    verdicts.get(entity.guid),
                    self._type_aliases,
                ).to_json()
                for entity in entities
            ],
            "facets": facets,
            "total": int(hits["total"]["value"]),
        }

    async def _hybrid_query(self, search: Search, vector: Sequence[float], factors: RankingFactors) -> dict[str, Any]:
        """The hybrid query: the word matches and the meaning candidates, scored on one scale (HYB-01..05, DD-1067).

        Two small reads come first: the meaning candidates' similarities (HYB-02) and the best text score
        (HYB-03). The query then holds every word match and every candidate whose meaning score reaches
        ``semanticMinimum`` in its filter, which scores nothing; its ``should`` clauses add the weighted text
        score, the exact name bonus and each candidate's weighted meaning score; and a ``function_score``
        multiplies by the tier's multiplier, leaving out an entity that scores 0 (HYB-04, HYB-05).
        """
        holds = [*search.engine.holds, *search.filters]
        text = text_match(search)
        meaning = meaning_scores(await self._similarities(search, vector, factors, holds))
        best = await self._best_text_score(search, text, holds) if factors.text_weight > 0 else 0.0
        eligible = sorted(guid for guid, score in meaning.items() if score >= factors.semantic_minimum)
        population = [text, *([{"ids": {"values": eligible}}] if eligible else [])]
        scoring: list[dict[str, Any]] = []
        if best > 0:
            scoring.append({"bool": {"must": [text], "boost": factors.text_weight / best}})
        bonus = factors.text_weight * factors.exact_name_bonus
        names = name_paths(self._registry)["name"]
        if bonus > 0 and names:
            query = search.query.strip()
            exact = [{"term": {path: {"value": query, "case_insensitive": True}}} for path in names]
            scoring.append({"constant_score": {"filter": es_clauses.should(exact), "boost": bonus}})
        scoring += [
            {"constant_score": {"filter": {"ids": {"values": [guid]}}, "boost": factors.semantic_weight * score}}
            for guid, score in sorted(meaning.items())
            if score > 0 and factors.semantic_weight > 0
        ]
        catalogue = self._registry.typedef_names(TypeCategory.ENTITY)
        tiers = type_tiers(self._registry, (name for name in catalogue if name.startswith(CATALOGUE_TYPE_PREFIX)))
        return {
            "function_score": {
                "query": {"bool": {"filter": [*holds, es_clauses.should(population)], "should": scoring}},
                "functions": [
                    {"filter": es_clauses.terms("typeName", names_of_tier), "weight": factors.multiplier(tier)}
                    for tier, names_of_tier in tiers.items()
                    if names_of_tier
                ],
                "score_mode": "first",
                "boost_mode": "multiply",
                "min_score": EXCLUDED_SCORE,
            }
        }

    async def _similarities(
        self, search: Search, vector: Sequence[float], factors: RankingFactors, holds: list[dict[str, Any]]
    ) -> dict[str, float]:
        """The meaning candidates and their kNN scores, a monotone image of the similarity (HYB-02)."""
        if factors.semantic_candidates == 0 or factors.semantic_weight == 0:
            return {}
        nearest = VectorQuery(tuple(vector), factors.semantic_candidates, 1.0)
        response = await self._documents.search_app_search(
            query=None,
            knn=es_clauses.knn(nearest, es_clauses.filter_(holds)),
            sort=[{"_score": {"order": "desc"}}],
            aggs={},
            from_=0,
            size=factors.semantic_candidates,
            index=search.engine.index,
        )
        return {str(hit["_id"]): float(hit["_score"]) for hit in response["hits"]["hits"]}

    async def _best_text_score(self, search: Search, text: dict[str, Any], holds: list[dict[str, Any]]) -> float:
        """The highest text score of the query among the entities the filters allow; 0 when none matches (HYB-03)."""
        response = await self._documents.search_app_search(
            query=es_clauses.bool_(filter=holds, must=[text]),
            sort=[{"_score": {"order": "desc"}}],
            aggs={},
            from_=0,
            size=1,
            index=search.engine.index,
        )
        hits = response["hits"]["hits"]
        return float(hits[0]["_score"]) if hits else 0.0

    async def _pair_rows(
        self,
        search: Search,
        asked: dict[str, Any],
        size: int,
        type_aliases: Sequence[StoredTypeAlias] | None = None,
    ) -> list[dict[str, Any]]:
        """The ``typeAlias`` answer: one ``{value, count, typeName}`` per type and alias pair (VSR-11, VSR-13).

        A ``composite`` over the type and the alias path counts the pairs of the same matched documents as
        the search, paged by ``after_key`` until a short page or five pages (VSR-13). A bucket whose alias is
        missing or empty is left out (VSR-11): an entity with no alias counts in no pair. The rows order by
        count down, then alias, then type, and the asked size caps them.
        """
        path = search.engine.fields[TYPE_ALIAS].path
        if path is None:
            return []
        sources = [
            {"type": {"terms": {"field": "typeName"}}},
            {"alias": {"terms": {"field": path, "missing_bucket": True}}},
        ]
        buckets: list[dict[str, Any]] = []
        after: dict[str, Any] | None = None
        for _page in range(PAIR_PAGES):
            composite: dict[str, Any] = {"size": PAIR_PAGE, "sources": sources}
            if after is not None:
                composite["after"] = after
            response = await self._documents.search_app_search(
                query=asked["query"],
                sort=[],
                aggs={_PAIRS: {"composite": composite}},
                from_=0,
                size=0,
                index=asked["index"],
                knn=asked["knn"],
            )
            counts = (response.get("aggregations") or {}).get(_PAIRS) or {}
            page_buckets = counts.get("buckets") or []
            buckets += page_buckets
            after = counts.get("after_key")
            if len(page_buckets) < PAIR_PAGE or after is None:
                break
        return _fold_pairs(buckets, size, type_aliases, self._registry)


_FEED = "$serviceTypes#0"
"""The door's private type count feeding ``serviceType``: DD-093's facet size of 100 values, asked only when
no asked facet is a wide enough type count (DD-599)."""

_PAIRS = "$typeAliases#0"
"""The door's private pair count feeding ``typeAlias``: a ``composite`` over type and alias, asked only when
that facet is (VSR-11)."""


def _related(name: str) -> str:
    """The aggregation name of a relation facet: the door's private name, never a field's (RLF-03)."""
    return f"$related:{name}#0"


def _relation_agg(name: str, size: int) -> dict[str, Any]:
    """A relation facet's count: the GUIDs, with one document per GUID to read the name from (RLF-03, DD-1091)."""
    relation = RELATIONS[name]
    lists = [f"{APP_SEARCH_FIELD}.{relation}", f"{APP_SEARCH_FIELD}.{relation}guid"]
    return {
        **es_clauses.terms_agg(f"{APP_SEARCH_FIELD}.{relation}guid", size),
        "aggs": {"named": {"top_hits": {"size": 1, "_source": lists}}},
    }


def _relation_rows(name: str, counts: Mapping[str, Any], size: int) -> list[dict[str, Any]]:
    """A relation facet's ``{value, count, guid}`` entries, by count down, then name, then GUID (RLF-03, DD-1091).

    The relation's name and GUID lists of a document are parallel, in stored order (AVS-02), so a GUID's name is
    the name at its position in the bucket's document; a GUID the lists do not pair, or pair with no name, answers
    its GUID as the name.
    """
    relation = RELATIONS[name]
    rows: list[dict[str, Any]] = []
    for bucket in counts.get("buckets", []):
        guid = str(bucket["key"])
        if not guid:
            continue
        hits = ((bucket.get("named") or {}).get("hits") or {}).get("hits") or []
        document = (hits[0].get("_source") or {}).get(APP_SEARCH_FIELD, {}) if hits else {}
        names = _listed(document.get(relation))
        guids = _listed(document.get(f"{relation}guid"))
        position = guids.index(guid) if guid in guids else -1
        named = names[position] if 0 <= position < len(names) else None
        value = named or guid
        rows.append({"value": value, "count": int(bucket["doc_count"]), "guid": guid})
    rows.sort(key=lambda row: (-row["count"], row["value"], row["guid"]))
    return rows[:size]


def _listed(value: object) -> list[str | None]:
    """A stored list field: a lone value becomes a list of one, a missing one an empty list; a ``None`` entry, a
    relation without a name, stays ``None``.
    """  # noqa: D205 - one sentence
    if value is None:
        return []
    items = value if isinstance(value, list) else [value]
    return [None if item is None else str(item) for item in items]


def _applicable_types(registry: TypeRegistry | None, type_name: str) -> set[str]:
    """The types an alias may name, including the registry's supertypes when it knows them."""
    entity_type = registry.entity_type(type_name) if registry is not None else None
    return set(entity_type.type_and_all_super_types) if entity_type is not None else {type_name}


def _text_aliases(
    stored: str, applicable: set[str], type_aliases: Sequence[StoredTypeAlias] | None
) -> list[StoredTypeAlias]:
    """The vocabulary entries matching one legacy display alias in an applicable type."""
    if type_aliases is None:
        return []
    normalized = stored.strip().casefold()
    return [
        entry
        for entry in type_aliases
        if entry.alias.strip().casefold() == normalized and entry.type_name in applicable
    ]


def _guid_aliases(
    stored: str, applicable: set[str], type_aliases: Sequence[StoredTypeAlias] | None
) -> list[StoredTypeAlias]:
    """The vocabulary entries with one stored GUID in an applicable type."""
    if type_aliases is None:
        return []
    guid = canonical_guid(stored)
    return [entry for entry in type_aliases if canonical_guid(entry.guid) == guid and entry.type_name in applicable]


def _pair_row(
    bucket: Mapping[str, Any],
    type_aliases: Sequence[StoredTypeAlias] | None,
    registry: TypeRegistry | None,
) -> tuple[tuple[str, str], dict[str, Any]] | None:
    """Resolve one aggregation bucket to its display row and merge identity.

    Text aliases keep their exact stored identity unless exactly one vocabulary entry applies, so legacy
    spellings differing only by case remain separate rows. A stored GUID must resolve to an entry in the
    same type hierarchy; when a vocabulary is supplied, an unknown UUID-shaped value remains a legacy text
    row, while without a vocabulary UUID-shaped values are left out.
    """
    stored = plain(bucket["key"]["alias"])
    if stored in (None, ""):
        return None
    type_name = str(bucket["key"]["type"])
    row: dict[str, Any] = {"value": stored, "count": int(bucket["doc_count"]), "typeName": type_name}
    identity = f"text:{stored}"
    applicable = _applicable_types(registry, type_name)
    try:
        UUID(stored)
    except ValueError:
        candidates = _text_aliases(stored, applicable, type_aliases)
        if len(candidates) == 1:
            row["value"] = candidates[0].alias
            row["guid"] = candidates[0].guid
            identity = candidates[0].guid
    else:
        matching = _guid_aliases(stored, applicable, type_aliases)
        if matching:
            row["value"] = matching[0].alias
            row["guid"] = matching[0].guid
            identity = canonical_guid(stored)
        elif type_aliases is None:
            # Without a vocabulary a UUID-shaped value cannot be told apart from a known GUID.
            return None
        elif any(canonical_guid(entry.guid) == canonical_guid(stored) for entry in type_aliases):
            # A GUID known to the vocabulary but outside this type hierarchy is not legacy text.
            return None
        else:
            candidates = _text_aliases(stored, applicable, type_aliases)
            if len(candidates) == 1:
                row["value"] = candidates[0].alias
                row["guid"] = candidates[0].guid
                identity = candidates[0].guid
    return (type_name, identity), row


def _fold_pairs(
    buckets: Sequence[Mapping[str, Any]],
    size: int,
    type_aliases: Sequence[StoredTypeAlias] | None = None,
    registry: TypeRegistry | None = None,
) -> list[dict[str, Any]]:
    """Each type and alias pair's row, most counted first; a pair with no alias left out (VSR-11).

    A bucket's ``key`` names the type and the alias; the alias is missing on a bucket of an entity without
    one, and empty on one whose attribute holds the empty string, so neither counts as an alias row.
    """
    by_pair: dict[tuple[str, str], dict[str, Any]] = {}
    for bucket in buckets:
        resolved = _pair_row(bucket, type_aliases, registry)
        if resolved is None:
            continue
        key, row = resolved
        existing = by_pair.get(key)
        if existing is None:
            by_pair[key] = row
        else:
            existing["count"] += row["count"]
    rows = list(by_pair.values())
    rows.sort(key=lambda row: (-row["count"], str(row["value"]), str(row["typeName"])))
    return rows[:size]


def _asked(search: Search, request: DoorRequest) -> dict[str, Any]:
    """The search's query body, with the whole type count bolted on when ``serviceType`` needs a feed of
    its own: the roll-up counts every matched entity's type, and a short asked type facet leaves some out
    (DD-093, DD-599).
    """  # noqa: D205 - one sentence
    body = query_body(search)
    if SERVICE_TYPE in request.facets:
        asked = request.facets.get("typeName")
        if (asked is None or asked.size < FACET_SIZE) and search.engine.fields["typeName"].path is not None:
            body["aggs"][_FEED] = es_clauses.terms_agg("typeName", FACET_SIZE + 1)
    return body


def _service_types(registry: TypeRegistry, buckets: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """``ServiceTypeAggregator``: the type counts added up by service type, those counted none left out
    (VSR-01, DD-093).
    """  # noqa: D205 - one sentence
    totals = dict.fromkeys(registry.all_service_types(), 0)
    for bucket in buckets:
        entity_type = registry.entity_type(plain(bucket["key"]))
        service = None if entity_type is None else entity_type.service_type
        if service in totals:
            totals[service] += bucket["doc_count"]
    return [
        {"value": service, "count": count}
        for service, count in sorted(
            ((service, count) for service, count in totals.items() if count), key=lambda item: (-item[1], item[0])
        )
    ]


def _alias_alternatives(
    value: str,
    type_name: str | None,
    normalized: Mapping[str, Sequence[StoredTypeAlias]],
    registry: TypeRegistry,
) -> list[str]:
    """Keep matching vocabulary GUIDs beside legacy text, restricted to its type hierarchy.

    A UUID-shaped value is a GUID only when it resolves to a vocabulary entry. An unknown UUID-shaped
    value stays legacy text, while a known GUID also keeps its canonical lower-case form (DD-1047, DD-1049).
    A known GUID outside the applicable hierarchy keeps those forms and still expands applicable
    alias-label candidates.
    """
    candidates = list(normalized.get(value.strip().casefold(), ()))
    applicable = _applicable_types(registry, type_name) if type_name is not None else None
    if applicable is not None:
        candidates = [entry for entry in candidates if entry.type_name in applicable]
    try:
        UUID(value)
    except ValueError:
        if not candidates:
            return [value]
        return list(dict.fromkeys([*(entry.guid for entry in candidates), value]))
    guid = canonical_guid(value)
    matching = [entry for entries in normalized.values() for entry in entries if canonical_guid(entry.guid) == guid]
    applicable_matching = [entry for entry in matching if applicable is None or entry.type_name in applicable]
    if applicable_matching:
        return list(
            dict.fromkeys(
                [
                    guid,
                    value,
                    *(entry.guid for entry in applicable_matching),
                    *(entry.guid for entry in candidates),
                ]
            )
        )
    if matching:
        # A known GUID keeps its canonical and stored forms; applicable alias-label candidates still expand.
        return list(dict.fromkeys([guid, value, *(entry.guid for entry in candidates)]))
    if candidates:
        return list(dict.fromkeys([*(entry.guid for entry in candidates), value]))
    return [value]


def _rewrite_alias_value(
    value: object,
    type_name: str | None,
    normalized: Mapping[str, Sequence[StoredTypeAlias]],
    registry: TypeRegistry,
) -> list[object]:
    """Rewrite one scalar or list of alias values, retaining non-string values unchanged."""
    values = value if isinstance(value, list) else [value]
    rewritten: list[object] = []
    for item in values:
        if isinstance(item, str):
            rewritten.extend(_alias_alternatives(item, type_name, normalized, registry))
        else:
            rewritten.append(item)
    return list(dict.fromkeys(rewritten))


def _filter_type(node: object) -> str | None:
    """The single type named directly by a filter node, if it has one."""
    if not isinstance(node, dict):
        return None
    value = node.get("typeName")
    if isinstance(value, str):
        return value
    if isinstance(value, list) and len(value) == 1 and isinstance(value[0], str):
        return value[0]
    return None


def _rewrite_filter_node(
    node: object,
    inherited_type: str | None,
    normalized: Mapping[str, Sequence[StoredTypeAlias]],
    registry: TypeRegistry,
) -> object:
    """Recursively rewrite alias filters while carrying the enclosing type through ``all``, ``any`` and ``none``.

    A single type in a sibling ``all`` branch also scopes the other branches when no enclosing type is known.
    """
    if not isinstance(node, dict):
        return node
    result = dict(node)
    own_type = _filter_type(result)
    if own_type is None:
        own_type = inherited_type
    all_nodes = result.get("all")
    if isinstance(all_nodes, list):
        sibling_types = {type_name for item in all_nodes if (type_name := _filter_type(item)) is not None}
        if own_type is None and len(sibling_types) == 1:
            own_type = next(iter(sibling_types))
    for key in ("all", "any", "none"):
        if isinstance(result.get(key), list):
            result[key] = [_rewrite_filter_node(item, own_type, normalized, registry) for item in result[key]]
    alias = result.get(TYPE_ALIAS)
    if isinstance(alias, (str, list)):
        result[TYPE_ALIAS] = _rewrite_alias_value(alias, own_type, normalized, registry)
    return result


def _rewrite_alias_filters(
    body: object, type_aliases: Sequence[StoredTypeAlias] | None, registry: TypeRegistry
) -> object:
    """Translate legacy display alias text to stored GUIDs, leaving GUID filters unchanged."""
    if type_aliases is None or not isinstance(body, dict):
        return body
    normalized: dict[str, list[StoredTypeAlias]] = {}
    for entry in type_aliases:
        normalized.setdefault(entry.alias.strip().casefold(), []).append(entry)
    rewritten = dict(body)
    rewritten["filters"] = _rewrite_filter_node(body.get("filters"), None, normalized, registry)
    return rewritten


def _single_type(body: object) -> str | None:
    """The one type ``filters.typeName`` names, through conjunctions only; None for a door over everything."""
    filters = body.get("filters") if isinstance(body, dict) else None
    if not isinstance(filters, dict):
        return None
    value = filters.get("typeName")
    if isinstance(value, str):
        return value
    if isinstance(value, list) and len(value) == 1 and isinstance(value[0], str):
        return value[0]
    nested = filters.get("all")
    for item in nested if isinstance(nested, list) else []:
        if (found := _single_type({"filters": item})) is not None:
            return found
    return None


def _stored(source: Mapping[str, Any]) -> StoredEntity:
    """One hit's stored entity, as the index holds it."""
    return StoredEntity.model_validate(source)


def _card(
    stored: StoredEntity,
    registry: TypeRegistry,
    propagated: Propagations | None = None,
    verdicts: Sequence[StoredVerdict] | None = None,
    type_aliases: Sequence[StoredTypeAlias] | None = None,
) -> EntityCard:
    """One hit's card: the view of its stored document, projected (AVR-08); its type names the attributes.

    ``propagated`` carries the tags the page's batched read found for this entity; without them the card
    answers none, as a door without a store does (VDR-12, DD-836). ``verdicts`` carries the entity's stored
    verdicts the same read found; the card keeps the refused rows (AVS-11, VDR-13).
    """
    entity_type = registry.entity_type(stored.type_name)
    if entity_type is None:  # pragma: no cover - the store only holds entities of known types
        raise AtlasError(AtlasErrorCode.INTERNAL_ERROR, f"the type {stored.type_name} of entity {stored.guid}")
    return card_of(
        view_of(
            stored,
            entity_type,
            propagated=propagated,
            verdicts=verdicts,
            type_aliases=type_aliases,
        )
    )


def _answered_facets(facets: Mapping[str, Facet], aggregations: Mapping[str, Any]) -> dict[str, list[Any]]:
    """Each asked field's ``{value, count}`` entries in request order, empty values left out (AVR-05, AVR-08)."""
    answered: dict[str, list[Any]] = {}
    for name, facet in facets.items():
        buckets = aggregations.get(f"{name}#0", {}).get("buckets", [])
        answered[name] = [
            {"value": plain(bucket["key"]), "count": bucket["doc_count"]}
            for bucket in buckets
            if bucket["key"] not in ("", None)
        ][: facet.size]
    return answered
