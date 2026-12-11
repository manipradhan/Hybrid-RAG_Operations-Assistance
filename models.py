from dataclasses import dataclass, field, asdict
from typing import Any

@dataclass
class ContentBlock:
    text: str
    block_type: str = "paragraph"
    section: str = ""
    page_number: int | None = None
    sheet_name: str = ""
    row_number: int = -1
    table_name: str = ""
    extra: dict[str, Any] = field(default_factory=dict)

@dataclass
class CanonicalDocument:
    document_id: str
    document_name: str
    file_type: str
    blocks: list[ContentBlock]
    metadata: dict[str, Any] = field(default_factory=dict)

@dataclass
class Chunk:
    chunk_id: str
    text: str
    metadata: dict[str, Any]

    def to_dict(self):
        return {"id": self.chunk_id, "text": self.text, "metadata": self.metadata}
