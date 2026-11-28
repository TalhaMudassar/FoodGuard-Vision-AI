"use client";

export default function ClinicalNutritionCard({ data }) {
  if (!data) return null;

  // Handle case where image was not food
  if (data.is_food === false) {
    return (
      <div
        className="pix-card"
        style={{
          padding: "2.5rem 2rem",
          background: "#ffffff",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          alignItems: "center",
          textAlign: "center",
          borderRadius: "var(--radius-xl)",
          boxShadow: "var(--shadow-md)",
          border: "1px solid var(--border-light)",
        }}
      >
        <div style={{ fontSize: "3.2rem", marginBottom: "1rem" }}>⚠️</div>
        <h3 style={{ fontSize: "1.5rem", fontWeight: 800, color: "var(--text-main)", marginBottom: "0.5rem" }}>
          Non-Food Item Detected
        </h3>
        <p style={{ color: "var(--text-muted)", fontSize: "0.95rem", maxWidth: "420px", lineHeight: 1.6 }}>
          {data.message || "Please upload a clear photograph of whole or prepared food items (produce, meat, poultry, dairy, grains)."}
        </p>
      </div>
    );
  }

  const freshness = (data.freshness || "fresh").toLowerCase();
  
  // High-contrast, clean theme configuration for freshness
  let theme = {
    badgeText: "FRESH",
    badgeClass: "pill-emerald",
    bg: "linear-gradient(135deg, #f0fdf4 0%, #ecfdf5 100%)",
    border: "#86efac",
    textColor: "#166534",
    accentBorder: "#10b981",
    badgeBg: "#10b981",
    badgeColor: "#ffffff",
    icon: "✓",
  };

  if (freshness.includes("semi") || freshness.includes("moderate")) {
    theme = {
      badgeText: "MODERATE",
      badgeClass: "pill-amber",
      bg: "linear-gradient(135deg, #fffbeb 0%, #fef3c7 100%)",
      border: "#fde68a",
      textColor: "#92400e",
      accentBorder: "#f59e0b",
      badgeBg: "#f59e0b",
      badgeColor: "#ffffff",
      icon: "⚡",
    };
  } else if (freshness.includes("rotten") || freshness.includes("spoiled")) {
    theme = {
      badgeText: "SPOILED",
      badgeClass: "pill-red",
      bg: "linear-gradient(135deg, #fef2f2 0%, #fee2e2 100%)",
      border: "#fecaca",
      textColor: "#991b1b",
      accentBorder: "#ef4444",
      badgeBg: "#ef4444",
      badgeColor: "#ffffff",
      icon: "⚠️",
    };
  }

  const nutrients = data.nutrients || {};
  const calories = data.estimated_calories_per_100g ?? 0;
  const protein = nutrients.protein_g ?? 0;
  const carbs = nutrients.carbohydrates_g ?? 0;
  const fat = nutrients.fat_g ?? 0;

  return (
    <div
      className="pix-card responsive-card"
      style={{
        padding: "2.25rem 2rem",
        background: "#ffffff",
        height: "100%",
        display: "flex",
        flexDirection: "column",
        borderRadius: "var(--radius-xl)",
        boxShadow: "0 10px 25px -5px rgba(15, 23, 42, 0.05), 0 8px 10px -6px rgba(15, 23, 42, 0.03)",
        border: "1px solid var(--border-light)",
      }}
    >
      {/* Category Pill / Header */}
      <div
        style={{
          display: "inline-flex",
          alignItems: "center",
          gap: "0.45rem",
          fontSize: "0.78rem",
          fontWeight: 800,
          color: "var(--primary-emerald)",
          textTransform: "uppercase",
          letterSpacing: "0.08em",
          marginBottom: "0.35rem",
        }}
      >
        <span>🔬</span>
        <span>CLINICAL NUTRITION &amp; FRESHNESS</span>
      </div>

      {/* Identified Food Item Title */}
      <h2
        style={{
          fontSize: "2.3rem",
          fontWeight: 900,
          color: "var(--text-main)",
          marginBottom: "1.35rem",
          letterSpacing: "-0.03em",
          textTransform: "capitalize",
          lineHeight: 1.15,
        }}
      >
        {data.food_name || "Identified Food Item"}
      </h2>

      {/* Freshness Level Assessment Card */}
      <div
        style={{
          background: theme.bg,
          border: `1.5px solid ${theme.border}`,
          borderRadius: "16px",
          padding: "1.1rem 1.35rem",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          flexWrap: "wrap",
          gap: "1rem",
          marginBottom: "1.25rem",
          boxShadow: "0 2px 8px rgba(0,0,0,0.02)",
        }}
      >
        <div>
          <div
            style={{
              fontSize: "0.72rem",
              fontWeight: 800,
              color: theme.textColor,
              textTransform: "uppercase",
              letterSpacing: "0.06em",
              marginBottom: "0.2rem",
            }}
          >
            FRESHNESS LEVEL
          </div>
          <div
            style={{
              fontSize: "1.05rem",
              fontWeight: 800,
              color: "var(--text-main)",
            }}
          >
            Clinical Quality &amp; Spoilage Assessment
          </div>
        </div>

        <div
          style={{
            fontSize: "0.92rem",
            fontWeight: 800,
            padding: "0.45rem 1.25rem",
            borderRadius: "9999px",
            background: theme.badgeBg,
            color: theme.badgeColor,
            letterSpacing: "0.05em",
            boxShadow: "0 3px 10px rgba(0,0,0,0.12)",
            display: "inline-flex",
            alignItems: "center",
            gap: "0.45rem",
            flexShrink: 0,
          }}
        >
          <span>{theme.icon}</span>
          <span>{theme.badgeText}</span>
        </div>
      </div>

      {/* Clinical Assessment Callout Box */}
      <div
        style={{
          borderLeft: `4px solid ${theme.accentBorder}`,
          background: "#f8fafc",
          borderRadius: "0 12px 12px 0",
          padding: "1.05rem 1.25rem",
          marginBottom: "1.75rem",
          fontSize: "0.94rem",
          color: "var(--text-body)",
          lineHeight: 1.65,
        }}
      >
        {data.freshness_explanation ||
          "The food specimen appears clean and characteristic of fresh produce/protein with no observable surface discoloration, unusual sliminess, or visual degradation."}
      </div>

      {/* 4-Column Vibrant Macro Grid */}
      <div
        className="macro-nutrients-grid"
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(4, 1fr)",
          gap: "0.75rem",
          marginBottom: "2rem",
        }}
      >
        {/* Calories Tile */}
        <div
          style={{
            background: "linear-gradient(180deg, #fff7ed 0%, #ffedd5 100%)",
            border: "1.5px solid #fed7aa",
            borderRadius: "14px",
            padding: "0.85rem 0.5rem",
            textAlign: "center",
            boxShadow: "0 2px 6px rgba(234, 88, 12, 0.05)",
          }}
        >
          <div style={{ fontSize: "0.95rem", marginBottom: "0.15rem" }}>🔥</div>
          <div style={{ fontSize: "1.45rem", fontWeight: 800, color: "#c2410c", lineHeight: 1.1 }}>
            {calories}
          </div>
          <div
            style={{
              fontSize: "0.68rem",
              fontWeight: 800,
              color: "#9a3412",
              textTransform: "uppercase",
              letterSpacing: "0.05em",
              marginTop: "0.25rem",
            }}
          >
            CALORIES
          </div>
        </div>

        {/* Protein Tile */}
        <div
          style={{
            background: "linear-gradient(180deg, #eff6ff 0%, #dbeafe 100%)",
            border: "1.5px solid #bfdbfe",
            borderRadius: "14px",
            padding: "0.85rem 0.5rem",
            textAlign: "center",
            boxShadow: "0 2px 6px rgba(37, 99, 235, 0.05)",
          }}
        >
          <div style={{ fontSize: "0.95rem", marginBottom: "0.15rem" }}>🥩</div>
          <div style={{ fontSize: "1.45rem", fontWeight: 800, color: "#1d4ed8", lineHeight: 1.1 }}>
            {protein}g
          </div>
          <div
            style={{
              fontSize: "0.68rem",
              fontWeight: 800,
              color: "#1e40af",
              textTransform: "uppercase",
              letterSpacing: "0.05em",
              marginTop: "0.25rem",
            }}
          >
            PROTEIN
          </div>
        </div>

        {/* Carbs Tile */}
        <div
          style={{
            background: "linear-gradient(180deg, #f0fdf4 0%, #dcfce7 100%)",
            border: "1.5px solid #bbf7d0",
            borderRadius: "14px",
            padding: "0.85rem 0.5rem",
            textAlign: "center",
            boxShadow: "0 2px 6px rgba(22, 163, 74, 0.05)",
          }}
        >
          <div style={{ fontSize: "0.95rem", marginBottom: "0.15rem" }}>🌾</div>
          <div style={{ fontSize: "1.45rem", fontWeight: 800, color: "#15803d", lineHeight: 1.1 }}>
            {carbs}g
          </div>
          <div
            style={{
              fontSize: "0.68rem",
              fontWeight: 800,
              color: "#166534",
              textTransform: "uppercase",
              letterSpacing: "0.05em",
              marginTop: "0.25rem",
            }}
          >
            CARBS
          </div>
        </div>

        {/* Fat Tile */}
        <div
          style={{
            background: "linear-gradient(180deg, #faf5ff 0%, #f3e8ff 100%)",
            border: "1.5px solid #e9d5ff",
            borderRadius: "14px",
            padding: "0.85rem 0.5rem",
            textAlign: "center",
            boxShadow: "0 2px 6px rgba(147, 51, 234, 0.05)",
          }}
        >
          <div style={{ fontSize: "0.95rem", marginBottom: "0.15rem" }}>💧</div>
          <div style={{ fontSize: "1.45rem", fontWeight: 800, color: "#7e22ce", lineHeight: 1.1 }}>
            {fat}g
          </div>
          <div
            style={{
              fontSize: "0.68rem",
              fontWeight: 800,
              color: "#6b21a8",
              textTransform: "uppercase",
              letterSpacing: "0.05em",
              marginTop: "0.25rem",
            }}
          >
            FAT
          </div>
        </div>
      </div>

      {/* Physiological Benefits as Modern Pills */}
      {data.best_for && data.best_for.length > 0 && (
        <div style={{ marginBottom: "1.75rem" }}>
          <div
            style={{
              fontSize: "0.78rem",
              fontWeight: 800,
              color: "var(--text-muted)",
              textTransform: "uppercase",
              letterSpacing: "0.06em",
              marginBottom: "0.75rem",
              display: "flex",
              alignItems: "center",
              gap: "0.45rem",
            }}
          >
            <span>✨</span>
            <span>PHYSIOLOGICAL BENEFITS</span>
          </div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.6rem" }}>
            {data.best_for.map((benefit, i) => (
              <div
                key={i}
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  gap: "0.5rem",
                  padding: "0.45rem 1rem",
                  borderRadius: "12px",
                  background: "#f0fdf4",
                  border: "1px solid #bbf7d0",
                  color: "#166534",
                  fontSize: "0.88rem",
                  fontWeight: 600,
                  boxShadow: "0 1px 3px rgba(16, 185, 129, 0.08)",
                }}
              >
                <span style={{ color: "#16a34a", fontWeight: 800 }}>✓</span>
                <span>{benefit}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Food Safety & Storage Guidelines Styled as Cards */}
      {data.warnings_and_tips && data.warnings_and_tips.length > 0 && (
        <div style={{ marginBottom: "1.75rem" }}>
          <div
            style={{
              fontSize: "0.78rem",
              fontWeight: 800,
              color: "var(--text-muted)",
              textTransform: "uppercase",
              letterSpacing: "0.06em",
              marginBottom: "0.75rem",
              display: "flex",
              alignItems: "center",
              gap: "0.45rem",
            }}
          >
            <span>🛡️</span>
            <span>FOOD SAFETY &amp; STORAGE GUIDELINES</span>
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: "0.65rem" }}>
            {data.warnings_and_tips.map((tip, i) => (
              <div
                key={i}
                style={{
                  display: "flex",
                  alignItems: "flex-start",
                  gap: "0.75rem",
                  padding: "0.8rem 1.1rem",
                  background: "#f8fafc",
                  border: "1px solid var(--border-light)",
                  borderRadius: "12px",
                  fontSize: "0.88rem",
                  color: "var(--text-body)",
                  lineHeight: 1.55,
                  boxShadow: "0 1px 2px rgba(0,0,0,0.02)",
                }}
              >
                <span
                  style={{
                    display: "inline-flex",
                    alignItems: "center",
                    justifyContent: "center",
                    width: "22px",
                    height: "22px",
                    borderRadius: "7px",
                    background: "#e0f2fe",
                    color: "#0369a1",
                    fontSize: "0.75rem",
                    fontWeight: 800,
                    flexShrink: 0,
                    marginTop: "1px",
                  }}
                >
                  {i + 1}
                </span>
                <span>{tip}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Dietary/Disease Advice if requested */}
      {data.disease_advice && (
        <div
          style={{
            marginTop: "auto",
            background: data.disease_advice.safe_to_consume
              ? "linear-gradient(135deg, #f0fdf4 0%, #ecfdf5 100%)"
              : "linear-gradient(135deg, #fef2f2 0%, #fee2e2 100%)",
            border: `1.5px solid ${data.disease_advice.safe_to_consume ? "#86efac" : "#fca5a5"}`,
            borderRadius: "14px",
            padding: "1.1rem 1.25rem",
            fontSize: "0.88rem",
            boxShadow: "0 2px 8px rgba(0,0,0,0.03)",
          }}
        >
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.5rem", flexWrap: "wrap", gap: "0.5rem" }}>
            <span style={{ fontWeight: 800, color: "var(--text-main)", display: "inline-flex", alignItems: "center", gap: "0.45rem" }}>
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src="/assets/health.jpg"
                alt="Health Condition"
                style={{ width: "18px", height: "18px", objectFit: "cover", borderRadius: "4px" }}
              />
              <span>Health Focus: {data.disease_advice.condition_mentioned || "Specified Condition"}</span>
            </span>
            <span
              style={{
                fontWeight: 800,
                fontSize: "0.82rem",
                padding: "0.3rem 0.85rem",
                borderRadius: "9999px",
                background: data.disease_advice.safe_to_consume ? "#16a34a" : "#dc2626",
                color: "#ffffff",
                boxShadow: "0 2px 6px rgba(0,0,0,0.1)",
              }}
            >
              {data.disease_advice.safe_to_consume ? "✓ Safe to Consume" : "⚠️ Exercise Caution"}
            </span>
          </div>
          <p style={{ color: "var(--text-body)", marginBottom: "0.5rem", lineHeight: 1.55 }}>
            {data.disease_advice.reasoning}
          </p>
          <div style={{ fontWeight: 700, color: "var(--text-main)", display: "inline-block", background: "rgba(255,255,255,0.8)", padding: "0.3rem 0.75rem", borderRadius: "8px", border: "1px solid rgba(0,0,0,0.05)" }}>
            Recommended Portion: {data.disease_advice.recommended_portion}
          </div>
        </div>
      )}
    </div>
  );
}
