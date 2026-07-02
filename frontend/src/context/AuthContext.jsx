import React, { createContext, useContext, useState, useCallback } from "react";
import { clearStoredToken, getStoredToken, setStoredToken } from "../api/client";

const SESSION_STORAGE_KEY = "poultry_auth_session";

const AuthContext = createContext(null);

const readStoredSession = () => {
  const raw = localStorage.getItem(SESSION_STORAGE_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
};

export function AuthProvider({ children }) {
  const [session, setSession] = useState(() => {
    const token = getStoredToken();
    const storedSession = readStoredSession();
    return token && storedSession ? storedSession : null;
  });

  const login = useCallback((tokenResponse) => {
    const {
      access_token,
      principal_type,
      farm_name,
      farm_code,
      worker_id,
      worker_name,
      assigned_shed_ids,
    } = tokenResponse;

    const nextSession = {
      principalType: principal_type, // "owner" | "worker"
      farmName: farm_name,
      farmCode: farm_code || null,
      workerId: worker_id || null,
      workerName: worker_name || null,
      assignedShedIds: assigned_shed_ids || null,
    };

    setStoredToken(access_token);
    localStorage.setItem(SESSION_STORAGE_KEY, JSON.stringify(nextSession));
    setSession(nextSession);
  }, []);

  const logout = useCallback(() => {
    clearStoredToken();
    localStorage.removeItem(SESSION_STORAGE_KEY);
    setSession(null);
  }, []);

  return (
    <AuthContext.Provider value={{ session, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within an AuthProvider");
  return ctx;
}
