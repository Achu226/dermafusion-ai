"""
DermaFusion AI — Application Configuration

All settings are loaded from environment variables with sensible defaults.
Secrets must never be hardcoded; use a .env file for local development.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ── Paths ──────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = BASE_DIR / "models"
STORAGE_DIR = BASE_DIR / "storage"
DB_PATH = DATA_DIR / "dermafusion.db"

# Create required directories on import
for _d in [
    DATA_DIR,
    DATA_DIR / "raw",
    DATA_DIR / "processed",
    MODELS_DIR,
    STORAGE_DIR,
    STORAGE_DIR / "uploads",
    STORAGE_DIR / "reports",
]:
    _d.mkdir(parents=True, exist_ok=True)

# ── Database ───────────────────────────────────────────────────────────────
DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{DB_PATH}")
SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-secret-change-in-production")

# ── Uploads ────────────────────────────────────────────────────────────────
MAX_UPLOAD_SIZE_MB: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "10"))
ALLOWED_IMAGE_EXTENSIONS: set[str] = {".jpg", ".jpeg", ".png"}

# ── Demo mode ──────────────────────────────────────────────────────────────
DEMO_MODE: bool = os.getenv("DEMO_MODE", "true").lower() == "true"

# ── Image model ────────────────────────────────────────────────────────────
IMAGE_MODEL_NAME: str = os.getenv("IMAGE_MODEL_NAME", "efficientnet_b0")
IMAGE_SIZE: tuple[int, int] = (224, 224)
NUM_CLASSES: int = int(os.getenv("NUM_CLASSES", "23"))

# Disease classes — sourced from HAM10000 / ISIC / DermNet label sets.
# Update this list if you train on a different dataset.
DISEASE_CLASSES: list[str] = [
    "Acne",
    "Atopic Dermatitis",
    "Basal Cell Carcinoma",
    "Benign Keratosis",
    "Contact Dermatitis",
    "Dermatofibroma",
    "Eczema",
    "Fungal Infection",
    "Herpes",
    "Impetigo",
    "Lichen Planus",
    "Melanocytic Nevus",
    "Melanoma",
    "Molluscum Contagiosum",
    "Psoriasis",
    "Ringworm",
    "Rosacea",
    "Scabies",
    "Seborrheic Keratosis",
    "Squamous Cell Carcinoma",
    "Urticaria",
    "Vitiligo",
    "Warts",
]

# ── LLM provider ──────────────────────────────────────────────────────────
LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "none")  # none | openai | anthropic | local
LLM_API_KEY: str = os.getenv("LLM_API_KEY", "")
LLM_MODEL: str = os.getenv("LLM_MODEL", "")

# ── Speech ─────────────────────────────────────────────────────────────────
WHISPER_MODEL: str = os.getenv("WHISPER_MODEL", "base")
TTS_ENGINE: str = os.getenv("TTS_ENGINE", "gtts")  # gtts | pyttsx3

# ── Application metadata ──────────────────────────────────────────────────
APP_TITLE: str = "DermaFusion AI"
APP_SUBTITLE: str = "Explainable Multimodal Dermatology Decision Support"
APP_TAGLINE: str = (
    "Skin Image Intelligence | Clinical NLP | Tamil Voice Assistance | Treatment Response Tracking"
)
VERSION: str = "1.0.0-prototype"
