import re
import pymupdf as fitz
from ..models import ContentBlock

def parse_pdf(path):
    blocks = []
    with fitz.open(path) as pdf:
        for page_no, page in enumerate(pdf, 1):
            text = page.get_text("text").strip()
            if not text:
                continue
            current_heading = ""
            for paragraph in re.split(r"\n\s*\n", text):
                paragraph = re.sub(r"[ \t]+", " ", paragraph).strip()
                if not paragraph:
                    continue
                lines = [x.strip() for x in paragraph.splitlines() if x.strip()]
                first = lines[0] if lines else ""
                if re.match(r"^(\d+(\.\d+)*\.?\s+|[A-Z][A-Za-z /&()-]{3,}$)", first):
                    if len(first) < 120:
                        current_heading = first
                # Keep a paragraph/table-like block intact; table extraction can be
                # upgraded with Docling/Camelot for complex layouts.
                blocks.append(ContentBlock(
                    text="\n".join(lines),
                    block_type="pdf_text",
                    section=current_heading,
                    page_number=page_no
                ))
    return blocks
