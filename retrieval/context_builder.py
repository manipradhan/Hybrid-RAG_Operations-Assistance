from ..enrichment.authority_resolver import resolve_precedence


def build_context(hits, max_chars=18000):
    # Explicit policy precedence is applied before context assembly; retrieval rank
    # remains available in each hit for diagnostics.
    ordered_hits = resolve_precedence(hits)
    blocks, used = [], 0
    for i, hit in enumerate(ordered_hits, 1):
        meta = hit.get("metadata") or {}
        authority = meta.get("authority_level", "REFERENCE")
        approval = meta.get("approval_status", "APPROVED")
        block = (
            f"[Source {i}: {meta.get('document_name') or meta.get('document_id')}; "
            f"Authority: {authority}; Document status: {approval}; "
            f"Section: {meta.get('section', '')}; Page: {meta.get('page_number', '')}; "
            f"Chunk: {hit.get('id')}]\n{hit.get('context_text') or hit['text']}"
        )
        if used + len(block) > max_chars:
            break
        blocks.append(block)
        used += len(block)
    return "\n\n---\n\n".join(blocks)
