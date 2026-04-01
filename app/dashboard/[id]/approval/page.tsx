"use client";
/**
 * onboarding/page.tsx
 * ───────────────────
 * 4-step wizard that collects everything needed to start a campaign.
 *
 * Step 1: Brand & Product (name, product, price, description)
 * Step 2: Audience & Goal (who, tone, campaign goal)
 * Step 3: Channels & Budget (where, how much)
 * Step 4: Creative Upload (optional product photo/video) ← NEW
 *
 * On submit:
 * 1. If user uploaded files → call POST /upload/image (and /upload/video)
 *    → get back file_path strings
 * 2. Set uploaded_image_path / uploaded_video_path on BrandContext
 * 3. Call POST /campaigns with the full BrandContext
 * 4. Redirect to /dashboard/{campaign_id}
 */

import { useState, useRef } from "react";
import { useRouter } from "next/navigation";
import { api, BrandContext, Channel, CampaignGoal } from "@/lib/api";

const CHANNELS: { value: Channel; label: string; icon: string }[] = [
  { value: "email",      label: "Email",      icon: "◈" },
  { value: "instagram",  label: "Instagram",  icon: "◎" },
  { value: "meta_ads",   label: "Meta Ads",   icon: "◇" },
  { value: "google_ads", label: "Google Ads", icon: "◬" },
  { value: "blog",       label: "Blog / SEO", icon: "▣" },
];

const GOALS: { value: CampaignGoal; label: string; desc: string }[] = [
  { value: "increase_sales",     label: "Increase Sales",     desc: "Drive new purchases" },
  { value: "repeat_purchases",   label: "Repeat Purchases",   desc: "Bring customers back" },
  { value: "brand_awareness",    label: "Brand Awareness",    desc: "Grow your audience" },
  { value: "email_list_growth",  label: "Grow Email List",    desc: "Build your list" },
  { value: "product_launch",     label: "Product Launch",     desc: "Launch something new" },
  { value: "seasonal_promotion", label: "Seasonal Promotion", desc: "Limited time offer" },
];

const TONES = ["Warm & Personal", "Scientific & Educational", "Bold & Playful", "Luxury & Refined", "Honest & Direct"];

const inputStyle = {
  width: "100%", padding: "12px 14px", borderRadius: 8,
  background: "rgba(255,255,255,0.04)",
  border: "1px solid rgba(255,255,255,0.1)",
  color: "#F0EDE8", fontSize: 14, outline: "none",
  fontFamily: "'DM Sans', sans-serif",
};

const labelStyle = {
  fontSize: 11, color: "rgba(255,255,255,0.4)",
  display: "block" as const, marginBottom: 6, letterSpacing: "0.05em",
};

export default function OnboardingPage() {
  const router = useRouter();
  const [step, setStep]       = useState(1);
  const [loading, setLoading] = useState(false);
  const [error, setError]     = useState("");

  // Form state
  const [form, setForm] = useState<Partial<BrandContext>>({
    channels:   [],
    brand_tone: "Warm & Personal",
    goal:       "repeat_purchases",
  });

  // File upload state — NEW
  const [imageFile, setImageFile]     = useState<File | null>(null);
  const [videoFile, setVideoFile]     = useState<File | null>(null);
  const [imagePreview, setImagePreview] = useState<string>("");  // local blob URL for preview
  const [uploadingFiles, setUploadingFiles] = useState(false);

  const imageInputRef = useRef<HTMLInputElement>(null);
  const videoInputRef = useRef<HTMLInputElement>(null);

  const update = (key: keyof BrandContext, value: any) =>
    setForm(f => ({ ...f, [key]: value }));

  const toggleChannel = (ch: Channel) => {
    const current = form.channels || [];
    update("channels", current.includes(ch)
      ? current.filter(c => c !== ch)
      : [...current, ch]
    );
  };

  // When user selects an image file — show preview immediately
  const handleImageSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setImageFile(file);
    // Create a local blob URL so we can show a preview without uploading yet
    setImagePreview(URL.createObjectURL(file));
  };

  const handleVideoSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setVideoFile(file);
  };

  const removeImage = () => {
    setImageFile(null);
    setImagePreview("");
    if (imageInputRef.current) imageInputRef.current.value = "";
  };

  const canProceed = () => {
    if (step === 1) return form.brand_name && form.product_name && form.product_price && form.product_description;
    if (step === 2) return form.target_audience && form.brand_tone && form.goal;
    if (step === 3) return (form.channels?.length || 0) > 0 && form.monthly_budget;
    return true; // Step 4 (upload) is optional
  };

  const handleSubmit = async () => {
    setLoading(true);
    setError("");

    try {
      let uploadedImagePath: string | undefined;
      let uploadedVideoPath: string | undefined;

      // Step 1: Upload files if user provided them
      if (imageFile || videoFile) {
        setUploadingFiles(true);

        if (imageFile) {
          const result = await api.uploadImage(imageFile);
          // file_path is what the backend stores (relative path)
          uploadedImagePath = result.file_path;
        }

        if (videoFile) {
          const result = await api.uploadVideo(videoFile);
          uploadedVideoPath = result.file_path;
        }

        setUploadingFiles(false);
      }

      // Step 2: Create campaign with full brand context including upload paths
      const res = await api.createCampaign({
        ...(form as BrandContext),
        uploaded_image_path: uploadedImagePath,
        uploaded_video_path: uploadedVideoPath,
      });

      // Step 3: Redirect to dashboard
      router.push(`/dashboard/${res.campaign_id}`);

    } catch (e: any) {
      setError(e.message || "Something went wrong");
      setLoading(false);
      setUploadingFiles(false);
    }
  };

  // ── Shared step label ─────────────────────────────────────────────────────

  const STEPS = ["Brand & Product", "Audience & Goal", "Channels & Budget", "Creative Assets"];

  return (
    <div style={{
      minHeight: "100vh", background: "#0C0C0F", color: "#F0EDE8",
      display: "flex", flexDirection: "column", alignItems: "center",
      justifyContent: "center", padding: "40px 24px",
      fontFamily: "'DM Sans', sans-serif",
    }}>
      <style>{`
        @keyframes fadeUp { from{opacity:0;transform:translateY(8px)} to{opacity:1;transform:translateY(0)} }
        input[type="file"] { display: none; }
        ::placeholder { color: rgba(255,255,255,0.2); }
      `}</style>

      {/* Logo */}
      <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 40 }}>
        <div style={{
          width: 28, height: 28, borderRadius: 6, background: "#C8F04B",
          display: "flex", alignItems: "center", justifyContent: "center",
          fontSize: 13, fontWeight: 700, color: "#0C0C0F",
        }}>G</div>
        <span style={{ fontSize: 16, fontWeight: 500, letterSpacing: "-0.01em" }}>GrowthOS</span>
      </div>

      {/* Step indicators */}
      <div style={{ display: "flex", gap: 6, marginBottom: 8 }}>
        {[1,2,3,4].map(s => (
          <div key={s} style={{
            width: s === step ? 28 : 8, height: 6, borderRadius: 3,
            background: s < step ? "#C8F04B" : s === step ? "#C8F04B" : "rgba(255,255,255,0.1)",
            transition: "all 0.3s",
          }} />
        ))}
      </div>
      <div style={{ fontSize: 11, color: "rgba(255,255,255,0.25)", marginBottom: 28, letterSpacing: "0.05em" }}>
        STEP {step} OF 4 — {STEPS[step-1].toUpperCase()}
      </div>

      {/* Card */}
      <div style={{
        width: "100%", maxWidth: 540,
        background: "rgba(255,255,255,0.02)",
        border: "1px solid rgba(255,255,255,0.08)",
        borderRadius: 16, padding: "36px 36px",
        animation: "fadeUp 0.3s ease",
      }}>

        {/* ── Step 1: Brand & Product ───────────────────────────────────── */}
        {step === 1 && (
          <div>
            <h2 style={{ fontFamily: "Georgia,serif", fontSize: 26, fontWeight: 300, marginBottom: 6, letterSpacing: "-0.02em" }}>
              Tell us about your brand
            </h2>
            <p style={{ fontSize: 13, color: "rgba(255,255,255,0.35)", marginBottom: 28, fontWeight: 300 }}>
              The more specific you are, the sharper your campaigns.
            </p>

            {[
              { key: "brand_name",   label: "Brand Name",          placeholder: "e.g. GlowLab", type: "text" },
              { key: "product_name", label: "Hero Product",         placeholder: "e.g. Vitamin C Serum", type: "text" },
              { key: "product_price",label: "Product Price (USD)",  placeholder: "e.g. 45", type: "number" },
            ].map(f => (
              <div key={f.key} style={{ marginBottom: 16 }}>
                <label style={labelStyle}>{f.label.toUpperCase()}</label>
                <input type={f.type} placeholder={f.placeholder}
                  value={(form as any)[f.key] || ""}
                  onChange={e => update(f.key as any, f.type === "number" ? parseFloat(e.target.value) : e.target.value)}
                  style={inputStyle}
                />
              </div>
            ))}

            <div>
              <label style={labelStyle}>PRODUCT DESCRIPTION</label>
              <textarea placeholder="What does it do? Who is it for? What makes it special?"
                value={form.product_description || ""}
                onChange={e => update("product_description", e.target.value)}
                rows={3}
                style={{ ...inputStyle, resize: "none" }}
              />
            </div>
          </div>
        )}

        {/* ── Step 2: Audience & Goal ───────────────────────────────────── */}
        {step === 2 && (
          <div>
            <h2 style={{ fontFamily: "Georgia,serif", fontSize: 26, fontWeight: 300, marginBottom: 6, letterSpacing: "-0.02em" }}>
              Who are you selling to?
            </h2>
            <p style={{ fontSize: 13, color: "rgba(255,255,255,0.35)", marginBottom: 28, fontWeight: 300 }}>
              Specificity here is everything.
            </p>

            <div style={{ marginBottom: 18 }}>
              <label style={labelStyle}>TARGET AUDIENCE</label>
              <textarea placeholder="e.g. Women 28–40, ingredient-aware, shops DTC brands"
                value={form.target_audience || ""}
                onChange={e => update("target_audience", e.target.value)}
                rows={2} style={{ ...inputStyle, resize: "none" }}
              />
            </div>

            <div style={{ marginBottom: 20 }}>
              <label style={labelStyle}>BRAND TONE</label>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                {TONES.map(t => (
                  <button key={t} onClick={() => update("brand_tone", t)} style={{
                    padding: "7px 14px", borderRadius: 20, cursor: "pointer",
                    border: `1px solid ${form.brand_tone === t ? "#C8F04B" : "rgba(255,255,255,0.1)"}`,
                    background: form.brand_tone === t ? "rgba(200,240,75,0.1)" : "transparent",
                    color: form.brand_tone === t ? "#C8F04B" : "rgba(255,255,255,0.45)",
                    fontSize: 12, fontFamily: "'DM Sans', sans-serif", transition: "all 0.2s",
                  }}>{t}</button>
                ))}
              </div>
            </div>

            <div>
              <label style={labelStyle}>CAMPAIGN GOAL</label>
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                {GOALS.map(g => (
                  <button key={g.value} onClick={() => update("goal", g.value)} style={{
                    padding: "11px 14px", borderRadius: 8, textAlign: "left", cursor: "pointer",
                    border: `1px solid ${form.goal === g.value ? "#C8F04B" : "rgba(255,255,255,0.08)"}`,
                    background: form.goal === g.value ? "rgba(200,240,75,0.06)" : "transparent",
                    display: "flex", justifyContent: "space-between", alignItems: "center",
                    fontFamily: "'DM Sans', sans-serif", transition: "all 0.2s",
                  }}>
                    <span style={{ fontSize: 13, color: form.goal === g.value ? "#F0EDE8" : "rgba(255,255,255,0.55)" }}>{g.label}</span>
                    <span style={{ fontSize: 11, color: "rgba(255,255,255,0.25)" }}>{g.desc}</span>
                  </button>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* ── Step 3: Channels & Budget ─────────────────────────────────── */}
        {step === 3 && (
          <div>
            <h2 style={{ fontFamily: "Georgia,serif", fontSize: 26, fontWeight: 300, marginBottom: 6, letterSpacing: "-0.02em" }}>
              Channels & budget
            </h2>
            <p style={{ fontSize: 13, color: "rgba(255,255,255,0.35)", marginBottom: 28, fontWeight: 300 }}>
              Pick where you want to show up. We'll allocate the budget.
            </p>

            <div style={{ marginBottom: 24 }}>
              <label style={labelStyle}>CHANNELS</label>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                {CHANNELS.map(ch => {
                  const selected = form.channels?.includes(ch.value);
                  return (
                    <button key={ch.value} onClick={() => toggleChannel(ch.value)} style={{
                      padding: "10px 16px", borderRadius: 8, cursor: "pointer",
                      border: `1px solid ${selected ? "#C8F04B" : "rgba(255,255,255,0.1)"}`,
                      background: selected ? "rgba(200,240,75,0.08)" : "transparent",
                      color: selected ? "#C8F04B" : "rgba(255,255,255,0.45)",
                      fontSize: 13, display: "flex", alignItems: "center", gap: 6,
                      fontFamily: "'DM Sans', sans-serif", transition: "all 0.2s",
                    }}>
                      <span>{ch.icon}</span> {ch.label}
                    </button>
                  );
                })}
              </div>
            </div>

            <div style={{ marginBottom: 18 }}>
              <label style={labelStyle}>MONTHLY BUDGET (USD)</label>
              <input type="number" placeholder="e.g. 3000"
                value={form.monthly_budget || ""}
                onChange={e => update("monthly_budget", parseFloat(e.target.value))}
                style={inputStyle}
              />
            </div>

            <div>
              <label style={labelStyle}>ADDITIONAL CONTEXT (OPTIONAL)</label>
              <textarea placeholder="Upcoming promotions, seasonal notes, anything else..."
                value={form.additional_context || ""}
                onChange={e => update("additional_context", e.target.value)}
                rows={2} style={{ ...inputStyle, resize: "none" }}
              />
            </div>
          </div>
        )}

        {/* ── Step 4: Creative Upload — NEW ─────────────────────────────── */}
        {step === 4 && (
          <div>
            <h2 style={{ fontFamily: "Georgia,serif", fontSize: 26, fontWeight: 300, marginBottom: 6, letterSpacing: "-0.02em" }}>
              Got a product photo?
            </h2>
            <p style={{ fontSize: 13, color: "rgba(255,255,255,0.35)", marginBottom: 8, fontWeight: 300 }}>
              Upload your own, or we'll generate stunning images automatically.
            </p>
            <div style={{
              padding: "10px 14px", borderRadius: 8, marginBottom: 28,
              background: "rgba(200,240,75,0.05)", border: "1px solid rgba(200,240,75,0.15)",
              fontSize: 12, color: "rgba(200,240,75,0.8)",
            }}>
              💡 In the next step, you'll choose exactly what to do with your photo — use it as-is, use it as a style reference, or let us generate something fresh.
            </div>

            {/* Image upload */}
            <div style={{ marginBottom: 24 }}>
              <label style={labelStyle}>PRODUCT PHOTO (OPTIONAL)</label>

              {imagePreview ? (
                // Show preview if image is selected
                <div style={{ position: "relative" }}>
                  <img src={imagePreview} alt="Product preview" style={{
                    width: "100%", height: 200, objectFit: "cover",
                    borderRadius: 8, border: "1px solid rgba(255,255,255,0.1)",
                  }} />
                  <div style={{
                    position: "absolute", top: 8, right: 8, display: "flex", gap: 6,
                  }}>
                    <button onClick={() => imageInputRef.current?.click()} style={{
                      padding: "5px 10px", borderRadius: 5,
                      background: "rgba(0,0,0,0.7)", border: "1px solid rgba(255,255,255,0.2)",
                      color: "#F0EDE8", fontSize: 11, cursor: "pointer",
                      fontFamily: "'DM Sans', sans-serif",
                    }}>Change</button>
                    <button onClick={removeImage} style={{
                      padding: "5px 10px", borderRadius: 5,
                      background: "rgba(255,107,107,0.2)", border: "1px solid rgba(255,107,107,0.3)",
                      color: "#FF6B6B", fontSize: 11, cursor: "pointer",
                      fontFamily: "'DM Sans', sans-serif",
                    }}>Remove</button>
                  </div>
                  <div style={{
                    marginTop: 8, fontSize: 11, color: "rgba(255,255,255,0.35)",
                    fontFamily: "monospace",
                  }}>
                    {imageFile?.name} · {((imageFile?.size || 0) / 1024).toFixed(0)}KB
                  </div>
                </div>
              ) : (
                // Upload dropzone
                <div
                  onClick={() => imageInputRef.current?.click()}
                  style={{
                    border: "2px dashed rgba(255,255,255,0.12)",
                    borderRadius: 10, padding: "36px 20px", textAlign: "center",
                    cursor: "pointer", transition: "all 0.2s",
                    background: "rgba(255,255,255,0.02)",
                  }}
                  onMouseEnter={e => (e.currentTarget.style.borderColor = "rgba(200,240,75,0.3)")}
                  onMouseLeave={e => (e.currentTarget.style.borderColor = "rgba(255,255,255,0.12)")}
                >
                  <div style={{ fontSize: 28, marginBottom: 8 }}>📸</div>
                  <div style={{ fontSize: 13, color: "rgba(255,255,255,0.6)", marginBottom: 4 }}>
                    Click to upload product photo
                  </div>
                  <div style={{ fontSize: 11, color: "rgba(255,255,255,0.25)" }}>
                    JPG, PNG, WebP · Max 10MB
                  </div>
                </div>
              )}

              {/* Hidden file input */}
              <input
                ref={imageInputRef}
                type="file"
                accept="image/jpeg,image/png,image/webp"
                onChange={handleImageSelect}
              />
            </div>

            {/* Video upload */}
            <div>
              <label style={labelStyle}>PRODUCT VIDEO (OPTIONAL)</label>
              <div
                onClick={() => videoInputRef.current?.click()}
                style={{
                  border: "2px dashed rgba(255,255,255,0.08)",
                  borderRadius: 10, padding: "20px", textAlign: "center",
                  cursor: "pointer", transition: "all 0.2s",
                  background: "rgba(255,255,255,0.01)",
                  display: "flex", alignItems: "center", gap: 12, justifyContent: "center",
                }}
                onMouseEnter={e => (e.currentTarget.style.borderColor = "rgba(200,240,75,0.2)")}
                onMouseLeave={e => (e.currentTarget.style.borderColor = "rgba(255,255,255,0.08)")}
              >
                <span style={{ fontSize: 20 }}>🎬</span>
                <div style={{ textAlign: "left" }}>
                  <div style={{ fontSize: 13, color: videoFile ? "#C8F04B" : "rgba(255,255,255,0.5)" }}>
                    {videoFile ? videoFile.name : "Upload product video"}
                  </div>
                  <div style={{ fontSize: 11, color: "rgba(255,255,255,0.2)" }}>
                    MP4, MOV · Max 100MB · Video generation coming in Phase 3
                  </div>
                </div>
              </div>
              <input
                ref={videoInputRef}
                type="file"
                accept="video/mp4,video/quicktime,video/avi"
                onChange={handleVideoSelect}
              />
            </div>

            {!imageFile && !videoFile && (
              <div style={{
                marginTop: 16, padding: "10px 14px", borderRadius: 8,
                background: "rgba(255,255,255,0.03)",
                fontSize: 12, color: "rgba(255,255,255,0.3)", textAlign: "center",
              }}>
                No upload? No problem — our Creative Agent will generate images for you automatically.
              </div>
            )}
          </div>
        )}

        {/* Error */}
        {error && (
          <div style={{
            marginTop: 16, padding: "10px 14px", borderRadius: 8,
            background: "rgba(255,107,107,0.08)", border: "1px solid rgba(255,107,107,0.2)",
            fontSize: 13, color: "#FF6B6B",
          }}>{error}</div>
        )}

        {/* Navigation buttons */}
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: 28 }}>
          {step > 1 ? (
            <button onClick={() => setStep(s => s - 1)} style={{
              padding: "10px 20px", borderRadius: 8, cursor: "pointer",
              border: "1px solid rgba(255,255,255,0.1)", background: "transparent",
              color: "rgba(255,255,255,0.5)", fontSize: 13,
              fontFamily: "'DM Sans', sans-serif",
            }}>← Back</button>
          ) : <div />}

          {step < 4 ? (
            <button onClick={() => setStep(s => s + 1)} disabled={!canProceed()} style={{
              padding: "12px 28px", borderRadius: 8, cursor: canProceed() ? "pointer" : "default",
              background: canProceed() ? "#C8F04B" : "rgba(255,255,255,0.08)", border: "none",
              color: canProceed() ? "#0C0C0F" : "rgba(255,255,255,0.2)",
              fontSize: 13, fontWeight: 600, fontFamily: "'DM Sans', sans-serif", transition: "all 0.2s",
            }}>Continue →</button>
          ) : (
            <button onClick={handleSubmit} disabled={loading} style={{
              padding: "12px 28px", borderRadius: 8, cursor: loading ? "default" : "pointer",
              background: loading ? "rgba(255,255,255,0.08)" : "#C8F04B", border: "none",
              color: loading ? "rgba(255,255,255,0.3)" : "#0C0C0F",
              fontSize: 13, fontWeight: 700, fontFamily: "'DM Sans', sans-serif", transition: "all 0.2s",
            }}>
              {uploadingFiles ? "Uploading files..." : loading ? "Launching agents..." : "Launch campaign ⚡"}
            </button>
          )}
        </div>
      </div>

      <p style={{ marginTop: 16, fontSize: 11, color: "rgba(255,255,255,0.2)" }}>
        Your agents will be ready in under 60 seconds.
      </p>
    </div>
  );
}
