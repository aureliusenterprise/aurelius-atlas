"""The fake client's documents behave as Elasticsearch's do for the calls the stores make (DD-007)."""

import pytest
from aurelius_atlas_store_es.testing.fake import FakeClient
from elasticsearch import ConflictError, NotFoundError


async def test__an_index_is_reached_through_its_alias() -> None:
    """``indices.create`` with aliases, then ``indices.exists_alias``."""
    fake = FakeClient()

    assert not await fake.indices.exists_alias(name="docs")
    assert (await fake.indices.create(index="docs-000001", aliases={"docs": {}}, mappings={}))["acknowledged"]
    assert await fake.indices.exists_alias(name="docs")
    assert fake.aliases == {"docs": "docs-000001"}


async def test__documents_are_read_with_their_sequence_number() -> None:
    """``index`` then ``get``; a missing document raises ``NotFoundError``; ``source=False`` leaves out the body."""
    fake = FakeClient()
    await fake.indices.create(index="docs-000001", aliases={"docs": {}})

    with pytest.raises(NotFoundError):
        await fake.get(index="docs", id="d")
    written = await fake.index(index="docs", id="d", document={"a": 1}, refresh=True)
    read = await fake.get(index="docs", id="d")
    bare = await fake.get(index="docs-000001", id="d", source=False)

    assert (written["_seq_no"], written["_primary_term"]) == (0, 1)
    assert read["_source"] == {"a": 1}
    assert read["_seq_no"] == bare["_seq_no"] == 0
    assert "_source" not in bare


async def test__conditional_writes_conflict_as_elasticsearch_does() -> None:
    """``op_type=create`` on an existing document, or a stale ``if_seq_no``, raises ``ConflictError``."""
    fake = FakeClient()
    first = await fake.index(index="docs", id="d", document={"v": 1}, op_type="create")

    with pytest.raises(ConflictError):
        await fake.index(index="docs", id="d", document={"v": 2}, op_type="create")
    second = await fake.index(index="docs", id="d", document={"v": 2}, if_seq_no=first["_seq_no"], if_primary_term=1)
    with pytest.raises(ConflictError):
        await fake.index(index="docs", id="d", document={"v": 3}, if_seq_no=first["_seq_no"], if_primary_term=1)
    with pytest.raises(ConflictError):
        await fake.index(index="docs", id="other", document={}, if_seq_no=0, if_primary_term=1)

    assert second["_seq_no"] == first["_seq_no"] + 1
    assert (await fake.get(index="docs", id="d"))["_source"] == {"v": 2}


async def test__a_bytes_body_is_read_with_decimal_floats() -> None:
    """``index`` with the codec's bytes keeps a float's digits, as the store's client reads them."""
    fake = FakeClient()

    await fake.index(index="docs", id="d", document=b'{"a": 1.10}')

    assert str((await fake.get(index="docs", id="d"))["_source"]["a"]) == "1.10"


async def test__update_merges_a_document_and_upserts_when_requested() -> None:
    """``update`` merges an existing document and creates a missing one only with ``doc_as_upsert``."""
    fake = FakeClient()
    await fake.indices.create(index="docs-000001", aliases={"docs": {}})
    await fake.index(index="docs", id="a", document={"a": 1, "b": 2})

    updated = await fake.update(index="docs", id="a", doc={"b": 3})
    created = await fake.update(index="docs", id="b", doc={"x": 1}, doc_as_upsert=True)

    assert updated["result"] == "updated"
    assert created["result"] == "created"
    assert (await fake.get(index="docs", id="a"))["_source"] == {"a": 1, "b": 3}
    assert (await fake.get(index="docs", id="b"))["_source"] == {"x": 1}
    with pytest.raises(NotFoundError):
        await fake.update(index="docs", id="missing", doc={"x": 1})


async def test__mget_answers_each_id_found_or_not() -> None:
    """``_mget``: one entry per id, in order."""
    fake = FakeClient()
    await fake.index(index="docs", id="a", document={"x": 1})

    docs = (await fake.mget(index="docs", ids=["a", "b"]))["docs"]

    assert [(doc["_id"], doc["found"]) for doc in docs] == [("a", True), ("b", False)]
    assert docs[0]["_source"] == {"x": 1}


async def test__bulk_applies_each_action_with_its_own_outcome() -> None:
    """``create`` of an existing id and ``index`` over a stale version conflict; the others are written."""
    fake = FakeClient()
    first = await fake.index(index="docs", id="a", document={"v": 1})
    body = (
        b'{"create": {"_index": "docs", "_id": "a"}}\n{"v": 2}\n'
        b'{"create": {"_index": "docs", "_id": "b"}}\n{"v": 1.5}\n'
        + b'{"index": {"_index": "docs", "_id": "a", "if_seq_no": %d, "if_primary_term": 1}}\n{"v": 3}\n'
        % first["_seq_no"]
        + b'{"index": {"_index": "docs", "_id": "a", "if_seq_no": 99, "if_primary_term": 1}}\n{"v": 4}\n'
    )

    response = await fake.bulk(operations=body)

    assert [next(iter(item.values()))["status"] for item in response["items"]] == [409, 201, 201, 409]
    assert response["errors"]
    assert (await fake.get(index="docs", id="a"))["_source"] == {"v": 3}


async def test__delete_removes_a_document_guarded_by_its_version() -> None:
    """A missing document raises ``NotFoundError``; a stale ``if_seq_no`` raises ``ConflictError``."""
    fake = FakeClient()
    written = await fake.index(index="docs", id="d", document={})

    with pytest.raises(ConflictError):
        await fake.delete(index="docs", id="d", if_seq_no=written["_seq_no"] + 1, if_primary_term=1)
    assert (await fake.delete(index="docs", id="d", if_seq_no=written["_seq_no"], if_primary_term=1))[
        "result"
    ] == "deleted"
    with pytest.raises(NotFoundError):
        await fake.delete(index="docs", id="d")


async def test__search_and_count_answer_match_all_and_term_queries() -> None:
    """A ``term`` matches a value, or an element of a list value; ``match_all`` or no query matches everything."""
    fake = FakeClient()
    await fake.index(index="docs", id="a", document={"t": "x", "tags": ["p", "q"]})
    await fake.index(index="docs", id="b", document={"t": "y", "tags": []})

    everything = await fake.search(index="docs", size=1, query={"match_all": {}})
    by_tag = await fake.search(index="docs", query={"term": {"tags": "q"}})

    assert (everything["hits"]["total"]["value"], len(everything["hits"]["hits"])) == (2, 1)
    assert [hit["_id"] for hit in by_tag["hits"]["hits"]] == ["a"]
    assert (await fake.count(index="docs", query={"term": {"t": "y"}}))["count"] == 1
    assert (await fake.count(index="docs"))["count"] == 2


async def test__refresh_is_recorded() -> None:
    """The fake's documents are always visible; a refresh is only counted."""
    fake = FakeClient()

    await fake.indices.refresh(index="docs")

    assert fake.refreshes == ["docs"]


async def test__bulk_deletes_each_document_with_its_own_outcome() -> None:
    """A ``delete`` action has no source line; a stale version conflicts, a missing document is not found."""
    fake = FakeClient()
    written = await fake.index(index="docs", id="a", document={"v": 1})
    await fake.index(index="docs", id="b", document={"v": 1})
    body = (
        b'{"delete": {"_index": "docs", "_id": "a", "if_seq_no": %d, "if_primary_term": 1}}\n' % written["_seq_no"]
        + b'{"delete": {"_index": "docs", "_id": "b", "if_seq_no": 99, "if_primary_term": 1}}\n'
        + b'{"delete": {"_index": "docs", "_id": "c"}}\n'
        + b'{"create": {"_index": "docs", "_id": "d"}}\n{"v": 2}\n'
    )

    response = await fake.bulk(operations=body)

    assert [next(iter(item.values()))["status"] for item in response["items"]] == [200, 409, 404, 201]
    assert [doc["found"] for doc in (await fake.mget(index="docs", ids=["a", "b", "d"]))["docs"]] == [
        False,
        True,
        True,
    ]


async def test__search_pages_by_id_with_versions_and_matches_terms() -> None:
    """``terms`` matches any value; with ``sort``, hits come by id after ``search_after``, with their sort value."""
    fake = FakeClient()
    for document_id, tags in (("c", ["x"]), ("a", ["y", "x"]), ("b", ["z"]), ("d", "x")):
        await fake.index(index="docs", id=document_id, document={"tags": tags})

    first = await fake.search(
        index="docs", size=1, query={"terms": {"tags": ["x"]}}, sort=[{"guid": "asc"}], seq_no_primary_term=True
    )
    rest = await fake.search(
        index="docs", size=10, query={"terms": {"tags": ["x", "q"]}}, sort=[{"guid": "asc"}], search_after=["a"]
    )

    hit = first["hits"]["hits"][0]
    assert (hit["_id"], hit["sort"], hit["_primary_term"]) == ("a", ["a"], 1)
    assert "_seq_no" in hit
    assert [hit["_id"] for hit in rest["hits"]["hits"]] == ["c", "d"]


async def test__a_mapping_update_is_recorded() -> None:
    """The fake keeps no mappings; ``put_mapping`` is only counted."""
    fake = FakeClient()

    assert (await fake.indices.put_mapping(index="docs", properties={}))["acknowledged"]
    assert fake.mapping_updates == ["docs"]


async def test__bool_filters_and_ranges_match() -> None:
    """Every ``filter`` clause of a ``bool`` query must match; a ``range`` bounds a present value."""
    fake = FakeClient()
    for document_id, key in (("a", "k1"), ("b", "k2"), ("c", "k3"), ("d", None)):
        await fake.index(index="docs", id=document_id, document={"tag": "x", "key": key})

    found = await fake.search(
        index="docs",
        query={"bool": {"filter": [{"term": {"tag": "x"}}, {"range": {"key": {"lte": "k2", "gt": "k1"}}}]}},
    )
    above = await fake.search(index="docs", query={"range": {"key": {"gte": "k2", "lt": "k3"}}})

    assert [hit["_id"] for hit in found["hits"]["hits"]] == ["b"]
    assert [hit["_id"] for hit in above["hits"]["hits"]] == ["b"]


async def test__search_sorts_by_fields_in_either_direction() -> None:
    """Hits come by the sort fields, descending where asked, ties by the next field; ``search_after`` continues."""
    fake = FakeClient()
    for document_id, key, tie in (("a", "k1", "x"), ("b", "k3", "y"), ("c", "k2", "z"), ("d", "k3", "w")):
        await fake.index(index="docs", id=document_id, document={"key": key, "tie": tie})
    sort = [{"key": "desc"}, {"tie": "asc"}]

    first = await fake.search(index="docs", size=2, query={"match_all": {}}, sort=sort)
    rest = await fake.search(index="docs", size=5, query={"match_all": {}}, sort=sort, search_after=["k3", "y"])

    assert [hit["_id"] for hit in first["hits"]["hits"]] == ["d", "b"]
    assert first["hits"]["hits"][1]["sort"] == ["k3", "y"]
    assert [hit["_id"] for hit in rest["hits"]["hits"]] == ["c", "a"]


async def test__bool_queries_exclude_require_any_and_test_presence() -> None:
    """``must_not`` excludes, ``should`` needs one, ``exists`` a value; ``match_none`` nothing; dotted paths."""
    fake = FakeClient()
    documents = {
        "a": {"search": {"keyword.t.name": "alpha", "long.t.n": [1, 5]}},
        "b": {"search": {"keyword.t.name": "a*b?c", "long.t.n": 2}},
        "c": {"search": {"keyword.t.name": "gamma"}, "nested": {"x": {"y": "z"}}},
    }
    for document_id, document in documents.items():
        await fake.index(index="docs", id=document_id, document=document)

    async def found(query: dict[str, object]) -> list[str]:
        return sorted(hit["_id"] for hit in (await fake.search(index="docs", query=query))["hits"]["hits"])

    name = "search.keyword.t.name"
    assert await found({"bool": {"must_not": [{"term": {name: "alpha"}}]}}) == ["b", "c"]
    assert await found(
        {"bool": {"should": [{"term": {name: "gamma"}}, {"range": {"search.long.t.n": {"gte": 5}}}]}}
    ) == [
        "a",
        "c",
    ]
    assert await found({"exists": {"field": "search.long.t.n"}}) == ["a", "b"]
    assert await found({"match_none": {}}) == []
    assert await found({"prefix": {name: "al"}}) == ["a"]
    assert await found({"wildcard": {name: {"value": "*\\*b\\?*"}}}) == ["b"]
    assert await found({"wildcard": {name: "?amm?"}}) == ["c"]
    assert await found({"wildcard": {name: {"value": "GAM*", "case_insensitive": True}}}) == ["c"]
    assert await found({"wildcard": {name: {"value": "GAM*"}}}) == []
    assert await found({"term": {"nested.x.y": "z"}}) == ["c"]
    assert await found({"term": {"nested.x.q": "z"}}) == []


@pytest.mark.covers("aurelius_atlas_store_es.testing.fake.FakeClient.search", rules=["QRY-03"])
async def test__should_clauses_are_counted_against_minimum_should_match() -> None:
    """A ``should`` group needs ``minimum_should_match`` clauses to match (default 1 alone, 0 beside a filter)."""
    fake = FakeClient()
    for document_id, tag, color in (("a", "x", "red"), ("b", "x", "blue"), ("c", "y", "red")):
        await fake.index(index="docs", id=document_id, document={"tag": tag, "color": color})

    should = [{"term": {"tag": "x"}}, {"term": {"color": "red"}}]

    async def found(**bool_clauses: object) -> list[str]:
        query = {"bool": {"should": should, **bool_clauses}}
        return sorted(hit["_id"] for hit in (await fake.search(index="docs", query=query))["hits"]["hits"])

    assert await found(minimum_should_match=2) == ["a"]
    assert await found(minimum_should_match=1) == ["a", "b", "c"]
    assert await found() == ["a", "b", "c"]
    assert await found(filter=[{"term": {"tag": "x"}}]) == ["a", "b"]


@pytest.mark.covers(
    "aurelius_atlas_store_es.text_analysis.term_matches",
    "aurelius_atlas_store_es.testing.fake.FakeClient.search",
    rules=["QRY-02"],
)
async def test__regexp_queries_match_whole_values_or_words_of_a_text_sub_field() -> None:
    """``regexp`` on a field: a string value whole, in case unless ``case_insensitive``; on ``.text``: a word."""
    fake = FakeClient()
    documents = {
        "a": {"search": {"keyword.t.name": "Sales fact", "long.t.n": 1}},
        "b": {"search": {"keyword.t.name": ["x-ray/1", "beta"]}},
    }
    for document_id, document in documents.items():
        await fake.index(index="docs", id=document_id, document=document)

    async def found(field: str, value: str, **options: object) -> list[str]:
        query = {"regexp": {f"search.{field}": {"value": value, "flags": "NONE", **options}}}
        return sorted(hit["_id"] for hit in (await fake.search(index="docs", query=query))["hits"]["hits"])

    assert await found("keyword.t.name", "Sales.*") == ["a"]
    assert await found("keyword.t.name", "sales.*") == []
    assert await found("keyword.t.name", "sales.*", case_insensitive=True) == ["a"]
    assert await found("keyword.t.name", "x-ray\\/.*") == ["b"]
    assert await found("keyword.t.name.text", "FACT", case_insensitive=True) == ["a"]
    assert await found("keyword.t.name.text", "ray") == ["b"]
    assert await found("keyword.t.name.text", "Ray") == []
    assert await found("long.t.n", "1") == []


async def test__search_sorts_with_options_and_pages_from_an_offset() -> None:
    """Missing values last either way, or as the value given; arrays by least ascending, largest descending;
    ``from_`` skips.
    """  # noqa: D205 - one sentence
    fake = FakeClient()
    for document_id, value in (("a", [1, 9]), ("b", 5), ("c", None)):
        await fake.index(index="docs", id=document_id, document={"n": value})
    fake_settings = await fake.indices.put_settings(index="docs", settings={})

    async def order(direction: str, offset: int = 0) -> list[str]:
        response = await fake.search(
            index="docs", sort=[{"n": {"order": direction, "missing": "_last"}}], from_=offset, size=10
        )
        return [hit["_id"] for hit in response["hits"]["hits"]]

    assert await order("asc") == ["a", "b", "c"]
    assert await order("desc") == ["a", "b", "c"]
    assert await order("desc", 1) == ["b", "c"]
    valued = await fake.search(index="docs", sort=[{"n": {"order": "asc", "missing": 3}}], size=10)
    assert [hit["_id"] for hit in valued["hits"]["hits"]] == ["a", "c", "b"]
    assert fake_settings["acknowledged"]
    assert fake.settings_updates == ["docs"]


@pytest.mark.covers(
    "aurelius_atlas_store_es.text_analysis.words",
    "aurelius_atlas_store_es.testing.fake.FakeClient.search",
    rules=["QRY-02"],
)
async def test__simple_query_strings_score_and_sort_by_boosted_words() -> None:
    """Words in any case, ``*`` prefixes, ``^`` boosts (1 without) on ``.text`` sub-fields; ``_score`` sorts."""
    fake = FakeClient()
    documents = {
        "a": {"s": {"t.name": "Sales report", "t.tags": ["x"]}},
        "b": {"s": {"t.name": "x", "t.tags": "other"}},
    }
    for document_id, document in documents.items():
        await fake.index(index="docs", id=document_id, document=document)
    text = {"simple_query_string": {"query": "SALES x*", "fields": ["s.t.name.text^5", "s.t.tags.text"]}}

    scored = await fake.search(
        index="docs", query={"bool": {"filter": [], "must": [text]}}, sort=[{"_score": {"order": "desc"}}]
    )
    alone = await fake.search(index="docs", query=text, track_scores=True)
    none = await fake.search(
        index="docs", query={"simple_query_string": {"query": "nothing", "fields": ["s.t.name.text"]}}
    )
    plain = await fake.search(index="docs")

    assert [(hit["_id"], hit["_score"]) for hit in scored["hits"]["hits"]] == [("a", 6.0), ("b", 5.0)]
    assert sorted(hit["_score"] for hit in alone["hits"]["hits"]) == [5.0, 6.0]
    assert none["hits"]["hits"] == []
    assert [hit["_score"] for hit in plain["hits"]["hits"]] == [0.0, 0.0]


async def test__terms_aggregations_count_values_or_words_of_the_matches() -> None:
    """By count then key, or as ``order`` says; a ``.text`` sub-field counts lowercased words once a document;
    ``include`` filters; ``missing`` counts the documents without a value.
    """  # noqa: D205 - one sentence
    fake = FakeClient()
    for document_id, document in {"a": {"t": ["X y", "y"]}, "b": {"t": "x"}, "c": {"u": 1}}.items():
        await fake.index(index="docs", id=document_id, document=document)
    aggs = {
        "values": {"terms": {"field": "t"}},
        "words": {"terms": {"field": "t.text", "size": 1}},
        "some": {"terms": {"field": "t.text", "include": "y.*"}},
        "by_key": {"terms": {"field": "t.text", "order": {"_key": "desc"}}},
        "fewest": {"terms": {"field": "t.text", "order": {"_count": "asc"}}},
        "missing": {"terms": {"field": "u", "missing": 0}},
    }

    found = await fake.search(index="docs", size=0, aggs=aggs)
    plain = await fake.search(index="docs")

    buckets = {name: found["aggregations"][name]["buckets"] for name in aggs}
    assert buckets["values"] == [
        {"key": "X y", "doc_count": 1},
        {"key": "x", "doc_count": 1},
        {"key": "y", "doc_count": 1},
    ]
    assert buckets["words"] == [{"key": "x", "doc_count": 2}]
    assert buckets["some"] == [{"key": "y", "doc_count": 1}]
    assert [bucket["key"] for bucket in buckets["by_key"]] == ["y", "x"]
    assert [bucket["key"] for bucket in buckets["fewest"]] == ["y", "x"]
    assert buckets["missing"] == [{"key": 0, "doc_count": 2}, {"key": 1, "doc_count": 1}]
    assert "aggregations" not in plain


async def test__composite_aggregations_page_through_the_key_combinations() -> None:
    """By key, a missing value first when it has a bucket, else left out; ``size`` buckets after ``after``."""
    fake = FakeClient()
    documents = {"a": {"t": "x", "s": "A"}, "b": {"t": "x", "s": "A", "f": True}, "c": {"t": "y", "s": "D"}, "d": {}}
    for document_id, document in documents.items():
        await fake.index(index="docs", id=document_id, document=document)
    sources = [
        {"type": {"terms": {"field": "t"}}},
        {"flag": {"terms": {"field": "f", "missing_bucket": True}}},
    ]

    first = await fake.search(index="docs", size=0, aggs={"c": {"composite": {"size": 2, "sources": sources}}})
    after = first["aggregations"]["c"]["after_key"]
    rest = await fake.search(
        index="docs", size=0, aggs={"c": {"composite": {"size": 2, "sources": sources, "after": after}}}
    )
    last = await fake.search(
        index="docs",
        size=0,
        aggs={"c": {"composite": {"size": 2, "sources": sources, "after": {"type": "y", "flag": None}}}},
    )

    assert first["aggregations"]["c"]["buckets"] == [
        {"key": {"type": "x", "flag": None}, "doc_count": 1},
        {"key": {"type": "x", "flag": True}, "doc_count": 1},
    ]
    assert rest["aggregations"]["c"] == {
        "buckets": [{"key": {"type": "y", "flag": None}, "doc_count": 1}],
        "after_key": {"type": "y", "flag": None},
    }
    assert last["aggregations"]["c"] == {"buckets": []}


async def test__an_index_is_read_by_its_alias_with_its_settings_and_mappings() -> None:
    """``indices.get`` of an alias answers the index behind it, as created; its ``body`` is the response."""
    fake = FakeClient()
    mappings = {"properties": {"guid": {"type": "keyword"}}}
    await fake.indices.create(
        index="docs-000001", aliases={"docs": {}}, mappings=mappings, settings={"index.mapping.x": False}
    )
    await fake.indices.create(index="other-000001", aliases={"other": {}})

    by_alias = await fake.indices.get(index="docs")
    by_pattern = await fake.indices.get(index="*-000001")

    assert by_alias.body == {
        "docs-000001": {"aliases": {"docs": {}}, "settings": {"index.mapping.x": False}, "mappings": mappings}
    }
    assert sorted(by_pattern) == ["docs-000001", "other-000001"]


async def test__a_reindex_copies_every_document_with_new_versions() -> None:
    """``reindex`` writes each source as stored into the destination, ``op_type`` honoured."""
    fake = FakeClient()
    await fake.index(index="old", id="a", document={"size": 1})
    await fake.index(index="old", id="b", document={"size": 2})
    await fake.index(index="new", id="b", document={"size": 9})

    created = await fake.reindex(source={"index": "old"}, dest={"index": "fresh"}, refresh=True)

    assert created == {"total": 2, "created": 2, "failures": []}
    assert (await fake.get(index="fresh", id="a"))["_source"] == {"size": 1}
    assert (await fake.get(index="fresh", id="a"))["_seq_no"] > (await fake.get(index="old", id="b"))["_seq_no"]
    with pytest.raises(ConflictError):
        await fake.reindex(source={"index": "old"}, dest={"index": "new", "op_type": "create"})


async def test__aliases_move_in_one_change_and_go_with_a_dropped_index() -> None:
    """``update_aliases`` removes then adds; deleting an index drops its settings, mappings and aliases."""
    fake = FakeClient()
    await fake.indices.create(index="docs-000001", aliases={"docs": {}}, mappings={"properties": {}})
    await fake.indices.create(index="docs-000002", mappings={"properties": {}})

    moved = await fake.indices.update_aliases(
        actions=[
            {"remove": {"index": "docs-000001", "alias": "docs"}},
            {"add": {"index": "docs-000002", "alias": "docs", "is_write_index": True}},
        ]
    )
    await fake.indices.delete(index="docs-000002")

    assert moved == {"acknowledged": True}
    assert "docs" not in fake.aliases
    assert "docs-000002" not in fake.index_mappings
    assert "docs-000001" in fake.index_mappings


async def test__a_knn_search_answers_the_nearest_its_filter_allows_and_adds_the_query_s_matches() -> None:
    """``knn`` alone: the ``k`` nearest the filter matches, ``(1 + cos) / 2`` times ``boost``; with a query, its
    matches join and the scores add; ``ids`` selects by document id.
    """  # noqa: D205 - one sentence
    fake = FakeClient()
    for document_id, vector, kind in (("a", [1.0, 0.0], "x"), ("b", [0.0, 1.0], "x"), ("c", [1.0, 0.0], "y")):
        await fake.index(index="docs", id=document_id, document={"kind": kind, "embedding": {"vector": vector}})
    await fake.index(index="docs", id="d", document={"kind": "x"})
    knn = {"field": "embedding.vector", "query_vector": [1.0, 0.0], "k": 2, "filter": {"term": {"kind": "x"}}}

    alone = await fake.search(index="docs", knn=knn, sort=[{"_score": {"order": "desc"}}])
    boosted = await fake.search(index="docs", knn=knn | {"boost": 10.0})
    joined = await fake.search(index="docs", knn=knn, query={"ids": {"values": ["d"]}})
    excluded = await fake.search(
        index="docs", knn=knn | {"filter": {"bool": {"must_not": [{"ids": {"values": ["a"]}}]}}}
    )

    assert [(hit["_id"], hit["_score"]) for hit in alone["hits"]["hits"]] == [("a", 1.0), ("b", 0.5)]
    assert {hit["_id"]: hit["_score"] for hit in boosted["hits"]["hits"]} == {"a": 10.0, "b": 5.0}
    assert {hit["_id"] for hit in joined["hits"]["hits"]} == {"a", "b", "d"}
    assert {hit["_id"] for hit in excluded["hits"]["hits"]} == {"b", "c"}


@pytest.mark.covers("aurelius_atlas_store_es.testing.fake.FakeClient.search", rules=["QRY-02"])
async def test__ids_match_none_and_case_insensitive_terms_match() -> None:
    """``ids`` lists the documents it matches, ``match_none`` matches none, a ``term`` with ``case_insensitive``
    matches a held string in any case, and one without matches only the exact value (16.9a, DD-1067).
    """  # noqa: D205 - one sentence
    fake = FakeClient()
    await fake.index(index="docs", id="a", document={"name": "Afvalbak", "n": 3})
    await fake.index(index="docs", id="b", document={"name": "Boom", "n": 4})

    def hits(answer: dict) -> list[str]:
        return sorted(hit["_id"] for hit in answer["hits"]["hits"])

    listed = await fake.search(index="docs", query={"ids": {"values": ["b", "z"]}})
    nothing = await fake.search(index="docs", query={"match_none": {}})
    folded = await fake.search(index="docs", query={"term": {"name": {"value": "AFVALBAK", "case_insensitive": True}}})
    exact = await fake.search(index="docs", query={"term": {"name": {"value": "AFVALBAK"}}})
    number = await fake.search(index="docs", query={"term": {"n": {"value": 4, "case_insensitive": True}}})

    assert hits(listed) == ["b"]
    assert hits(nothing) == []
    assert hits(folded) == ["a"]
    assert hits(exact) == []
    assert hits(number) == ["b"]


@pytest.mark.covers("aurelius_atlas_store_es.testing.fake.FakeClient.search", rules=["QRY-02"])
async def test__constant_and_function_scores_weigh_boost_and_cut_by_min_score() -> None:
    """A ``constant_score`` gives its ``boost`` to what its filter matches; a ``bool`` and a
    ``simple_query_string`` multiply by their ``boost``; a ``function_score`` multiplies its query's score by the
    weight of the first function whose filter matches, keeps its query's score when none does, and leaves out
    what scores below ``min_score`` (16.9a, DD-1067).
    """  # noqa: D205 - one sentence
    fake = FakeClient()
    documents = {
        "entity": {"typeName": "m4i_data_entity", "name": "Afvalbak"},
        "field": {"typeName": "m4i_field", "name": "afvalbak id"},
        "rule": {"typeName": "m4i_gov_data_quality", "name": "Afvalbak"},
        "other": {"typeName": "m4i_process", "name": "Legen"},
    }
    for document_id, document in documents.items():
        await fake.index(index="docs", id=document_id, document=document)
    text = {"simple_query_string": {"query": "afvalbak", "fields": ["name.text"], "boost": 2.0}}
    exact = {"constant_score": {"filter": {"term": {"name": {"value": "afvalbak", "case_insensitive": True}}}}}
    scored = {
        "bool": {
            "should": [{"bool": {"must": [text], "boost": 0.5}}, exact],
            "boost": 1.0,
        }
    }
    ranked = {
        "function_score": {
            "query": scored,
            "functions": [
                {"filter": {"terms": {"typeName": ["m4i_data_entity"]}}, "weight": 3.0},
                {"filter": {"terms": {"typeName": ["m4i_gov_data_quality"]}}, "weight": 0.0},
            ],
            "score_mode": "first",
            "boost_mode": "multiply",
            "min_score": 1e-9,
        }
    }
    boosted = {"constant_score": {"filter": {"ids": {"values": ["other"]}}, "boost": 4.0}}

    answer = await fake.search(index="docs", query=ranked, sort=[{"_score": {"order": "desc"}}], track_scores=True)
    constant = await fake.search(index="docs", query=boosted, track_scores=True)

    # entity: (0.5 * 2 + 1) * 3; field: the words only, no function matches; rule: weight 0, left out
    assert [(hit["_id"], hit["_score"]) for hit in answer["hits"]["hits"]] == [("entity", 6.0), ("field", 1.0)]
    assert [(hit["_id"], hit["_score"]) for hit in constant["hits"]["hits"]] == [("other", 4.0)]


@pytest.mark.covers("aurelius_atlas_store_es.testing.fake.FakeClient.search", rules=["QRY-02"])
async def test__a_terms_bucket_runs_its_own_aggregations_over_its_documents() -> None:
    """A ``terms`` aggregation's ``aggs`` run per bucket over the documents holding its key; ``top_hits`` answers
    the first ``size`` of them, three by default (16.10a, DD-1091).
    """  # noqa: D205 - one sentence
    fake = FakeClient()
    documents = {
        "f-1": {"system": ["s-1"], "kind": "a"},
        "f-2": {"system": ["s-1", "s-2"], "kind": "b"},
        "f-3": {"system": ["s-2"], "kind": "b"},
    }
    for document_id, document in documents.items():
        await fake.index(index="docs", id=document_id, document=document)
    await fake.indices.refresh(index="docs")

    answer = await fake.search(
        index="docs",
        size=0,
        aggs={
            "systems": {
                "terms": {"field": "system"},
                "aggs": {"first": {"top_hits": {"size": 1}}, "kinds": {"terms": {"field": "kind"}}},
            },
            "all": {"top_hits": {}},
        },
    )

    buckets = answer["aggregations"]["systems"]["buckets"]
    assert [(bucket["key"], bucket["doc_count"]) for bucket in buckets] == [("s-1", 2), ("s-2", 2)]
    assert len(buckets[0]["first"]["hits"]["hits"]) == 1
    assert buckets[0]["first"]["hits"]["hits"][0]["_source"]["system"][0] == "s-1"
    assert [kind["key"] for kind in buckets[1]["kinds"]["buckets"]] == ["b"]
    assert len(answer["aggregations"]["all"]["hits"]["hits"]) == 3
