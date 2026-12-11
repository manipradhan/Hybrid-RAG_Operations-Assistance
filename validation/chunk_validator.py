def validate_chunks(chunks):
    errors = []
    for i, chunk in enumerate(chunks):
        if not chunk.text.strip():
            errors.append(f"Chunk {i} is empty.")
        if len(chunk.text.strip()) < 15:
            errors.append(f"Chunk {i} is suspiciously short.")
        if not chunk.metadata.get("document_id"):
            errors.append(f"Chunk {i} is missing document_id.")
    return {"valid": not errors, "errors": errors}
