try:
    import tiktoken
    _ENC = tiktoken.get_encoding("cl100k_base")
except Exception:
    _ENC = None

def count_tokens(text):
    if _ENC:
        return len(_ENC.encode(text))
    return max(1, len(text.split()))

def split_by_tokens(text, max_tokens, overlap=0):
    words = text.split()
    if not words:
        return []
    # Word-window fallback is also used after token count to keep boundaries simple.
    # For strict token limits, replace with tokenizer-aware slicing for your model.
    scale = max(1, int(len(words) / max(1, count_tokens(text))))
    size = max(1, max_tokens * scale)
    step = max(1, size - overlap * scale)
    return [" ".join(words[i:i+size]) for i in range(0, len(words), step)]
