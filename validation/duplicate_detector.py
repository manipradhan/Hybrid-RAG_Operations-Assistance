import hashlib

def text_hash(text):
    normalized = " ".join(text.lower().split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

def remove_duplicate_chunks(chunks):
    seen, result = set(), []
    for chunk in chunks:
        key = text_hash(chunk.text)
        if key not in seen:
            seen.add(key)
            result.append(chunk)
    return result
