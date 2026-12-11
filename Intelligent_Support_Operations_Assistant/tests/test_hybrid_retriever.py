from support_assistant.retrieval.hybrid_retriever import reciprocal_rank_fusion

def test_rrf_merges_and_ranks_shared_hits():
    dense = [{"id": "a", "text": "A"}, {"id": "b", "text": "B"}]
    sparse = [{"id": "b", "text": "B"}, {"id": "c", "text": "C"}]
    result = reciprocal_rank_fusion([dense, sparse])
    assert result[0]["id"] == "b"
    assert {x["id"] for x in result} == {"a", "b", "c"}
