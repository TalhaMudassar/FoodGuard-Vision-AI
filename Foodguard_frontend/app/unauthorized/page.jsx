"use client";

import Link from "next/link";

export default function UnauthorizedPage() {
  return (
    <div
      style={{
        minHeight: "70vh",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        padding: "3rem 1.5rem",
        textAlign: "center",
      }}
    >
      <div
        className="pix-card"
        style={{
          maxWidth: "500px",
          width: "100%",
          padding: "3.5rem 2.5rem",
          background: "#ffffff",
        }}
      >
        <div
          style={{
            width: "64px",
            height: "64px",
            margin: "0 auto 1.5rem auto",
            borderRadius: "50%",
            background: "var(--red-subtle)",
            border: "1px solid var(--red-border)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            color: "var(--red-dark)",
            fontWeight: 800,
            fontSize: "1.5rem",
          }}
        >
          403
        </div>

        <span className="pill-badge pill-red" style={{ marginBottom: "0.75rem" }}>
          Access Restricted
        </span>

        <h1 style={{ fontSize: "1.85rem", fontWeight: 800, color: "var(--text-main)", marginBottom: "0.6rem" }}>
          Unauthorized Access
        </h1>

        <p style={{ color: "var(--text-body)", fontSize: "0.95rem", lineHeight: 1.6, marginBottom: "2rem" }}>
          You do not have administrative privileges to access this area. If you believe this is an error, please sign in with an administrator account.
        </p>

        <div style={{ display: "flex", gap: "0.75rem", justifyContent: "center" }}>
          <Link href="/" className="btn-primary" style={{ fontSize: "0.9rem" }}>
            Return to Home
          </Link>
          <Link href="/login" className="btn-outline" style={{ fontSize: "0.9rem" }}>
            Sign In with Another Account
          </Link>
        </div>
      </div>
    </div>
  );
}
