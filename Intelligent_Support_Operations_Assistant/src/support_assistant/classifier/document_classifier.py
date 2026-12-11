from pathlib import Path

def classify_document(path: str | Path, blocks=None) -> dict:
    p = Path(path)
    name = p.stem.lower()
    text = "\n".join(b.text for b in (blocks or [])[:30]).lower()
    if "faq" in name or "frequently asked" in text:
        kind = "FAQ"
    elif "matrix" in name or "error_codes" in name or "return_codes" in name:
        kind = "EXCEL_MATRIX" if p.suffix.lower() == ".xlsx" else "REFERENCE_TABLE"
    elif "policy" in name or "policy" in text[:3000]:
        kind = "POLICY"
    elif "procedure" in name or "procedure" in text[:3000] or "guide" in name:
        kind = "PROCEDURE"
    elif p.suffix.lower() == ".xlsx":
        kind = "EXCEL_MATRIX"
    else:
        kind = "GENERAL"
    return {"document_type": kind, "category": _category(name, text)}

def _category(name, text):
    value = f"{name} {text[:1500]}"
    for term, category in [
        ("ach", "PAYMENTS"), ("payment", "PAYMENTS"),
        ("security", "SECURITY"), ("incident", "SECURITY"),
        ("servicing", "CUSTOMER_SERVICE"), ("customer", "CUSTOMER_SERVICE"),
        ("escalation", "OPERATIONS"), ("fee", "FEES"),
    ]:
        if term in value:
            return category
    return "GENERAL"
