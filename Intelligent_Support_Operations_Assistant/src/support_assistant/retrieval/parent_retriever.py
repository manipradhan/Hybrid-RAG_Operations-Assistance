def expand_parent_context(hits):
    # Child chunk remains the citation target; parent text supplies additional context.
    result = []
    for hit in hits:
        item = dict(hit)
        item["context_text"] = (item.get("metadata") or {}).get("parent_text") or item["text"]
        result.append(item)
    return result
