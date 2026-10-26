import { Navigate } from "react-router-dom";
import type { ReactNode } from "react";
import { useAuth } from "../context/AuthContext";
import type { Role } from "../types";

// Not logged in -> /login. Wrong role -> sent to their own dashboard.
export default function ProtectedRoute({ role, children }: { role: Role; children: ReactNode }) {
  const { role: current } = useAuth();
  if (!current) return <Navigate to="/login" replace />;
  if (current !== role) return <Navigate to={current === "admin" ? "/admin" : "/student"} replace />;
  return <>{children}</>;
}
