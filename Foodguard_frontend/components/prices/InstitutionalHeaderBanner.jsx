"use client";

export default function InstitutionalHeaderBanner({
  authorityBadge = "Punjab Sahulat Bazaars Authority-(PSBA)",
  title = "Price Dashboard",
  subtitle = "Latest PSBA Prices Across Punjab",
  tagline = "Ensuring access to quality daily essentials at notified prices across Punjab.",
}) {
  return (
    <div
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
      {/* Subtle Government Geometric Background Watermark */}
      <div
        aria-hidden="true"
        style={{
          position: "absolute",
          top: "-30%",
          right: "-10%",
          width: "450px",
          height: "450px",
          borderRadius: "50%",
          background: "radial-gradient(circle, rgba(217, 119, 6, 0.12) 0%, rgba(11, 79, 38, 0) 70%)",
          pointerEvents: "none",
        }}
      />
      <div
        aria-hidden="true"
        style={{
          position: "absolute",
          bottom: "-40%",
          left: "-5%",
          width: "350px",
          height: "350px",
          borderRadius: "50%",
          background: "radial-gradient(circle, rgba(255, 255, 255, 0.05) 0%, rgba(11, 79, 38, 0) 70%)",
          pointerEvents: "none",
        }}
      />

      <div className="container" style={{ position: "relative", zIndex: 1, textAlign: "center" }}>
        {/* Institutional Authority Badge */}
        <div style={{ marginBottom: "1rem" }}>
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
              padding: "0.38rem 1rem",
              borderRadius: "9999px",
              boxShadow: "0 2px 8px rgba(0, 0, 0, 0.12)",
              backdropFilter: "blur(6px)",
            }}
          >
            {/* Government Shield / Emblem Icon */}
            <svg
              width="14"
              height="14"
              viewBox="0 0 24 24"
              fill="none"
              stroke="#fef08a"
              strokeWidth="2.5"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
            </svg>
            <span>{authorityBadge}</span>
          </span>
        </div>

        {/* Main Title: Price Dashboard */}
        <h1
          style={{
            fontSize: "clamp(2.3rem, 5vw, 3.4rem)",
            fontWeight: 800,
            color: "#ffffff",
            marginBottom: "0.6rem",
            letterSpacing: "-0.03em",
            lineHeight: 1.15,
            textShadow: "0 2px 10px rgba(0, 0, 0, 0.2)",
          }}
        >
          {title}
        </h1>

        {/* Subtitle */}
        <div
          style={{
            fontSize: "clamp(1.1rem, 2.5vw, 1.35rem)",
            fontWeight: 600,
            color: "#a7f3d0",
            marginBottom: "0.85rem",
            letterSpacing: "-0.01em",
          }}
        >
          {subtitle}
        </div>

        {/* Tagline */}
        <p
          style={{
            fontSize: "0.98rem",
            color: "rgba(255, 255, 255, 0.88)",
            maxWidth: "680px",
            margin: "0 auto",
            lineHeight: 1.6,
            fontWeight: 400,
          }}
        >
          {tagline}
        </p>
      </div>
    </div>
  );
}
