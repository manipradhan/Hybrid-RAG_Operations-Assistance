from pathlib import Path
from .pdf_parser import parse_pdf
from .docx_parser import parse_docx
from .excel_parser import parse_excel
from .text_parser import parse_text

def parse_file(path):
    p = Path(path)
    ext = p.suffix.lower()
    if ext == ".pdf":
        return parse_pdf(p)
    if ext == ".docx":
        return parse_docx(p)
    if ext == ".xlsx":
        return parse_excel(p)
    if ext in {".txt", ".md"}:
        return parse_text(p)
    raise ValueError(f"Unsupported file type: {ext}")
