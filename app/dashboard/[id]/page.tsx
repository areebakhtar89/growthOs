"use client";
import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import {
  api, CampaignStatusResponse, CampaignStatus,
  STATUS_META, EmailVariant
} from "@/lib/api";

const AGENT_STEPS: CampaignStatus[] = [
  "planning", "researching", "creating",
  "awaiting_approval", "executing", "analyzing", "optimizing", "completed"
];

function StatusBadge({ status }: { status: CampaignStatus }) {
  const meta = STATUS_META[status];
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
        animation: ["planning","researching","creating","executing","analyzing","optimizing"].includes(status)
          ? "pulse 1.5s infinite" : "none",
      }} />
      <span style={{ fontSize: 11, color: meta.color, fontFamily: "monospace", letterSpacing: "0.05em" }}>
        {meta.label.toUpperCase()}
      </span>
    </div>
  );
}

function AgentTimeline({ status }: { status: CampaignStatus }) {
  const steps = [
    { id: "planning",   label: "Strategy",   agent: "Strategy Agent",    color: "#C8F04B" },
    { id: "creating",   label: "Content",    agent: "Content Agent",     color: "#FF9F43" },
    { id: "awaiting_approval", label: "Review", agent: "You",            color: "#F0EDE8" },
    { id: "executing",  label: "Execute",    agent: "Execution Agent",   color: "#A78BFA" },
    { id: "analyzing",  label: "Analyze",    agent: "Analytics Agent",   color: "#34D399" },
    { id: "optimizing", label: "Optimize",   agent: "Optimization Agent",color: "#F472B6" },
  ];

  const currentIdx = steps.findIndex(s => s.id === status);

  return (
    <div style={{ display: "flex", alignItems: "center", gap: 0, overflowX: "auto", padding: "4px 0" }}>
      {steps.map((step, i) => {
        const done = currentIdx > i;
        const active = currentIdx === i;
        return (
          <div key={step.id} style={{ display: "flex", alignItems: "center" }}>
            <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 4 }}>
              <div style={{
                width: 32, height: 32, borderRadius: "50%",
                border: `2px solid ${done ? step.color : active ? step.color : "rgba(255,255,255,0.1)"}`,
                background: done ? step.color : active ? `${step.color}20` : "transparent",
                display: "flex", alignItems: "center", justifyContent: "center",
                fontSize: 11, color: done ? "#0C0C0F" : active ? step.color : "rgba(255,255,255,0.2)",
                fontWeight: 700,
                animation: active ? "pulse 1.5s infinite" : "none",
                transition: "all 0.4s",
              }}>{done ? "✓" : i + 1}</div>
              <div style={{ fontSize: 9, color: active ? step.color : done ? "rgba(255,255,255,0.5)" : "rgba(255,255,255,0.2)", fontFamily: "monospace", whiteSpace: "nowrap" }}>
                {step.label}
              </div>
            </div>
            {i < steps.length - 1 && (
              <div style={{
                width: 40, height: 1, margin: "0 4px",
                background: done ? "rgba(255,255,255,0.2)" : "rgba(255,255,255,0.06)",
                marginBottom: 18, transition: "all 0.4s",
              }} />
            )}
          </div>
        );
      })}
    </div>
  );
}

function EmailCard({ variant, index }: { variant: EmailVariant; index: number }) {
  const [expanded, setExpanded] = useState(false);
  const labels = ["A", "B", "C"];
  const colors = ["#C8F04B", "#64FFDA", "#F472B6"];

  return (
    <div style={{
      border: `1px solid ${colors[index]}25`,
      borderRadius: 10, overflow: "hidden",
      background: "rgba(255,255,255,0.02)",
      marginBottom: 10,
    }}>
      <div
        onClick={() => setExpanded(!expanded)}
        style={{
          padding: "16px 18px", cursor: "pointer",
          display: "flex", justifyContent: "space-between", alignItems: "flex-start",
          gap: 12,
        }}
      >
        <div style={{ display: "flex", alignItems: "flex-start", gap: 12, flex: 1 }}>
          <div style={{
            width: 24, height: 24, borderRadius: 6,
            background: `${colors[index]}20`,
            border: `1px solid ${colors[index]}40`,
            display: "flex", alignItems: "center", justifyContent: "center",
            fontSize: 11, fontWeight: 700, color: colors[index],
            fontFamily: "monospace", flexShrink: 0,
          }}>{labels[index]}</div>
          <div>
            <div style={{ fontSize: 14, color: "#F0EDE8", marginBottom: 3, fontStyle: "italic" }}>
              "{variant.subject_line}"
            </div>
            <div style={{ fontSize: 11, color: "rgba(255,255,255,0.3)", fontFamily: "monospace" }}>
              {variant.angle_used}
            </div>
          </div>
        </div>
        <span style={{ fontSize: 10, color: "rgba(255,255,255,0.2)", flexShrink: 0 }}>
          {expanded ? "▲" : "▼"}
        </span>
      </div>

      {expanded && (
        <div style={{
          borderTop: `1px solid rgba(255,255,255,0.05)`,
          padding: "16px 18px",
        }}>
          <div style={{ fontSize: 11, color: "rgba(255,255,255,0.3)", fontFamily: "monospace", marginBottom: 8 }}>
            PREVIEW: {variant.preview_text}
          </div>
          <div style={{ fontSize: 11, color: "rgba(255,255,255,0.3)", fontFamily: "monospace", marginBottom: 8 }}>
            CTA: {variant.cta_text}
          </div>
          <div
            style={{
              fontSize: 12, color: "rgba(255,255,255,0.5)",
              lineHeight: 1.6, maxHeight: 200, overflowY: "auto",
              background: "rgba(0,0,0,0.2)", padding: 12, borderRadius: 6,
            }}
            dangerouslySetInnerHTML={{ __html: variant.body_html }}
          />
        </div>
      )}
    </div>
  );
}

export default function DashboardPage() {
  const params = useParams();
  const router = useRouter();
  const campaignId = params.id as string;

  const [campaign, setCampaign] = useState<CampaignStatusResponse | null>(null);
  const [approving, setApproving] = useState(false);
  const [tab, setTab] = useState<"strategy" | "content" | "analytics" | "optimization">("strategy");

  // Poll every 3 seconds
  useEffect(() => {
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
  }, [campaignId]);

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

  if (!campaign) {
    return (
      <div style={{
        minHeight: "100vh", background: "#0C0C0F",
        display: "flex", alignItems: "center", justifyContent: "center",
        color: "rgba(255,255,255,0.3)", fontFamily: "'DM Sans', sans-serif", fontSize: 14,
      }}>
        Loading campaign...
      </div>
    );
  }

  return (
    <div style={{ minHeight: "100vh", background: "#0C0C0F", color: "#F0EDE8", fontFamily: "'DM Sans', sans-serif" }}>
      <style>{`
        @keyframes pulse { 0%,100%{opacity:1} 50%{opacity:0.3} }
        @keyframes fadeUp { from{opacity:0;transform:translateY(10px)} to{opacity:1;transform:translateY(0)} }
      `}</style>

      {/* Nav */}
      <div style={{
        borderBottom: "1px solid rgba(255,255,255,0.06)",
        padding: "16px 32px",
        display: "flex", justifyContent: "space-between", alignItems: "center",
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
          <span style={{ color: "rgba(255,255,255,0.2)", fontSize: 14 }}>/</span>
          <span style={{ fontSize: 12, color: "rgba(255,255,255,0.4)", fontFamily: "monospace" }}>
            {campaignId.slice(0, 8)}...
          </span>
        </div>
        <StatusBadge status={campaign.status} />
      </div>

      <div style={{ maxWidth: 900, margin: "0 auto", padding: "36px 24px" }}>

        {/* Timeline */}
        <div style={{
          marginBottom: 32, padding: "24px 28px",
          border: "1px solid rgba(255,255,255,0.07)",
          borderRadius: 12, background: "rgba(255,255,255,0.02)",
        }}>
          <div style={{ fontSize: 10, letterSpacing: "0.15em", color: "rgba(255,255,255,0.25)", marginBottom: 16, fontFamily: "monospace" }}>
            AGENT PIPELINE
          </div>
          <AgentTimeline status={campaign.status} />

          {/* Running indicator */}
          {!["awaiting_approval", "completed", "failed"].includes(campaign.status) && (
            <div style={{
              marginTop: 16, fontSize: 12, color: "rgba(255,255,255,0.35)",
              fontFamily: "monospace", display: "flex", alignItems: "center", gap: 8,
            }}>
              <div style={{ width: 6, height: 6, borderRadius: "50%", background: "#C8F04B", animation: "pulse 1s infinite" }} />
              {STATUS_META[campaign.status].agent} is working...
            </div>
          )}

          {campaign.status === "failed" && campaign.error && (
            <div style={{
              marginTop: 12, padding: "10px 14px", borderRadius: 8,
              background: "rgba(255,107,107,0.08)", border: "1px solid rgba(255,107,107,0.2)",
              fontSize: 12, color: "#FF6B6B", fontFamily: "monospace",
            }}>
              Error: {campaign.error}
            </div>
          )}
        </div>

        {/* Approval CTA */}
        {campaign.status === "awaiting_approval" && (
          <div style={{
            marginBottom: 32, padding: "24px 28px",
            border: "1px solid rgba(200,240,75,0.3)",
            borderRadius: 12, background: "rgba(200,240,75,0.04)",
            display: "flex", justifyContent: "space-between", alignItems: "center", gap: 20,
            animation: "fadeUp 0.4s ease",
          }}>
            <div>
              <div style={{ fontSize: 15, fontWeight: 600, marginBottom: 4 }}>
                Your campaign is ready to review.
              </div>
              <div style={{ fontSize: 13, color: "rgba(255,255,255,0.45)" }}>
                Review the strategy and content below, then approve to launch.
              </div>
            </div>
            <button
              onClick={handleApprove}
              disabled={approving}
              style={{
                padding: "12px 28px", borderRadius: 8, whiteSpace: "nowrap",
                background: approving ? "rgba(255,255,255,0.1)" : "#C8F04B",
                border: "none",
                color: approving ? "rgba(255,255,255,0.3)" : "#0C0C0F",
                fontSize: 13, fontWeight: 700, cursor: approving ? "default" : "pointer",
                fontFamily: "'DM Sans', sans-serif",
              }}
            >
              {approving ? "Launching..." : "Approve & Launch ⚡"}
            </button>
          </div>
        )}

        {/* Tabs */}
        {(campaign.strategy || campaign.content || campaign.analytics || campaign.optimization) && (
          <>
            <div style={{
              display: "flex", gap: 4, marginBottom: 20,
              borderBottom: "1px solid rgba(255,255,255,0.07)", paddingBottom: 0,
            }}>
              {(["strategy", "content", "analytics", "optimization"] as const).map(t => {
                const available = campaign[t] !== null && campaign[t] !== undefined;
                return (
                  <button key={t} onClick={() => available && setTab(t)} style={{
                    padding: "8px 16px", border: "none", background: "transparent",
                    color: tab === t ? "#C8F04B" : available ? "rgba(255,255,255,0.4)" : "rgba(255,255,255,0.15)",
                    fontSize: 11, cursor: available ? "pointer" : "default",
                    letterSpacing: "0.08em", textTransform: "uppercase",
                    borderBottom: `2px solid ${tab === t ? "#C8F04B" : "transparent"}`,
                    marginBottom: -1, transition: "all 0.2s",
                    fontFamily: "'DM Sans', sans-serif",
                  }}>{t}</button>
                );
              })}
            </div>

            {/* Strategy Tab */}
            {tab === "strategy" && campaign.strategy && (
              <div style={{ animation: "fadeUp 0.3s ease" }}>
                <div style={{
                  padding: "24px", borderRadius: 12,
                  border: "1px solid rgba(200,240,75,0.15)",
                  background: "rgba(200,240,75,0.03)", marginBottom: 16,
                }}>
                  <div style={{ fontSize: 10, color: "#C8F04B", fontFamily: "monospace", letterSpacing: "0.1em", marginBottom: 8 }}>CAMPAIGN THEME</div>
                  <div style={{ fontSize: 20, fontFamily: "Georgia, serif", fontWeight: 300, marginBottom: 8, fontStyle: "italic" }}>
                    {campaign.strategy.campaign_theme}
                  </div>
                  <div style={{ fontSize: 13, color: "rgba(255,255,255,0.45)", lineHeight: 1.6 }}>
                    {campaign.strategy.strategy_rationale}
                  </div>
                </div>

                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
                  <div style={{ padding: 20, border: "1px solid rgba(255,255,255,0.07)", borderRadius: 10 }}>
                    <div style={{ fontSize: 10, color: "rgba(255,255,255,0.3)", fontFamily: "monospace", marginBottom: 12, letterSpacing: "0.1em" }}>MESSAGING PILLARS</div>
                    {campaign.strategy.messaging_pillars.map((p, i) => (
                      <div key={i} style={{ display: "flex", gap: 8, marginBottom: 8, fontSize: 13, color: "rgba(255,255,255,0.7)" }}>
                        <span style={{ color: "#C8F04B", flexShrink: 0 }}>◆</span> {p}
                      </div>
                    ))}
                  </div>

                  <div style={{ padding: 20, border: "1px solid rgba(255,255,255,0.07)", borderRadius: 10 }}>
                    <div style={{ fontSize: 10, color: "rgba(255,255,255,0.3)", fontFamily: "monospace", marginBottom: 12, letterSpacing: "0.1em" }}>BUDGET ALLOCATION</div>
                    {campaign.strategy.budget_allocation.map((b, i) => (
                      <div key={i} style={{ marginBottom: 10 }}>
                        <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4, fontSize: 12 }}>
                          <span style={{ color: "rgba(255,255,255,0.6)", textTransform: "capitalize" }}>{b.channel.replace("_", " ")}</span>
                          <span style={{ color: "#C8F04B", fontFamily: "monospace" }}>${b.estimated_spend}</span>
                        </div>
                        <div style={{ height: 4, borderRadius: 2, background: "rgba(255,255,255,0.07)" }}>
                          <div style={{ width: `${b.percentage}%`, height: "100%", borderRadius: 2, background: "#C8F04B", opacity: 0.7 }} />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {/* Content Tab */}
            {tab === "content" && campaign.content && (
              <div style={{ animation: "fadeUp 0.3s ease" }}>
                <div style={{ fontSize: 10, color: "rgba(255,255,255,0.3)", fontFamily: "monospace", marginBottom: 14, letterSpacing: "0.1em" }}>
                  EMAIL VARIANTS ({campaign.content.email_variants.length})
                </div>
                {campaign.content.email_variants.map((v, i) => (
                  <EmailCard key={v.variant_id} variant={v} index={i} />
                ))}

                {campaign.content.social_posts.length > 0 && (
                  <>
                    <div style={{ fontSize: 10, color: "rgba(255,255,255,0.3)", fontFamily: "monospace", marginBottom: 14, marginTop: 24, letterSpacing: "0.1em" }}>
                      SOCIAL POSTS ({campaign.content.social_posts.length})
                    </div>
                    {campaign.content.social_posts.map((post, i) => (
                      <div key={i} style={{
                        padding: 18, border: "1px solid rgba(255,255,255,0.07)",
                        borderRadius: 10, marginBottom: 10,
                        background: "rgba(255,255,255,0.02)",
                      }}>
                        <div style={{ fontSize: 10, color: "#64FFDA", fontFamily: "monospace", marginBottom: 8 }}>
                          {post.platform.toUpperCase().replace("_", " ")}
                        </div>
                        <div style={{ fontSize: 13, color: "rgba(255,255,255,0.7)", lineHeight: 1.6, marginBottom: 8 }}>{post.caption}</div>
                        <div style={{ fontSize: 11, color: "rgba(255,255,255,0.3)", fontFamily: "monospace" }}>
                          {post.hashtags.map(h => `#${h}`).join(" ")}
                        </div>
                      </div>
                    ))}
                  </>
                )}
              </div>
            )}

            {/* Analytics Tab */}
            {tab === "analytics" && campaign.analytics && (
              <div style={{ animation: "fadeUp 0.3s ease" }}>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 10, marginBottom: 16 }}>
                  {[
                    { label: "Open Rate", value: `${((campaign.analytics.email_metrics?.open_rate || 0) * 100).toFixed(1)}%`, color: "#C8F04B" },
                    { label: "Click Rate", value: `${((campaign.analytics.email_metrics?.click_rate || 0) * 100).toFixed(1)}%`, color: "#64FFDA" },
                    { label: "Revenue", value: `$${campaign.analytics.total_revenue.toLocaleString()}`, color: "#34D399" },
                    { label: "ROAS", value: `${campaign.analytics.roas.toFixed(2)}×`, color: "#FF9F43" },
                  ].map((s, i) => (
                    <div key={i} style={{ padding: 16, border: "1px solid rgba(255,255,255,0.07)", borderRadius: 10, textAlign: "center" }}>
                      <div style={{ fontSize: 24, fontFamily: "monospace", fontWeight: 700, color: s.color, marginBottom: 4 }}>{s.value}</div>
                      <div style={{ fontSize: 10, color: "rgba(255,255,255,0.3)", letterSpacing: "0.05em" }}>{s.label}</div>
                    </div>
                  ))}
                </div>

                <div style={{ padding: 20, border: "1px solid rgba(255,255,255,0.07)", borderRadius: 10 }}>
                  <div style={{ fontSize: 10, color: "rgba(255,255,255,0.3)", fontFamily: "monospace", marginBottom: 12, letterSpacing: "0.1em" }}>KEY INSIGHTS</div>
                  {campaign.analytics.insights.map((insight, i) => (
                    <div key={i} style={{ display: "flex", gap: 10, marginBottom: 8, fontSize: 13, color: "rgba(255,255,255,0.6)" }}>
                      <span style={{ color: "#34D399", flexShrink: 0 }}>◆</span> {insight}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Optimization Tab */}
            {tab === "optimization" && campaign.optimization && (
              <div style={{ animation: "fadeUp 0.3s ease" }}>
                <div style={{
                  padding: 20, border: "1px solid rgba(244,114,182,0.2)",
                  borderRadius: 10, background: "rgba(244,114,182,0.04)", marginBottom: 12,
                }}>
                  <div style={{ fontSize: 10, color: "#F472B6", fontFamily: "monospace", marginBottom: 10, letterSpacing: "0.1em" }}>NEXT CAMPAIGN BRIEF</div>
                  <div style={{ fontSize: 14, color: "rgba(255,255,255,0.7)", fontStyle: "italic", lineHeight: 1.6 }}>
                    "{campaign.optimization.next_campaign_brief}"
                  </div>
                </div>

                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
                  <div style={{ padding: 18, border: "1px solid rgba(52,211,153,0.15)", borderRadius: 10 }}>
                    <div style={{ fontSize: 10, color: "#34D399", fontFamily: "monospace", marginBottom: 12, letterSpacing: "0.1em" }}>WHAT WORKED</div>
                    {campaign.optimization.what_worked.map((w, i) => (
                      <div key={i} style={{ display: "flex", gap: 8, marginBottom: 6, fontSize: 12, color: "rgba(255,255,255,0.6)" }}>
                        <span style={{ color: "#34D399", flexShrink: 0 }}>✓</span> {w}
                      </div>
                    ))}
                  </div>
                  <div style={{ padding: 18, border: "1px solid rgba(255,107,107,0.15)", borderRadius: 10 }}>
                    <div style={{ fontSize: 10, color: "#FF6B6B", fontFamily: "monospace", marginBottom: 12, letterSpacing: "0.1em" }}>WHAT DIDN'T</div>
                    {campaign.optimization.what_didnt.map((w, i) => (
                      <div key={i} style={{ display: "flex", gap: 8, marginBottom: 6, fontSize: 12, color: "rgba(255,255,255,0.6)" }}>
                        <span style={{ color: "#FF6B6B", flexShrink: 0 }}>✕</span> {w}
                      </div>
                    ))}
                  </div>
                </div>

                <div style={{ marginTop: 12, textAlign: "right" }}>
                  <button
                    onClick={() => router.push("/onboarding")}
                    style={{
                      padding: "12px 24px", borderRadius: 8,
                      background: "#C8F04B", border: "none",
                      color: "#0C0C0F", fontSize: 13, fontWeight: 700,
                      cursor: "pointer", fontFamily: "'DM Sans', sans-serif",
                    }}
                  >Start Next Campaign →</button>
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
