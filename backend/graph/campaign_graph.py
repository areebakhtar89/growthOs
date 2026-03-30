from langgraph.graph import StateGraph, END
from typing import TypedDict, Optional, Any
import logging
import asyncio

from models.schemas import (
    CampaignState, CampaignStatus, BrandContext,
    CampaignStrategy, CampaignContent
)
from agents.strategy_agent import strategy_agent
from agents.content_agent import content_agent

logger = logging.getLogger(__name__)


# ─── LangGraph State ──────────────────────────────────────────────────────────
# LangGraph requires a TypedDict for state

class GraphState(TypedDict):
    campaign_id: str
    status: str
    brand_context: Optional[dict]
    strategy: Optional[dict]
    content: Optional[dict]
    analytics: Optional[dict]
    optimization: Optional[dict]
    error: Optional[str]
    current_agent: Optional[str]
    loop_count: int
    approved: bool


# ─── Node Functions ───────────────────────────────────────────────────────────

def strategy_node(state: GraphState) -> GraphState:
    """Run Strategy Agent"""
    logger.info(f"[{state['campaign_id']}] Running Strategy Node")
    try:
        brand = BrandContext(**state["brand_context"])
        strategy = strategy_agent.run(brand)
        return {
            **state,
            "strategy": strategy.model_dump(),
            "status": CampaignStatus.RESEARCHING,
            "current_agent": "research_agent",
        }
    except Exception as e:
        logger.error(f"Strategy node error: {e}")
        return {**state, "error": str(e), "status": CampaignStatus.FAILED}


def content_node(state: GraphState) -> GraphState:
    """Run Content Agent"""
    logger.info(f"[{state['campaign_id']}] Running Content Node")
    try:
        brand = BrandContext(**state["brand_context"])
        strategy = CampaignStrategy(**state["strategy"])
        content = content_agent.run(brand, strategy)
        return {
            **state,
            "content": content.model_dump(),
            "status": CampaignStatus.AWAITING_APPROVAL,
            "current_agent": "awaiting_approval",
        }
    except Exception as e:
        logger.error(f"Content node error: {e}")
        return {**state, "error": str(e), "status": CampaignStatus.FAILED}


def approval_check_node(state: GraphState) -> GraphState:
    """Check if campaign has been approved by the user"""
    if state.get("approved"):
        return {
            **state,
            "status": CampaignStatus.EXECUTING,
            "current_agent": "execution_agent",
        }
    # Stay in awaiting approval
    return {**state, "status": CampaignStatus.AWAITING_APPROVAL}


def execution_node(state: GraphState) -> GraphState:
    """Simulate execution (real integrations in Phase 2)"""
    logger.info(f"[{state['campaign_id']}] Running Execution Node")
    try:
        # Phase 1: Simulate execution
        # Phase 2: Real SendGrid / Meta API calls here
        import time
        time.sleep(1)  # Simulate API call

        return {
            **state,
            "status": CampaignStatus.ANALYZING,
            "current_agent": "analytics_agent",
        }
    except Exception as e:
        return {**state, "error": str(e), "status": CampaignStatus.FAILED}


def analytics_node(state: GraphState) -> GraphState:
    """Simulate analytics collection (real webhooks in Phase 2)"""
    logger.info(f"[{state['campaign_id']}] Running Analytics Node")
    try:
        # Phase 1: Simulated metrics
        # Phase 2: Pull real data from SendGrid webhooks + Shopify
        simulated_analytics = {
            "campaign_id": state["campaign_id"],
            "email_metrics": {
                "sends": 8000,
                "opens": 2480,
                "clicks": 336,
                "conversions": 42,
                "revenue": 1890.0,
                "open_rate": 0.31,
                "click_rate": 0.042,
                "conversion_rate": 0.0053,
            },
            "total_revenue": 1890.0,
            "total_spend": 800.0,
            "roas": 2.36,
            "best_performing_variant": "A",
            "insights": [
                "Variant A outperformed B and C by 38% on open rate",
                "Tuesday 8am send time confirmed as optimal for this audience",
                "Science-led subject lines outperform urgency for this demographic",
            ]
        }

        return {
            **state,
            "analytics": simulated_analytics,
            "status": CampaignStatus.OPTIMIZING,
            "current_agent": "optimization_agent",
        }
    except Exception as e:
        return {**state, "error": str(e), "status": CampaignStatus.FAILED}


def optimization_node(state: GraphState) -> GraphState:
    """Generate optimization recommendations for next campaign"""
    logger.info(f"[{state['campaign_id']}] Running Optimization Node")
    try:
        analytics = state.get("analytics", {})
        strategy = state.get("strategy", {})

        # Use Groq to generate optimization recommendations
        from agents.strategy_agent import get_llm
        from langchain_core.messages import SystemMessage, HumanMessage
        import json

        llm = get_llm(temperature=0.5)

        prompt = f"""
Based on these campaign results, generate optimization recommendations.

CAMPAIGN THEME: {strategy.get('campaign_theme', 'N/A')}
ANALYTICS:
- Open Rate: {analytics.get('email_metrics', {}).get('open_rate', 0) * 100:.1f}%
- Click Rate: {analytics.get('email_metrics', {}).get('click_rate', 0) * 100:.1f}%
- Revenue: ${analytics.get('total_revenue', 0)}
- ROAS: {analytics.get('roas', 0):.2f}x
- Best Variant: {analytics.get('best_performing_variant', 'N/A')}
- Key Insights: {', '.join(analytics.get('insights', []))}

Respond with ONLY valid JSON:
{{
  "what_worked": ["item1", "item2", "item3"],
  "what_didnt": ["item1", "item2"],
  "next_campaign_adjustments": ["adjustment1", "adjustment2", "adjustment3"],
  "next_campaign_brief": "2-3 sentence brief for the next campaign based on learnings",
  "confidence_score": 0.85
}}
"""
        response = llm.invoke([
            SystemMessage(content="You are a marketing analytics expert. Respond only with valid JSON."),
            HumanMessage(content=prompt),
        ])

        raw = response.content.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        raw = raw.strip()

        opt_data = json.loads(raw)

        return {
            **state,
            "optimization": opt_data,
            "status": CampaignStatus.COMPLETED,
            "current_agent": None,
            "loop_count": state["loop_count"] + 1,
        }
    except Exception as e:
        logger.error(f"Optimization node error: {e}")
        return {**state, "error": str(e), "status": CampaignStatus.FAILED}


# ─── Routing Logic ────────────────────────────────────────────────────────────

def route_after_strategy(state: GraphState) -> str:
    if state.get("error"):
        return "end"
    return "content"

def route_after_content(state: GraphState) -> str:
    if state.get("error"):
        return "end"
    return "approval_check"

def route_after_approval(state: GraphState) -> str:
    if state.get("approved"):
        return "execution"
    return "end"  # Stay paused until approved

def route_after_execution(state: GraphState) -> str:
    if state.get("error"):
        return "end"
    return "analytics"

def route_after_analytics(state: GraphState) -> str:
    if state.get("error"):
        return "end"
    return "optimization"


# ─── Build Graph ──────────────────────────────────────────────────────────────

def build_campaign_graph():
    graph = StateGraph(GraphState)

    # Add nodes
    graph.add_node("strategy", strategy_node)
    graph.add_node("content", content_node)
    graph.add_node("approval_check", approval_check_node)
    graph.add_node("execution", execution_node)
    graph.add_node("analytics", analytics_node)
    graph.add_node("optimization", optimization_node)

    # Entry point
    graph.set_entry_point("strategy")

    # Edges
    graph.add_conditional_edges("strategy", route_after_strategy, {
        "content": "content",
        "end": END,
    })
    graph.add_conditional_edges("content", route_after_content, {
        "approval_check": "approval_check",
        "end": END,
    })
    graph.add_conditional_edges("approval_check", route_after_approval, {
        "execution": "execution",
        "end": END,
    })
    graph.add_conditional_edges("execution", route_after_execution, {
        "analytics": "analytics",
        "end": END,
    })
    graph.add_conditional_edges("analytics", route_after_analytics, {
        "optimization": "optimization",
        "end": END,
    })
    graph.add_edge("optimization", END)

    return graph.compile()


# ─── Campaign Runner ──────────────────────────────────────────────────────────

# In-memory store for Phase 1 (replace with Supabase in Phase 2)
campaign_store: dict[str, GraphState] = {}

campaign_graph = build_campaign_graph()


def create_campaign(campaign_id: str, brand_context: dict) -> GraphState:
    """Initialize and run the campaign graph up to approval gate"""
    initial_state: GraphState = {
        "campaign_id": campaign_id,
        "status": CampaignStatus.PLANNING,
        "brand_context": brand_context,
        "strategy": None,
        "content": None,
        "analytics": None,
        "optimization": None,
        "error": None,
        "current_agent": "strategy_agent",
        "loop_count": 0,
        "approved": False,
    }

    # Run graph — will stop at approval_check (approved=False)
    result = campaign_graph.invoke(initial_state)
    campaign_store[campaign_id] = result
    return result


def approve_campaign(campaign_id: str) -> GraphState:
    """Resume the graph after user approval"""
    if campaign_id not in campaign_store:
        raise ValueError(f"Campaign {campaign_id} not found")

    state = campaign_store[campaign_id]
    state["approved"] = True

    # Resume from approval check
    result = campaign_graph.invoke(state)
    campaign_store[campaign_id] = result
    return result


def get_campaign(campaign_id: str) -> Optional[GraphState]:
    return campaign_store.get(campaign_id)