def chunk_table_record(block):
    # A logical row is intentionally kept whole, with its sheet/table and row context.
    prefix = []
    if block.table_name:
        prefix.append(f"Table/Worksheet: {block.table_name}")
    if block.sheet_name:
        prefix.append(f"Worksheet: {block.sheet_name}")
    if block.row_number >= 0:
        prefix.append(f"Source row: {block.row_number}")
    return "\n".join(prefix + [block.text]).strip()
