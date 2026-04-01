// lib/api.ts
// Typed API client — every backend endpoint has a typed function here.
// The frontend never calls fetch() directly — always through this client.
// This means if the backend changes a field name, TypeScript catches it here.

const BASE_URL = process.env.NEXT_PUBLIC_BACKEND_URL || "http://localhost:8000";
const API = `${BASE_URL}/api/v1`;

// ─── Enums ────────────────────────────────────────────────────────────────────

export type Channel = "email" | "instagram" | "meta_ads" | "google_ads" | "blog";
export type CampaignGoal =
  | "increase_sales" | "repeat_purchases" | "brand_awareness"
  | "email_list_growth" | "product_launch" | "seasonal_promotion";

export type CampaignStatus =
  | "pending" | "planning" | "researching" | "creating"
  | "generating_creative"   // NEW
  | "awaiting_approval" | "approved" | "executing" | "live"
  | "analyzing" | "optimizing" | "completed" | "failed";

// NEW — what the user chose to do with their creative asset
export type CreativeIntent =
  | "use_as_is"       // Use uploaded photo exactly as-is
  | "generate_new"    // Generate fresh image from scratch
  | "use_as_base"     // Use uploaded photo as style reference
  | "edit_specific";  // Edit something specific (with instruction)


// ─── Data Types ───────────────────────────────────────────────────────────────

export interface BrandContext {
  brand_name: string;
  product_name: string;
  product_price: number;
  product_description: string;
  target_audience: string;
  brand_tone: string;
  monthly_budget: number;
  channels: Channel[];
  goal: CampaignGoal;
  additional_context?: string;
  uploaded_image_path?: string;   // NEW — set after upload
  uploaded_video_path?: string;   // NEW — set after upload
}

export interface ContentAngle { angle: string; rationale: string; hook: string; }
export interface BudgetAllocation { channel: Channel; percentage: number; estimated_spend: number; }

export interface CampaignStrategy {
  campaign_theme: string;
  campaign_duration_days: number;
  target_segment: string;
  messaging_pillars: string[];
  content_angles: ContentAngle[];
  budget_allocation: BudgetAllocation[];
  recommended_send_time: string;
  success_metrics: string[];
  strategy_rationale: string;
}

export interface EmailVariant {
  variant_id: string;
  subject_line: string;
  preview_text: string;
  body_html: string;
  cta_text: string;
  angle_used: string;
}

export interface SocialPost { platform: Channel; caption: string; hashtags: string[]; cta: string; }
export interface CampaignContent {
  email_variants: EmailVariant[];
  social_posts: SocialPost[];
  ad_copies: any[];
}

// NEW — Creative Asset types
export interface GeneratedImage {
  image_id: string;
  image_url: string;        // e.g. "/static/images/abc.png"
  prompt_used: string;      // The SDXL prompt that produced this
  variant_label: string;    // "A", "B", or "C"
  width: number;
  height: number;
}

export interface CreativeAssets {
  uploaded_image_path?: string;   // What user uploaded
  uploaded_video_path?: string;
  generated_images: GeneratedImage[];  // What SDXL produced
  creative_intent?: CreativeIntent;    // What user chose
  edit_instruction?: string;           // For edit_specific intent
  selected_image_url?: string;         // Which image user picked
  final_image_url?: string;            // The resolved final image
  generation_status: string;           // "pending"|"generating"|"complete"|"failed"|"awaiting_intent"
  generation_progress: number;         // 0-100
  generation_error?: string;
}

export interface EmailMetrics {
  sends: number; opens: number; clicks: number; conversions: number;
  revenue: number; open_rate: number; click_rate: number; conversion_rate: number;
}
export interface CampaignAnalytics {
  campaign_id: string;
  email_metrics?: EmailMetrics;
  total_revenue: number; total_spend: number; roas: number;
  best_performing_variant?: string;
  insights: string[];
}
export interface OptimizationRecommendation {
  what_worked: string[]; what_didnt: string[];
  next_campaign_adjustments: string[];
  next_campaign_brief: string;
  confidence_score: number;
}

export interface CampaignStatusResponse {
  campaign_id: string;
  status: CampaignStatus;
  current_agent?: string;
  strategy?: CampaignStrategy;
  content?: CampaignContent;
  creative?: CreativeAssets;        // NEW
  analytics?: CampaignAnalytics;
  optimization?: OptimizationRecommendation;
  error?: string;
  loop_count: number;
}

export interface CreativeGenerationResponse {
  campaign_id: string;
  status: string;
  progress: number;
  images: GeneratedImage[];
  final_image?: string;
  error?: string;
}


// ─── Status metadata for UI rendering ────────────────────────────────────────

export const STATUS_META: Record<CampaignStatus, { label: string; agent: string; color: string }> = {
  pending:             { label: "Pending",               agent: "—",                   color: "#666" },
  planning:            { label: "Planning strategy",     agent: "Strategy Agent",      color: "#C8F04B" },
  researching:         { label: "Researching trends",    agent: "Research Agent",      color: "#64FFDA" },
  creating:            { label: "Creating content",      agent: "Content Agent",       color: "#FF9F43" },
  generating_creative: { label: "Generating images",     agent: "Creative Agent",      color: "#F472B6" },
  awaiting_approval:   { label: "Ready for review",      agent: "You",                 color: "#F0EDE8" },
  approved:            { label: "Approved",              agent: "You",                 color: "#C8F04B" },
  executing:           { label: "Launching campaign",    agent: "Execution Agent",     color: "#A78BFA" },
  live:                { label: "Campaign live",         agent: "Live",                color: "#34D399" },
  analyzing:           { label: "Analyzing results",     agent: "Analytics Agent",     color: "#34D399" },
  optimizing:          { label: "Optimizing",            agent: "Optimization Agent",  color: "#F472B6" },
  completed:           { label: "Completed",             agent: "Done",                color: "#C8F04B" },
  failed:              { label: "Failed",                agent: "Error",               color: "#FF6B6B" },
};


// ─── HTTP Client ──────────────────────────────────────────────────────────────

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `HTTP ${res.status}`);
  }
  return res.json();
}


// ─── API Functions ────────────────────────────────────────────────────────────

export const api = {
  // Campaign CRUD
  createCampaign: (brandContext: BrandContext) =>
    request<{ campaign_id: string; status: CampaignStatus; message: string }>("/campaigns", {
      method: "POST",
      body: JSON.stringify({ brand_context: brandContext }),
    }),

  getCampaign: (id: string) =>
    request<CampaignStatusResponse>(`/campaigns/${id}`),

  approveCampaign: (id: string) =>
    request<{ message: string; campaign_id: string }>(`/campaigns/${id}/approve`, {
      method: "POST",
    }),

  // Creative intent — NEW
  // Called when user makes a decision in the Approval Studio
  setCreativeIntent: (id: string, payload: {
    intent: CreativeIntent;
    edit_instruction?: string;
    selected_image_url?: string;
  }) =>
    request<{ message: string; campaign_id: string; intent: string }>(
      `/campaigns/${id}/creative-intent`, {
        method: "POST",
        body: JSON.stringify(payload),
      }
    ),

  // Poll just the creative status (during image generation)
  getCreativeStatus: (id: string) =>
    request<CreativeGenerationResponse>(`/campaigns/${id}/creative`),

  // File upload — NEW
  // Uses FormData (not JSON) because we're sending binary file data
  uploadImage: async (file: File): Promise<{
    file_url: string;       // URL for frontend preview: /static/uploads/abc.jpg
    file_path: string;      // Path for backend: static/uploads/abc.jpg
    filename: string;
    original_name: string;
    size_bytes: number;
  }> => {
    const formData = new FormData();
    formData.append("file", file);

    // Note: we don't set Content-Type header here
    // The browser sets it automatically with the correct multipart boundary
    const res = await fetch(`${API}/upload/image`, {
      method: "POST",
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail || `Upload failed: HTTP ${res.status}`);
    }
    return res.json();
  },

  uploadVideo: async (file: File): Promise<{
    file_url: string;
    file_path: string;
    filename: string;
    original_name: string;
    size_bytes: number;
  }> => {
    const formData = new FormData();
    formData.append("file", file);
    const res = await fetch(`${API}/upload/video`, {
      method: "POST",
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail || `Upload failed: HTTP ${res.status}`);
    }
    return res.json();
  },

  health: () => request<{ status: string }>("/health"),
};

// ─── Helpers ──────────────────────────────────────────────────────────────────

// Converts a backend image path to a full URL the browser can load
// "/static/images/abc.png" → "http://localhost:8000/static/images/abc.png"
export function resolveImageUrl(path: string): string {
  if (!path) return "";
  if (path.startsWith("http")) return path;
  return `${BASE_URL}${path}`;
}