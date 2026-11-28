"use client";

import { useState, useEffect, useCallback } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/hooks/useAuth";
import {
  apiGetAdminDashboard,
  apiAdminSearchUsers,
  apiAdminGrantCredits,
  apiAdminDeductCredits,
  apiAdminGetUserTransactions,
} from "@/utils/api";
import { formatPakistanDateTime } from "@/utils/dateFormatter";

export default function AdminPortalPage() {
  const router = useRouter();
  const { user, isAdmin, loading } = useAuth();

  const [stats, setStats] = useState(null);
  const [loadingStats, setLoadingStats] = useState(false);

  const [searchQuery, setSearchQuery] = useState("");
  const [users, setUsers] = useState([]);
  const [searching, setSearching] = useState(false);

  const [selectedUser, setSelectedUser] = useState(null);
  const [creditAmount, setCreditAmount] = useState(5);
  const [actionReason, setActionReason] = useState("Admin Manual Adjustment");
  const [actionLoading, setActionLoading] = useState(false);
  const [actionNotice, setActionNotice] = useState("");

  const [userTx, setUserTx] = useState([]);
  const [loadingTx, setLoadingTx] = useState(false);

  // Protection: Protect /admin so unauthorized visitors redirect to /unauthorized
  useEffect(() => {
    if (!loading) {
      if (!user || !isAdmin) {
        router.push("/unauthorized");
      }
    }
  }, [user, isAdmin, loading, router]);

  const loadStats = useCallback(async () => {
    setLoadingStats(true);
    try {
      const data = await apiGetAdminDashboard();
      setStats(data);
    } catch (err) {
      console.warn("Failed to load admin stats:", err);
    } finally {
      setLoadingStats(false);
    }
  }, []);

  const handleSearchUsers = useCallback(async (q = "") => {
    setSearching(true);
    try {
      const data = await apiAdminSearchUsers(q);
      if (Array.isArray(data)) {
        const normalized = data.map((u) => {
          const uid = u.user_id ?? u.id;
          return {
            ...u,
            id: uid,
            user_id: uid,
          };
        });
        setUsers(normalized);
      } else {
        setUsers([]);
      }
    } catch (err) {
      console.warn("User search failed:", err);
      setUsers([]);
    } finally {
      setSearching(false);
    }
  }, []);

  useEffect(() => {
    if (isAdmin) {
      loadStats();
      handleSearchUsers("");
    }
  }, [isAdmin, loadStats, handleSearchUsers]);

  const selectUserForAction = async (u) => {
    const targetId = u.user_id ?? u.id;
    setSelectedUser({ ...u, id: targetId, user_id: targetId });
    setActionNotice("");
    setLoadingTx(true);
    try {
      const tx = await apiAdminGetUserTransactions(targetId);
      if (Array.isArray(tx)) setUserTx(tx);
      else setUserTx([]);
    } catch {
      setUserTx([]);
    } finally {
      setLoadingTx(false);
    }
  };

  const handleGrant = async () => {
    const targetId = selectedUser?.user_id ?? selectedUser?.id;
    if (!targetId) {
      setActionNotice("Error: Please select a user from the list first.");
      return;
    }
    setActionLoading(true);
    setActionNotice("");
    try {
      const res = await apiAdminGrantCredits(targetId, creditAmount, actionReason);
      const newBal = res.credits_remaining ?? res.new_balance ?? ((selectedUser.credits_remaining || 0) + creditAmount);
      setActionNotice(res.message || `Successfully granted ${creditAmount} credits! New balance: ${newBal}`);
      handleSearchUsers(searchQuery);
      loadStats();
      setSelectedUser((prev) => (prev ? { ...prev, credits_remaining: newBal } : null));
      apiAdminGetUserTransactions(targetId).then((tx) => Array.isArray(tx) && setUserTx(tx));
    } catch (err) {
      setActionNotice("Grant error: " + (err.message || String(err)));
    } finally {
      setActionLoading(false);
    }
  };

  const handleDeduct = async () => {
    const targetId = selectedUser?.user_id ?? selectedUser?.id;
    if (!targetId) {
      setActionNotice("Error: Please select a user from the list first.");
      return;
    }
    setActionLoading(true);
    setActionNotice("");
    try {
      const res = await apiAdminDeductCredits(targetId, creditAmount, actionReason);
      const newBal = res.credits_remaining ?? res.new_balance ?? Math.max(0, ((selectedUser.credits_remaining || 0) - creditAmount));
      setActionNotice(res.message || `Successfully deducted ${creditAmount} credits! New balance: ${newBal}`);
      handleSearchUsers(searchQuery);
      loadStats();
      setSelectedUser((prev) => (prev ? { ...prev, credits_remaining: newBal } : null));
      apiAdminGetUserTransactions(targetId).then((tx) => Array.isArray(tx) && setUserTx(tx));
    } catch (err) {
      setActionNotice("Deduct error: " + (err.message || String(err)));
    } finally {
      setActionLoading(false);
    }
  };

  if (loading || !isAdmin) {
    return (
      <div style={{ textAlign: "center", padding: "6rem 2rem", color: "var(--text-muted)" }}>
        Verifying administrative authorization...
      </div>
    );
  }

  return (
    <div style={{ padding: "3.5rem 0", background: "var(--bg-page)" }}>
      <div className="container">
        {/* Header */}
        <div style={{ marginBottom: "2.5rem" }}>
          <div className="pill-badge pill-red" style={{ marginBottom: "0.5rem" }}>
            Admin Portal &amp; Credit Management
          </div>
          <h1 style={{ fontSize: "2.2rem", fontWeight: 800, color: "var(--text-main)" }}>
            FoodGuard Administration Dashboard
          </h1>
          <p style={{ color: "var(--text-muted)", fontSize: "0.95rem" }}>
            Monitor active system wallets, search users, and manage daily scan quotas.
          </p>
        </div>

        {/* Dashboard Statistics Overview */}
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
            gap: "1.25rem",
            marginBottom: "2.5rem",
          }}
        >
          <div className="pix-card" style={{ padding: "1.5rem", background: "#ffffff" }}>
            <span style={{ fontSize: "0.75rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase" }}>
              TOTAL USERS
            </span>
            <div style={{ fontSize: "2rem", fontWeight: 800, color: "var(--text-main)", marginTop: "0.25rem" }}>
              {loadingStats ? "..." : stats?.total_users ?? "—"}
            </div>
            <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>Registered accounts</div>
          </div>

          <div className="pix-card" style={{ padding: "1.5rem", background: "#ffffff" }}>
            <span style={{ fontSize: "0.75rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase" }}>
              ACTIVE WALLETS
            </span>
            <div style={{ fontSize: "2rem", fontWeight: 800, color: "var(--primary-emerald)", marginTop: "0.25rem" }}>
              {loadingStats ? "..." : stats?.active_wallets ?? "—"}
            </div>
            <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>Initialized credit wallets</div>
          </div>

          <div className="pix-card" style={{ padding: "1.5rem", background: "#ffffff" }}>
            <span style={{ fontSize: "0.75rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase" }}>
              TOTAL SCANS PERFORMED
            </span>
            <div style={{ fontSize: "2rem", fontWeight: 800, color: "#1e40af", marginTop: "0.25rem" }}>
              {loadingStats ? "..." : stats?.total_credits_used ?? stats?.total_scans ?? "—"}
            </div>
            <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>AI food diagnostic calls</div>
          </div>

          <div className="pix-card" style={{ padding: "1.5rem", background: "#ffffff" }}>
            <span style={{ fontSize: "0.75rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase" }}>
              TOTAL CREDITS GRANTED
            </span>
            <div style={{ fontSize: "2rem", fontWeight: 800, color: "#b45309", marginTop: "0.25rem" }}>
              {loadingStats ? "..." : stats?.total_credits_granted ?? "—"}
            </div>
            <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>Daily resets &amp; manual grants</div>
          </div>
        </div>

        {/* User Search & Credit Management Layout */}
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(380px, 1fr))",
            gap: "2rem",
            marginBottom: "3rem",
          }}
        >
          {/* Left: User Search Table */}
          <div className="pix-card" style={{ padding: "1.75rem", background: "#ffffff" }}>
            <h2 style={{ fontSize: "1.2rem", fontWeight: 700, marginBottom: "1rem" }}>
              User Search &amp; Quota Overview
            </h2>

            <div style={{ display: "flex", gap: "0.6rem", marginBottom: "1.25rem" }}>
              <input
                type="text"
                placeholder="Search by email or user ID..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && handleSearchUsers(searchQuery)}
                className="form-input"
              />
              <button
                type="button"
                onClick={() => handleSearchUsers(searchQuery)}
                disabled={searching}
                className="btn-primary"
                style={{ padding: "0.65rem 1.25rem", fontSize: "0.88rem" }}
              >
                {searching ? "..." : "Search"}
              </button>
            </div>

            <div className="pix-table-wrapper" style={{ maxHeight: "380px", overflowY: "auto" }}>
              <table className="pix-table">
                <thead>
                  <tr>
                    <th>Email</th>
                    <th>Credits</th>
                    <th>Status</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {users.length === 0 ? (
                    <tr key="empty-users-row">
                      <td colSpan="4" style={{ textAlign: "center", color: "var(--text-muted)", padding: "2rem" }}>
                        {searching ? "Searching users..." : "No users found."}
                      </td>
                    </tr>
                  ) : (
                    users.map((u) => {
                      const uid = u.user_id ?? u.id;
                      const isSelected = (selectedUser?.user_id ?? selectedUser?.id) === uid;
                      return (
                        <tr key={`user-${uid}`} style={{ background: isSelected ? "#f1f5f9" : "transparent" }}>
                          <td>
                            <div style={{ fontWeight: 600, color: "var(--text-main)" }}>{u.email}</div>
                            <div style={{ fontSize: "0.72rem", color: "var(--text-muted)" }}>ID: #{uid}</div>
                          </td>
                          <td>
                            <span className="pill-badge pill-emerald" style={{ fontSize: "0.78rem" }}>
                              {u.credits_remaining ?? 5} Scans
                            </span>
                          </td>
                          <td>
                            <span
                              className={`pill-badge ${u.is_verified ? "pill-emerald" : "pill-amber"}`}
                              style={{ fontSize: "0.72rem", padding: "0.15rem 0.5rem" }}
                            >
                              {u.is_verified ? "Verified" : "Pending"}
                            </span>
                          </td>
                          <td>
                            <button
                              type="button"
                              onClick={() => selectUserForAction(u)}
                              className="btn-outline"
                              style={{ fontSize: "0.78rem", padding: "0.3rem 0.7rem" }}
                            >
                              Select
                            </button>
                          </td>
                        </tr>
                      );
                    })
                  )}
                </tbody>
              </table>
            </div>
          </div>

          {/* Right: Credit Grant / Deduct Action Form */}
          <div className="pix-card" style={{ padding: "1.75rem", background: "#ffffff" }}>
            <h2 style={{ fontSize: "1.2rem", fontWeight: 700, marginBottom: "0.5rem" }}>
              Credit Adjustments
            </h2>
            <p style={{ color: "var(--text-muted)", fontSize: "0.85rem", marginBottom: "1.25rem" }}>
              Manually grant or deduct scan credits for user support or billing.
            </p>

            {selectedUser ? (
              <div>
                <div
                  style={{
                    background: "#f8fafc",
                    border: "1px solid var(--border-light)",
                    borderRadius: "var(--radius-md)",
                    padding: "1rem",
                    marginBottom: "1.25rem",
                  }}
                >
                  <div style={{ fontSize: "0.78rem", color: "var(--text-muted)", fontWeight: 700, textTransform: "uppercase" }}>
                    SELECTED USER
                  </div>
                  <div style={{ fontSize: "1.05rem", fontWeight: 700, color: "var(--text-main)" }}>
                    {selectedUser.email} (ID #{selectedUser.user_id ?? selectedUser.id})
                  </div>
                  <div style={{ fontSize: "0.85rem", color: "var(--primary-emerald)", fontWeight: 600, marginTop: "0.2rem" }}>
                    Current Balance: {selectedUser.credits_remaining ?? 5} credits
                  </div>
                </div>

                {actionNotice && (
                  <div
                    style={{
                      padding: "0.75rem 1rem",
                      borderRadius: "var(--radius-md)",
                      background: actionNotice.includes("Error") || actionNotice.includes("error") ? "#fef2f2" : "#f0fdf4",
                      border: `1px solid ${actionNotice.includes("Error") || actionNotice.includes("error") ? "#fecaca" : "#bbf7d0"}`,
                      color: actionNotice.includes("Error") || actionNotice.includes("error") ? "#b91c1c" : "#15803d",
                      fontSize: "0.85rem",
                      marginBottom: "1rem",
                    }}
                  >
                    {actionNotice}
                  </div>
                )}

                <div style={{ marginBottom: "1rem" }}>
                  <label style={{ display: "block", fontSize: "0.78rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase", marginBottom: "0.3rem" }}>
                    Credit Amount
                  </label>
                  <input
                    type="number"
                    min="1"
                    max="1000"
                    value={creditAmount}
                    onChange={(e) => setCreditAmount(parseInt(e.target.value, 10) || 1)}
                    className="form-input"
                  />
                </div>

                <div style={{ marginBottom: "1.25rem" }}>
                  <label style={{ display: "block", fontSize: "0.78rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase", marginBottom: "0.3rem" }}>
                    Reason / Administrative Note
                  </label>
                  <input
                    type="text"
                    value={actionReason}
                    onChange={(e) => setActionReason(e.target.value)}
                    className="form-input"
                  />
                </div>

                <div style={{ display: "flex", gap: "0.75rem" }}>
                  <button
                    type="button"
                    onClick={handleGrant}
                    disabled={actionLoading}
                    className="btn-primary"
                    style={{ flex: 1, padding: "0.75rem" }}
                  >
                    {actionLoading ? "Processing..." : `+ Grant ${creditAmount} Credits`}
                  </button>

                  <button
                    type="button"
                    onClick={handleDeduct}
                    disabled={actionLoading}
                    className="btn-outline"
                    style={{ flex: 1, padding: "0.75rem", color: "#dc2626", borderColor: "#fecaca" }}
                  >
                    {actionLoading ? "Processing..." : `- Deduct ${creditAmount} Credits`}
                  </button>
                </div>

                {/* Selected user recent transactions */}
                <div style={{ marginTop: "1.75rem" }}>
                  <h3 style={{ fontSize: "0.95rem", fontWeight: 700, marginBottom: "0.6rem" }}>
                    Recent User Logs (PKT)
                  </h3>
                  {loadingTx ? (
                    <div style={{ fontSize: "0.82rem", color: "var(--text-muted)" }}>Loading user activity...</div>
                  ) : userTx.length === 0 ? (
                    <div style={{ fontSize: "0.82rem", color: "var(--text-muted)" }}>No transaction history found for this user.</div>
                  ) : (
                    <div style={{ maxHeight: "190px", overflowY: "auto", fontSize: "0.8rem", border: "1px solid var(--border-light)", borderRadius: "8px", padding: "0.5rem" }}>
                      {userTx.slice(0, 10).map((t, i) => (
                        <div key={t.id || `tx-${i}`} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "0.45rem 0", borderBottom: "1px solid #f1f5f9" }}>
                          <div>
                            <div style={{ fontWeight: 600, color: "var(--text-main)" }}>
                              {t.transaction_type}: {t.reason || "Manual"}
                            </div>
                            <div style={{ fontSize: "0.72rem", color: "var(--text-muted)", marginTop: "0.1rem" }}>
                              {formatPakistanDateTime(t.created_at)}
                            </div>
                          </div>
                          <strong style={{ color: t.amount > 0 ? "#059669" : "#dc2626", fontSize: "0.88rem" }}>
                            {t.amount > 0 ? `+${t.amount}` : t.amount}
                          </strong>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ) : (
              <div style={{ textAlign: "center", padding: "4rem 1rem", color: "var(--text-muted)" }}>
                <p>Select a user from the search table to grant or deduct credits.</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
