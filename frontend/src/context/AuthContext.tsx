import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { apiClient } from "../api/client";
import type { User } from "../types";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  currency: string;
  setCurrency: (curr: string) => void;
  login: (email: string, password: string) => Promise<User>;
  logout: (allSessions?: boolean) => Promise<void>;
  refreshUser: () => Promise<void>;
  hasPermission: (perm: string) => boolean;
  hasRole: (...roles: string[]) => boolean;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [currency, setCurrency] = useState("USD");

  const refreshUser = useCallback(async () => {
    const token = localStorage.getItem("finsight_access_token");
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const res = await apiClient.get<User>("/auth/me");
      setUser(res.data);
      setCurrency(res.data.preferred_currency || "USD");
    } catch {
      localStorage.removeItem("finsight_access_token");
      localStorage.removeItem("finsight_refresh_token");
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  const login = async (email: string, password: string): Promise<User> => {
    const res = await apiClient.post("/auth/login", { email, password });
    localStorage.setItem("finsight_access_token", res.data.access_token);
    localStorage.setItem("finsight_refresh_token", res.data.refresh_token);
    setUser(res.data.user);
    setCurrency(res.data.user.preferred_currency || "USD");
    return res.data.user;
  };

  const logout = async (allSessions = false) => {
    const refreshToken = localStorage.getItem("finsight_refresh_token");
    try {
      await apiClient.post("/auth/logout", {
        refresh_token: refreshToken,
        all_sessions: allSessions,
      });
    } catch {
      // Clear local session regardless
    } finally {
      localStorage.removeItem("finsight_access_token");
      localStorage.removeItem("finsight_refresh_token");
      setUser(null);
    }
  };

  const hasPermission = (perm: string) => {
    if (!user) return false;
    if (user.roles.includes("super_admin")) return true;
    return user.permissions.includes(perm);
  };

  const hasRole = (...roles: string[]) => {
    if (!user) return false;
    if (user.roles.includes("super_admin")) return true;
    return roles.some((r) => user.roles.includes(r));
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        currency,
        setCurrency,
        login,
        logout,
        refreshUser,
        hasPermission,
        hasRole,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
