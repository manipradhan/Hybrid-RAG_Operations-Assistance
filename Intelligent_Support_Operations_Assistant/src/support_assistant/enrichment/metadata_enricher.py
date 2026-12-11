from datetime import datetime, timezone
from .authority_resolver import conservative_authority_defaults

def enrich_metadata(document, block, strategy, chunk_type, index, extra=None):
    document_id = document.document_id
    defaults = conservative_authority_defaults(
        document.metadata.get("document_type"), document_id
    )
    # Explicit source metadata wins; assessment defaults fill only missing values.
    base = {
        "document_id": document_id,
        "document_name": document.document_name,
        "file_type": document.file_type,
        "document_type": document.metadata.get("document_type", "GENERAL"),
        "category": document.metadata.get("category", "GENERAL"),
        "document_version": document.metadata.get("document_version", "UNKNOWN"),
        "effective_date": document.metadata.get("effective_date", "UNKNOWN"),
        "authority_level": document.metadata.get("authority_level", defaults["authority_level"]),
        "authority_rank": document.metadata.get("authority_rank", defaults["authority_rank"]),
        "approval_status": document.metadata.get("approval_status", defaults["approval_status"]),
        "source_status": document.metadata.get("source_status", defaults["source_status"]),
        "governance_basis": document.metadata.get("governance_basis", defaults["governance_basis"]),
        "section": block.section,
        "page_number": block.page_number if block.page_number is not None else -1,
        "sheet_name": block.sheet_name,
        "row_number": block.row_number,
        "table_name": block.table_name,
        "chunking_strategy": strategy,
        "chunk_type": chunk_type,
        "chunk_index": index,
        "ingestion_timestamp": datetime.now(timezone.utc).isoformat(),
    }
    # Keep parser-extracted metadata, then explicitly supplied chunk metadata.
    base.update(block.extra or {})
    if extra:
        base.update(extra)
    return base