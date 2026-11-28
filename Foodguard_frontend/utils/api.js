const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export { API_BASE };

export async function fetchJson(endpoint, options = {}) {
  const url = endpoint.startsWith("http") ? endpoint : `${API_BASE}${endpoint}`;
  
  const headers = {
    ...(options.headers || {}),
  };

  // Only set application/json if body is not FormData
  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  const res = await fetch(url, {
    ...options,
    headers,
    credentials: "include",
  });

  const contentType = res.headers.get("content-type") || "";
  let data = null;
  if (contentType.includes("application/json")) {
    try {
      data = await res.json();
    } catch {
      data = null;
    }
  } else {
    data = await res.text();
  }

  if (!res.ok) {
    let errorMsg = "";
    if (data && typeof data === "object") {
      if (typeof data.detail === "string") {
        errorMsg = data.detail;
      } else if (Array.isArray(data.detail)) {
        errorMsg = data.detail
          .map((d) => (d.msg ? `${d.loc ? d.loc.slice(1).join(".") + ": " : ""}${d.msg}` : JSON.stringify(d)))
          .join("; ");
      } else if (data.msg || data.message) {
        errorMsg = data.msg || data.message;
      } else {
        errorMsg = JSON.stringify(data);
      }
    } else if (typeof data === "string" && data) {
      errorMsg = data;
    } else {
      errorMsg = `HTTP Error ${res.status}: ${res.statusText}`;
    }
    const error = new Error(errorMsg);
    error.status = res.status;
    error.data = data;
    throw error;
  }

  return data;
}

// ---------------- Authentication & Profile ----------------
export async function apiMe() {
  return fetchJson("/api/account/me");
}

export async function apiLogin(email, password) {
  return fetchJson("/api/account/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export async function apiRegister(email, password) {
  return fetchJson("/api/account/register", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export async function apiLogout() {
  return fetchJson("/api/account/logout", {
    method: "POST",
  });
}

export async function apiRefreshToken() {
  return fetchJson("/api/account/refresh", {
    method: "POST",
  });
}

export async function apiSendPasswordResetEmail(email) {
  return fetchJson("/api/account/send-password-reset-email", {
    method: "POST",
    body: JSON.stringify({ email }),
  });
}

export async function apiVerifyPasswordResetToken(token, new_password) {
  return fetchJson("/api/account/verify-password-reset-token", {
    method: "POST",
    body: JSON.stringify({ token, new_password }),
  });
}

export async function apiResendVerificationEmail(email) {
  return fetchJson("/api/account/resend-verification-email", {
    method: "POST",
    body: JSON.stringify({ email }),
  });
}

export async function apiUpdateLocation(selected_district, selected_tehsil) {
  return fetchJson("/api/account/location", {
    method: "PATCH",
    body: JSON.stringify({ selected_district, selected_tehsil }),
  });
}

// ---------------- Credits & Quota ----------------
export async function apiGetWallet() {
  return fetchJson("/api/v1/credits/wallet");
}

export async function apiGetTransactions() {
  return fetchJson("/api/v1/credits/transactions");
}

// ---------------- Punjab Geography & AI Prediction ----------------
export async function apiGetDistricts() {
  return fetchJson("/api/v1/geo/districts");
}

export async function apiAnalyzeFood(formData) {
  return fetchJson("/api/v1/analyze-food", {
    method: "POST",
    body: formData,
  });
}

// ---------------- Market Prices (PSBA & AMIS) ----------------
export async function apiGetLatestPrices(district = "Lahore", source = "ALL", tehsil = null, category = null) {
  let url = `/api/v1/scraper/prices/latest?district=${encodeURIComponent(district)}&source=${encodeURIComponent(source)}`;
  if (tehsil) {
    url += `&tehsil=${encodeURIComponent(tehsil)}`;
  }
  if (category && category !== "All Items" && category !== "All Categories") {
    url += `&category=${encodeURIComponent(category)}`;
  }
  return fetchJson(url);
}

export async function apiGetAmisDistricts() {
  return fetchJson("/api/v1/amis/districts");
}

export async function apiGetAmisDistrictPrices(district, tehsil = null, category = null) {
  let url = `/api/v1/amis/districts/${encodeURIComponent(district)}/prices`;
  const params = [];
  if (tehsil && tehsil !== "ALL" && !tehsil.toLowerCase().includes("all")) {
    params.push(`tehsil=${encodeURIComponent(tehsil)}`);
  }
  if (category && category !== "All Items" && category !== "All Categories") {
    params.push(`category=${encodeURIComponent(category)}`);
  }
  if (params.length > 0) {
    url += `?${params.join("&")}`;
  }
  return fetchJson(url);
}

export async function apiGetPsbaCities() {
  return fetchJson("/api/v1/psba/cities");
}

export async function apiGetPsbaCityPrices(city, category = null) {
  let url = `/api/v1/psba/cities/${encodeURIComponent(city)}/prices`;
  if (category && category !== "All Items" && category !== "All Categories") {
    url += `?category=${encodeURIComponent(category)}`;
  }
  return fetchJson(url);
}

// ---------------- Admin Portal ----------------
export async function apiGetAdminDashboard() {
  return fetchJson("/api/v1/credits/admin/dashboard");
}

export async function apiAdminSearchUsers(query = "") {
  const url = query
    ? `/api/v1/credits/admin/users/search?query=${encodeURIComponent(query)}`
    : "/api/v1/credits/admin/users/search";
  return fetchJson(url);
}

export async function apiAdminGrantCredits(userId, amount, reason = "Admin Manual Adjustment") {
  const parsedId = parseInt(userId, 10);
  if (isNaN(parsedId)) {
    throw new Error("Invalid User ID. Please select a user from the list.");
  }
  return fetchJson("/api/v1/credits/admin/grant", {
    method: "POST",
    body: JSON.stringify({
      user_id: parsedId,
      amount: parseInt(amount, 10) || 1,
      reason: reason || "Admin Manual Adjustment",
    }),
  });
}

export async function apiAdminDeductCredits(userId, amount, reason = "Admin Manual Adjustment") {
  const parsedId = parseInt(userId, 10);
  if (isNaN(parsedId)) {
    throw new Error("Invalid User ID. Please select a user from the list.");
  }
  return fetchJson("/api/v1/credits/admin/deduct", {
    method: "POST",
    body: JSON.stringify({
      user_id: parsedId,
      amount: parseInt(amount, 10) || 1,
      reason: reason || "Admin Manual Adjustment",
    }),
  });
}

export async function apiAdminGetUserTransactions(userId) {
  const parsedId = parseInt(userId, 10);
  if (isNaN(parsedId)) return [];
  return fetchJson(`/api/v1/credits/admin/users/${parsedId}/transactions`);
}

export function getGoogleLoginUrl() {
  return `${API_BASE}/api/account/google/login`;
}
