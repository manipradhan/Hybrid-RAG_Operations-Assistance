import hashlib
import json
from pathlib import Path
from .config import SUPPORTED_EXTENSIONS, EMBEDDING_MODEL
from .models import Chunk
from .normalization.canonical_document import to_canonical_document
from .normalization.structure_normalizer import normalize_text
from .chunking.chunk_strategy_planner import select_strategy
from .chunking.recursive_chunker import chunk_text
from .chunking.faq_chunker import chunk_faq
from .chunking.table_chunker import chunk_table_record
from .chunking.procedure_chunker import chunk_procedure
from .chunking.parent_child_chunker import parent_child
from .enrichment.metadata_enricher import enrich_metadata
from .enrichment.contextual_enricher import add_context_prefix
from .enrichment.authority_resolver import conservative_authority_defaults
from .validation.extraction_validator import validate_document
from .validation.chunk_validator import validate_chunks
from .validation.duplicate_detector import remove_duplicate_chunks

def _fingerprint(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()

def build_chunks(document):
    document.metadata.update(conservative_authority_defaults(document.metadata.get("document_type")))
    result = []
    for block_idx, block in enumerate(document.blocks):
        block.text = normalize_text(block.text)
        strategy = select_strategy(document, block)
        parent_info = {}
        if strategy == "faq":
            pieces = chunk_faq(block.text) or [block.text]
        elif strategy == "table":
            pieces = [chunk_table_record(block)]
        elif strategy == "parent_child":
            parent_info_list = parent_child(block.text)
            pieces = []
            for item in parent_info_list:
                pieces.append(item["text"])
                parent_info[len(pieces)-1] = {
                    "parent_text": item["parent_text"],
                    "parent_index": item["parent_index"],
                    "child_index": item["child_index"],
                }
        elif strategy == "rule_aware":
            # Keep mandatory rules together; split only oversized blocks.
            pieces = [block.text] if len(block.text.split()) < 900 else chunk_text(block.text)
        else:
            pieces = chunk_text(block.text)
        for local_idx, piece in enumerate(pieces):
            extra = parent_info.get(local_idx, {})
            chunk_type = strategy.upper()
            text = add_context_prefix(document, block, piece)
            metadata = enrich_metadata(document, block, strategy, chunk_type,
                                       len(result), extra=extra)
            chunk_id = f"{document.document_id}:{_fingerprint_text(text)[:16]}"
            result.append(Chunk(chunk_id=chunk_id, text=text, metadata=metadata))
    result = remove_duplicate_chunks(result)
    validation = validate_chunks(result)
    if not validation["valid"]:
        raise ValueError(f"Chunk validation failed: {validation['errors']}")
    return result

def _fingerprint_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def ingest_file(path, index=False):
    path = Path(path)
    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        return {"status": "SKIPPED", "file": str(path), "reason": "Unsupported extension"}
    document = to_canonical_document(path)
    validation = validate_document(document)
    if not validation["valid"]:
        return {"status": "FAILED", "file": str(path), "validation": validation}
    chunks = build_chunks(document)
    result = {
        "status": "PROCESSED",
        "file": str(path),
        "document_id": document.document_id,
        "fingerprint": _fingerprint(path),
        "document_type": document.metadata.get("document_type"),
        "chunks": chunks,
        "warnings": validation["warnings"],
    }
    if index and chunks:
        from .embedding.embedding_service import EmbeddingService
        from .indexing.vector_indexer import VectorIndexer
        embedder = EmbeddingService(EMBEDDING_MODEL)
        vectors = embedder.embed([c.text for c in chunks])
        VectorIndexer().upsert(chunks, vectors)
        result["index_status"] = "INDEXED"
    return result

def ingest_folder(folder, index=False):
    folder = Path(folder)
    results = []
    for path in sorted(folder.rglob("*")):
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS:
            try:
                r = ingest_file(path, index=index)
                results.append(r)
            except Exception as exc:
                results.append({"status": "FAILED", "file": str(path), "error": str(exc)})
    return results

def write_jsonl(chunks, output_path):
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        for chunk in chunks:
            f.write(json.dumps(chunk.to_dict(), ensure_ascii=False) + "\n")
