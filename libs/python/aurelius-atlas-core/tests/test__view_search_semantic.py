"""The semantic door: ``mode`` semantic and hybrid over the entity index (ASV-01..08, HYB-01..09).

Every test opens the door over a fake store whose entities carry hand-picked two-dimension embeddings, so
which are nearest is known, as in 11.4's tests: the query vector ``[1, 0]`` puts ``t`` nearest, ``c`` near
it, and ``n`` across. The route's own embeddings are the server's tests (DD-598); here the vector arrives
through the engine's argument.
"""

from typing import Any, cast

import pytest
from aurelius_atlas_core.documents_es import ElasticsearchEntityDocuments
from aurelius_atlas_core.entity_embedding import source_hash
from aurelius_atlas_core.search_ranking import RankingFactors
from aurelius_atlas_core.stored_entity import StoredEmbedding
from aurelius_atlas_core.view_search import ViewSearchEngine, query_fields
from aurelius_atlas_model.errors import AtlasError, AtlasErrorCode
from aurelius_atlas_store_es.testing.fake import FakeClient
from aurelius_atlas_typesystem.registry import TypeRegistry
from elasticsearch import AsyncElasticsearch
from test__view_search import TEST_ASSET, hold, view_search_types


@pytest.fixture
def m4i() -> TypeRegistry:
    """The door's registry: Atlas's and the data dictionary's types and the test types (AVR-14, DD-1031)."""
    return view_search_types()


V = "aurelius_atlas_core.view_search"
X = f"{V}.ViewSearchEngine.search"

QUERY_VECTOR = [1.0, 0.0]
"""The query's embedding: nearest is whichever entity points the same way (ASV-03)."""


def embedded(entity: Any, vector: list[float]) -> Any:  # noqa: ANN401 - a StoredEntity
    """``entity`` with a hand-picked embedding, as the indexer would have stored one."""
    return entity.model_copy(
        update={"embedding": StoredEmbedding(vector=vector, model="m", source_hash=source_hash(entity))}
    )


async def opened(m4i: TypeRegistry, *entities: Any) -> ViewSearchEngine:  # noqa: ANN401 - StoredEntity
    """The door over a fake store holding ``entities``, each already embedded."""
    documents = ElasticsearchEntityDocuments(cast("AsyncElasticsearch", FakeClient()))
    await documents.prepare()
    await documents.write([(entity, None) for entity in entities])
    return ViewSearchEngine(documents, m4i)


async def refused(door: ViewSearchEngine, body: object) -> list[str]:
    """The messages of the door's refusal of ``body``, in a meaning mode or any other (AVR-13, ASV-01)."""
    with pytest.raises(AtlasError) as raised:
        await door.search(body)
    assert raised.value.code is AtlasErrorCode.VIEW_REFUSED
    return raised.value.messages or [raised.value.message]


async def five(m4i: TypeRegistry) -> ViewSearchEngine:
    """The door over five embedded entities: ``t`` nearest, ``c`` near, ``m`` between, ``n`` and ``f`` across."""
    vectors: dict[str, tuple[str, list[float]]] = {
        "t": (TEST_ASSET, [1.0, 0.0]),
        "c": (TEST_ASSET, [0.9, 0.1]),
        "m": ("m4i_data_entity", [0.5, 0.5]),
        "n": ("m4i_data_entity", [0.0, 1.0]),
        "f": ("m4i_data_entity", [-1.0, 0.0]),
    }
    return await opened(
        m4i, *(embedded(hold(m4i, guid, type_name), vector) for guid, (type_name, vector) in vectors.items())
    )


@pytest.mark.covers(X, rules=["ASV-03"])
async def test__the_nearest_entities_come_first_among_those_the_filters_allow(m4i: TypeRegistry) -> None:
    """Nearest first among the filters' entities, the filters inside the kNN search (ASV-03, DD-441)."""
    door = await five(m4i)

    answer = await door.search({"query": "anything", "mode": "semantic", "limit": 5}, vector=QUERY_VECTOR)
    assert [card["guid"] for card in answer["cards"]] == ["t", "c", "m", "n", "f"]

    filtered = await door.search(
        {"query": "anything", "mode": "semantic", "filters": {"typeName": TEST_ASSET}, "limit": 5},
        vector=QUERY_VECTOR,
    )
    assert [card["guid"] for card in filtered["cards"]] == ["t", "c"]


@pytest.mark.covers(X, rules=["ASV-03"])
async def test__a_page_further_down_is_taken_from_the_nearest(m4i: TypeRegistry) -> None:
    """``offset`` 1, ``limit`` 2: the second and third nearest of the k picked (ASV-03)."""
    door = await five(m4i)

    answer = await door.search({"query": "anything", "mode": "semantic", "offset": 1, "limit": 2}, vector=QUERY_VECTOR)
    assert [card["guid"] for card in answer["cards"]] == ["c", "m"]


@pytest.mark.covers(X, rules=["ASV-04"])
async def test__total_and_facets_count_the_nearest_hits_only(m4i: TypeRegistry) -> None:
    """``total`` counts the answer's hits, at most ``offset + limit``; the facets count over those (ASV-04)."""
    door = await five(m4i)

    answer = await door.search(
        {"query": "anything", "mode": "semantic", "limit": 2, "facets": ["typeName"]}, vector=QUERY_VECTOR
    )
    assert answer["total"] == 2
    assert answer["facets"]["typeName"] == [{"value": TEST_ASSET, "count": 2}]


async def afvalbak(m4i: TypeRegistry) -> ViewSearchEngine:
    """The ``afvalbak`` case of 16.9a: two concepts named it but far by meaning, fields that mention it and lie
    nearer, a quality rule named it, and a process only near by meaning (HYB-04).
    """  # noqa: D205 - one sentence
    return await opened(
        m4i,
        embedded(hold(m4i, "entity", "m4i_data_entity", name="Afvalbak"), [0.0, 1.0]),
        embedded(hold(m4i, "dataset", "m4i_dataset", name="Afvalbak"), [-0.2, 1.0]),
        embedded(hold(m4i, "field-a", "m4i_field", name="type_afval", description="Soort afvalbak"), [0.9, 0.3]),
        embedded(hold(m4i, "field-b", "m4i_field", name="bak_id", description="De afvalbak"), [0.8, 0.5]),
        embedded(hold(m4i, "process", "m4i_generic_process", name="Legen"), [1.0, 0.0]),
        embedded(hold(m4i, "rule", "m4i_gov_data_quality", name="Afvalbak"), [-1.0, 0.0]),
        embedded(hold(m4i, "other", "m4i_data_entity", name="Boom"), [-0.9, -0.4]),
    )


def guids(answer: dict[str, Any]) -> list[str]:
    """The answer's cards, by guid, in order."""
    return [card["guid"] for card in answer["cards"]]


AFVALBAK = {"query": "afvalbak", "mode": "hybrid", "limit": 10, "facets": ["typeName"]}


@pytest.mark.covers(X, rules=["HYB-04", "HYB-05"])
@pytest.mark.covers(f"{V}.ViewSearchEngine._hybrid_query", rules=["HYB-03", "HYB-04"])
@pytest.mark.covers("aurelius_atlas_core.app_search_query.text_match", rules=["HYB-03"])
async def test__the_exact_names_come_first_and_the_quality_rule_last(m4i: TypeRegistry) -> None:
    """HYB-04: with the defaults, an exact name of tier 1 beats every nearer field, and the rule ranks last."""
    door = await afvalbak(m4i)
    answer = await door.search(AFVALBAK, vector=QUERY_VECTOR)
    assert sorted(guids(answer)[:2]) == ["dataset", "entity"]
    assert guids(answer)[2:] == ["field-a", "field-b", "process", "rule"]


@pytest.mark.covers(X, rules=["HYB-04"])
async def test__a_tier_multiplier_turns_the_order(m4i: TypeRegistry) -> None:
    """HYB-04: raising tier 2's multiplier to 5 puts the fields above the exact names."""
    door = await afvalbak(m4i)
    tuned = RankingFactors(tier_multipliers=(1.0, 5.0, 0.4, 0.1))
    answer = await door.search(AFVALBAK, vector=QUERY_VECTOR, ranking=tuned)
    assert guids(answer)[:2] == ["field-a", "field-b"]


@pytest.mark.covers(X, rules=["HYB-06", "HYB-08"])
async def test__total_and_facets_count_every_answered_entity_on_every_page(m4i: TypeRegistry) -> None:
    """HYB-06: the word matches and the meaning candidates are counted together, alike on every page."""
    door = await afvalbak(m4i)
    first = await door.search(AFVALBAK | {"limit": 2}, vector=QUERY_VECTOR)
    later = await door.search(AFVALBAK | {"limit": 2, "offset": 4}, vector=QUERY_VECTOR)
    beyond = await door.search(AFVALBAK | {"limit": 2, "offset": 40}, vector=QUERY_VECTOR)
    assert first["total"] == later["total"] == beyond["total"] == 6
    assert first["facets"] == later["facets"] == beyond["facets"]
    assert {row["value"]: row["count"] for row in first["facets"]["typeName"]} == {
        "m4i_data_entity": 1,
        "m4i_dataset": 1,
        "m4i_field": 2,
        "m4i_generic_process": 1,
        "m4i_gov_data_quality": 1,
    }
    assert guids(later) == ["process", "rule"]
    assert guids(beyond) == []


@pytest.mark.covers(X, rules=["HYB-05", "HYB-02"])
async def test__a_meaning_candidate_below_the_minimum_or_scoring_zero_is_left_out(m4i: TypeRegistry) -> None:
    """HYB-05: ``other`` is far below the minimum; a multiplier of 0 leaves the rule out of the answer and counts."""
    door = await afvalbak(m4i)
    hidden = RankingFactors(tier_multipliers=(1.0, 0.7, 0.4, 0.0))
    answer = await door.search(AFVALBAK, vector=QUERY_VECTOR, ranking=hidden)
    assert "other" not in guids(answer)
    assert "rule" not in guids(answer)
    assert answer["total"] == 5


@pytest.mark.covers(X, rules=["HYB-05", "HYB-09"])
async def test__without_meaning_candidates_the_word_matches_answer_alone(m4i: TypeRegistry) -> None:
    """HYB-05: ``semanticCandidates`` 0 answers the word matches only, still ranked by tier."""
    door = await afvalbak(m4i)
    words = RankingFactors(semantic_candidates=0)
    answer = await door.search(AFVALBAK, vector=QUERY_VECTOR, ranking=words)
    assert sorted(guids(answer)[:2]) == ["dataset", "entity"]
    assert guids(answer)[2:] == ["field-a", "field-b", "rule"]


@pytest.mark.covers(X, rules=["HYB-07"])
@pytest.mark.covers(f"{V}.query_fields", rules=["HYB-07"])
async def test__a_word_naming_only_the_type_matches_nothing_in_hybrid(m4i: TypeRegistry) -> None:
    """HYB-07: the keyword mode matches ``m4i_field`` on the type; the hybrid mode's words do not."""
    door = await afvalbak(m4i)
    keyword = await door.search({"query": "m4i_field"})
    assert sorted(guids(keyword)) == ["field-a", "field-b"]
    words = RankingFactors(semantic_candidates=0)
    hybrid = await door.search({"query": "m4i_field", "mode": "hybrid"}, vector=QUERY_VECTOR, ranking=words)
    assert guids(hybrid) == []
    assert "typeName" not in query_fields(m4i, types=False)


@pytest.mark.covers(X, rules=["ASV-02"])
async def test__the_keyword_answer_is_the_same_with_and_without_the_key(m4i: TypeRegistry) -> None:
    """``mode`` keyword answers exactly as the door did before the key existed, embeddings and all (ASV-02)."""
    door = await five(m4i)

    before = await door.search({"query": "T", "facets": ["typeName"]})
    after = await door.search({"query": "T", "mode": "keyword", "facets": ["typeName"]})
    assert after == before
    assert sorted(card["guid"] for card in after["cards"]) == ["t"]


@pytest.mark.covers(f"{V}.parse", rules=["ASV-01"])
async def test__a_mode_outside_the_three_is_refused(m4i: TypeRegistry) -> None:
    """The door knows three modes and answers any other name with all three (ASV-01)."""
    door = await five(m4i)

    assert await refused(door, {"mode": "magic"}) == ["Mode must be one of: keyword, semantic, hybrid"]


@pytest.mark.covers(f"{V}.parse", rules=["ASV-06"])
async def test__a_meaning_mode_without_words_to_embed_is_refused(m4i: TypeRegistry) -> None:
    """A semantic or hybrid query must carry words; the keyword mode may still ask for everything (ASV-06)."""
    door = await five(m4i)

    assert await refused(door, {"mode": "semantic"}) == ["A semantic search needs a query to embed"]
    assert await refused(door, {"mode": "hybrid", "query": "  "}) == ["A hybrid search needs a query to embed"]


@pytest.mark.covers(f"{V}.parse", rules=["ASV-07"])
async def test__a_meaning_mode_sorts_by_score_descending_only(m4i: TypeRegistry) -> None:
    """The nearest order is the only order a meaning mode has (ASV-07)."""
    door = await five(m4i)

    assert await refused(door, {"mode": "semantic", "query": "x", "sort": {"createTime": "desc"}}) == [
        "A semantic search answers by score descending only"
    ]
    assert await refused(door, {"mode": "hybrid", "query": "x", "sort": {"_score": "asc"}}) == [
        "A hybrid search answers by score descending only"
    ]


@pytest.mark.covers(f"{V}.parse", rules=["ASV-08"])
async def test__the_nearest_window_stays_at_a_thousand(m4i: TypeRegistry) -> None:
    """``offset + limit`` over 1,000 leaves the kNN window and is refused, naming the mode (ASV-08, DD-441)."""
    door = await five(m4i)

    assert await refused(door, {"mode": "semantic", "query": "x", "offset": 901, "limit": 100}) == [
        "A semantic search answers at most 1000 entities: offset + limit is over it"
    ]
    at_the_edge = await door.search(
        {"query": "x", "mode": "semantic", "offset": 900, "limit": 100}, vector=QUERY_VECTOR
    )
    assert at_the_edge["total"] == 5
