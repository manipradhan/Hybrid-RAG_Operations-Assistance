from openpyxl import load_workbook
from ..config import SKIP_WORKSHEET_KEYWORDS
from ..models import ContentBlock

HEADER_ALIASES = {
    "rule id": {"rule id", "id", "code", "error code", "exception code"},
    "category": {"category", "type", "exception"},
    "condition": {"condition", "trigger", "description", "definition"},
    "priority / review state": {"priority / review state", "priority", "review state"},
    "route to": {"route to", "route", "owner", "team"},
    "response sla": {"response sla", "sla", "response target"},
}

def _cell(v):
    if v is None:
        return ""
    if hasattr(v, "isoformat"):
        return v.isoformat()
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()

def _detect_header(rows):
    # Prefer a row containing multiple recognizable business column labels.
    for idx, row in enumerate(rows):
        vals = {v.strip().lower() for v in row if v.strip()}
        hits = 0
        for aliases in HEADER_ALIASES.values():
            if vals.intersection(aliases):
                hits += 1
        if hits >= 2:
            return idx
    # Fallback: first row with at least two non-empty cells.
    for idx, row in enumerate(rows):
        if sum(bool(v) for v in row) >= 2:
            return idx
    return None

def parse_excel(path):
    wb = load_workbook(path, read_only=True, data_only=True)
    blocks = []
    try:
        for ws in wb.worksheets:
            if any(k in ws.title.lower() for k in SKIP_WORKSHEET_KEYWORDS):
                continue
            rows = [[_cell(v) for v in row] for row in ws.iter_rows(values_only=True)]
            header_idx = _detect_header(rows)
            if header_idx is None:
                continue
            raw_headers = rows[header_idx]
            headers = [v if v else f"Column_{i+1}" for i, v in enumerate(raw_headers)]
            for physical_row, values in enumerate(rows[header_idx+1:], start=header_idx+2):
                if not any(values):
                    continue
                fields = []
                for i, value in enumerate(values):
                    if value:
                        h = headers[i] if i < len(headers) else f"Column_{i+1}"
                        fields.append(f"{h}: {value}")
                if fields:
                    blocks.append(ContentBlock(
                        text=f"Worksheet: {ws.title}\nExcel row: {physical_row}\n" + "\n".join(fields),
                        block_type="table_row", section=ws.title,
                        sheet_name=ws.title, row_number=physical_row,
                        table_name=ws.title,
                        extra={"header_row_number": header_idx + 1, "column_names": [h for h,v in zip(headers, values) if v]}
                    ))
    finally:
        wb.close()
    return blocks
