def recall_at_k(retrieved_ids, relevant_ids, k=5):
    relevant = set(relevant_ids)
    return len(set(retrieved_ids[:k]) & relevant) / len(relevant) if relevant else 0.0

def reciprocal_rank(retrieved_ids, relevant_ids):
    relevant = set(relevant_ids)
    for rank, item in enumerate(retrieved_ids, 1):
        if item in relevant: return 1.0 / rank
    return 0.0
