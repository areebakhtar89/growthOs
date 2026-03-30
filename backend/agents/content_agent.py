from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from agents.strategy_agent import get_llm
import json
import logging

from models.schemas import (
    BrandContext, CampaignStrategy, CampaignContent,
    EmailVariant, SocialPost, AdCopy, Channel
)

logger = logging.getLogger(__name__)


# ─── System Prompts ────────────────────────────────────────────────────────────

EMAIL_SYSTEM_PROMPT = """
You are a world-class email copywriter for D2C brands.
You write emails that feel personal, not promotional. Science-backed when relevant.
Warm, direct, no fluff. You write for humans, not algorithms.

Respond with ONLY valid JSON. No markdown, no preamble.

{
  "variants": [
    {
      "variant_id": "A",
      "subject_line": "string",
      "preview_text": "string - 80 chars max",
      "body_html": "string - full HTML email body",
      "cta_text": "string",
      "angle_used": "string - which content angle this uses"
    }
  ]
}

Generate exactly 3 variants. Each variant must use a different content angle.
The body_html should be clean, minimal HTML — no complex templates.
Make subject lines specific and curiosity-driven. Avoid clickbait.
"""

SOCIAL_SYSTEM_PROMPT = """
You are a social media copywriter who understands platform-native content.
Instagram captions feel like a conversation, not an ad.
Meta ad copy is punchy, benefit-first, and scroll-stopping.

Respond with ONLY valid JSON. No markdown, no preamble.

{
  "posts": [
    {
      "platform": "instagram|meta_ads",
      "caption": "string",
      "hashtags": ["tag1", "tag2"],
      "cta": "string"
    }
  ]
}

Generate 2 Instagram posts and 2 Meta ad copies (4 total).
Instagram: conversational, story-led, 150-220 words. 8-12 hashtags.
Meta ads: benefit headline first, social proof, clear CTA. 50-80 words.
"""


# ─── Content Agent ─────────────────────────────────────────────────────────────

class ContentAgent:
    def __init__(self):
        self.llm = get_llm(temperature=0.85)

    def _email_prompt(self, brand: BrandContext, strategy: CampaignStrategy) -> str:
        angles_str = "\n".join([
            f"- {a.angle}: {a.hook}" for a in strategy.content_angles
        ])
        return f"""
Write 3 email variants for this campaign:

BRAND: {brand.brand_name}
PRODUCT: {brand.product_name} (${brand.product_price})
AUDIENCE: {brand.target_audience}
TONE: {brand.brand_tone}
CAMPAIGN THEME: {strategy.campaign_theme}
GOAL: Convert to repeat purchase / drive sales

CONTENT ANGLES TO USE:
{angles_str}

MESSAGING PILLARS:
{chr(10).join(f'- {p}' for p in strategy.messaging_pillars)}

Each email variant must feel distinct. Different opening, different angle, same goal.
Make the body_html around 300-400 words. Include a clear CTA button in HTML.
"""

    def _social_prompt(self, brand: BrandContext, strategy: CampaignStrategy) -> str:
        return f"""
Write social content for this campaign:

BRAND: {brand.brand_name}
PRODUCT: {brand.product_name} (${brand.product_price})
AUDIENCE: {brand.target_audience}
TONE: {brand.brand_tone}
CAMPAIGN THEME: {strategy.campaign_theme}
MESSAGING: {', '.join(strategy.messaging_pillars)}

Write content that a real person would stop scrolling for.
Instagram captions should feel personal and relatable.
Meta ad copies should be punchy and conversion-focused.
"""

    def _parse_email_variants(self, raw: str) -> list[EmailVariant]:
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        raw = raw.strip()

        data = json.loads(raw)
        return [
            EmailVariant(
                variant_id=v.get("variant_id", f"variant_{i}"),
                subject_line=v["subject_line"],
                preview_text=v["preview_text"],
                body_html=v["body_html"],
                cta_text=v["cta_text"],
                angle_used=v["angle_used"],
            )
            for i, v in enumerate(data["variants"])
        ]

    def _parse_social_posts(self, raw: str) -> list[SocialPost]:
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        raw = raw.strip()

        data = json.loads(raw)
        posts = []
        for p in data["posts"]:
            try:
                posts.append(SocialPost(
                    platform=Channel(p["platform"]),
                    caption=p["caption"],
                    hashtags=p.get("hashtags", []),
                    cta=p["cta"],
                ))
            except Exception as e:
                logger.warning(f"Skipping social post due to error: {e}")
        return posts

    def run(self, brand: BrandContext, strategy: CampaignStrategy) -> CampaignContent:
        logger.info(f"Content Agent running for campaign: {strategy.campaign_theme}")

        # Run email generation
        email_response = self.llm.invoke([
            SystemMessage(content=EMAIL_SYSTEM_PROMPT),
            HumanMessage(content=self._email_prompt(brand, strategy)),
        ])
        email_variants = self._parse_email_variants(email_response.content)
        logger.info(f"Generated {len(email_variants)} email variants")

        # Run social generation
        social_response = self.llm.invoke([
            SystemMessage(content=SOCIAL_SYSTEM_PROMPT),
            HumanMessage(content=self._social_prompt(brand, strategy)),
        ])
        social_posts = self._parse_social_posts(social_response.content)
        logger.info(f"Generated {len(social_posts)} social posts")

        return CampaignContent(
            email_variants=email_variants,
            social_posts=social_posts,
            ad_copies=[],  # Phase 2
        )


# ─── Singleton ─────────────────────────────────────────────────────────────────

content_agent = ContentAgent()