from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum
from datetime import datetime
import uuid


# ─── Enums ────────────────────────────────────────────────────────────────────

class CampaignStatus(str, Enum):
    PENDING             = "pending"
    PLANNING            = "planning"
    RESEARCHING         = "researching"
    CREATING            = "creating"
    GENERATING_CREATIVE = "generating_creative"
    AWAITING_APPROVAL   = "awaiting_approval"
    APPROVED            = "approved"
    EXECUTING           = "executing"
    LIVE                = "live"
    ANALYZING           = "analyzing"
    OPTIMIZING          = "optimizing"
    COMPLETED           = "completed"
    FAILED              = "failed"

class Channel(str, Enum):
    EMAIL      = "email"
    INSTAGRAM  = "instagram"
    META_ADS   = "meta_ads"
    GOOGLE_ADS = "google_ads"
    BLOG       = "blog"

class CampaignGoal(str, Enum):
    INCREASE_SALES     = "increase_sales"
    REPEAT_PURCHASES   = "repeat_purchases"
    BRAND_AWARENESS    = "brand_awareness"
    EMAIL_LIST_GROWTH  = "email_list_growth"
    PRODUCT_LAUNCH     = "product_launch"
    SEASONAL_PROMOTION = "seasonal_promotion"

class CreativeIntent(str, Enum):
    USE_AS_IS     = "use_as_is"
    GENERATE_NEW  = "generate_new"
    USE_AS_BASE   = "use_as_base"
    EDIT_SPECIFIC = "edit_specific"


# ─── Brand Context ─────────────────────────────────────────────────────────────

class BrandContext(BaseModel):
    brand_name:          str           = Field(..., description="Name of the brand")
    product_name:        str           = Field(..., description="Name of the hero product")
    product_price:       float         = Field(..., description="Price in USD")
    product_description: str           = Field(..., description="What the product does")
    target_audience:     str           = Field(..., description="Ideal customer description")
    brand_tone:          str           = Field(..., description="Brand voice")
    monthly_budget:      float         = Field(..., description="Monthly marketing budget USD")
    channels:            List[Channel] = Field(..., description="Marketing channels")
    goal:                CampaignGoal  = Field(..., description="Primary campaign goal")
    additional_context:  Optional[str] = Field(None)
    uploaded_image_path: Optional[str] = Field(None, description="Local path to uploaded product image")
    uploaded_video_path: Optional[str] = Field(None, description="Local path to uploaded product video")


# ─── Strategy ─────────────────────────────────────────────────────────────────

class ContentAngle(BaseModel):
    angle:     str
    rationale: str
    hook:      str

class BudgetAllocation(BaseModel):
    channel:         Channel
    percentage:      float
    estimated_spend: float

class CampaignStrategy(BaseModel):
    campaign_theme:         str
    campaign_duration_days: int
    target_segment:         str
    messaging_pillars:      List[str]
    content_angles:         List[ContentAngle]
    budget_allocation:      List[BudgetAllocation]
    recommended_send_time:  str
    success_metrics:        List[str]
    strategy_rationale:     str


# ─── Content ──────────────────────────────────────────────────────────────────

class EmailVariant(BaseModel):
    variant_id:   str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    subject_line: str
    preview_text: str
    body_html:    str
    cta_text:     str
    angle_used:   str

class SocialPost(BaseModel):
    platform: Channel
    caption:  str
    hashtags: List[str]
    cta:      str

class AdCopy(BaseModel):
    platform:     Channel
    headline:     str
    primary_text: str
    description:  str
    cta:          str

class CampaignContent(BaseModel):
    email_variants: List[EmailVariant] = []
    social_posts:   List[SocialPost]   = []
    ad_copies:      List[AdCopy]       = []
    blog_outline:   Optional[dict]     = None


# ─── Creative Assets ──────────────────────────────────────────────────────────

class GeneratedImage(BaseModel):
    image_id:      str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    image_url:     str
    prompt_used:   str
    variant_label: str
    width:         int = 1024
    height:        int = 1024

class CreativeAssets(BaseModel):
    uploaded_image_path: Optional[str]          = None
    uploaded_video_path: Optional[str]          = None
    generated_images:    List[GeneratedImage]   = []
    creative_intent:     Optional[CreativeIntent] = None
    edit_instruction:    Optional[str]          = None
    selected_image_url:  Optional[str]          = None
    final_image_url:     Optional[str]          = None
    generation_status:   str                    = "pending"
    generation_progress: int                    = 0
    generation_error:    Optional[str]          = None


# ─── Analytics ────────────────────────────────────────────────────────────────

class EmailMetrics(BaseModel):
    sends:           int   = 0
    opens:           int   = 0
    clicks:          int   = 0
    conversions:     int   = 0
    revenue:         float = 0.0
    open_rate:       float = 0.0
    click_rate:      float = 0.0
    conversion_rate: float = 0.0

class CampaignAnalytics(BaseModel):
    campaign_id:             str
    email_metrics:           Optional[EmailMetrics] = None
    total_revenue:           float        = 0.0
    total_spend:             float        = 0.0
    roas:                    float        = 0.0
    best_performing_variant: Optional[str] = None
    insights:                List[str]    = []


# ─── Optimization ─────────────────────────────────────────────────────────────

class OptimizationRecommendation(BaseModel):
    what_worked:               List[str]
    what_didnt:                List[str]
    next_campaign_adjustments: List[str]
    next_campaign_brief:       str
    confidence_score:          float = Field(..., ge=0, le=1)


# ─── Full Campaign State ──────────────────────────────────────────────────────

class CampaignState(BaseModel):
    campaign_id:     str            = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at:      datetime       = Field(default_factory=datetime.utcnow)
    status:          CampaignStatus = CampaignStatus.PENDING
    brand_context:   Optional[BrandContext]              = None
    strategy:        Optional[CampaignStrategy]          = None
    content:         Optional[CampaignContent]           = None
    creative:        Optional[CreativeAssets]            = None
    analytics:       Optional[CampaignAnalytics]         = None
    optimization:    Optional[OptimizationRecommendation] = None
    error:           Optional[str] = None
    current_agent:   Optional[str] = None
    loop_count:      int           = 0
    approved:        bool          = False
    creative_intent: Optional[CreativeIntent] = None
    edit_instruction: Optional[str]           = None


# ─── API Models ───────────────────────────────────────────────────────────────

class CreateCampaignRequest(BaseModel):
    brand_context: BrandContext

class CreateCampaignResponse(BaseModel):
    campaign_id: str
    status:      CampaignStatus
    message:     str

class CampaignStatusResponse(BaseModel):
    campaign_id:   str
    status:        CampaignStatus
    current_agent: Optional[str]
    strategy:      Optional[CampaignStrategy]
    content:       Optional[CampaignContent]
    creative:      Optional[CreativeAssets]
    analytics:     Optional[CampaignAnalytics]
    optimization:  Optional[OptimizationRecommendation]
    error:         Optional[str]
    loop_count:    int

class CreativeIntentRequest(BaseModel):
    intent:             CreativeIntent
    edit_instruction:   Optional[str] = None
    selected_image_url: Optional[str] = None

class CreativeGenerationResponse(BaseModel):
    campaign_id: str
    status:      str
    progress:    int
    images:      List[GeneratedImage] = []
    final_image: Optional[str]        = None
    error:       Optional[str]        = None