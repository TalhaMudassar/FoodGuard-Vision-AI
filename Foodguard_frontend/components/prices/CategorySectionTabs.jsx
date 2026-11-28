"use client";

import { COMMODITY_CATEGORIES } from "@/utils/commodityClassifier";

export default function CategorySectionTabs({
  selectedCategory = "All Items",
  onCategoryChange,
  counts = {},
}) {
  return (
    <div
      style={{
        display: "flex",
        alignItems: "center",
        gap: "0.6rem",
        overflowX: "auto",
        paddingBottom: "0.5rem",
        marginBottom: "1.5rem",
        WebkitOverflowScrolling: "touch",
        scrollbarWidth: "none",
        msOverflowStyle: "none",
      }}
    >
      {COMMODITY_CATEGORIES.map((cat) => {
        const isActive = selectedCategory === cat;
        const count = counts[cat] !== undefined ? counts[cat] : 0;

        return (
          <button
            key={cat}
            type="button"
            onClick={() => onCategoryChange(cat)}
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: "0.5rem",
              padding: "0.6rem 1.15rem",
              borderRadius: "9999px",
              fontSize: "0.88rem",
              fontWeight: 700,
              whiteSpace: "nowrap",
              cursor: "pointer",
              transition: "all 0.18s cubic-bezier(0.16, 1, 0.3, 1)",
              border: isActive ? "2px solid #d97706" : "1.5px solid #e2e8f0",
              background: isActive
                ? "linear-gradient(135deg, #0b4f26 0%, #116934 100%)"
                : "#ffffff",
              color: isActive ? "#ffffff" : "#334155",
              boxShadow: isActive
                ? "0 4px 12px rgba(11, 79, 38, 0.28)"
                : "0 1px 3px rgba(0, 0, 0, 0.04)",
              outline: "none",
            }}
          >
            <span>{cat}</span>
            <span
              style={{
                fontSize: "0.75rem",
                fontWeight: 800,
                padding: "0.15rem 0.5rem",
                borderRadius: "9999px",
                background: isActive ? "rgba(255, 255, 255, 0.22)" : "#f1f5f9",
                color: isActive ? "#fef08a" : "#64748b",
                minWidth: "22px",
                textAlign: "center",
              }}
            >
              {count}
            </span>
          </button>
        );
      })}
    </div>
  );
}
