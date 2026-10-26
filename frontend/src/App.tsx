import { Navigate, Route, Routes } from "react-router-dom";
import Landing from "./pages/public/Landing";
import Login from "./pages/public/Login";
import Register from "./pages/public/Register";
import WorkspacePage from "./pages/WorkspacePage";
import ProtectedRoute from "./routes/ProtectedRoute";
import DashboardLayout from "./components/layout/DashboardLayout";
import { adminNav, studentNav } from "./routes/navConfig";

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/login" element={<Login />} />
      <Route path="/tpo-login" element={<Login portal="admin" />} />
      <Route path="/register" element={<Register />} />

      <Route
        element={
          <ProtectedRoute role="student">
            <DashboardLayout title="Student Portal" nav={studentNav} />
          </ProtectedRoute>
        }
      >
        {studentNav.map((n) => (
          <Route key={n.path} path={n.path} element={<WorkspacePage title={n.label} />} />
        ))}
      </Route>

      <Route
        element={
          <ProtectedRoute role="admin">
            <DashboardLayout title="TPO / Admin Portal" nav={adminNav} />
          </ProtectedRoute>
        }
      >
        {adminNav.map((n) => (
          <Route key={n.path} path={n.path} element={<WorkspacePage title={n.label} />} />
        ))}
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
