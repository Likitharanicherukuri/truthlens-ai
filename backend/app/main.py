from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from .config import ARTIFACT_DIR, BASE_DIR, SAMPLE_DIR
from .database import SessionLocal, init_db
from .engines.sample_generator import generate_all_samples
from .routers import analyze, auth, history, moderation, rag
from .seed_data import seed_database


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    generate_all_samples()
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="TRUTHLENS AI API",
    description="Intelligent Multimodal Fraud and Misinformation Detection System (Vignan's Institute Batch 17)",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(analyze.router)
app.include_router(history.router)
app.include_router(moderation.router)
app.include_router(rag.router)


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "service": "TRUTHLENS AI",
        "version": "1.0.0",
        "mode": "production_single_service",
    }


@app.get("/api/artifacts/{filename}")
def serve_artifact(filename: str):
    safe = Path(filename).name
    path = ARTIFACT_DIR / safe
    if not path.exists() or not path.is_file():
        raise HTTPException(status_code=404, detail="Artifact not found.")
    return FileResponse(path)


@app.get("/api/samples")
def list_samples():
    samples = generate_all_samples()
    return [
        {"key": k, "filename": v.name, "download_url": f"/api/samples/{v.name}"}
        for k, v in samples.items()
    ]


@app.get("/api/samples/{filename}")
def download_sample(filename: str):
    safe = Path(filename).name
    path = SAMPLE_DIR / safe
    if not path.exists() or not path.is_file():
        raise HTTPException(status_code=404, detail="Sample file not found.")
    return FileResponse(path, filename=safe)


# Single-service SPA static hosting for production (Cloud Run / Render / Railway / Mobile PWA)
STATIC_CANDIDATES = [
    BASE_DIR / "static",
    BASE_DIR.parent / "frontend" / "dist",
]
STATIC_DIR = next((p for p in STATIC_CANDIDATES if p.exists() and (p / "index.html").exists()), None)

if STATIC_DIR is not None:
    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="API endpoint not found.")
        candidate = (STATIC_DIR / full_path).resolve()
        if full_path and candidate.is_file() and str(candidate).startswith(str(STATIC_DIR.resolve())):
            return FileResponse(candidate)
        return FileResponse(STATIC_DIR / "index.html")
