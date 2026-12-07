"""ERP landscape intelligence: normalization, knowledge graph, baseline drift, impact, risk and recommendations.

Pure functions over normalized snapshots with no database access, so they can be tested directly.
A dependency {"from": a, "to": b} means system a relies on system b.
"""
import re
from datetime import datetime, timezone

import networkx as nx

MAX_SYSTEMS = 500
MAX_DEPENDENCIES = 5000
DEFAULT_CRITICALITY = 3
SENSITIVE_MARKERS = ("password", "secret", "token", "credential", "api_key", "private_key", "auth")
CATEGORY_WEIGHT = {"security": 50, "topology": 40, "dependency": 30, "version": 25, "config": 20, "inventory": 10}
BAND_FLOORS = ((75, "critical"), (50, "high"), (25, "medium"), (1, "low"))
ACTIONS = {
    "security": "Verify approval for this security-relevant change, rotate the credential if it may have been exposed, and review access logs.",
    "topology": "Confirm the system was added or retired as planned, then update the baseline and notify owners of dependent systems.",
    "dependency": "Confirm the integration path is intended and add it to the impact test plan.",
    "version": "Review release notes and run regression tests on dependent systems before accepting the new version.",
    "config": "Confirm the change with the configuration owner and revert to the baseline value if it was not planned.",
    "inventory": "Reconcile the count with the system of record before accepting the change.",
}


class SnapshotError(ValueError):
    def __init__(self, errors):
        super().__init__("; ".join(errors))
        self.errors = errors


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def slug(value):
    return re.sub(r"[^a-z0-9]+", "-", str(value or "").strip().lower()).strip("-")


def _timestamp(value):
    text = str(value) if value else now_iso()
    try:
        datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    return text


def _whole_number(value, minimum, maximum):
    return isinstance(value, int) and not isinstance(value, bool) and minimum <= value <= maximum


def normalize(raw):
    """Validate a raw ERP snapshot (collection and normalization layer) and return its canonical form."""
    if not isinstance(raw, dict):
        raise SnapshotError(["Snapshot must be a JSON object"])
    items = raw.get("systems")
    if not isinstance(items, list) or not items:
        raise SnapshotError(["'systems' must be a non-empty list"])
    if len(items) > MAX_SYSTEMS:
        raise SnapshotError([f"at most {MAX_SYSTEMS} systems are supported"])
    errors, systems = [], {}
    for idx, item in enumerate(items):
        where = f"systems[{idx}]"
        if not isinstance(item, dict):
            errors.append(f"{where} must be an object")
            continue
        sid = slug(item.get("id") or item.get("name"))
        if not sid:
            errors.append(f"{where} needs an id or name")
            continue
        if sid in systems:
            errors.append(f"{where}: duplicate system '{sid}'")
            continue
        criticality = item.get("criticality", DEFAULT_CRITICALITY)
        if not _whole_number(criticality, 1, 5):
            errors.append(f"{sid}: criticality must be an integer from 1 to 5")
            criticality = DEFAULT_CRITICALITY
        config, inventory = item.get("config", {}), item.get("inventory", {})
        if not isinstance(config, dict) or not isinstance(inventory, dict):
            errors.append(f"{sid}: config and inventory must be objects")
            config, inventory = {}, {}
        counts = {}
        for name, value in inventory.items():
            if not _whole_number(value, 0, 10**12):
                errors.append(f"{sid}: inventory '{name}' must be a non-negative integer")
            else:
                counts[str(name)] = value
        systems[sid] = {
            "id": sid,
            "name": str(item.get("name") or sid).strip()[:120],
            "version": str(item.get("version") or "unknown").strip()[:60],
            "criticality": criticality,
            "config": {str(k).strip(): "" if v is None else str(v) for k, v in config.items()},
            "inventory": counts,
        }
    raw_deps = raw.get("dependencies") or []
    if not isinstance(raw_deps, list):
        errors.append("'dependencies' must be a list")
        raw_deps = []
    if len(raw_deps) > MAX_DEPENDENCIES:
        errors.append(f"at most {MAX_DEPENDENCIES} dependencies are supported")
    edges = set()
    for idx, dep in enumerate(raw_deps):
        where = f"dependencies[{idx}]"
        if not isinstance(dep, dict):
            errors.append(f"{where} must be an object")
            continue
        src, dst = slug(dep.get("from")), slug(dep.get("to"))
        if src not in systems or dst not in systems:
            errors.append(f"{where} references an unknown system")
        elif src == dst:
            errors.append(f"{where} cannot point to itself")
        else:
            edges.add((src, dst))
    captured = _timestamp(raw.get("captured_at"))
    if captured is None:
        errors.append("'captured_at' must be an ISO 8601 timestamp")
    if errors:
        raise SnapshotError(errors)
    return {
        "source": str(raw.get("source") or "manual").strip()[:200],
        "captured_at": captured,
        "systems": systems,
        "dependencies": sorted(map(list, edges)),
    }


def _edges(snap):
    return {tuple(edge) for edge in snap["dependencies"]}


def union_graph(base, cur):
    """Knowledge graph spanning both snapshots, so removed systems and relationships still carry impact."""
    graph = nx.DiGraph()
    for snap in (base, cur):
        graph.add_nodes_from(snap["systems"])
        graph.add_edges_from(_edges(snap))
    return graph


def _sensitive(key):
    lowered = key.lower()
    return any(marker in lowered for marker in SENSITIVE_MARKERS)


def drift(base, cur):
    """Baseline drift detection: compare the current snapshot with the approved baseline."""
    found = []

    def add(category, system, field, before, after, summary):
        found.append({"category": category, "system": system, "field": field,
                      "before": before, "after": after, "summary": summary})

    b_sys, c_sys = base["systems"], cur["systems"]
    for sid in sorted(set(b_sys) | set(c_sys)):
        b, c = b_sys.get(sid), c_sys.get(sid)
        if b is None:
            add("topology", sid, "system", None, c["name"], "System added to the landscape")
            continue
        if c is None:
            add("topology", sid, "system", b["name"], None, "System removed from the landscape")
            continue
        if b["version"] != c["version"]:
            add("version", sid, "version", b["version"], c["version"], "Version changed")
        for key in sorted(set(b["config"]) | set(c["config"])):
            before, after = b["config"].get(key), c["config"].get(key)
            if before == after:
                continue
            category = "security" if _sensitive(key) else "config"
            if before is None:
                summary = "Configuration key added"
            elif after is None:
                summary = "Configuration key removed"
            else:
                summary = "Configuration value changed"
            add(category, sid, key, before, after, summary)
        for name in sorted(set(b["inventory"]) | set(c["inventory"])):
            before, after = b["inventory"].get(name), c["inventory"].get(name)
            if before != after:
                add("inventory", sid, name, before, after, "Inventory count changed")

    def both_present(src, dst):
        return all(sid in b_sys and sid in c_sys for sid in (src, dst))

    b_edges, c_edges = _edges(base), _edges(cur)
    for src, dst in sorted(c_edges - b_edges):
        if both_present(src, dst):
            add("dependency", src, "depends_on", None, dst, "Dependency added")
    for src, dst in sorted(b_edges - c_edges):
        if both_present(src, dst):
            add("dependency", src, "depends_on", dst, None, "Dependency removed")
    return found


def risk_score(category, criticality, impact_count):
    weighted = CATEGORY_WEIGHT[category] * criticality / 5
    return min(100, round(weighted + min(impact_count * 5, 30)))


def band(score):
    if score <= 0:
        return "none"
    return next(name for floor, name in BAND_FLOORS if score >= floor)


def recommend(findings):
    """Recommendation engine: deterministic actions grouped by category, highest risk first."""
    groups = {}
    for finding in findings:
        groups.setdefault(finding["category"], []).append(finding)
    out = []
    for category, items in groups.items():
        top = max(items, key=lambda f: f["risk_score"])
        out.append({"category": category, "priority": top["risk_band"], "action": ACTIONS[category],
                    "findings": [f["id"] for f in items], "highest_risk": top["risk_score"]})
    out.sort(key=lambda r: -r["highest_risk"])
    critical = [f["id"] for f in findings if f["risk_band"] == "critical"]
    if critical:
        out.insert(0, {"category": "escalation", "priority": "critical", "highest_risk": 100, "findings": critical,
                       "action": "Hold related change windows and escalate to the owners of the critical systems before continuing."})
    if findings:
        out.append({"category": "baseline", "priority": "low", "highest_risk": 0, "findings": [],
                    "action": "After review, set the reviewed snapshot as the new baseline so future drift is measured from it."})
    return out


def graph_view(base, cur, findings):
    """Layered knowledge graph for visualization: consumers sit above the systems they depend on."""
    graph = union_graph(base, cur)
    condensed = nx.condensation(graph)
    layers = {}
    for depth, generation in enumerate(nx.topological_generations(condensed)):
        for component in generation:
            for node in condensed.nodes[component]["members"]:
                layers[node] = depth
    worst = {}
    for finding in findings:
        worst[finding["system"]] = max(worst.get(finding["system"], 0), finding["risk_score"])
    nodes = []
    for sid in sorted(graph.nodes):
        system = cur["systems"].get(sid) or base["systems"][sid]
        if sid not in base["systems"]:
            status = "added"
        elif sid not in cur["systems"]:
            status = "removed"
        elif sid in worst:
            status = "changed"
        else:
            status = "unchanged"
        nodes.append({"id": sid, "name": system["name"], "criticality": system["criticality"],
                      "layer": layers[sid], "status": status, "risk_score": worst.get(sid, 0)})
    b_edges, c_edges = _edges(base), _edges(cur)
    edges = []
    for src, dst in sorted(b_edges | c_edges):
        if (src, dst) in b_edges and (src, dst) in c_edges:
            status = "unchanged"
        elif (src, dst) in c_edges:
            status = "added"
        else:
            status = "removed"
        edges.append({"from": src, "to": dst, "status": status})
    return {"nodes": nodes, "edges": edges}


def analyze(base, cur):
    """Drift, impact, risk scoring, recommendations and graph for one baseline/current comparison."""
    graph = union_graph(base, cur)
    findings = drift(base, cur)
    for finding in findings:
        sid = finding["system"]
        system = cur["systems"].get(sid) or base["systems"][sid]
        impact = sorted(nx.ancestors(graph, sid))
        finding["impact"] = impact
        finding["risk_score"] = risk_score(finding["category"], system["criticality"], len(impact))
        finding["risk_band"] = band(finding["risk_score"])
    findings.sort(key=lambda f: (-f["risk_score"], f["system"], f["field"]))
    for number, finding in enumerate(findings, 1):
        finding["id"] = f"DRF-{number:03d}"
    overall = max((f["risk_score"] for f in findings), default=0)
    by_category = {}
    for finding in findings:
        by_category[finding["category"]] = by_category.get(finding["category"], 0) + 1
    return {
        "overall_score": overall,
        "overall_band": band(overall),
        "findings": findings,
        "recommendations": recommend(findings),
        "graph": graph_view(base, cur, findings),
        "summary": {"baseline_systems": len(base["systems"]), "current_systems": len(cur["systems"]),
                    "findings": len(findings), "by_category": by_category},
    }


def _cell(value):
    return "-" if value is None else str(value).replace("|", "\\|")


def report_markdown(result, baseline_meta, current_meta):
    lines = [
        "# ERP Landscape Intelligence Report", "",
        f"- Baseline: {baseline_meta['source']} ({baseline_meta['captured_at']})",
        f"- Current: {current_meta['source']} ({current_meta['captured_at']})",
        f"- Overall risk: {result['overall_score']} ({result['overall_band']})",
        f"- Findings: {len(result['findings'])}", "", "## Findings", "",
    ]
    if not result["findings"]:
        lines.append("No drift detected against the baseline.")
    else:
        lines += ["| ID | Risk | Category | System | Field | Before | After | Dependents |",
                  "|---|---|---|---|---|---|---|---|"]
        for f in result["findings"]:
            lines.append(f"| {f['id']} | {f['risk_score']} ({f['risk_band']}) | {f['category']} | {f['system']} | "
                         f"{_cell(f['field'])} | {_cell(f['before'])} | {_cell(f['after'])} | {len(f['impact'])} |")
    lines += ["", "## Recommendations", ""]
    lines += [f"- **{r['priority']}**: {r['action']}" for r in result["recommendations"]] or ["- None"]
    return "\n".join(lines) + "\n"


def sample_snapshot(changed=False):
    """Demo landscape. The changed variant contains realistic drift for the pipeline to detect."""
    systems = [
        {"id": "fi", "name": "Finance GL", "version": "S/4HANA 2024" if changed else "S/4HANA 2023", "criticality": 5,
         "config": {"PAYMENT_TERMS": "NET45" if changed else "NET30", "CURRENCY": "USD", "AUTH_MODE": "sso"},
         "inventory": {"gl_accounts": 4200}},
        {"id": "procurement", "name": "Procurement", "version": "2.4.1", "criticality": 4,
         "config": {"PO_APPROVAL_LIMIT": "5000", "DEFAULT_SUPPLIER_TERMS": "NET30"},
         "inventory": {"purchase_orders": 18000}},
        {"id": "warehouse", "name": "Warehouse Management", "version": "WMS 9.1", "criticality": 4,
         "config": {"STOCK_SYNC_INTERVAL": "15", "BIN_STRATEGY": "FIFO"},
         "inventory": {"skus": 9650 if changed else 9400}},
        {"id": "invoicing", "name": "Invoice Processing", "version": "3.0.0", "criticality": 4,
         "config": {"TOLERANCE_PCT": "2",
                    "INTEGRATION_TOKEN_REF": "inline-value-detected" if changed else "vault://invoice-int"},
         "inventory": {"invoices": 52000}},
        {"id": "payments", "name": "Payments Gateway", "version": "1.8.2", "criticality": 5,
         "config": {"SETTLEMENT": "T+2" if changed else "T+1", "BANK_API_KEY_REF": "vault://bank-key"},
         "inventory": {"payment_batches": 800}},
        {"id": "reporting", "name": "Reporting and BI", "version": "2024.2", "criticality": 2,
         "config": {"REFRESH_CRON": "0 2 * * *"}, "inventory": {"dashboards": 140}},
        {"id": "supplier-portal", "name": "Supplier Portal", "version": "5.0", "criticality": 3,
         "config": {"SSO_ENABLED": "true"}, "inventory": {"suppliers": 1300}},
    ]
    dependencies = [
        {"from": "procurement", "to": "fi"}, {"from": "invoicing", "to": "fi"},
        {"from": "invoicing", "to": "procurement"}, {"from": "payments", "to": "invoicing"},
        {"from": "payments", "to": "fi"}, {"from": "reporting", "to": "fi"},
        {"from": "reporting", "to": "warehouse"}, {"from": "warehouse", "to": "procurement"},
        {"from": "supplier-portal", "to": "procurement"},
    ]
    if changed:
        systems = [s for s in systems if s["id"] != "supplier-portal"]
        systems.append({"id": "tax-engine", "name": "Tax Engine", "version": "1.0.0", "criticality": 3,
                        "config": {"JURISDICTION": "IN"}, "inventory": {"tax_codes": 340}})
        dependencies = [d for d in dependencies if "supplier-portal" not in (d["from"], d["to"])
                        and d != {"from": "reporting", "to": "warehouse"}]
        dependencies.append({"from": "invoicing", "to": "tax-engine"})
    return {"source": "demo-changed" if changed else "demo-baseline", "captured_at": "2026-12-07T00:00:00+00:00",
            "systems": systems, "dependencies": dependencies}
