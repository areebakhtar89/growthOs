"""
main.py
───────
FastAPI application entry point.

New in Phase 2:
  - Static file serving: FastAPI now serves /static/ folder
    This means generated images at static/images/*.png are accessible at
    http://localhost:8000/static/images/{filename}.png
    The frontend uses these URLs to display generated images.

  - Upload router mounted at /api/v1
    Adds POST /api/v1/upload/image and POST /api/v1/upload/video endpoints

  - HF_TOKEN validation warning on startup
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles   # NEW — serves our generated images
from pathlib import Path
import logging

from config import config
from api.routes import router
from api.upload import upload_router          # NEW — file upload endpoints

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# ─── App ──────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="GrowthOS API",
    description="Autonomous AI Marketing Platform — Phase 2",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ─── CORS ─────────────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Static Files ─────────────────────────────────────────────────────────────
# Mount the static/ directory so generated images are publicly accessible.
# When Creative Agent saves an image to backend/static/images/abc.png,
# it becomes available at: http://localhost:8000/static/images/abc.png
# The frontend uses this URL directly in <img src="..."> tags.

static_dir = Path(__file__).parent / "static"
static_dir.mkdir(exist_ok=True)
(static_dir / "images").mkdir(exist_ok=True)
(static_dir / "uploads").mkdir(exist_ok=True)

app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

# ─── Routes ───────────────────────────────────────────────────────────────────

app.include_router(router,      prefix="/api/v1")
app.include_router(upload_router, prefix="/api/v1")   # NEW

# ─── Events ───────────────────────────────────────────────────────────────────

@app.on_event("startup")
async def startup():
    logger.info("GrowthOS API v2.0 starting...")
    logger.info(f"Groq model:  {config.GROQ_MODEL}")
    logger.info(f"CORS origins: {config.CORS_ORIGINS}")

    if not config.GROQ_API_KEY:
        logger.warning("⚠️  GROQ_API_KEY not set — LLM agents will fail")
    if not config.HF_TOKEN:
        logger.warning("⚠️  HF_TOKEN not set — image generation will fail")
    else:
        logger.info("✓ HF_TOKEN present — SDXL image generation enabled")


@app.get("/")
async def root():
    return {
        "service": "GrowthOS API",
        "version": "2.0.0",
        "docs":    "/docs",
        "health":  "/api/v1/health",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )