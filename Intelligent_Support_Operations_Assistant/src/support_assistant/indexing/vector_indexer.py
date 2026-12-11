
from ..config import CHROMA_PATH, CHROMA_COLLECTION


class VectorIndexer:
    def __init__(self):
        import chromadb

        self.client = chromadb.PersistentClient(path=CHROMA_PATH)
        self.collection = self.client.get_or_create_collection(
            name=CHROMA_COLLECTION,
            metadata={"hnsw:space": "cosine"}
        )

    def upsert(self, chunks, embeddings):
        self.collection.upsert(
            ids=[c.chunk_id for c in chunks],
            documents=[c.text for c in chunks],
            metadatas=[
                {k: _scalar(v) for k, v in c.metadata.items()}
                for c in chunks
            ],
            embeddings=embeddings
        )


    def list_documents(self):
        """Return distinct documents currently represented in the Chroma collection.

        Chroma stores chunks rather than a separate document registry, so this
        method groups chunk metadata by document_id and counts indexed chunks.
        """
        documents = {}
        offset = 0
        page_size = 1000

        while True:
            page = self.collection.get(
                limit=page_size,
                offset=offset,
                include=["metadatas"],
            )
            ids = page.get("ids", []) or []
            metadatas = page.get("metadatas", []) or []

            if not ids:
                break

            for chunk_id, metadata in zip(ids, metadatas):
                metadata = metadata or {}
                document_id = metadata.get("document_id")
                if not document_id:
                    # Do not infer a document ID from arbitrary chunk IDs;
                    # report these separately so malformed metadata is visible.
                    document_id = "UNKNOWN"

                record = documents.setdefault(
                    str(document_id),
                    {
                        "document_id": str(document_id),
                        "document_name": metadata.get("document_name") or "Unknown",
                        "document_type": metadata.get("document_type") or "Unknown",
                        "category": metadata.get("category") or "Unknown",
                        "chunk_count": 0,
                    },
                )
                record["chunk_count"] += 1

                # Fill sparse metadata from a later chunk if available.
                for field in ("document_name", "document_type", "category"):
                    if record[field] == "Unknown" and metadata.get(field):
                        record[field] = metadata[field]

            offset += len(ids)
            if len(ids) < page_size:
                break

        return sorted(
            documents.values(),
            key=lambda item: item["document_id"].casefold(),
        )

    def delete_document(self, document_id: str, confirm: bool = False):
        """
        Delete all indexed chunks for one document.

        Without confirmation, this performs a dry run.
        """

        document_id = document_id.strip().upper()

        if not document_id:
            raise ValueError("document_id cannot be empty")

        records = self.collection.get(
            where={"document_id": document_id},
            include=["metadatas"]
        )

        chunk_ids = records.get("ids", [])
        count = len(chunk_ids)

        if count == 0:
            return {
                "status": "NOT_FOUND",
                "document_id": document_id,
                "deleted_chunks": 0
            }

        if not confirm:
            return {
                "status": "CONFIRMATION_REQUIRED",
                "document_id": document_id,
                "matching_chunks": count,
                "message": "Run again with --confirm to delete."
            }

        self.collection.delete(ids=chunk_ids)

        return {
            "status": "DELETED",
            "document_id": document_id,
            "deleted_chunks": count
        }


def _scalar(value):
    if value is None:
        return ""
    if isinstance(value, (str, int, float, bool)):
        return value
    return str(value)

