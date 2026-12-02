import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { api } from "../api/client.js";

const TOKEN_KEY = "relay.token";
const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem(TOKEN_KEY));
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(Boolean(token)); // true while we check a saved token

  const logout = useCallback(() => {
    localStorage.removeItem(TOKEN_KEY);
    setToken(null);
    setUser(null);
  }, []);

  // When the page opens with a saved token, load the profile it belongs to.
  useEffect(() => {
    if (!token) {
      setLoading(false);
      return;
    }
    let cancelled = false;
    api("/me", { token })
      .then((profile) => !cancelled && setUser(profile))
      .catch((error) => error.status === 401 && logout())
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [token, logout]);

  const startSession = useCallback((auth) => {
    localStorage.setItem(TOKEN_KEY, auth.token);
    setToken(auth.token);
    setUser(auth.user);
  }, []);

  const login = useCallback(
    async (username, password) => startSession(await api("/auth/login", { method: "POST", body: { username, password } })),
    [startSession]
  );

  const register = useCallback(
    async (username, password, displayName) =>
      startSession(
        await api("/auth/register", {
          method: "POST",
          body: { username, password, display_name: displayName || null },
        })
      ),
    [startSession]
  );

  const value = useMemo(
    () => ({ user, token, loading, login, register, logout, setUser }),
    [user, token, loading, login, register, logout]
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  return useContext(AuthContext);
}
