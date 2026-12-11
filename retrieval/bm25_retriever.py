import re
from ..config import CHROMA_PATH, CHROMA_COLLECTION

def tokenize(text):
    return re.findall(r"[a-zA-Z0-9_₹-]+", (text or "").lower())

class BM25Retriever:
    """Build an in-memory BM25 index from records in the Chroma collection."""
    def __init__(self):
        import chromadb
        from rank_bm25 import BM25Okapi
        client = chromadb.PersistentClient(path=CHROMA_PATH)
        records = client.get_or_create_collection(name=CHROMA_COLLECTION).get(
            include=["documents", "metadatas"])
        self.ids, self.docs, self.metas = records["ids"], records["documents"], records["metadatas"]
        self.bm25 = BM25Okapi([tokenize(d) for d in self.docs]) if self.docs else None

    def search(self, query, top_k=10):
        if not self.bm25:
            return []
        scores = self.bm25.get_scores(tokenize(query))
        ranked = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)[:top_k]
        return [{"id": self.ids[i], "text": self.docs[i], "metadata": self.metas[i] or {},
                 "sparse_score": float(score), "source": "sparse"}
                for i, score in ranked if score > 0]
