import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";

export default function Register() {
  const { register } = useAuth(); const navigate = useNavigate();
  const [error, setError] = useState("");
  const submit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault(); setError("");
    const form = new FormData(event.currentTarget); const data = Object.fromEntries(form.entries());
    try { await register(data); navigate("/student"); }
    catch (e: any) { setError(e.response?.data?.error || "Registration failed. Check the form and try again."); }
  };
  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 p-4">
      <div className="w-full max-w-sm rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <h1 className="text-xl font-semibold text-slate-800">Student Registration</h1>
        <p className="mt-1 text-sm text-slate-500">Create your student placement account.</p>
        <form onSubmit={submit} className="mt-5 space-y-3">
          {[['name','Full name','text'],['email','Email','email'],['enrollment_no','Enrollment number','text'],['department','Department','text'],['graduation_year','Graduation year','number'],['password','Password','password']].map(([name,label,type])=><label key={name} className="block text-sm text-slate-700">{label}<input name={name} required type={type} min={name==='graduation_year'?2020:undefined} max={name==='graduation_year'?2100:undefined} className="mt-1 w-full rounded-lg border p-2" /></label>)}
          {error && <p role="alert" className="text-sm text-red-600">{error}</p>}
          <button className="w-full rounded-lg bg-blue-600 px-4 py-2.5 text-sm text-white">Create account</button>
        </form>
        <Link to="/login" className="mt-4 inline-block text-sm text-blue-600 hover:underline">Already registered? Sign in</Link>
      </div>
    </div>
  );
}
