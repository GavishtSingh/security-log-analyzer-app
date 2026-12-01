import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { loadSession, login as apiLogin, saveSession, setUnauthorizedHandler } from "./api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [session, setSession] = useState(() => {
    const stored = loadSession();
    return stored && stored.expiresAt > Date.now() ? stored : null;
  });

  const logout = useCallback(() => {
    saveSession(null);
    setSession(null);
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(logout);
  }, [logout]);

  // Log out automatically when the token expires.
  useEffect(() => {
    if (!session) return undefined;
    const timer = setTimeout(logout, Math.max(0, session.expiresAt - Date.now()));
    return () => clearTimeout(timer);
  }, [session, logout]);

  const login = useCallback(async (username, password) => {
    const next = await apiLogin(username, password);
    saveSession(next);
    setSession(next);
  }, []);

  const value = useMemo(
    () => ({ session, login, logout, isAdmin: session?.role === "ADMIN" }),
    [session, login, logout],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  return useContext(AuthContext);
}
