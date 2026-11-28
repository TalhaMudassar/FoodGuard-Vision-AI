"use client";

import { useState, useMemo } from "react";
import InstitutionalHeaderBanner from "@/components/prices/InstitutionalHeaderBanner";
import InstitutionalControlBar from "@/components/prices/InstitutionalControlBar";
import CategorySectionTabs from "@/components/prices/CategorySectionTabs";
import AmisPriceGrid from "@/components/prices/AmisPriceGrid";
import BuyCreditsBanner from "@/components/common/BuyCreditsBanner";
import { usePunjabPrices } from "@/hooks/usePunjabPrices";
import { computeCategoryCounts, formatLastUpdatedTimestamp } from "@/utils/commodityClassifier";

export default function AmisRatesPage() {
  const [selectedDistrict, setSelectedDistrict] = useState("Lahore");
  const [selectedTehsil, setSelectedTehsil] = useState("");
  const [selectedCategory, setSelectedCategory] = useState("All Items");
  const [searchQuery, setSearchQuery] = useState("");
  const { prices, loading, lastUpdated } = usePunjabPrices(selectedDistrict, "AMIS", selectedTehsil);

  const handleDistrictChange = (newDist) => {
    setSelectedDistrict(newDist);
    setSelectedTehsil("");
  };

  // Compute live item counts for all 5 categories
  const categoryCounts = useMemo(() => computeCategoryCounts(prices), [prices]);

  // Three-level filtering: Tehsil + Category + Instant Search
  const filteredPrices = useMemo(() => {
    let result = prices;

    if (selectedTehsil) {
      const cleanTarget = selectedTehsil.toLowerCase().replace(/[^a-z0-9]/g, "");
      result = result.filter((p) => {
        if (!p.tehsil) return true;
        const cleanTeh = p.tehsil.toLowerCase().replace(/[^a-z0-9]/g, "");
        return cleanTeh === cleanTarget || cleanTeh.includes(cleanTarget) || cleanTarget.includes(cleanTeh);
      });
    }

    if (selectedCategory && selectedCategory !== "All Items") {
      result = result.filter((p) => (p.category || "").toLowerCase() === selectedCategory.toLowerCase());
    }

    if (searchQuery.trim()) {
      const q = searchQuery.toLowerCase();
      result = result.filter(
        (p) =>
          (p.commodity && p.commodity.toLowerCase().includes(q)) ||
          (p.tehsil && p.tehsil.toLowerCase().includes(q))
      );
    }
    return result;
  }, [prices, selectedTehsil, selectedCategory, searchQuery]);

  return (
    <div style={{ background: "#f8fafc", minHeight: "100vh" }}>
      {/* 1. Top Institutional Header Banner (Unified Emerald & Gold) */}
      <InstitutionalHeaderBanner
        authorityBadge="Agriculture Marketing Information Service-(AMIS)"
        title="Price Dashboard"
        subtitle="Latest AMIS Market Prices Across Punjab"
        tagline="Daily mandi wholesale intelligence and agricultural market commodity rates across Punjab."
      />

      <div className="container" style={{ paddingTop: "2.5rem", paddingBottom: "4rem" }}>
        {/* 2. Control & Filter Bar (District, City/Mandi, Category Dropdown, Search) */}
        <InstitutionalControlBar
          selectedDistrict={selectedDistrict}
          onDistrictChange={handleDistrictChange}
          selectedTehsil={selectedTehsil}
          onTehsilChange={setSelectedTehsil}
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
              Today&apos;s Price List for {selectedDistrict}
              {selectedTehsil ? ` — ${selectedTehsil}` : " (All Mandis)"}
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
              <span>Wholesale Mandi Quotes ({filteredPrices.length} Items)</span>
            </span>
          </div>
        </div>

        {/* 4. Category Section Tabs */}
        <CategorySectionTabs
          selectedCategory={selectedCategory}
          onCategoryChange={setSelectedCategory}
          counts={categoryCounts}
        />

        {/* 5. Unified AMIS Rate Table */}
        <div style={{ marginBottom: "3.5rem" }}>
          <AmisPriceGrid
            prices={filteredPrices}
            loading={loading}
            selectedCategory={selectedCategory}
            districtName={selectedDistrict}
          />
        </div>

        {/* Support & Quota CTA */}
        <BuyCreditsBanner />
      </div>
    </div>
  );
}
