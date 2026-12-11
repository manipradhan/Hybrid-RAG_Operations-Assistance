import re

def chunk_procedure(text):
    # Keep numbered/bulleted procedure sequences together where practical.
    lines = [x.strip() for x in text.splitlines() if x.strip()]
    if not lines:
        return []
    if any(re.match(r"(?i)(step\s+\d+|\d+[.)]\s+|[-•])", x) for x in lines):
        return ["\n".join(lines)]
    return [text.strip()]
