"""Settings, read once from the environment (.env is optional)."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

PG_DSN = os.getenv("PG_DSN", "postgresql://repair:repair@127.0.0.1:5433/repair")
MONGO_URL = os.getenv("MONGO_URL", "mongodb://127.0.0.1:27018")
MONGO_DB = os.getenv("MONGO_DB", "repair")
LLM_MODEL = os.getenv("LLM_MODEL", "llama3")
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")


def strict() -> bool:
    """STRICT_LLM=1 turns model errors into failures. Only scripts/langsmith_traces.py uses it."""
    return os.getenv("STRICT_LLM") == "1"


MAX_DIALS = 2        # unanswered dials before a person takes over
MAX_WRONG_KEYS = 3   # wrong keys on one call before a person takes over
MAX_ASKS = 2         # times we ask for the same detail
