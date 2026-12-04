"""Central configuration for Groww More. Every tunable value lives here."""
from pathlib import Path
import os

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

# Paths
CORPUS_FILE = ROOT / "config" / "corpus.yaml"
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
PAGES_FILE = PROCESSED_DIR / "pages.jsonl"
CHUNKS_FILE = PROCESSED_DIR / "chunks.jsonl"
CHROMA_DIR = ROOT / "data" / "chroma"
MODEL_CACHE = ROOT / "models"  # bundled FastEmbed weights (no download at cold start)
# Serverless hosts (Vercel) have a read-only filesystem except /tmp: Chroma's SQLite needs a writable copy.
READ_ONLY_FS = bool(os.getenv("VERCEL"))
os.environ.setdefault("HF_HUB_OFFLINE", "1")          # model weights are bundled in models/
os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")  # Chroma telemetry off
FACTS_FILE = ROOT / "data" / "facts.json"
STATEMENTS_FILE = ROOT / "data" / "statements.json"
LOG_DIR = ROOT / "logs"

# Models
EMBED_MODEL = "BAAI/bge-small-en-v1.5"
LLM_MODEL = "openai/gpt-oss-20b"  # llama-3.1-8b-instant is not available to this Groq account
LLM_BACKUP_MODEL = "openai/gpt-oss-120b"  # used when the main model is rate-limited (separate free-tier limit)
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")  # set via .env locally or Vercel env vars

# Chunking
CHUNK_WORDS = 400
CHUNK_OVERLAP = 50

# Retrieval
COLLECTION = "mf_chunks"
TOP_K = 4
CANDIDATES = 10
MIN_SIMILARITY = 0.60  # Phase 4: off-topic questions scored 0.46-0.57, real questions 0.66-0.89

# Answers
MAX_SENTENCES = 3
LLM_TEMPERATURE = 0
LLM_MAX_TOKENS = 400  # answers use ~60-110 tokens incl. low-effort reasoning; kept small so it counts little against the free per-minute limit

# Scope: "all" = SBI, ICICI, HDFC; "hdfc_only" = single-AMC submission mode
AMC_MODE = os.getenv("AMC_MODE", "all")
AMCS = {"all": ["SBI", "ICICI", "HDFC"], "hdfc_only": ["HDFC"]}[AMC_MODE]
