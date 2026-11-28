"use client";

import { formatPriceRs } from "@/utils/commodityClassifier";

export default function PsbaPriceGrid({ prices = [], loading = false, selectedCategory = "All Items", districtName = "Punjab" }) {
  if (loading) {
    return (
      <div className="pix-card" style={{ padding: "3rem 2rem", background: "#ffffff", border: "1px solid var(--border-light)" }}>
        <div style={{ textAlign: "center", marginBottom: "1.5rem" }}>
          <div className="spinner" style={{ margin: "0 auto 1rem auto" }} />
          <div style={{ color: "var(--text-muted)", fontSize: "0.95rem", fontWeight: 600 }}>
            Loading official PSBA notified rates for {districtName}...
          </div>
        </div>
        {/* Skeleton Table Rows */}
        <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
          {[1, 2, 3, 4, 5, 6].map((i) => (
            <div
              key={i}
              style={{
                height: "44px",
                borderRadius: "8px",
                background: "linear-gradient(90deg, #f1f5f9 25%, #e2e8f0 50%, #f1f5f9 75%)",
                backgroundSize: "200% 100%",
                animation: "pulse 1.5s ease-in-out infinite",
              }}
            />
          ))}
        </div>
      </div>
    );
  }

  if (prices.length === 0) {
    return (
      <div
        className="pix-card"
        style={{
          padding: "3.5rem 2rem",
          textAlign: "center",
          background: "#ffffff",
          border: "1px solid var(--border-light)",
        }}
      >
        <div style={{ marginBottom: "1rem" }}>
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src="/assets/clipboard.jpg"
            alt="No records"
            style={{
              width: "56px",
              height: "56px",
              objectFit: "cover",
              borderRadius: "12px",
              margin: "0 auto",
              display: "block",
            }}
          />
        </div>
        <h3 style={{ fontSize: "1.25rem", fontWeight: 800, color: "#0b4f26", marginBottom: "0.4rem" }}>
          No PSBA Rates Found for {selectedCategory !== "All Items" ? selectedCategory : "Current Filter"}
        </h3>
        <p style={{ color: "var(--text-muted)", fontSize: "0.92rem", maxWidth: "460px", margin: "0 auto 1.25rem auto", lineHeight: 1.6 }}>
          No notified price items found for <strong>{districtName}</strong> under this section. Try selecting &quot;All Items&quot; or check back during morning bazaar trading hours.
        </p>
      </div>
    );
  }

  const getCategoryBadgeClass = (cat) => {
    switch (cat) {
      case "Vegetables":
        return { bg: "#ecfdf5", border: "#a7f3d0", color: "#065f46" };
      case "Fruits":
        return { bg: "#fffbeb", border: "#fde68a", color: "#92400e" };
      case "Grains":
        return { bg: "#fef3c7", border: "#fcd34d", color: "#78350f" };
      case "Meat & Eggs":
        return { bg: "#fef2f2", border: "#fecaca", color: "#991b1b" };
      case "Pulses":
        return { bg: "#f5f3ff", border: "#ddd6fe", color: "#5b21b6" };
      default:
        return { bg: "#f1f5f9", border: "#e2e8f0", color: "#334155" };
    }
  };

  return (
    <div
      className="pix-table-wrapper"
      style={{
        background: "#ffffff",
        border: "1px solid var(--border-light)",
        borderRadius: "14px",
        overflow: "hidden",
        boxShadow: "0 4px 15px -3px rgba(15, 23, 42, 0.05)",
      }}
    >
      <table className="institutional-price-table" style={{ width: "100%" }}>
        <thead>
          <tr style={{ background: "#0b4f26" }}>
            <th style={{ background: "#0b4f26", color: "#ffffff", fontWeight: 800, padding: "1.05rem 0.85rem", fontSize: "0.86rem", width: "50px", textAlign: "center", borderTopLeftRadius: "12px", borderBottom: "3px solid #d97706" }}>
              Sr. #
            </th>
            <th style={{ background: "#0b4f26", color: "#ffffff", fontWeight: 800, padding: "1.05rem 1rem", fontSize: "0.86rem", borderBottom: "3px solid #d97706" }}>
              Commodity / Item
            </th>
            <th style={{ background: "#0b4f26", color: "#ffffff", fontWeight: 800, padding: "1.05rem 0.75rem", fontSize: "0.86rem", textAlign: "center", borderBottom: "3px solid #d97706" }}>
              Category
            </th>
            <th style={{ background: "#0b4f26", color: "#ffffff", fontWeight: 800, padding: "1.05rem 0.75rem", fontSize: "0.86rem", textAlign: "center", borderBottom: "3px solid #d97706" }}>
              Unit
            </th>
            <th style={{ background: "#0b4f26", color: "#ffffff", fontWeight: 800, padding: "1.05rem 1rem", fontSize: "0.86rem", textAlign: "right", borderBottom: "3px solid #d97706" }}>
              PSBA Price (Rs)
            </th>
            <th style={{ background: "#0b4f26", color: "#ffffff", fontWeight: 800, padding: "1.05rem 1rem", fontSize: "0.86rem", textAlign: "right", borderBottom: "3px solid #d97706" }}>
              DC / Market Rate (Rs)
            </th>
            <th style={{ background: "#0b4f26", color: "#ffffff", fontWeight: 800, padding: "1.05rem 0.85rem", fontSize: "0.86rem", textAlign: "center", borderBottom: "3px solid #d97706" }}>
              Savings
            </th>
            <th style={{ background: "#0b4f26", color: "#ffffff", fontWeight: 800, padding: "1.05rem 0.85rem", fontSize: "0.86rem", textAlign: "center", borderTopRightRadius: "12px", borderBottom: "3px solid #d97706" }}>
              Authority
            </th>
          </tr>
        </thead>
        <tbody>
          {prices.map((item, idx) => {
            const catBadge = getCategoryBadgeClass(item.category);
            const psbaPrice = item.min_price || item.modal_price || item.price;
            const marketPrice = item.max_price && item.max_price !== psbaPrice ? item.max_price : (item.market_price || null);
            const savings = psbaPrice && marketPrice && Number(marketPrice) > Number(psbaPrice)
              ? Number(marketPrice) - Number(psbaPrice)
              : 0;

            const isEven = idx % 2 === 0;

            return (
              <tr
                key={item.id || idx}
                style={{
                  backgroundColor: isEven ? "#ffffff" : "#fbfdfc",
                  transition: "background-color 0.15s ease",
                  borderBottom: "1px solid #f1f5f9",
                }}
                onMouseEnter={(e) => {
                  e.currentTarget.style.backgroundColor = "#f0fdf4";
                }}
                onMouseLeave={(e) => {
                  e.currentTarget.style.backgroundColor = isEven ? "#ffffff" : "#fbfdfc";
                }}
              >
                {/* Index */}
                <td style={{ textAlign: "center", color: "var(--text-muted)", fontSize: "0.85rem", fontWeight: 600 }}>
                  {idx + 1}
                </td>

                {/* Commodity Name */}
                <td style={{ padding: "0.9rem 1rem" }}>
                  <div style={{ display: "flex", flexDirection: "column" }}>
                    <strong style={{ color: "var(--text-main)", fontSize: "0.96rem", fontWeight: 700 }}>
                      {item.commodity}
                    </strong>
                    {item.tehsil && item.tehsil !== districtName && (
                      <span style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
                        Mandi: {item.tehsil}
                      </span>
                    )}
                  </div>
                </td>

                {/* Category Badge */}
                <td style={{ textAlign: "center", padding: "0.75rem" }}>
                  <span
                    style={{
                      display: "inline-block",
                      fontSize: "0.75rem",
                      fontWeight: 700,
                      padding: "0.25rem 0.65rem",
                      borderRadius: "9999px",
                      background: catBadge.bg,
                      color: catBadge.color,
                      border: `1px solid ${catBadge.border}`,
                      letterSpacing: "0.02em",
                    }}
                  >
                    {item.category || "General"}
                  </span>
                </td>

                {/* Unit */}
                <td style={{ textAlign: "center", padding: "0.75rem" }}>
                  <span
                    className="pill-badge"
                    style={{
                      fontSize: "0.78rem",
                      padding: "0.25rem 0.6rem",
                      fontWeight: 600,
                      background: "#f1f5f9",
                      color: "#334155",
                    }}
                  >
                    {item.unit ? `1 ${item.unit}` : "1 Kg"}
                  </span>
                </td>

                {/* PSBA Rate (Formatted Rs. XXX.00) */}
                <td style={{ textAlign: "right", padding: "0.9rem 1rem" }}>
                  <span
                    style={{
                      fontFamily: "var(--font-heading)",
                      fontWeight: 800,
                      fontSize: "1.08rem",
                      color: psbaPrice ? "#0b4f26" : "var(--text-light)",
                    }}
                  >
                    {formatPriceRs(psbaPrice)}
                  </span>
                </td>

                {/* DC / Market Rate (Formatted Rs. XXX.00) */}
                <td style={{ textAlign: "right", padding: "0.9rem 1rem" }}>
                  {marketPrice && marketPrice > 0 ? (
                    <span style={{ color: "var(--text-body)", fontSize: "0.92rem", fontWeight: 600 }}>
                      {formatPriceRs(marketPrice)}
                    </span>
                  ) : (
                    <span style={{ color: "var(--text-light)", fontSize: "0.82rem", fontStyle: "italic" }}>
                      Regulated
                    </span>
                  )}
                </td>

                {/* Savings */}
                <td style={{ textAlign: "center", padding: "0.75rem" }}>
                  {savings > 0 ? (
                    <span
                      style={{
                        display: "inline-flex",
                        alignItems: "center",
                        gap: "0.25rem",
                        fontSize: "0.75rem",
                        fontWeight: 800,
                        color: "#065f46",
                        background: "#dcfce7",
                        border: "1px solid #86efac",
                        padding: "0.22rem 0.55rem",
                        borderRadius: "6px",
                      }}
                    >
                      Save {formatPriceRs(savings)}
                    </span>
                  ) : (
                    <span
                      style={{
                        fontSize: "0.74rem",
                        color: "#047857",
                        fontWeight: 600,
                        background: "#ecfdf5",
                        padding: "0.2rem 0.5rem",
                        borderRadius: "6px",
                      }}
                    >
                      Subsidized
                    </span>
                  )}
                </td>

                {/* Authority */}
                <td style={{ textAlign: "center", padding: "0.75rem" }}>
                  <span
                    style={{
                      display: "inline-block",
                      fontSize: "0.72rem",
                      fontWeight: 700,
                      color: "#0b4f26",
                      background: "#f0fdf4",
                      border: "1px solid #bbf7d0",
                      padding: "0.2rem 0.55rem",
                      borderRadius: "9999px",
                      textTransform: "uppercase",
                      letterSpacing: "0.04em",
                    }}
                  >
                    PSBA Punjab
                  </span>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
