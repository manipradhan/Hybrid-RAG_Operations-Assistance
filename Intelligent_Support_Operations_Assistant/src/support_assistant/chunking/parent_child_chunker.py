from .token_utils import split_by_tokens
from ..config import PARENT_CHUNK_SIZE_TOKENS, CHILD_CHUNK_SIZE_TOKENS, CHILD_OVERLAP_TOKENS

def parent_child(text):
    parents = split_by_tokens(text, PARENT_CHUNK_SIZE_TOKENS, 0)
    output = []
    for p_idx, parent in enumerate(parents):
        children = split_by_tokens(parent, CHILD_CHUNK_SIZE_TOKENS, CHILD_OVERLAP_TOKENS)
        for c_idx, child in enumerate(children):
            output.append({
                "text": child,
                "parent_text": parent,
                "parent_index": p_idx,
                "child_index": c_idx
            })
    return output
