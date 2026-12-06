import { useEffect, useState } from "react";
import { createClient, type Session } from "@supabase/supabase-js";
const CONFIG_OK = !!(import.meta.env.VITE_SUPABASE_URL && import.meta.env.VITE_SUPABASE_ANON_KEY && import.meta.env.VITE_API_BASE_URL);
const sb = CONFIG_OK ? createClient(import.meta.env.VITE_SUPABASE_URL, import.meta.env.VITE_SUPABASE_ANON_KEY) : (null as unknown as ReturnType<typeof createClient>);
const API = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");
let token = "";
const fetchApi = (u: string, o: RequestInit) => fetch(u, o).catch(() => { throw new Error("Cannot reach the API. Check VITE_API_BASE_URL and that FRONTEND_URL on the backend matches this site."); });
async function api(path: string, method = "GET", body?: unknown, extra: Record<string, string> = {}) {
  const r = await fetchApi(API + path, { method, headers: { Authorization: "Bearer " + token, "Content-Type": "application/json", ...extra }, body: body ? JSON.stringify(body) : undefined });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.detail || r.statusText);
  return j;
}
const KEYS: Record<string, string> = { po_supplier: "PO: invalid supplier", po_dup: "PO: duplicate", inv_sync: "Inventory sync", inv_amt: "Invoice mismatch", api_auth: "API auth failure", db_schema: "DB schema mismatch", cfg_missing: "Config missing", job_fail: "Job failure" };
const NODES: Record<string, [string, number, number]> = { PO: ["Purchase Order", 60, 150], SUP: ["Supplier", 210, 150], INV: ["Inventory", 360, 150], IV: ["Invoice", 510, 150], FIN: ["Finance", 640, 150], API: ["Integration API", 210, 40], JOB: ["Job", 360, 40], CFG: ["Config", 510, 260], DB: ["Database", 640, 260] };
const EDGES = [["PO", "SUP"], ["SUP", "INV"], ["INV", "IV"], ["IV", "FIN"], ["API", "SUP"], ["JOB", "INV"], ["CFG", "IV"], ["DB", "FIN"]];
const btn = "rounded-lg border border-neutral-700 px-3 py-1.5 text-sm hover:border-lime-300 disabled:opacity-40";
const pri = "rounded-lg bg-lime-300 px-3 py-1.5 text-sm font-bold text-black disabled:opacity-40";
const card = "rounded-2xl border border-neutral-800 bg-neutral-900 p-4";

const AI_PROVIDERS = ["groq", "openrouter", "gemini", "mistral", "cerebras"];
function getAi() { try { return JSON.parse(localStorage.getItem("erpdoctor.ai") || "null"); } catch { return null; } }
function aiHeaders(): Record<string, string> { const a = getAi(); return a ? { "X-AI-Provider": a.provider, "X-AI-Key": a.key, "X-AI-Model": a.model } : {}; }
function AiKey() {
  const cur = getAi();
  const [p, setP] = useState(cur?.provider || "groq"), [model, setModel] = useState(cur?.model || ""), [key, setKey] = useState("");
  const [note, setNote] = useState(cur ? `Key saved in this browser (${cur.provider}, ${cur.model})` : "No key saved");
  function save() { if (!key || !model) return setNote("Enter a model name and key"); try { localStorage.setItem("erpdoctor.ai", JSON.stringify({ provider: p, model: model.trim(), key: key.trim() })); setKey(""); setNote(`Key saved in this browser (${p}, ${model})`); } catch { setNote("Could not save in this browser"); } }
  function clear() { try { localStorage.removeItem("erpdoctor.ai"); } catch { /* ignore */ } setKey(""); setNote("Key removed"); }
  return <div className={card + " space-y-2"}><h2 className="font-bold">Bring your own AI key (optional)</h2>
    <p className="text-xs text-neutral-400">Investigation stays deterministic and needs no key. A key only enables plain-language explanations. It stays in this browser, is sent over HTTPS with each request, and the server never stores or logs it. Use a free-tier key from a supported provider; limits change, so check the provider.</p>
    <select className="w-full rounded-lg bg-neutral-800 p-2 text-sm" value={p} onChange={e => setP(e.target.value)}>{AI_PROVIDERS.map(x => <option key={x}>{x}</option>)}</select>
    <input className="w-full rounded-lg bg-neutral-800 p-2 text-sm" placeholder="Model name (copy from provider docs)" value={model} onChange={e => setModel(e.target.value)} />
    <input type="password" autoComplete="off" className="w-full rounded-lg bg-neutral-800 p-2 text-sm" placeholder="API key" value={key} onChange={e => setKey(e.target.value)} />
    <div className="flex gap-2"><button className={pri} onClick={save}>Save key</button><button className={btn} onClick={clear}>Remove key</button></div><p className="text-xs text-amber-300">{note}</p></div>;
}

function Auth() {
  const [mode, setMode] = useState<"in" | "up" | "reset">("in");
  const [f, setF] = useState({ name: "", email: "", password: "" });
  const [msg, setMsg] = useState("");
  async function go() {
    setMsg("");
    if (!f.email.includes("@")) return setMsg("Enter a valid email");
    if (mode !== "reset" && f.password.length < 8) return setMsg("Password must be at least 8 characters");
    if (mode === "up" && !f.name.trim()) return setMsg("Name is required");
    const r = mode === "in" ? await sb.auth.signInWithPassword({ email: f.email, password: f.password })
      : mode === "up" ? await sb.auth.signUp({ email: f.email, password: f.password, options: { data: { full_name: f.name }, emailRedirectTo: location.origin } })
      : await sb.auth.resetPasswordForEmail(f.email, { redirectTo: location.origin });
    if (r.error) return setMsg(r.error.message);
    setMsg(mode === "up" ? "Check your email to verify your account, then sign in." : mode === "reset" ? "Password reset email sent." : "");
  }
  return <div className="mx-auto mt-16 max-w-sm p-4"><h1 className="text-3xl font-extrabold">ERP <span className="text-lime-300">Doctor</span></h1><p className="mb-6 text-neutral-400">From enterprise incident to verified resolution.</p>
    <div className={card + " space-y-3"}>
      {mode === "up" && <input className="w-full rounded-lg bg-neutral-800 p-2" placeholder="Name" value={f.name} onChange={e => setF({ ...f, name: e.target.value })} />}
      <input className="w-full rounded-lg bg-neutral-800 p-2" placeholder="Email" value={f.email} onChange={e => setF({ ...f, email: e.target.value })} />
      {mode !== "reset" && <input type="password" className="w-full rounded-lg bg-neutral-800 p-2" placeholder="Password" value={f.password} onChange={e => setF({ ...f, password: e.target.value })} />}
      <button className={pri + " w-full"} onClick={go}>{mode === "in" ? "Sign in" : mode === "up" ? "Create account" : "Send reset link"}</button>
      {msg && <p className="text-sm text-amber-300">{msg}</p>}
      <div className="flex justify-between text-sm text-neutral-400"><button onClick={() => setMode(mode === "in" ? "up" : "in")}>{mode === "in" ? "Register" : "Back to sign in"}</button>{mode === "in" && <button onClick={() => setMode("reset")}>Forgot password?</button>}</div>
    </div></div>;
}

function Shell({ session }: { session: Session }) {
  const [tab, setTab] = useState("dash");
  const [m, setM] = useState<any>(null), [inc, setInc] = useState<any[]>([]), [logs, setLogs] = useState<any[]>([]), [aud, setAud] = useState<any[]>([]);
  const [q, setQ] = useState(""), [st, setSt] = useState(""), [sel, setSel] = useState<string | null>(null), [rep, setRep] = useState(""), [fmt, setFmt] = useState("md"), [msg, setMsg] = useState(""), [bl, setBl] = useState<Record<string, string[]>>({});
  async function refresh() {
    try {
      const [a, b, c, d] = await Promise.all([api("/api/dashboard"), api(`/api/incidents?q=${encodeURIComponent(q)}&status=${st}`), api("/api/simulator/logs"), api("/api/audit")]);
      setM(a); setInc(b); setLogs(c); setAud(d);
      const bad = Object.keys(a.service_health).filter(k => !a.service_health[k]), o: Record<string, string[]> = {};
      for (const s of bad) o[s] = (await api(`/api/dependencies/${s}/blast`)).downstream;
      setBl(o);
      setRep((await api("/api/reports?fmt=" + fmt)).content);
    } catch (e: any) { setMsg(e.message); }
  }
  useEffect(() => { refresh(); }, [q, st, fmt]);
  async function call(p: string, method = "POST", body?: unknown) { try { setMsg(""); await api(p, method, body); } catch (e: any) { setMsg(e.message); } await refresh(); }
  const cur = inc.find(i => i.id === sel);
  const [aiText, setAiText] = useState("");
  async function explain() { try { setMsg(""); setAiText("Thinking…"); const r = await api(`/api/incidents/${cur?.id}/ai-explain`, "POST", undefined, aiHeaders()); setAiText(r.text); } catch (e: any) { setAiText(""); setMsg(e.message); } }
  const steps: [string, string, (i: any) => boolean][] = [["investigate", "1 Investigate", i => i.status === "resolved"], ["remediation", "2 Generate fix", i => i.status !== "investigated"], ["approve", "3 Approve", i => i.status !== "proposed"], ["execute", "4 Execute", i => i.status !== "approved"], ["verify", "5 Verify", i => i.status !== "executed"], ["rollback", "Rollback", i => !i.snap || ["open", "resolved"].includes(i.status)]];
  const tabs = [["dash", "Dashboard"], ["sim", "Simulator"], ["inc", "Incidents"], ["map", "Dependency Map"], ["audit", "Audit"], ["rep", "Reports"], ["settings", "Settings"], ["profile", "Profile"]];
  return <div className="min-h-screen md:flex">
    <nav className="flex gap-1 overflow-x-auto border-b border-neutral-800 bg-neutral-900 p-2 md:block md:w-52 md:border-r md:border-b-0"><div className="hidden p-2 text-lg font-extrabold md:block">ERP <span className="text-lime-300">Doctor</span></div>
      {tabs.map(([k, l]) => <button key={k} onClick={() => setTab(k)} className={`whitespace-nowrap rounded-lg px-3 py-2 text-left text-sm md:block md:w-full ${tab === k ? "bg-lime-300 font-bold text-black" : "text-neutral-400"}`}>{l}</button>)}</nav>
    <main className="flex-1 space-y-4 p-4">
      {msg && <div className="rounded-lg bg-red-950 p-2 text-sm text-red-300">{msg}</div>}
      {tab === "dash" && m && <><h1 className="text-2xl font-bold">Dashboard</h1><div className="grid grid-cols-2 gap-3 md:grid-cols-4">{[["Total", m.total], ["Open", m.open], ["Critical", m.critical], ["Resolved", m.resolved], ["Pending approvals", m.pending_approvals], ["Failed", m.failed], ["Avg investigation ms", m.avg_investigation_ms], ["Success rate", m.success_rate == null ? "n/a" : m.success_rate + "%"]].map(([l, v]) => <div key={l as string} className={card}><div className="text-2xl font-extrabold">{v}</div><div className="text-xs text-neutral-400">{l}</div></div>)}</div>
        <div className={card}><h2 className="mb-2 font-bold">Service health</h2>{Object.entries(m.service_health).map(([k, ok]) => <div key={k} className="flex justify-between py-1 text-sm"><span>{k}</span><span className={ok ? "text-green-400" : "text-red-400"}>{ok ? "healthy" : "failing"}</span></div>)}</div></>}
      {tab === "sim" && <><div className="flex items-center justify-between"><h1 className="text-2xl font-bold">ERP Simulator</h1><button className={btn} onClick={() => call("/api/simulator/reset")}>Reset</button></div>
        <div className="grid gap-3 md:grid-cols-2">{Object.entries(KEYS).map(([k, l]) => <div key={k} className={card + " flex items-center justify-between"}><span>{l}</span><span className="flex gap-2"><button className={btn} onClick={() => call(`/api/simulator/${k}/trigger`)}>Trigger</button><button className={pri} onClick={async () => { await call("/api/incidents", "POST", { key: k }); setTab("inc"); }}>Incident</button></span></div>)}</div>
        <div className={card}><h2 className="mb-2 font-bold">System logs</h2>{logs.slice(-12).reverse().map((l, i) => <div key={i} className="font-mono text-xs text-neutral-400">[{l.svc}] {l.msg}</div>)}</div></>}
      {tab === "inc" && <><h1 className="text-2xl font-bold">Incidents</h1><div className="flex gap-2"><input className="rounded-lg bg-neutral-800 p-2 text-sm" placeholder="Search" value={q} onChange={e => setQ(e.target.value)} /><select className="rounded-lg bg-neutral-800 p-2 text-sm" value={st} onChange={e => setSt(e.target.value)}><option value="">All</option>{["open", "investigated", "proposed", "approved", "executed", "resolved", "failed"].map(s => <option key={s}>{s}</option>)}</select></div>
        {inc.map(i => <div key={i.id} onClick={() => setSel(i.id)} className={card + " cursor-pointer " + (sel === i.id ? "border-lime-300" : "")}><b>{i.id} {i.title}</b> <span className="text-xs text-neutral-400">{i.severity} · {i.status}</span></div>)}
        {cur && <div className={card + " space-y-3"}><div className="flex flex-wrap gap-2">{steps.map(([s, l, dis]) => <button key={s} className={s === "investigate" ? pri : btn} disabled={dis(cur)} onClick={() => call(`/api/incidents/${cur.id}/${s}`)}>{l}</button>)}</div>
          {cur.inv && <div className="text-sm"><button className={btn} onClick={explain}>Explain with my AI key</button>{aiText && <p className="mt-2 text-neutral-300">{aiText}<br /><i className="text-xs text-neutral-500">AI-generated and advisory only. The diagnosis comes from deterministic checks.</i></p>}</div>}
          {cur.inv && <div><h3 className="font-bold">Root cause: {cur.inv.category} <span className="text-lime-300">({cur.inv.confidence}% evidence{cur.inv.confirmed ? ", confirmed" : ", unconfirmed"})</span></h3><p className="text-sm text-neutral-400">Impact: {cur.inv.impact}</p>{cur.inv.evidence.map((e: any, i: number) => <div key={i} className="text-sm">{e.ok ? "✔" : "✘"} {e.text}</div>)}</div>}
          {cur.rem && <div className="text-sm"><h3 className="font-bold">Remediation (risk {cur.rem.risk})</h3>{cur.rem.fix}<br />Affected: {cur.rem.affected.join(", ")}<br />Rollback: {cur.rem.rollback}<br />{cur.approved ? "Approved" : "Awaiting human approval"}</div>}
          {cur.ver && <div className="text-sm"><h3 className="font-bold">Verification: {cur.ver.result}</h3>{cur.ver.assertions.map((a: any, i: number) => <div key={i}>{a.pass ? "PASS" : "FAIL"} {a.name}</div>)}</div>}</div>}</>}
      {tab === "map" && m && <><h1 className="text-2xl font-bold">Dependency Map</h1><div className={card}><svg viewBox="0 0 700 310" className="w-full"><defs><marker id="ar" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0L8,4L0,8z" fill="#777" /></marker></defs>
        {EDGES.map(([a, b]) => { const A = NODES[a], B = NODES[b]; return <line key={a + b} x1={A[1]} y1={A[2]} x2={B[1]} y2={B[2]} stroke="#555" markerEnd="url(#ar)" />; })}
        {Object.entries(NODES).map(([k, [l, x, y]]) => { const bad = m.service_health[k] === false, aff = (Object.values(bl) as string[][]).some(d => d.includes(k)); return <g key={k}><rect x={x - 50} y={y - 20} width="100" height="40" rx="10" fill="#171717" stroke={bad ? "#f87171" : aff ? "#fbbf24" : "#4ade80"} strokeWidth="2" /><text x={x} y={y + 4} textAnchor="middle" fill="#eee" fontSize="11">{l}</text></g>; })}</svg>
        <p className="text-sm text-neutral-400">Red = failing, amber = in blast radius, green = healthy.</p>{(Object.entries(bl) as [string, string[]][]).map(([k, d]) => <p key={k} className="text-sm">{k} affects: {d.join(", ")}</p>)}</div></>}
      {tab === "audit" && <><h1 className="text-2xl font-bold">Audit Logs</h1><div className={card}>{aud.map((a, i) => <div key={i} className="py-1 font-mono text-xs text-neutral-400">{new Date(a.ts * 1000).toLocaleString()} · {a.event}</div>)}</div></>}
      {tab === "rep" && <><h1 className="text-2xl font-bold">Reports</h1><div className="flex gap-2"><button className={fmt === "md" ? pri : btn} onClick={() => setFmt("md")}>Markdown</button><button className={fmt === "json" ? pri : btn} onClick={() => setFmt("json")}>JSON</button>
        <button className={btn} onClick={() => { const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([rep])); a.download = "erp-doctor-report." + (fmt === "md" ? "md" : "json"); a.click(); }}>Download</button></div><pre className={card + " overflow-auto text-xs"}>{rep}</pre></>}
      {tab === "settings" && <><h1 className="text-2xl font-bold">Settings</h1><AiKey /></>}
      {tab === "profile" && <><h1 className="text-2xl font-bold">Profile</h1><div className={card + " space-y-2"}><p>Name: {session.user.user_metadata?.full_name}</p><p>Email: {session.user.email}</p><button className={btn} onClick={() => sb.auth.signOut()}>Log out</button></div><AiKey /></>}
    </main></div>;
}

function NewPassword({ done }: { done: () => void }) {
  const [pw, setPw] = useState(""), [msg, setMsg] = useState("");
  async function go() { if (pw.length < 8) return setMsg("Password must be at least 8 characters"); const r = await sb.auth.updateUser({ password: pw }); if (r.error) setMsg(r.error.message); else done(); }
  return <div className="mx-auto mt-16 max-w-sm p-4"><div className={card + " space-y-3"}><h1 className="text-xl font-bold">Set a new password</h1>
    <input type="password" className="w-full rounded-lg bg-neutral-800 p-2" placeholder="New password" value={pw} onChange={e => setPw(e.target.value)} />
    <button className={pri + " w-full"} onClick={go}>Update password</button>{msg && <p className="text-sm text-amber-300">{msg}</p>}</div></div>;
}

export default function App() {
  const [s, setS] = useState<Session | null | undefined>(undefined);
  const [recovery, setRecovery] = useState(false);
  useEffect(() => {
    if (!CONFIG_OK) return;
    sb.auth.getSession().then(({ data }) => { token = data.session?.access_token ?? ""; setS(data.session); });
    const { data } = sb.auth.onAuthStateChange((ev, n) => { token = n?.access_token ?? ""; setS(n); if (ev === "PASSWORD_RECOVERY") setRecovery(true); });
    return () => data.subscription.unsubscribe();
  }, []);
  if (!CONFIG_OK) return <p className="p-8">Missing configuration: set VITE_SUPABASE_URL, VITE_SUPABASE_ANON_KEY and VITE_API_BASE_URL (see .env.example), then rebuild.</p>;
  if (s === undefined) return <p className="p-8">Loading…</p>;
  if (recovery && s) return <NewPassword done={() => setRecovery(false)} />;
  return s ? <Shell session={s} /> : <Auth />;
}
