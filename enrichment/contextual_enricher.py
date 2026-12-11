def add_context_prefix(document, block, text):
    parts = [f"Document: {document.document_name}"]
    if block.section:
        parts.append(f"Section: {block.section}")
    if block.page_number:
        parts.append(f"Page: {block.page_number}")
    if block.sheet_name:
        parts.append(f"Worksheet: {block.sheet_name}")
    return "\n".join(parts) + "\n\n" + text
