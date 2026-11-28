"use client";

import Link from "next/link";

export default function OfficialPriceVerdict({ data, fallbackDistrict = "Lahore" }) {
  if (!data || data.is_food === false) return null;

  const marketPrice = data.market_price || {};
  const location = marketPrice.location || {};
  const districtName = location.district || fallbackDistrict || "Lahore";
  const tehsilName = location.tehsil || districtName;

  const isTehsilNotDistrict = Boolean(
    tehsilName &&
    districtName &&
    tehsilName.toLowerCase().trim() !== districtName.toLowerCase().trim()
  );

  const psba = marketPrice.psba_price || null;
  const amis = marketPrice.amis_price || null;

  const hasPsbaPrice = Boolean(psba && (psba.price != null || psba.market_price != null));
  const psbaValue = psba?.price ?? psba?.market_price ?? null;

  let psbaRate = "Not Listed";
  let psbaUnit = "per kg (PSBA)";
  let psbaDate = "No rate recorded";
  let psbaSubtext = "No Sahulat rate quoted today";

  if (hasPsbaPrice) {
    psbaRate = `Rs. ${Math.round(psbaValue)}`;
    psbaUnit = `${psba.unit ? `per ${psba.unit.toLowerCase()}` : "per kg"} (Subsidized)`;
    psbaDate = psba.recorded_date || new Date().toISOString().split("T")[0];
    psbaSubtext = "Subsidized government rate";
  } else if (isTehsilNotDistrict) {
    psbaRate = "District Only";
    psbaUnit = "Sahulat Bazaars";
    psbaDate = `Available in ${districtName}`;
    psbaSubtext = `PSBA operates in ${districtName} district`;
  }

  const hasAmisPrice = Boolean(amis && (amis.modal_price != null || amis.min_price != null || amis.max_price != null));

  let amisRateText = "Not Quoted";
  let amisUnit = "per Kg (Wholesale/Retail)";
  let amisSubtext = "No Mandi rate recorded";

  if (amis?.modal_price) {
    amisRateText = `Rs. ${Math.round(amis.modal_price)}`;
    amisUnit = `${amis.unit ? `per ${amis.unit}` : "per Kg"}`;
    amisSubtext = amis.min_price && amis.max_price
      ? `Range: Rs. ${Math.round(amis.min_price)} - ${Math.round(amis.max_price)}`
      : "Daily modal mandi rate";
  } else if (amis?.min_price && amis?.max_price) {
    amisRateText = `Rs. ${Math.round(amis.min_price)} - ${Math.round(amis.max_price)}`;
    amisUnit = `${amis.unit ? `per ${amis.unit}` : "per Kg"}`;
    amisSubtext = "Wholesale daily spread";
  }

  // Verdict Banner Styling and Text
  let verdictBannerText = "Official Price Verdict";
  let verdictBannerBg = "linear-gradient(180deg, #065f46 0%, #047857 100%)";
  let verdictBannerBorder = "#047857";
  let verdictBannerShadow = "0 4px 14px rgba(6, 95, 70, 0.25), inset 0 1px 0 rgba(255, 255, 255, 0.2)";

  if (hasPsbaPrice && hasAmisPrice) {
    verdictBannerText = marketPrice.price_verdict || "Fair Market Rate";
  } else if (hasPsbaPrice) {
    verdictBannerText = marketPrice.price_verdict || "Sahulat Bazaar Subsidized Rate";
  } else if (hasAmisPrice) {
    verdictBannerText = marketPrice.price_verdict || "Official AMIS Mandi Rate";
    verdictBannerBg = "linear-gradient(180deg, #1e40af 0%, #2563eb 100%)";
    verdictBannerBorder = "#2563eb";
    verdictBannerShadow = "0 4px 14px rgba(37, 99, 235, 0.25), inset 0 1px 0 rgba(255, 255, 255, 0.2)";
  } else {
    verdictBannerText = "No Official Price Listed Today";
    verdictBannerBg = "linear-gradient(180deg, #475569 0%, #334155 100%)";
    verdictBannerBorder = "#334155";
    verdictBannerShadow = "0 4px 14px rgba(51, 65, 85, 0.2), inset 0 1px 0 rgba(255, 255, 255, 0.2)";
  }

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
        <span>🏛️</span>
        <span>LOCAL PUNJAB COMMODITY RATES</span>
      </div>

      {/* Main Title */}
      <h2
        style={{
          fontSize: "2.3rem",
          fontWeight: 900,
          color: "var(--text-main)",
          marginBottom: "1.35rem",
          letterSpacing: "-0.03em",
          lineHeight: 1.15,
        }}
      >
        Official Price Verdict
      </h2>

      {/* Location Badge */}
      <div style={{ marginBottom: "1.25rem" }}>
        <div
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: "0.5rem",
            padding: "0.45rem 1.15rem",
            borderRadius: "9999px",
            background: "linear-gradient(135deg, #eff6ff 0%, #e0e7ff 100%)",
            border: "1.5px solid #bfdbfe",
            color: "#1e40af",
            fontSize: "0.88rem",
            fontWeight: 700,
            boxShadow: "0 1px 4px rgba(37, 99, 235, 0.08)",
          }}
        >
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src="/assets/location.jpg"
            alt="Location"
            style={{ width: "16px", height: "16px", objectFit: "cover", borderRadius: "3px" }}
          />
          <span>Location: {districtName}{isTehsilNotDistrict ? `, ${tehsilName}` : `, ${districtName}`}</span>
        </div>
      </div>

      {/* 2-Column Comparison Sub-Cards */}
      <div
        className="price-comparison-grid"
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(2, 1fr)",
          gap: "1.25rem",
          marginBottom: "1.75rem",
        }}
      >
        {/* Left Sub-Card: PSBA */}
        <div
          style={{
            background: hasPsbaPrice
              ? "linear-gradient(180deg, #f0fdf4 0%, #ffffff 100%)"
              : "linear-gradient(180deg, #f8fafc 0%, #ffffff 100%)",
            border: hasPsbaPrice ? "1.5px solid #a7f3d0" : "1.5px solid var(--border-light)",
            borderRadius: "18px",
            padding: "1.4rem 1.25rem",
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
            boxShadow: hasPsbaPrice
              ? "0 3px 10px rgba(16, 185, 129, 0.06)"
              : "0 3px 10px rgba(0, 0, 0, 0.03)",
          }}
        >
          <div>
            <div
              style={{
                fontSize: "0.72rem",
                fontWeight: 800,
                color: hasPsbaPrice ? "#065f46" : "var(--text-muted)",
                textTransform: "uppercase",
                letterSpacing: "0.06em",
                marginBottom: "0.75rem",
                display: "flex",
                alignItems: "center",
                gap: "0.35rem",
              }}
            >
              <span
                style={{
                  width: "7px",
                  height: "7px",
                  borderRadius: "50%",
                  background: hasPsbaPrice ? "#10b981" : "#94a3b8",
                }}
              />
              <span>PSBA SAHULAT BAZAAR</span>
            </div>
            <div
              style={{
                fontSize: "clamp(1.75rem, 4vw, 2.25rem)",
                fontWeight: 900,
                color: hasPsbaPrice ? "#065f46" : "var(--text-main)",
                letterSpacing: "-0.02em",
                lineHeight: 1.1,
                marginBottom: "0.25rem",
              }}
            >
              {psbaRate}
            </div>
            <div
              style={{
                fontSize: "0.85rem",
                color: "var(--text-body)",
                fontWeight: 600,
                marginBottom: "1.25rem",
              }}
            >
              {psbaUnit}
            </div>
          </div>
          <div
            style={{
              fontSize: "0.75rem",
              color: "var(--text-light)",
              display: "flex",
              alignItems: "center",
              gap: "0.35rem",
            }}
          >
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src="/assets/calendar.jpg"
              alt="Date"
              style={{ width: "13px", height: "13px", objectFit: "cover", borderRadius: "2px" }}
            />
            <span>{psbaDate.startsWith("Available") || psbaDate.startsWith("No") ? psbaDate : `Recorded: ${psbaDate}`}</span>
          </div>
        </div>

        {/* Right Sub-Card: AMIS */}
        <div
          style={{
            background: hasAmisPrice
              ? "linear-gradient(180deg, #eff6ff 0%, #ffffff 100%)"
              : "linear-gradient(180deg, #f8fafc 0%, #ffffff 100%)",
            border: hasAmisPrice ? "1.5px solid #bfdbfe" : "1.5px solid var(--border-light)",
            borderRadius: "18px",
            padding: "1.4rem 1.25rem",
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
            boxShadow: hasAmisPrice
              ? "0 3px 10px rgba(37, 99, 235, 0.05)"
              : "0 3px 10px rgba(0, 0, 0, 0.03)",
          }}
        >
          <div>
            <div
              style={{
                fontSize: "0.72rem",
                fontWeight: 800,
                color: hasAmisPrice ? "#1e40af" : "var(--text-muted)",
                textTransform: "uppercase",
                letterSpacing: "0.06em",
                marginBottom: "0.75rem",
                display: "flex",
                alignItems: "center",
                gap: "0.35rem",
              }}
            >
              <span
                style={{
                  width: "7px",
                  height: "7px",
                  borderRadius: "50%",
                  background: hasAmisPrice ? "#3b82f6" : "#94a3b8",
                }}
              />
              <span>AMIS MANDI RATE</span>
            </div>
            <div
              style={{
                fontSize: "clamp(1.75rem, 4vw, 2.1rem)",
                fontWeight: 900,
                color: hasAmisPrice ? "#1e3a8a" : "var(--text-main)",
                letterSpacing: "-0.02em",
                lineHeight: 1.1,
                marginBottom: "0.25rem",
              }}
            >
              {amisRateText}
            </div>
            <div
              style={{
                fontSize: "0.85rem",
                color: "var(--text-body)",
                marginBottom: "0.6rem",
              }}
            >
              {amisUnit}
            </div>
          </div>
          <div
            style={{
              fontSize: "0.75rem",
              color: "var(--text-muted)",
              lineHeight: 1.4,
            }}
          >
            {amisSubtext}
          </div>
        </div>
      </div>

      {/* Subsidized / Verdict Banner (3D Pill Effect) */}
      <div
        style={{
          background: verdictBannerBg,
          border: `1px solid ${verdictBannerBorder}`,
          borderRadius: "14px",
          padding: "1.05rem 1.25rem",
          textAlign: "center",
          fontWeight: 800,
          fontSize: "1.08rem",
          color: "#ffffff",
          letterSpacing: "0.01em",
          boxShadow: verdictBannerShadow,
          marginBottom: "1.25rem",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          gap: "0.5rem",
        }}
      >
        <span>🏛️</span>
        <span>{verdictBannerText}</span>
      </div>

      {/* Contextual Notices in Empty Space */}
      {/* 1. Tehsil vs District Notification */}
      {isTehsilNotDistrict && (
        <div
          style={{
            background: "linear-gradient(135deg, #f0fdf4 0%, #ecfdf5 100%)",
            border: "1.5px solid #a7f3d0",
            borderRadius: "14px",
            padding: "1.05rem 1.2rem",
            marginBottom: "1.15rem",
            boxShadow: "0 2px 8px rgba(16, 185, 129, 0.06)",
          }}
        >
          <div style={{ display: "flex", alignItems: "flex-start", gap: "0.75rem" }}>
            <span style={{ fontSize: "1.25rem", lineHeight: 1.2 }}>ℹ️</span>
            <div style={{ flex: 1 }}>
              <div style={{ fontSize: "0.86rem", fontWeight: 700, color: "#065f46", marginBottom: "0.25rem" }}>
                Tehsil Notice
              </div>
              <p style={{ fontSize: "0.84rem", color: "#047857", lineHeight: 1.5, margin: 0 }}>
                Punjab Sahulat Bazaars are available only in the districts, so go to PSBA Prices to view rates in <strong>{districtName}</strong> district.
              </p>
              <div style={{ marginTop: "0.6rem" }}>
                <Link
                  href={`/psba-prices?district=${encodeURIComponent(districtName)}`}
                  style={{
                    display: "inline-flex",
                    alignItems: "center",
                    gap: "0.35rem",
                    fontSize: "0.82rem",
                    fontWeight: 700,
                    color: "#065f46",
                    textDecoration: "underline",
                  }}
                >
                  View {districtName} PSBA Rates →
                </Link>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* 2. No Price Listed For Item Notification */}
      {!hasPsbaPrice && !hasAmisPrice && (
        <div
          style={{
            background: "linear-gradient(135deg, #fffbeb 0%, #fef3c7 100%)",
            border: "1.5px solid #fde68a",
            borderRadius: "14px",
            padding: "1.05rem 1.2rem",
            marginBottom: "1.15rem",
            boxShadow: "0 2px 8px rgba(217, 119, 6, 0.08)",
          }}
        >
          <div style={{ display: "flex", alignItems: "flex-start", gap: "0.75rem" }}>
            <span style={{ fontSize: "1.25rem", lineHeight: 1.2 }}>⚠️</span>
            <div style={{ flex: 1 }}>
              <div style={{ fontSize: "0.86rem", fontWeight: 700, color: "#92400e", marginBottom: "0.25rem" }}>
                Item Price Notice
              </div>
              <p style={{ fontSize: "0.84rem", color: "#b45309", lineHeight: 1.5, margin: 0 }}>
                Today no prices are listed for this specific item. Go into the PSBA or AMIS prices to see the latest daily prices.
              </p>
              <div style={{ marginTop: "0.65rem", display: "flex", flexWrap: "wrap", gap: "0.5rem" }}>
                <Link
                  href="/psba-prices"
                  style={{
                    display: "inline-flex",
                    alignItems: "center",
                    gap: "0.3rem",
                    padding: "0.35rem 0.8rem",
                    borderRadius: "6px",
                    background: "#ffffff",
                    border: "1px solid #fcd34d",
                    fontSize: "0.78rem",
                    fontWeight: 700,
                    color: "#92400e",
                    textDecoration: "none",
                  }}
                >
                  Check PSBA Prices →
                </Link>
                <Link
                  href="/amis-rates"
                  style={{
                    display: "inline-flex",
                    alignItems: "center",
                    gap: "0.3rem",
                    padding: "0.35rem 0.8rem",
                    borderRadius: "6px",
                    background: "#ffffff",
                    border: "1px solid #fcd34d",
                    fontSize: "0.78rem",
                    fontWeight: 700,
                    color: "#92400e",
                    textDecoration: "none",
                  }}
                >
                  Check AMIS Rates →
                </Link>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* 3. When Rates Are Listed: Quick Navigation Bar */}
      {(hasPsbaPrice || hasAmisPrice) && !isTehsilNotDistrict && (
        <div
          style={{
            background: "#f8fafc",
            border: "1px solid var(--border-light)",
            borderRadius: "12px",
            padding: "0.85rem 1.1rem",
            marginBottom: "1.15rem",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            gap: "0.6rem",
            flexWrap: "wrap",
          }}
        >
          <span style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}>
            Explore complete official daily commodity sheets:
          </span>
          <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
            <Link
              href="/psba-prices"
              style={{
                fontSize: "0.78rem",
                fontWeight: 700,
                color: "var(--primary-emerald)",
                textDecoration: "none",
              }}
            >
              PSBA Rates →
            </Link>
            <span style={{ color: "var(--border-light)" }}>•</span>
            <Link
              href="/amis-rates"
              style={{
                fontSize: "0.78rem",
                fontWeight: 700,
                color: "#2563eb",
                textDecoration: "none",
              }}
            >
              AMIS Mandi →
            </Link>
          </div>
        </div>
      )}

      {/* Attribution Footer Box */}
      <div
        style={{
          marginTop: "auto",
          background: "#f8fafc",
          border: "1px solid var(--border-light)",
          borderRadius: "14px",
          padding: "1.1rem 1.25rem",
          fontSize: "0.82rem",
          color: "var(--text-muted)",
          lineHeight: 1.6,
        }}
      >
        Rates are dynamically synced from the <strong>Punjab Sahulat Bazaars Authority (PSBA)</strong> and <strong>Agriculture Marketing Information Service (AMIS)</strong>.
      </div>
    </div>
  );
}
