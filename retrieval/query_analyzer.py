import re

def analyze_query(question: str) -> dict:
    q = re.sub(r"\s+", " ", question.strip())
    if not q:
        raise ValueError("Question cannot be empty")
    entities = re.findall(r"\b(?:R\d{2}|EX-\d{2}|SEV[1-4])\b", q, re.I)
    return {"original_query": question, "normalized_query": q, "entities": entities,
            "intent": "policy_or_procedure_lookup"}
