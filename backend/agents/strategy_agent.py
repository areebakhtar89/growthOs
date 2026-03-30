from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel
import json
import logging

from config import config
from models.schemas import (
    BrandContext, CampaignStrategy, ContentAngle,
    BudgetAllocation, Channel
)

logger = logging.getLogger(__name__)


# ─── LLM Setup ────────────────────────────────────────────────────────────────

def get_llm(temperature: float = 0.7):
    return ChatGroq(
        api_key=config.GROQ_API_KEY,
        model=config.GROQ_MODEL,
        temperature=temperature,
    )


# ─── System Prompt ─────────────────────────────────────────────────────────────

STRATEGY_SYSTEM_PROMPT = """
You are an expert marketing strategist specializing in D2C brand growth.
Your role is to analyze brand context and create a precise, data-driven campaign strategy.

You MUST respond with ONLY valid JSON. No preamble, no explanation, no markdown.
The JSON must exactly match this structure:

{
  "campaign_theme": "string - the overarching campaign theme",
  "campaign_duration_days": integer,
  "target_segment": "string - specific audience segment",
  "messaging_pillars": ["pillar1", "pillar2", "pillar3"],
  "content_angles": [
    {
      "angle": "string - angle name",
      "rationale": "string - why this works",
      "hook": "string - opening hook for this angle"
    }
  ],
  "budget_allocation": [
    {
      "channel": "email|instagram|meta_ads|google_ads|blog",
      "percentage": float,
      "estimated_spend": float
    }
  ],
  "recommended_send_time": "string - e.g. Tuesday 8am EST",
  "success_metrics": ["metric1", "metric2", "metric3"],
  "strategy_rationale": "string - 2-3 sentences on why this strategy fits"
}

Rules:
- content_angles must have exactly 3 items
- budget_allocation percentages must sum to 100
- messaging_pillars must have exactly 3 items
- success_metrics must have 3-5 items
- Be specific to the brand, not generic
- Think about seasonality, audience psychology, and channel-specific behavior
"""


# ─── Strategy Agent ────────────────────────────────────────────────────────────

class StrategyAgent:
    def __init__(self):
        self.llm = get_llm(temperature=0.7)

    def _build_prompt(self, brand: BrandContext) -> str:
        channels_str = ", ".join([c.value for c in brand.channels])
        return f"""
Create a campaign strategy for the following brand:

BRAND: {brand.brand_name}
PRODUCT: {brand.product_name} (${brand.product_price})
DESCRIPTION: {brand.product_description}
TARGET AUDIENCE: {brand.target_audience}
BRAND TONE: {brand.brand_tone}
MONTHLY BUDGET: ${brand.monthly_budget}
CHANNELS: {channels_str}
GOAL: {brand.goal.value.replace('_', ' ').title()}
ADDITIONAL CONTEXT: {brand.additional_context or 'None'}

Create a sharp, specific campaign strategy. Be concrete — name real audience psychology,
real content angles, real timing rationale. Not generic marketing advice.
"""

    def run(self, brand: BrandContext) -> CampaignStrategy:
        logger.info(f"Strategy Agent running for brand: {brand.brand_name}")

        messages = [
            SystemMessage(content=STRATEGY_SYSTEM_PROMPT),
            HumanMessage(content=self._build_prompt(brand)),
        ]

        try:
            response = self.llm.invoke(messages)
            raw = response.content.strip()

            # Strip any accidental markdown fences
            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
            raw = raw.strip()

            data = json.loads(raw)

            # Parse budget allocation
            budget_alloc = [
                BudgetAllocation(
                    channel=Channel(item["channel"]),
                    percentage=item["percentage"],
                    estimated_spend=item["estimated_spend"],
                )
                for item in data["budget_allocation"]
            ]

            # Parse content angles
            angles = [
                ContentAngle(
                    angle=item["angle"],
                    rationale=item["rationale"],
                    hook=item["hook"],
                )
                for item in data["content_angles"]
            ]

            strategy = CampaignStrategy(
                campaign_theme=data["campaign_theme"],
                campaign_duration_days=data["campaign_duration_days"],
                target_segment=data["target_segment"],
                messaging_pillars=data["messaging_pillars"],
                content_angles=angles,
                budget_allocation=budget_alloc,
                recommended_send_time=data["recommended_send_time"],
                success_metrics=data["success_metrics"],
                strategy_rationale=data["strategy_rationale"],
            )

            logger.info(f"Strategy Agent complete: {strategy.campaign_theme}")
            return strategy

        except json.JSONDecodeError as e:
            logger.error(f"Strategy Agent JSON parse error: {e}\nRaw: {raw}")
            raise ValueError(f"Strategy Agent returned invalid JSON: {e}")
        except Exception as e:
            logger.error(f"Strategy Agent error: {e}")
            raise


# ─── Singleton ─────────────────────────────────────────────────────────────────

strategy_agent = StrategyAgent()