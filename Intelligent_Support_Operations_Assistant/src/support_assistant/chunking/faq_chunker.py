import re

def chunk_faq(text):
    # Each question with its answer is a retrieval unit.
    pattern = re.compile(r"(?im)(?:^|\n)\s*(Q|Question)\s*:\s*(.*?)(?:\n\s*(A|Answer)\s*:\s*)(.*?)(?=(?:\n\s*(?:Q|Question)\s*:)|\Z)", re.S)
    matches = []
    for m in pattern.finditer(text):
        q = " ".join(m.group(2).split())
        a = " ".join(m.group(4).split())
        if q and a:
            matches.append(f"Question: {q}\nAnswer: {a}")
    return matches
