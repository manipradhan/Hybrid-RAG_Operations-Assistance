def classify_block(block) -> str:
    text = block.text.strip()
    if block.block_type == "table_row":
        return "TABLE_RECORD"
    if block.block_type == "faq":
        return "FAQ"
    low = text.lower()
    if low.startswith(("q:", "question:")) and "a:" in low:
        return "FAQ"
    if any(x in low for x in ["must never", "must not", "never ask", "mandatory", "prohibited"]):
        return "RULE"
    if any(x in low for x in ["step 1", "step 2", "first,", "then ", "finally"]):
        return "PROCEDURE"
    return "NARRATIVE"
