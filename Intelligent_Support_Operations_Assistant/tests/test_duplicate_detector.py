from support_assistant.validation.duplicate_detector import remove_duplicate_chunks
from support_assistant.models import Chunk

def test_duplicate_chunks_removed():
    items = [
        Chunk("1", "same text", {"document_id": "D"}),
        Chunk("2", " same   text ", {"document_id": "D"})
    ]
    assert len(remove_duplicate_chunks(items)) == 1
