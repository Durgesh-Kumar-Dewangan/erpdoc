import sys, os, pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
pytest.importorskip("fastapi"); pytest.importorskip("httpx")
from fastapi.testclient import TestClient
import main

def as_user(uid):
    main.app.dependency_overrides[main.current_user] = lambda: uid
    return TestClient(main.app)

def test_requires_auth():
    main.app.dependency_overrides.clear()
    assert TestClient(main.app).get("/api/dashboard").status_code == 401

def test_user_isolation_and_errors():
    main.STORE.clear(); a = as_user("user-a")
    a.post("/api/simulator/po_dup/trigger"); iid = a.post("/api/incidents", json={"key": "po_dup"}).json()["id"]
    assert a.post(f"/api/incidents/{iid}/execute").status_code == 409
    b = as_user("user-b")
    assert b.get(f"/api/incidents/{iid}").status_code == 404 and b.get("/api/incidents").json() == []
    assert b.post("/api/incidents", json={"key": "po_dup"}).status_code == 409
    main.app.dependency_overrides.clear()
