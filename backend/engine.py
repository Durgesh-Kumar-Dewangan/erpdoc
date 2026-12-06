"""Deterministic ERP Doctor engine: simulator, investigation, graph, remediation, verification. Stdlib only."""
import copy, json, time

class Conflict(ValueError): pass

def fresh():
    p = lambda i, s, a, r: {"id": i, "sup": s, "req": s, "amt": a, "ref": r, "st": "ok"}
    return {"po": [p("PO-1001", "S-101", 500, "R1"), p("PO-1002", "S-102", 1200, "R2")], "sup": ["S-101", "S-102"],
            "inv": {"wh": 40, "erp": 40}, "invc": [{"id": "INV-1", "amt": 500, "po_amt": 500}],
            "api": {"st": 200, "token": "valid"},
            "db": {"need": ["id", "supplier_id", "amount", "currency"], "cols": ["id", "supplier_id", "amount", "currency"]},
            "cfg": {"PAYMENT_TERMS": "NET30"}, "job": {"st": "ok", "err": 0}, "logs": [], "inc": [], "audit": [], "n": 1}

def log(w, svc, lvl, m): w["logs"].append({"svc": svc, "lvl": lvl, "msg": m}); del w["logs"][:-200]  # cap stored size
def audit(w, ev): w["audit"].insert(0, {"ts": time.time(), "event": ev}); del w["audit"][500:]
def bad_po(w): return [p["id"] for p in w["po"] if p["st"] != "cancelled" and p["sup"] not in w["sup"]]
def dup_po(w):
    seen, out = set(), []
    for p in w["po"]:
        if p["st"] == "cancelled": continue
        if p["ref"] in seen: out.append(p["id"])
        seen.add(p["ref"])
    return out
def miss_cols(w): return [c for c in w["db"]["need"] if c not in w["db"]["cols"]]

def t_po1(w): w["po"][1].update(sup="S-999", st="failed"); log(w, "PO", "ERROR", "PO-1002 rejected: supplier S-999 not found")
def t_po2(w): w["po"].append({"id": "PO-1003", "sup": "S-102", "req": "S-102", "amt": 1200, "ref": "R2", "st": "ok"}); log(w, "PO", "ERROR", "PO-1003 duplicates reference R2")
def t_inv(w): w["inv"]["erp"] = 55; log(w, "INV", "ERROR", "Sync failed: ERP=55 warehouse=40")
def t_iv(w): w["invc"][0]["amt"] = 550; log(w, "IV", "ERROR", "INV-1 amount 550 != PO amount 500")
def t_api(w): w["api"].update(st=401, token="expired"); log(w, "API", "ERROR", "401 token expired")
def t_db(w): w["db"]["cols"] = ["id", "supplier_id", "amount"]; log(w, "DB", "ERROR", 'column "currency" does not exist')
def t_cfg(w): w["cfg"]["PAYMENT_TERMS"] = None; log(w, "CFG", "ERROR", "PAYMENT_TERMS is null")
def t_job(w): w["job"].update(st="failed", err=3); log(w, "JOB", "ERROR", "nightly_reconcile failed after 3 retries")

def f_po1(w):
    for p in w["po"]:
        if p["id"] in bad_po(w): p.update(sup=p["req"], st="ok")
def f_po2(w):
    d = dup_po(w)
    for p in w["po"]:
        if p["id"] in d: p["st"] = "cancelled"
def f_inv(w): w["inv"]["erp"] = w["inv"]["wh"]
def f_iv(w):
    for i in w["invc"]: i["amt"] = i["po_amt"]
def f_api(w): w["api"].update(st=200, token="rotated")
def f_db(w): w["db"]["cols"] += miss_cols(w)
def f_cfg(w): w["cfg"]["PAYMENT_TERMS"] = "NET30"
def f_job(w): w["job"].update(st="ok", err=0)

def _c(cond, text): return (bool(cond), text)
SC = {
 "po_supplier": dict(n="Purchase Order: invalid supplier ID", svc="PO", part="po", sev="high", risk="Low", cat="Referential integrity violation", imp="Orders cannot reach suppliers.", fix="Reassign supplier from original request reference", trig=t_po1, fixfn=f_po1, chk=lambda w: [_c(bad_po(w), f"POs with unknown supplier: {bad_po(w)}")], aff=bad_po),
 "po_dup": dict(n="Purchase Order: duplicate transaction", svc="PO", part="po", sev="medium", risk="Medium", cat="Duplicate transaction", imp="Possible double payment.", fix="Cancel (not delete) duplicate PO", trig=t_po2, fixfn=f_po2, chk=lambda w: [_c(dup_po(w), f"Duplicate active POs: {dup_po(w)}")], aff=dup_po),
 "inv_sync": dict(n="Inventory: synchronization failure", svc="INV", part="inv", sev="high", risk="Medium", cat="Data synchronization drift", imp="Wrong stock levels.", fix="Align ERP stock to warehouse count", trig=t_inv, fixfn=f_inv, chk=lambda w: [_c(w["inv"]["wh"] != w["inv"]["erp"], f"warehouse={w['inv']['wh']} erp={w['inv']['erp']}")], aff=lambda w: ["SKU-9"]),
 "inv_amt": dict(n="Invoice: amount mismatch", svc="IV", part="invc", sev="medium", risk="Medium", cat="Financial data mismatch", imp="Payment dispute risk.", fix="Correct invoice amount to matched PO amount", trig=t_iv, fixfn=f_iv, chk=lambda w: [_c([i for i in w["invc"] if i["amt"] != i["po_amt"]], "Invoice amount differs from PO amount")], aff=lambda w: [i["id"] for i in w["invc"] if i["amt"] != i["po_amt"]]),
 "api_auth": dict(n="Integration API: authentication failure", svc="API", part="api", sev="critical", risk="Low", cat="Expired credential", imp="Supplier integrations rejected.", fix="Rotate integration token (simulated)", trig=t_api, fixfn=f_api, chk=lambda w: [_c(w["api"]["st"] == 401, f"HTTP {w['api']['st']}, token {w['api']['token']}")], aff=lambda w: ["supplier-api"]),
 "db_schema": dict(n="Database: schema mismatch", svc="DB", part="db", sev="critical", risk="High", cat="Schema drift", imp="Finance writes fail.", fix="Add missing columns from allow-listed migration", trig=t_db, fixfn=f_db, chk=lambda w: [_c(miss_cols(w), f"Missing columns: {miss_cols(w)}")], aff=miss_cols),
 "cfg_missing": dict(n="Configuration: missing value", svc="CFG", part="cfg", sev="medium", risk="Low", cat="Missing configuration", imp="Due dates cannot be computed.", fix="Restore PAYMENT_TERMS default NET30", trig=t_cfg, fixfn=f_cfg, chk=lambda w: [_c(w["cfg"]["PAYMENT_TERMS"] is None, f"PAYMENT_TERMS={w['cfg']['PAYMENT_TERMS']}")], aff=lambda w: ["PAYMENT_TERMS"]),
 "job_fail": dict(n="Background Job: execution failure", svc="JOB", part="job", sev="high", risk="Low", cat="Job execution failure", imp="Reconciliation not running.", fix="Re-queue job and clear error counter", trig=t_job, fixfn=f_job, chk=lambda w: [_c(w["job"]["st"] == "failed", f"status={w['job']['st']} errors={w['job']['err']}")], aff=lambda w: ["nightly_reconcile"]),
}
EDGES = [("PO", "SUP"), ("SUP", "INV"), ("INV", "IV"), ("IV", "FIN"), ("API", "SUP"), ("JOB", "INV"), ("CFG", "IV"), ("DB", "FIN")]
import networkx as nx
G = nx.DiGraph(EDGES)
def blast(n): return {"service": n, "downstream": sorted(nx.descendants(G, n)) if n in G else [], "upstream": sorted(nx.ancestors(G, n)) if n in G else []}
def failing(w, svc): return any(s["svc"] == svc and s["chk"](w)[0][0] for s in SC.values())

def trigger(w, key):
    if key not in SC: raise KeyError(key)
    SC[key]["trig"](w); audit(w, f"Failure triggered: {key}")
def get(w, iid):
    for i in w["inc"]:
        if i["id"] == iid: return i
    raise KeyError(iid)
def create_incident(w, key):
    s = SC[key]
    if not s["chk"](w)[0][0]: raise Conflict("No active failure for this scenario")
    if any(i["key"] == key and i["status"] != "resolved" for i in w["inc"]): raise Conflict("Open incident already exists")
    i = {"id": f"INC-{w['n']:03d}", "key": key, "title": s["n"], "severity": s["sev"], "status": "open", "inv": None, "rem": None, "approved": False, "ver": None, "snap": None}
    w["n"] += 1; w["inc"].insert(0, i); audit(w, f"Incident created: {i['id']}"); return i
def investigate(w, i):
    s, t0 = SC[i["key"]], time.perf_counter()
    ev = [{"ok": ok, "text": t if ok else "Not observed: " + t} for ok, t in s["chk"](w)]
    last = [l for l in w["logs"] if l["svc"] == s["svc"]][-1:]
    ev.append({"ok": bool(last and last[0]["lvl"] == "ERROR"), "text": f"Latest {s['svc']} log: {last[0]['msg']}" if last else "No logs"})
    n = sum(e["ok"] for e in ev); repro = ev[0]["ok"]
    i["inv"] = {"category": s["cat"] if repro else "Not reproducible", "service": s["svc"], "impact": s["imp"], "evidence": ev, "confidence": round(100 * n / len(ev)), "confirmed": n == len(ev), "reproducible": repro, "ms": round((time.perf_counter() - t0) * 1000, 3)}
    i["status"] = "investigated"; audit(w, f"Investigated {i['id']}"); return i["inv"]
def propose(w, i):
    if not i["inv"] or not i["inv"]["reproducible"]: raise Conflict("Investigation must confirm a reproducible failure")
    s = SC[i["key"]]
    i["rem"] = {"fix": s["fix"], "risk": s["risk"], "affected": s["aff"](w), "outcome": "Failure condition clears and service health is OK", "rollback": f"Restore pre-execution snapshot of {s['part']}"}
    i["status"] = "proposed"; audit(w, f"Remediation proposed for {i['id']}")
def approve(w, i):
    if i["status"] != "proposed": raise Conflict("Nothing awaiting approval")
    i["approved"] = True; i["status"] = "approved"; audit(w, f"Approved {i['id']}")
def execute(w, i):
    if not i["approved"] or i["status"] != "approved": raise Conflict("Human approval required before execution")
    s = SC[i["key"]]; i["snap"] = json.dumps(w[s["part"]]); s["fixfn"](w)
    log(w, s["svc"], "INFO", f"Remediation executed for {i['id']}"); i["status"] = "executed"; audit(w, f"Executed {i['id']}")
def verify(w, i):
    if i["status"] != "executed": raise Conflict("Execute remediation before verification")
    s = SC[i["key"]]; a = [{"name": "Failure condition cleared", "pass": not ok} for ok, _ in s["chk"](w)] + [{"name": "Service health OK", "pass": not failing(w, s["svc"])}]
    p = sum(x["pass"] for x in a)
    r = ("MANUAL REVIEW" if i["inv"]["confidence"] < 50 else "VERIFIED") if p == len(a) else ("FAILED" if p == 0 else "PARTIALLY VERIFIED")
    i["ver"] = {"result": r, "assertions": a, "before": i["snap"], "after": json.dumps(w[s["part"]])}
    i["status"] = "resolved" if r == "VERIFIED" else "failed"; audit(w, f"Verification {r} for {i['id']}"); return i["ver"]
def rollback(w, i):
    if not i["snap"] or i["status"] in ("resolved", "open"): raise Conflict("Nothing to roll back")
    w[SC[i["key"]]["part"]] = json.loads(i["snap"]); i.update(status="open", inv=None, rem=None, ver=None, approved=False, snap=None); audit(w, f"Rolled back {i['id']}")
def metrics(w):
    I = w["inc"]; r = sum(i["status"] == "resolved" for i in I); f = sum(i["status"] == "failed" for i in I)
    ms = [i["inv"]["ms"] for i in I if i["inv"]]
    return {"total": len(I), "open": sum(i["status"] != "resolved" for i in I), "critical": sum(i["severity"] == "critical" and i["status"] != "resolved" for i in I), "resolved": r, "pending_approvals": sum(i["status"] == "proposed" for i in I), "failed": f, "avg_investigation_ms": round(sum(ms) / len(ms), 3) if ms else 0, "success_rate": round(100 * r / (r + f)) if r + f else None, "service_health": {s["svc"]: not failing(w, s["svc"]) for s in SC.values()}}
def report(w, fmt="md"):
    m = metrics(w)
    if fmt == "json": return json.dumps({"metrics": m, "incidents": w["inc"], "audit": w["audit"]}, indent=2)
    t = f"# ERP Doctor Report\n\n- Total: {m['total']}\n- Resolved: {m['resolved']}\n- Failed: {m['failed']}\n- Success rate: {m['success_rate']}\n\n"
    for i in w["inc"]: t += f"## {i['id']} {i['title']}\n- Status: {i['status']}\n- Root cause: {(i['inv'] or {}).get('category', 'not investigated')}\n- Verification: {(i['ver'] or {}).get('result', 'none')}\n\n"
    return t
