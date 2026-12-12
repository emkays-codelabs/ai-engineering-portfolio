import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";
import { Navigate, useLocation } from "react-router-dom";

// There is no login system in this release (ADR-10). The reviewer name is recorded text kept in
// sessionStorage and sent with each decision; it proves nothing about who is typing.
const KEY = "ledgerlens-reviewer";

interface AuthState {
  user: string | null;
  signIn: (name: string) => boolean;
  signOut: () => void;
}
const Ctx = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<string | null>(() => sessionStorage.getItem(KEY));
  const signIn = useCallback((name: string) => {
    const n = name.trim();
    if (!n) return false;
    sessionStorage.setItem(KEY, n);
    setUser(n);
    return true;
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
