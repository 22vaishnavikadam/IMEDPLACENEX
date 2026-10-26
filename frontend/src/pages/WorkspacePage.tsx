import { FormEvent, useEffect, useState } from "react";
import { useLocation } from "react-router-dom";
import { CheckCircle2, CircleAlert, LoaderCircle, Send, Upload } from "lucide-react";
import api from "../api/axios";

type Row = Record<string, any>;
const panel = "rounded-xl border border-slate-200 bg-white p-5 shadow-sm";
const field = "mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-blue-500";

function Input({label,name,type="text",required=true,defaultValue}: {label:string;name:string;type?:string;required?:boolean;defaultValue?:string|number}) {
  return <label className="block text-sm text-slate-700">{label}<input name={name} type={type} required={required} defaultValue={defaultValue} className={field}/></label>;
}

function TextArea({label,name,placeholder,defaultValue}: {label:string;name:string;placeholder?:string;defaultValue?:string}) {
  return <label className="block text-sm text-slate-700">{label}<textarea name={name} placeholder={placeholder} defaultValue={defaultValue} rows={3} className={field}/></label>;
}

export default function WorkspacePage({ title }: { title: string }) {
  const { pathname } = useLocation();
  const [data, setData] = useState<any>(null); const [error, setError] = useState(""); const [busy, setBusy] = useState(false); const [notice, setNotice] = useState("");
  const [companies, setCompanies] = useState<Row[]>([]);
  const [profile, setProfile] = useState<Row>({}); const [message, setMessage] = useState(""); const [answer, setAnswer] = useState("");
  const [selectedDrive, setSelectedDrive] = useState(""); const [companyId, setCompanyId] = useState("");

  const load = async () => {
    setBusy(true); setError("");
    try {
      let endpoint = "";
      if (pathname === "/admin") endpoint = "/admin/analytics";
      if (pathname === "/student/profile") endpoint = "/student/profile";
      else if (pathname === "/student/drives") endpoint = "/student/drives";
      else if (pathname === "/student/applications") endpoint = "/student/applications";
      else if (pathname === "/student/rounds") endpoint = "/student/rounds";
      else if (pathname === "/student/results") endpoint = "/student/results";
      else if (pathname === "/student/notifications") endpoint = "/student/notifications";
      else if (pathname === "/student/resume") endpoint = "/student/resume";
      else if (pathname === "/student/ai/resume") endpoint = "/student/resume";
      else if (pathname === "/student/ai/matching") endpoint = "/student/ai/matching";
      else if (pathname === "/student/ai/careers") endpoint = "/student/ai/careers";
      else if (pathname === "/student/ai/interview") endpoint = "/student/ai/interview";
      else if (pathname === "/admin/students") endpoint = "/admin/students";
      else if (pathname === "/admin/companies") endpoint = "/admin/companies";
      else if (pathname === "/admin/drives") endpoint = "/admin/drives";
      else if (["/admin/applications", "/admin/shortlisting"].includes(pathname)) endpoint = "/admin/applications";
      else if (pathname === "/admin/rounds") endpoint = "/admin/rounds";
      else if (pathname === "/admin/results") endpoint = "/admin/results";
      else if (pathname === "/admin/notifications") endpoint = "/admin/notifications";
      else if (pathname === "/admin/analytics") endpoint = "/admin/analytics";
      else if (pathname === "/admin/history") endpoint = "/admin/history";
      if (endpoint) {
        const res = await api.get(endpoint);
        setData(res.data.data);
        if (pathname === "/student/profile") setProfile(res.data.data || {});
        if (pathname === "/admin/drives") {
          const companyRes = await api.get("/admin/companies");
          setCompanies(companyRes.data.data || []);
        }
      }
      else setData(null);
    } catch (e: any) { setError(e.response?.data?.error || "Could not load this information."); }
    finally { setBusy(false); }
  };
  useEffect(() => { setNotice(""); load(); }, [pathname]);

  const send = async (endpoint: string, payload: any, method: "post" | "patch" | "put" = "post") => {
    setBusy(true); setNotice(""); setError("");
    try { await api[method](endpoint, payload); setNotice("Saved successfully."); await load(); }
    catch (e: any) { setError(e.response?.data?.error?.message || e.response?.data?.error || "Could not save your changes."); }
    finally { setBusy(false); }
  };
  const onSubmit = (fn: (form: FormData) => void) => (event: FormEvent<HTMLFormElement>) => { event.preventDefault(); fn(new FormData(event.currentTarget)); };
  const value = (form: FormData, key: string) => String(form.get(key) || "").trim();
  const parseList = (text: string) => text.split(",").map(x => x.trim()).filter(Boolean);

  const Status = () => <>{busy && <p className="mb-4 flex items-center gap-2 text-sm text-slate-500"><LoaderCircle size={16} className="animate-spin"/>Loading…</p>}{error && <div role="alert" className="mb-4 flex items-center gap-2 rounded-lg bg-red-50 p-3 text-sm text-red-700"><CircleAlert size={16}/>{typeof error === "string" ? error : JSON.stringify(error)}</div>}{notice && <div role="status" className="mb-4 flex items-center gap-2 rounded-lg bg-green-50 p-3 text-sm text-green-700"><CheckCircle2 size={16}/>{notice}</div>}</>;
  const Table = ({ rows, columns }: { rows: Row[]; columns: [string, string][] }) => <div className={`${panel} overflow-x-auto p-0`}><table className="w-full text-left text-sm"><thead className="bg-slate-50 text-xs uppercase text-slate-500"><tr>{columns.map(([,label])=><th key={label} className="px-4 py-3">{label}</th>)}</tr></thead><tbody className="divide-y divide-slate-100">{(rows||[]).map((row,i)=><tr key={row.id||i}>{columns.map(([key])=><td key={key} className="px-4 py-3 text-slate-700">{Array.isArray(row[key]) ? row[key].join(", ") : row[key] == null ? "—" : String(row[key])}</td>)}</tr>)}</tbody></table>{(!rows||rows.length===0)&&<p className="p-5 text-sm text-slate-500">No records to show yet.</p>}</div>;
  const Button = ({children, ...props}: any) => <button {...props} disabled={props.disabled || busy} className={`rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-60 ${props.className||""}`}>{children}</button>;

  let content: any;
  if (pathname === "/student") content = <div className="grid gap-4 md:grid-cols-3">{[["Placement drives","/student/drives"],["My applications","/student/applications"],["Career recommendations","/student/ai/careers"]].map(([label,path])=><a key={path} href={path} className={panel}><p className="font-semibold text-slate-800">{label}</p><p className="mt-2 text-sm text-blue-600">Open →</p></a>)}</div>;
  else if (pathname === "/admin") content = <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">{Object.entries(data||{}).map(([k,v])=><div key={k} className={panel}><p className="text-sm capitalize text-slate-500">{k}</p><p className="mt-2 text-3xl font-semibold text-slate-900">{String(v)}</p></div>)}</div>;
  else if (pathname === "/student/profile") content = <form onSubmit={onSubmit(f=>send("/student/profile", {name:value(f,"name"),department:value(f,"department"),phone:value(f,"phone"),linkedin:value(f,"linkedin"),github:value(f,"github"),cgpa:Number(value(f,"cgpa")),backlogs:Number(value(f,"backlogs")),graduation_year:Number(value(f,"graduation_year")),skills:parseList(value(f,"skills")),projects:parseList(value(f,"projects")),interests:parseList(value(f,"interests"))},"put"))} className={`${panel} grid gap-4 md:grid-cols-2`}>
    <Input label="Full name" name="name" defaultValue={profile.name}/><Input label="Department" name="department" defaultValue={profile.department}/><Input label="CGPA (out of 10)" name="cgpa" type="number" defaultValue={profile.cgpa}/><Input label="Graduation year" name="graduation_year" type="number" defaultValue={profile.graduation_year}/><Input label="Backlogs" name="backlogs" type="number" defaultValue={profile.backlogs}/><Input label="Phone" name="phone" required={false} defaultValue={profile.phone}/><Input label="LinkedIn URL" name="linkedin" required={false} defaultValue={profile.linkedin}/><Input label="GitHub URL" name="github" required={false} defaultValue={profile.github}/><TextArea label="Skills (comma separated)" name="skills" placeholder="Python, React, SQL"/><TextArea label="Projects (comma separated)" name="projects"/><TextArea label="Interests (comma separated)" name="interests"/><div className="md:col-span-2"><Button>Save profile</Button></div></form>;
  else if (pathname === "/student/drives") content = <div className="grid gap-4 lg:grid-cols-2">{(data||[]).map((d:Row)=><article key={d.id} className={panel}><div className="flex items-start justify-between gap-4"><div><h2 className="font-semibold text-slate-900">{d.job_role}</h2><p className="text-sm text-slate-500">{d.company} · {d.package_lpa} LPA</p></div><span className="rounded-full bg-blue-50 px-2.5 py-1 text-xs text-blue-700">{d.status}</span></div><p className="my-3 text-sm text-slate-600">{d.description}</p><p className="text-xs text-slate-500">Deadline: {d.deadline ? new Date(d.deadline).toLocaleDateString() : "—"}</p><p className={`mt-2 text-sm ${d.eligibility_check?.eligible?"text-green-700":"text-amber-700"}`}>{d.eligibility_check?.eligible?"Eligible to apply":d.eligibility_check?.reasons?.join(" · ")}</p>{d.eligibility_check?.missingSkills?.length>0&&<p className="text-xs text-slate-500">Missing: {d.eligibility_check.missingSkills.join(", ")}</p>}<Button className="mt-4" disabled={!d.eligibility_check?.eligible} onClick={()=>send("/student/applications",{drive_id:d.id})}>Apply</Button></article>)}</div>;
  else if (pathname === "/student/applications") content = <Table rows={(data||[]).map((x:Row)=>({...x,job_role:x.drive?.job_role,company:x.company?.name,applied_at:x.applied_at?new Date(x.applied_at).toLocaleDateString():""}))} columns={[["job_role","Role"],["company","Company"],["status","Status"],["applied_at","Applied"]]}/>;
  else if (pathname === "/student/results") content = <Table rows={data||[]} columns={[["drive_id","Drive"],["result","Result"],["score","Score"],["remarks","Remarks"]]}/>;
  else if (pathname === "/student/rounds") content = <Table rows={(data||[]).map((r:Row)=>({...r,published_result:r.result?.result||"Pending"}))} columns={[["job_role","Role"],["name","Round"],["type","Type"],["date","Date"],["status","Status"],["published_result","Published result"]]}/>;
  else if (pathname === "/student/notifications") content = <div className="space-y-3">{(data||[]).map((n:Row)=><div key={n.id} className={`${panel} flex items-start justify-between gap-3`}><div><h3 className="font-medium">{n.title}</h3><p className="mt-1 text-sm text-slate-600">{n.message}</p></div>{!n.is_read&&<Button onClick={()=>send("/student/notifications",{id:n.id},"patch")}>Mark read</Button>}</div>)}</div>;
  else if (pathname === "/student/resume" || pathname === "/student/ai/resume") content = <div className="space-y-4"><div className={panel}><h2 className="font-semibold">Your resume</h2><p className="mt-1 text-sm text-slate-500">{data?.filename ? `Current file: ${data.filename}` : "Upload a PDF resume (up to 5 MB)."}</p><form className="mt-4 flex flex-wrap items-center gap-3" onSubmit={async e=>{e.preventDefault();const file=(e.currentTarget.elements.namedItem("file") as HTMLInputElement).files?.[0];if(!file)return;const form=new FormData();form.append("file",file);await send("/student/resume",form);}}><input type="file" name="file" accept="application/pdf" required className="text-sm"/><Button><Upload size={16} className="mr-2 inline"/>Upload PDF</Button>{data?.filename&&<button type="button" onClick={async()=>{try{const res=await api.get("/student/resume/download",{responseType:"blob"});const url=URL.createObjectURL(res.data);const a=document.createElement("a");a.href=url;a.download=data.filename;a.click();URL.revokeObjectURL(url);}catch(e:any){setError(e.response?.data?.error||"Could not download resume")}}} className="text-sm text-blue-600">Download current resume</button>}</form></div>{pathname.includes("ai")&&<div className={panel}><h2 className="font-semibold">Resume analysis</h2><Button className="mt-3" onClick={async()=>{try{const r=await api.post("/student/ai/resume");setData({...data,analysis:r.data.data});}catch(e:any){setError(e.response?.data?.error||"Analysis failed")}}}>Analyze resume</Button>{data?.analysis&&<div className="mt-4 space-y-2 text-sm"><p><b>Detected skills:</b> {data.analysis.skills.join(", ")||"None found"}</p><p><b>Education terms:</b> {data.analysis.education_mentions.join(", ")||"None found"}</p><p><b>Projects:</b> {data.analysis.project_count} · <b>Experience mentions:</b> {data.analysis.experience_mentions}</p><ul className="list-disc pl-5">{data.analysis.suggestions.map((s:string)=><li key={s}>{s}</li>)}</ul></div>}</div>}</div>;
  else if (pathname === "/student/ai/matching") content = <div className="space-y-3">{(data||[]).map((m:Row)=><div key={m.drive.id} className={panel}><div className="flex justify-between"><h3 className="font-semibold">{m.drive.job_role}</h3><b className="text-blue-700">{m.score}% skill overlap</b></div><p className="text-sm text-slate-500">Matched: {m.matched_skills.join(", ")||"None"} · Missing: {m.missing_skills.join(", ")||"None"}</p><button className="mt-2 text-sm text-blue-600" onClick={()=>setSelectedDrive(m.drive.id)}>View skill gap</button></div>)}{selectedDrive&&<GapPanel drive={selectedDrive}/>}</div>;
  else if (pathname === "/student/ai/skill-gap") content = <div className={panel}><p className="text-sm">Open Job Matching and choose “View skill gap” for a drive-specific plan.</p></div>;
  else if (pathname === "/student/ai/careers") content = <div className="grid gap-3 md:grid-cols-2">{(data||[]).map((c:Row)=><div key={c.career} className={panel}><h3 className="font-semibold">{c.career}</h3><p className="mt-2 text-sm text-slate-600">{c.explanation}</p><p className="mt-2 text-xs text-blue-700">Related skills: {c.matched_skills.join(", ")||"Add profile skills to personalize"}</p></div>)}</div>;
  else if (pathname === "/student/ai/interview") content = <InterviewPanel />;
  else if (pathname === "/student/ai/assistant") content = <div className={panel}><div className="min-h-40 space-y-3">{data?.answer&&<p className="max-w-xl rounded-lg bg-blue-50 p-3 text-sm">{data.answer}</p>}</div><form className="mt-4 flex gap-2" onSubmit={async e=>{e.preventDefault();try{const r=await api.post("/student/ai/assistant",{message});setData(r.data.data);setMessage("");}catch(e:any){setError(e.response?.data?.error||"Assistant unavailable")}}}><input value={message} onChange={e=>setMessage(e.target.value)} placeholder="Ask about drives, applications, results…" className={field}/><Button><Send size={16}/></Button></form></div>;
  else if (pathname === "/admin/students") content = <Table rows={data||[]} columns={[["id","Student ID"],["name","Student"],["enrollment_no","Enrollment"],["department","Department"],["graduation_year","Year"],["cgpa","CGPA"],["skills","Skills"]]}/>;
  else if (pathname === "/admin/companies") content = <div className="space-y-4"><form onSubmit={onSubmit(f=>send("/admin/companies",{name:value(f,"name"),website:value(f,"website"),location:value(f,"location"),description:value(f,"description")}))} className={`${panel} grid gap-3 md:grid-cols-2`}><Input label="Company name" name="name"/><Input label="Website" name="website" required={false}/><Input label="Location" name="location" required={false}/><TextArea label="Description" name="description"/><Button>Add company</Button></form><Table rows={data||[]} columns={[["id","Company ID"],["name","Company"],["location","Location"],["website","Website"]]}/><AdminEditPanel entity="company" rows={data||[]} onDone={load} onError={setError}/></div>;
  else if (pathname === "/admin/drives") content = <div className="space-y-4"><form onSubmit={onSubmit(f=>send("/admin/drives",{company_id:value(f,"company_id"),job_role:value(f,"job_role"),description:value(f,"description"),package_lpa:Number(value(f,"package_lpa")),deadline:new Date(value(f,"deadline")).toISOString(),status:value(f,"status"),eligibility:{min_cgpa:Number(value(f,"min_cgpa")),departments:parseList(value(f,"departments")),graduation_year:Number(value(f,"graduation_year")),max_backlogs:Number(value(f,"max_backlogs")),required_skills:parseList(value(f,"required_skills"))}}))} className={`${panel} grid gap-3 md:grid-cols-2`}><label className="block text-sm text-slate-700">Company<select name="company_id" required defaultValue="" className={field}><option value="" disabled>Select a company</option>{companies.map(company=><option key={company.id} value={company.id}>{company.name}{company.location ? ` — ${company.location}` : ""}</option>)}</select>{companies.length===0&&<span className="mt-1 block text-xs text-amber-700">Add a company in Companies before creating a drive.</span>}</label><Input label="Job role" name="job_role"/><Input label="Package (LPA)" name="package_lpa" type="number"/><Input label="Application deadline" name="deadline" type="date"/><Input label="Minimum CGPA" name="min_cgpa" type="number"/><Input label="Graduation year" name="graduation_year" type="number"/><Input label="Maximum backlogs" name="max_backlogs" type="number"/><Input label="Status (draft/open)" name="status" defaultValue="draft"/><TextArea label="Eligible departments (comma separated)" name="departments"/><TextArea label="Required skills (comma separated)" name="required_skills"/><TextArea label="Role description" name="description"/><Button disabled={companies.length===0}>Create drive</Button></form><Table rows={data||[]} columns={[["id","Drive ID"],["job_role","Role"],["status","Status"],["package_lpa","LPA"],["deadline","Deadline"]]}/><AdminEditPanel entity="drive" rows={data||[]} onDone={load} onError={setError}/></div>;
  else if (pathname.includes("applications") || pathname.includes("shortlisting")) content = <div className="space-y-4"><Table rows={(data||[]).map((a:Row)=>({...a,student_name:a.student?.name,job_role:a.drive?.job_role}))} columns={[["id","Application ID"],["student_name","Student"],["job_role","Role"],["status","Status"],["applied_at","Applied"]]}/><div className={panel}><h3 className="font-semibold">Update application status</h3><form onSubmit={onSubmit(f=>send("/admin/applications",{application_id:value(f,"application_id"),status:value(f,"status")},"patch"))} className="mt-3 flex flex-wrap gap-3"><input name="application_id" placeholder="Application ID" required className={`${field} max-w-xs`}/><select name="status" className={field}><option>shortlisted</option><option>rejected</option><option>selected</option></select><Button>Update</Button></form></div></div>;
  else if (pathname === "/admin/rounds") content = <div className="space-y-4"><form onSubmit={onSubmit(f=>send("/admin/rounds",{drive_id:value(f,"drive_id"),name:value(f,"name"),type:value(f,"type"),order:Number(value(f,"order")),date:value(f,"date")?new Date(value(f,"date")).toISOString():null,mode:value(f,"mode")}))} className={`${panel} grid gap-3 md:grid-cols-2`}><Input label="Drive ID" name="drive_id"/><Input label="Round name" name="name"/><Input label="Type" name="type"/><Input label="Order" name="order" type="number"/><Input label="Date" name="date" type="date" required={false}/><Input label="Mode" name="mode" required={false}/><Button>Create placement round</Button></form><Table rows={data||[]} columns={[["name","Round"],["type","Type"],["order","Order"],["status","Status"]]}/></div>;
  else if (pathname === "/admin/results") content = <div className="space-y-4"><form onSubmit={onSubmit(f=>send("/admin/results",{round_id:value(f,"round_id"),drive_id:value(f,"drive_id"),student_id:value(f,"student_id"),result:value(f,"result"),score:Number(value(f,"score")),remarks:value(f,"remarks"),published:f.get("published")==="on"}))} className={`${panel} grid gap-3 md:grid-cols-2`}><Input label="Round ID" name="round_id"/><Input label="Drive ID" name="drive_id"/><Input label="Student ID" name="student_id"/><Input label="Score" name="score" type="number"/><label className="text-sm">Result<select name="result" className={field}><option>pending</option><option>pass</option><option>fail</option></select></label><TextArea label="Remarks" name="remarks"/><label className="flex items-center gap-2 text-sm"><input type="checkbox" name="published"/>Publish result to student</label><Button>Save result</Button></form><Table rows={data||[]} columns={[["student_id","Student ID"],["round_id","Round ID"],["result","Result"],["published","Published"]]}/></div>;
  else if (pathname === "/admin/notifications") content = <div className="space-y-4"><form onSubmit={onSubmit(f=>send("/admin/notifications",{title:value(f,"title"),message:value(f,"message"),student_id:value(f,"student_id")||undefined}))} className={`${panel} grid gap-3`}><Input label="Title" name="title"/><TextArea label="Message" name="message"/><Input label="Student ID (leave blank to notify all students)" name="student_id" required={false}/><Button>Send notification</Button></form><Table rows={data||[]} columns={[["title","Title"],["message","Message"],["is_read","Read"],["created_at","Sent"]]}/></div>;
  else if (pathname === "/admin/history") content = <Table rows={data||[]} columns={[["student_name","Student"],["company_name","Company"],["job_role","Role"],["package_lpa","LPA"],["placement_year","Year"]]}/>;
  else content = <div className={panel}><p className="text-sm text-slate-600">No records available yet. Once students apply and rounds are added, this section will show the latest placement data.</p></div>;

  return <section><div className="mb-5"><h2 className="text-2xl font-semibold text-slate-900">{title}</h2><p className="mt-1 text-sm text-slate-500">Manage your placement information and next steps.</p></div>{pathname.startsWith("/student/ai/")&&<p className="mb-4 rounded-lg border border-blue-100 bg-blue-50 p-3 text-xs text-blue-800">AI suggestions are guidance only. If the TPO configures Gemini, your resume text, interview answer, or question may be sent to Google for that request; only submit information you are comfortable sharing.</p>}<Status/>{content}</section>;
}

function GapPanel({drive}: {drive:string}) {
  const [data,setData]=useState<any>(null); const [error,setError]=useState("");
  useEffect(()=>{api.get(`/student/ai/skill-gap?drive_id=${drive}`).then(r=>setData(r.data.data)).catch(e=>setError(e.response?.data?.error||"Could not load skill gap"));},[drive]);
  return <div className="rounded-xl border border-blue-200 bg-blue-50 p-4"><h3 className="font-medium">Skill gap</h3>{error&&<p className="text-sm text-red-600">{error}</p>}<p className="mt-2 text-sm">Missing: {data?.missing_skills?.join(", ")||"None"}</p><ul className="mt-2 list-disc pl-5 text-sm">{data?.recommendations?.map((x:string)=><li key={x}>{x}</li>)}</ul></div>;
}

function InterviewPanel() {
  const [role,setRole]=useState("Software Developer"); const [data,setData]=useState<any>(null); const [question,setQuestion]=useState(""); const [answer,setAnswer]=useState(""); const [result,setResult]=useState<any>(null); const [error,setError]=useState("");
  const load=async()=>{setError("");try{const r=await api.get(`/student/ai/interview?role=${encodeURIComponent(role)}`);setData(r.data.data);setQuestion(r.data.data.questions[0]);}catch(e:any){setError(e.response?.data?.error||"Could not load questions")}};
  useEffect(()=>{load();},[]);
  return <div className="space-y-4"><div className={panel}><div className="flex flex-wrap gap-3"><input value={role} onChange={e=>setRole(e.target.value)} className={`${field} max-w-sm`}/><button onClick={load} className="rounded-lg border px-4 py-2 text-sm">Get questions</button></div>{error&&<p className="mt-3 text-sm text-red-600">{error}</p>}<div className="mt-4 space-y-2">{data?.questions?.map((q:string)=><label key={q} className="flex gap-2 text-sm"><input type="radio" name="question" checked={question===q} onChange={()=>setQuestion(q)}/>{q}</label>)}</div><textarea value={answer} onChange={e=>setAnswer(e.target.value)} rows={5} placeholder="Write your answer…" className={field}/><button onClick={async()=>{try{const r=await api.post("/student/ai/interview",{role,question,answer});setResult(r.data.data)}catch(e:any){setError(e.response?.data?.error||"Could not submit answer")}}} className="rounded-lg bg-blue-600 px-4 py-2 text-sm text-white">Get feedback</button></div>{result&&<div className="rounded-xl bg-green-50 p-4 text-sm"><b>Score: {result.score}/10</b><p className="mt-1">{result.feedback}</p><p>{result.suggestion}</p></div>}</div>;
}

function AdminEditPanel({entity, rows, onDone, onError}: {entity:"company"|"drive";rows:Row[];onDone:()=>void;onError:(error:string)=>void}) {
  const [target,setTarget]=useState("");
  const label=entity==="company"?"company":"drive";
  const selected=rows.find(row=>row.id===target);
  const update=async(event:FormEvent<HTMLFormElement>)=>{
    event.preventDefault(); if(!target)return;
    const form=new FormData(event.currentTarget);
    const payload:Row=entity==="company"
      ? {name:String(form.get("name")||""),website:String(form.get("website")||""),location:String(form.get("location")||""),description:String(form.get("description")||"")}
      : {job_role:String(form.get("job_role")||""),description:String(form.get("description")||""),package_lpa:Number(form.get("package_lpa")||0),status:String(form.get("status")||"draft"),deadline:new Date(String(form.get("deadline"))).toISOString(),eligibility:{min_cgpa:Number(form.get("min_cgpa")||0),departments:String(form.get("departments")||"").split(",").map(v=>v.trim()).filter(Boolean),graduation_year:Number(form.get("graduation_year")||0)||null,max_backlogs:Number(form.get("max_backlogs")||0),required_skills:String(form.get("required_skills")||"").split(",").map(v=>v.trim()).filter(Boolean)}};
    onError("");
    const collection=entity==="company"?"companies":"drives";
    try{await api.patch(`/admin/${collection}/${target}`,payload);onDone();}
    catch(e:any){onError(e.response?.data?.error||`Could not update ${label}`)}
  };
  const remove=async()=>{
    if(!target||!window.confirm(`Delete this ${label}? This cannot be undone.`))return;
    onError("");
    const collection=entity==="company"?"companies":"drives";
    try{await api.delete(`/admin/${collection}/${target}`);setTarget("");onDone();}
    catch(e:any){onError(e.response?.data?.error||`Could not delete ${label}`)}
  };
  return <section className={panel}><h3 className="font-semibold">Edit or remove {label}</h3><label className="mt-3 block text-sm">Choose {label}<select className={field} value={target} onChange={e=>setTarget(e.target.value)}><option value="">Select…</option>{rows.map(row=><option key={row.id} value={row.id}>{entity==="company"?row.name:row.job_role} · {row.id}</option>)}</select></label>{selected&&<form key={selected.id} onSubmit={update} className="mt-4 grid gap-3 md:grid-cols-2">
    {entity==="company"?<><Input label="Name" name="name" defaultValue={selected.name}/><Input label="Website" name="website" required={false} defaultValue={selected.website}/><Input label="Location" name="location" required={false} defaultValue={selected.location}/><TextArea label="Description" name="description" defaultValue={selected.description}/></>:<><Input label="Job role" name="job_role" defaultValue={selected.job_role}/><Input label="Package (LPA)" name="package_lpa" type="number" defaultValue={selected.package_lpa}/><label className="block text-sm">Status<select className={field} name="status" defaultValue={selected.status}><option>draft</option><option>open</option><option>closed</option><option>completed</option></select></label><Input label="Deadline" name="deadline" type="date" defaultValue={selected.deadline?.slice(0,10)}/><Input label="Minimum CGPA" name="min_cgpa" type="number" defaultValue={selected.eligibility?.min_cgpa}/><Input label="Graduation year (0 for any)" name="graduation_year" type="number" defaultValue={selected.eligibility?.graduation_year||0}/><Input label="Maximum backlogs" name="max_backlogs" type="number" defaultValue={selected.eligibility?.max_backlogs}/><TextArea label="Departments (comma separated)" name="departments" defaultValue={selected.eligibility?.departments?.join(", ")}/><TextArea label="Required skills (comma separated)" name="required_skills" defaultValue={selected.eligibility?.required_skills?.join(", ")}/><TextArea label="Description" name="description" defaultValue={selected.description}/></>}
    <div className="flex gap-2 md:col-span-2"><button className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white">Save changes</button><button type="button" onClick={remove} className="rounded-lg border border-red-200 px-4 py-2 text-sm text-red-700">Delete {label}</button></div>
  </form>}</section>;
}
