"use client";

import { PUNJAB_DISTRICTS, getCitiesForDistrict } from "@/utils/punjabCities";

export default function PriceFilterBar({
  searchQuery,
  onSearchChange,
  selectedDistrict,
  onDistrictChange,
  selectedTehsil,
  onTehsilChange,
  tehsilList,
  selectedSource,
  onSourceChange,
  dateBadge,
  totalCount = 0,
}) {
  const currentCities = (tehsilList && tehsilList.length > 0)
    ? tehsilList
    : getCitiesForDistrict(selectedDistrict);

  return (
    <div
      className="pix-card"
      style={{
        padding: "1.5rem",
        background: "#ffffff",
        marginBottom: "2rem",
      }}
    >
      <div
        style={{
          display: "grid",
          gridTemplateColumns: onTehsilChange
            ? "repeat(auto-fit, minmax(200px, 1fr))"
            : "repeat(auto-fit, minmax(220px, 1fr))",
          gap: "1rem",
          alignItems: "center",
        }}
      >
        {/* Instant Search Input */}
        <div>
          <label
            style={{
              display: "flex",
              alignItems: "center",
              gap: "0.4rem",
              fontSize: "0.78rem",
              fontWeight: 700,
              color: "var(--text-muted)",
              textTransform: "uppercase",
              letterSpacing: "0.04em",
              marginBottom: "0.35rem",
            }}
          >
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src="/assets/search.jpg"
              alt="Search"
              style={{
                width: "16px",
                height: "16px",
                objectFit: "cover",
                borderRadius: "3px",
              }}
            />
            <span>Search Commodity</span>
          </label>
          <input
            type="text"
            placeholder="Search Chicken, Potato, Onion, Tomato..."
            value={searchQuery}
            onChange={(e) => onSearchChange(e.target.value)}
            className="form-input"
          />
        </div>

        {/* Level 1: Punjab District Selector */}
        <div>
          <label
            style={{
              display: "flex",
              alignItems: "center",
              gap: "0.4rem",
              fontSize: "0.78rem",
              fontWeight: 700,
              color: "var(--text-muted)",
              textTransform: "uppercase",
              letterSpacing: "0.04em",
              marginBottom: "0.35rem",
            }}
          >
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src="/assets/location.jpg"
              alt="Location"
              style={{
                width: "16px",
                height: "16px",
                objectFit: "cover",
                borderRadius: "3px",
              }}
            />
            <span>{onTehsilChange ? "1. Select District" : "Punjab City / District"}</span>
          </label>
          <select
            value={selectedDistrict}
            onChange={(e) => {
              const newDist = e.target.value;
              onDistrictChange(newDist);
              if (onTehsilChange) onTehsilChange("");
            }}
            className="form-select"
            style={{ width: "100%" }}
          >
            {PUNJAB_DISTRICTS.map((city) => (
              <option key={city} value={city}>
                {city}
              </option>
            ))}
          </select>
        </div>

        {/* Level 2: District Tehsil / City Selector (when onTehsilChange is provided) */}
        {onTehsilChange && (
          <div>
            <label
              style={{
                display: "flex",
                alignItems: "center",
                gap: "0.4rem",
                fontSize: "0.78rem",
                fontWeight: 700,
                color: "var(--text-muted)",
                textTransform: "uppercase",
                letterSpacing: "0.04em",
                marginBottom: "0.35rem",
              }}
            >
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src="/assets/location.jpg"
                alt="Mandi City Location"
                style={{
                  width: "16px",
                  height: "16px",
                  objectFit: "cover",
                  borderRadius: "3px",
                }}
              />
              <span>2. Select City / Mandi</span>
            </label>
            <select
              value={selectedTehsil || ""}
              onChange={(e) => onTehsilChange(e.target.value)}
              className="form-select"
              style={{ width: "100%" }}
            >
              <option value="">All Mandis &amp; Cities ({selectedDistrict})</option>
              {currentCities.map((city) => (
                <option key={city} value={city}>
                  {city}
                </option>
              ))}
            </select>
          </div>
        )}

        {/* Source Filter if provided */}
        {onSourceChange && (
          <div>
            <label
              style={{
                display: "block",
                fontSize: "0.78rem",
                fontWeight: 700,
                color: "var(--text-muted)",
                textTransform: "uppercase",
                letterSpacing: "0.04em",
                marginBottom: "0.35rem",
              }}
            >
              🏛️ Data Source
            </label>
            <div style={{ display: "flex", gap: "0.4rem" }}>
              {["ALL", "PSBA", "AMIS"].map((src) => (
                <button
                  key={src}
                  type="button"
                  onClick={() => onSourceChange(src)}
                  className={`pill-badge ${selectedSource === src ? "pill-emerald" : ""}`}
                  style={{
                    cursor: "pointer",
                    padding: "0.55rem 0.9rem",
                    border: selectedSource === src ? "1px solid #10b981" : "1px solid var(--border-light)",
                    fontWeight: 700,
                  }}
                >
                  {src === "ALL" ? "All Sources" : src}
                </button>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Status Bar */}
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          flexWrap: "wrap",
          gap: "0.75rem",
          marginTop: "1.25rem",
          paddingTop: "1rem",
          borderTop: "1px solid var(--border-light)",
          fontSize: "0.85rem",
          color: "var(--text-muted)",
        }}
      >
        <div>
          Showing <strong style={{ color: "var(--text-main)" }}>{totalCount}</strong> verified commodities in{" "}
          <strong style={{ color: "var(--primary-emerald)" }}>{selectedDistrict}</strong>
          {selectedTehsil ? (
            <span>
              {" "}› Mandi / City: <strong style={{ color: "var(--primary-emerald)" }}>{selectedTehsil}</strong>
            </span>
          ) : (
            <span> (All Mandis)</span>
          )}
        </div>
        {dateBadge && (
          <div
            className="pill-badge pill-blue"
            style={{
              fontSize: "0.78rem",
              display: "inline-flex",
              alignItems: "center",
              gap: "0.4rem",
            }}
          >
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src="/assets/calendar.jpg"
              alt="Calendar"
              style={{
                width: "15px",
                height: "15px",
                objectFit: "cover",
                borderRadius: "3px",
              }}
            />
            <span>Price Date: {dateBadge}</span>
          </div>
        )}
      </div>
    </div>
  );
}
