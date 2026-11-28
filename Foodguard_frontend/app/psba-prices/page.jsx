"use client";

import { useState, useMemo } from "react";
import InstitutionalHeaderBanner from "@/components/prices/InstitutionalHeaderBanner";
import InstitutionalControlBar from "@/components/prices/InstitutionalControlBar";
import CategorySectionTabs from "@/components/prices/CategorySectionTabs";
import PsbaPriceGrid from "@/components/prices/PsbaPriceGrid";
import BuyCreditsBanner from "@/components/common/BuyCreditsBanner";
import { usePunjabPrices } from "@/hooks/usePunjabPrices";
import { computeCategoryCounts, formatLastUpdatedTimestamp } from "@/utils/commodityClassifier";

export default function PsbaPricesPage() {
  const [selectedCity, setSelectedCity] = useState("Lahore");
  const [selectedCategory, setSelectedCategory] = useState("All Items");
  const [searchQuery, setSearchQuery] = useState("");
  const { prices, loading, lastUpdated } = usePunjabPrices(selectedCity, "PSBA");

  // Compute live item counts for all 5 categories
  const categoryCounts = useMemo(() => computeCategoryCounts(prices), [prices]);

  // Two-level filtering: Category + Instant Search
  const filteredPrices = useMemo(() => {
    let list = prices;
    if (selectedCategory && selectedCategory !== "All Items") {
      list = list.filter((p) => (p.category || "").toLowerCase() === selectedCategory.toLowerCase());
    }
    if (searchQuery.trim()) {
      const q = searchQuery.toLowerCase();
      list = list.filter(
        (p) =>
          (p.commodity && p.commodity.toLowerCase().includes(q)) ||
          (p.tehsil && p.tehsil.toLowerCase().includes(q))
      );
    }
    return list;
  }, [prices, selectedCategory, searchQuery]);

  return (
    <div style={{ background: "#f8fafc", minHeight: "100vh" }}>
      {/* 1. Top Institutional Header Banner (Exact PSBA Government Standard) */}
      <InstitutionalHeaderBanner
        authorityBadge="Punjab Sahulat Bazaars Authority-(PSBA)"
        title="Price Dashboard"
        subtitle="Latest PSBA Prices Across Punjab"
        tagline="Ensuring access to quality daily essentials at notified prices across Punjab."
      />

      <div className="container" style={{ paddingTop: "2.5rem", paddingBottom: "4rem" }}>
        {/* 2. Control & Filter Bar (Exact Placement Below Header) */}
        <InstitutionalControlBar
          selectedDistrict={selectedCity}
          onDistrictChange={setSelectedCity}
          selectedCategory={selectedCategory}
          onCategoryChange={setSelectedCategory}
          searchQuery={searchQuery}
          onSearchChange={setSearchQuery}
        />

        {/* 3. Price List Container Header (Exact Formatting) */}
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "flex-end",
            flexWrap: "wrap",
            gap: "1rem",
            marginBottom: "1.25rem",
            paddingBottom: "0.85rem",
            borderBottom: "2px solid #e2e8f0",
          }}
        >
          <div>
            <h2
              style={{
                fontSize: "clamp(1.4rem, 3vw, 1.85rem)",
                fontWeight: 800,
                color: "#0b4f26",
                marginBottom: "0.3rem",
                letterSpacing: "-0.02em",
              }}
            >
              Today&apos;s Price List for {selectedCity}
            </h2>
            <div
              style={{
                fontSize: "0.9rem",
                color: "#64748b",
                fontWeight: 500,
                display: "flex",
                alignItems: "center",
                gap: "0.45rem",
              }}
            >
              {/* Clock / Calendar Icon */}
              <svg
                width="14"
                height="14"
                viewBox="0 0 24 24"
                fill="none"
                stroke="#64748b"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <circle cx="12" cy="12" r="10" />
                <polyline points="12 6 12 12 16 14" />
              </svg>
              <span>Last updated: {formatLastUpdatedTimestamp(lastUpdated)}</span>
            </div>
          </div>

          {/* District Status Badge */}
          <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
            <span
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: "0.4rem",
                fontSize: "0.8rem",
                fontWeight: 700,
                color: "#065f46",
                background: "#ecfdf5",
                border: "1px solid #a7f3d0",
                padding: "0.35rem 0.85rem",
                borderRadius: "9999px",
              }}
            >
              <span
                style={{
                  width: "8px",
                  height: "8px",
                  borderRadius: "50%",
                  background: "#10b981",
                  display: "inline-block",
                }}
              />
              <span>Live Notified Rates ({filteredPrices.length} Items)</span>
            </span>
          </div>
        </div>

        {/* 4. Category Section Tabs */}
        <CategorySectionTabs
          selectedCategory={selectedCategory}
          onCategoryChange={setSelectedCategory}
          counts={categoryCounts}
        />

        {/* 5. Rate Comparison Table */}
        <div style={{ marginBottom: "3.5rem" }}>
          <PsbaPriceGrid
            prices={filteredPrices}
            loading={loading}
            selectedCategory={selectedCategory}
            districtName={selectedCity}
          />
        </div>

        {/* Support & Quota CTA */}
        <BuyCreditsBanner />
      </div>
    </div>
  );
}
