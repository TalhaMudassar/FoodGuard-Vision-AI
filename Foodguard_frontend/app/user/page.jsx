"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/hooks/useAuth";
import { apiGetTransactions, apiUpdateLocation, apiResendVerificationEmail } from "@/utils/api";
import { PUNJAB_DISTRICTS } from "@/utils/punjabCities";
import { formatPakistanDateTime } from "@/utils/dateFormatter";

export default function UserDashboardPage() {
  const router = useRouter();
  const { user, creditsRemaining, dailyCredits, bonusCredits, loading, logout, refreshUser } = useAuth();

  const [transactions, setTransactions] = useState([]);
  const [loadingTx, setLoadingTx] = useState(false);
  const [selectedDistrict, setSelectedDistrict] = useState("Lahore");
  const [updatingLocation, setUpdatingLocation] = useState(false);
  const [locationSuccess, setLocationSuccess] = useState(false);
  const [resendingEmail, setResendingEmail] = useState(false);
  const [emailNotice, setEmailNotice] = useState("");

  useEffect(() => {
    if (!loading && !user) {
      router.push("/login");
    }
  }, [user, loading, router]);

  useEffect(() => {
    if (user?.selected_district) {
      setSelectedDistrict(user.selected_district);
    }
  }, [user]);

  useEffect(() => {
    if (user) {
      setLoadingTx(true);
      apiGetTransactions()
        .then((data) => {
          if (Array.isArray(data)) setTransactions(data);
        })
        .catch(() => {})
        .finally(() => setLoadingTx(false));
    }
  }, [user]);

  const handleUpdateLocation = async (e) => {
    e.preventDefault();
    setUpdatingLocation(true);
    setLocationSuccess(false);
    try {
      await apiUpdateLocation(selectedDistrict, selectedDistrict);
      await refreshUser();
      setLocationSuccess(true);
      setTimeout(() => setLocationSuccess(false), 3000);
    } catch (err) {
      alert("Failed to update location preference: " + err.message);
    } finally {
      setUpdatingLocation(false);
    }
  };

  const handleResendEmail = async () => {
    if (!user?.email) return;
    setResendingEmail(true);
    setEmailNotice("");
    try {
      const res = await apiResendVerificationEmail(user.email);
      setEmailNotice(res.msg || "Verification email has been sent. Please check your inbox.");
    } catch (err) {
      setEmailNotice("Error: " + err.message);
    } finally {
      setResendingEmail(false);
    }
  };

  const handleCopyEmail = () => {
    navigator.clipboard.writeText("talhamudassar200@gmail.com");
    alert("Email copied to clipboard: talhamudassar200@gmail.com");
  };

  if (loading || !user) {
    return (
      <div style={{ textAlign: "center", padding: "6rem 2rem", color: "var(--text-muted)" }}>
        Loading user account...
      </div>
    );
  }

  return (
    <div style={{ padding: "3.5rem 0", background: "var(--bg-page)" }}>
      <div className="container" style={{ maxWidth: "860px" }}>
        {/* Top Header Card */}
        <div
          className="pix-card"
          style={{
            padding: "2.5rem 2rem",
            background: "#ffffff",
            marginBottom: "2rem",
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "space-between",
            gap: "1.5rem",
          }}
        >
          <div>
            <span className="pill-badge pill-emerald" style={{ marginBottom: "0.5rem" }}>
              Active User Session
            </span>
            <h1 style={{ fontSize: "1.85rem", fontWeight: 800, color: "var(--text-main)" }}>
              {user.email}
            </h1>
            <div style={{ display: "flex", alignItems: "center", gap: "0.6rem", marginTop: "0.4rem" }}>
              {user.is_verified ? (
                <span className="pill-badge pill-emerald" style={{ fontSize: "0.75rem", padding: "0.2rem 0.65rem" }}>
                  Verified Account
                </span>
              ) : (
                <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                  <span className="pill-badge pill-amber" style={{ fontSize: "0.75rem", padding: "0.2rem 0.65rem" }}>
                    Unverified
                  </span>
                  <button
                    type="button"
                    onClick={handleResendEmail}
                    disabled={resendingEmail}
                    style={{
                      background: "none",
                      border: "none",
                      color: "var(--primary-emerald)",
                      fontSize: "0.82rem",
                      fontWeight: 600,
                      cursor: "pointer",
                      textDecoration: "underline",
                    }}
                  >
                    {resendingEmail ? "Sending..." : "Resend Verification Email"}
                  </button>
                </div>
              )}
            </div>
            {emailNotice && (
              <div style={{ fontSize: "0.82rem", color: "var(--primary-emerald)", marginTop: "0.3rem" }}>
                {emailNotice}
              </div>
            )}
          </div>

          <div style={{ display: "flex", gap: "0.75rem" }}>
            <Link href="/" className="btn-primary" style={{ fontSize: "0.88rem", padding: "0.6rem 1.25rem" }}>
              Scan Food Now
            </Link>
            <button
              type="button"
              onClick={logout}
              className="btn-outline"
              style={{ fontSize: "0.88rem", color: "#dc2626", borderColor: "#fecaca" }}
            >
              Sign Out
            </button>
          </div>
        </div>

        {/* Quota & Location Grid */}
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(320px, 1fr))",
            gap: "1.75rem",
            marginBottom: "2rem",
          }}
        >
          {/* Card 1: Credit Balance & Quota Breakdown */}
          <div className="pix-card" style={{ padding: "2rem", background: "#ffffff" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.6rem" }}>
              <span
                style={{
                  fontSize: "0.75rem",
                  fontWeight: 700,
                  color: "var(--text-muted)",
                  textTransform: "uppercase",
                  letterSpacing: "0.05em",
                }}
              >
                AI SCAN BALANCE &amp; QUOTA
              </span>
              <span className="pill-badge pill-emerald" style={{ fontSize: "0.72rem", padding: "0.2rem 0.6rem" }}>
                Active Quota
              </span>
            </div>

            {/* Total Balance */}
            <div style={{ display: "flex", alignItems: "baseline", gap: "0.6rem", marginBottom: "1.1rem" }}>
              <div
                style={{
                  fontFamily: "var(--font-heading)",
                  fontSize: "2.6rem",
                  fontWeight: 900,
                  color: "var(--primary-emerald)",
                  lineHeight: 1.1,
                }}
              >
                {creditsRemaining}
              </div>
              <div style={{ fontSize: "1.05rem", fontWeight: 700, color: "var(--text-main)" }}>
                Total Scans Available
              </div>
            </div>

            {/* Quota Breakdown: Daily vs Additional */}
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "1fr 1fr",
                gap: "0.75rem",
                marginBottom: "1.15rem",
              }}
            >
              {/* Daily Free Quota */}
              <div
                style={{
                  background: "#f0fdf4",
                  border: "1.5px solid #bbf7d0",
                  borderRadius: "12px",
                  padding: "0.85rem 0.95rem",
                }}
              >
                <div style={{ fontSize: "0.72rem", fontWeight: 700, color: "#166534", textTransform: "uppercase", marginBottom: "0.25rem" }}>
                  Daily Free Quota
                </div>
                <div style={{ fontSize: "1.45rem", fontWeight: 800, color: "#15803d", lineHeight: 1.2 }}>
                  {dailyCredits} / 5
                </div>
                <div style={{ fontSize: "0.74rem", color: "#166534", marginTop: "0.25rem" }}>
                  Used first • Resets 00:00 PKT
                </div>
              </div>

              {/* Additional / Admin Assigned Quota */}
              <div
                style={{
                  background: bonusCredits > 0 ? "#eff6ff" : "#f8fafc",
                  border: bonusCredits > 0 ? "1.5px solid #bfdbfe" : "1.5px solid var(--border-light)",
                  borderRadius: "12px",
                  padding: "0.85rem 0.95rem",
                }}
              >
                <div style={{ fontSize: "0.72rem", fontWeight: 700, color: bonusCredits > 0 ? "#1e40af" : "var(--text-muted)", textTransform: "uppercase", marginBottom: "0.25rem" }}>
                  Additional Quota
                </div>
                <div style={{ fontSize: "1.45rem", fontWeight: 800, color: bonusCredits > 0 ? "#2563eb" : "var(--text-muted)", lineHeight: 1.2 }}>
                  +{bonusCredits} Scans
                </div>
                <div style={{ fontSize: "0.74rem", color: bonusCredits > 0 ? "#1e40af" : "var(--text-muted)", marginTop: "0.25rem" }}>
                  {bonusCredits > 0 ? "Admin assigned • Never expires" : "None assigned"}
                </div>
              </div>
            </div>

            {/* Explanatory Priority Rule Notice */}
            <div
              style={{
                background: "#f8fafc",
                border: "1px solid var(--border-light)",
                borderRadius: "10px",
                padding: "0.75rem 0.9rem",
                fontSize: "0.78rem",
                color: "var(--text-body)",
                lineHeight: 1.5,
              }}
            >
              <strong>Usage Priority:</strong> Your 5 free daily scans are always used first. Additional quota is safely preserved and only consumed after daily free scans reach 0. Daily scan balance automatically resets every night at <strong>00:00 (Asia/Karachi)</strong>.
            </div>
          </div>

          {/* Card 2: Preferred District */}
          <div className="pix-card" style={{ padding: "2rem", background: "#ffffff" }}>
            <span
              style={{
                fontSize: "0.75rem",
                fontWeight: 700,
                color: "var(--text-muted)",
                textTransform: "uppercase",
                letterSpacing: "0.05em",
                display: "block",
                marginBottom: "0.5rem",
              }}
            >
              DEFAULT PUNJAB LOCATION
            </span>
            <form onSubmit={handleUpdateLocation}>
              <div style={{ marginBottom: "1rem" }}>
                <select
                  value={selectedDistrict}
                  onChange={(e) => setSelectedDistrict(e.target.value)}
                  className="form-select"
                  style={{ width: "100%", fontSize: "0.92rem" }}
                >
                  {PUNJAB_DISTRICTS.map((city) => (
                    <option key={city} value={city}>
                      {city}
                    </option>
                  ))}
                </select>
              </div>

              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
                <button
                  type="submit"
                  disabled={updatingLocation}
                  className="btn-outline"
                  style={{ fontSize: "0.85rem", padding: "0.5rem 1rem" }}
                >
                  {updatingLocation ? "Saving..." : "Save Default City"}
                </button>
                {locationSuccess && (
                  <span style={{ fontSize: "0.82rem", color: "var(--primary-emerald)", fontWeight: 600 }}>
                    Saved successfully!
                  </span>
                )}
              </div>
            </form>
          </div>
        </div>

        {/* Scan & Credit Transaction History */}
        <div className="pix-card" style={{ padding: "2rem", background: "#ffffff", marginBottom: "2rem" }}>
          <h2 style={{ fontSize: "1.25rem", fontWeight: 700, marginBottom: "1rem", color: "var(--text-main)" }}>
            Recent Activity &amp; Credit Logs
          </h2>

          {loadingTx ? (
            <div style={{ textAlign: "center", padding: "2rem", color: "var(--text-muted)" }}>
              Loading activity history...
            </div>
          ) : transactions.length === 0 ? (
            <p style={{ color: "var(--text-muted)", fontSize: "0.9rem" }}>
              No credit transactions recorded yet. Use the food scanner on the home page to start recognizing foods!
            </p>
          ) : (
            <div className="pix-table-wrapper">
              <table className="pix-table">
                <thead>
                  <tr>
                    <th>Type</th>
                    <th>Credits</th>
                    <th>Reason / Detail</th>
                    <th>Date &amp; Time</th>
                  </tr>
                </thead>
                <tbody>
                  {transactions.slice(0, 10).map((tx, idx) => (
                    <tr key={idx}>
                      <td>
                        <span
                          className={`pill-badge ${tx.transaction_type === "usage" ? "pill-blue" : tx.transaction_type === "refund" ? "pill-amber" : "pill-emerald"}`}
                          style={{ fontSize: "0.75rem", padding: "0.2rem 0.6rem" }}
                        >
                          {tx.transaction_type}
                        </span>
                      </td>
                      <td>
                        <strong
                          style={{
                            color: tx.amount < 0 ? "#dc2626" : "#059669",
                          }}
                        >
                          {tx.amount > 0 ? `+${tx.amount}` : tx.amount}
                        </strong>
                      </td>
                      <td style={{ color: "var(--text-body)", fontSize: "0.85rem" }}>
                        {tx.reason || "Food scan evaluation"}
                      </td>
                      <td style={{ color: "var(--text-muted)", fontSize: "0.82rem" }}>
                        {formatPakistanDateTime(tx.created_at)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Purchase Extra Credits Contact Card */}
        <div
          className="pix-card"
          style={{
            padding: "2rem",
            background: "#f8fafc",
            border: "1px solid var(--border-light)",
          }}
        >
          <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", justifyContent: "space-between", gap: "1rem" }}>
            <div>
              <h3 style={{ fontSize: "1.15rem", fontWeight: 700, color: "var(--text-main)", marginBottom: "0.25rem" }}>
                Need Extra AI Scan Credits?
              </h3>
              <p style={{ color: "var(--text-muted)", fontSize: "0.9rem", maxWidth: "480px" }}>
                For purchasing extra AI scan credits, bulk/enterprise access, or for any type of help, technical support, and general queries, please contact us directly at:
              </p>
              <div style={{ marginTop: "0.5rem", fontWeight: 700, color: "var(--text-main)", fontSize: "1rem" }}>
                talhamudassar200@gmail.com
              </div>
            </div>

            <div style={{ display: "flex", gap: "0.6rem" }}>
              <a
                href="mailto:talhamudassar200@gmail.com"
                className="btn-primary"
                style={{ fontSize: "0.88rem", padding: "0.6rem 1.25rem", display: "inline-flex", alignItems: "center", gap: "0.45rem" }}
              >
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src="/assets/email.jpg" alt="Email" style={{ width: "16px", height: "16px", objectFit: "cover", borderRadius: "3px" }} />
                <span>Send Email</span>
              </a>
              <button
                type="button"
                onClick={handleCopyEmail}
                className="btn-outline"
                style={{ fontSize: "0.88rem", padding: "0.6rem 1rem", display: "inline-flex", alignItems: "center", gap: "0.45rem" }}
              >
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src="/assets/clipboard.jpg" alt="Copy" style={{ width: "14px", height: "14px", objectFit: "cover", borderRadius: "3px" }} />
                <span>Copy Email</span>
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
