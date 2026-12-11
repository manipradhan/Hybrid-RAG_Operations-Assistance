from collections import defaultdict

def reciprocal_rank_fusion(result_sets, k=60):
    scores, records = defaultdict(float), {}
    for result_set in result_sets:
        for rank, hit in enumerate(result_set, 1):
            scores[hit["id"]] += 1.0 / (k + rank)
            records[hit["id"]] = hit
    fused = []
    for cid, score in sorted(scores.items(), key=lambda x: x[1], reverse=True):
        item = dict(records[cid]); item["rrf_score"] = score
        fused.append(item)
    return fused

class HybridRetriever:
    def __init__(self):
        from .vector_retriever import VectorRetriever
        from .bm25_retriever import BM25Retriever
        self.dense, self.sparse = VectorRetriever(), BM25Retriever()

    def search(self, query, dense_k=12, sparse_k=12, fused_k=12, where=None):
        dense = self.dense.search(query, dense_k, where)
        sparse = self.sparse.search(query, sparse_k)
        return reciprocal_rank_fusion([dense, sparse])[:fused_k]
