"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "@/hooks/useAuth";

export default function Navbar() {
  const pathname = usePathname();
  const { user, creditsRemaining, isAdmin, logout, loading } = useAuth();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
  }, []);

  const isActive = (path) => {
    if (path === "/" && pathname === "/") return true;
    if (path !== "/" && pathname.startsWith(path)) return true;
    return false;
  };

  return (
    <header
      style={{
        position: "sticky",
        top: 0,
        zIndex: 1000,
        width: "100%",
        background: "rgba(255, 255, 255, 0.94)",
        backdropFilter: "blur(12px)",
        WebkitBackdropFilter: "blur(12px)",
        borderBottom: "1px solid var(--border-light)",
        boxShadow: "0 2px 12px rgba(0, 0, 0, 0.05)",
        transition: "all 0.2s ease",
      }}
    >
      <div
        className="container"
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          height: "72px",
        }}
      >
        {/* Brand Logo */}
        <Link
          href="/"
          style={{
            display: "flex",
            alignItems: "center",
            gap: "0.6rem",
            textDecoration: "none",
          }}
        >
          <img
            src="/icon.png"
            alt="FoodGuard Logo"
            style={{
              width: "38px",
              height: "38px",
              borderRadius: "10px",
              objectFit: "contain",
              boxShadow: "0 2px 6px rgba(16, 185, 129, 0.2)",
            }}
          />
          <div>
            <div
              style={{
                fontFamily: "var(--font-heading)",
                fontSize: "1.35rem",
                fontWeight: 800,
                color: "var(--text-main)",
                letterSpacing: "-0.02em",
                lineHeight: 1.1,
              }}
            >
              FoodGuard
            </div>
            <div
              style={{
                fontSize: "0.68rem",
                fontWeight: 600,
                color: "var(--text-muted)",
                letterSpacing: "0.02em",
                textTransform: "uppercase",
              }}
            >
              FOOD AI ANALYSIS and Price Intelligence
            </div>
          </div>
        </Link>

        {/* Desktop Navigation Links */}
        <nav
          style={{
            display: "none",
            alignItems: "center",
            gap: "1.5rem",
          }}
          className="desktop-nav"
        >
          <Link
            href="/"
            style={{
              fontWeight: 600,
              fontSize: "0.92rem",
              color: isActive("/") ? "var(--primary-emerald)" : "var(--text-body)",
              transition: "color 0.15s ease",
            }}
          >
            Home
          </Link>

          <Link
            href="/psba-prices"
            style={{
              fontWeight: 600,
              fontSize: "0.92rem",
              color: isActive("/psba-prices") ? "var(--primary-emerald)" : "var(--text-body)",
              transition: "color 0.15s ease",
            }}
          >
            PSBA Prices
          </Link>

          <Link
            href="/amis-rates"
            style={{
              fontWeight: 600,
              fontSize: "0.92rem",
              color: isActive("/amis-rates") ? "var(--primary-emerald)" : "var(--text-body)",
              transition: "color 0.15s ease",
            }}
          >
            AMIS Rates
          </Link>

          <Link
            href="/about"
            style={{
              fontWeight: 600,
              fontSize: "0.92rem",
              color: isActive("/about") ? "var(--primary-emerald)" : "var(--text-body)",
              transition: "color 0.15s ease",
            }}
          >
            About
          </Link>

          {/* CRITICAL RULE: Render the Admin Portal link ONLY when user is Admin */}
          {mounted && isAdmin && (
            <Link
              href="/admin"
              style={{
                fontWeight: 700,
                fontSize: "0.88rem",
                color: "#dc2626",
                background: "#fef2f2",
                border: "1px solid #fee2e2",
                padding: "0.35rem 0.85rem",
                borderRadius: "var(--radius-pill)",
                transition: "all 0.15s ease",
              }}
            >
              🛡️ Admin Portal
            </Link>
          )}
        </nav>

        {/* Right CTA / Auth Status */}
        <div
          style={{
            display: "none",
            alignItems: "center",
            gap: "0.85rem",
          }}
          className="desktop-nav"
        >
          {!mounted || loading ? (
            <div style={{ fontSize: "0.85rem", color: "var(--text-muted)" }}>...</div>
          ) : user ? (
            <div style={{ display: "flex", alignItems: "center", gap: "0.75rem" }}>
              {/* Credit Balance Pill (Without ⚡ logo/emoji) */}
              <div
                className="pill-badge pill-emerald"
                title="Daily AI Scans remaining (resets daily at 00:00 PKT)"
              >
                {creditsRemaining} Scans Left
              </div>

              {/* User Dashboard Link */}
              <Link
                href="/user"
                className="btn-outline"
                style={{
                  padding: "0.45rem 1rem",
                  fontSize: "0.88rem",
                  fontWeight: 600,
                }}
              >
                Dashboard
              </Link>

              {/* Logout Button */}
              <button
                type="button"
                onClick={logout}
                style={{
                  background: "transparent",
                  border: "none",
                  color: "var(--text-muted)",
                  fontSize: "0.88rem",
                  fontWeight: 500,
                  cursor: "pointer",
                  padding: "0.4rem 0.6rem",
                }}
              >
                Logout
              </button>
            </div>
          ) : (
            <div style={{ display: "flex", alignItems: "center", gap: "0.6rem" }}>
              <Link
                href="/login"
                className="btn-outline"
                style={{
                  padding: "0.5rem 1.1rem",
                  fontSize: "0.9rem",
                }}
              >
                Log In
              </Link>
              <Link
                href="/register"
                className="btn-primary"
                style={{
                  padding: "0.5rem 1.25rem",
                  fontSize: "0.9rem",
                }}
              >
                Sign Up
              </Link>
            </div>
          )}
        </div>

        {/* Mobile Hamburger Button */}
        <button
          type="button"
          onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
          aria-label="Toggle Navigation Menu"
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            width: "40px",
            height: "40px",
            background: "#ffffff",
            border: "1px solid var(--border-light)",
            borderRadius: "var(--radius-md)",
            cursor: "pointer",
          }}
          className="mobile-hamburger"
        >
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round">
            {mobileMenuOpen ? (
              <>
                <line x1="18" y1="6" x2="6" y2="18" />
                <line x1="6" y1="6" x2="18" y2="18" />
              </>
            ) : (
              <>
                <line x1="3" y1="12" x2="21" y2="12" />
                <line x1="3" y1="6" x2="21" y2="6" />
                <line x1="3" y1="18" x2="21" y2="18" />
              </>
            )}
          </svg>
        </button>
      </div>

      {/* Mobile Drawer Menu */}
      {mobileMenuOpen && (
        <div
          style={{
            background: "#ffffff",
            borderTop: "1px solid var(--border-light)",
            padding: "1.25rem 1.5rem",
            display: "flex",
            flexDirection: "column",
            gap: "1rem",
          }}
        >
          <Link
            href="/"
            onClick={() => setMobileMenuOpen(false)}
            style={{ fontWeight: 600, color: isActive("/") ? "var(--primary-emerald)" : "var(--text-main)" }}
          >
            Home
          </Link>
          <Link
            href="/psba-prices"
            onClick={() => setMobileMenuOpen(false)}
            style={{ fontWeight: 600, color: isActive("/psba-prices") ? "var(--primary-emerald)" : "var(--text-main)" }}
          >
            PSBA Prices
          </Link>
          <Link
            href="/amis-rates"
            onClick={() => setMobileMenuOpen(false)}
            style={{ fontWeight: 600, color: isActive("/amis-rates") ? "var(--primary-emerald)" : "var(--text-main)" }}
          >
            AMIS Rates
          </Link>
          <Link
            href="/about"
            onClick={() => setMobileMenuOpen(false)}
            style={{ fontWeight: 600, color: isActive("/about") ? "var(--primary-emerald)" : "var(--text-main)" }}
          >
            About
          </Link>

          {mounted && isAdmin && (
            <Link
              href="/admin"
              onClick={() => setMobileMenuOpen(false)}
              style={{ fontWeight: 700, color: "#dc2626" }}
            >
              🛡️ Admin Portal
            </Link>
          )}

          <div style={{ height: "1px", background: "var(--border-light)", margin: "0.5rem 0" }} />

          {mounted && user ? (
            <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
              <div className="pill-badge pill-emerald">{creditsRemaining} Scans Remaining</div>
              <Link
                href="/user"
                onClick={() => setMobileMenuOpen(false)}
                className="btn-outline"
                style={{ textAlign: "center" }}
              >
                User Dashboard
              </Link>
              <button
                type="button"
                onClick={() => {
                  logout();
                  setMobileMenuOpen(false);
                }}
                className="btn-outline"
                style={{ color: "#dc2626" }}
              >
                Logout
              </button>
            </div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
              <Link
                href="/login"
                onClick={() => setMobileMenuOpen(false)}
                className="btn-outline"
                style={{ textAlign: "center" }}
              >
                Log In
              </Link>
              <Link
                href="/register"
                onClick={() => setMobileMenuOpen(false)}
                className="btn-primary"
                style={{ textAlign: "center" }}
              >
                Sign Up Free
              </Link>
            </div>
          )}
        </div>
      )}
    </header>
  );
}
