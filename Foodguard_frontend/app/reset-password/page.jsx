"use client";

import { useState, useEffect, Suspense } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { apiVerifyPasswordResetToken } from "@/utils/api";

function ResetPasswordContent() {
  const router = useRouter();
  const searchParams = useSearchParams();

  const [token, setToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    const qToken = searchParams.get("token");
    if (qToken) {
      setToken(qToken);
    }
  }, [searchParams]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setMessage("");
    setError("");

    if (newPassword !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    if (newPassword.length < 6) {
      setError("Password must be at least 6 characters.");
      return;
    }

    if (!token.trim()) {
      setError("Password reset token is missing.");
      return;
    }

    setSubmitting(true);
    try {
      const res = await apiVerifyPasswordResetToken(token, newPassword);
      setMessage(res.msg || res.message || "Password updated successfully! Redirecting to login...");
      setTimeout(() => {
        router.push("/login");
      }, 2000);
    } catch (err) {
      setError(err.message || "Failed to reset password. The token may be expired or invalid.");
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
        <span className="pill-badge pill-emerald" style={{ marginBottom: "0.5rem" }}>
          Security
        </span>
        <h1 style={{ fontSize: "1.75rem", fontWeight: 800, color: "var(--text-main)", marginBottom: "0.5rem" }}>
          Set New Password
        </h1>
        <p style={{ color: "var(--text-muted)", fontSize: "0.9rem", marginBottom: "1.5rem" }}>
          Enter your new password below to regain full account access.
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
          {!searchParams.get("token") && (
            <input
              type="text"
              placeholder="Paste verification token"
              required
              value={token}
              onChange={(e) => setToken(e.target.value)}
              className="form-input"
            />
          )}

          <input
            type="password"
            placeholder="New password (min 6 chars)"
            required
            minLength={6}
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            className="form-input"
          />

          <input
            type="password"
            placeholder="Confirm new password"
            required
            minLength={6}
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            className="form-input"
          />

          <button
            type="submit"
            disabled={submitting}
            className="btn-primary"
            style={{ width: "100%", padding: "0.85rem" }}
          >
            {submitting ? "Updating Password..." : "Update Password"}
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

export default function ResetPasswordPage() {
  return (
    <Suspense fallback={<div style={{ textAlign: "center", padding: "4rem" }}>Loading...</div>}>
      <ResetPasswordContent />
    </Suspense>
  );
}
