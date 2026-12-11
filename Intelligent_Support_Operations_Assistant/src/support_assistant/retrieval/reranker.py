from sentence_transformers import CrossEncoder
#modified
import logging

logger = logging.getLogger(__name__)

class CrossEncoderReranker:
    def __init__(self, model_name="cross-encoder/ms-marco-MiniLM-L6-v2"):
        from sentence_transformers import CrossEncoder
        self.model = CrossEncoder(model_name)

    def rerank(self, query, hits, top_k=5):
        logger.info("#--->>Starting document reranking")
        if not hits:
            return []
        scores = self.model.predict([(query, h["text"]) for h in hits])
        ranked = []
        for hit, score in zip(hits, scores):
            item = dict(hit); item["rerank_score"] = float(score); ranked.append(item)
        return sorted(ranked, key=lambda x: x["rerank_score"], reverse=True)[:top_k]
