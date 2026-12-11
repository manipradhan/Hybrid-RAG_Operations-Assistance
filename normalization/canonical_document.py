from pathlib import Path
from ..models import CanonicalDocument
from ..parsers import parse_file
from ..classifier.document_classifier import classify_document

def to_canonical_document(path):
    p = Path(path)
    blocks = parse_file(p)
    if not blocks:
        raise ValueError(f"No extractable content in {p.name}")
    classification = classify_document(p, blocks)
    return CanonicalDocument(
        document_id=p.stem.upper().replace(" ", "_"),
        document_name=p.name,
        file_type=p.suffix.lower(),
        blocks=blocks,
        metadata=classification
    )
