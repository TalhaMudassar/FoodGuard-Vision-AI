"use client";

import { useState, useEffect, useRef } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/hooks/useAuth";
import FoodScannerDropzone from "@/components/scanner/FoodScannerDropzone";
import ClinicalNutritionCard from "@/components/scanner/ClinicalNutritionCard";
import OfficialPriceVerdict from "@/components/scanner/OfficialPriceVerdict";
import HowItWorksSection from "@/components/common/HowItWorksSection";
import CommonFoodsGrid from "@/components/common/CommonFoodsGrid";
import SeoFaqAccordion from "@/components/common/SeoFaqAccordion";
import BuyCreditsBanner from "@/components/common/BuyCreditsBanner";
import { useFoodPrediction } from "@/hooks/useFoodPrediction";
import { usePriceContext } from "@/context/PriceContext";

export default function HomePage() {
  const router = useRouter();
  const { user, loading: authLoading } = useAuth();
  const { selectedDistrict, setSelectedDistrict } = usePriceContext();
  const { analyze, analyzing, result, error, resetResult } = useFoodPrediction();
  const [analysisError, setAnalysisError] = useState(null);
  const resultsRef = useRef(null);

  // Automatically scroll down to the analysis verdict section as soon as recognition completes
  useEffect(() => {
    if (result) {
      const scrollToSection = () => {
        const target = resultsRef.current || document.getElementById("prediction-verdict");
        if (target) {
          target.scrollIntoView({ behavior: "smooth", block: "start" });
        }
      };

      // Trigger scroll smoothly once the analysis verdict card is rendered
      const rAF = requestAnimationFrame(scrollToSection);
      const timer = setTimeout(scrollToSection, 120);

      return () => {
        cancelAnimationFrame(rAF);
        clearTimeout(timer);
      };
    }
  }, [result]);

  const handleReset = () => {
    resetResult();
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const handleAnalyze = async (file, district, healthCondition, tehsil) => {
    setAnalysisError(null);

    // If new / unauthenticated user, save image & location to sessionStorage and redirect to sign up
    if (!authLoading && !user) {
      if (file) {
        try {
          const reader = new FileReader();
          reader.onload = () => {
            try {
              sessionStorage.setItem("pending_scan_image", reader.result);
              sessionStorage.setItem("pending_scan_name", file.name);
            } catch {}
            router.push("/register?redirect=scan");
          };
          reader.readAsDataURL(file);
          return;
        } catch {}
      }
      router.push("/register?redirect=scan");
      return;
    }

    const data = await analyze(file, district, healthCondition, tehsil);
    if (!data) {
      const errMsg = (error || "").toLowerCase();
      if (
        errMsg.includes("authenticated") ||
        errMsg.includes("unauthorized") ||
        errMsg.includes("401") ||
        errMsg.includes("log in") ||
        errMsg.includes("login")
      ) {
        router.push("/register?redirect=scan");
        return;
      }
      setAnalysisError(error || "Analysis failed. Please check your network and try again.");
    }
  };

  return (
    <div>
      {/* Hero Section */}
      <section
        className="hero-section-wrap"
        style={{
          position: "relative",
          padding: "5rem 0 4rem 0",
          background: "linear-gradient(180deg, #ffffff 0%, #fbfdfc 60%, #f8fafc 100%)",
          borderBottom: "1px solid var(--border-light)",
          overflow: "hidden",
        }}
      >
        {/* Constrained Hero Stage (Anchors video to content at 100%, 50% zoom, 4K, and ultrawide) */}
        <div
          style={{
            position: "relative",
            maxWidth: "1440px",
            margin: "0 auto",
            width: "100%",
          }}
        >
          {/* Hero Header Area (Badge, Headline, Subheadline & Anchored 3D Video) */}
          <div
            className="hero-header-stage"
            style={{
              position: "relative",
              display: "flow-root",
            }}
          >
            {/* 3D Animated Salad Video (Desktop 100% Screen View - Right Aligned & Anchored above card) */}
            <div className="hero-salad-video-wrap">
              <video
                autoPlay
                loop
                muted
                playsInline
                preload="auto"
                style={{
                  width: "100%",
                  height: "100%",
                  objectFit: "contain",
                  objectPosition: "right bottom",
                  mixBlendMode: "multiply",
                  filter: "contrast(1.02) saturate(1.04)",
                  opacity: 0.95,
                }}
              >
                <source src="/assets/saladimage.mp4" type="video/mp4" />
                <source src="/saladimage.mp4" type="video/mp4" />
              </video>

              {/* Left & Bottom Seamless Feathering to Prevent Hard Cutoffs at any Zoom Level */}
              <div
                style={{
                  position: "absolute",
                  inset: 0,
                  background:
                    "linear-gradient(to right, #ffffff 0%, rgba(255, 255, 255, 0.92) 10%, rgba(255, 255, 255, 0.2) 42%, transparent 72%), linear-gradient(to bottom, transparent 75%, rgba(255, 255, 255, 0.5) 94%, #ffffff 100%)",
                  pointerEvents: "none",
                }}
              />
            </div>

            <div className="container" style={{ position: "relative", zIndex: 2, textAlign: "center" }}>
              {/* Top Pill Badge */}
              <div
                className="pill-badge pill-emerald hero-pill-badge"
                style={{
                  marginBottom: "1.25rem",
                  fontSize: "0.88rem",
                  padding: "0.45rem 1.25rem",
                }}
              >
                AI-Powered Food Recognition &amp; Official Punjab Price Checker
              </div>

              {/* H1 Headline */}
              <h1
                style={{
                  fontSize: "clamp(1.75rem, 5vw, 3.4rem)",
                  fontWeight: 800,
                  color: "var(--text-main)",
                  maxWidth: "880px",
                  margin: "0 auto 1.25rem auto",
                  letterSpacing: "-0.03em",
                  lineHeight: 1.18,
                }}
              >
                Identify Foods Instantly with AI. Check Freshness, Nutrition &amp; Official Punjab Rates.
              </h1>

              {/* Subheadline */}
              <p
                className="hero-subheadline"
                style={{
                  fontSize: "1.12rem",
                  color: "var(--text-body)",
                  maxWidth: "700px",
                  margin: "0 auto clamp(2.5rem, 3.2vw, 3.75rem) auto",
                  lineHeight: 1.6,
                }}
              >
                Simple, fast, and accurate food identification, clinical spoilage analysis, and live PSBA &amp; AMIS government rate comparison across all Punjab districts.
              </p>
            </div>
          </div>

          {/* Interactive Scanner Box */}
          <div className="container" style={{ position: "relative", zIndex: 2, textAlign: "center" }}>
            <FoodScannerDropzone
              onAnalyze={handleAnalyze}
              analyzing={analyzing}
              selectedDistrict={selectedDistrict}
              onDistrictChange={setSelectedDistrict}
            />

            {/* Analysis Error Alert */}
            {(analysisError || error) && (
              <div
                style={{
                  maxWidth: "820px",
                  margin: "1.5rem auto 0 auto",
                  padding: "1rem 1.25rem",
                  borderRadius: "var(--radius-md)",
                  background: "#fef2f2",
                  border: "1px solid #fecaca",
                  color: "#b91c1c",
                  fontSize: "0.92rem",
                  textAlign: "left",
                }}
              >
                <strong>Notice:</strong> {analysisError || error}
              </div>
            )}
          </div>
        </div>
      </section>

      {/* Dual-Card Prediction Result Layout (MUST MATCH ATTACHED SCREENSHOT EXACTLY) */}
      {result && (
        <section
          ref={resultsRef}
          id="prediction-verdict"
          style={{
            padding: "4rem 0",
            background: "#f8fafc",
            borderBottom: "1px solid var(--border-light)",
            scrollMarginTop: "90px",
          }}
        >
          <div className="container">
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "flex-end",
                marginBottom: "2.25rem",
                flexWrap: "wrap",
                gap: "1.25rem",
              }}
            >
              <div>
                <div
                  style={{
                    display: "inline-flex",
                    alignItems: "center",
                    gap: "0.6rem",
                    padding: "0.6rem 1.4rem",
                    borderRadius: "9999px",
                    background: "linear-gradient(135deg, rgba(16, 185, 129, 0.14) 0%, rgba(5, 150, 105, 0.2) 100%)",
                    border: "1.5px solid rgba(16, 185, 129, 0.4)",
                    boxShadow: "0 4px 14px rgba(16, 185, 129, 0.12)",
                    marginBottom: "0.75rem",
                  }}
                >
                  <span
                    style={{
                      width: "10px",
                      height: "10px",
                      borderRadius: "50%",
                      background: "#10b981",
                      boxShadow: "0 0 0 3.5px rgba(16, 185, 129, 0.28)",
                    }}
                  />
                  <span
                    style={{
                      fontSize: "1.08rem",
                      fontWeight: 800,
                      color: "#065f46",
                      letterSpacing: "0.03em",
                      textTransform: "uppercase",
                    }}
                  >
                    Official AI Analysis Result
                  </span>
                </div>
                <h2
                  style={{
                    fontSize: "clamp(1.9rem, 3.5vw, 2.5rem)",
                    fontWeight: 900,
                    color: "var(--text-main)",
                    letterSpacing: "-0.025em",
                    lineHeight: 1.2,
                    margin: 0,
                  }}
                >
                  Food Diagnostic &amp; Price Verdict
                </h2>
              </div>

              <button
                type="button"
                onClick={handleReset}
                className="btn-outline"
                style={{
                  padding: "0.65rem 1.4rem",
                  fontSize: "0.9rem",
                  fontWeight: 600,
                  borderRadius: "9999px",
                  display: "inline-flex",
                  alignItems: "center",
                  gap: "0.5rem",
                  background: "#ffffff",
                  boxShadow: "var(--shadow-sm)",
                }}
              >
                <span>↺</span> Scan Another Food Item
              </button>
            </div>

            <div
              className="prediction-verdict-grid"
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 320px), 1fr))",
                gap: "2rem",
                alignItems: "stretch",
              }}
            >
              {/* Left Card: Clinical Nutrition & Freshness */}
              <ClinicalNutritionCard data={result} />

              {/* Right Card: Local Punjab Commodity Rates */}
              <OfficialPriceVerdict data={result} fallbackDistrict={selectedDistrict} />
            </div>
          </div>
        </section>
      )}

      {/* 3-Step Horizontal Workflow Section */}
      <HowItWorksSection />

      {/* Categorized Common Foods Showcase */}
      <CommonFoodsGrid />

      {/* Why Choose FoodGuard 3-Pillar Section */}
      <section style={{ padding: "4.5rem 0", background: "#ffffff", borderTop: "1px solid var(--border-light)", borderBottom: "1px solid var(--border-light)" }}>
        <div className="container">
          <div style={{ textAlign: "center", marginBottom: "3rem" }}>
            <div className="pill-badge pill-emerald" style={{ marginBottom: "0.75rem" }}>
              Core Advantages
            </div>
            <h2 style={{ fontSize: "2.2rem", fontWeight: 800, marginBottom: "0.6rem" }}>
              Why Punjab Relies on FoodGuard
            </h2>
            <p style={{ color: "var(--text-muted)", fontSize: "1rem", maxWidth: "600px", margin: "0 auto" }}>
              Engineered for consumers, households, and healthcare awareness across Punjab.
            </p>
          </div>

          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 280px), 1fr))",
              gap: "2rem",
            }}
          >
            <div className="pix-card responsive-card" style={{ padding: "2.25rem", background: "#f8fafc" }}>
              <div
                style={{
                  fontSize: "0.78rem",
                  fontWeight: 700,
                  letterSpacing: "0.08em",
                  color: "var(--primary-emerald)",
                  marginBottom: "0.75rem",
                  textTransform: "uppercase",
                }}
              >
                CLINICAL GRADE
              </div>
              <h3 style={{ fontSize: "1.3rem", fontWeight: 700, marginBottom: "0.75rem", color: "var(--text-main)" }}>
                Objective Spoilage Detection
              </h3>
              <p style={{ color: "var(--text-body)", fontSize: "0.92rem", lineHeight: 1.65 }}>
                Evaluate chicken, beef, fresh fruits, vegetables, and dairy against discoloration and textural spoilage markers before cooking or storage.
              </p>
            </div>

            <div className="pix-card responsive-card" style={{ padding: "2.25rem", background: "#f8fafc" }}>
              <div
                style={{
                  fontSize: "0.78rem",
                  fontWeight: 700,
                  letterSpacing: "0.08em",
                  color: "#1e40af",
                  marginBottom: "0.75rem",
                  textTransform: "uppercase",
                }}
              >
                PRICE TRANSPARENCY
              </div>
              <h3 style={{ fontSize: "1.3rem", fontWeight: 700, marginBottom: "0.75rem", color: "var(--text-main)" }}>
                Official Government Rates
              </h3>
              <p style={{ color: "var(--text-body)", fontSize: "0.92rem", lineHeight: 1.65 }}>
                Directly cross-referenced with daily Punjab Sahulat Bazaars Authority (PSBA) subsidized retail rates and AMIS wholesale mandi records.
              </p>
            </div>

            <div className="pix-card responsive-card" style={{ padding: "2.25rem", background: "#f8fafc" }}>
              <div
                style={{
                  fontSize: "0.78rem",
                  fontWeight: 700,
                  letterSpacing: "0.08em",
                  color: "#b45309",
                  marginBottom: "0.75rem",
                  textTransform: "uppercase",
                }}
              >
                FREE &amp; ACCESSIBLE
              </div>
              <h3 style={{ fontSize: "1.3rem", fontWeight: 700, marginBottom: "0.75rem", color: "var(--text-main)" }}>
                100% Free Public Market Data
              </h3>
              <p style={{ color: "var(--text-body)", fontSize: "0.92rem", lineHeight: 1.65 }}>
                Every single rate record across all 36 Punjab districts is publicly accessible without login, paywalls, or subscription barriers.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* SEO FAQ Accordion with Schema */}
      <SeoFaqAccordion />

      {/* Purchase Extra Credits CTA Banner */}
      <BuyCreditsBanner />
    </div>
  );
}
