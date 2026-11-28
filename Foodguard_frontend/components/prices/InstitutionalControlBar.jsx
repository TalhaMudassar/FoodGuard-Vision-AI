"use client";

import { PUNJAB_DISTRICTS, getCitiesForDistrict } from "@/utils/punjabCities";
import { COMMODITY_CATEGORIES } from "@/utils/commodityClassifier";

export default function InstitutionalControlBar({
  selectedDistrict = "Lahore",
  onDistrictChange,
  selectedTehsil = "",
  onTehsilChange,
  tehsilList = [],
  selectedCategory = "All Items",
  onCategoryChange,
  searchQuery = "",
  onSearchChange,
}) {
  const currentCities =
    tehsilList && tehsilList.length > 0
      ? tehsilList
      : getCitiesForDistrict(selectedDistrict);

  return (
    <div
      className="pix-card"
      style={{
        padding: "1.5rem 1.75rem",
        background: "#ffffff",
        border: "1px solid var(--border-light)",
        borderRadius: "16px",
        boxShadow: "0 10px 25px -5px rgba(15, 23, 42, 0.06)",
        marginBottom: "1.75rem",
      }}
    >
      <div
        style={{
          display: "grid",
          gridTemplateColumns: onTehsilChange
            ? "repeat(auto-fit, minmax(210px, 1fr))"
            : "repeat(auto-fit, minmax(240px, 1fr))",
          gap: "1.25rem",
          alignItems: "flex-end",
        }}
      >
        {/* 1. Select District Dropdown */}
        <div>
          <label
            htmlFor="psba-district-select"
            style={{
              display: "flex",
              alignItems: "center",
              gap: "0.45rem",
              fontSize: "0.82rem",
              fontWeight: 700,
              color: "#0b4f26",
              textTransform: "uppercase",
              letterSpacing: "0.04em",
              marginBottom: "0.45rem",
            }}
          >
            {/* Location Pin Icon */}
            <svg
              width="15"
              height="15"
              viewBox="0 0 24 24"
              fill="none"
              stroke="#0b4f26"
              strokeWidth="2.5"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z" />
              <circle cx="12" cy="10" r="3" />
            </svg>
            <span>Select District</span>
          </label>
          <div style={{ position: "relative" }}>
            <select
              id="psba-district-select"
              value={selectedDistrict}
              onChange={(e) => {
                const newDist = e.target.value;
                onDistrictChange(newDist);
                if (onTehsilChange) onTehsilChange("");
              }}
              className="form-select"
              style={{
                width: "100%",
                height: "46px",
                fontSize: "0.95rem",
                fontWeight: 600,
                color: "var(--text-main)",
                borderRadius: "10px",
                border: "1.5px solid #cbd5e1",
                background: "#ffffff",
                padding: "0 2.25rem 0 0.95rem",
                cursor: "pointer",
              }}
            >
              {PUNJAB_DISTRICTS.map((dist) => (
                <option key={dist} value={dist}>
                  {dist}
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* 2. Optional: Select Tehsil / Mandi for AMIS */}
        {onTehsilChange && (
          <div>
            <label
              htmlFor="psba-tehsil-select"
              style={{
                display: "flex",
                alignItems: "center",
                gap: "0.45rem",
                fontSize: "0.82rem",
                fontWeight: 700,
                color: "#0b4f26",
                textTransform: "uppercase",
                letterSpacing: "0.04em",
                marginBottom: "0.45rem",
              }}
            >
              <svg
                width="15"
                height="15"
                viewBox="0 0 24 24"
                fill="none"
                stroke="#0b4f26"
                strokeWidth="2.5"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" />
                <polyline points="9 22 9 12 15 12 15 22" />
              </svg>
              <span>Select City / Mandi</span>
            </label>
            <select
              id="psba-tehsil-select"
              value={selectedTehsil || ""}
              onChange={(e) => onTehsilChange(e.target.value)}
              className="form-select"
              style={{
                width: "100%",
                height: "46px",
                fontSize: "0.95rem",
                fontWeight: 600,
                color: "var(--text-main)",
                borderRadius: "10px",
                border: "1.5px solid #cbd5e1",
                background: "#ffffff",
                padding: "0 2.25rem 0 0.95rem",
                cursor: "pointer",
              }}
            >
              <option value="">All Mandis ({selectedDistrict})</option>
              {currentCities.map((city) => (
                <option key={city} value={city}>
                  {city}
                </option>
              ))}
            </select>
          </div>
        )}

        {/* 3. Select Category Dropdown */}
        <div>
          <label
            htmlFor="psba-category-select"
            style={{
              display: "flex",
              alignItems: "center",
              gap: "0.45rem",
              fontSize: "0.82rem",
              fontWeight: 700,
              color: "#0b4f26",
              textTransform: "uppercase",
              letterSpacing: "0.04em",
              marginBottom: "0.45rem",
            }}
          >
            {/* Grid / Section Icon */}
            <svg
              width="15"
              height="15"
              viewBox="0 0 24 24"
              fill="none"
              stroke="#0b4f26"
              strokeWidth="2.5"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <rect x="3" y="3" width="7" height="7" />
              <rect x="14" y="3" width="7" height="7" />
              <rect x="14" y="14" width="7" height="7" />
              <rect x="3" y="14" width="7" height="7" />
            </svg>
            <span>Select Category</span>
          </label>
          <select
            id="psba-category-select"
            value={selectedCategory === "All Items" ? "All Categories" : selectedCategory}
            onChange={(e) => {
              const val = e.target.value;
              onCategoryChange(val === "All Categories" ? "All Items" : val);
            }}
            className="form-select"
            style={{
              width: "100%",
              height: "46px",
              fontSize: "0.95rem",
              fontWeight: 600,
              color: "var(--text-main)",
              borderRadius: "10px",
              border: "1.5px solid #cbd5e1",
              background: "#ffffff",
              padding: "0 2.25rem 0 0.95rem",
              cursor: "pointer",
            }}
          >
            <option value="All Categories">All Categories</option>
            {COMMODITY_CATEGORIES.filter((c) => c !== "All Items").map((cat) => (
              <option key={cat} value={cat}>
                {cat}
              </option>
            ))}
          </select>
        </div>

        {/* 4. Quick Search Input */}
        <div>
          <label
            htmlFor="psba-search-input"
            style={{
              display: "flex",
              alignItems: "center",
              gap: "0.45rem",
              fontSize: "0.82rem",
              fontWeight: 700,
              color: "#0b4f26",
              textTransform: "uppercase",
              letterSpacing: "0.04em",
              marginBottom: "0.45rem",
            }}
          >
            {/* Search Glass Icon */}
            <svg
              width="15"
              height="15"
              viewBox="0 0 24 24"
              fill="none"
              stroke="#0b4f26"
              strokeWidth="2.5"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <circle cx="11" cy="11" r="8" />
              <line x1="21" y1="21" x2="16.65" y2="16.65" />
            </svg>
            <span>Quick Search</span>
          </label>
          <div style={{ position: "relative" }}>
            <input
              id="psba-search-input"
              type="text"
              placeholder="Search Potato, Onion, Chicken..."
              value={searchQuery}
              onChange={(e) => onSearchChange(e.target.value)}
              className="form-input"
              style={{
                width: "100%",
                height: "46px",
                fontSize: "0.95rem",
                borderRadius: "10px",
                border: "1.5px solid #cbd5e1",
                background: "#ffffff",
                padding: "0 1rem",
              }}
            />
            {searchQuery && (
              <button
                type="button"
                onClick={() => onSearchChange("")}
                style={{
                  position: "absolute",
                  right: "10px",
                  top: "50%",
                  transform: "translateY(-50%)",
                  background: "transparent",
                  border: "none",
                  cursor: "pointer",
                  color: "var(--text-muted)",
                  fontSize: "1rem",
                  padding: "4px",
                }}
                title="Clear search"
              >
                ✕
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
