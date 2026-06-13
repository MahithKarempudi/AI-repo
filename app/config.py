import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file if it exists
load_dotenv()

# Base directories
BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_CHROMA_DIR = os.path.join(BASE_DIR, "data", "chroma")

# Configuration settings
CHROMA_DB_DIR = os.getenv("CHROMA_DB_DIR", DEFAULT_CHROMA_DIR)
EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL_NAME", "all-MiniLM-L6-v2")

# API Keys
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
HUGGINGFACEHUB_API_TOKEN = os.getenv("HUGGINGFACEHUB_API_TOKEN", "")

# Server configuration
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8000"))

def get_system_status():
    """Returns the initialization status of various integrations."""
    return {
        "chroma_dir": CHROMA_DB_DIR,
        "embedding_model": EMBEDDING_MODEL_NAME,
        "gemini_configured": bool(GEMINI_API_KEY),
        "huggingface_configured": bool(HUGGINGFACEHUB_API_TOKEN),
    }
