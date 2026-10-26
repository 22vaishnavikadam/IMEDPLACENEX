import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { GraduationCap } from "lucide-react";
import api from "../../api/axios";

export default function Landing() {
  const [backend, setBackend] = useState<"checking" | "online" | "offline">("checking");

  // Phase 3 check: proves React -> Axios -> Flask is connected
  useEffect(() => {
    api.get("/health").then(() => setBackend("online")).catch(() => setBackend("offline"));
  }, []);

  const dot = { checking: "bg-slate-400", online: "bg-green-500", offline: "bg-red-500" }[backend];

  return (
    <div className="min-h-screen bg-gradient-to-b from-blue-50 to-white">
      <header className="mx-auto flex max-w-5xl items-center justify-between px-4 py-5">
        <div className="flex items-center gap-2 font-semibold text-slate-800">
          <GraduationCap className="text-blue-600" /> IMEDPLACENEX Flow
        </div>
        <div className="flex gap-3 text-sm">
          <Link to="/login" className="rounded-lg px-4 py-2 text-slate-700 hover:bg-slate-100">Login</Link>
          <Link to="/register" className="rounded-lg bg-blue-600 px-4 py-2 text-white hover:bg-blue-700">Register</Link>
        </div>
      </header>
      <section className="mx-auto max-w-3xl px-4 py-20 text-center">
        <h1 className="text-4xl font-bold text-slate-900">AI-Powered Campus Placement Management</h1>
        <p className="mt-4 text-slate-600">
          One platform for students, the Training and Placement Office, and recruiting companies.
        </p>
        <p className="mt-8 inline-flex items-center gap-2 rounded-full border border-slate-200 bg-white px-3 py-1 text-xs text-slate-600">
          <span className={`h-2 w-2 rounded-full ${dot}`} /> Backend: {backend}
        </p>
      </section>
    </div>
  );
}
