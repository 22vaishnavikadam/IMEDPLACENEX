import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";

export default function Login({ portal = "student" }: { portal?: "student" | "admin" }) {
  const { login, logout } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState(""); const [password, setPassword] = useState("");
  const [message, setMessage] = useState(""); const [busy, setBusy] = useState(false);
  const submit = async (event: React.FormEvent) => {
    event.preventDefault(); setBusy(true); setMessage("");
    try {
      const role = await login(email, password);
      if (portal === "admin" && role !== "admin") {
        logout();
        setMessage("This is the TPO sign-in page. Use a TPO/admin account, or go to student sign-in.");
        return;
      }
      navigate(role === "admin" ? "/admin" : "/student");
    }
    catch (e: any) { setMessage(e.response?.data?.error || "Could not sign in. Check your details and API connection."); }
    finally { setBusy(false); }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 p-4">
      <div className="w-full max-w-sm rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <h1 className="text-xl font-semibold text-slate-800">{portal === "admin" ? "TPO / Admin sign in" : "Student sign in"}</h1>
        <p className="mt-1 text-sm text-slate-500">{portal === "admin" ? "Use your TPO administrator account." : "Use your IMEDPLACENEX Flow student account."}</p>
        <form onSubmit={submit} className="mt-5 space-y-4">
          <label className="block text-sm text-slate-700">Email<input required type="email" value={email} onChange={e=>setEmail(e.target.value)} className="mt-1 w-full rounded-lg border p-2.5" /></label>
          <label className="block text-sm text-slate-700">Password<input required type="password" value={password} onChange={e=>setPassword(e.target.value)} className="mt-1 w-full rounded-lg border p-2.5" /></label>
          {message && <p role="alert" className="text-sm text-red-600">{message}</p>}
          <button disabled={busy} className="w-full rounded-lg bg-blue-600 px-4 py-2.5 text-sm text-white disabled:opacity-60">{busy ? "Signing in…" : portal === "admin" ? "Sign in to TPO portal" : "Sign in"}</button>
        </form>
        {portal === "admin" ? (
          <p className="mt-4 text-sm text-slate-600"><Link to="/login" className="text-blue-600">Student sign in</Link></p>
        ) : (
          <>
            <p className="mt-4 text-sm text-slate-600">New student? <Link to="/register" className="text-blue-600">Create account</Link></p>
            <p className="mt-3 text-sm text-slate-600">TPO / Admin? <Link to="/tpo-login" className="text-blue-600">Sign in here</Link></p>
          </>
        )}
      </div>
    </div>
  );
}
