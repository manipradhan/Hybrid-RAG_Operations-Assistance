def validate_document(document):
    errors = []
    warnings = []
    if not document.blocks:
        errors.append("No content blocks extracted.")
    if document.file_type == ".pdf":
        pages = {b.page_number for b in document.blocks if b.page_number}
        if not pages:
            warnings.append("No page-level text extracted; scanned PDF OCR may be required.")
    if document.file_type == ".xlsx" and not any(b.block_type == "table_row" for b in document.blocks):
        warnings.append("No spreadsheet records extracted; inspect header detection and worksheet filters.")
    return {"valid": not errors, "errors": errors, "warnings": warnings}
