from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging

from config import config
from api.routes import router

# ─── Logging ──────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


# ─── App ──────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="GrowthOS API",
    description="Autonomous AI Marketing Platform",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS — allow Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routes
app.include_router(router, prefix="/api/v1")


# ─── Events ───────────────────────────────────────────────────────────────────

@app.on_event("startup")
async def startup_event():
    logger.info("GrowthOS API starting up...")
    logger.info(f"Groq model: {config.GROQ_MODEL}")
    logger.info(f"CORS origins: {config.CORS_ORIGINS}")
    if not config.GROQ_API_KEY:
        logger.warning("⚠️  GROQ_API_KEY not set!")

@app.on_event("shutdown")
async def shutdown_event():
    logger.info("GrowthOS API shutting down...")


# ─── Root ─────────────────────────────────────────────────────────────────────

@app.get("/")
async def root():
    return {
        "service": "GrowthOS API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/v1/health",
    }


# ─── Run ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,  # Auto-reload on code changes
        log_level="info",
    )