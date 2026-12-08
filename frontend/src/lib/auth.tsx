import { createContext, useContext, useState, type ReactNode } from "react";
import { api, clearSession, getStoredUser, storeSession } from "./api";

interface AuthUser {
  user_id: string;
  email: string;
}

interface AuthContextValue {
  user: AuthUser | null;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string) => Promise<void>;
  logout: () => void;
  deleteAccount: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(() => getStoredUser());

  const login = async (email: string, password: string) => {
    const res = await api.login(email, password);
    storeSession(res);
    setUser({ user_id: res.user_id, email: res.email });
  };

  const register = async (email: string, password: string) => {
    const res = await api.register(email, password);
    storeSession(res);
    setUser({ user_id: res.user_id, email: res.email });
  };

  const logout = () => {
    clearSession();
    setUser(null);
  };

  const deleteAccount = async () => {
    await api.deleteAccount();
    clearSession();
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, login, register, logout, deleteAccount }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
