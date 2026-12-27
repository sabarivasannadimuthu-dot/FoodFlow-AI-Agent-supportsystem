"""Central settings. Secrets come only from .env and are never printed."""
import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

SEED_DIR = ROOT / "data" / "seed"
DB_PATH = Path(os.getenv("FOODFLOW_DB", ROOT / "data" / "foodflow.db"))
POLICY_DIR = ROOT / "data" / "policies"
INDEX_DIR = ROOT / "data" / "index"
CHAT_MODEL = "gpt-4.1-mini"
EMBED_MODEL = "text-embedding-3-small"


def has_openai() -> bool:
    key = os.getenv("OPENAI_API_KEY", "")
    return key.startswith("sk-") and "your" not in key


# Tracing without a real key only produces errors, so switch it off.
if not os.getenv("LANGSMITH_API_KEY", "").startswith("lsv2"):
    os.environ["LANGSMITH_TRACING"] = "false"
os.environ.setdefault("LANGSMITH_PROJECT", "FoodFlow-AI-Capstone")
os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
os.environ.setdefault("AGNO_TELEMETRY", "false")
