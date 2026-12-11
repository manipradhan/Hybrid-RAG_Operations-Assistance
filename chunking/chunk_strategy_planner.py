from ..classifier.content_classifier import classify_block

def select_strategy(document, block):
    kind = document.metadata.get("document_type", "GENERAL")
    content_kind = classify_block(block)
    if content_kind == "FAQ" or kind == "FAQ":
        return "faq"
    if block.block_type == "table_row" or kind == "EXCEL_MATRIX":
        return "table"
    if content_kind == "RULE" or kind == "POLICY":
        return "rule_aware"
    if content_kind == "PROCEDURE" or kind == "PROCEDURE":
        return "parent_child"
    return "recursive"
