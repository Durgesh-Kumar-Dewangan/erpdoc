import sys, os, pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import landscape as L

def base_and_changed():
    return L.normalize(L.sample_snapshot(False)), L.normalize(L.sample_snapshot(True))

def test_normalization_rejects_bad_input():
    with pytest.raises(L.SnapshotError) as err:
        L.normalize({"systems": [{"id": "a", "criticality": 9}], "dependencies": [{"from": "a", "to": "zzz"}],
                     "captured_at": "not-a-date"})
    assert any("criticality" in e for e in err.value.errors)
    assert any("unknown system" in e for e in err.value.errors)
    assert any("captured_at" in e for e in err.value.errors)

def test_drift_classifies_changes():
    base, cur = base_and_changed()
    found = {(f["category"], f["system"], f["field"]) for f in L.analyze(base, cur)["findings"]}
    assert ("version", "fi", "version") in found
    assert ("config", "fi", "PAYMENT_TERMS") in found
    assert ("security", "invoicing", "INTEGRATION_TOKEN_REF") in found
    assert ("inventory", "warehouse", "skus") in found
    assert ("topology", "supplier-portal", "system") in found and ("topology", "tax-engine", "system") in found

def test_impact_and_risk_follow_the_graph():
    base, cur = base_and_changed()
    result = L.analyze(base, cur)
    warehouse = next(f for f in result["findings"] if f["system"] == "warehouse")
    assert "reporting" in warehouse["impact"]
    scores = [f["risk_score"] for f in result["findings"]]
    assert scores == sorted(scores, reverse=True)
    assert result["overall_score"] == max(scores) and result["overall_band"] != "none"

def test_no_drift_and_graph_statuses():
    base, cur = base_and_changed()
    same = L.analyze(base, base)
    assert same["findings"] == [] and same["overall_band"] == "none" and same["recommendations"] == []
    result = L.analyze(base, cur)
    status = {n["id"]: n["status"] for n in result["graph"]["nodes"]}
    assert status["tax-engine"] == "added" and status["supplier-portal"] == "removed" and status["fi"] == "changed"
    edges = {(e["from"], e["to"]): e["status"] for e in result["graph"]["edges"]}
    assert edges[("reporting", "warehouse")] == "removed" and edges[("invoicing", "tax-engine")] == "added"
    assert {n["layer"] for n in result["graph"]["nodes"]} and all(
        n["layer"] >= 0 for n in result["graph"]["nodes"])

def test_report_lists_findings_and_recommendations():
    base, cur = base_and_changed()
    result = L.analyze(base, cur)
    md = L.report_markdown(result, {"source": "a", "captured_at": "t"}, {"source": "b", "captured_at": "t"})
    assert "DRF-001" in md and "## Recommendations" in md
