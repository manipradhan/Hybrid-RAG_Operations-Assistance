from ..config import CHROMA_PATH, CHROMA_COLLECTION, EMBEDDING_MODEL

class VectorRetriever:
    def __init__(self):
        import chromadb
        from sentence_transformers import SentenceTransformer
        self.client = chromadb.PersistentClient(path=CHROMA_PATH)
        self.collection = self.client.get_or_create_collection(
            name=CHROMA_COLLECTION, metadata={"hnsw:space": "cosine"})
        self.embedder = SentenceTransformer(EMBEDDING_MODEL)

    def search(self, query: str, top_k: int = 10, where=None):
        vector = self.embedder.encode([query], normalize_embeddings=True).tolist()[0]
        result = self.collection.query(query_embeddings=[vector], n_results=top_k, where=where)
        hits = []
        ids = (result.get("ids") or [[]])[0]
        docs = (result.get("documents") or [[]])[0]
        metas = (result.get("metadatas") or [[]])[0]
        distances = (result.get("distances") or [[]])[0]
        for i, cid in enumerate(ids):
            hits.append({"id": cid, "text": docs[i], "metadata": metas[i] or {},
                         "dense_distance": distances[i] if i < len(distances) else None,
                         "source": "dense"})
        return hits
