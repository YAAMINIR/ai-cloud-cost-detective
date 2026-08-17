import React, { createContext, useContext, useEffect, useState } from "react";
import * as api from "../api/client";

interface AuthContextValue {
  email: string | null;
  token: string | null;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  signup: (email: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem("token"));
  const [email, setEmail] = useState<string | null>(() => localStorage.getItem("email"));

  useEffect(() => {
    if (token) localStorage.setItem("token", token);
    else localStorage.removeItem("token");
  }, [token]);

  useEffect(() => {
    if (email) localStorage.setItem("email", email);
    else localStorage.removeItem("email");
  }, [email]);

  async function login(emailInput: string, password: string) {
    const res = await api.login(emailInput, password);
    setToken(res.access_token);
    setEmail(res.email);
  }

  async function signup(emailInput: string, password: string) {
    const res = await api.signup(emailInput, password);
    setToken(res.access_token);
    setEmail(res.email);
  }

  function logout() {
    setToken(null);
    setEmail(null);
  }

  return (
    <AuthContext.Provider
      value={{ email, token, isAuthenticated: !!token, login, signup, logout }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
