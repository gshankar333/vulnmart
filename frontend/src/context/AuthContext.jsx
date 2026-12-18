/*
 * Authentication state for the whole app.
 * !!! INTENTIONALLY INSECURE - FOR SECURITY TRAINING ONLY !!!
 */
import { createContext, useCallback, useContext, useMemo, useState } from "react";
import { authApi, usersApi } from "../api";
import { clearSession, getStoredUser, getToken, saveSession } from "../utils/storage";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(getStoredUser());
  const [token, setToken] = useState(getToken());

  const login = useCallback((newToken, newUser) => {
    saveSession(newToken, newUser);
    setToken(newToken);
    setUser(newUser);
  }, []);

  const logout = useCallback(async () => {
    try {
      // [A07] Server does not actually revoke the token
      await authApi.logout();
    } catch {
      /* ignore */
    }
    clearSession();
    setToken(null);
    setUser(null);
  }, []);

  const refresh = useCallback(async () => {
    if (!getToken()) return null;
    try {
      const me = await usersApi.me();
      saveSession(null, me);
      setUser(me);
      return me;
    } catch {
      return null;
    }
  }, []);

  // [A01] Authorization decided in the browser from data the user controls
  //       (localStorage, or a polluted Object.prototype - see utils/prefs.js).
  const isAdmin = !!user && (user.role === "admin" || user.is_admin == 1 || user.isAdmin === true);

  const value = useMemo(
    () => ({ user, token, isAuthenticated: !!token, isAdmin, login, logout, refresh }),
    [user, token, isAdmin, login, logout, refresh]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside <AuthProvider>");
  return ctx;
}
