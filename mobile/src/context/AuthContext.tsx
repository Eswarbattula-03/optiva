import React, { createContext, useContext, useEffect, useState } from "react";
import { apiRequest, getAuthToken, setAuthToken } from "../config/api";
import { OptivaUser } from "../types/models";
import { useTheme } from "./ThemeContext";

interface AuthContextValue {
  user: OptivaUser | null;
  loading: boolean;
  login: (username: string, password: string) => Promise<void>;
  register: (payload: {
    username: string;
    email: string;
    password: string;
    first_name: string;
    last_name: string;
  }) => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
  updatePreferences: (patch: Partial<OptivaUser>) => Promise<void>;
}

const AuthContext = createContext<AuthContextValue>({
  user: null,
  loading: true,
  login: async () => {},
  register: async () => {},
  logout: async () => {},
  refreshUser: async () => {},
  updatePreferences: async () => {},
});

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<OptivaUser | null>(null);
  const [loading, setLoading] = useState(true);
  const { setMode } = useTheme();

  const applyUser = (u: OptivaUser) => {
    setUser(u);
    if (u.theme === "dark" || u.theme === "light") setMode(u.theme);
  };

  const refreshUser = async () => {
    const token = await getAuthToken();
    if (!token) {
      setUser(null);
      return;
    }
    try {
      const res = await apiRequest<{ ok: boolean; user: OptivaUser }>("/api/mobile/auth/me/");
      if (res.ok && res.user) applyUser(res.user);
    } catch {
      await setAuthToken(null);
      setUser(null);
    }
  };

  useEffect(() => {
    (async () => {
      await refreshUser();
      setLoading(false);
    })();
  }, []);

  const login = async (username: string, password: string) => {
    const res = await apiRequest<{ ok: boolean; token: string; user: OptivaUser }>(
      "/api/mobile/auth/login/",
      { method: "POST", body: JSON.stringify({ username, password }) }
    );
    await setAuthToken(res.token);
    applyUser(res.user);
  };

  const register = async (payload: {
    username: string;
    email: string;
    password: string;
    first_name: string;
    last_name: string;
  }) => {
    const res = await apiRequest<{ ok: boolean; token: string; user: OptivaUser }>(
      "/api/mobile/auth/register/",
      { method: "POST", body: JSON.stringify(payload) }
    );
    await setAuthToken(res.token);
    applyUser(res.user);
  };

  const logout = async () => {
    try {
      await apiRequest("/api/mobile/auth/logout/", { method: "POST" });
    } catch {}
    await setAuthToken(null);
    setUser(null);
  };

  const updatePreferences = async (patch: Partial<OptivaUser>) => {
    const res = await apiRequest<{ ok: boolean; user: OptivaUser }>("/api/mobile/auth/me/", {
      method: "PATCH",
      body: JSON.stringify(patch),
    });
    if (res.ok && res.user) applyUser(res.user);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, refreshUser, updatePreferences }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
