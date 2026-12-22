import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
ARTIFACT_DIR = DATA_DIR / "artifacts"
SAMPLE_DIR = DATA_DIR / "samples"
MODEL_DIR = DATA_DIR / "models"

for d in (DATA_DIR, UPLOAD_DIR, ARTIFACT_DIR, SAMPLE_DIR, MODEL_DIR):
    d.mkdir(parents=True, exist_ok=True)

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    f"sqlite:///{DATA_DIR / 'truthlens.db'}",
)
JWT_SECRET = os.getenv("JWT_SECRET", "truthlens-ai-dev-secret-change-in-production-batch17")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", str(60 * 24)))

# Optional external keys (system works fully offline without them)
VIRUSTOTAL_API_KEY = os.getenv("VIRUSTOTAL_API_KEY", "")
SAFE_BROWSING_API_KEY = os.getenv("SAFE_BROWSING_API_KEY", "")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "30"))
