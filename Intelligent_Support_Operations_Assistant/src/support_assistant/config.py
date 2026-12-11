import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "data"

CHUNK_SIZE_TOKENS = int(os.getenv("CHUNK_SIZE_TOKENS", "500"))
CHUNK_OVERLAP_TOKENS = int(os.getenv("CHUNK_OVERLAP_TOKENS", "60"))
MIN_CHUNK_SIZE_TOKENS = int(os.getenv("MIN_CHUNK_SIZE_TOKENS", "80"))
PARENT_CHUNK_SIZE_TOKENS = int(os.getenv("PARENT_CHUNK_SIZE_TOKENS", "1000"))
CHILD_CHUNK_SIZE_TOKENS = int(os.getenv("CHILD_CHUNK_SIZE_TOKENS", "250"))
CHILD_OVERLAP_TOKENS = int(os.getenv("CHILD_OVERLAP_TOKENS", "40"))
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
CHROMA_PATH = os.getenv("CHROMA_PATH", str(DATA_DIR / "chroma"))
CHROMA_COLLECTION = os.getenv("CHROMA_COLLECTION", "banking_knowledge")
SKIP_WORKSHEET_KEYWORDS = tuple(
    x.strip().lower()
    for x in os.getenv("SKIP_WORKSHEET_KEYWORDS", "deprecated,archive,do_not_use").split(",")
    if x.strip()
)
SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".xlsx", ".txt", ".md"}
