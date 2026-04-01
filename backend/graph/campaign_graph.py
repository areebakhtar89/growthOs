"""
campaign_graph.py
─────────────────
The LangGraph orchestrator — the brain of GrowthOS.

This file does one thing: defines the multi-agent pipeline as a directed graph.
Each node is a function that takes the current state, does work, and returns
an updated state. LangGraph routes between nodes based on conditional logic.

The full pipeline:

  [START]
     │
     ▼
  strategy_node         ← Strategy Agent (Groq/Llama)
     │
     ▼
  content_node          ← Content Agent (Groq/Llama)
     │
     ▼
  creative_node         ← Creative Agent (SDXL via HuggingFace) ← NEW
     │
     ▼
  approval_check_node   ← Pauses here. Waits for human approval.
     │
  (user clicks Approve)
     │
     ▼
  execution_node        ← Execution Agent (simulated in Phase 1)
     │
     ▼
  analytics_node        ← Analytics Agent (simulated in Phase 1)
     │
     ▼
  optimization_node     ← Optimization Agent (Groq/Llama)
     │
     ▼
  [END]

Key LangGraph concepts used here:

  StateGraph:
    A graph where every node reads from and writes to a shared state dict.
    The state (GraphState TypedDict) is passed through every node.
    Each node returns a PARTIAL update — only the keys it changed.
    LangGraph merges the update into the full state automatically.

  Conditional edges:
    After each node, a routing function (e.g. route_after_strategy) decides
    which node to visit next. This is how we handle errors (route to END)
    and the approval gate (pause until approved=True).

  compile():
    Converts the graph definition into an executable runnable.
    After compile(), you call graph.invoke(initial_state) to run it.

  Human-in-the-loop:
    The approval gate works by checking state["approved"].
    When it's False, the graph routes to END and stops.
    The state is saved in campaign_store (in-memory dict).
    When the user approves via the API, we set approved=True
    and re-invoke the graph — it picks up from where it left off.
"""

from langgraph.graph import StateGraph, END
from typing import TypedDict, Optional, List
import logging
import threading

from models.schemas import (
    CampaignStatus, BrandContext, CampaignStrategy,
    CampaignContent, CreativeAssets, CreativeIntent
)
from agents.strategy_agent import strategy_agent
from agents.content_agent import content_agent
from agents.creative_agent import creative_agent

logger = logging.getLogger(__name__)


# ─── Graph State ──────────────────────────────────────────────────────────────
# LangGraph requires a TypedDict for state — not a Pydantic model.
# Every key here is accessible in every node function.
# We store dicts (not Pydantic objects) because TypedDict requires
# JSON-serializable types.

class GraphState(TypedDict):
    campaign_id:      str
    status:           str
    brand_context:    Optional[dict]    # BrandContext as dict
    strategy:         Optional[dict]    # CampaignStrategy as dict
    content:          Optional[dict]    # CampaignContent as dict
    creative:         Optional[dict]    # CreativeAssets as dict  ← NEW
    analytics:        Optional[dict]
    optimization:     Optional[dict]
    error:            Optional[str]
    current_agent:    Optional[str]
    loop_count:       int
    approved:         bool
    creative_intent:  Optional[str]     # CreativeIntent value   ← NEW
    edit_instruction: Optional[str]                              # ← NEW


# ─── Node: Strategy ───────────────────────────────────────────────────────────

def strategy_node(state: GraphState) -> GraphState:
    """
    Runs the Strategy Agent.

    Input:  state["brand_context"] — the BrandContext dict from onboarding
    Output: state["strategy"]      — the CampaignStrategy dict

    We reconstruct the Pydantic model from the dict (BrandContext(**state[...]))
    so the agent gets proper type validation and IDE support.
    After the agent runs, we call .model_dump() to convert back to a dict
    for storage in the graph state.
    """
    logger.info(f"[{state['campaign_id']}] ► Strategy Node")
    try:
        brand    = BrandContext(**state["brand_context"])
        strategy = strategy_agent.run(brand)

        return {
            **state,
            "strategy":      strategy.model_dump(),
            "status":        CampaignStatus.CREATING,
            "current_agent": "content_agent",
        }
    except Exception as e:
        logger.error(f"Strategy node failed: {e}")
        return {**state, "error": str(e), "status": CampaignStatus.FAILED}


# ─── Node: Content ────────────────────────────────────────────────────────────

def content_node(state: GraphState) -> GraphState:
    """
    Runs the Content Agent.

    Input:  state["brand_context"] + state["strategy"]
    Output: state["content"] — CampaignContent with email variants + social posts

    This node reads the strategy that the previous node produced.
    The content agent uses the strategy's content_angles to write
    one email variant per angle.
    """
    logger.info(f"[{state['campaign_id']}] ► Content Node")
    try:
        brand    = BrandContext(**state["brand_context"])
        strategy = CampaignStrategy(**state["strategy"])
        content  = content_agent.run(brand, strategy)

        return {
            **state,
            "content":       content.model_dump(),
            "status":        CampaignStatus.GENERATING_CREATIVE,
            "current_agent": "creative_agent",
        }
    except Exception as e:
        logger.error(f"Content node failed: {e}")
        return {**state, "error": str(e), "status": CampaignStatus.FAILED}


# ─── Node: Creative ───────────────────────────────────────────────────────────

def creative_node(state: GraphState) -> GraphState:
    """
    Runs the Creative Agent. NEW in Phase 2.

    Input:
      - state["brand_context"] — to know if user uploaded an image
      - state["strategy"]      — for campaign theme and content angles
      - state["content"]       — for email variant hooks (A, B, C)
      - state["creative_intent"] — set if user already chose (rare at this stage)

    Output: state["creative"] — CreativeAssets with generated image URLs

    What this node does:
    1. Check if user uploaded an image (brand_context.uploaded_image_path)
    2. If no upload → generate 3 images automatically (one per variant)
    3. If upload exists → store it in CreativeAssets, no auto-generation yet
       (The user will choose what to do with it in the Approval Studio)
    4. Set status to AWAITING_APPROVAL so the frontend shows the review screen

    Why do we generate images automatically when there's no upload?
    Because by the time the user sees the Approval Studio, we want images
    ready for them to review. Image generation takes 15-30 seconds, so
    doing it here (during the agent pipeline) means zero wait time for the
    user in the Approval Studio.

    Why NOT auto-generate when user uploaded their own image?
    Because we don't know yet what they want to do with it.
    We show their image in the Approval Studio and ask:
    "Use as-is? Generate new using this as base? Edit something specific?"
    We only generate AFTER they tell us their intent.
    """
    logger.info(f"[{state['campaign_id']}] ► Creative Node")
    try:
        brand    = BrandContext(**state["brand_context"])
        strategy = CampaignStrategy(**state["strategy"])
        content  = CampaignContent(**state["content"])

        # Determine intent
        # If the user pre-selected an intent (e.g. from a previous regeneration),
        # use that. Otherwise default to GENERATE_NEW.
        raw_intent = state.get("creative_intent") or CreativeIntent.GENERATE_NEW
        intent     = CreativeIntent(raw_intent)
        edit_instr = state.get("edit_instruction")

        # If user uploaded an image and hasn't chosen intent yet,
        # we skip auto-generation and let them decide in Approval Studio
        if brand.uploaded_image_path and intent == CreativeIntent.GENERATE_NEW:
            logger.info("User has uploaded image — skipping auto-generation, awaiting intent")
            creative = CreativeAssets(
                uploaded_image_path  = brand.uploaded_image_path,
                uploaded_video_path  = brand.uploaded_video_path,
                generation_status    = "awaiting_intent",
                generation_progress  = 0,
            )
        else:
            # No upload, or user has explicitly chosen an intent → generate
            creative = creative_agent.run(
                brand            = brand,
                strategy         = strategy,
                content          = content,
                intent           = intent,
                edit_instruction = edit_instr,
            )

        return {
            **state,
            "creative":      creative.model_dump(),
            "status":        CampaignStatus.AWAITING_APPROVAL,
            "current_agent": "awaiting_approval",
        }
    except Exception as e:
        logger.error(f"Creative node failed: {e}")
        # Don't fail the campaign if image generation fails
        # Just move to approval without images
        logger.warning("Continuing to approval without creative assets")
        return {
            **state,
            "creative":      CreativeAssets(generation_status="failed", generation_error=str(e)).model_dump(),
            "status":        CampaignStatus.AWAITING_APPROVAL,
            "current_agent": "awaiting_approval",
        }


# ─── Node: Approval Check ─────────────────────────────────────────────────────

def approval_check_node(state: GraphState) -> GraphState:
    """
    The human-in-the-loop gate.

    This node doesn't call any AI — it just checks if state["approved"] is True.
    If yes → move to execution.
    If no  → stop the graph (route to END).

    The state is saved in campaign_store while we wait.
    The user calls POST /campaigns/{id}/approve which sets approved=True
    and re-invokes the graph. When the graph re-runs, this node sees
    approved=True and routes to execution.
    """
    if state.get("approved"):
        return {
            **state,
            "status":        CampaignStatus.EXECUTING,
            "current_agent": "execution_agent",
        }
    return {**state, "status": CampaignStatus.AWAITING_APPROVAL}


# ─── Node: Execution ──────────────────────────────────────────────────────────

def execution_node(state: GraphState) -> GraphState:
    """
    Simulated execution in Phase 1.
    Phase 2: real SendGrid + Meta Ads API calls here.

    What Phase 2 will do:
    1. Take state["content"].email_variants[winning_variant]
    2. Take state["creative"].final_image_url
    3. Create a SendGrid campaign with the HTML + image
    4. Schedule it for state["strategy"].recommended_send_time
    5. Create Meta ad set with the ad copy + image
    6. Return send confirmation IDs
    """
    logger.info(f"[{state['campaign_id']}] ► Execution Node (simulated)")
    try:
        import time
        time.sleep(1)  # Simulate API call latency
        return {
            **state,
            "status":        CampaignStatus.ANALYZING,
            "current_agent": "analytics_agent",
        }
    except Exception as e:
        return {**state, "error": str(e), "status": CampaignStatus.FAILED}


# ─── Node: Analytics ──────────────────────────────────────────────────────────

def analytics_node(state: GraphState) -> GraphState:
    """
    Simulated analytics in Phase 1.
    Phase 2: reads real data from SendGrid webhooks + Shopify.
    """
    logger.info(f"[{state['campaign_id']}] ► Analytics Node (simulated)")
    try:
        simulated = {
            "campaign_id":   state["campaign_id"],
            "email_metrics": {
                "sends": 8000, "opens": 2480, "clicks": 336,
                "conversions": 42, "revenue": 1890.0,
                "open_rate": 0.31, "click_rate": 0.042, "conversion_rate": 0.0053,
            },
            "total_revenue": 1890.0,
            "total_spend":   800.0,
            "roas":          2.36,
            "best_performing_variant": "A",
            "insights": [
                "Variant A outperformed B and C by 38% on open rate",
                "Science-led subject lines outperform urgency for this demographic",
                "Tuesday 8am confirmed as optimal send time",
            ],
        }
        return {
            **state,
            "analytics":     simulated,
            "status":        CampaignStatus.OPTIMIZING,
            "current_agent": "optimization_agent",
        }
    except Exception as e:
        return {**state, "error": str(e), "status": CampaignStatus.FAILED}


# ─── Node: Optimization ───────────────────────────────────────────────────────

def optimization_node(state: GraphState) -> GraphState:
    """
    Runs the Optimization Agent via Groq/Llama.
    Reads analytics data and generates actionable next-campaign recommendations.
    """
    logger.info(f"[{state['campaign_id']}] ► Optimization Node")
    try:
        from agents.strategy_agent import get_llm
        from langchain_core.messages import SystemMessage, HumanMessage
        import json

        analytics = state.get("analytics", {})
        strategy  = state.get("strategy", {})
        llm       = get_llm(temperature=0.5)

        prompt = f"""
Campaign results:
Theme: {strategy.get('campaign_theme', 'N/A')}
Open Rate: {analytics.get('email_metrics', {}).get('open_rate', 0) * 100:.1f}%
Click Rate: {analytics.get('email_metrics', {}).get('click_rate', 0) * 100:.1f}%
Revenue: ${analytics.get('total_revenue', 0)}
ROAS: {analytics.get('roas', 0):.2f}x
Best Variant: {analytics.get('best_performing_variant', 'N/A')}
Insights: {', '.join(analytics.get('insights', []))}

Respond ONLY with valid JSON:
{{
  "what_worked": ["item1", "item2", "item3"],
  "what_didnt": ["item1", "item2"],
  "next_campaign_adjustments": ["adj1", "adj2", "adj3"],
  "next_campaign_brief": "2-3 sentence brief for next campaign",
  "confidence_score": 0.85
}}"""

        response = llm.invoke([
            SystemMessage(content="Marketing analytics expert. Respond only with valid JSON."),
            HumanMessage(content=prompt),
        ])

        raw = response.content.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]

        opt_data = json.loads(raw.strip())

        return {
            **state,
            "optimization":  opt_data,
            "status":        CampaignStatus.COMPLETED,
            "current_agent": None,
            "loop_count":    state["loop_count"] + 1,
        }
    except Exception as e:
        logger.error(f"Optimization node failed: {e}")
        return {**state, "error": str(e), "status": CampaignStatus.FAILED}


# ─── Routing Functions ────────────────────────────────────────────────────────
# Each function returns a string that LangGraph uses to pick the next node.
# "end" → maps to END (graph stops)

def route_after_strategy(state: GraphState) -> str:
    return "end" if state.get("error") else "content"

def route_after_content(state: GraphState) -> str:
    return "end" if state.get("error") else "creative"

def route_after_creative(state: GraphState) -> str:
    return "end" if state.get("error") else "approval_check"

def route_after_approval(state: GraphState) -> str:
    return "execution" if state.get("approved") else "end"

def route_after_execution(state: GraphState) -> str:
    return "end" if state.get("error") else "analytics"

def route_after_analytics(state: GraphState) -> str:
    return "end" if state.get("error") else "optimization"


# ─── Build the Graph ──────────────────────────────────────────────────────────

def build_campaign_graph():
    graph = StateGraph(GraphState)

    # Register nodes
    graph.add_node("strategy",      strategy_node)
    graph.add_node("content",       content_node)
    graph.add_node("creative",      creative_node)       # NEW
    graph.add_node("approval_check", approval_check_node)
    graph.add_node("execution",     execution_node)
    graph.add_node("analytics",     analytics_node)
    graph.add_node("optimization",  optimization_node)

    # Entry point
    graph.set_entry_point("strategy")

    # Wire edges with routing logic
    graph.add_conditional_edges("strategy",      route_after_strategy,  {"content": "content", "end": END})
    graph.add_conditional_edges("content",       route_after_content,   {"creative": "creative", "end": END})
    graph.add_conditional_edges("creative",      route_after_creative,  {"approval_check": "approval_check", "end": END})
    graph.add_conditional_edges("approval_check", route_after_approval, {"execution": "execution", "end": END})
    graph.add_conditional_edges("execution",     route_after_execution, {"analytics": "analytics", "end": END})
    graph.add_conditional_edges("analytics",     route_after_analytics, {"optimization": "optimization", "end": END})
    graph.add_edge("optimization", END)

    return graph.compile()


# ─── In-Memory Campaign Store ─────────────────────────────────────────────────
# Phase 1: plain Python dict. Key = campaign_id, Value = GraphState dict.
# Phase 2: replace with Supabase — every write goes to Postgres.

campaign_store: dict[str, GraphState] = {}
campaign_graph = build_campaign_graph()


# ─── Public Functions ─────────────────────────────────────────────────────────

def create_campaign(campaign_id: str, brand_context: dict) -> GraphState:
    """
    Initialize and run the graph up to the approval gate.
    Called by the background thread in routes.py.
    """
    initial_state: GraphState = {
        "campaign_id":     campaign_id,
        "status":          CampaignStatus.PLANNING,
        "brand_context":   brand_context,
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

    result = campaign_graph.invoke(initial_state)
    campaign_store[campaign_id] = result
    return result


def approve_campaign(campaign_id: str) -> GraphState:
    """
    Resume the graph after user approval.
    Sets approved=True and re-invokes from current state.
    """
    if campaign_id not in campaign_store:
        raise ValueError(f"Campaign {campaign_id} not found")

    state = campaign_store[campaign_id]
    state["approved"] = True
    result = campaign_graph.invoke(state)
    campaign_store[campaign_id] = result
    return result


def update_creative_intent(
    campaign_id: str,
    intent: str,
    edit_instruction: str = None,
    selected_image_url: str = None,
) -> GraphState:
    """
    Called when user makes a creative decision in the Approval Studio.
    Updates the creative intent in the state and re-runs the Creative Agent.
    The graph doesn't re-run from the start — we just call the creative agent
    directly and update the state.
    """
    if campaign_id not in campaign_store:
        raise ValueError(f"Campaign {campaign_id} not found")

    state = campaign_store[campaign_id]

    # Update intent in state
    state["creative_intent"]  = intent
    state["edit_instruction"] = edit_instruction

    # Re-run creative agent with new intent
    brand    = BrandContext(**state["brand_context"])
    strategy = CampaignStrategy(**state["strategy"])
    content  = CampaignContent(**state["content"])

    new_creative = creative_agent.regenerate_with_intent(
        campaign_id        = campaign_id,
        brand              = brand,
        strategy           = strategy,
        content            = content,
        intent             = CreativeIntent(intent),
        edit_instruction   = edit_instruction,
        selected_image_url = selected_image_url,
    )

    # Update selected image if provided
    if selected_image_url:
        new_creative.selected_image_url = selected_image_url
        new_creative.final_image_url    = selected_image_url

    state["creative"] = new_creative.model_dump()
    campaign_store[campaign_id] = state
    return state


def get_campaign(campaign_id: str) -> Optional[GraphState]:
    return campaign_store.get(campaign_id)