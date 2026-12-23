"""The tenant's search ranking: the type tiers, the ranking factors, and their store (16.9a, HYB-01..04, RNK-01..07).

A hybrid search scores an entity ``tierMultiplier * (textWeight * (text + exactNameBonus * exact name) +
semanticWeight * meaning)`` (HYB-04, DD-1066). The tiers group the m4i model's types (HYB-01, DD-1068); the
factors are the tenant's, kept as one document in its own ``search-ranking`` index and read through a cache
(RNK-01, RNK-07, DD-1069).
"""

import asyncio
import contextlib
import math
import time
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, replace
from decimal import Decimal
from typing import Any, NoReturn

from aurelius_atlas_model.errors import AtlasError, AtlasErrorCode
from aurelius_atlas_typesystem.registry import TypeRegistry
from elasticsearch import AsyncElasticsearch, NotFoundError

from aurelius_atlas_core.index_setup import WRITE_REFRESH
from aurelius_atlas_core.typedef_document import INDEX_SETTINGS, ensure_index

__all__ = [
    "DEFAULT_FACTORS",
    "DEFAULT_TIER",
    "SEARCH_RANKING_SUFFIX",
    "TIERS",
    "TIER_TYPES",
    "RankingFactors",
    "SearchRankingStore",
    "meaning_scores",
    "parse_factors",
    "tier_of",
    "type_tiers",
]

SEARCH_RANKING_SUFFIX = "search-ranking"
"""The suffix of the tenant's ranking index, after its prefix (RNK-01)."""

RANKING_ID = "ranking"
"""The one document of the ranking index (DD-1069)."""

CACHE_SECONDS = 30.0
"""How long a store keeps the factors before it reads them again (RNK-07)."""

TIERS = (1, 2, 3, 4)
"""The tiers, most important first (HYB-01)."""

TIER_TYPES: Mapping[int, tuple[str, ...]] = {
    1: ("m4i_dataset", "m4i_data_entity"),
    2: ("m4i_data_attribute", "m4i_field"),
    4: ("m4i_data_quality", "m4i_gov_data_quality", "m4i_dq_score"),
}
"""The types each tier names; every other catalogue type is in :data:`DEFAULT_TIER` (HYB-01, DD-1068)."""

COMMON_SUPERTYPE = "m4i_referenceable"
"""The m4i model's common supertype: no entity has it, so no tier lists it (RNK-03)."""

DEFAULT_TIER = 3
"""The tier of a type the table names neither itself nor above it (HYB-01)."""

_NAMED_TIER = {type_name: tier for tier, names in TIER_TYPES.items() for type_name in names}

RANKING_MAPPING: dict[str, Any] = {"dynamic": False, "properties": {}}
"""The ranking index holds one document, read whole by id: nothing in it is searched (DD-1069)."""

MAX_WEIGHT = 10.0
"""The highest multiplier or weight (RNK-02)."""

MAX_CANDIDATES = 200
"""The most meaning candidates (RNK-02)."""


@dataclass(frozen=True)
class RankingFactors:
    """The factors a tenant ranks its hybrid searches by (RNK-02)."""

    tier_multipliers: tuple[float, float, float, float] = (1.0, 0.7, 0.4, 0.1)
    text_weight: float = 1.0
    exact_name_bonus: float = 1.0
    semantic_weight: float = 0.6
    semantic_candidates: int = 50
    semantic_minimum: float = 0.5

    def multiplier(self, tier: int) -> float:
        """The multiplier of ``tier``, 1 to 4."""
        return self.tier_multipliers[tier - 1]

    def to_json(self) -> dict[str, Any]:
        """The factors as the routes answer and the index stores them (RNK-03)."""
        return {
            "tierMultipliers": {str(tier): self.multiplier(tier) for tier in TIERS},
            "textWeight": self.text_weight,
            "exactNameBonus": self.exact_name_bonus,
            "semanticWeight": self.semantic_weight,
            "semanticCandidates": self.semantic_candidates,
            "semanticMinimum": self.semantic_minimum,
        }


DEFAULT_FACTORS = RankingFactors()
"""The factors of a tenant that has stored none (RNK-01, RNK-02)."""

_WEIGHTS = {"textWeight": "text_weight", "exactNameBonus": "exact_name_bonus", "semanticWeight": "semantic_weight"}


def parse_factors(body: object) -> RankingFactors:
    """A whole set of factors from a request body, checked against RNK-02's bounds (RNK-04).

    Raises:
        AtlasError: ``RANKING_REFUSED``, one message per problem, for a body that is not an object, misses a
            factor, names an unknown one, or holds one out of bounds.
    """
    problems: list[str] = []
    if not isinstance(body, dict):
        _refuse(["The factors must be an object"])
    known = {"tierMultipliers", *_WEIGHTS, "semanticCandidates", "semanticMinimum"}
    problems += [f"Unknown factor: {name}" for name in sorted(set(body) - known)]
    problems += [f"Missing factor: {name}" for name in sorted(known - set(body))]
    multipliers = _multipliers(body.get("tierMultipliers"), problems) if "tierMultipliers" in body else None
    weights = {
        attribute: _number(body[name], name, 0.0, MAX_WEIGHT, problems)
        for name, attribute in _WEIGHTS.items()
        if name in body
    }
    candidates = body.get("semanticCandidates")
    if "semanticCandidates" in body and not (
        isinstance(candidates, int) and not isinstance(candidates, bool) and 0 <= candidates <= MAX_CANDIDATES
    ):
        problems.append(f"semanticCandidates must be a whole number from 0 to {MAX_CANDIDATES}")
    minimum = 0.0
    if "semanticMinimum" in body:
        minimum = _number(body["semanticMinimum"], "semanticMinimum", 0.0, 1.0, problems)
    if problems:
        _refuse(problems)
    return replace(
        DEFAULT_FACTORS,
        tier_multipliers=multipliers or DEFAULT_FACTORS.tier_multipliers,
        semantic_candidates=int(candidates),  # type: ignore[arg-type] - checked a whole number
        semantic_minimum=minimum,
        **weights,
    )


def _multipliers(value: object, problems: list[str]) -> tuple[float, float, float, float] | None:
    """The four tier multipliers, keyed ``"1"`` to ``"4"`` (RNK-02)."""
    if not isinstance(value, dict) or set(value) != {str(tier) for tier in TIERS}:
        problems.append('tierMultipliers must name the tiers "1", "2", "3" and "4", each once')
        return None
    found = [_number(value[str(tier)], f"tierMultipliers.{tier}", 0.0, MAX_WEIGHT, problems) for tier in TIERS]
    return (found[0], found[1], found[2], found[3])


def _number(value: object, name: str, low: float, high: float, problems: list[str]) -> float:
    """``value`` as a number within ``low`` and ``high``, or a problem noted (RNK-02).

    A request body's decimals arrive as ``Decimal`` (the server reads JSON numbers exactly), an int or float
    from elsewhere.
    """
    if isinstance(value, bool) or not isinstance(value, int | float | Decimal) or not math.isfinite(value):
        problems.append(f"{name} must be a number from {low:g} to {high:g}")
        return 0.0
    if not low <= value <= high:
        problems.append(f"{name} must be a number from {low:g} to {high:g}")
    return float(value)


def _refuse(problems: list[str]) -> NoReturn:
    """Refuse the factors, one message per problem (RNK-04)."""
    raise AtlasError(AtlasErrorCode.RANKING_REFUSED, "; ".join(problems), messages=problems)


def tier_of(registry: TypeRegistry, type_name: str) -> int:
    """The tier of ``type_name``: its own, else the nearest type above it the table names, else 3 (HYB-01).

    The supertypes are walked breadth first, so the nearest named type wins. Atlas's own supertypes, such as
    ``DataSet``, are in no tier, so they give none.
    """
    seen: set[str] = set()
    level = [type_name]
    while level:
        for name in level:
            if name in _NAMED_TIER:
                return _NAMED_TIER[name]
        seen.update(level)
        level = [
            parent
            for name in level
            if (entity_type := registry.entity_type(name)) is not None
            for parent in (str(super_type.type_name) for super_type in entity_type.super_types)
            if parent not in seen
        ]
    return DEFAULT_TIER


def type_tiers(registry: TypeRegistry, type_names: Iterable[str]) -> dict[int, list[str]]:
    """The types of each tier, each tier's sorted by name; a tier without types answers an empty list (RNK-03).

    The model's common supertype is left out: no entity has it.
    """
    tiers: dict[int, list[str]] = {tier: [] for tier in TIERS}
    for type_name in sorted(set(type_names) - {COMMON_SUPERTYPE}):
        tiers[tier_of(registry, type_name)].append(type_name)
    return tiers


def meaning_scores(similarities: Mapping[str, float]) -> dict[str, float]:
    """Each candidate's similarity rescaled over the candidates: the nearest 1, the farthest 0 (HYB-02).

    All equal answer 1 each, so one candidate, or candidates the model cannot tell apart, still count.
    """
    if not similarities:
        return {}
    highest, lowest = max(similarities.values()), min(similarities.values())
    spread = highest - lowest
    return {guid: 1.0 if spread <= 0 else (similarity - lowest) / spread for guid, similarity in similarities.items()}


class SearchRankingStore:
    """The tenant's ranking factors, one document in its ``search-ranking`` index, read through a cache (RNK-01).

    :param client: the store's client
    :param index: the tenant's ranking index alias
    :param clock: the monotonic clock, injectable for tests
    """

    def __init__(self, client: AsyncElasticsearch, index: str, *, clock: Callable[[], float] = time.monotonic) -> None:
        self._client = client
        self._index = index
        self._clock = clock
        self._lock = asyncio.Lock()
        self._cached: RankingFactors | None = None
        self._expires = 0.0

    async def prepare(self) -> None:
        """Create the index behind its alias unless it exists (RNK-01)."""
        if not await self._client.indices.exists_alias(name=self._index):
            await ensure_index(
                self._client,
                index=f"{self._index}-000001",
                aliases={self._index: {"is_write_index": True}},
                mappings=RANKING_MAPPING,
                settings=INDEX_SETTINGS,
            )

    async def stored(self) -> RankingFactors | None:
        """The factors the tenant stored, or None when it ranks with the defaults (RNK-01)."""
        try:
            answer = await self._client.get(index=self._index, id=RANKING_ID)
        except NotFoundError:
            return None
        return parse_factors(answer["_source"])

    async def factors(self) -> RankingFactors:
        """The factors a search ranks with: the stored ones or the defaults, at most 30 seconds old (RNK-07)."""
        async with self._lock:
            if self._cached is None or self._clock() >= self._expires:
                self._cached = await self.stored() or DEFAULT_FACTORS
                self._expires = self._clock() + CACHE_SECONDS
            return self._cached

    async def put(self, factors: RankingFactors) -> RankingFactors:
        """Store the tenant's factors; this store's next search ranks with them (RNK-04, RNK-07)."""
        await self._client.index(index=self._index, id=RANKING_ID, document=factors.to_json(), refresh=WRITE_REFRESH)
        await self._forget()
        return factors

    async def delete(self) -> RankingFactors:
        """Remove the tenant's factors, so it ranks with the defaults again (RNK-05)."""
        with contextlib.suppress(NotFoundError):  # already on the defaults
            await self._client.delete(index=self._index, id=RANKING_ID, refresh=WRITE_REFRESH)
        await self._forget()
        return DEFAULT_FACTORS

    async def _forget(self) -> None:
        """Drop the cached factors, so the next read takes the stored ones."""
        async with self._lock:
            self._cached = None
