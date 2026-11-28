"use client";

import { createContext, useContext, useEffect, useState, useCallback } from "react";
import { apiMe, apiGetWallet, apiLogin, apiRegister, apiLogout, apiRefreshToken } from "@/utils/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [wallet, setWallet] = useState(null);
  const [loading, setLoading] = useState(true);

  const fetchUserData = useCallback(async () => {
    try {
      const userData = await apiMe();
      setUser(userData);
      try {
        const walletData = await apiGetWallet();
        setWallet(walletData);
      } catch {
        // Fallback wallet if wallet endpoint fails
        if (userData?.credits_remaining !== undefined) {
          setWallet({ credits_remaining: userData.credits_remaining });
        }
      }
    } catch {
      // User is not logged in or token is expired
      setUser(null);
      setWallet(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchUserData();
  }, [fetchUserData]);

  const login = async (email, password) => {
    const res = await apiLogin(email, password);
    await fetchUserData();
    return res;
  };

  const register = async (email, password) => {
    const res = await apiRegister(email, password);
    return res;
  };

  const logout = async () => {
    try {
      await apiLogout();
    } catch (e) {
      console.warn("Logout error:", e);
    }
    setUser(null);
    setWallet(null);
  };

  const setCreditsRemaining = (newCount) => {
    setWallet((prev) => ({
      ...(prev || {}),
      credits_remaining: newCount,
    }));
  };

  const isAdmin = Boolean(user && (user.is_admin === true || user.role === "admin"));
  const creditsRemaining = wallet?.credits_remaining ?? user?.credits_remaining ?? 5;
  const dailyCredits = wallet?.daily_credits_remaining !== undefined
    ? wallet.daily_credits_remaining
    : Math.min(creditsRemaining, 5);
  const bonusCredits = wallet?.bonus_credits_remaining !== undefined
    ? wallet.bonus_credits_remaining
    : Math.max(0, creditsRemaining - dailyCredits);

  return (
    <AuthContext.Provider
      value={{
        user,
        wallet,
        creditsRemaining,
        dailyCredits,
        bonusCredits,
        isAdmin,
        loading,
        login,
        register,
        logout,
        refreshUser: fetchUserData,
        setCreditsRemaining,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuthContext() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuthContext must be used within an AuthProvider");
  }
  return context;
}
