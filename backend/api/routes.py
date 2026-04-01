"""
routes.py
─────────
All FastAPI route handlers. Each function is one API endpoint.

New in Phase 2:
  POST /campaigns/{id}/creative-intent
    → Called by Approval Studio when user chooses what to do with their image
    → Triggers regeneration with the chosen intent

  GET  /campaigns/{id}/creative
    → Returns current creative assets (generated images, status, progress)
    → Frontend polls this during image generation
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from models.schemas import (
    CreateCampaignRequest, CreateCampaignResponse,
    CampaignStatusResponse, CampaignStatus,
    CreativeIntentRequest, CreativeGenerationResponse,
)
from graph.campaign_graph import (
    create_campaign, approve_campaign,
    get_campaign, campaign_store,
    update_creative_intent,
)
import uuid
import logging
import threading

router = APIRouter()
logger = logging.getLogger(__name__)


# ─── Background runner ────────────────────────────────────────────────────────

def run_campaign_background(campaign_id: str, brand_context: dict):
    """
    Runs the LangGraph pipeline in a daemon thread.
    Daemon thread = automatically killed when main process exits.
    This is why the POST /campaigns endpoint returns in ~50ms
    instead of waiting 60+ seconds for all agents to finish.
    """
    try:
        logger.info(f"Background thread started for campaign {campaign_id}")
        create_campaign(campaign_id, brand_context)
        logger.info(f"Campaign {campaign_id} reached approval gate")
    except Exception as e:
        logger.error(f"Campaign {campaign_id} background thread failed: {e}")
        if campaign_id in campaign_store:
            campaign_store[campaign_id]["status"] = CampaignStatus.FAILED
            campaign_store[campaign_id]["error"]  = str(e)


def run_approval_background(campaign_id: str):
    """Resumes the graph after user approval, in a background thread."""
    try:
        approve_campaign(campaign_id)
    except Exception as e:
        logger.error(f"Approval resume failed for {campaign_id}: {e}")
        if campaign_id in campaign_store:
            campaign_store[campaign_id]["status"] = CampaignStatus.FAILED
            campaign_store[campaign_id]["error"]  = str(e)


def run_creative_intent_background(
    campaign_id: str,
    intent: str,
    edit_instruction: str,
    selected_image_url: str,
):
    """Re-runs creative generation after user chooses their intent."""
    try:
        update_creative_intent(
            campaign_id        = campaign_id,
            intent             = intent,
            edit_instruction   = edit_instruction,
            selected_image_url = selected_image_url,
        )
    except Exception as e:
        logger.error(f"Creative intent update failed for {campaign_id}: {e}")
        if campaign_id in campaign_store:
            state = campaign_store[campaign_id]
            if state.get("creative"):
                state["creative"]["generation_status"] = "failed"
                state["creative"]["generation_error"]  = str(e)


# ─── Routes ───────────────────────────────────────────────────────────────────

@router.post("/campaigns", response_model=CreateCampaignResponse)
async def create_new_campaign(
    request: CreateCampaignRequest,
    background_tasks: BackgroundTasks,
):
    """
    Creates a new campaign and starts the agent pipeline.

    Flow:
    1. Generate a unique campaign_id
    2. Initialize campaign_store with PLANNING status
    3. Start background thread (Strategy → Content → Creative → pause)
    4. Return immediately with campaign_id

    The frontend uses campaign_id to poll GET /campaigns/{id}
    """
    campaign_id = str(uuid.uuid4())

    # Pre-populate store so polling works immediately
    campaign_store[campaign_id] = {
        "campaign_id":     campaign_id,
        "status":          CampaignStatus.PLANNING,
        "brand_context":   request.brand_context.model_dump(),
        "strategy":        None,
        "content":         None,
        "creative":        None,
        "analytics":       None,
        "optimization":    None,
        "error":           None,
        "current_agent":   "strategy_agent",
        "loop_count":      0,
        "approved":        False,
        "creative_intent": None,
        "edit_instruction": None,
    }

    # Start the pipeline in a background thread
    thread = threading.Thread(
        target=run_campaign_background,
        args=(campaign_id, request.brand_context.model_dump()),
        daemon=True,
    )
    thread.start()

    return CreateCampaignResponse(
        campaign_id=campaign_id,
        status=CampaignStatus.PLANNING,
        message="Campaign started. Poll /campaigns/{id} for status.",
    )


@router.get("/campaigns/{campaign_id}", response_model=CampaignStatusResponse)
async def get_campaign_status(campaign_id: str):
    """
    Returns current campaign state. Frontend polls this every 3 seconds.

    The response includes everything:
    - status (which node is currently running)
    - strategy (if Strategy Agent has completed)
    - content (if Content Agent has completed)
    - creative (if Creative Agent has completed) ← NEW
    - analytics (if Analytics Agent has completed)
    - optimization (if Optimization Agent has completed)
    """
    state = get_campaign(campaign_id)
    if not state:
        raise HTTPException(status_code=404, detail=f"Campaign {campaign_id} not found")

    # Parse nested dicts back into Pydantic models for response validation
    from models.schemas import (
        CampaignStrategy, CampaignContent, CreativeAssets,
        CampaignAnalytics, OptimizationRecommendation
    )

    return CampaignStatusResponse(
        campaign_id   = state["campaign_id"],
        status        = state["status"],
        current_agent = state.get("current_agent"),
        strategy      = CampaignStrategy(**state["strategy"])      if state.get("strategy")      else None,
        content       = CampaignContent(**state["content"])        if state.get("content")       else None,
        creative      = CreativeAssets(**state["creative"])        if state.get("creative")      else None,
        analytics     = CampaignAnalytics(**state["analytics"])    if state.get("analytics")     else None,
        optimization  = OptimizationRecommendation(**state["optimization"]) if state.get("optimization") else None,
        error         = state.get("error"),
        loop_count    = state.get("loop_count", 0),
    )


@router.post("/campaigns/{campaign_id}/approve")
async def approve_campaign_endpoint(campaign_id: str):
    """
    Human-in-the-loop approval gate.
    Resumes the graph: Execution → Analytics → Optimization.

    Called when user clicks "Approve & Launch" in the Approval Studio.
    """
    state = get_campaign(campaign_id)
    if not state:
        raise HTTPException(status_code=404, detail=f"Campaign {campaign_id} not found")

    if state["status"] != CampaignStatus.AWAITING_APPROVAL:
        raise HTTPException(
            status_code=400,
            detail=f"Campaign not awaiting approval. Status: {state['status']}"
        )

    # Set approved flag
    campaign_store[campaign_id]["approved"] = True
    campaign_store[campaign_id]["status"]   = CampaignStatus.EXECUTING

    # Resume graph in background
    thread = threading.Thread(
        target=run_approval_background,
        args=(campaign_id,),
        daemon=True,
    )
    thread.start()

    return {"message": "Campaign approved. Execution started.", "campaign_id": campaign_id}


@router.post("/campaigns/{campaign_id}/creative-intent")
async def set_creative_intent(campaign_id: str, request: CreativeIntentRequest):
    """
    NEW in Phase 2.

    Called by the Approval Studio when the user makes a creative decision:
    - "Use my uploaded photo as-is"
    - "Generate a new image using my photo as base"
    - "Edit something specific in my photo"
    - "Generate from scratch"

    This triggers a background re-run of the Creative Agent with the
    chosen intent. The frontend polls GET /campaigns/{id}/creative
    to see progress.

    Request body:
    {
        "intent": "use_as_base",
        "edit_instruction": "make the background white and clean",
        "selected_image_url": "/static/images/abc123.png"
    }
    """
    state = get_campaign(campaign_id)
    if not state:
        raise HTTPException(status_code=404, detail=f"Campaign {campaign_id} not found")

    # Mark creative as generating so frontend shows progress
    if state.get("creative"):
        campaign_store[campaign_id]["creative"]["generation_status"]   = "generating"
        campaign_store[campaign_id]["creative"]["generation_progress"] = 0

    # Run in background (SDXL takes 15-30 seconds)
    thread = threading.Thread(
        target=run_creative_intent_background,
        args=(
            campaign_id,
            request.intent.value,
            request.edit_instruction,
            request.selected_image_url,
        ),
        daemon=True,
    )
    thread.start()

    return {
        "message":    "Creative generation started",
        "campaign_id": campaign_id,
        "intent":     request.intent.value,
    }


@router.get("/campaigns/{campaign_id}/creative", response_model=CreativeGenerationResponse)
async def get_creative_status(campaign_id: str):
    """
    NEW in Phase 2.

    Returns ONLY the creative assets portion of the campaign state.
    Frontend polls this specifically during image generation to show
    the progress bar without re-fetching the entire campaign state.

    Response:
    {
        "campaign_id": "...",
        "status": "generating",     ← "pending" | "generating" | "complete" | "failed"
        "progress": 66,             ← 0-100
        "images": [...],            ← GeneratedImage objects
        "final_image": "/static/images/abc.png",
        "error": null
    }
    """
    state = get_campaign(campaign_id)
    if not state:
        raise HTTPException(status_code=404, detail=f"Campaign {campaign_id} not found")

    creative = state.get("creative") or {}

    from models.schemas import GeneratedImage
    images = [GeneratedImage(**img) for img in creative.get("generated_images", [])]

    return CreativeGenerationResponse(
        campaign_id = campaign_id,
        status      = creative.get("generation_status", "pending"),
        progress    = creative.get("generation_progress", 0),
        images      = images,
        final_image = creative.get("final_image_url"),
        error       = creative.get("generation_error"),
    )


@router.get("/campaigns")
async def list_campaigns():
    return {
        "campaigns": [
            {
                "campaign_id":  cid,
                "status":       state["status"],
                "current_agent": state.get("current_agent"),
                "loop_count":   state.get("loop_count", 0),
            }
            for cid, state in campaign_store.items()
        ]
    }


@router.get("/health")
async def health_check():
    return {"status": "ok", "service": "GrowthOS API", "version": "2.0.0"}