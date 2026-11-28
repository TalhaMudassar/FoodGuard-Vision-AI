"use client";

import { useState } from "react";
import Link from "next/link";

const CATEGORIES = {
  "Protein & Poultry": [
    {
      name: "Chicken Thighs",
      category: "Poultry",
      calories: 209,
      protein: "26.0 g",
      carbs: "0.0 g",
      fat: "10.9 g",
    },
    {
      name: "Farm Eggs (Anday)",
      category: "Poultry",
      calories: 143,
      protein: "12.6 g",
      carbs: "0.8 g",
      fat: "9.5 g",
    },
    {
      name: "Beef Boneless",
      category: "Red Meat",
      calories: 250,
      protein: "26.0 g",
      carbs: "0.0 g",
      fat: "15.0 g",
    },
    {
      name: "Mutton / Goat",
      category: "Red Meat",
      calories: 294,
      protein: "25.0 g",
      carbs: "0.0 g",
      fat: "21.0 g",
    },
  ],
  "Vegetables & Fruits": [
    {
      name: "Potato (Aloo) — Raw, flesh only",
      category: "Vegetables",
      calories: 77,
      protein: "2.0 g",
      carbs: "17.5 g",
      fat: "0.1 g",
    },
    {
      name: "Onion (Piyaz) — Raw",
      category: "Vegetables",
      calories: 40,
      protein: "1.1 g",
      carbs: "9.3 g",
      fat: "0.1 g",
    },
    {
      name: "Tomato (Tamatar) — Red, ripe, raw",
      category: "Vegetables",
      calories: 18,
      protein: "0.9 g",
      carbs: "3.9 g",
      fat: "0.2 g",
    },
    {
      name: "Apple (Seb) — Raw, with skin",
      category: "Fresh Fruit",
      calories: 52,
      protein: "0.3 g",
      carbs: "13.8 g",
      fat: "0.2 g",
    },
    {
      name: "Banana (Kela) — Raw",
      category: "Fresh Fruit",
      calories: 89,
      protein: "1.1 g",
      carbs: "22.8 g",
      fat: "0.3 g",
    },
  ],
  "Grains & Staples": [
    {
      name: "Basmati Super Rice — Uncooked grain",
      category: "Grains",
      calories: 356,
      protein: "7.9 g",
      carbs: "77.0 g",
      fat: "0.6 g",
    },
    {
      name: "Wheat Flour (Chakki Atta) — Whole wheat",
      category: "Staples",
      calories: 340,
      protein: "13.2 g",
      carbs: "72.0 g",
      fat: "2.5 g",
    },
    {
      name: "Whole Corn / Maize — Raw sweet corn kernels",
      category: "Grains",
      calories: 86,
      protein: "3.2 g",
      carbs: "19.0 g",
      fat: "1.2 g",
    },
  ],
  "Pulses & Condiments (Dry/Raw State)": [
    {
      name: "Daal Chana (Split Chickpeas) — Dry",
      category: "Pulses",
      calories: 364,
      protein: "19.0 g",
      carbs: "61.0 g",
      fat: "6.0 g",
    },
    {
      name: "Daal Moong Washed (Split Mung Bean) — Dry",
      category: "Pulses",
      calories: 347,
      protein: "24.0 g",
      carbs: "63.0 g",
      fat: "1.2 g",
    },
    {
      name: "Daal Masoor (Red Lentils) — Dry",
      category: "Pulses",
      calories: 352,
      protein: "25.0 g",
      carbs: "60.0 g",
      fat: "1.0 g",
    },
    {
      name: "Garlic (Desi/China) — Raw cloves",
      category: "Condiments",
      calories: 149,
      protein: "6.4 g",
      carbs: "33.0 g",
      fat: "0.5 g",
    },
  ],
};

export default function CommonFoodsGrid() {
  const [activeCategory, setActiveCategory] = useState("Protein & Poultry");

  return (
    <section
      style={{
        padding: "5rem 0 5.5rem 0",
        background: "linear-gradient(180deg, #f0fdf4 0%, #ecfdf5 50%, #f0fdf4 100%)",
        borderTop: "1px solid #dcfce7",
        borderBottom: "1px solid #dcfce7",
      }}
    >
      <div className="container">
        {/* Section Heading */}
        <div style={{ textAlign: "center", marginBottom: "3rem" }}>
          <div className="pill-badge pill-emerald" style={{ marginBottom: "0.85rem", fontSize: "0.82rem" }}>
            City Market Rates
          </div>
          <h2
            style={{
              fontSize: "2.3rem",
              fontWeight: 800,
              marginBottom: "0.6rem",
              color: "var(--text-main)",
              letterSpacing: "-0.02em",
            }}
          >
            Check Today&apos;s Prices in Your City
          </h2>
          <p
            style={{
              color: "var(--text-body)",
              fontSize: "1.05rem",
              maxWidth: "620px",
              margin: "0 auto",
              lineHeight: 1.6,
            }}
          >
            Explore the latest available market prices for your city.
          </p>
        </div>

        {/* Category Filter Pills */}
        <div
          style={{
            display: "flex",
            justifyContent: "center",
            flexWrap: "wrap",
            gap: "0.6rem",
            marginBottom: "2.5rem",
          }}
        >
          {Object.keys(CATEGORIES).map((cat) => (
            <button
              key={cat}
              type="button"
              onClick={() => setActiveCategory(cat)}
              className={`pill-badge ${activeCategory === cat ? "pill-emerald" : ""}`}
              style={{
                cursor: "pointer",
                padding: "0.6rem 1.25rem",
                fontSize: "0.92rem",
                fontWeight: 700,
                border: activeCategory === cat ? "1px solid #10b981" : "1px solid rgba(16, 185, 129, 0.25)",
                background: activeCategory === cat ? "#10b981" : "#ffffff",
                color: activeCategory === cat ? "#ffffff" : "var(--text-main)",
                boxShadow: "0 2px 6px rgba(16, 185, 129, 0.06)",
                transition: "all 0.15s ease",
              }}
            >
              {cat}
            </button>
          ))}
        </div>

        {/* Grid of Food Cards */}
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 260px), 1fr))",
            gap: "1.5rem",
          }}
        >
          {CATEGORIES[activeCategory].map((food) => (
            <div
              key={food.name}
              className="pix-card responsive-card"
              style={{
                padding: "1.6rem",
                background: "#ffffff",
                borderRadius: "16px",
                border: "1px solid rgba(16, 185, 129, 0.18)",
                boxShadow: "0 4px 18px rgba(16, 185, 129, 0.06)",
                display: "flex",
                flexDirection: "column",
                justifyContent: "space-between",
                transition: "transform 0.2s ease, box-shadow 0.2s ease",
              }}
            >
              <div>
                {/* Food Header: Category & Calories */}
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "flex-start",
                    gap: "0.5rem",
                    marginBottom: "1.3rem",
                  }}
                >
                  <div style={{ flex: 1 }}>
                    <span
                      style={{
                        display: "inline-block",
                        fontSize: "0.72rem",
                        fontWeight: 700,
                        color: "var(--primary-emerald)",
                        textTransform: "uppercase",
                        letterSpacing: "0.05em",
                        marginBottom: "0.25rem",
                      }}
                    >
                      {food.category}
                    </span>
                    <h3 style={{ fontSize: "1.18rem", fontWeight: 800, color: "var(--text-main)", letterSpacing: "-0.01em", lineHeight: 1.25 }}>
                      {food.name}
                    </h3>
                  </div>
                  <span
                    className="pill-badge"
                    style={{
                      fontSize: "0.75rem",
                      padding: "0.25rem 0.65rem",
                      fontWeight: 700,
                      background: "#f0fdf4",
                      color: "#166534",
                      border: "1px solid #bbf7d0",
                      whiteSpace: "nowrap",
                    }}
                  >
                    {food.calories} kcal / 100g
                  </span>
                </div>

                {/* Soft Pink Nutrition Cards (Protein, Carbs, Fat) */}
                <div
                  style={{
                    display: "grid",
                    gridTemplateColumns: "repeat(3, 1fr)",
                    gap: "0.5rem",
                    marginBottom: "1.4rem",
                  }}
                >
                  <div className="nutrition-mini-card">
                    <div className="nutrition-mini-card-value">{food.protein}</div>
                    <div className="nutrition-mini-card-label">PROTEIN</div>
                  </div>
                  <div className="nutrition-mini-card">
                    <div className="nutrition-mini-card-value">{food.carbs}</div>
                    <div className="nutrition-mini-card-label">CARBS</div>
                  </div>
                  <div className="nutrition-mini-card">
                    <div className="nutrition-mini-card-value">{food.fat}</div>
                    <div className="nutrition-mini-card-label">FAT</div>
                  </div>
                </div>
              </div>

              {/* 3D Dark Green CTA Button */}
              <Link
                href="/psba-prices"
                className="btn-3d-city-prices"
              >
                Check City Prices →
              </Link>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
