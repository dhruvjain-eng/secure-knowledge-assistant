import os
from pathlib import Path

DATA_DIR = Path(os.getenv("DATA_DIR", "data/docs"))
KEYS_FILE = Path(os.getenv("KEYS_FILE", "data/keys.json"))
INDEX_DIR = Path(os.getenv("INDEX_DIR", "data/index"))
LOG_FILE = Path(os.getenv("LOG_FILE", "logs/audit.jsonl"))

EMBED_MODEL = os.getenv("EMBED_MODEL", "BAAI/bge-small-en-v1.5")
RERANK_MODEL = os.getenv("RERANK_MODEL", "Xenova/ms-marco-MiniLM-L-6-v2")
LLM_MODEL = os.getenv("LLM_MODEL", "gemini-2.5-flash")

# "subsection" = ### chunks (~100 words), "section" = whole ## chapters (~450 words)
CHUNK_MODE = os.getenv("CHUNK_MODE", "subsection")

TOP_K_RETRIEVE = int(os.getenv("TOP_K_RETRIEVE", "20"))   # dense candidates
TOP_K_FINAL = int(os.getenv("TOP_K_FINAL", "5"))          # after rerank
# Cross-encoder logits: relevant ~ >0, irrelevant ~ < -5. Permissive floor; the LLM grader decides.
MIN_RERANK_SCORE = float(os.getenv("MIN_RERANK_SCORE", "-8.0"))
