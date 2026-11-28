"use client";

import { useState, Suspense } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useAuth } from "@/hooks/useAuth";
import { getGoogleLoginUrl } from "@/utils/api";

function RegisterContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { register } = useAuth();

  const isFromScan = searchParams.get("redirect") === "scan" || searchParams.get("reason") === "auth_required";

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [agreeTerms, setAgreeTerms] = useState(true);
  const [errorMsg, setErrorMsg] = useState("");
  const [successMsg, setSuccessMsg] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setErrorMsg("");
    setSuccessMsg("");

    if (!agreeTerms) {
      setErrorMsg("Please accept the Terms of Service to create your account.");
      return;
    }

    if (password.length < 6) {
      setErrorMsg("Password must be at least 6 characters long.");
      return;
    }

    setSubmitting(true);
    try {
      await register(email, password);
      setSuccessMsg("Account created! Please check your inbox and verify your email before logging in.");
      setTimeout(() => {
        const nextUrl = isFromScan ? "/login?verified=pending&redirect=scan" : "/login?verified=pending";
        router.push(nextUrl);
      }, 3000);
    } catch (err) {
      setErrorMsg(err.message || "Registration failed. This email may already be registered.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div
      style={{
        minHeight: "75vh",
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
        <div style={{ marginBottom: "1.75rem" }}>
          <span className="pill-badge pill-emerald" style={{ marginBottom: "0.5rem" }}>
            Free Registration
          </span>
          <h1 style={{ fontSize: "1.85rem", fontWeight: 800, color: "var(--text-main)" }}>
            Create Your Account
          </h1>
          <p style={{ color: "var(--text-muted)", fontSize: "0.92rem", marginTop: "0.25rem" }}>
            Get 5 free AI food scans every day. No credit card required.
          </p>
        </div>

        {/* Scan Notice Alert for new users */}
        {isFromScan && (
          <div
            style={{
              padding: "0.85rem 1rem",
              borderRadius: "var(--radius-md)",
              background: "#ecfdf5",
              border: "1px solid #a7f3d0",
              color: "#065f46",
              fontSize: "0.88rem",
              textAlign: "left",
              marginBottom: "1.25rem",
              display: "flex",
              alignItems: "center",
              gap: "0.5rem",
              lineHeight: 1.45,
            }}
          >
            <span style={{ fontSize: "1.1rem" }}>🔒</span>
            <span>
              Please create a free account (or log in) to analyze your food photo and get 5 free daily AI scans!
            </span>
          </div>
        )}

        {/* Notices */}
        {errorMsg && (
          <div
            style={{
              padding: "0.85rem 1rem",
              borderRadius: "var(--radius-md)",
              background: "#fef2f2",
              border: "1px solid #fee2e2",
              color: "#b91c1c",
              fontSize: "0.88rem",
              textAlign: "left",
              marginBottom: "1.25rem",
            }}
          >
            {errorMsg}
          </div>
        )}

        {successMsg && (
          <div
            style={{
              padding: "0.85rem 1rem",
              borderRadius: "var(--radius-md)",
              background: "#f0fdf4",
              border: "1px solid #dcfce7",
              color: "#15803d",
              fontSize: "0.88rem",
              textAlign: "left",
              marginBottom: "1.25rem",
            }}
          >
            {successMsg}
          </div>
        )}

        {/* Continue with Google */}
        <a
          href={getGoogleLoginUrl()}
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            gap: "0.75rem",
            width: "100%",
            borderRadius: "var(--radius-pill)",
            border: "1px solid #cbd5e1",
            background: "#ffffff",
            padding: "0.8rem 1.25rem",
            fontSize: "0.95rem",
            fontWeight: 600,
            color: "var(--text-main)",
            cursor: "pointer",
            textDecoration: "none",
            boxShadow: "0 1px 2px rgba(0,0,0,0.05)",
            transition: "all 0.15s ease",
            marginBottom: "1.5rem",
          }}
          className="google-btn"
        >
          <svg width="20" height="20" viewBox="0 0 48 48">
            <path fill="#EA4335" d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z"/>
            <path fill="#4285F4" d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z"/>
            <path fill="#FBBC05" d="M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z"/>
            <path fill="#34A853" d="M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z"/>
          </svg>
          <span>Continue with Google</span>
        </a>

        {/* Or Divider */}
        <div
          style={{
            display: "flex",
            alignItems: "center",
            margin: "1.25rem 0",
            color: "var(--text-muted)",
            fontSize: "0.82rem",
          }}
        >
          <div style={{ flex: 1, borderBottom: "1px solid var(--border-light)" }} />
          <span style={{ padding: "0 0.75rem" }}>or register with email</span>
          <div style={{ flex: 1, borderBottom: "1px solid var(--border-light)" }} />
        </div>

        {/* Email & Password Form */}
        <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: "0.9rem" }}>
          <input
            type="email"
            placeholder="Email address"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="form-input"
          />

          <input
            type="password"
            placeholder="Choose Password (min. 6 characters)"
            required
            minLength={6}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="form-input"
          />

          {/* Terms Checkbox */}
          <div style={{ display: "flex", alignItems: "flex-start", gap: "0.6rem", textAlign: "left", fontSize: "0.82rem", color: "var(--text-body)", margin: "0.25rem 0" }}>
            <input
              type="checkbox"
              id="terms"
              checked={agreeTerms}
              onChange={(e) => setAgreeTerms(e.target.checked)}
              style={{ marginTop: "0.2rem", cursor: "pointer" }}
            />
            <label htmlFor="terms" style={{ cursor: "pointer", lineHeight: 1.4 }}>
              I agree to FoodGuard Punjab&apos;s Terms of Service and Privacy Policy.
            </label>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="btn-primary"
            style={{ width: "100%", padding: "0.85rem", fontSize: "0.98rem", marginTop: "0.5rem" }}
          >
            {submitting ? "Creating Account..." : "Create Free Account"}
          </button>
        </form>

        <div style={{ marginTop: "1.75rem", fontSize: "0.9rem", color: "var(--text-muted)" }}>
          Already have an account?{" "}
          <Link
            href={isFromScan ? "/login?redirect=scan" : "/login"}
            style={{ color: "var(--primary-emerald)", fontWeight: 700, textDecoration: "underline" }}
          >
            Sign in
          </Link>
        </div>
      </div>
    </div>
  );
}

export default function RegisterPage() {
  return (
    <Suspense fallback={<div style={{ textAlign: "center", padding: "4rem" }}>Loading...</div>}>
      <RegisterContent />
    </Suspense>
  );
}
