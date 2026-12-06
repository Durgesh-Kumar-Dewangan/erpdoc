import sys, os, pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import engine as E

@pytest.mark.parametrize("key", list(E.SC))
def test_full_workflow_each_scenario(key):
    w = E.fresh(); assert not E.failing(w, E.SC[key]["svc"])
    E.trigger(w, key); i = E.create_incident(w, key)
    inv = E.investigate(w, i); assert inv["reproducible"] and inv["confirmed"] and inv["category"] == E.SC[key]["cat"]
    E.propose(w, i)
    with pytest.raises(E.Conflict): E.execute(w, i)  # approval enforced
    E.approve(w, i); E.execute(w, i)
    assert E.verify(w, i)["result"] == "VERIFIED" and i["status"] == "resolved"

def test_no_diagnosis_without_failure():
    w = E.fresh(); E.trigger(w, "job_fail"); i = E.create_incident(w, "job_fail"); E.SC["job_fail"]["fixfn"](w)
    assert E.investigate(w, i)["category"] == "Not reproducible"
    with pytest.raises(E.Conflict): E.propose(w, i)

def test_rollback_restores_state():
    w = E.fresh(); E.trigger(w, "cfg_missing"); i = E.create_incident(w, "cfg_missing")
    E.investigate(w, i); E.propose(w, i); E.approve(w, i); E.execute(w, i); assert w["cfg"]["PAYMENT_TERMS"] == "NET30"
    E.rollback(w, i); assert w["cfg"]["PAYMENT_TERMS"] is None and i["status"] == "open"

def test_failed_fix_detected():
    w = E.fresh(); E.trigger(w, "inv_sync"); i = E.create_incident(w, "inv_sync")
    E.investigate(w, i); E.propose(w, i); E.approve(w, i); E.execute(w, i); w["inv"]["erp"] = 99
    assert E.verify(w, i)["result"] in ("FAILED", "PARTIALLY VERIFIED") and i["status"] == "failed"

def test_blast_radius_and_metrics_audit_report():
    assert E.blast("PO")["downstream"] == ["FIN", "INV", "IV", "SUP"] and "API" in E.blast("SUP")["upstream"]
    w = E.fresh(); E.trigger(w, "api_auth"); E.create_incident(w, "api_auth")
    m = E.metrics(w); assert m["total"] == 1 and m["critical"] == 1 and m["service_health"]["API"] is False
    assert w["audit"] and "INC-001" in E.report(w) and '"metrics"' in E.report(w, "json")
