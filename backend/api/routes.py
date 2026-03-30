from fastapi import APIRouter, HTTPException, BackgroundTasks
from models.schemas import (
    CreateCampaignRequest, CreateCampaignResponse,
    CampaignStatusResponse, CampaignStatus
)
from graph.campaign_graph import (
    create_campaign, approve_campaign,
    get_campaign, campaign_store
)
import uuid
import logging
import threading

router = APIRouter()
logger = logging.getLogger(__name__)


# ─── Background Campaign Runner ───────────────────────────────────────────────

def run_campaign_background(campaign_id: str, brand_context: dict):
    """Run the campaign graph in a background thread"""
    try:
        logger.info(f"Starting campaign {campaign_id} in background")
        create_campaign(campaign_id, brand_context)
        logger.info(f"Campaign {campaign_id} reached approval gate")
    except Exception as e:
        logger.error(f"Campaign {campaign_id} failed: {e}")
        # Update store with error
        if campaign_id in campaign_store:
            campaign_store[campaign_id]["status"] = CampaignStatus.FAILED
            campaign_store[campaign_id]["error"] = str(e)


# ─── Routes ───────────────────────────────────────────────────────────────────

@router.post("/campaigns", response_model=CreateCampaignResponse)
async def create_new_campaign(
    request: CreateCampaignRequest,
    background_tasks: BackgroundTasks,
):
    """
    Create a new campaign. Triggers the agent graph in the background.
    Returns immediately with a campaign_id to poll.
    """
    campaign_id = str(uuid.uuid4())

    # Initialize in store immediately so polling works
    campaign_store[campaign_id] = {
        "campaign_id": campaign_id,
        "status": CampaignStatus.PLANNING,
        "brand_context": request.brand_context.model_dump(),
        "strategy": None,
        "content": None,
        "analytics": None,
        "optimization": None,
        "error": None,
        "current_agent": "strategy_agent",
        "loop_count": 0,
        "approved": False,
    }

    # Run agents in background thread (non-blocking)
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
    Poll this endpoint to get live campaign status.
    Frontend polls every 3 seconds to update the dashboard.
    """
    state = get_campaign(campaign_id)
    if not state:
        raise HTTPException(status_code=404, detail=f"Campaign {campaign_id} not found")

    return CampaignStatusResponse(
        campaign_id=state["campaign_id"],
        status=state["status"],
        current_agent=state.get("current_agent"),
        strategy=state.get("strategy"),
        content=state.get("content"),
        analytics=state.get("analytics"),
        optimization=state.get("optimization"),
        error=state.get("error"),
        loop_count=state.get("loop_count", 0),
    )


@router.post("/campaigns/{campaign_id}/approve")
async def approve_campaign_endpoint(campaign_id: str, background_tasks: BackgroundTasks):
    """
    Human-in-the-loop approval gate.
    Call this after the user reviews and approves the campaign content.
    Resumes the graph: Execution → Analytics → Optimization.
    """
    state = get_campaign(campaign_id)
    if not state:
        raise HTTPException(status_code=404, detail=f"Campaign {campaign_id} not found")

    if state["status"] != CampaignStatus.AWAITING_APPROVAL:
        raise HTTPException(
            status_code=400,
            detail=f"Campaign is not awaiting approval. Current status: {state['status']}"
        )

    # Update approved flag
    campaign_store[campaign_id]["approved"] = True
    campaign_store[campaign_id]["status"] = CampaignStatus.EXECUTING

    # Resume graph in background
    def resume():
        try:
            approve_campaign(campaign_id)
        except Exception as e:
            logger.error(f"Resume failed for {campaign_id}: {e}")
            campaign_store[campaign_id]["status"] = CampaignStatus.FAILED
            campaign_store[campaign_id]["error"] = str(e)

    thread = threading.Thread(target=resume, daemon=True)
    thread.start()

    return {"message": "Campaign approved. Execution started.", "campaign_id": campaign_id}


@router.get("/campaigns")
async def list_campaigns():
    """List all campaigns (Phase 1: in-memory)"""
    return {
        "campaigns": [
            {
                "campaign_id": cid,
                "status": state["status"],
                "current_agent": state.get("current_agent"),
                "loop_count": state.get("loop_count", 0),
            }
            for cid, state in campaign_store.items()
        ]
    }


@router.delete("/campaigns/{campaign_id}")
async def delete_campaign(campaign_id: str):
    """Delete a campaign from store"""
    if campaign_id not in campaign_store:
        raise HTTPException(status_code=404, detail="Campaign not found")
    del campaign_store[campaign_id]
    return {"message": "Campaign deleted"}


@router.get("/health")
async def health_check():
    return {"status": "ok", "service": "GrowthOS API", "version": "1.0.0"}