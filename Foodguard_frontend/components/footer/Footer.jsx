"use client";

import Link from "next/link";
import { POPULAR_CITIES, slugifyCity } from "@/utils/punjabCities";

export default function Footer() {
  const currentYear = new Date().getFullYear();

  const handleCopyEmail = (e) => {
    e.preventDefault();
    navigator.clipboard.writeText("talhamudassar200@gmail.com");
    alert("Email copied to clipboard: talhamudassar200@gmail.com");
  };

  return (
    <footer
      style={{
        background: "#0f172a",
        color: "#94a3b8",
        paddingTop: "4.5rem",
        paddingBottom: "3rem",
        marginTop: "5rem",
        borderTop: "1px solid #1e293b",
      }}
    >
      <div className="container">
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 220px), 1fr))",
            gap: "2.5rem",
            marginBottom: "3.5rem",
          }}
        >
          {/* Col 1: Platform Overview */}
          <div>
            <div
              style={{
                display: "flex",
                alignItems: "center",
                gap: "0.6rem",
                marginBottom: "1rem",
              }}
            >
              <img
                src="/icon.png"
                alt="FoodGuard Logo"
                style={{
                  width: "36px",
                  height: "36px",
                  borderRadius: "10px",
                  objectFit: "contain",
                }}
              />
              <span
                style={{
                  fontFamily: "var(--font-heading)",
                  fontSize: "1.35rem",
                  fontWeight: 800,
                  color: "#ffffff",
                  letterSpacing: "-0.02em",
                }}
              >
                FoodGuard
              </span>
            </div>
            <p style={{ fontSize: "0.88rem", lineHeight: 1.6, marginBottom: "1.25rem" }}>
              Punjab&apos;s authoritative AI-driven food freshness, clinical nutrition, and live PSBA & AMIS commodity price transparency network.
            </p>
            <div style={{ display: "inline-block", background: "#1e293b", padding: "0.5rem 0.9rem", borderRadius: "8px", fontSize: "0.82rem" }}>
              <span style={{ color: "#38bdf8" }}>Official Data Sources:</span> PSBA (psba.gop.pk) & AMIS (amis.pk)
            </div>
          </div>

          {/* Col 2: Quick Navigation */}
          <div>
            <h4
              style={{
                color: "#ffffff",
                fontSize: "0.95rem",
                fontWeight: 700,
                textTransform: "uppercase",
                letterSpacing: "0.05em",
                marginBottom: "1.2rem",
              }}
            >
              Platform Navigation
            </h4>
            <ul style={{ listStyle: "none", display: "flex", flexDirection: "column", gap: "0.65rem", fontSize: "0.9rem" }}>
              <li>
                <Link href="/" style={{ transition: "color 0.15s" }} className="footer-link">
                  AI Food Freshness Scanner
                </Link>
              </li>
              <li>
                <Link href="/psba-prices" style={{ transition: "color 0.15s" }} className="footer-link">
                  PSBA Sahulat Bazaar Daily Rates
                </Link>
              </li>
              <li>
                <Link href="/amis-rates" style={{ transition: "color 0.15s" }} className="footer-link">
                  AMIS Sabzi Mandi Wholesale Prices
                </Link>
              </li>
              <li>
                <Link href="/about" style={{ transition: "color 0.15s" }} className="footer-link">
                  About AMIS & PSBA Research
                </Link>
              </li>
              <li>
                <Link href="/login" style={{ transition: "color 0.15s" }} className="footer-link">
                  Sign In / User Portal
                </Link>
              </li>
            </ul>
          </div>

          {/* Col 3: Popular Punjab City Prices */}
          <div>
            <h4
              style={{
                color: "#ffffff",
                fontSize: "0.95rem",
                fontWeight: 700,
                textTransform: "uppercase",
                letterSpacing: "0.05em",
                marginBottom: "1.2rem",
              }}
            >
              City Daily Rates
            </h4>
            <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem" }}>
              {POPULAR_CITIES.slice(0, 10).map((city) => (
                <Link
                  key={city}
                  href={`/psba-prices/${slugifyCity(city)}`}
                  style={{
                    background: "#1e293b",
                    color: "#cbd5e1",
                    padding: "0.3rem 0.65rem",
                    borderRadius: "6px",
                    fontSize: "0.78rem",
                    transition: "all 0.15s",
                  }}
                  className="city-tag"
                >
                  {city}
                </Link>
              ))}
            </div>
          </div>

          {/* Col 4: Purchasing Credits & Support */}
          <div>
            <h4
              style={{
                color: "#ffffff",
                fontSize: "0.95rem",
                fontWeight: 700,
                textTransform: "uppercase",
                letterSpacing: "0.05em",
                marginBottom: "1.2rem",
              }}
            >
              Support & Extra Credits
            </h4>
            <p style={{ fontSize: "0.85rem", lineHeight: 1.6, marginBottom: "1rem" }}>
              Need extra AI scan credits, enterprise API access, or support? Contact our technical team:
            </p>
            <div style={{ display: "flex", flexDirection: "column", gap: "0.6rem" }}>
              <a
                href="mailto:talhamudassar200@gmail.com"
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  gap: "0.55rem",
                  background: "#10b981",
                  color: "#ffffff",
                  padding: "0.55rem 1rem",
                  borderRadius: "8px",
                  fontSize: "0.85rem",
                  fontWeight: 600,
                  textDecoration: "none",
                  maxWidth: "100%",
                  wordBreak: "break-all",
                }}
              >
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src="/assets/email.jpg"
                  alt="Email"
                  style={{
                    width: "16px",
                    height: "16px",
                    objectFit: "cover",
                    borderRadius: "3px",
                    display: "inline-block",
                    flexShrink: 0,
                  }}
                />
                <span>talhamudassar200@gmail.com</span>
              </a>
              <button
                type="button"
                onClick={handleCopyEmail}
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  justifyContent: "center",
                  gap: "0.5rem",
                  background: "#1e293b",
                  border: "1px solid #334155",
                  color: "#cbd5e1",
                  padding: "0.45rem 1rem",
                  borderRadius: "8px",
                  fontSize: "0.8rem",
                  cursor: "pointer",
                }}
              >
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src="/assets/clipboard.jpg"
                  alt="Clipboard"
                  style={{
                    width: "14px",
                    height: "14px",
                    objectFit: "cover",
                    borderRadius: "3px",
                    display: "inline-block",
                  }}
                />
                <span>Copy Support Email</span>
              </button>
            </div>
          </div>
        </div>

        {/* Clinical Disclaimer & Copyright */}
        <div
          style={{
            borderTop: "1px solid #1e293b",
            paddingTop: "2rem",
            fontSize: "0.78rem",
            lineHeight: 1.6,
            color: "#64748b",
            textAlign: "center",
          }}
        >
          <p style={{ marginBottom: "0.75rem" }}>
            <strong>AI Clinical Disclaimer:</strong> FoodGuard uses advanced computer vision and artificial intelligence algorithms to provide food recognition, freshness estimates, and macro calculations. Physical cross-validation (smell, touch, internal temperature, and local mandi inspections) should always be conducted before dietary consumption or commercial purchasing.
          </p>
          <p>
            © {currentYear} FoodGuard Punjab. All rights reserved. Data independently matched with Directorate of Agriculture (Economics & Marketing) AMIS Punjab and Punjab Sahulat Bazaars Authority (PSBA).
          </p>
        </div>
      </div>
    </footer>
  );
}
