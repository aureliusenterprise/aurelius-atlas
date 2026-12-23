"""The tenant's search ranking: tiers, factors, the meaning rescale and the store (16.9a, HYB-01..02, RNK-01..07)."""

from decimal import Decimal
from typing import Any, cast

import pytest
from aurelius_atlas_core.search_ranking import (
    DEFAULT_FACTORS,
    RankingFactors,
    SearchRankingStore,
    meaning_scores,
    parse_factors,
    tier_of,
    type_tiers,
)
from aurelius_atlas_model.errors import AtlasError, AtlasErrorCode
from aurelius_atlas_model.typedef import AtlasEntityDef, TypeCategory
from aurelius_atlas_store_es.testing.fake import FakeClient
from aurelius_atlas_typesystem.registry import TransientTypeRegistry, TypeRegistry
from elasticsearch import AsyncElasticsearch
from test__view_search import view_search_types

M = "aurelius_atlas_core.search_ranking"

FACTORS = {
    "tierMultipliers": {"1": 1.0, "2": 0.7, "3": 0.4, "4": 0.1},
    "textWeight": 1.0,
    "exactNameBonus": 1.0,
    "semanticWeight": 0.6,
    "semanticCandidates": 50,
    "semanticMinimum": 0.5,
}


@pytest.fixture
def m4i() -> TypeRegistry:
    """The door's registry, with a subtype of a dataset and a subtype of Atlas's ``DataSet`` added."""
    registry = TransientTypeRegistry.copy_of(view_search_types())
    registry.add_type(AtlasEntityDef(name="m4i_kafka_topic", super_types=["m4i_dataset"]))
    registry.add_type(AtlasEntityDef(name="m4i_plain_set", super_types=["DataSet"]))
    return registry


def refusal(body: object) -> list[str]:
    """The messages ``parse_factors`` refuses ``body`` with."""
    with pytest.raises(AtlasError) as raised:
        parse_factors(body)
    assert raised.value.code is AtlasErrorCode.RANKING_REFUSED
    return raised.value.messages or []


# -- tiers (HYB-01) ------------------------------------------------------------


@pytest.mark.covers(f"{M}.tier_of", rules=["HYB-01"])
def test__the_tier_table_and_its_subtypes(m4i: TypeRegistry) -> None:
    """HYB-01: named types take their tier, a subtype its nearest named type's, the rest tier 3."""
    assert [tier_of(m4i, name) for name in ("m4i_dataset", "m4i_data_entity")] == [1, 1]
    assert [tier_of(m4i, name) for name in ("m4i_data_attribute", "m4i_field")] == [2, 2]
    assert [tier_of(m4i, name) for name in ("m4i_data_quality", "m4i_gov_data_quality", "m4i_dq_score")] == [4, 4, 4]
    assert tier_of(m4i, "m4i_generic_process") == 3
    assert tier_of(m4i, "m4i_kafka_topic") == 1


@pytest.mark.covers(f"{M}.tier_of", rules=["HYB-01"])
def test__atlas_supertypes_give_no_tier(m4i: TypeRegistry) -> None:
    """HYB-01: ``DataSet`` is no tier, so a quality type stays in 4 and a plain DataSet subtype falls in 3."""
    assert tier_of(m4i, "m4i_gov_data_quality") == 4
    assert tier_of(m4i, "m4i_plain_set") == 3
    assert tier_of(m4i, "not_registered") == 3


@pytest.mark.covers(f"{M}.type_tiers", rules=["HYB-01", "RNK-03"])
def test__each_tier_lists_its_types_sorted_without_the_common_supertype(m4i: TypeRegistry) -> None:
    """RNK-03: every tier answers, its types sorted; ``m4i_referenceable`` is in none."""
    catalogue = [name for name in m4i.typedef_names(TypeCategory.ENTITY) if name.startswith("m4i_")]
    tiers = type_tiers(m4i, catalogue)
    assert tiers[1] == ["m4i_data_entity", "m4i_dataset", "m4i_kafka_topic"]
    assert tiers[2] == ["m4i_data_attribute", "m4i_field"]
    assert tiers[4] == ["m4i_data_quality", "m4i_dq_score", "m4i_gov_data_quality"]
    assert "m4i_referenceable" not in [name for names in tiers.values() for name in names]
    assert type_tiers(m4i, []) == {1: [], 2: [], 3: [], 4: []}


# -- factors (RNK-02, RNK-04) ----------------------------------------------------


@pytest.mark.covers(f"{M}.RankingFactors.to_json", rules=["RNK-02"])
@pytest.mark.covers(f"{M}.RankingFactors.multiplier", rules=["RNK-02"])
def test__the_defaults(m4i: TypeRegistry) -> None:
    """RNK-02: the default factors, as the routes answer them."""
    del m4i
    assert DEFAULT_FACTORS.to_json() == FACTORS
    assert DEFAULT_FACTORS.multiplier(4) == 0.1


@pytest.mark.covers(f"{M}.parse_factors", rules=["RNK-04"])
def test__a_whole_set_parses_and_round_trips() -> None:
    """RNK-04: a valid set parses to the same factors it was written from."""
    tuned = FACTORS | {"tierMultipliers": {"1": 2, "2": Decimal("5.5"), "3": 0, "4": 10}, "semanticCandidates": 0}
    factors = parse_factors(tuned)
    assert factors.tier_multipliers == (2.0, 5.5, 0.0, 10.0)
    assert parse_factors(factors.to_json()) == factors


@pytest.mark.covers(f"{M}.parse_factors", rules=["RNK-04", "RNK-02"])
def test__a_bad_set_is_refused_with_one_message_per_problem() -> None:
    """RNK-04: missing, unknown and out-of-bounds factors are each named."""
    assert refusal([]) == ["The factors must be an object"]
    body: dict[str, Any] = {k: v for k, v in FACTORS.items() if k != "textWeight"}
    body |= {"extra": 1, "semanticMinimum": 1.5, "semanticCandidates": 2.5, "exactNameBonus": True}
    assert refusal(body) == [
        "Unknown factor: extra",
        "Missing factor: textWeight",
        "exactNameBonus must be a number from 0 to 10",
        "semanticCandidates must be a whole number from 0 to 200",
        "semanticMinimum must be a number from 0 to 1",
    ]
    assert refusal(FACTORS | {"tierMultipliers": {"1": 1, "2": 1, "3": 1}}) == [
        'tierMultipliers must name the tiers "1", "2", "3" and "4", each once'
    ]
    assert refusal(FACTORS | {"tierMultipliers": {"1": 11, "2": -1, "3": 1, "4": 1}}) == [
        "tierMultipliers.1 must be a number from 0 to 10",
        "tierMultipliers.2 must be a number from 0 to 10",
    ]


# -- the meaning rescale (HYB-02) ------------------------------------------------


@pytest.mark.covers(f"{M}.meaning_scores", rules=["HYB-02"])
def test__the_meaning_score_rescales_over_the_candidates() -> None:
    """HYB-02: the nearest 1, the farthest 0, equal ones 1, none answers none."""
    assert meaning_scores({"a": 0.93, "b": 0.91, "c": 0.88}) == pytest.approx({"a": 1.0, "b": 0.6, "c": 0.0})
    assert meaning_scores({"a": 0.9, "b": 0.9}) == {"a": 1.0, "b": 1.0}
    assert meaning_scores({}) == {}


# -- the store (RNK-01, RNK-04, RNK-05, RNK-07) ------------------------------------


async def opened(clock: list[float] | None = None) -> tuple[SearchRankingStore, SearchRankingStore]:
    """Two stores over one fake index, as two replicas would hold, on a hand-turned clock."""
    client = cast("AsyncElasticsearch", FakeClient())
    now = clock if clock is not None else [0.0]
    first = SearchRankingStore(client, "t-search-ranking", clock=lambda: now[0])
    await first.prepare()
    await first.prepare()  # a second start finds the index standing
    return first, SearchRankingStore(client, "t-search-ranking", clock=lambda: now[0])


@pytest.mark.covers(f"{M}.SearchRankingStore.prepare", rules=["RNK-01"])
@pytest.mark.covers(f"{M}.SearchRankingStore.stored", rules=["RNK-01"])
@pytest.mark.covers(f"{M}.SearchRankingStore.factors", rules=["RNK-01"])
async def test__a_tenant_without_factors_ranks_with_the_defaults() -> None:
    """RNK-01: an empty index stores nothing and ranks with the defaults."""
    store, _ = await opened()
    assert await store.stored() is None
    assert await store.factors() == DEFAULT_FACTORS


@pytest.mark.covers(f"{M}.SearchRankingStore.put", rules=["RNK-04", "RNK-07"])
@pytest.mark.covers(f"{M}.SearchRankingStore.delete", rules=["RNK-05", "RNK-07"])
async def test__a_write_reaches_this_replica_at_once_and_another_within_the_cache_time() -> None:
    """RNK-07: the writing store ranks with the change at once; another store within 30 seconds."""
    clock = [0.0]
    store, other = await opened(clock)
    assert await other.factors() == DEFAULT_FACTORS
    tuned = RankingFactors(text_weight=3.0)
    assert await store.put(tuned) == tuned
    assert await store.factors() == tuned
    assert await other.factors() == DEFAULT_FACTORS
    clock[0] = 31.0
    assert await other.factors() == tuned
    assert await store.delete() == DEFAULT_FACTORS
    assert await store.stored() is None
    assert await store.factors() == DEFAULT_FACTORS
    assert await store.delete() == DEFAULT_FACTORS  # deleting the defaults again is no error
