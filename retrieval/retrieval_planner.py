def plan_retrieval(query_info: dict) -> dict:
    return {"top_k_dense": 12, "top_k_sparse": 12, "top_k_fused": 12,
            "top_k_reranked": 5, "filters": None}
