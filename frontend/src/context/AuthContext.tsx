import { createContext, useContext, useState } from "react";
import type { ReactNode } from "react";
import type { Role } from "../types";
import api from "../api/axios";

interface AuthState {
  role: Role | null;
  login: (email: string, password: string) => Promise<Role>;
  register: (data: Record<string, unknown>) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [role, setRole] = useState<Role | null>(
    () => localStorage.getItem("role") as Role | null
  );

  const login = async (email: string, password: string): Promise<Role> => {
    const { data } = await api.post("/auth/login", { email, password });
    localStorage.setItem("token", data.data.token);
    const r = data.data.user.role as Role;
    localStorage.setItem("role", r);
    setRole(r);
    return r;
  };
  const register = async (payload: Record<string, unknown>) => {
    const { data } = await api.post("/auth/register", payload);
    localStorage.setItem("token", data.data.token);
    localStorage.setItem("role", "student");
    setRole("student");
  };
  const logout = () => {
    localStorage.removeItem("role");
    localStorage.removeItem("token");
    setRole(null);
  };

  return <AuthContext.Provider value={{ role, login, register, logout }}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
