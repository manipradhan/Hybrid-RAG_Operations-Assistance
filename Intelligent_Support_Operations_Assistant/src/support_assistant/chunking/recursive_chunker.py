from .token_utils import split_by_tokens
from ..config import CHUNK_SIZE_TOKENS, CHUNK_OVERLAP_TOKENS

def chunk_text(text, size=CHUNK_SIZE_TOKENS, overlap=CHUNK_OVERLAP_TOKENS):
    # Preserve paragraph and sentence boundaries before falling back to word windows.
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    result, current = [], ""
    for para in paragraphs:
        candidate = f"{current}\n\n{para}".strip() if current else para
        if len(candidate.split()) <= size * 1.5:
            current = candidate
        else:
            if current:
                result.extend(split_by_tokens(current, size, overlap))
            current = para
    if current:
        result.extend(split_by_tokens(current, size, overlap))
    return result
