import sys, os, pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
pytest.importorskip("fastapi"); pytest.importorskip("httpx")
from fastapi.testclient import TestClient
import main
import landscape as L

def as_user(uid):
    main.app.dependency_overrides[main.current_user] = lambda: uid
    return TestClient(main.app)

def test_landscape_flow_and_user_isolation():
    try:
        a = as_user("land-user-a")
        assert a.post("/api/landscape/analyze").status_code == 409
        base_id = a.post("/api/landscape/snapshots", json=L.sample_snapshot(False)).json()["id"]
        assert a.post(f"/api/landscape/baseline/{base_id}").status_code == 200
        a.post("/api/landscape/snapshots", json=L.sample_snapshot(True))
        run = a.post("/api/landscape/analyze").json()
        assert run["overall_score"] > 0 and run["findings"]
        assert a.get(f"/api/landscape/runs/{run['id']}").json()["overall_band"] == run["overall_band"]
        assert a.get(f"/api/landscape/runs/{run['id']}/report?fmt=md").json()["content"].startswith("# ERP Landscape")
        assert a.get(f"/api/landscape/runs/{run['id']}/report?fmt=xml").status_code == 422
        b = as_user("land-user-b")
        assert b.get(f"/api/landscape/runs/{run['id']}").status_code == 404
        assert b.get("/api/landscape/runs").json() == []
        assert b.get("/api/landscape/baseline").json()["snapshot_id"] is None
        assert b.post("/api/landscape/snapshots", json={"systems": []}).status_code == 422
    finally:
        main.app.dependency_overrides.clear()
    assert TestClient(main.app).get("/api/landscape/runs").status_code == 401
