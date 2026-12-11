from ..models import ContentBlock

def parse_text(path):
    text = path.read_text(encoding="utf-8", errors="replace")
    return [ContentBlock(text=text.strip(), block_type="text")] if text.strip() else []
