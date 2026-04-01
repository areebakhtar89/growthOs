"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import {
  api,
  CampaignStatusResponse,
  CampaignStatus,
  STATUS_META,
  EmailVariant,
  GeneratedImage,
  CreativeIntent,
  CreativeAssets,
  resolveImageUrl,
} from "@/lib/api";

const BASE_URL =
  typeof window !== "undefined"
    ? process.env.NEXT_PUBLIC_BACKEND_URL || "http://localhost:8000"
    : "http://localhost:8000";

// ─── Status Badge ─────────────────────────────────────────────────────────────

function StatusBadge({ status }: { status: CampaignStatus }) {
  const meta = STATUS_META[status];
  const isRunning = [
    "planning","researching","creating",
    "generating_creative","executing","analyzing","optimizing",
  ].includes(status);

  return (
    <div style={{
      display: "inline-flex", alignItems: "center", gap: 8,
      padding: "5px 12px", borderRadius: 20,
      border: `1px solid ${meta.color}35`,
      background: `${meta.color}10`,
    }}>
      <div style={{
        width: 6, height: 6, borderRadius: "50%",
        background: meta.color,
        boxShadow: `0 0 6px ${meta.color}`,
        animation: isRunning ? "pulse 1.5s infinite" : "none",
      }} />
      <span style={{
        fontSize: 11, color: meta.color,
        fontFamily: "monospace", letterSpacing: "0.05em",
      }}>
        {meta.label.toUpperCase()}
      </span>
    </div>
  );
}

// ─── Agent Timeline ───────────────────────────────────────────────────────────

function AgentTimeline({ status }: { status: CampaignStatus }) {
  const steps = [
    { id: "planning",            label: "Strategy",  color: "#C8F04B" },
    { id: "creating",            label: "Content",   color: "#FF9F43" },
    { id: "generating_creative", label: "Creative",  color: "#F472B6" },
    { id: "awaiting_approval",   label: "Review",    color: "#F0EDE8" },
    { id: "executing",           label: "Execute",   color: "#A78BFA" },
    { id: "analyzing",           label: "Analyze",   color: "#34D399" },
    { id: "optimizing",          label: "Optimize",  color: "#F472B6" },
  ];
  const ORDER = steps.map((s) => s.id);
  const currentIdx = ORDER.indexOf(status);

  return (
    <div style={{ display: "flex", alignItems: "center", overflowX: "auto" }}>
      {steps.map((step, i) => {
        const done   = currentIdx > i;
        const active = currentIdx === i;
        return (
          <div key={step.id} style={{ display: "flex", alignItems: "center" }}>
            <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 4 }}>
              <div style={{
                width: 32, height: 32, borderRadius: "50%",
                border: `2px solid ${done || active ? step.color : "rgba(255,255,255,0.1)"}`,
                background: done ? step.color : active ? `${step.color}20` : "transparent",
                display: "flex", alignItems: "center", justifyContent: "center",
                fontSize: 11, fontWeight: 700,
                color: done ? "#0C0C0F" : active ? step.color : "rgba(255,255,255,0.2)",
                transition: "all 0.4s",
                animation: active ? "pulse 1.5s infinite" : "none",
              }}>
                {done ? "✓" : i + 1}
              </div>
              <div style={{
                fontSize: 9, whiteSpace: "nowrap", fontFamily: "monospace",
                color: active ? step.color : done ? "rgba(255,255,255,0.4)" : "rgba(255,255,255,0.15)",
              }}>
                {step.label}
              </div>
            </div>
            {i < steps.length - 1 && (
              <div style={{
                width: 36, height: 1, margin: "0 2px", marginBottom: 18,
                background: done ? "rgba(255,255,255,0.2)" : "rgba(255,255,255,0.06)",
                transition: "all 0.4s",
              }} />
            )}
          </div>
        );
      })}
    </div>
  );
}

// ─── Email Card ───────────────────────────────────────────────────────────────

function EmailCard({ variant, index }: { variant: EmailVariant; index: number }) {
  const [expanded, setExpanded] = useState(false);
  const colors = ["#C8F04B", "#64FFDA", "#F472B6"];
  const labels = ["A", "B", "C"];

  return (
    <div style={{
      border: `1px solid ${colors[index]}20`,
      borderRadius: 10, overflow: "hidden",
      marginBottom: 10, background: "rgba(255,255,255,0.02)",
    }}>
      <div
        onClick={() => setExpanded(!expanded)}
        style={{ padding: "14px 18px", cursor: "pointer", display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 12 }}
      >
        <div style={{ display: "flex", alignItems: "flex-start", gap: 10, flex: 1 }}>
          <div style={{
            width: 22, height: 22, borderRadius: 5, flexShrink: 0,
            background: `${colors[index]}18`, border: `1px solid ${colors[index]}40`,
            display: "flex", alignItems: "center", justifyContent: "center",
            fontSize: 10, fontWeight: 700, color: colors[index], fontFamily: "monospace",
          }}>{labels[index]}</div>
          <div>
            <div style={{ fontSize: 13, color: "#F0EDE8", marginBottom: 2, fontStyle: "italic" }}>
              "{variant.subject_line}"
            </div>
            <div style={{ fontSize: 10, color: "rgba(255,255,255,0.3)", fontFamily: "monospace" }}>
              {variant.angle_used}
            </div>
          </div>
        </div>
        <span style={{ fontSize: 10, color: "rgba(255,255,255,0.2)", flexShrink: 0 }}>
          {expanded ? "▲" : "▼"}
        </span>
      </div>
      {expanded && (
        <div style={{ borderTop: "1px solid rgba(255,255,255,0.05)", padding: "14px 18px" }}>
          <div style={{ fontSize: 11, color: "rgba(255,255,255,0.3)", fontFamily: "monospace", marginBottom: 6 }}>
            Preview: {variant.preview_text}
          </div>
          <div style={{ fontSize: 11, color: "rgba(255,255,255,0.3)", fontFamily: "monospace", marginBottom: 10 }}>
            CTA: {variant.cta_text}
          </div>
          <div
            style={{
              fontSize: 12, color: "rgba(255,255,255,0.5)", lineHeight: 1.6,
              maxHeight: 200, overflowY: "auto",
              background: "rgba(0,0,0,0.2)", padding: 10, borderRadius: 6,
            }}
            dangerouslySetInnerHTML={{ __html: variant.body_html }}
          />
        </div>
      )}
    </div>
  );
}

// ─── Creative Studio ──────────────────────────────────────────────────────────

function CreativeStudio({
  campaignId,
  creative,
  onIntentSelected,
}: {
  campaignId: string;
  creative: CreativeAssets;
  onIntentSelected: () => void;
}) {
  const [selectedIntent, setSelectedIntent]     = useState<CreativeIntent | null>(null);
  const [editInstruction, setEditInstruction]   = useState("");
  const [selectedImageUrl, setSelectedImageUrl] = useState<string>(
    creative.final_image_url || creative.generated_images[0]?.image_url || ""
  );
  const [submitting, setSubmitting] = useState(false);
  const [submitted, setSubmitted]   = useState(false);

  const hasUpload      = !!creative.uploaded_image_path;
  const hasGenerated   = creative.generated_images.length > 0;
  const isGenerating   = creative.generation_status === "generating";
  const isAwaitingIntent = creative.generation_status === "awaiting_intent";

  const INTENTS: {
    value: CreativeIntent;
    label: string;
    desc: string;
    showWhen: "always" | "upload_only";
  }[] = [
    { value: "use_as_is",     label: "Use my photo as-is",              desc: "No generation — use the uploaded photo directly",            showWhen: "upload_only" },
    { value: "use_as_base",   label: "Generate new using mine as base",  desc: "SDXL uses your photo as a style reference",                  showWhen: "upload_only" },
    { value: "edit_specific", label: "Edit something specific",          desc: "Tell us what to change — we'll regenerate with that in mind", showWhen: "always" },
    { value: "generate_new",  label: "Generate from scratch",            desc: "Ignore the upload — create something entirely new",           showWhen: "always" },
  ];

  const visibleIntents = INTENTS.filter(
    (i) => hasUpload || i.showWhen === "always"
  );

  const handleSubmitIntent = async () => {
    if (!selectedIntent) return;
    setSubmitting(true);
    try {
      await api.setCreativeIntent(campaignId, {
        intent: selectedIntent,
        edit_instruction: editInstruction || undefined,
        selected_image_url: selectedImageUrl || undefined,
      });
      setSubmitted(true);
      onIntentSelected();
    } catch (e) {
      console.error("Creative intent error:", e);
    } finally {
      setSubmitting(false);
    }
  };

  // ── Generating ────────────────────────────────────────────────────────
  if (isGenerating) {
    return (
      <div style={{ padding: 24, textAlign: "center" }}>
        <div style={{ fontSize: 28, marginBottom: 12 }}>🎨</div>
        <div style={{ fontSize: 14, color: "#F0EDE8", marginBottom: 6 }}>
          Generating your images...
        </div>
        <div style={{ fontSize: 12, color: "rgba(255,255,255,0.35)", marginBottom: 20 }}>
          SDXL is creating product images — this takes 15–30 seconds per image
        </div>
        <div style={{
          height: 6, borderRadius: 3,
          background: "rgba(255,255,255,0.07)", marginBottom: 8, overflow: "hidden",
        }}>
          <div style={{
            height: "100%", borderRadius: 3,
            background: "linear-gradient(90deg, #F472B6, #C8F04B)",
            width: `${creative.generation_progress}%`,
            transition: "width 0.5s ease",
          }} />
        </div>
        <div style={{ fontSize: 11, color: "rgba(255,255,255,0.3)", fontFamily: "monospace" }}>
          {creative.generation_progress}%
        </div>
      </div>
    );
  }

  // ── User uploaded, awaiting intent choice ────────────────────────────
  if (isAwaitingIntent && hasUpload && !submitted) {
    return (
      <div>
        <div style={{ marginBottom: 18 }}>
          <div style={{ fontSize: 10, color: "rgba(255,255,255,0.3)", fontFamily: "monospace", marginBottom: 8, letterSpacing: "0.1em" }}>
            YOUR UPLOADED PHOTO
          </div>
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={`${BASE_URL}/${creative.uploaded_image_path}`}
            alt="Uploaded product"
            style={{ width: "100%", maxHeight: 220, objectFit: "cover", borderRadius: 8, border: "1px solid rgba(255,255,255,0.1)" }}
          />
        </div>

        <div style={{ fontSize: 13, color: "rgba(255,255,255,0.55)", marginBottom: 12 }}>
          What would you like to do with this photo?
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 8, marginBottom: 16 }}>
          {visibleIntents.map((intent) => (
            <button
              key={intent.value}
              onClick={() => setSelectedIntent(intent.value)}
              style={{
                padding: "12px 14px", borderRadius: 8,
                textAlign: "left", cursor: "pointer",
                border: `1px solid ${selectedIntent === intent.value ? "#C8F04B" : "rgba(255,255,255,0.08)"}`,
                background: selectedIntent === intent.value ? "rgba(200,240,75,0.07)" : "transparent",
                fontFamily: "'DM Sans', sans-serif", transition: "all 0.2s",
              }}
            >
              <div style={{ fontSize: 13, color: selectedIntent === intent.value ? "#F0EDE8" : "rgba(255,255,255,0.6)", marginBottom: 2 }}>
                {intent.label}
              </div>
              <div style={{ fontSize: 11, color: "rgba(255,255,255,0.3)" }}>{intent.desc}</div>
            </button>
          ))}
        </div>

        {selectedIntent === "edit_specific" && (
          <div style={{ marginBottom: 14 }}>
            <label style={{ fontSize: 11, color: "rgba(255,255,255,0.4)", display: "block", marginBottom: 6, letterSpacing: "0.05em" }}>
              WHAT SHOULD WE CHANGE?
            </label>
            <textarea
              placeholder="e.g. Make the background clean white, add soft natural lighting..."
              value={editInstruction}
              onChange={(e) => setEditInstruction(e.target.value)}
              rows={2}
              style={{
                width: "100%", padding: "10px 12px", borderRadius: 7, resize: "none",
                background: "rgba(255,255,255,0.04)", border: "1px solid rgba(255,255,255,0.1)",
                color: "#F0EDE8", fontSize: 13, outline: "none",
                fontFamily: "'DM Sans', sans-serif", boxSizing: "border-box",
              }}
            />
          </div>
        )}

        <button
          onClick={handleSubmitIntent}
          disabled={
            !selectedIntent ||
            submitting ||
            (selectedIntent === "edit_specific" && !editInstruction)
          }
          style={{
            width: "100%", padding: "12px", borderRadius: 8, cursor: "pointer",
            background: selectedIntent && !submitting ? "#C8F04B" : "rgba(255,255,255,0.07)",
            border: "none",
            color: selectedIntent && !submitting ? "#0C0C0F" : "rgba(255,255,255,0.2)",
            fontSize: 13, fontWeight: 600,
            fontFamily: "'DM Sans', sans-serif", transition: "all 0.2s",
          }}
        >
          {submitting ? "Starting generation..." : "Confirm →"}
        </button>
      </div>
    );
  }

  // ── Show generated images ─────────────────────────────────────────────
  if (hasGenerated) {
    const colors = ["#C8F04B", "#64FFDA", "#F472B6"];
    return (
      <div>
        <div style={{ fontSize: 10, color: "rgba(255,255,255,0.3)", fontFamily: "monospace", marginBottom: 12, letterSpacing: "0.1em" }}>
          {creative.generated_images.length} IMAGES GENERATED — CLICK TO SELECT
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 10, marginBottom: 14 }}>
          {creative.generated_images.map((img, i) => {
            const isSelected = selectedImageUrl === img.image_url;
            return (
              <div
                key={img.image_id}
                onClick={() => setSelectedImageUrl(img.image_url)}
                style={{
                  borderRadius: 8, overflow: "hidden", cursor: "pointer",
                  border: `2px solid ${isSelected ? colors[i] : "rgba(255,255,255,0.08)"}`,
                  transition: "all 0.2s", position: "relative",
                }}
              >
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={resolveImageUrl(img.image_url)}
                  alt={`Variant ${img.variant_label}`}
                  style={{ width: "100%", height: 120, objectFit: "cover", display: "block" }}
                />
                <div style={{
                  position: "absolute", top: 6, left: 6,
                  background: isSelected ? colors[i] : "rgba(0,0,0,0.6)",
                  color: isSelected ? "#000" : "#fff",
                  fontSize: 9, fontWeight: 700, padding: "2px 7px",
                  borderRadius: 4, fontFamily: "monospace",
                }}>
                  {img.variant_label}
                </div>
                {isSelected && (
                  <div style={{
                    position: "absolute", bottom: 0, left: 0, right: 0,
                    background: `${colors[i]}90`, padding: "3px 0",
                    textAlign: "center", fontSize: 9, color: "#000",
                    fontFamily: "monospace", fontWeight: 700,
                  }}>SELECTED</div>
                )}
              </div>
            );
          })}
        </div>

        {/* Prompt used */}
        {selectedImageUrl && (
          <div style={{
            padding: "8px 12px", borderRadius: 6,
            background: "rgba(255,255,255,0.02)", border: "1px solid rgba(255,255,255,0.06)",
            fontSize: 10, color: "rgba(255,255,255,0.25)", fontFamily: "monospace",
            marginBottom: 12, lineHeight: 1.5,
          }}>
            <span style={{ color: "rgba(255,255,255,0.4)" }}>Prompt: </span>
            {creative.generated_images
              .find((img) => img.image_url === selectedImageUrl)
              ?.prompt_used?.slice(0, 120)}
            ...
          </div>
        )}

        {!submitted && (
          <button
            onClick={async () => {
              setSubmitting(true);
              try {
                await api.setCreativeIntent(campaignId, {
                  intent: "generate_new",
                  selected_image_url: selectedImageUrl || undefined,
                });
                setSubmitted(true);
                onIntentSelected();
              } catch (e) {
                console.error(e);
              } finally {
                setSubmitting(false);
              }
            }}
            style={{
              padding: "8px 14px", borderRadius: 6, cursor: "pointer",
              border: "1px solid rgba(255,255,255,0.1)", background: "transparent",
              color: "rgba(255,255,255,0.4)", fontSize: 11,
              fontFamily: "'DM Sans', sans-serif",
            }}
          >
            ↺ Regenerate all
          </button>
        )}
      </div>
    );
  }

  // ── Fallback ──────────────────────────────────────────────────────────
  return (
    <div style={{ padding: 20, textAlign: "center" }}>
      <div style={{ fontSize: 13, color: "rgba(255,255,255,0.3)" }}>
        {creative.generation_error
          ? `Image generation failed: ${creative.generation_error}`
          : "Images will appear here once generated."}
      </div>
    </div>
  );
}

// ─── Main Dashboard ───────────────────────────────────────────────────────────

export default function DashboardPage() {
  const params     = useParams();
  const router     = useRouter();

  // ── FIX 1: Don't derive campaignId until params is ready ──────────────
  // useParams() can return null or an object with undefined values during
  // the initial server render. We guard against this with a mounted flag.
  const [mounted, setMounted]       = useState(false);
  const [campaign, setCampaign]     = useState<CampaignStatusResponse | null>(null);
  const [approving, setApproving]   = useState(false);
  const [tab, setTab]               = useState<
    "strategy" | "content" | "creative" | "analytics" | "optimization"
  >("strategy");

  // ── FIX 2: Mark as mounted after first client render ─────────────────
  // This suppresses the hydration mismatch — the server renders a loading
  // state, the client takes over after mount and starts polling.
  useEffect(() => {
    setMounted(true);
  }, []);

  // ── FIX 3: Only start polling after mounted AND params.id is a string ─
  useEffect(() => {
    if (!mounted) return;

    const campaignId = params?.id as string | undefined;
    if (!campaignId || campaignId === "undefined") return;

    const poll = async () => {
      try {
        const data = await api.getCampaign(campaignId);
        setCampaign(data);
        if (["completed", "failed"].includes(data.status)) {
          clearInterval(interval);
        }
      } catch (e) {
        console.error("Poll error:", e);
      }
    };

    poll();
    const interval = setInterval(poll, 3000);
    return () => clearInterval(interval);
  }, [mounted, params?.id]);

  // Auto-switch to creative tab when creative assets appear
  useEffect(() => {
    if (campaign?.status === "awaiting_approval" && campaign.creative) {
      setTab("creative");
    }
  }, [campaign?.status, campaign?.creative]);

  // ── FIX 4: Show a consistent loading state during SSR and pre-mount ───
  // Both server and client render this initially — no mismatch.
  if (!mounted || !campaign) {
    return (
      <div style={{
        minHeight: "100vh", background: "#0C0C0F",
        display: "flex", alignItems: "center", justifyContent: "center",
        color: "rgba(255,255,255,0.3)", fontFamily: "monospace", fontSize: 13,
      }}>
        Loading campaign...
      </div>
    );
  }

  const campaignId     = params?.id as string;
  const isApprovalReady = campaign.status === "awaiting_approval";
  const hasContent      = !!campaign.strategy;

  const handleApprove = async () => {
    setApproving(true);
    try {
      await api.approveCampaign(campaignId);
    } catch (e) {
      console.error("Approve error:", e);
    } finally {
      setApproving(false);
    }
  };

  return (
    <div style={{ minHeight: "100vh", background: "#0C0C0F", color: "#F0EDE8", fontFamily: "'DM Sans', sans-serif" }}>
      <style>{`
        @keyframes pulse { 0%,100%{opacity:1} 50%{opacity:0.3} }
        @keyframes fadeUp { from{opacity:0;transform:translateY(8px)} to{opacity:1;transform:translateY(0)} }
        * { box-sizing: border-box; }
      `}</style>

      {/* Nav */}
      <div style={{
        borderBottom: "1px solid rgba(255,255,255,0.06)",
        padding: "14px 28px", display: "flex",
        justifyContent: "space-between", alignItems: "center",
        background: "rgba(12,12,15,0.95)", backdropFilter: "blur(20px)",
        position: "sticky", top: 0, zIndex: 10,
      }}>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <div style={{
            width: 24, height: 24, borderRadius: 5, background: "#C8F04B",
            display: "flex", alignItems: "center", justifyContent: "center",
            fontSize: 11, fontWeight: 700, color: "#0C0C0F",
          }}>G</div>
          <span style={{ fontSize: 14, fontWeight: 500 }}>GrowthOS</span>
          <span style={{ color: "rgba(255,255,255,0.2)" }}>/</span>
          <span style={{ fontSize: 11, color: "rgba(255,255,255,0.35)", fontFamily: "monospace" }}>
            {campaignId?.slice(0, 8)}...
          </span>
        </div>
        <StatusBadge status={campaign.status} />
      </div>

      <div style={{ maxWidth: 900, margin: "0 auto", padding: "28px 20px" }}>

        {/* Timeline */}
        <div style={{
          marginBottom: 20, padding: "18px 22px",
          border: "1px solid rgba(255,255,255,0.07)",
          borderRadius: 12, background: "rgba(255,255,255,0.02)",
        }}>
          <div style={{ fontSize: 10, color: "rgba(255,255,255,0.25)", fontFamily: "monospace", marginBottom: 14, letterSpacing: "0.1em" }}>
            AGENT PIPELINE
          </div>
          <AgentTimeline status={campaign.status} />

          {!["awaiting_approval","completed","failed"].includes(campaign.status) && (
            <div style={{
              marginTop: 14, fontSize: 11, color: "rgba(255,255,255,0.3)",
              fontFamily: "monospace", display: "flex", alignItems: "center", gap: 8,
            }}>
              <div style={{ width: 6, height: 6, borderRadius: "50%", background: "#C8F04B", animation: "pulse 1s infinite" }} />
              {STATUS_META[campaign.status].agent} is working...
            </div>
          )}

          {campaign.error && (
            <div style={{
              marginTop: 10, padding: "8px 12px", borderRadius: 6,
              background: "rgba(255,107,107,0.08)", border: "1px solid rgba(255,107,107,0.2)",
              fontSize: 12, color: "#FF6B6B", fontFamily: "monospace",
            }}>
              Error: {campaign.error}
            </div>
          )}
        </div>

        {/* Approval CTA */}
        {isApprovalReady && (
          <div style={{
            marginBottom: 20, padding: "18px 22px",
            border: "1px solid rgba(200,240,75,0.3)", borderRadius: 12,
            background: "rgba(200,240,75,0.04)",
            display: "flex", justifyContent: "space-between",
            alignItems: "center", gap: 20,
            animation: "fadeUp 0.4s ease",
          }}>
            <div>
              <div style={{ fontSize: 15, fontWeight: 600, marginBottom: 3 }}>
                Your campaign is ready to review.
              </div>
              <div style={{ fontSize: 12, color: "rgba(255,255,255,0.4)" }}>
                Check strategy, content, and creative — then approve to launch.
              </div>
            </div>
            <button
              onClick={handleApprove}
              disabled={approving}
              style={{
                padding: "11px 22px", borderRadius: 8, whiteSpace: "nowrap",
                background: approving ? "rgba(255,255,255,0.08)" : "#C8F04B",
                border: "none",
                color: approving ? "rgba(255,255,255,0.3)" : "#0C0C0F",
                fontSize: 13, fontWeight: 700,
                cursor: approving ? "default" : "pointer",
                fontFamily: "'DM Sans', sans-serif",
              }}
            >
              {approving ? "Launching..." : "Approve & Launch ⚡"}
            </button>
          </div>
        )}

        {/* Tabs */}
        {hasContent && (
          <>
            <div style={{
              display: "flex", gap: 0, marginBottom: 18,
              borderBottom: "1px solid rgba(255,255,255,0.07)",
            }}>
              {(["strategy","content","creative","analytics","optimization"] as const).map((t) => {
                const available =
                  t === "strategy"     ? !!campaign.strategy     :
                  t === "content"      ? !!campaign.content       :
                  t === "creative"     ? !!campaign.creative      :
                  t === "analytics"    ? !!campaign.analytics     :
                  !!campaign.optimization;

                const label = t === "creative" && campaign.creative?.generation_status === "generating"
                  ? "Creative ●"
                  : t.charAt(0).toUpperCase() + t.slice(1);

                return (
                  <button
                    key={t}
                    onClick={() => available && setTab(t)}
                    style={{
                      padding: "8px 14px", border: "none", background: "transparent",
                      color: tab === t ? "#C8F04B" : available ? "rgba(255,255,255,0.4)" : "rgba(255,255,255,0.15)",
                      fontSize: 11, cursor: available ? "pointer" : "default",
                      letterSpacing: "0.08em", textTransform: "uppercase",
                      borderBottom: `2px solid ${tab === t ? "#C8F04B" : "transparent"}`,
                      marginBottom: -1, transition: "all 0.2s",
                      fontFamily: "'DM Sans', sans-serif",
                    }}
                  >
                    {label}
                  </button>
                );
              })}
            </div>

            {/* Strategy */}
            {tab === "strategy" && campaign.strategy && (
              <div style={{ animation: "fadeUp 0.3s ease" }}>
                <div style={{
                  padding: "18px 22px", borderRadius: 10, marginBottom: 12,
                  border: "1px solid rgba(200,240,75,0.15)",
                  background: "rgba(200,240,75,0.03)",
                }}>
                  <div style={{ fontSize: 10, color: "#C8F04B", fontFamily: "monospace", marginBottom: 6, letterSpacing: "0.1em" }}>
                    CAMPAIGN THEME
                  </div>
                  <div style={{ fontSize: 20, fontFamily: "Georgia,serif", fontWeight: 300, fontStyle: "italic", marginBottom: 8 }}>
                    {campaign.strategy.campaign_theme}
                  </div>
                  <div style={{ fontSize: 13, color: "rgba(255,255,255,0.45)", lineHeight: 1.6 }}>
                    {campaign.strategy.strategy_rationale}
                  </div>
                </div>

                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
                  <div style={{ padding: 16, border: "1px solid rgba(255,255,255,0.07)", borderRadius: 10 }}>
                    <div style={{ fontSize: 10, color: "rgba(255,255,255,0.3)", fontFamily: "monospace", marginBottom: 10, letterSpacing: "0.1em" }}>
                      MESSAGING PILLARS
                    </div>
                    {campaign.strategy.messaging_pillars.map((p, i) => (
                      <div key={i} style={{ display: "flex", gap: 8, marginBottom: 7, fontSize: 12, color: "rgba(255,255,255,0.65)" }}>
                        <span style={{ color: "#C8F04B", flexShrink: 0 }}>◆</span> {p}
                      </div>
                    ))}
                  </div>
                  <div style={{ padding: 16, border: "1px solid rgba(255,255,255,0.07)", borderRadius: 10 }}>
                    <div style={{ fontSize: 10, color: "rgba(255,255,255,0.3)", fontFamily: "monospace", marginBottom: 10, letterSpacing: "0.1em" }}>
                      BUDGET ALLOCATION
                    </div>
                    {campaign.strategy.budget_allocation.map((b, i) => (
                      <div key={i} style={{ marginBottom: 10 }}>
                        <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4, fontSize: 11 }}>
                          <span style={{ color: "rgba(255,255,255,0.55)", textTransform: "capitalize" }}>
                            {b.channel.replace("_", " ")}
                          </span>
                          <span style={{ color: "#C8F04B", fontFamily: "monospace" }}>${b.estimated_spend}</span>
                        </div>
                        <div style={{ height: 4, borderRadius: 2, background: "rgba(255,255,255,0.06)" }}>
                          <div style={{ width: `${b.percentage}%`, height: "100%", borderRadius: 2, background: "#C8F04B", opacity: 0.7 }} />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {/* Content */}
            {tab === "content" && campaign.content && (
              <div style={{ animation: "fadeUp 0.3s ease" }}>
                <div style={{ fontSize: 10, color: "rgba(255,255,255,0.3)", fontFamily: "monospace", marginBottom: 12, letterSpacing: "0.1em" }}>
                  EMAIL VARIANTS ({campaign.content.email_variants.length})
                </div>
                {campaign.content.email_variants.map((v, i) => (
                  <EmailCard key={v.variant_id} variant={v} index={i} />
                ))}
                {campaign.content.social_posts.length > 0 && (
                  <>
                    <div style={{ fontSize: 10, color: "rgba(255,255,255,0.3)", fontFamily: "monospace", marginTop: 20, marginBottom: 12, letterSpacing: "0.1em" }}>
                      SOCIAL POSTS ({campaign.content.social_posts.length})
                    </div>
                    {campaign.content.social_posts.map((post, i) => (
                      <div key={i} style={{
                        padding: 14, border: "1px solid rgba(255,255,255,0.07)",
                        borderRadius: 10, marginBottom: 10,
                        background: "rgba(255,255,255,0.02)",
                      }}>
                        <div style={{ fontSize: 10, color: "#64FFDA", fontFamily: "monospace", marginBottom: 6 }}>
                          {post.platform.toUpperCase().replace("_", " ")}
                        </div>
                        <div style={{ fontSize: 13, color: "rgba(255,255,255,0.7)", lineHeight: 1.6, marginBottom: 6 }}>
                          {post.caption}
                        </div>
                        <div style={{ fontSize: 10, color: "rgba(255,255,255,0.25)", fontFamily: "monospace" }}>
                          {post.hashtags.map((h) => `#${h}`).join(" ")}
                        </div>
                      </div>
                    ))}
                  </>
                )}
              </div>
            )}

            {/* Creative */}
            {tab === "creative" && campaign.creative && (
              <div style={{ animation: "fadeUp 0.3s ease" }}>
                <div style={{ fontSize: 10, color: "rgba(255,255,255,0.3)", fontFamily: "monospace", marginBottom: 14, letterSpacing: "0.1em" }}>
                  CREATIVE ASSETS
                </div>
                <div style={{
                  padding: 20, border: "1px solid rgba(244,114,182,0.15)",
                  borderRadius: 12, background: "rgba(244,114,182,0.03)",
                }}>
                  <CreativeStudio
                    campaignId={campaignId}
                    creative={campaign.creative}
                    onIntentSelected={() => {}}
                  />
                </div>
              </div>
            )}

            {/* Analytics */}
            {tab === "analytics" && campaign.analytics && (
              <div style={{ animation: "fadeUp 0.3s ease" }}>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 10, marginBottom: 12 }}>
                  {[
                    { label: "Open Rate",  value: `${((campaign.analytics.email_metrics?.open_rate || 0) * 100).toFixed(1)}%`, color: "#C8F04B" },
                    { label: "Click Rate", value: `${((campaign.analytics.email_metrics?.click_rate || 0) * 100).toFixed(1)}%`, color: "#64FFDA" },
                    { label: "Revenue",    value: `$${campaign.analytics.total_revenue.toLocaleString()}`,                       color: "#34D399" },
                    { label: "ROAS",       value: `${campaign.analytics.roas.toFixed(2)}×`,                                    color: "#FF9F43" },
                  ].map((s, i) => (
                    <div key={i} style={{ padding: 14, border: "1px solid rgba(255,255,255,0.07)", borderRadius: 10, textAlign: "center" }}>
                      <div style={{ fontSize: 22, fontFamily: "monospace", fontWeight: 700, color: s.color, marginBottom: 4 }}>{s.value}</div>
                      <div style={{ fontSize: 9, color: "rgba(255,255,255,0.3)", letterSpacing: "0.05em" }}>{s.label}</div>
                    </div>
                  ))}
                </div>
                <div style={{ padding: 16, border: "1px solid rgba(255,255,255,0.07)", borderRadius: 10 }}>
                  <div style={{ fontSize: 10, color: "rgba(255,255,255,0.3)", fontFamily: "monospace", marginBottom: 10, letterSpacing: "0.1em" }}>KEY INSIGHTS</div>
                  {campaign.analytics.insights.map((ins, i) => (
                    <div key={i} style={{ display: "flex", gap: 8, marginBottom: 7, fontSize: 12, color: "rgba(255,255,255,0.6)" }}>
                      <span style={{ color: "#34D399", flexShrink: 0 }}>◆</span> {ins}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Optimization */}
            {tab === "optimization" && campaign.optimization && (
              <div style={{ animation: "fadeUp 0.3s ease" }}>
                <div style={{
                  padding: 16, border: "1px solid rgba(244,114,182,0.2)",
                  borderRadius: 10, background: "rgba(244,114,182,0.04)", marginBottom: 12,
                }}>
                  <div style={{ fontSize: 10, color: "#F472B6", fontFamily: "monospace", marginBottom: 8, letterSpacing: "0.1em" }}>
                    NEXT CAMPAIGN BRIEF
                  </div>
                  <div style={{ fontSize: 14, color: "rgba(255,255,255,0.7)", fontStyle: "italic", lineHeight: 1.6 }}>
                    "{campaign.optimization.next_campaign_brief}"
                  </div>
                </div>
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12, marginBottom: 16 }}>
                  <div style={{ padding: 14, border: "1px solid rgba(52,211,153,0.15)", borderRadius: 10 }}>
                    <div style={{ fontSize: 10, color: "#34D399", fontFamily: "monospace", marginBottom: 10, letterSpacing: "0.1em" }}>WHAT WORKED</div>
                    {campaign.optimization.what_worked.map((w, i) => (
                      <div key={i} style={{ display: "flex", gap: 8, marginBottom: 6, fontSize: 12, color: "rgba(255,255,255,0.6)" }}>
                        <span style={{ color: "#34D399" }}>✓</span> {w}
                      </div>
                    ))}
                  </div>
                  <div style={{ padding: 14, border: "1px solid rgba(255,107,107,0.15)", borderRadius: 10 }}>
                    <div style={{ fontSize: 10, color: "#FF6B6B", fontFamily: "monospace", marginBottom: 10, letterSpacing: "0.1em" }}>WHAT DIDN'T</div>
                    {campaign.optimization.what_didnt.map((w, i) => (
                      <div key={i} style={{ display: "flex", gap: 8, marginBottom: 6, fontSize: 12, color: "rgba(255,255,255,0.6)" }}>
                        <span style={{ color: "#FF6B6B" }}>✕</span> {w}
                      </div>
                    ))}
                  </div>
                </div>
                <div style={{ textAlign: "right" }}>
                  <button
                    onClick={() => router.push("/onboarding")}
                    style={{
                      padding: "11px 22px", borderRadius: 8,
                      background: "#C8F04B", border: "none",
                      color: "#0C0C0F", fontSize: 13, fontWeight: 700,
                      cursor: "pointer", fontFamily: "'DM Sans', sans-serif",
                    }}
                  >
                    Start Next Campaign →
                  </button>
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
