from docx import Document
from ..models import ContentBlock

def parse_docx(path):
    doc = Document(path)
    blocks = []
    current_heading = ""
    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue
        style = para.style.name if para.style else ""
        if style.startswith("Heading"):
            current_heading = text
            blocks.append(ContentBlock(text=text, block_type="heading", section=current_heading))
        else:
            blocks.append(ContentBlock(text=text, block_type="paragraph", section=current_heading))
    for table_no, table in enumerate(doc.tables, 1):
        rows = []
        for row_no, row in enumerate(table.rows, 1):
            cells = [c.text.strip().replace("\n", " / ") for c in row.cells]
            if any(cells):
                rows.append((row_no, cells))
        if not rows:
            continue
        headers = rows[0][1]
        for row_no, cells in rows[1:]:
            fields = []
            for i, value in enumerate(cells):
                if value:
                    header = headers[i] if i < len(headers) and headers[i] else f"Column_{i+1}"
                    fields.append(f"{header}: {value}")
            if fields:
                blocks.append(ContentBlock(
                    text=f"Table {table_no}\n" + "\n".join(fields),
                    block_type="table_row", section=current_heading,
                    row_number=row_no, table_name=f"Table_{table_no}"
                ))
    return blocks
