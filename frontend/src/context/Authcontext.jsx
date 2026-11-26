import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import {
  clearStoredToken,
  getMe,
  getStoredToken,
  login as apiLogin,
  register as apiRegister,
  setStoredToken,
  setUnauthorizedHandler,
} from "../api/client.js";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  // If a token is stored, we first ask the server who it belongs to.
  const [loading, setLoading] = useState(() => Boolean(getStoredToken()));

  useEffect(() => {
    setUnauthorizedHandler(() => setUser(null));

    if (!getStoredToken()) {
      setLoading(false);
      return undefined;
    }

    let cancelled = false;
    getMe()
      .then((me) => {
        if (!cancelled) setUser(me);
      })
      .catch(() => {
        // A 401 already cleared the token. Other errors (backend offline) just show the login page.
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
      setUnauthorizedHandler(null);
    };
  }, []);

  const login = useCallback(async (credentials) => {
    const data = await apiLogin(credentials);
    setStoredToken(data.access_token);
    setUser(data.user);
  }, []);

  const register = useCallback(async (details) => {
    const data = await apiRegister(details);
    setStoredToken(data.access_token);
    setUser(data.user);
  }, []);

  const logout = useCallback(() => {
    clearStoredToken();
    setUser(null);
  }, []);

  const value = useMemo(
    () => ({ user, loading, login, register, logout }),
    [user, loading, login, register, logout]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside AuthProvider");
  return context;
}