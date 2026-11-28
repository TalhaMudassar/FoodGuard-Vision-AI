"use client";

import { useState } from "react";
import BuyCreditsBanner from "@/components/common/BuyCreditsBanner";

export default function AboutPage() {
  const [copied, setCopied] = useState(false);

  const handleCopyEmail = () => {
    navigator.clipboard.writeText("talhamudassar200@gmail.com");
    setCopied(true);
    setTimeout(() => setCopied(false), 2500);
  };

  return (
    <div style={{ background: "#f8fafc", minHeight: "100vh" }}>
      {/* 1. Institutional Hero Header Banner */}
      <section
        style={{
          position: "relative",
          background: "linear-gradient(135deg, #073a1c 0%, #0b4f26 45%, #116934 100%)",
          borderBottom: "3px solid #d97706",
          boxShadow: "0 10px 25px -5px rgba(11, 79, 38, 0.25)",
          padding: "3.5rem 1.5rem 3.25rem 1.5rem",
          color: "#ffffff",
          overflow: "hidden",
        }}
      >
        <div
          aria-hidden="true"
          style={{
            position: "absolute",
            top: "-25%",
            right: "-10%",
            width: "420px",
            height: "420px",
            borderRadius: "50%",
            background: "radial-gradient(circle, rgba(217, 119, 6, 0.15) 0%, rgba(11, 79, 38, 0) 70%)",
            pointerEvents: "none",
          }}
        />

        <div className="container" style={{ position: "relative", zIndex: 1, textAlign: "center", maxWidth: "880px" }}>
          <div style={{ marginBottom: "0.85rem" }}>
            <span
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: "0.5rem",
                background: "rgba(255, 255, 255, 0.12)",
                border: "1px solid rgba(217, 119, 6, 0.6)",
                color: "#fef08a",
                fontWeight: 700,
                fontSize: "0.82rem",
                letterSpacing: "0.06em",
                padding: "0.35rem 1rem",
                borderRadius: "9999px",
                backdropFilter: "blur(6px)",
              }}
            >
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#fef08a" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
              </svg>
              <span>PUBLIC DIGITAL UTILITY &bull; PUNJAB</span>
            </span>
          </div>

          <h1
            style={{
              fontSize: "clamp(2.3rem, 5vw, 3.2rem)",
              fontWeight: 800,
              color: "#ffffff",
              marginBottom: "0.75rem",
              letterSpacing: "-0.03em",
              lineHeight: 1.15,
            }}
          >
            About FoodGuard Punjab
          </h1>

          <p
            style={{
              fontSize: "1.08rem",
              color: "rgba(255, 255, 255, 0.9)",
              maxWidth: "720px",
              margin: "0 auto 2rem auto",
              lineHeight: 1.65,
              fontWeight: 400,
            }}
          >
            Empowering households, retailers, and public health across all 36 Punjab districts through dual AI-powered food identification and live government price transparency.
          </p>

          {/* Quick Metrics Bar */}
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))",
              gap: "1rem",
              maxWidth: "700px",
              margin: "0 auto",
            }}
          >
            <div
              style={{
                background: "rgba(255, 255, 255, 0.1)",
                border: "1px solid rgba(255, 255, 255, 0.15)",
                borderRadius: "12px",
                padding: "0.9rem 1rem",
                backdropFilter: "blur(4px)",
              }}
            >
              <div style={{ fontSize: "1.6rem", fontWeight: 800, color: "#fef08a" }}>36 Districts</div>
              <div style={{ fontSize: "0.8rem", color: "#d1fae5", fontWeight: 500 }}>Punjab-Wide Mandi Coverage</div>
            </div>
            <div
              style={{
                background: "rgba(255, 255, 255, 0.1)",
                border: "1px solid rgba(255, 255, 255, 0.15)",
                borderRadius: "12px",
                padding: "0.9rem 1rem",
                backdropFilter: "blur(4px)",
              }}
            >
              <div style={{ fontSize: "1.6rem", fontWeight: 800, color: "#fef08a" }}>2 Authorities</div>
              <div style={{ fontSize: "0.8rem", color: "#d1fae5", fontWeight: 500 }}>PSBA &amp; AMIS Official Feeds</div>
            </div>
            <div
              style={{
                background: "rgba(255, 255, 255, 0.1)",
                border: "1px solid rgba(255, 255, 255, 0.15)",
                borderRadius: "12px",
                padding: "0.9rem 1rem",
                backdropFilter: "blur(4px)",
              }}
            >
              <div style={{ fontSize: "1.6rem", fontWeight: 800, color: "#fef08a" }}>100% Free</div>
              <div style={{ fontSize: "0.8rem", color: "#d1fae5", fontWeight: 500 }}>Public Consumer Access</div>
            </div>
          </div>
        </div>
      </section>

      {/* 2. Main Narrative & Pillars */}
      <div className="container" style={{ maxWidth: "1020px", paddingTop: "3.5rem", paddingBottom: "4.5rem" }}>
        <div style={{ display: "flex", flexDirection: "column", gap: "2rem", marginBottom: "3.5rem" }}>
          
          {/* Pillar 1: AMIS Official Integration */}
          <div
            className="pix-card"
            style={{
              padding: "2.25rem 2rem",
              background: "#ffffff",
              border: "1px solid var(--border-light)",
              borderRadius: "16px",
              boxShadow: "0 4px 15px -3px rgba(15, 23, 42, 0.04)",
            }}
          >
            <div style={{ display: "flex", alignItems: "flex-start", gap: "1rem", marginBottom: "1.25rem" }}>
              <div
                style={{
                  width: "44px",
                  height: "44px",
                  borderRadius: "12px",
                  background: "#eff6ff",
                  border: "1px solid #bfdbfe",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  fontWeight: 800,
                  color: "#1e40af",
                  fontSize: "1.1rem",
                  flexShrink: 0,
                }}
              >
                01
              </div>
              <div>
                <span
                  style={{
                    fontSize: "0.75rem",
                    fontWeight: 700,
                    color: "#1e40af",
                    textTransform: "uppercase",
                    letterSpacing: "0.06em",
                  }}
                >
                  AGRICULTURE MARKETING &amp; INFORMATION SERVICE
                </span>
                <h2 style={{ fontSize: "1.5rem", fontWeight: 800, color: "var(--text-main)", marginTop: "0.2rem" }}>
                  AMIS Punjab (amis.pk)
                </h2>
              </div>
            </div>

            <p style={{ fontSize: "0.96rem", lineHeight: 1.7, color: "var(--text-body)", marginBottom: "1rem" }}>
              The <strong>Agriculture Marketing Information Service (AMIS)</strong> operates under the <strong>Directorate of Agriculture (Economics &amp; Marketing), Government of Punjab</strong>. It serves as the primary market intelligence backbone for the <strong>Punjab Agricultural Marketing Regulatory Authority (PAMRA)</strong>.
            </p>
            <p style={{ fontSize: "0.96rem", lineHeight: 1.7, color: "var(--text-body)", marginBottom: "1.35rem" }}>
              AMIS collects, verifies, and publishes daily wholesale mandi arrival volumes and minimum, maximum, and modal clearing prices across Punjab&apos;s Fruit &amp; Vegetable Markets (Sabzi Mandis) and Grain Markets. By digitizing mandi transactions across all 36 districts, AMIS eliminates speculative middleman margins and guarantees market transparency for growers, retailers, and citizens.
            </p>

            <div
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: "0.5rem",
                background: "#f8fafc",
                padding: "0.5rem 1rem",
                borderRadius: "8px",
                border: "1px solid var(--border-light)",
                fontSize: "0.85rem",
              }}
            >
              <span style={{ fontWeight: 600, color: "var(--text-muted)" }}>Official Government Portal:</span>
              <a
                href="http://amis.pk"
                target="_blank"
                rel="noopener noreferrer"
                style={{ color: "#1e40af", fontWeight: 700, textDecoration: "underline" }}
              >
                http://amis.pk
              </a>
            </div>
          </div>

          {/* Pillar 2: PSBA Official Integration */}
          <div
            className="pix-card"
            style={{
              padding: "2.25rem 2rem",
              background: "#ffffff",
              border: "1px solid var(--border-light)",
              borderRadius: "16px",
              boxShadow: "0 4px 15px -3px rgba(15, 23, 42, 0.04)",
            }}
          >
            <div style={{ display: "flex", alignItems: "flex-start", gap: "1rem", marginBottom: "1.25rem" }}>
              <div
                style={{
                  width: "44px",
                  height: "44px",
                  borderRadius: "12px",
                  background: "#ecfdf5",
                  border: "1px solid #a7f3d0",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  fontWeight: 800,
                  color: "#065f46",
                  fontSize: "1.1rem",
                  flexShrink: 0,
                }}
              >
                02
              </div>
              <div>
                <span
                  style={{
                    fontSize: "0.75rem",
                    fontWeight: 700,
                    color: "#065f46",
                    textTransform: "uppercase",
                    letterSpacing: "0.06em",
                  }}
                >
                  GOVERNMENT OF PUNJAB REGULATORY BODY
                </span>
                <h2 style={{ fontSize: "1.5rem", fontWeight: 800, color: "var(--text-main)", marginTop: "0.2rem" }}>
                  Punjab Sahulat Bazaars Authority (psba.gop.pk)
                </h2>
              </div>
            </div>

            <p style={{ fontSize: "0.96rem", lineHeight: 1.7, color: "var(--text-body)", marginBottom: "1rem" }}>
              The <strong>Punjab Sahulat Bazaars Authority (PSBA)</strong> is a statutory regulatory body established by the Government of Punjab dedicated to establishing and managing structured Sahulat Bazaars across all Punjab divisions, districts, and tehsils.
            </p>
            <p style={{ fontSize: "0.96rem", lineHeight: 1.7, color: "var(--text-body)", marginBottom: "1.35rem" }}>
              PSBA directly enforces government-notified, subsidized ceiling prices on essential dietary commodities—including poultry, live broiler chicken, farm eggs, fresh seasonal vegetables, pulses, and kitchen staples. By linking farm suppliers directly to consumer counters in dedicated Sahulat Bazaars, PSBA provides direct inflationary relief to millions of families across Punjab.
            </p>

            <div
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: "0.5rem",
                background: "#f8fafc",
                padding: "0.5rem 1rem",
                borderRadius: "8px",
                border: "1px solid var(--border-light)",
                fontSize: "0.85rem",
              }}
            >
              <span style={{ fontWeight: 600, color: "var(--text-muted)" }}>Official Authority Portal:</span>
              <a
                href="https://psba.gop.pk"
                target="_blank"
                rel="noopener noreferrer"
                style={{ color: "#0b4f26", fontWeight: 700, textDecoration: "underline" }}
              >
                https://psba.gop.pk
              </a>
            </div>
          </div>

          {/* Pillar 3: AI Food Safety & Clinical Cross-Validation */}
          <div
            className="pix-card"
            style={{
              padding: "2.25rem 2rem",
              background: "#ffffff",
              border: "1px solid var(--border-light)",
              borderLeft: "6px solid #d97706",
              borderRadius: "16px",
              boxShadow: "0 4px 15px -3px rgba(15, 23, 42, 0.04)",
            }}
          >
            <div style={{ display: "flex", alignItems: "flex-start", gap: "1rem", marginBottom: "1.25rem" }}>
              <div
                style={{
                  width: "44px",
                  height: "44px",
                  borderRadius: "12px",
                  background: "#fffbeb",
                  border: "1px solid #fde68a",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  fontWeight: 800,
                  color: "#92400e",
                  fontSize: "1.1rem",
                  flexShrink: 0,
                }}
              >
                03
              </div>
              <div>
                <span
                  style={{
                    fontSize: "0.75rem",
                    fontWeight: 700,
                    color: "#92400e",
                    textTransform: "uppercase",
                    letterSpacing: "0.06em",
                  }}
                >
                  SAFETY PROTOCOL &amp; CLINICAL VERIFICATION
                </span>
                <h2 style={{ fontSize: "1.5rem", fontWeight: 800, color: "var(--text-main)", marginTop: "0.2rem" }}>
                  AI Food Analysis &amp; Mandatory Cross-Validation
                </h2>
              </div>
            </div>

            <p style={{ fontSize: "0.96rem", lineHeight: 1.7, color: "var(--text-body)", marginBottom: "1rem" }}>
              FoodGuard leverages advanced <strong>Artificial Intelligence, deep convolutional computer vision, and nutritional reasoning algorithms</strong> running behind the scenes. When you submit a photo, our vision pipeline examines pixel color distributions, light scattering, cellular surface textures, and moisture sheen to estimate freshness levels and calorie/macro breakdowns.
            </p>

            {/* Advisory Alert Card */}
            <div
              style={{
                background: "#fffbeb",
                border: "1px solid #fde68a",
                borderRadius: "12px",
                padding: "1.35rem 1.5rem",
                marginTop: "1.25rem",
              }}
            >
              <h3 style={{ fontSize: "1.05rem", fontWeight: 800, color: "#92400e", marginBottom: "0.5rem" }}>
                AI Guidance Protocol &bull; Always Cross-Validate
              </h3>
              <p style={{ fontSize: "0.9rem", color: "#78350f", lineHeight: 1.65, marginBottom: "0.75rem" }}>
                Camera lighting, optical shadows, reflections from packaging film, or internal spoilage invisible on the outer skin can alter image predictions.
              </p>
              <ul style={{ paddingLeft: "1.25rem", fontSize: "0.88rem", color: "#78350f", lineHeight: 1.6 }}>
                <li><strong>Perform Physical Inspection:</strong> Verify the natural aroma, textural firmness, and absence of off-odors or sliminess before preparing food.</li>
                <li><strong>Safe Cooking Temperatures:</strong> Cook poultry, minced meat, and eggs to safe internal core temperatures (e.g., 74&deg;C / 165&deg;F for poultry) to neutralize biological pathogens.</li>
                <li><strong>Market Verification:</strong> While our rate crawlers synchronize continuously with government databases, verify final rates at local stall counters before commercial transactions.</li>
              </ul>
            </div>
          </div>

          {/* Pillar 4: Purchasing Extra Credits & Support Contact */}
          <div
            className="pix-card"
            style={{
              padding: "2.25rem 2rem",
              background: "#ffffff",
              border: "1px solid var(--border-light)",
              borderRadius: "16px",
              boxShadow: "0 4px 15px -3px rgba(15, 23, 42, 0.04)",
            }}
          >
            <div style={{ display: "flex", alignItems: "flex-start", gap: "1rem", marginBottom: "1.25rem" }}>
              <div
                style={{
                  width: "44px",
                  height: "44px",
                  borderRadius: "12px",
                  background: "#f1f5f9",
                  border: "1px solid #e2e8f0",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  fontWeight: 800,
                  color: "#334155",
                  fontSize: "1.1rem",
                  flexShrink: 0,
                }}
              >
                04
              </div>
              <div>
                <span
                  style={{
                    fontSize: "0.75rem",
                    fontWeight: 700,
                    color: "var(--text-muted)",
                    textTransform: "uppercase",
                    letterSpacing: "0.06em",
                  }}
                >
                  DIRECT HUMAN SUPPORT &amp; LICENSING
                </span>
                <h2 style={{ fontSize: "1.5rem", fontWeight: 800, color: "var(--text-main)", marginTop: "0.2rem" }}>
                  Purchasing Extra Credits &amp; Support Contact
                </h2>
              </div>
            </div>

            <p style={{ fontSize: "0.96rem", lineHeight: 1.7, color: "var(--text-body)", marginBottom: "1.5rem" }}>
              For purchasing additional AI scan credits, enterprise restaurant licensing, agricultural price API feeds, or for technical support and inquiries, reach out directly:
            </p>

            <div
              style={{
                background: "#f8fafc",
                border: "1.5px solid #e2e8f0",
                borderRadius: "14px",
                padding: "1.75rem",
                display: "flex",
                flexWrap: "wrap",
                alignItems: "center",
                justifyContent: "space-between",
                gap: "1.25rem",
              }}
            >
              <div>
                <div style={{ fontSize: "0.8rem", color: "var(--text-muted)", fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: "0.3rem" }}>
                  PRIMARY CONTACT EMAIL
                </div>
                <div style={{ fontSize: "1.3rem", fontWeight: 800, color: "#0b4f26" }}>
                  talhamudassar200@gmail.com
                </div>
              </div>

              <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap" }}>
                <a
                  href="mailto:talhamudassar200@gmail.com"
                  className="btn-primary"
                  style={{
                    padding: "0.65rem 1.4rem",
                    fontSize: "0.9rem",
                    display: "inline-flex",
                    alignItems: "center",
                    gap: "0.5rem",
                    background: "linear-gradient(135deg, #0b4f26 0%, #116934 100%)",
                    border: "none",
                    borderRadius: "10px",
                    color: "#ffffff",
                    fontWeight: 700,
                  }}
                >
                  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z" />
                    <polyline points="22,6 12,13 2,6" />
                  </svg>
                  <span>Send Direct Email</span>
                </a>
                <button
                  type="button"
                  onClick={handleCopyEmail}
                  className="btn-outline"
                  style={{
                    padding: "0.65rem 1.25rem",
                    fontSize: "0.9rem",
                    display: "inline-flex",
                    alignItems: "center",
                    gap: "0.5rem",
                    background: "#ffffff",
                    border: "1.5px solid #cbd5e1",
                    borderRadius: "10px",
                    fontWeight: 700,
                    color: "var(--text-main)",
                    cursor: "pointer",
                  }}
                >
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                    <rect x="9" y="9" width="13" height="13" rx="2" ry="2" />
                    <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1" />
                  </svg>
                  <span>{copied ? "Copied to Clipboard!" : "Copy Email Address"}</span>
                </button>
              </div>
            </div>
          </div>
        </div>

        {/* Bottom Banner */}
        <BuyCreditsBanner />
      </div>
    </div>
  );
}
