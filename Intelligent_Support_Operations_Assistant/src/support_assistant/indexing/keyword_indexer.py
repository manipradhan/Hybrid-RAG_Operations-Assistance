class KeywordIndexer:
    # Placeholder adapter: integrate BM25 (e.g. rank_bm25 or OpenSearch) here.
    # Kept separate so keyword retrieval can be introduced without changing parsers/chunkers.
    def index(self, chunks):
        return {"status": "NOT_CONFIGURED", "records": len(chunks)}
