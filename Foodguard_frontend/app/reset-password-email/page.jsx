"use client";

import { useState } from "react";
import Link from "next/link";
import { apiSendPasswordResetEmail } from "@/utils/api";

export default function ResetPasswordEmailPage() {
  const [email, setEmail] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    setMessage("");
    setError("");
    setSubmitting(true);

    try {
      const res = await apiSendPasswordResetEmail(email);
      setMessage(res.msg || res.message || "If this email is registered, a password reset link has been sent to your inbox.");
    } catch (err) {
      setError(err.message || "Failed to send password reset email. Please try again.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div
      style={{
        minHeight: "70vh",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        padding: "3rem 1.5rem",
      }}
    >
      <div
        className="pix-card"
        style={{
          width: "100%",
          maxWidth: "460px",
          padding: "2.75rem 2.25rem",
          background: "#ffffff",
          textAlign: "center",
        }}
      >
        <span className="pill-badge pill-blue" style={{ marginBottom: "0.5rem" }}>
          Account Recovery
        </span>
        <h1 style={{ fontSize: "1.75rem", fontWeight: 800, color: "var(--text-main)", marginBottom: "0.5rem" }}>
          Reset Your Password
        </h1>
        <p style={{ color: "var(--text-muted)", fontSize: "0.9rem", marginBottom: "1.5rem" }}>
          Enter the email address registered with your FoodGuard account and we&apos;ll send you a password reset link.
        </p>

        {error && (
          <div
            style={{
              padding: "0.75rem 1rem",
              borderRadius: "var(--radius-md)",
              background: "#fef2f2",
              border: "1px solid #fee2e2",
              color: "#b91c1c",
              fontSize: "0.85rem",
              textAlign: "left",
              marginBottom: "1rem",
            }}
          >
            {error}
          </div>
        )}

        {message && (
          <div
            style={{
              padding: "0.75rem 1rem",
              borderRadius: "var(--radius-md)",
              background: "#f0fdf4",
              border: "1px solid #dcfce7",
              color: "#15803d",
              fontSize: "0.85rem",
              textAlign: "left",
              marginBottom: "1rem",
            }}
          >
            {message}
          </div>
        )}

        <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
          <input
            type="email"
            placeholder="Enter your account email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="form-input"
          />

          <button
            type="submit"
            disabled={submitting}
            className="btn-primary"
            style={{ width: "100%", padding: "0.85rem" }}
          >
            {submitting ? "Sending Reset Email..." : "Send Reset Link"}
          </button>
        </form>

        <div style={{ marginTop: "1.75rem", fontSize: "0.88rem" }}>
          <Link href="/login" style={{ color: "var(--text-muted)", textDecoration: "underline" }}>
            ← Back to Sign In
          </Link>
        </div>
      </div>
    </div>
  );
}
