from .retrieval_evaluator import recall_at_k, reciprocal_rank

def evaluate_case(question, retrieved_hits, relevant_chunk_ids, k=5):
    ids = [hit["id"] for hit in retrieved_hits]
    return {"question": question, f"recall@{k}": recall_at_k(ids, relevant_chunk_ids, k),
            "mrr": reciprocal_rank(ids, relevant_chunk_ids)}
