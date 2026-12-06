import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";
import { Navigate, useLocation } from "react-router-dom";

// DEMO ONLY. There is no real authentication in this release (ADR-10): the credentials below are
// published on the sign-in page, nothing is sent anywhere, and the session lives in sessionStorage.
export const DEMO_USER = "demo.reviewer";
export const DEMO_PASSWORD = "ledgerlens-demo";
const KEY = "ledgerlens-demo-session";

interface AuthState {
  user: string | null;
  signIn: (username: string, password: string) => boolean;
  signOut: () => void;
}
const Ctx = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<string | null>(() => sessionStorage.getItem(KEY));
  const signIn = useCallback((username: string, password: string) => {
    if (username.trim() === DEMO_USER && password === DEMO_PASSWORD) {
      sessionStorage.setItem(KEY, username.trim());
      setUser(username.trim());
      return true;
    }
    return false;
  }, []);
  const signOut = useCallback(() => {
    sessionStorage.removeItem(KEY);
    setUser(null);
  }, []);
  const value = useMemo(() => ({ user, signIn, signOut }), [user, signIn, signOut]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export const useAuth = (): AuthState => {
  const v = useContext(Ctx);
  if (!v) throw new Error("useAuth outside AuthProvider");
  return v;
};

export function RequireAuth({ children }: { children: ReactNode }) {
  const { user } = useAuth();
  const loc = useLocation();
  return user ? <>{children}</> : <Navigate to="/login" replace state={{ from: loc.pathname }} />;
}
