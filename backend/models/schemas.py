from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum
from datetime import datetime
import uuid


# ─── Enums ────────────────────────────────────────────────────────────────────

class CampaignStatus(str, Enum):
    PENDING    = "pending"
    PLANNING   = "planning"
    RESEARCHING = "researching"
    CREATING   = "creating"
    AWAITING_APPROVAL = "awaiting_approval"
    APPROVED   = "approved"
    EXECUTING  = "executing"
    LIVE       = "live"
    ANALYZING  = "analyzing"
    OPTIMIZING = "optimizing"
    COMPLETED  = "completed"
    FAILED     = "failed"

class Channel(str, Enum):
    EMAIL     = "email"
    INSTAGRAM = "instagram"
    META_ADS  = "meta_ads"
    GOOGLE_ADS = "google_ads"
    BLOG      = "blog"

class CampaignGoal(str, Enum):
    INCREASE_SALES        = "increase_sales"
    REPEAT_PURCHASES      = "repeat_purchases"
    BRAND_AWARENESS       = "brand_awareness"
    EMAIL_LIST_GROWTH     = "email_list_growth"
    PRODUCT_LAUNCH        = "product_launch"
    SEASONAL_PROMOTION    = "seasonal_promotion"


# ─── Brand Context (user input) ───────────────────────────────────────────────

class BrandContext(BaseModel):
    brand_name: str = Field(..., description="Name of the brand")
    product_name: str = Field(..., description="Name of the hero product")
    product_price: float = Field(..., description="Price in USD")
    product_description: str = Field(..., description="What the product does and who it's for")
    target_audience: str = Field(..., description="Who the ideal customer is")
    brand_tone: str = Field(..., description="Brand voice — e.g. warm, scientific, playful")
    monthly_budget: float = Field(..., description="Monthly marketing budget in USD")
    channels: List[Channel] = Field(..., description="Marketing channels to use")
    goal: CampaignGoal = Field(..., description="Primary campaign goal")
    additional_context: Optional[str] = Field(None, description="Any extra brand context")


# ─── Strategy Output ──────────────────────────────────────────────────────────

class ContentAngle(BaseModel):
    angle: str = Field(..., description="Content theme/angle name")
    rationale: str = Field(..., description="Why this angle will resonate")
    hook: str = Field(..., description="Opening hook for this angle")

class BudgetAllocation(BaseModel):
    channel: Channel
    percentage: float
    estimated_spend: float

class CampaignStrategy(BaseModel):
    campaign_theme: str = Field(..., description="Overarching campaign theme")
    campaign_duration_days: int = Field(..., description="Recommended campaign length")
    target_segment: str = Field(..., description="Specific audience segment to target")
    messaging_pillars: List[str] = Field(..., description="3 core messages to hammer home")
    content_angles: List[ContentAngle] = Field(..., description="2-3 content angles to test")
    budget_allocation: List[BudgetAllocation]
    recommended_send_time: str = Field(..., description="Best time to send/publish")
    success_metrics: List[str] = Field(..., description="KPIs to track")
    strategy_rationale: str = Field(..., description="Why this strategy fits the brand and goal")


# ─── Content Output ───────────────────────────────────────────────────────────

class EmailVariant(BaseModel):
    variant_id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    subject_line: str
    preview_text: str
    body_html: str
    cta_text: str
    angle_used: str

class SocialPost(BaseModel):
    platform: Channel
    caption: str
    hashtags: List[str]
    cta: str

class AdCopy(BaseModel):
    platform: Channel
    headline: str
    primary_text: str
    description: str
    cta: str

class CampaignContent(BaseModel):
    email_variants: List[EmailVariant] = []
    social_posts: List[SocialPost] = []
    ad_copies: List[AdCopy] = []
    blog_outline: Optional[dict] = None


# ─── Analytics ────────────────────────────────────────────────────────────────

class EmailMetrics(BaseModel):
    sends: int = 0
    opens: int = 0
    clicks: int = 0
    conversions: int = 0
    revenue: float = 0.0
    open_rate: float = 0.0
    click_rate: float = 0.0
    conversion_rate: float = 0.0

class CampaignAnalytics(BaseModel):
    campaign_id: str
    email_metrics: Optional[EmailMetrics] = None
    total_revenue: float = 0.0
    total_spend: float = 0.0
    roas: float = 0.0
    best_performing_variant: Optional[str] = None
    insights: List[str] = []


# ─── Optimization Output ──────────────────────────────────────────────────────

class OptimizationRecommendation(BaseModel):
    what_worked: List[str]
    what_didnt: List[str]
    next_campaign_adjustments: List[str]
    next_campaign_brief: str
    confidence_score: float = Field(..., ge=0, le=1)


# ─── Full Campaign State (LangGraph state object) ─────────────────────────────

class CampaignState(BaseModel):
    # Identity
    campaign_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    status: CampaignStatus = CampaignStatus.PENDING

    # Input
    brand_context: Optional[BrandContext] = None

    # Agent outputs (populated as graph runs)
    strategy: Optional[CampaignStrategy] = None
    content: Optional[CampaignContent] = None
    analytics: Optional[CampaignAnalytics] = None
    optimization: Optional[OptimizationRecommendation] = None

    # Metadata
    error: Optional[str] = None
    current_agent: Optional[str] = None
    loop_count: int = 0
    approved: bool = False


# ─── API Request/Response Models ──────────────────────────────────────────────

class CreateCampaignRequest(BaseModel):
    brand_context: BrandContext

class CreateCampaignResponse(BaseModel):
    campaign_id: str
    status: CampaignStatus
    message: str

class CampaignStatusResponse(BaseModel):
    campaign_id: str
    status: CampaignStatus
    current_agent: Optional[str]
    strategy: Optional[CampaignStrategy]
    content: Optional[CampaignContent]
    analytics: Optional[CampaignAnalytics]
    optimization: Optional[OptimizationRecommendation]
    error: Optional[str]
    loop_count: int