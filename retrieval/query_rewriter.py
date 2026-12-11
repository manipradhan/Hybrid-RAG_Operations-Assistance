def rewrite_query(query_info: dict) -> list[str]:
    # Deterministic baseline; replace behind this interface with an LLM rewriter if needed.
    return [query_info["normalized_query"]]
