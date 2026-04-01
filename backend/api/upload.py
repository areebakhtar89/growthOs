"""
upload.py
─────────
Handles file uploads from the onboarding form.

When Sarah uploads her product photo during onboarding, it comes here.
We save it to backend/static/uploads/ and return the file path.
That path gets stored in BrandContext.uploaded_image_path and travels
through the entire LangGraph pipeline so every agent knows about it.

Why save locally in Phase 1?
  Simplest possible approach — no external dependencies.
  In Phase 2 we swap this for Cloudflare R2:
  - Upload goes to R2 bucket
  - We store the R2 URL instead of a local path
  - Works across multiple server instances

Supported file types:
  Images: jpg, jpeg, png, webp
  Videos: mp4, mov, avi (for Phase 3 video features)

Size limits:
  Images: 10MB max
  Videos: 100MB max (Phase 3)
"""

import uuid
import logging
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)

upload_router = APIRouter()

# ─── Storage directories ──────────────────────────────────────────────────────
# These folders live inside backend/static/
# FastAPI serves everything in static/ as public files
UPLOAD_DIR = Path(__file__).parent.parent / "static" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# ─── Allowed file types ───────────────────────────────────────────────────────
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}
ALLOWED_VIDEO_TYPES = {"video/mp4", "video/quicktime", "video/avi"}
MAX_IMAGE_SIZE = 10 * 1024 * 1024   # 10MB in bytes
MAX_VIDEO_SIZE = 100 * 1024 * 1024  # 100MB in bytes


@upload_router.post("/upload/image")
async def upload_image(file: UploadFile = File(...)):
    """
    Accepts a product image upload from the onboarding form.

    What happens:
    1. Validate file type (must be image)
    2. Validate file size (max 10MB)
    3. Save to static/uploads/ with a UUID filename
    4. Return the URL path so the frontend can preview it
       and the path so the backend can pass it to agents

    The frontend sends this as a multipart/form-data request:
    FormData: { file: <File object> }

    Returns:
    {
        "file_url": "/static/uploads/abc123.jpg",   ← for frontend preview
        "file_path": "static/uploads/abc123.jpg",   ← stored in BrandContext
        "filename": "abc123.jpg",
        "original_name": "my_product.jpg",
        "size_bytes": 204800
    }
    """
    # ── Validate content type ──────────────────────────────────────────────
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type: {file.content_type}. Allowed: jpg, png, webp"
        )

    # ── Read file into memory ─────────────────────────────────────────────
    # We read the whole file to check size before saving
    contents = await file.read()

    # ── Validate size ──────────────────────────────────────────────────────
    if len(contents) > MAX_IMAGE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"File too large: {len(contents) / 1024 / 1024:.1f}MB. Max 10MB."
        )

    # ── Generate unique filename ───────────────────────────────────────────
    # We don't use the original filename to avoid:
    # - Name collisions between users
    # - Security issues with special characters in filenames
    ext = file.filename.rsplit(".", 1)[-1].lower()   # "jpg", "png", etc.
    unique_filename = f"{uuid.uuid4()}.{ext}"
    save_path = UPLOAD_DIR / unique_filename

    # ── Save to disk ───────────────────────────────────────────────────────
    with open(save_path, "wb") as f:
        f.write(contents)

    logger.info(f"Saved uploaded image: {unique_filename} ({len(contents)} bytes)")

    return {
        "file_url":      f"/static/uploads/{unique_filename}",
        "file_path":     f"static/uploads/{unique_filename}",
        "filename":      unique_filename,
        "original_name": file.filename,
        "size_bytes":    len(contents),
    }


@upload_router.post("/upload/video")
async def upload_video(file: UploadFile = File(...)):
    """
    Accepts a product video upload from the onboarding form.
    Same flow as image upload but with video MIME types and larger size limit.
    Phase 3 will use this for video-to-video generation with Runway ML.
    """
    if file.content_type not in ALLOWED_VIDEO_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type: {file.content_type}. Allowed: mp4, mov, avi"
        )

    contents = await file.read()

    if len(contents) > MAX_VIDEO_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"File too large: {len(contents) / 1024 / 1024:.1f}MB. Max 100MB."
        )

    ext = file.filename.rsplit(".", 1)[-1].lower()
    unique_filename = f"{uuid.uuid4()}.{ext}"
    save_path = UPLOAD_DIR / unique_filename

    with open(save_path, "wb") as f:
        f.write(contents)

    logger.info(f"Saved uploaded video: {unique_filename} ({len(contents)} bytes)")

    return {
        "file_url":      f"/static/uploads/{unique_filename}",
        "file_path":     f"static/uploads/{unique_filename}",
        "filename":      unique_filename,
        "original_name": file.filename,
        "size_bytes":    len(contents),
    }