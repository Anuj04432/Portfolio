import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CHATBOT_DIR = Path(__file__).resolve().parents[1]

ENV_FILE = PROJECT_ROOT / ".env"
PORTFOLIO_FILE = PROJECT_ROOT / "portfolio.txt"
VECTOR_DIR = PROJECT_ROOT / "vectors"

load_dotenv(ENV_FILE)

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")


def get_openrouter_api_key() -> str:
    """Return the OpenRouter API key or raise if it is not configured."""
    if not OPENROUTER_API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")
    return OPENROUTER_API_KEY


COLLECTION_NAME = "portfolio"
EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_DEVICE = "cpu"
NORMALIZE_EMBEDDINGS = True

CHUNK_SIZE = 1200
CHUNK_OVERLAP = 100
RETRIEVER_K = 5

LLM_MODEL = os.getenv("OPENROUTER_MODEL") or "openrouter/free"
LLM_TEMPERATURE = 0.3

CORS_ORIGINS = [
    "http://localhost:5500",
    "http://127.0.0.1:5500",
    "https://anujwagmore.netlify.app",
]
