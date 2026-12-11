def semantic_chunk(text, embedder=None, max_chars=2400):
    # Safe baseline fallback. Supply a sentence embedder to add embedding-distance
    # breakpoints; structure boundaries should still take precedence.
    sentences = [s.strip() for s in text.replace("\n", " ").split(". ") if s.strip()]
    groups, current = [], ""
    for sentence in sentences:
        candidate = (current + ". " + sentence).strip(". ") if current else sentence
        if len(candidate) > max_chars and current:
            groups.append(current)
            current = sentence
        else:
            current = candidate
    if current:
        groups.append(current)
    return groups
