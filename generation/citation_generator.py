def source_manifest(hits):
    sources = []
    for i, hit in enumerate(hits, 1):
        meta = hit.get("metadata") or {}
        sources.append({"source_number": i, "chunk_id": hit.get("id"),
                        "document_id": meta.get("document_id"),
                        "document_name": meta.get("document_name"),
                        "section": meta.get("section"), "page_number": meta.get("page_number"),
                        "sheet_name": meta.get("sheet_name"), "row_number": meta.get("row_number")})
    return sources
